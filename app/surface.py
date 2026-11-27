"""Brightness texture bounded by the existing filament change heights."""
import numpy as np
from relief import heightmap

def sculpt_options(options):
    enabled=options.get('sculpt_enabled',False)
    if type(enabled)!=bool:raise ValueError('Invalid sculpted relief option.')
    depth=float(options.get('sculpt_depth',.5));smooth=float(options.get('sculpt_smooth',1))
    if not np.isfinite(depth) or not 0<=depth<=20:raise ValueError('Sculpt depth must be 0 to 20 mm.')
    if not np.isfinite(smooth) or not 0<=smooth<=10:raise ValueError('Contour smoothing must be 0 to 10 mm.')
    return enabled,depth,smooth

def color_surface(image,ids,settings,snapshot):
    layer,_,heights,_,colors,_,options=snapshot
    amount=float(options.get('surface_detail',0))
    if not np.isfinite(amount) or not 0<=amount<=1:raise ValueError('Surface detail must be 0 to 1.')
    surface=np.asarray(heights)[ids].copy()
    sculpt,depth,smooth=sculpt_options(options)
    if not sculpt and amount==0:return surface
    if sculpt and depth==0:return surface
    from shapes import frame_image
    if not options.get('mapping',{}).get('framed'):image=frame_image(image,ids.shape[::-1],settings['width'],settings['height'],settings.get('shape'))
    tone=np.asarray(heightmap(image,settings['contrast'],settings['invert'],ids.shape[::-1]),float)
    if sculpt and smooth>0:
        from PIL import Image,ImageFilter
        # Physical radius gives comparable contours in coarse previews and exports.
        pitch=(settings['width']/max(1,ids.shape[1]-1)+settings['height']/max(1,ids.shape[0]-1))/2
        tone=np.asarray(Image.fromarray(np.uint8(np.clip(tone,0,255))).filter(ImageFilter.GaussianBlur(smooth/pitch)),float)/255
    last=len(colors)-int(bool(options['border']) and not options.get('border_merged',False))
    frame=np.zeros_like(ids,dtype=bool)
    if options.get('border_merged'):
        from colors import frame_mask
        frame=frame_mask(ids.shape[::-1],settings['width'],settings['height'],options['border'],settings.get('shape'))
    for stage in range(1,last):
        mask=(ids==stage)&~frame
        if not mask.any():continue
        values=tone[mask]
        low,high=np.percentile(values,[2,98]) if sculpt else (values.min(),values.max())
        span=high-low
        if span==0:continue
        normalized=np.clip((values-low)/span,0,1)
        available=max(0,heights[stage]-heights[stage-1]-layer)
        excursion=min(depth,available) if sculpt else amount*available
        value=heights[stage]-(1-normalized)*excursion
        surface[mask]=options['first']+layer*np.rint((value-options['first'])/layer)
    return surface

