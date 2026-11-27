"""Read Creator 5 Pro presets from the user's installed Flash Studio."""
import os,json,math
from pathlib import Path
from creality_profiles import Profiles,SKIP
TARGET='Flash Studio / Creator 5 Pro'

def find_profiles():
    for base in (Path(os.environ.get('ProgramFiles','C:/Program Files')),Path(os.environ.get('LOCALAPPDATA',''))/'Programs'):
        for candidate in (base/'Flashforge'/'Orca-Flashforge'/'resources'/'profiles'/'Flashforge',base/'Flashforge'/'Flash Studio'/'resources'/'profiles'/'Flashforge'):
            if candidate.is_dir():return candidate
    return None

class FlashProfiles(Profiles):
    def __init__(self,root):
        super().__init__(root)
        library=self.root.parent/'OrcaFilamentLibrary'/'filament'
        for path in library.rglob('*.json'):
            data=json.loads(path.read_text(encoding='utf-8-sig'))
            self.entries.setdefault(('filament',data.get('name',path.stem)),data)
    def printers(self):
        result=[]
        for (kind,name),data in self.entries.items():
            if kind!='machine' or str(data.get('instantiation')).lower()!='true':continue
            machine=self.resolve(kind,name)
            if machine.get('printer_model')=='Flashforge Creator 5 Pro' and len(machine.get('nozzle_diameter',[]))==4:result.append(name)
        return sorted(result)
    def materials(self,printer):
        result=[]
        for (kind,name),data in self.entries.items():
            if kind!='filament' or str(data.get('instantiation')).lower()!='true':continue
            if printer in data.get('compatible_printers',[]):
                self.resolve(kind,name)
                result.append(name)
        return sorted(result)
    def settings(self,printer,material,count,layer,first=.2):
        if not 1<=count<=4:raise ValueError('Creator 5 Pro supports four toolheads. Use at most four unique filament colors, including the border. Reusing a filament in several stages does not add a toolhead.')
        if printer not in self.printers():raise ValueError('Select a Creator 5 Pro printer preset.')
        if material not in self.materials(printer):raise ValueError('Select a compatible Flash Studio material preset.')
        machine=self.resolve('machine',printer)
        low=max(float(v) for v in machine['min_layer_height']);high=min(float(v) for v in machine['max_layer_height'])
        if not all(math.isfinite(v) and low<=v<=high for v in (layer,first)):raise ValueError(f'This nozzle profile requires layer heights from {low:g} to {high:g} mm, including the first layer.')
        candidates=[]
        for (kind,name),data in self.entries.items():
            if kind=='process' and printer in data.get('compatible_printers',[]):
                resolved=self.resolve(kind,name)
                if 'layer_height' in resolved:candidates.append((abs(float(resolved['layer_height'])-layer),name,resolved))
        if not candidates:raise ValueError('No compatible Creator 5 Pro process preset was found. Update Flash Studio.')
        _,process_name,process=min(candidates,key=lambda x:(x[0],x[1]))
        filament=self.resolve('filament',material)
        settings={k:v for source in (machine,process) for k,v in source.items() if k not in SKIP}
        for key,value in filament.items():
            if key in SKIP:continue
            if isinstance(value,list):
                if not value:continue
                if len(value)!=1:raise ValueError(f'Unsupported Flash Studio material field: {key}')
                value=value[0]
            settings[key]=[value]*count
        settings.update(printer_settings_id=printer,print_settings_id=process_name,
            filament_settings_id=[material]*count,filament_ids=[filament.get('filament_id','')]*count,
            filament_colour=['#FFFFFF']*count,_relief_template_application='OrcaSlicer-2.3.0',
            _relief_first_layer=first,_relief_flash_studio=True)
        # Use the slicer's own machine and material G-code unchanged. No custom
        # movement, temperature, or tool-change commands are generated here.
        return settings

