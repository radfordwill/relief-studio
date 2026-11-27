import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from project import save_project,load_project
from colors import custom_bands

class ProjectTests(unittest.TestCase):
    def test_image_and_complete_settings_roundtrip(self):
        geometry=dict(width=20.,height=30.,pitch=.5,base=.64,depth=1.76,contrast=1.,invert=True)
        color=dict(settings=geometry,count=5,rows=[dict(source=[0,0,0],color='#123456',name='My PLA',layers='8'),dict(source=[255,255,255],color='#ffffff',name='White',layers='4')],
                   custom_layers=True,layer='0.08',first_layer='0.08',infill='25',border_enabled=True,border_width='2',border_height='.4',border_color='#ffffff',printer='My printer',material='PLA',profiles_path='C:/profiles')
        data=dict(version=1,settings=geometry,color=color)
        image=Image.new('RGB',(17,13),'red')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'example.relief'
            save_project(path,image,data)
            restored,state=load_project(path)
            self.assertEqual(state,data)
            np.testing.assert_array_equal(np.array(restored),np.array(image))
            color['color_metric']='oklab-v1'
            save_project(path,image,data)
            _,state=load_project(path)
            self.assertEqual(state['color']['color_metric'],'oklab-v1')
            color['color_metric']='unsupported'
            with self.assertRaises(ValueError):save_project(path,image,data)
            color['color_metric']='oklab-v1'
            before=path.read_bytes()
            data['version']=999
            with self.assertRaises(ValueError):save_project(path,image,data)
            self.assertEqual(path.read_bytes(),before)

    def test_custom_counts_and_base_guard(self):
        ends,heights=custom_bands([8,2,7],.64,.08,.08)
        np.testing.assert_array_equal(ends,[8,10,17])
        np.testing.assert_allclose(heights,[.64,.8,1.36])
        for counts in ([2,3],[8,0],[8,1.5],[8,float('nan')]):
            with self.assertRaises(ValueError):custom_bands(counts,.64,.08,.08)
