"""Portable .relief project: JSON settings and the embedded source PNG."""
import io
import json
import os
import tempfile
import zipfile
import math
from pathlib import Path
from PIL import Image
from relief import dimensions

def validate_project(data):
    if not isinstance(data,dict) or data.get('version')!=1:
        raise ValueError('Unsupported Relief Studio project version.')
    def geometry(s):
        for key in ('width','height','pitch','base','depth','contrast'):
            if not isinstance(s.get(key),(float,int)) or not math.isfinite(s[key]): raise ValueError('Invalid project dimensions.')
        dimensions(s['width'],s['height'],s['pitch'])
        from shapes import validate_shape
        validate_shape(s.get('shape'),s['width'],s['height'])
        if s['base']<=0 or s['depth']<0 or not 0<=s['contrast']<=10: raise ValueError('Invalid relief settings.')
    geometry(data['settings'])
    color=data.get('color')
    if color is not None:
        import re
        geometry(color['settings'])
        from filament_records import FilamentColor
        FilamentColor(color['border_color'],color.get('border_filament'))
        if type(color.get('border_combined',False))!=bool:raise ValueError('Invalid border combination option.')
        if color.get('color_metric','rgb') not in ('rgb','oklab-v1','oklab-v2'):raise ValueError('Unsupported color matching method.')
        outline=float(color.get('outline_strength',0))
        if not math.isfinite(outline) or not 0<=outline<=1:raise ValueError('Invalid outline strength.')
        if color.get('palette_style','Balanced shading') not in ('Balanced shading','Preserve vivid accents'):raise ValueError('Invalid palette style.')
        detail=float(color.get('surface_detail',0))
        if not math.isfinite(detail) or not 0<=detail<=1:raise ValueError('Invalid surface detail.')
        from surface import sculpt_options
        sculpt_options(color)
        compact=color.get('compact_options',{})
        if compact:
            pitch=float(compact['pitch']);texture=float(compact['texture'])
            if not math.isfinite(pitch) or pitch<=0 or not math.isfinite(texture) or not 0<=texture<=1:
                raise ValueError('Invalid compact relief settings.')
            if any(type(i)!=int or not 0<=i<16 for i in compact['anchors']):raise ValueError('Invalid nesting stages.')
        if not 2<=int(color['count'])<=16 or not 1<=len(color['rows'])<=16: raise ValueError('Invalid saved palette.')
        for row in color['rows']:
            FilamentColor(row['color'],row.get('filament'))
            if 'sources' in row:
                if not isinstance(row['sources'],list) or not 1<=len(row['sources'])<=256:raise ValueError('Invalid combined source colors.')
                for anchor in row['sources']:
                    if len(anchor)!=3 or any(type(c)!=int or not 0<=c<=255 for c in anchor):raise ValueError('Invalid combined source color.')
            from region_color import validate_selection
            for entry in row.get('paint',[]):
                validate_selection(entry['selection'])
                if type(entry['order'])!=int or entry['order']<0:raise ValueError('Invalid paint order.')
                if color.get('mode','detected')!='detected':raise ValueError('Combined painting requires detected-color mode.')
            if 'selection' in row:
                from region_color import validate_selection
                validate_selection(row['selection'])
                if color.get('mode','detected')!='detected':raise ValueError('Manual selections require detected-color mode.')
            if len(row['source'])!=3 or any(type(c)!=int or not 0<=c<=255 for c in row['source']): raise ValueError('Invalid source color.')
            if not re.fullmatch('#[0-9a-fA-F]{6}',row['color']): raise ValueError('Invalid filament color.')
            if not isinstance(row['name'],str): raise ValueError('Invalid filament name.')
        if all('selection' in row for row in color['rows']):raise ValueError('Keep one automatically assigned color.')
        for field in ('layer','first_layer','infill','border_width','border_height'):
            value=float(color[field])
            if not math.isfinite(value): raise ValueError('Invalid saved process option.')
        if float(color['layer'])<=0 or float(color['first_layer'])<=0 or not 0<=float(color['infill'])<=100: raise ValueError('Invalid process settings.')
        if not re.fullmatch('#[0-9a-fA-F]{6}',color['border_color']): raise ValueError('Invalid border color.')
        from colors import bands,custom_bands,border_layers
        from print_modes import validate_mapping,two_layer_schedule
        mode=color.get('mode','detected')
        validate_mapping(dict(mode=mode,threshold=color.get('threshold',128),contrast=color.get('tone_contrast',1)))
        for field in ('scale_start','scale_end'):
            if not re.fullmatch('#[0-9a-fA-F]{6}',color.get(field,'#000000')):raise ValueError('Invalid color-scale endpoint.')
        if mode in ('binary','two_layers') and (int(color['count'])!=2 or len(color['rows'])!=2):
            raise ValueError('Black-and-white modes require two stages.')
        if mode=='two_layers':
            if color['border_enabled']:raise ValueError('Exactly two print layers cannot include an additional border stage.')
            two_layer_schedule(float(color['layer']),float(color['first_layer']))
        elif color.get('custom_layers'):
            custom_bands([float(r['layers']) for r in color['rows']],color['settings']['base'],float(color['layer']),float(color['first_layer']))
        else:
            bands(len(color['rows']),color['settings']['base'],color['settings']['depth'],float(color['layer']),float(color['first_layer']))
        if color['border_enabled']:
            width=float(color['border_width'])
            if not 0<width<min(color['settings']['width'],color['settings']['height'])/2:raise ValueError('Invalid border width.')
            border_layers(float(color['border_height']),float(color['layer']))
    return data

def save_project(path,image,data):
    validate_project(data)
    path=Path(path)
    fd,temp=tempfile.mkstemp(dir=path.parent,suffix='.relief')
    os.close(fd)
    try:
        buffer=io.BytesIO();image.save(buffer,format='PNG')
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('project.json',json.dumps(data,ensure_ascii=False))
            z.writestr('source.png',buffer.getvalue())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def load_project(path):
    with zipfile.ZipFile(path) as z:
        if z.getinfo('project.json').file_size>8_000_000 or z.getinfo('source.png').file_size>100_000_000:
            raise ValueError('Project is too large.')
        data=validate_project(json.loads(z.read('project.json')))
        with Image.open(io.BytesIO(z.read('source.png'))) as image:
            image.load()
            return image.convert('RGB'),data
