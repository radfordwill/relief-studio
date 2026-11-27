"""Portable known-filament identity, swatch and measured/published TD."""
import math
import re
from copy import deepcopy

def normalize_hex(value):
    value=value.strip()
    if not value.startswith('#'):value='#'+value
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',value):raise ValueError('Enter six hex digits, for example #FFCC00.')
    return value.upper()

def validate_filament(record):
    if not isinstance(record,dict):raise ValueError('Invalid filament record.')
    for key in ('brand','product','material','name','source'):
        if not isinstance(record.get(key),str) or not record[key].strip():raise ValueError(f'Enter the filament {key}.')
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',record.get('color','')):raise ValueError('Use a six-digit hex color.')
    td=record.get('td')
    if td is not None and (isinstance(td,bool) or not isinstance(td,(int,float)) or not math.isfinite(td) or td<=0):
        raise ValueError('TD must be a finite number greater than zero, in mm.')
    return record

class FilamentColor(str):
    def __new__(cls,color,record=None):
        value=super().__new__(cls,color)
        if record is not None:
            validate_filament(record)
            if record['color'].lower()!=color.lower():raise ValueError('Filament record and assigned hex color differ.')
        value.filament=deepcopy(record)
        return value

def filament_key(color):
    record=getattr(color,'filament',None)
    if record is None:return ('swatch',color.lower())
    return ('known',record.get('catalog_id') or record.get('record_id') or '',
            *(record[k].strip().casefold() for k in ('brand','product','material','name')),
            color.lower(),record.get('td'))

def same_filament(a,b):return filament_key(a)==filament_key(b)

def filament_label(color):
    r=getattr(color,'filament',None)
    if not r:return 'Custom swatch · no TD assigned'
    product=r.get('product','').strip()
    if product.casefold()=='not specified in source':product=''
    return f"{' '.join(filter(None,(r['brand'],product)))} · {r['name']} · {td_label(r)}"

def td_label(record):
    td=record.get('td')
    return f'TD {td:g} mm' if td is not None else 'TD unknown'

def assignment_label(color):
    r=getattr(color,'filament',None)
    return f"{r['name']}\n{td_label(r)}" if r else 'Assign color'
