import unittest,tempfile,json,zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from flash_profiles import FlashProfiles,find_profiles,TARGET
from native_3mf import export_native,native_metadata
from relief import make_mesh

class FlashTests(unittest.TestCase):
    def settings(self):
        return dict(_relief_flash_studio=True,_relief_template_application='OrcaSlicer-2.3.0',_relief_first_layer=.2,printer_model='Flashforge Creator 5 Pro',nozzle_diameter=['0.4']*4,printable_area=['0x0','256x0','256x256','0x256'],printable_height='256',filament_settings_id=['PLA']*2)
    def test_ranges_and_reuse(self):
        data=native_metadata(self.settings(),['#000000','#FFFFFF','#000000'],['Black','White','Black'],[2,4,6],.08,12,max_z=.6)
        self.assertNotIn('Metadata/custom_gcode_per_layer.xml',data)
        root=ET.fromstring(data['Metadata/layer_config_ranges.xml']);self.assertEqual(root.find('object').get('id'),'1')
        ranges=root.findall('object/range');self.assertEqual([r.find('option').text for r in ranges],['1','2','1'])
        self.assertEqual([float(r.get('max_z')) for r in ranges],[.28,.44,.6])
        self.assertEqual([r.find("option[@opt_key='layer_height']").text for r in ranges],['0.08']*3)
        settings=json.loads(data['Metadata/project_settings.config']);self.assertEqual(settings['initial_layer_print_height'],'0.2');self.assertNotIn('_relief_flash_studio',settings)
    def test_export_and_bed_limit(self):
        with tempfile.TemporaryDirectory() as d:
            v,f,_=make_mesh(Image.new('L',(2,2)),width=2,height=2,pitch=1,heights=np.full((3,3),.6))
            path=Path(d)/'flash.3mf'
            export_native(path,v,f,None,TARGET,['#000000','#FFFFFF'],['Black','White'],[2,6],.08,profile_settings=self.settings())
            with zipfile.ZipFile(path) as z:self.assertIn('Metadata/layer_config_ranges.xml',z.namelist())
            v[:,0]*=200
            with self.assertRaisesRegex(ValueError,'larger'):export_native(path,v,f,None,TARGET,['#000000','#FFFFFF'],['Black','White'],[2,6],.08,profile_settings=self.settings())
    @unittest.skipUnless(find_profiles(),'Flash Studio not installed')
    def test_installed_profiles(self):
        p=FlashProfiles(find_profiles());printer='Flashforge Creator 5 Pro 0.4 nozzle';material='Flashforge PLA Basic @FF C5P'
        settings=p.settings(printer,material,4,.08,.2)
        self.assertEqual(len(settings['nozzle_diameter']),4);self.assertEqual(len(settings['filament_settings_id']),4)
        self.assertEqual(settings['machine_start_gcode'],p.resolve('machine',printer)['machine_start_gcode'])
        for count,layer,first in [(5,.08,.2),(0,.08,.2),(4,.01,.2),(4,.08,.5)]:
            with self.assertRaises(ValueError):p.settings(printer,material,count,layer,first)
