import unittest
import tempfile
import json
import zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from creality_profiles import Profiles,find_profiles,bundled_profiles
from relief import make_mesh
from native_3mf import export_native

class ProfileTests(unittest.TestCase):
    def test_bundled_profiles_are_self_contained(self):
        from unittest.mock import patch
        with patch.dict('os.environ',{'ProgramFiles':'Z:/no-installed-slicer'}):
            self.assertEqual(find_profiles(),bundled_profiles())
            profiles=Profiles(find_profiles())
            self.assertGreater(len(profiles.printers()),0)
            for printer in profiles.printers():
                materials=profiles.materials(printer)
                self.assertTrue(materials,printer)
                for material in materials:
                    settings=profiles.settings(printer,material,3,.2)
                    self.assertEqual(len(settings['filament_colour']),3)
                    self.assertTrue(settings['change_filament_gcode'])

    def test_installed_profile_export_without_template(self):
        root=find_profiles()
        if root is None: self.skipTest('Creality Print not installed')
        profiles=Profiles(root)
        name='Creality K2 Plus 0.4 nozzle'
        material=next(m for m in profiles.materials(name) if 'PLA' in m)
        s=profiles.settings(name,material,6,.08)
        self.assertEqual(len(s['nozzle_temperature']),6)
        self.assertEqual(s['filament_settings_id'],[material]*6)
        self.assertNotIn('inherits',s)
        self.assertTrue(s['change_filament_gcode'])
        heights=np.tile(np.array([.64,.96,1.28,1.6,1.92,2.4]),(6,1))
        v,f,_=make_mesh(Image.new('L',(6,6)),width=5,height=5,pitch=1,heights=heights)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'no-template.3mf'
            export_native(path,v,f,None,'Creality Print / CFS',['#000000','#333333','#666666','#999999','#cccccc','#ffffff'],['PLA']*6,[8,12,16,20,24,30],.08,profile_settings=s)
            with zipfile.ZipFile(path) as z:
                result=json.loads(z.read('Metadata/project_settings.config'))
                self.assertEqual(result['printer_settings_id'],name)
                self.assertEqual(len(result['filament_colour']),6)
        with self.assertRaises(ValueError): profiles.settings(name,material,6,.01)

    def test_inheritance_and_slot_generation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for kind in ['machine','process','filament']: (root/kind).mkdir()
            records=[('machine','base',dict(nozzle_diameter=['0.4'],multicolor_method='1',change_filament_gcode='T[next_extruder]',printable_area='0x0,200x0,200x200,0x200',default_print_profile='process')),
                     ('machine','printer',dict(inherits='base',instantiation='true')),
                     ('process','process',dict(layer_height='0.2')),
                     ('filament','PLA',dict(instantiation='true',compatible_printers=['printer'],nozzle_temperature='210',filament_type=['PLA']))]
            for kind,name,data in records: (root/kind/(name+'.json')).write_text(json.dumps(dict(data,name=name)))
            s=Profiles(root).settings('printer','PLA',4,.08)
            self.assertEqual(s['nozzle_temperature'],['210']*4)
            self.assertEqual(s['filament_type'],['PLA']*4)
            self.assertEqual(len(s['printable_area']),4)

if __name__=='__main__': unittest.main()
