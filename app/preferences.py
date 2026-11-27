"""Portable preferences beside the app; no image data or printer credentials."""
import json
import os
import tempfile
import sys
from pathlib import Path

DEFAULT_PATH=(Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent)/'preferences.json'

def read_preferences(path=DEFAULT_PATH):
    try:
        data=json.loads(Path(path).read_text(encoding='utf-8'))
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError): return {}

def write_preferences(data,path=DEFAULT_PATH):
    path=Path(path)
    fd,temp=tempfile.mkstemp(dir=path.parent,suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as file:
            json.dump(data,file,indent=2)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp): os.unlink(temp)
