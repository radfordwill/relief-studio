"""Original base-color nesting for opaque stage reliefs; no TD assumptions."""
from filament_records import same_filament,filament_key
import numpy as np
from PIL import Image,ImageColor
from colors import bordered_labels
from relief import dimensions,heightmap

def suggestions(colors):
    rgb=np.array([ImageColor.getrgb(c) for c in colors],float)
    lum=rgb@np.array([.2126,.7152,.0722])
    repeats=[i for i in range(len(colors)) if same_filament(colors[i],colors[0])]
    bounds=repeats+[len(colors)]
    def direction(start,end):
        diff=np.diff(lum[start:end]);nonzero=diff[np.abs(diff)>1e-6]
        if not len(nonzero):return 0
        return 1 if np.all(nonzero>0) else (-1 if np.all(nonzero<0) else 0)
    first=direction(0,bounds[1]) if len(bounds)>1 else 0
    return [i for i,end in zip(repeats[1:],bounds[2:]) if i>=2 and first and direction(i,end)==first]

def plan(image,settings,snapshot,anchors=(),texture=0):
    layer,ends,heights,palette,colors,names,options=snapshot
    if not 0<=texture<=1:raise ValueError('Surface detail must be between 0 and 1.')
    separate_border=bool(options['border']) and not options.get('border_merged',False)
    artwork_colors=colors[:-1] if separate_border else colors
    if not set(anchors).issubset(suggestions(artwork_colors)):
        raise ValueError('Only suggested matching base-color returns may be nested.')
    nx,ny=dimensions(settings['width'],settings['height'],settings['pitch'])
    # Cells own their XY footprint. Adjacent material parts never overlap.
    ids=bordered_labels(image,palette,(nx-1,ny-1),settings['width'],settings['height'],options['border'],options['mapping'])
    tone=np.array(heightmap(image,settings['contrast'],settings['invert'],ids.shape[::-1]),float)/255
    frame=np.zeros_like(ids,dtype=bool)
    if options.get('border_merged'):
        from colors import frame_mask
        frame=frame_mask(ids.shape[::-1],settings['width'],settings['height'],options['border'])
    start=np.zeros(len(colors),int)
    for anchor in sorted(anchors):start[anchor:len(artwork_colors)]=anchor
    top=np.full(ids.shape,heights[0],float)
    pieces=[(0,np.ones(ids.shape,bool),0.,np.full(ids.shape,heights[0]))]
    for j in range(1,len(artwork_colors)):
        # Regions in later runs use the common base, not buried earlier runs.
        mask=(ids>=j)&(start[ids]<j)
        if not mask.any():continue
        lower=heights[j-1]-heights[start[ids]]+heights[0]
        upper=lower+(heights[j]-heights[j-1])
        own=(ids==j)
        local_tone=tone.copy()
        if own.any() and np.ptp(tone[own])>0:
            local_tone[own]=(tone[own]-tone[own].min())/np.ptp(tone[own])
        else:local_tone[own]=1
        local_tone[frame]=1
        usable=np.maximum(0,heights[j]-heights[j-1]-layer)
        upper=np.where(own,upper-texture*(1-local_tone)*usable,upper)
        upper=options['first']+layer*np.rint((upper-options['first'])/layer)
        upper=np.maximum(upper,lower+layer)
        pieces.append((j,mask,lower,upper))
        top=np.where(mask,np.maximum(top,upper),top)
    if separate_border:
        mask=ids==len(artwork_colors)
        upper=np.full(ids.shape,top.max()+heights[-1]-heights[-2])
        pieces.append((len(colors)-1,mask,heights[0],upper))
        top=np.where(mask,upper,top)
    return ids,top,pieces

def region_mesh(mask,lower,upper,width,height):
    """Watertight grid-region extrusion; split diagonal corner contacts."""
    mask=np.asarray(mask,bool)[::-1];h,w=mask.shape
    lo=np.broadcast_to(lower,(h,w))[::-1];hi=np.broadcast_to(upper,(h,w))[::-1]
    yy,xx=np.nonzero(mask)
    if not len(xx):raise ValueError('Empty material region.')
    cx=np.column_stack((xx,xx+1,xx+1,xx));cy=np.column_stack((yy,yy,yy+1,yy+1))
    padded=np.pad(mask,1)
    nw=padded[:-1,:-1];ne=padded[:-1,1:];sw=padded[1:,:-1];se=padded[1:,1:]
    diagonal=(nw&se&~ne&~sw)|(ne&sw&~nw&~se)
    keys=((cy*(w+1)+cx)*2+diagonal[cy,cx]*(yy[:,None]>=cy)).ravel()
    unique,inverse=np.unique(keys,return_inverse=True)
    corners=inverse.reshape(-1,4);n=len(unique);grid=unique//2
    counts=np.bincount(inverse)
    bottom=np.bincount(inverse,weights=np.repeat(lo[yy,xx],4))/counts
    # A column supporting the next material must reach the exact shared plane.
    # Averaging with a neighboring textured surface would leave a wedge-shaped gap.
    top=np.full(n,-np.inf)
    np.maximum.at(top,inverse,np.repeat(hi[yy,xx],4))
    xy=np.column_stack(((grid%(w+1))*width/w,(grid//(w+1))*height/h))
    vertices=np.vstack((np.column_stack((xy,top)),np.column_stack((xy,bottom))))
    a,b,c,d=corners.T
    faces=[np.column_stack((a,b,c)),np.column_stack((a,c,d)),np.column_stack((a+n,c+n,b+n)),np.column_stack((a+n,d+n,c+n))]
    for p,q,dy,dx in ((a,b,-1,0),(b,c,0,1),(c,d,1,0),(d,a,0,-1)):
        exposed=~padded[yy+1+dy,xx+1+dx]
        p=p[exposed];q=q[exposed]
        faces.extend((np.column_stack((p,p+n,q+n)),np.column_stack((p,q+n,q))))
    return vertices,np.vstack(faces).astype(np.int32)

def validate_parts(vertices,faces):
    tri=vertices[faces]
    if not np.isfinite(vertices).all() or np.any(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)<1e-12):
        raise ValueError('Invalid material mesh.')
    edges=np.concatenate((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    _,inverse,counts=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
    balance=np.bincount(inverse,weights=np.where(edges[:,0]<edges[:,1],1,-1))
    if np.any(counts!=2) or np.any(balance!=0):raise ValueError('Material mesh is not watertight.')
    volume=np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6
    if volume<=0:raise ValueError('Material mesh has nonpositive volume.')
    return volume

def export_parts(path,image,settings,snapshot,anchors=(),texture=0):
    import tempfile,zipfile,json,os
    from pathlib import Path
    from relief import write_stl
    ids,top,pieces=plan(image,settings,snapshot,anchors,texture)
    colors=snapshot[4];groups={}
    for stage,mask,lower,upper in pieces:
        vertices,faces=region_mesh(mask,lower,upper,settings['width'],settings['height'])
        key=filament_key(colors[stage])
        groups.setdefault(key,dict(color=colors[stage],meshes=[]))['meshes'].append((vertices,faces))
    path=Path(path)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        folder=Path(folder);report=[]
        for index,group in enumerate(groups.values(),1):
            color=group['color'];meshes=group['meshes']
            vertices=[];faces=[];offset=0
            for v,f in meshes:vertices.append(v);faces.append(f+offset);offset+=len(v)
            v=np.vstack(vertices);f=np.vstack(faces);volume=validate_parts(v,f)
            name=f'{index:02d}_filament_{color[1:]}.stl';write_stl(folder/name,v,f)
            report.append(dict(file=name,color=color,filament=getattr(color,'filament',None),volume_mm3=volume))
        notes='Relief Studio — experimental nested material parts\n\nLoad ALL STL files together as ONE multipart object. Preserve their shared coordinates; do not arrange or drop individual parts to the bed. Assign each part the filament matching its filename. Print the assembled model together, not as separately assembled pieces.\n\nUse the original width/height, print flat, supports off. This requires colors within the same layer; the original global swap guide does NOT apply. Configure CFS/AMS material changes in the slicer and inspect every layer before printing. No automatic slicer profile or painted 3MF is included in this first export.\n\nOnly compatible returns to the first filament color are nested. This is an opaque-color approximation, does not simulate filament transmission or optical blending. Parts share boundaries and form one print with a common solid backing. Slicer time and waste must be checked; fewer layers do not guarantee a faster print.\n'
        notes+=f'Layer height: {snapshot[0]:g} mm. First layer: {snapshot[6]["first"]:g} mm. Original maximum: {snapshot[2][-1]:g} mm. New maximum: {top.max():g} mm.\n'
        (folder/'READ ME.txt').write_text(notes,encoding='utf-8')
        (folder/'parts.json').write_text(json.dumps(dict(parts=report,anchors=list(anchors),texture=texture,original_height=float(snapshot[2][-1]),new_height=float(top.max())),indent=2))
        temp=folder/'export.zip'
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as archive:
            for item in folder.iterdir():
                if item!=temp:archive.write(item,item.name)
        os.replace(temp,path)
