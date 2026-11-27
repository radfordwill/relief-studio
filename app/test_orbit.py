import unittest
import numpy as np
from PIL import Image
from relief import validate
from orbit_ui import preview_mesh,render_model

class OrbitTests(unittest.TestCase):
    def test_closed_reduced_mesh_and_render_nonmutation(self):
        settings=dict(width=168,height=250,pitch=.1,base=.64,depth=1.76,contrast=1,invert=False)
        model=preview_mesh(Image.linear_gradient('L'),settings)
        v,f,c=model;original=v.copy()
        self.assertLess(len(f),65000);self.assertGreater(validate(v,f),0)
        top=render_model(*model,(320,240),yaw=0,elevation=90)
        angled=render_model(*model,(320,240),exaggeration=10)
        self.assertNotEqual(top.tobytes(),angled.tobytes())
        np.testing.assert_array_equal(v,original)
        self.assertEqual(settings['pitch'],.1)
        for elevation in (0,-90,90):
            image=render_model(*model,(320,240),elevation=elevation)
            self.assertGreater(len(image.getcolors(100000)),1)

    def test_detail_levels_add_geometry_without_changing_bounds(self):
        settings=dict(width=168,height=250,pitch=.25,base=.64,depth=1.76,contrast=1,invert=False)
        models=[preview_mesh(Image.new('L',(64,64),255),settings,resolution=n) for n in (100,200,400)]
        self.assertGreater(len(models[1][1]),len(models[0][1])*3)
        self.assertGreater(len(models[2][1]),len(models[1][1])*3)
        for vertices,_,_ in models:
            np.testing.assert_allclose(np.ptp(vertices,axis=0),[168,250,2.4])

    def test_color_border_uses_actual_heights(self):
        settings=dict(width=20,height=30,pitch=.1,base=.4,depth=1,contrast=1,invert=False)
        snapshot=(.2,np.array([2,5,7]),np.array([.4,1.,1.4]),[(0,0,0),(255,255,255)],
                  ['#000000','#ffffff','#ff0000'],['black','white','border'],dict(border=2))
        model=preview_mesh(Image.linear_gradient('L').convert('RGB'),settings,snapshot)
        self.assertAlmostEqual(model[0][:,2].max(),1.4)
        self.assertTrue(np.any(np.all(model[2]==[255,0,0],axis=1)))
        self.assertGreater(validate(model[0],model[1]),0)
