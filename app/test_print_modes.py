import unittest
import tempfile,json,zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from print_modes import mode_palette,two_layer_schedule
from colors import labels,bordered_labels
from relief import make_mesh,validate
from native_3mf import export_native
from creality_profiles import Profiles,bundled_profiles

class PrintModeTests(unittest.TestCase):
    def test_grayscale_and_scale_share_brightness_mapping(self):
        image=Image.fromarray(np.array([[0,85,170,255]],dtype=np.uint8))
        palette,gray=mode_palette('grayscale',4)
        self.assertEqual(gray,['#000000','#555555','#aaaaaa','#ffffff'])
        sources,scale=mode_palette('scale',4,'#000080','#ffcc00')
        self.assertEqual(sources,palette);self.assertEqual(scale[0],'#000080');self.assertEqual(scale[-1],'#ffcc00')
        np.testing.assert_array_equal(labels(image,palette,(4,1),dict(mode='grayscale')),[[0,1,2,3]])
        np.testing.assert_array_equal(labels(image,palette,(4,1),dict(mode='scale',invert=True)),[[3,2,1,0]])
        np.testing.assert_array_equal(labels(image,palette[::-1],(4,1),dict(mode='grayscale')),[[3,2,1,0]])

    def test_binary_threshold_and_inversion(self):
        image=Image.fromarray(np.array([[0,127,128,255]],dtype=np.uint8))
        palette,_=mode_palette('binary',6)
        np.testing.assert_array_equal(labels(image,palette,(4,1),dict(mode='binary',threshold=128)),[[0,0,1,1]])
        np.testing.assert_array_equal(labels(image,palette,(4,1),dict(mode='binary',threshold=128,invert=True)),[[1,1,0,0]])
        with self.assertRaises(ValueError):labels(image,palette,(4,1),dict(mode='binary',threshold=256))
        with self.assertRaisesRegex(ValueError,'second print layer'):
            labels(Image.new('L',(4,4),0),palette,(4,4),dict(mode='two_layers'))

    def test_exact_two_layer_native_export(self):
        image=Image.linear_gradient('L')
        palette,colors=mode_palette('two_layers',2)
        ends,heights=two_layer_schedule(.2,.24)
        np.testing.assert_array_equal(ends,[1,2]);np.testing.assert_allclose(heights,[.24,.44])
        ids=bordered_labels(image,palette,(5,5),4,4,mapping=dict(mode='two_layers'))
        v,f,_=make_mesh(image,width=4,height=4,pitch=1,heights=heights[ids])
        self.assertGreater(validate(v,f),0);self.assertAlmostEqual(v[:,2].max(),.44)
        p=Profiles(bundled_profiles());printer=p.printers()[0]
        settings=p.settings(printer,p.materials(printer)[0],2,.2)
        settings['_relief_first_layer']=.24
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'two-layers.3mf'
            export_native(path,v,f,None,'Creality Print / CFS',colors,['Black','White'],ends,.2,profile_settings=settings)
            with zipfile.ZipFile(path) as archive:
                config=json.loads(archive.read('Metadata/project_settings.config'))
                self.assertEqual(config['filament_colour'],colors)
