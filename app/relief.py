"""Image-to-solid conversion. Coordinates and exported units are millimeters."""
import math
import os
import struct
import tempfile
import zipfile
from xml.sax.saxutils import quoteattr
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance, ImageOps

MAX_POINTS = 1_100_000

def open_image(path):
    if Path(path).suffix.lower() in ('.heic','.heif','.hif','.heics','.heifs'):
        try:
            from pillow_heif import register_heif_opener
            register_heif_opener(thumbnails=False)
        except ImportError as error:
            raise ValueError('HEIC support is missing. Install the current Relief Studio build or its pillow-heif dependency.') from error
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert('RGBA')
        background = Image.new('RGBA', image.size, 'white')
        return Image.alpha_composite(background, image).convert('RGB')

def heightmap(image, contrast=1., invert=False, size=None):
    result = ImageOps.grayscale(image)
    if size:
        result = result.resize(size, Image.Resampling.LANCZOS)
    result = ImageEnhance.Contrast(result).enhance(contrast)
    return ImageOps.invert(result) if invert else result

def dimensions(width, height, pitch):
    if not all(math.isfinite(v) and v > 0 for v in (width, height, pitch)):
        raise ValueError('Dimensions and detail spacing must be positive.')
    nx, ny = math.ceil(width / pitch) + 1, math.ceil(height / pitch) + 1
    if nx * ny > MAX_POINTS:
        raise ValueError('Too much detail. Increase detail spacing or reduce print size (limit: 1.1 million surface points).')
    return nx, ny

def make_mesh(image, width=168., height=250., depth=1.76, base=.64,
              contrast=1., invert=False, pitch=.5, heights=None, shape=None):
    if not all(math.isfinite(v) for v in (depth, base, contrast)) or depth < 0 or base <= 0 or contrast < 0:
        raise ValueError('Use a positive base thickness and nonnegative depth and contrast.')
    nx, ny = dimensions(width, height, pitch)
    from shapes import validate_shape,frame_image
    validate_shape(shape,width,height)
    preview = heightmap(frame_image(image,(nx,ny),width,height,shape), contrast, invert)
    z = base + np.asarray(preview, dtype=np.float64)[::-1] / 255. * depth
    if heights is not None:
        heights = np.asarray(heights, dtype=np.float64)
        if heights.shape != (ny,nx) or not np.isfinite(heights).all() or np.any(heights <= 0):
            raise ValueError('Invalid color height grid.')
        z = heights[::-1]
        preview = Image.fromarray(np.uint8(np.clip((heights-base)/max(depth,1e-12),0,1)*255))
    x, y = np.meshgrid(np.linspace(0, width, nx), np.linspace(0, height, ny))
    if (shape or {}).get('kind','Rectangle')!='Rectangle':
        from shapes import warp_grid
        x,y=warp_grid(nx,ny,width,height,shape)
        # Sample the artwork in physical XY coordinates, never stretch it with
        # the structured mesh. Nearest sampling preserves discrete color stages.
        xi=np.clip(np.rint(x/width*(nx-1)).astype(int),0,nx-1)
        yi=np.clip(np.rint(y/height*(ny-1)).astype(int),0,ny-1)
        z=z[yi,xi]
    top = np.column_stack((x.ravel(), y.ravel(), z.ravel()))
    ids = np.arange(nx * ny).reshape(ny, nx)
    a, b, c, d = (v.ravel() for v in (ids[:-1,:-1], ids[:-1,1:], ids[1:,1:], ids[1:,:-1]))
    faces = [np.column_stack((a,b,c)), np.column_stack((a,c,d))]
    # Counterclockwise boundary, with no duplicated corners.
    boundary = np.concatenate((ids[0,:], ids[1:,-1], ids[-1,-2::-1], ids[-2:0:-1,0]))
    bottom = top[boundary].copy()
    bottom[:,2] = 0
    n, count = len(top), len(boundary)
    low = np.arange(n, n + count)
    nxt, nextlow = np.roll(boundary,-1), np.roll(low,-1)
    faces.extend((np.column_stack((boundary,low,nextlow)), np.column_stack((boundary,nextlow,nxt))))
    center = n + count
    faces.append(np.column_stack((np.full(count,center),nextlow,low)))
    vertices = np.vstack((top,bottom,[[width/2,height/2,0]]))
    return vertices, np.vstack(faces).astype(np.int32), preview

def validate(vertices, faces):
    """Check closed, consistently oriented, connected, nondegenerate solid."""
    triangles = vertices[faces]
    normals = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0])
    if not np.isfinite(vertices).all() or np.any(np.linalg.norm(normals,axis=1) < 1e-12):
        raise ValueError('Invalid or degenerate mesh.')
    edges = np.concatenate((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    keys, inverse, counts = np.unique(np.sort(edges,axis=1), axis=0, return_inverse=True, return_counts=True)
    balance = np.bincount(inverse, weights=np.where(edges[:,0]<edges[:,1],1,-1))
    if np.any(counts != 2) or np.any(balance != 0):
        raise ValueError('Mesh is not a closed oriented surface.')
    if len(vertices)-len(keys)+len(faces) != 2:
        raise ValueError('Unexpected mesh topology.')
    volume = np.einsum('ij,ij->i', triangles[:,0], np.cross(triangles[:,1],triangles[:,2])).sum()/6
    if volume <= 0:
        raise ValueError('Mesh has nonpositive volume.')
    return volume

def write_stl(path, vertices, faces):
    with open(path,'wb') as f:
        f.write(b'Relief Studio - millimeters'.ljust(80,b'\0'))
        f.write(struct.pack('<I',len(faces)))
        for start in range(0,len(faces),10000):
            tri = vertices[faces[start:start+10000]]
            normal = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            normal /= np.linalg.norm(normal,axis=1)[:,None]
            records = np.zeros(len(tri),dtype=[('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')])
            records['normal'], records['vertices'] = normal, tri
            f.write(records.tobytes())

def write_3mf(path, vertices, faces, color_plan=None):
    material_ids = None
    if color_plan is not None:
        colors = color_plan['colors']
        names = color_plan['names']
        heights = np.asarray(color_plan['heights'],dtype=float)
        import re
        if (not colors or len(colors) != len(names) or len(colors) != len(heights)
                or not np.isfinite(heights).all() or np.any(np.diff(heights)<=0)
                or any(not re.fullmatch(r'#[0-9a-fA-F]{6}',c) for c in colors)):
            raise ValueError('Invalid material color plan.')
        # One material per face. Boundary slopes are approximated at the centroid.
        material_ids = np.searchsorted(heights[:-1]+1e-9,vertices[faces,2].mean(axis=1))
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        with z.open('3D/3dmodel.model','w') as f:
            f.write(b'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>')
            if material_ids is not None:
                f.write(b'<basematerials id="2">')
                for name,color in zip(names,colors):
                    f.write(f'<base name={quoteattr(name)} displaycolor="{color.upper()}FF"/>'.encode('utf-8'))
                f.write(b'</basematerials><object id="1" type="model" pid="2" pindex="0"><mesh><vertices>')
            else:
                f.write(b'<object id="1" type="model"><mesh><vertices>')
            for x,y,h in vertices:
                f.write(f'<vertex x="{x:.9f}" y="{y:.9f}" z="{h:.9f}"/>'.encode())
            f.write(b'</vertices><triangles>')
            for index,(a,b,c) in enumerate(faces):
                props = '' if material_ids is None else f' pid="2" p1="{material_ids[index]}" p2="{material_ids[index]}" p3="{material_ids[index]}"'
                f.write(f'<triangle v1="{a}" v2="{b}" v3="{c}"{props}/>'.encode())
            f.write(b'</triangles></mesh></object></resources><build><item objectid="1"/></build></model>')

def export(path, vertices, faces, color_plan=None):
    path = Path(path)
    writer = {'.stl':write_stl,'.3mf':write_3mf}.get(path.suffix.lower())
    if writer is None:
        raise ValueError('Choose an STL or 3MF filename.')
    validate(vertices,faces)
    fd, temp = tempfile.mkstemp(dir=path.parent, suffix=path.suffix)
    os.close(fd)
    try:
        if path.suffix.lower() == '.3mf':
            writer(temp,vertices,faces,color_plan=color_plan)
        else:
            writer(temp,vertices,faces)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
