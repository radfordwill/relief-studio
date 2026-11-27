"""Frozen connected print-color masks for independent raised stages."""
import base64
import io
from collections import deque
import numpy as np
from PIL import Image

def connected_mask(ids,colors,point):
    h,w=ids.shape;x=min(w-1,max(0,round(point[0]*(w-1))));y=min(h-1,max(0,round(point[1]*(h-1))))
    from filament_records import same_filament
    chosen=colors[int(ids[y,x])]
    same=np.array([same_filament(c,chosen) for c in colors])[ids]
    mask=np.zeros_like(same);mask[y,x]=True;queue=deque([(x,y)])
    while queue:
        x,y=queue.popleft()
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                nx,ny=x+dx,y+dy
                if 0<=nx<w and 0<=ny<h and same[ny,nx] and not mask[ny,nx]:
                    mask[ny,nx]=True;queue.append((nx,ny))
    return mask,chosen

def encode_mask(mask):
    buffer=io.BytesIO();Image.fromarray(np.asarray(mask,dtype=bool)).save(buffer,format='PNG')
    return dict(mask_png=base64.b64encode(buffer.getvalue()).decode('ascii'))

def decode_mask(selection):
    value=selection.get('mask_png')
    if not isinstance(value,str) or len(value)>250_000:raise ValueError('Invalid connected-area mask.')
    try:
        data=base64.b64decode(value,validate=True)
        with Image.open(io.BytesIO(data)) as image:
            if image.format!='PNG' or image.mode!='1' or image.width*image.height>1_100_000:raise ValueError('Invalid size or format for connected-area mask.')
            return image.convert('1').copy()
    except Exception as error:raise ValueError('Invalid connected-area mask.') from error

def stage_counts(ends,count,extra):
    if type(extra)!=int or not 1<=extra<=10000:raise ValueError('Choose 1 to 10,000 added layers.')
    counts=np.diff(np.r_[0,ends[:count]]).astype(int).tolist()+[extra]
    if any(n>10000 for n in counts):raise ValueError('An existing stage exceeds 10,000 layers.')
    return counts
