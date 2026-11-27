import unittest
import json
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from colors import bands,layer_z,guide,bordered_labels,labels,border_layers
from relief import make_mesh,validate
from native_3mf import native_metadata

class NewOptionsTests(unittest.TestCase):
    def test_adjustable_border_height(self):
        self.assertEqual(border_layers(.08,.08),1)
        self.assertEqual(border_layers(.5,.08),7)
        self.assertEqual(border_layers(.4,.08),5)
        for value in [0,-1,float('nan')]:
            with self.assertRaises(ValueError): border_layers(value,.08)

    def test_first_layer_offsets(self):
        ends,heights=bands(3,.64,.8,.08,.2)
        self.assertEqual(ends[0],7)
        self.assertAlmostEqual(heights[0],.68)
        self.assertAlmostEqual(float(layer_z(ends[0]+1,.08,.2)),.76)
        self.assertEqual(float(layer_z(0,.08,.2)),0)
        self.assertIn('Previous layer top: 0.680 mm',guide(['a','b'],['#000000','#ffffff'],ends[:2],.08,.2))

    def test_export_settings_and_changes(self):
        ends,_=bands(2,.64,.8,.08,.2)
        settings={'_relief_first_layer':.2,'_relief_infill':25,'_relief_supports':False,'enable_support':'1'}
        files=native_metadata(settings,['#000000','#ffffff'],['a','b'],ends,.08,10)
        config=json.loads(files['Metadata/project_settings.config'])
        self.assertEqual(config['initial_layer_print_height'],'0.2')
        self.assertEqual(config['layer_height'],'0.08')
        self.assertEqual(config['sparse_infill_density'],'25%')
        self.assertEqual(config['enable_support'],'0')
        overrides=config['different_settings_to_system']
        self.assertEqual(len(overrides),4)
        self.assertTrue({'layer_height','initial_layer_print_height','sparse_infill_density','enable_support','print_sequence'}.issubset(overrides[0].split(';')))
        # Model the importer overlay: undeclared values revert to the preset.
        parent={'layer_height':'0.2','initial_layer_print_height':'0.2','sparse_infill_density':'15%','enable_support':'1'}
        imported={k:config[k] if k in overrides[0].split(';') else v for k,v in parent.items()}
        self.assertEqual(imported,{'layer_height':'0.08','initial_layer_print_height':'0.2','sparse_infill_density':'25%','enable_support':'0'})
        event=ET.fromstring(files['Metadata/custom_gcode_per_layer.xml']).find('plate/layer')
        self.assertAlmostEqual(float(event.attrib['top_z']),.76)
        with self.assertRaises(ValueError):
            native_metadata({'_relief_infill':101},['#000000'],['a'],[8],.08,10)

    def test_existing_overrides_preserved(self):
        settings={'different_settings_to_system':['wall_loops','filament_flow_ratio','machine_start_gcode'],'_relief_supports':True}
        result=json.loads(native_metadata(settings,['#000000'],['Black'],[8],.08,10)['Metadata/project_settings.config'])
        self.assertIn('wall_loops',result['different_settings_to_system'][0])
        self.assertIn('filament_flow_ratio',result['different_settings_to_system'][1])
        self.assertEqual(result['different_settings_to_system'][2],'machine_start_gcode')
        self.assertEqual(result['enable_support'],'0')

    def test_border_is_joined_and_inside_dimensions(self):
        image=Image.new('RGB',(10,10),'black')
        palette=[(0,0,0)]
        ids=bordered_labels(image,palette,(11,11),10,10,2)
        self.assertTrue(np.all(ids[0,:]==1))
        self.assertTrue(np.all(ids[:,0]==1))
        self.assertTrue(np.all(ids[2:9,2:9]==0))
        v,f,_=make_mesh(image,width=10,height=10,pitch=1,heights=np.array([.64,.72])[ids])
        validate(v,f)
        np.testing.assert_allclose(v.max(axis=0),[10,10,.72])
        np.testing.assert_array_equal(bordered_labels(image,palette,(11,11),10,10,0),labels(image,palette,(11,11)))
        with self.assertRaises(ValueError): bordered_labels(image,palette,(11,11),10,10,5)

if __name__=='__main__': unittest.main()
