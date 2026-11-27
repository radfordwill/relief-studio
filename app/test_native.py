import json
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image
from native_3mf import TARGETS, export_native, load_template
from relief import make_mesh, validate

class NativeTests(unittest.TestCase):
    def template(self,path,target):
        application = 'BambuStudio-2.0.0' if target == TARGETS[0] else 'Creality_Print V7.0.0'
        settings = dict(printer_settings_id='Test printer',nozzle_diameter=['0.4'],
                        filament_colour=['#000000','#ffffff'],filament_settings_id=['PLA A','PLA B'],
                        printable_area=['0x0','256x0','256x256','0x256'],nozzle_temperature=['210','220'],
                        initial_layer_print_height='0.2',layer_height='0.2')
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('Metadata/project_settings.config',json.dumps(settings))
            z.writestr('3D/3dmodel.model',f'<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Application">{application}</metadata><resources/></model>')
            z.writestr('Metadata/plate_1.gcode','OLD GCODE MUST NOT BE COPIED')

    def test_native_projects(self):
        with tempfile.TemporaryDirectory() as d:
            for target in TARGETS[:2]:
                with self.subTest(target=target):
                    template = Path(d)/'template.3mf'
                    output = Path(d)/'output.3mf'
                    self.template(template,target)
                    v,f,_ = make_mesh(Image.new('L',(2,2)),width=1,height=1,pitch=1,heights=np.array([[.64,.96],[.64,.96]]))
                    export_native(output,v,f,template,target,['#000000','#FFFFFF'],['Black','White'],[8,12],.08)
                    with zipfile.ZipFile(output) as z:
                        self.assertNotIn('Metadata/plate_1.gcode',z.namelist())
                        settings = json.loads(z.read('Metadata/project_settings.config'))
                        self.assertEqual(settings['initial_layer_print_height'],'0.08')
                        self.assertEqual(settings['filament_settings_id'],['PLA A','PLA B'])
                        self.assertEqual(settings['nozzle_temperature'],['210','220'])
                        self.assertNotIn('_relief_template_application',settings)
                        events = ET.fromstring(z.read('Metadata/custom_gcode_per_layer.xml'))
                        event = events.find('plate/layer')
                        self.assertEqual(event.attrib['type'],'2')
                        self.assertEqual(event.attrib['extruder'],'2')
                        self.assertAlmostEqual(float(event.attrib['top_z']),.72)
                        self.assertEqual(events.find('plate/mode').attrib['value'],'MultiAsSingle')
                        ns = {'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
                        model = ET.fromstring(z.read('3D/3dmodel.model'))
                        self.assertEqual(len(model.findall('.//m:mesh',ns)),1)
                        self.assertEqual(model.find('m:build/m:item',ns).attrib['objectid'],'2')
                        self.assertEqual(model.find('.//m:component',ns).attrib['objectid'],'1')
                        rv = np.array([[float(e.attrib[k]) for k in ('x','y','z')] for e in model.findall('.//m:vertex',ns)])
                        rf = np.array([[int(e.attrib[k]) for k in ('v1','v2','v3')] for e in model.findall('.//m:triangle',ns)])
                        validate(rv,rf)
                        np.testing.assert_allclose(rv,v)
                        self.assertNotIn(b'paint_color',z.read('3D/3dmodel.model'))

    def test_template_rejections(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'template.3mf'
            self.template(path,TARGETS[0])
            with self.assertRaises(ValueError): load_template(path,6,TARGETS[0])
            with self.assertRaises(ValueError): load_template(path,2,TARGETS[1])
            v,f,_ = make_mesh(Image.new('L',(2,2)),width=1,height=1,pitch=1)
            with self.assertRaises(ValueError):
                export_native(path,v,f,path,TARGETS[0],['#000000','#ffffff'],['a','b'],[8,12],.08)

if __name__ == '__main__': unittest.main()

