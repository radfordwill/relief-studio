"""Discrete color bands; an opaque-color approximation, not transmission simulation."""
import math
import numpy as np
from PIL import Image

def perceptual_rgb(rgb):
    """sRGB to Oklab, scaled to approximately 0..100 for palette distances."""
    rgb=np.asarray(rgb,dtype=np.float64)/255.
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    lms=linear @ np.array([[.4122214708,.2119034982,.0883024619],
                           [.5363325363,.6806995451,.2817188376],
                           [.0514459929,.1073969566,.6299787005]])
    return np.cbrt(lms) @ np.array([[.2104542553,1.9779984951,.0259040371],
                                  [.793617785,-2.428592205,.7827717662],
                                  [-.0040720468,.4505937099,-.808675766]])*100


def detect(image, count, style="vivid"):
    if style=="balanced":return _detect_balanced(image,count)
    if style!="vivid":raise ValueError("Unknown palette style.")
    if not 2 <= count <= 16:
        raise ValueError('Choose 2 to 16 colors.')
    small=image.convert('RGB').copy()
    small.thumbnail((512,512))
    # Build a bounded set of representative colors without merging all dark
    # shades using a fixed RGB radius. That used to erase shaded subjects.
    pixels=np.asarray(small,dtype=np.uint8).reshape(-1,3)
    bins=(pixels[:,0].astype(np.int32)//16)*256+(pixels[:,1].astype(np.int32)//16)*16+pixels[:,2]//16
    totals=np.bincount(bins,minlength=4096)
    means=np.stack([np.bincount(bins,weights=pixels[:,c],minlength=4096) for c in range(3)],axis=1)
    present=np.flatnonzero(totals)
    groups=[(int(totals[i]),means[i]/totals[i]) for i in present]
    # Near-white variants still share a slot instead of spending several
    # filament stages on visually interchangeable whites.
    whites=[(w,c) for w,c in groups if c.min()>=220 and np.ptp(c)<=25]
    groups=[(w,c) for w,c in groups if not (c.min()>=220 and np.ptp(c)<=25)]
    if whites:
        total=sum(w for w,c in whites)
        groups.append((total,sum(w*c for w,c in whites)/total))
    groups.sort(key=lambda item:(-item[0],tuple(item[1])))
    weights=np.array([w for w,c in groups],dtype=float)
    rgb=np.array([c for w,c in groups])
    lab=perceptual_rgb(rgb)*np.array([.7,1.5,1.5])
    # Avoid an N x N x 3 allocation on photographs with many occupied bins.
    lab=lab.astype(np.float32)
    norm=(lab*lab).sum(axis=1)
    distances=np.maximum(norm[:,None]+norm[None,:]-2*(lab@lab.T),0)
    # Choose the color that reduces error over the whole image, rather than
    # giving rare hue families a fixed bonus. Slightly softened area weights
    # retain accents without letting tiny cyan outlines displace large greens.
    chroma=np.linalg.norm(perceptual_rgb(rgb)[:,1:],axis=1)
    emphasis=1+np.minimum(chroma/25,1)**2
    importance=weights**.8*emphasis
    selected=[0]
    # Seed text/eye highlights when supported by real pixels, rather than
    # allowing their small area to disappear into a midtone.
    light=perceptual_rgb(rgb)[:,0]
    highlights=np.flatnonzero((light>=85)&(np.ptp(rgb,axis=1)<65)&(weights>=weights.sum()*.0005))
    if len(highlights) and light[0]<75:
        selected.append(int(highlights[np.argmax(weights[highlights])]))
    accent_indices=[]
    if count>=6:
        # Reserve up to two substantial vivid accents; thin colored outlines
        # alone must not consume a filament stage.
        vivid=np.flatnonzero(chroma>=20)
        support=((distances[:,vivid]<64)*weights[:,None]).sum(axis=0)
        for _ in range(2):
            scores=support*chroma[vivid]
            if accent_indices:
                scores=np.where(distances[np.ix_(vivid,accent_indices)].min(axis=1)>100,scores,0)
            if not len(scores) or scores.max()<=0:break
            k=int(np.argmax(scores));i=int(vivid[k])
            if support[k]<weights.sum()*.005:break
            if i not in selected:selected.append(i);accent_indices.append(i)
    nearest=distances[:,selected].min(axis=1)
    while len(selected)<min(count,len(groups)):
        gains=(np.maximum(nearest[:,None]-distances,0)*importance[:,None]).sum(axis=0)
        gains[selected]=-1
        choice=int(np.argmax(gains))
        if nearest[choice]<1.: break
        selected.append(choice)
        nearest=np.minimum(nearest,distances[:,choice])
    # Refine representatives for this requested count; palettes need not be
    # nested when the number of stages changes.
    centers=rgb[selected].copy()
    for _ in range(16):
        center_lab=perceptual_rgb(centers)*np.array([.7,1.5,1.5])
        owner=((lab[:,None,:]-center_lab[None,:,:])**2).sum(axis=2).argmin(axis=1)
        updated=centers.copy()
        for j in range(len(centers)):
            mask=owner==j
            if mask.any() and selected[j] not in accent_indices:
                updated[j]=np.average(rgb[mask],axis=0,weights=weights[mask]*emphasis[mask])
        if np.max(np.abs(updated-centers))<.1: break
        centers=updated
    # Keep substantial accents bright, and prevent the lightest neutral from
    # being pulled down into background midtones during refinement.
    for j,i in enumerate(selected):
        if i in accent_indices:
            indices=np.flatnonzero(distances[:,i]<64)
        elif i in highlights:
            indices=np.flatnonzero(owner==j)
        else:continue
        indices=indices[np.argsort(-light[indices])]
        cumulative=np.cumsum(weights[indices])
        bright=indices[cumulative<=cumulative[-1]*.5] if len(indices) else []
        if len(bright):centers[j]=np.average(rgb[bright],axis=0,weights=weights[bright])
    # Keep the deepest substantial shade for linework instead of averaging it
    # upward with every shadow assigned to the same stage.
    darkest=int(np.argmin(perceptual_rgb(centers)[:,0]))
    mask=owner==darkest
    if mask.any():
        indices=np.flatnonzero(mask);indices=indices[np.argsort(light[indices])]
        cumulative=np.cumsum(weights[indices]);tail=indices[cumulative<=cumulative[-1]*.5]
        if len(tail):centers[darkest]=np.average(rgb[tail],axis=0,weights=weights[tail])
    colors=list(dict.fromkeys(tuple(int(v) for v in np.rint(c)) for c in centers))
    return sorted(colors,key=lambda c:.2126*c[0]+.7152*c[1]+.0722*c[2])

def labels(image, palette, size, mapping=None):
    if mapping and mapping.get('mode','detected')!='detected':
        from print_modes import validate_mapping
        from relief import heightmap
        threshold,contrast=validate_mapping(mapping)
        gray=heightmap(image,contrast,bool(mapping.get('invert',False)),size)
        if mapping['mode'] in ('binary','two_layers'):
            gray=Image.fromarray(np.where(np.asarray(gray)>=threshold,255,0).astype(np.uint8))
        # Resizing is already complete; nearest-source assignment keeps each
        # brightness anchor attached to its filament when rows are reordered.
        image=gray.convert('RGB')
    # Bounded chunks avoid an image-size × palette-size temporary allocation.
    pixels = np.asarray(image.convert('RGB').resize(size,Image.Resampling.LANCZOS),dtype=np.float32).reshape(-1,3)
    result = np.empty(len(pixels),dtype=np.uint8)
    selections=(mapping or {}).get('selections',{})
    candidates=[i for i in range(len(palette)) if str(i) not in selections]
    if not candidates: raise ValueError('Keep at least one automatically assigned color.')
    anchors=[];owners=[]
    for i in candidates:
        for color in (mapping or {}).get('sources',{}).get(str(i),[palette[i]]):
            anchors.append(color);owners.append(i)
    anchors=np.asarray(anchors,dtype=np.float32)
    perceptual=(mapping or {}).get('color_metric') in ('oklab-v1','oklab-v2') and (mapping or {}).get('mode','detected')=='detected'
    metric_scale=np.array([.7,1.5,1.5]) if (mapping or {}).get('color_metric')=='oklab-v2' else np.array([1.,1.3,1.3])
    if perceptual:
        anchors=perceptual_rgb(anchors)*metric_scale
    for start in range(0,len(pixels),16384):
        chunk=pixels[start:start+16384]
        if perceptual:chunk=perceptual_rgb(chunk)*metric_scale
        diff = chunk[:,None,:]-anchors[None,:,:]
        result[start:start+16384] = np.asarray(owners)[np.argmin((diff*diff).sum(axis=2),axis=1)]
    strength=float((mapping or {}).get('outline_strength',0))
    if not math.isfinite(strength) or not 0<=strength<=1:
        raise ValueError('Outline strength must be between 0 and 1.')
    if strength and (mapping or {}).get('mode','detected')=='detected':
        from PIL import ImageFilter
        # Detect narrow dark ridges, not both sides of every color boundary.
        # Padding avoids wrap-around at the image edges. Painting still wins.
        smooth=image.convert('RGB').resize(size,Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.4))
        lightness=perceptual_rgb(np.asarray(smooth))[:,:,0]
        padded=np.pad(lightness,1,mode='edge')
        ridge=np.zeros_like(lightness)
        h,w=lightness.shape
        for dy,dx in ((0,1),(1,0),(1,1),(1,-1)):
            a=padded[1+dy:1+dy+h,1+dx:1+dx+w]
            b=padded[1-dy:1-dy+h,1-dx:1-dx+w]
            ridge=np.maximum(ridge,np.minimum(a,b)-lightness)
        dark=int(np.argmin(perceptual_rgb(np.asarray([palette[i] for i in candidates]))[:,0]))
        ink=candidates[dark]
        ink_light=perceptual_rgb(palette[ink])[0]
        mask=(ridge> (6-4*strength))&(lightness<65)&(lightness>ink_light+1)
        result[mask.reshape(-1)]=ink
    if selections:
        from region_color import selection_mask
        for index,selection in selections.items():
            result[selection_mask(image,selection,size).reshape(-1)]=int(index)
    # Combined painting overrides automatic and older region assignments without
    # adding another palette entry or height stage. Last paint wins on overlaps.
    if (mapping or {}).get('paint'):
        from region_color import selection_mask
        for entry in sorted(mapping['paint'],key=lambda e:e['order']):
            result[selection_mask(image,entry['selection'],size).reshape(-1)]=entry['stage']
    if mapping and mapping.get('mode')=='two_layers' and np.max(result)<1:
        raise ValueError('No pixels reach the second print layer. Adjust the threshold or invert brightness.')
    return result.reshape(size[1],size[0])

def layer_z(number,layer,first=None):
    first=layer if first is None else first
    return np.where(np.asarray(number)>0,first+(np.asarray(number)-1)*layer,0.)

def border_layers(height,layer):
    if not math.isfinite(height) or height<=0 or not math.isfinite(layer) or layer<=0:
        raise ValueError('Border height above artwork must be greater than zero.')
    return max(1,math.ceil(height/layer-1e-9))

def custom_bands(counts,base,layer,first):
    values=np.asarray(counts,dtype=float)
    if values.ndim!=1 or not len(values) or not np.isfinite(values).all() or np.any(values<1) or np.any(values>10000) or np.any(values!=np.floor(values)):
        raise ValueError('Each color needs a whole number of layers from 1 to 10,000.')
    # Validate the physical inputs using the regular schedule path.
    minimum,_=bands(1,base,0,layer,first)
    if values[0]<minimum[0]:
        raise ValueError(f'The first color needs at least {minimum[0]} layers to maintain the base thickness.')
    ends=np.cumsum(values.astype(int))
    return ends,layer_z(ends,layer,first)

def bands(count, base, depth, layer, first=None):
    first=layer if first is None else first
    if not math.isfinite(first) or first<=0: raise ValueError('First layer height must be positive.')
    if count < 1 or not all(math.isfinite(v) for v in (base,depth,layer)) or min(base,layer) <= 0 or depth < 0:
        raise ValueError('Use a positive base and layer height, and nonnegative depth.')
    base_layers = max(1,1+math.ceil((base-first)/layer-1e-9))
    available = math.floor(depth/layer+1e-9)
    if available < count-1:
        raise ValueError('Increase relief depth: each color needs at least one layer.')
    ends = base_layers + np.rint(np.linspace(0,available,count)).astype(int)
    return ends, layer_z(ends,layer,first)

def bordered_labels(image,palette,size,width,height,border=0,mapping=None):
    if not math.isfinite(border) or border<0 or 2*border>=min(width,height):
        raise ValueError('Border width must be nonnegative and less than half the shorter print dimension.')
    shape=(mapping or {}).get('shape')
    if shape:
        from shapes import frame_image,mask
        if not (mapping or {}).get("framed"):image=frame_image(image,size,width,height,shape)
        if shape.get('kind','Rectangle')!='Rectangle':
            result=labels(image,palette,size,mapping)
            if border:
                result[~mask(size,width,height,shape,border)]=(mapping or {}).get('border_stage',len(palette))
            return result
    if border == 0: return labels(image,palette,size,mapping)
    nx,ny=size
    x=np.linspace(0,width,nx)
    y=np.linspace(0,height,ny)
    xs=np.flatnonzero((x>=border)&(x<=width-border))
    ys=np.flatnonzero((y>=border)&(y<=height-border))
    if len(xs)<2 or len(ys)<2: raise ValueError('Border leaves too little artwork at this detail spacing.')
    result=np.full((ny,nx),(mapping or {}).get('border_stage',len(palette)),dtype=np.uint8)
    result[np.ix_(ys,xs)]=labels(image,palette,(len(xs),len(ys)),mapping)
    return result

def frame_mask(size,width,height,border,shape=None):
    if shape and shape.get("kind","Rectangle")!="Rectangle":
        from shapes import mask
        return ~mask(size,width,height,shape,border)
    nx,ny=size
    x=np.linspace(0,width,nx);y=np.linspace(0,height,ny)
    return ((x<border)|(x>width-border))[None,:] | ((y<border)|(y>height-border))[:,None]

def guide(names, filaments, ends, layer, first=None):
    first=layer if first is None else first
    lines = ['Relief Studio — manual filament swap guide',
             f'First layer: {first:g} mm. Regular layers: {layer:g} mm.',
             'Layer numbers below are 1-based. Change BEFORE printing the specified layer.',
             'Color 3MF contains display materials; STL has no colors. Neither embeds automatic pauses or printer filament slots.',
             'Check the layer preview in your slicer before printing.',
             'Preview assumes opaque colors; translucency and sloped boundaries can alter the result.', '']
    for i,(name,color,end) in enumerate(zip(names,filaments,ends)):
        start = 1 if i == 0 else int(ends[i-1])+1
        from filament_records import filament_label
        identity=filament_label(color) if getattr(color,'filament',None) else 'Custom color'
        lines.append(f'{i+1}. {name} — {identity} ({color}): layers {start}–{int(end)}; start before layer {start}, whose top Z is {float(layer_z(start,layer,first)):.3f} mm. Previous layer top: {float(layer_z(start-1,layer,first)):.3f} mm.')
    return '\n'.join(lines)+'\n'







def _detect_balanced(image, count):
    if not 2 <= count <= 16:
        raise ValueError('Choose 2 to 16 colors.')
    small=image.convert('RGB').copy()
    small.thumbnail((512,512))
    # Build a bounded set of representative colors without merging all dark
    # shades using a fixed RGB radius. That used to erase shaded subjects.
    pixels=np.asarray(small,dtype=np.uint8).reshape(-1,3)
    bins=(pixels[:,0].astype(np.int32)//16)*256+(pixels[:,1].astype(np.int32)//16)*16+pixels[:,2]//16
    totals=np.bincount(bins,minlength=4096)
    means=np.stack([np.bincount(bins,weights=pixels[:,c],minlength=4096) for c in range(3)],axis=1)
    present=np.flatnonzero(totals)
    groups=[(int(totals[i]),means[i]/totals[i]) for i in present]
    # Near-white variants still share a slot instead of spending several
    # filament stages on visually interchangeable whites.
    whites=[(w,c) for w,c in groups if c.min()>=220 and np.ptp(c)<=25]
    groups=[(w,c) for w,c in groups if not (c.min()>=220 and np.ptp(c)<=25)]
    if whites:
        total=sum(w for w,c in whites)
        groups.append((total,sum(w*c for w,c in whites)/total))
    groups.sort(key=lambda item:(-item[0],tuple(item[1])))
    weights=np.array([w for w,c in groups],dtype=float)
    rgb=np.array([c for w,c in groups])
    lab=perceptual_rgb(rgb)*np.array([1.,1.3,1.3])
    # Avoid an N x N x 3 allocation on photographs with many occupied bins.
    lab=lab.astype(np.float32)
    norm=(lab*lab).sum(axis=1)
    distances=np.maximum(norm[:,None]+norm[None,:]-2*(lab@lab.T),0)
    # Choose the color that reduces error over the whole image, rather than
    # giving rare hue families a fixed bonus. Slightly softened area weights
    # retain accents without letting tiny cyan outlines displace large greens.
    importance=weights**.8
    selected=[0]
    # Seed text/eye highlights when supported by real pixels, rather than
    # allowing their small area to disappear into a midtone.
    light=perceptual_rgb(rgb)[:,0]
    highlights=np.flatnonzero((light>=85)&(np.ptp(rgb,axis=1)<65)&(weights>=weights.sum()*.0005))
    if len(highlights) and light[0]<75:
        selected.append(int(highlights[np.argmax(weights[highlights])]))
    nearest=distances[:,selected].min(axis=1)
    while len(selected)<min(count,len(groups)):
        gains=(np.maximum(nearest[:,None]-distances,0)*importance[:,None]).sum(axis=0)
        gains[selected]=-1
        choice=int(np.argmax(gains))
        if nearest[choice]<1.: break
        selected.append(choice)
        nearest=np.minimum(nearest,distances[:,choice])
    # Refine representatives for this requested count; palettes need not be
    # nested when the number of stages changes.
    centers=rgb[selected].copy()
    for _ in range(16):
        center_lab=perceptual_rgb(centers)*np.array([1.,1.3,1.3])
        owner=((lab[:,None,:]-center_lab[None,:,:])**2).sum(axis=2).argmin(axis=1)
        updated=centers.copy()
        for j in range(len(centers)):
            mask=owner==j
            if mask.any():
                updated[j]=np.average(rgb[mask],axis=0,weights=weights[mask])
        if np.max(np.abs(updated-centers))<.1: break
        centers=updated
    colors=list(dict.fromkeys(tuple(int(v) for v in np.rint(c)) for c in centers))
    return sorted(colors,key=lambda c:.2126*c[0]+.7152*c[1]+.0722*c[2])
