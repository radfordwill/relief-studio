"""Resolve installed Creality Print presets without a prepared project."""
import json
import os
from pathlib import Path

SKIP = {'name','type','from','instantiation','inherits','setting_id','filament_id','version',
        'compatible_printers','compatible_printers_condition','compatible_prints','compatible_prints_condition',
        'description','default_filament_colour'}

def bundled_profiles():
    return Path(__file__).resolve().parent/'bundled_profiles'/'Creality'

def find_installed_profiles():
    base = Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Creality'
    candidates = sorted(base.glob('Creality Print*/resources/profiles/Creality'),reverse=True)
    return candidates[0] if candidates else None

def find_profiles():
    bundled=bundled_profiles()
    return bundled if bundled.is_dir() else find_installed_profiles()

class Profiles:
    def __init__(self,root):
        self.root = Path(root)
        self.entries = {}
        for kind in ('machine','process','filament'):
            for file in (self.root/kind).glob('*.json'):
                data = json.loads(file.read_text(encoding='utf-8-sig'))
                self.entries[(kind,data.get('name',file.stem))] = data
        if not self.entries: raise ValueError('Choose the Creality folder containing machine, process and filament folders.')

    def resolve(self,kind,name,chain=()):
        key = (kind,name)
        if key in chain: raise ValueError('Circular preset inheritance.')
        if key not in self.entries: raise ValueError(f'Missing installed preset: {name}')
        data = self.entries[key]
        parent = data.get('inherits')
        result = self.resolve(kind,parent,chain+(key,)) if parent else {}
        return dict(result,**data)

    def printers(self):
        result = []
        for (kind,name),data in self.entries.items():
            if kind != 'machine' or str(data.get('instantiation')).lower() != 'true': continue
            resolved = self.resolve(kind,name)
            if (str(resolved.get('multicolor_method')) == '1' or str(resolved.get('single_extruder_multi_material')) == '1') and len(resolved.get('nozzle_diameter',[])) == 1 and resolved.get('change_filament_gcode'):
                result.append(name)
        return sorted(result)

    def materials(self,printer):
        result = []
        for (kind,name),data in self.entries.items():
            if kind != 'filament' or str(data.get('instantiation')).lower() != 'true': continue
            compatible = self.resolve(kind,name).get('compatible_printers',[])
            if printer in compatible: result.append(name)
        return sorted(result)

    def settings(self,printer,material,count,layer):
        if printer not in self.printers(): raise ValueError('Select a single-nozzle CFS-enabled printer profile.')
        if material not in self.materials(printer): raise ValueError('Select a material profile compatible with this printer.')
        machine = self.resolve('machine',printer)
        process_name = machine['default_print_profile']
        process = self.resolve('process',process_name)
        filament = self.resolve('filament',material)
        minimum = machine.get('min_layer_height',.08)
        if isinstance(minimum,list): minimum = minimum[0]
        if layer < float(minimum): raise ValueError(f'This profile requires a layer height of at least {minimum} mm.')
        settings = {k:v for source in (machine,process) for k,v in source.items() if k not in SKIP}
        for key,value in filament.items():
            if key in SKIP: continue
            # Creality's on-disk filament presets use scalar shorthand; project
            # settings require one value for each project filament slot.
            if isinstance(value,list):
                if len(value) != 1: raise ValueError(f'Unsupported material preset field: {key}')
                value = value[0]
            settings[key] = [value for _ in range(count)]
        for key in ('printable_area','bed_exclude_area'):
            if isinstance(settings.get(key),str): settings[key] = settings[key].split(',')
        settings.update(printer_settings_id=printer,print_settings_id=process_name,
                        filament_settings_id=[material]*count,filament_colour=['#FFFFFF']*count,
                        filament_ids=[filament.get('filament_id','')]*count,
                        _relief_template_application='Creality_Print V7.0.0',manual_filament_change='0')
        return settings
