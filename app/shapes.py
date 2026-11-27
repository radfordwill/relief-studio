"""Convex print footprints, image framing, and closed structured surface grids."""
import math
import numpy as np
from PIL import Image

KINDS=('Rectangle','Circle','Oval','Rounded rectangle')

def validate_shape(shape,width,height):
    shape=shape or {}
    if not isinstance(shape,dict) or shape.get('kind','Rectangle') not in KINDS:raise ValueError('Unknown relief shape.')
    for key,default,lo,hi in [('zoom',1,1,8),('x',0,-1,1),('y',0,-1,1),('radius',10,0,10000)]:
        value=shape.get(key,default)
        if not isinstance(value,(float,int)) or not math.isfinite(value) or not lo<=value<=hi:raise ValueError('Invalid shape framing or corner radius.')
    if shape.get('kind')=='Circle' and abs(width-height)>1e-6:raise ValueError('A circle needs equal width and height. Use Shape / image framing to set its diameter.')
    if shape.get('kind')=='Rounded rectangle' and not 0<shape.get('radius',10)<=min(width,height)/2:raise ValueError('Corner radius must be positive and at most half the shorter dimension.')

def contains(x,y,width,height,shape,inset=0):
    kind=(shape or {}).get('kind','Rectangle')
    a=width/2-inset;b=height/2-inset
    if min(a,b)<=0:return np.zeros(np.broadcast(x,y).shape,dtype=bool)
    x=np.abs(x-width/2);y=np.abs(y-height/2)
    if kind in ('Circle','Oval'):return (x/a)**2+(y/b)**2<=1+1e-10
    r=max(0,(shape or {}).get('radius',10)-inset) if kind=='Rounded rectangle' else 0
    qx=np.maximum(x-(a-r),0);qy=np.maximum(y-(b-r),0)
    return (x<=a+1e-10)&(y<=b+1e-10)&(qx*qx+qy*qy<=r*r+1e-10)

def mask(size,width,height,shape,inset=0):
    x,y=np.meshgrid(np.linspace(0,width,size[0]),np.linspace(0,height,size[1]))
    return contains(x,y,width,height,shape,inset)

def frame_image(image,size,width,height,shape):
    shape=shape or {};validate_shape(shape,width,height)
    if shape.get('kind','Rectangle')=='Rectangle' and shape.get('zoom',1)==1 and not shape.get('x',0) and not shape.get('y',0):
        return image.resize(size,Image.Resampling.LANCZOS)
    # Cover the print bounds without stretching; offsets run over available crop.
    aspect=width/height; iw,ih=image.size
    cw=min(iw,ih*aspect)/shape.get('zoom',1);ch=cw/aspect
    left=(iw-cw)*(1-shape.get('x',0))/2;top=(ih-ch)*(1-shape.get('y',0))/2
    return image.resize(size,Image.Resampling.LANCZOS,box=(left,top,left+cw,top+ch))

def cut_preview(image,width,height,shape):
    if (shape or {}).get('kind','Rectangle')=='Rectangle':return image
    out=image.convert('RGBA');out.putalpha(Image.fromarray((mask(image.size,width,height,shape)*255).astype('uint8')))
    return out

def warp_grid(nx,ny,width,height,shape):
    # A one-to-one radial map keeps the rectangular grid's connectivity, while
    # every boundary vertex lies on the requested smooth convex outline.
    if min(nx,ny)<3:raise ValueError('Reduce detail spacing: shaped reliefs need at least three samples per axis.')
    u=np.linspace(-1,1,nx);v=np.linspace(-1,1,ny)
    u[np.argmin(abs(u))]=0;v[np.argmin(abs(v))]=0
    u,v=np.meshgrid(u,v);t=np.maximum(abs(u),abs(v));safe=np.where(t>0,t,1)
    bx=u/safe*width/2;by=v/safe*height/2
    kind=shape.get('kind','Rectangle')
    if kind in ('Circle','Oval'):
        denom=np.sqrt((bx/(width/2))**2+(by/(height/2))**2)
        factor=1/np.where(denom>0,denom,1)
    else:
        r=shape['radius'];cx=width/2-r;cy=height/2-r
        px=abs(bx);py=abs(by);a=px*px+py*py;dot=px*cx+py*cy
        factor=(dot+np.sqrt(np.maximum(0,dot*dot-a*(cx*cx+cy*cy-r*r))))/np.where(a>0,a,1)
        factor=np.where((px>cx)&(py>cy),factor,1)
    return width/2+u*width/2*factor,height/2+v*height/2*factor


def detection_image(image,settings):
    shape=settings.get('shape')
    if not shape or shape.get('kind','Rectangle')=='Rectangle':return image
    small=image.copy();small.thumbnail((512,512))
    visible=mask(small.size,settings['width'],settings['height'],shape)
    pixels=np.asarray(small.convert('RGB'))[visible]
    # Deterministic packed samples omit hidden corners from palette statistics.
    n=max(1,int(np.sqrt(len(pixels))))
    ids=np.linspace(0,len(pixels)-1,n*n).astype(int)
    return Image.fromarray(pixels[ids].reshape(n,n,3))
