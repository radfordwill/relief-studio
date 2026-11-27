"""User-managed filament records. No assumed or fabricated published TD values."""
import json
import os
import tempfile
from pathlib import Path
from preferences import DEFAULT_PATH
from filament_records import validate_filament

DEFAULT_LIBRARY=DEFAULT_PATH.with_name('filament-library.json')
DEFAULT_CATALOG=Path(__file__).resolve().parent/'filament_catalog.json'

def is_personal(record):
    return bool(record.get('personal',not bool(record.get('catalog_id'))))

def duplicate_record(record,records):
    """Independent personal identity; never override the source catalog entry."""
    from copy import deepcopy
    import uuid
    copy=deepcopy(validate_filament(record))
    for key in ('catalog_id','record_id','imported_profile'):copy.pop(key,None)
    names={r['name'].casefold() for r in records}
    base=record['name']+' (copy)';name=base;number=2
    while name.casefold() in names:
        name=f'{base} {number}';number+=1
    copy.update(name=name,record_id=str(uuid.uuid4()),personal=True)
    return copy

def personal_suggestions(records,target,preferred_td=None,limit=5):
    from PIL import ImageColor
    import math
    if preferred_td is not None and (not math.isfinite(preferred_td) or preferred_td<=0):
        raise ValueError('Preferred TD must be greater than zero.')
    rgb=ImageColor.getrgb(target) if isinstance(target,str) else target
    def rank(record):
        color=ImageColor.getrgb(record['color'])
        distance=sum((a-b)**2 for a,b in zip(rgb,color))
        td_distance=(abs(record['td']-preferred_td) if record.get('td') is not None else float('inf')) if preferred_td is not None else 0
        return distance,td_distance,record['brand'].casefold(),record['name'].casefold()
    return sorted((r for r in records if is_personal(r)),key=rank)[:limit]

def read_records(path):
    path=Path(path)
    if not path.exists():return []
    data=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('filaments'),list):
        raise ValueError('Invalid filament library file.')
    return [dict(validate_filament(r)) for r in data['filaments']]

def record_key(record):
    if record.get('catalog_id'):return ('catalog',record['catalog_id'])
    return ('manual',*(record[k].strip().casefold() for k in ('brand','product','material','name')),record['color'].lower())

def load_library(path=DEFAULT_LIBRARY,catalog_path=None):
    # Explicit paths are independent libraries unless a catalog is supplied.
    if catalog_path is None and Path(path)==DEFAULT_LIBRARY:catalog_path=DEFAULT_CATALOG
    bundled=read_records(catalog_path) if catalog_path is not None else []
    user=read_records(path)
    merged={record_key(r):r for r in bundled}
    manual=[]
    for record in user:
        if record.get('catalog_id'):merged[record_key(record)]=record
        else:manual.append(record)
    return sorted([*merged.values(),*manual],key=lambda r:(not is_personal(r),r['brand'].casefold(),r['name'].casefold(),r['material'].casefold()))

def convert_profiles(data,source_name):
    if not isinstance(data,dict) or not isinstance(data.get('Filaments'),list):
        raise ValueError('Expected a Filaments list in the supplied JSON.')
    records=[];seen=set()
    for index,row in enumerate(data['Filaments'],1):
        if not isinstance(row,dict):raise ValueError(f'Filament {index} is not an object.')
        identifier=row.get('uuid')
        if not isinstance(identifier,str) or not identifier.strip() or identifier in seen:
            raise ValueError(f'Filament {index} has a missing or duplicate UUID.')
        seen.add(identifier)
        record=dict(brand=row.get('Brand'),product='Not specified in source',
                    material=row.get('Type'),name=row.get('Name'),color=row.get('Color'),
                    td=row.get('Transmissivity'),catalog_id=identifier,
                    source=f'User-supplied {source_name}; Transmissivity imported as TD (mm). Not independently verified.',
                    imported_profile=dict(row))
        if any(key.startswith('Secondary_') for key in row):
            record['source']+=' Secondary-color data retained; preview uses primary color only.'
        try:validate_filament(record)
        except ValueError as error:raise ValueError(f'Filament {index}: {error}') from error
        records.append(record)
    return records

def save_library(records,path=DEFAULT_LIBRARY):
    records=[dict(validate_filament(r)) for r in records]
    path=Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent,suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            json.dump(dict(version=1,filaments=records),stream,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def export_personal(destination,path=DEFAULT_LIBRARY):
    if Path(destination).resolve()==Path(path).resolve():raise ValueError('Choose a different file for the exported copy.')
    records=[r for r in read_records(path) if is_personal(r)]
    save_library(records,destination)
    return len(records)

def import_personal(source,path=DEFAULT_LIBRARY):
    """Validate first, preserve existing personal edits, back up before merging."""
    from copy import deepcopy
    import shutil,uuid
    incoming=[r for r in read_records(source) if is_personal(r)]
    if not incoming:raise ValueError('This file contains no personal filament entries.')
    existing=read_records(path)
    def identity(r):return ('record',r['record_id']) if r.get('record_id') else record_key(r)
    merged={identity(r):deepcopy(r) for r in existing}
    added=skipped=0
    for record in incoming:
        key=identity(record)
        if key in merged and is_personal(merged[key]):skipped+=1;continue
        merged[key]=deepcopy(record);added+=1
    if added:
        path=Path(path)
        if path.exists():shutil.copy2(path,path.with_name(path.name+'.before-import-'+uuid.uuid4().hex[:8]+'.bak'))
        save_library(list(merged.values()),path)
    return added,skipped
