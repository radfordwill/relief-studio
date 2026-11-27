"""Source-image color selections shared by previews and mesh exports."""
from collections import deque
import math
import numpy as np
from PIL import Image

def merge_rows(rows,source,target,counts):
    """Merge plain saved rows, retaining source anchors and surviving peak heights."""
    from copy import deepcopy
    rows=deepcopy(rows);counts=list(map(int,counts))
    origin=rows[source];destination=rows[target]
    order=1+max((e['order'] for r in rows for e in r.get('paint',[])),default=-1)
    paint=destination.get('paint',[])+origin.get('paint',[])
    if 'selection' in origin:paint.append(dict(selection=origin['selection'],order=order))
    else:
        anchors=origin.get('sources',[origin['source']])
        if 'selection' in destination:
            paint.append(dict(selection=destination.pop('selection'),order=order+1))
            destination['sources']=anchors
        else:destination['sources']=destination.get('sources',[destination['source']])+anchors
    destination['paint']=paint
    if source+1<len(rows):counts[source+1]+=counts[source]
    rows.pop(source);counts.pop(source)
    for row,count in zip(rows,counts):row['layers']=str(count)
    return rows

def validate_selection(selection):
    if not isinstance(selection,dict): raise ValueError('Invalid color selection.')
    if 'mask_png' in selection:
        from connected_height import decode_mask
        decode_mask(selection)
        return selection
    point=selection.get('point',[])
    if len(point)!=2 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in point):
        raise ValueError('Invalid selection position.')
    tolerance=selection.get('tolerance')
    if not isinstance(tolerance,(int,float)) or not math.isfinite(tolerance) or not 0<=tolerance<=255:
        raise ValueError('Color tolerance must be between 0 and 255.')
    if selection.get('scope') not in ('all','connected'): raise ValueError('Invalid selection scope.')
    return selection

def selection_mask(image,selection,size=None):
    if isinstance(selection,dict) and 'mask_png' in selection:
        from connected_height import decode_mask
        mask=decode_mask(selection)
        return np.asarray(mask.resize(size or image.size,Image.Resampling.NEAREST),dtype=bool)
    validate_selection(selection)
    pixels=np.asarray(image.convert('RGB'),dtype=np.int16)
    h,w=pixels.shape[:2]
    x=min(w-1,round(selection['point'][0]*(w-1)))
    y=min(h-1,round(selection['point'][1]*(h-1)))
    mask=np.max(np.abs(pixels-pixels[y,x]),axis=2)<=selection['tolerance']
    if selection['scope']=='connected':
        selected=np.zeros_like(mask)
        queue=deque([(x,y)]);selected[y,x]=True
        while queue:
            cx,cy=queue.popleft()
            for nx,ny in ((cx-1,cy),(cx+1,cy),(cx,cy-1),(cx,cy+1)):
                if 0<=nx<w and 0<=ny<h and mask[ny,nx] and not selected[ny,nx]:
                    selected[ny,nx]=True;queue.append((nx,ny))
        mask=selected
    if size and size!=(w,h):
        mask=np.asarray(Image.fromarray(mask).resize(size,Image.Resampling.NEAREST),dtype=bool)
    return mask
