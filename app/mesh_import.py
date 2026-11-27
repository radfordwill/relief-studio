"""Conservative single-solid relief import; never silently flatten overhangs."""
import io
import math
import struct
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image
from relief import validate, dimensions

LIMIT=160_000_000
MAX_FACES=2_000_000
NS={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}

def xml(data):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():
        raise ValueError('XML document definitions are not supported.')
    return ET.fromstring(data)

def transform(text):
    if not text:return np.eye(4)
    a=np.array([float(x) for x in text.split()])
    if a.size!=12 or not np.isfinite(a).all():raise ValueError('Invalid 3MF transform.')
    result=np.eye(4);result[:,:3]=a.reshape(4,3)
    return result

def read_mesh(path):
    path=Path(path)
    if path.stat().st_size>LIMIT:raise ValueError('Import limit: 160 MB.')
    data=path.read_bytes();notes=[]
    if path.suffix.lower()=='.stl':
        n=struct.unpack_from('<I',data,80)[0] if len(data)>=84 else 0
        if n and len(data)==84+50*n:
            if n>MAX_FACES:raise ValueError('Import limit: two million triangles.')
            rec=np.frombuffer(data,offset=84,dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])
            points=rec['v'].reshape(-1,3).astype(float)
        else:
            try:
                lines=data.decode('ascii').splitlines()
                points=np.array([[float(x) for x in s.split()[1:]] for s in lines if s.strip().lower().startswith('vertex ')])
            except (UnicodeError,ValueError) as e:raise ValueError('Invalid STL.') from e
            if points.ndim!=2 or points.shape[1]!=3 or len(points)%3 or not len(points):raise ValueError('Invalid STL triangles.')
        if len(points)//3>MAX_FACES:raise ValueError('Import limit: two million triangles.')
        vertices,inverse=np.unique(points,axis=0,return_inverse=True)
        faces=inverse.reshape(-1,3)
        notes.append('STL has no units: dimensions are assumed to be millimeters. No filament colors are available.')
    elif path.suffix.lower()=='.3mf':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist())>LIMIT:raise ValueError('Uncompressed 3MF exceeds 160 MB.')
            rels=xml(z.read('_rels/.rels'))
            targets=[r.attrib['Target'].lstrip('/') for r in rels if r.attrib.get('Type','').endswith('/3dmodel')]
            if len(targets)!=1:raise ValueError('3MF must reference one model document.')
            model=xml(z.read(targets[0]))
            units={'micron':.001,'millimeter':1.,'centimeter':10.,'inch':25.4,'foot':304.8,'meter':1000.}
            unit=model.get('unit','millimeter')
            if unit not in units:raise ValueError('Unsupported 3MF units.')
            objects={o.get('id'):o for o in model.findall('m:resources/m:object',NS)}
            items=model.findall('m:build/m:item',NS)
            if len(items)!=1:raise ValueError('Choose a 3MF containing one build item; multiple objects are not combined automatically.')
            item=items[0];matrix=transform(item.get('transform'));seen=set()
            oid=item.get('objectid')
            while True:
                if oid in seen or oid not in objects:raise ValueError('Invalid or external 3MF component reference.')
                seen.add(oid);obj=objects[oid]
                mesh=obj.find('m:mesh',NS)
                if mesh is not None:break
                children=obj.findall('m:components/m:component',NS)
                if len(children)!=1:raise ValueError('Only a single mesh/component chain is supported in this first importer.')
                child=children[0]
                if any(k.endswith('}path') for k in child.attrib):raise ValueError('External component files are not supported yet.')
                matrix=transform(child.get('transform'))@matrix;oid=child.get('objectid')
            vertices=np.array([[float(v.get(k)) for k in ('x','y','z')] for v in mesh.findall('m:vertices/m:vertex',NS)])
            faces=np.array([[int(f.get(k)) for k in ('v1','v2','v3')] for f in mesh.findall('m:triangles/m:triangle',NS)],dtype=np.int64)
            if vertices.ndim!=2 or vertices.shape[1]!=3:raise ValueError('Invalid 3MF vertices.')
            vertices=(np.column_stack((vertices,np.ones(len(vertices))))@matrix)[:,:3]*units[unit]
            if np.linalg.det(matrix[:3,:3])<0:faces=faces[:,::-1]
            notes.append('Geometry import only: original colors, filament swaps and printer settings are preserved in the original file, not reconstructed into editable assignments.')
    else:raise ValueError('Choose an STL or 3MF file.')
    if faces.ndim!=2 or faces.shape[1]!=3 or not 0<len(faces)<=MAX_FACES or faces.min()<0 or faces.max()>=len(vertices):
        raise ValueError('Invalid triangle indices or too many triangles.')
    validate(vertices,faces)
    return vertices,faces,notes,data

def orient(vertices,up):
    axis='XYZ'.index(up[-1]);sign=-1 if up.startswith('-') else 1
    z=np.eye(3)[axis]*sign
    x=np.eye(3)[(axis+1)%3] if axis!=2 else np.array([1.,0.,0.])
    y=np.cross(z,x)
    v=vertices@np.column_stack((x,y,z))
    return v-v.min(axis=0)

def analyze(vertices,faces,pitch=.25,up='Auto'):
    if up=='Auto':
        # Largest flat extreme face is the most likely backing.
        candidates=[]
        for direction in ('+Z','-Z','+X','-X','+Y','-Y'):
            v=orient(vertices,direction);t=v[faces]
            tol=max(1e-6,float(np.ptp(v,axis=0).max())*1e-7)
            bottom=(t[:,:,2].max(axis=1)<tol)
            normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            candidates.append((float(np.abs(normals[bottom,2]).sum()),direction))
        up=max(candidates,key=lambda c:c[0])[1]
    v=orient(vertices,up);t=v[faces];width,height,total=v.max(axis=0)
    if not all(math.isfinite(x) and x>0 for x in (width,height,total,pitch)):raise ValueError('Invalid relief size or detail spacing.')
    nx,ny=dimensions(width,height,pitch)
    if nx*ny>300_000:raise ValueError('Import preview limit: 300,000 samples. Increase detail spacing.')
    normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);tol=max(1e-6,max(width,height,total)*1e-7)
    bottom=t[:,:,2].max(axis=1)<tol
    if np.abs(normal[bottom,2]).sum()/2 < width*height*.999:
        raise ValueError('No complete rectangular flat backing found for this orientation. Try another up direction.')
    if np.any((normal[:,2]<-1e-10)&~bottom):
        raise ValueError('Overhangs or a non-flat underside were found. Flattening would lose geometry; import stopped.')
    top=t[normal[:,2]>1e-10]
    # Projected top area detects overlaps which cannot be a single-valued heightmap.
    if abs(normal[normal[:,2]>1e-10,2].sum()/2-width*height)>width*height*1e-5:
        raise ValueError('Overlapping surfaces or an incomplete footprint cannot be converted safely.')
    xs=np.linspace(0,width,nx);ys=np.linspace(0,height,ny)
    grid=np.full((ny,nx),np.nan)
    budget=0
    for tri in top:
        lo=tri[:,:2].min(axis=0);hi=tri[:,:2].max(axis=0)
        ix0=max(0,np.searchsorted(xs,lo[0]-tol));ix1=min(nx,np.searchsorted(xs,hi[0]+tol,side='right'))
        iy0=max(0,np.searchsorted(ys,lo[1]-tol));iy1=min(ny,np.searchsorted(ys,hi[1]+tol,side='right'))
        budget+=(ix1-ix0)*(iy1-iy0)
        if budget>40_000_000:raise ValueError('Mesh sampling is too complex. Increase detail spacing.')
        if ix0==ix1 or iy0==iy1:continue
        x,y=np.meshgrid(xs[ix0:ix1],ys[iy0:iy1]);a,b,c=tri
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
        w=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
        inside=(u>=-1e-7)&(w>=-1e-7)&(u+w<=1+1e-7)
        z=u*a[2]+w*b[2]+(1-u-w)*c[2]
        old=grid[iy0:iy1,ix0:ix1]
        old[inside]=np.fmax(old[inside],z[inside])
    if not np.isfinite(grid).all():raise ValueError('The sampled surface contains holes; import stopped.')
    base=float(grid.min());depth=float(grid.max()-base)
    if base<=tol:raise ValueError('Backing thickness is zero at part of the relief.')
    image=Image.fromarray(np.uint8(np.rint(np.clip((grid[::-1]-base)/max(depth,1e-12),0,1)*255))).convert('RGB')
    levels,counts=np.unique(np.round(grid,3),return_counts=True)
    significant=levels[counts>=max(2,grid.size*.01)]
    return dict(image=image,width=float(width),height=float(height),base=base,depth=depth,pitch=float(pitch),
                up=up,levels=significant.tolist(),quantization=depth/255,vertices=v,faces=faces)
