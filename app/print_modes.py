"""Brightness-based filament scales and explicit two-layer schedules."""
import math
import numpy as np
from PIL import ImageColor

MODES = {
    'Detected image colors':'detected',
    'Grayscale bands':'grayscale',
    'Custom color scale':'scale',
    'Black & white — two heights':'binary',
    'Black & white — exactly two print layers':'two_layers',
}

def mode_palette(mode,count,start='#000000',end='#ffffff'):
    if mode not in MODES.values():raise ValueError('Unknown print mode.')
    if mode in ('binary','two_layers'):count=2
    if not 2<=count<=16:raise ValueError('Choose 2 to 16 stages.')
    sources=[(int(n),)*3 for n in np.rint(np.linspace(0,255,count))]
    a,b=(np.array(ImageColor.getrgb(c)) for c in (start,end))
    if mode!='scale':a,b=np.array([0,0,0]),np.array([255,255,255])
    colors=['#%02x%02x%02x'%tuple(np.rint(a*(1-t)+b*t).astype(int)) for t in np.linspace(0,1,count)]
    return sources,colors

def validate_mapping(mapping):
    if mapping.get('mode','detected') not in MODES.values():raise ValueError('Unknown print mode.')
    if mapping.get('mode','detected')=='detected':return 128.,1.
    threshold=float(mapping.get('threshold',128));contrast=float(mapping.get('contrast',1))
    if not math.isfinite(threshold) or not 0<=threshold<=255:raise ValueError('Threshold must be between 0 and 255.')
    if not math.isfinite(contrast) or not 0<=contrast<=10:raise ValueError('Tone contrast must be between 0 and 10.')
    return threshold,contrast

def two_layer_schedule(layer,first):
    if not all(math.isfinite(x) and x>0 for x in (layer,first)):raise ValueError('Layer heights must be positive.')
    return np.array([1,2]),np.array([first,first+layer])
