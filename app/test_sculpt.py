import unittest
import numpy as np
from PIL import Image
from surface import color_surface,sculpt_options
from relief import make_mesh,validate
from orbit_ui import preview_mesh,render_model

class SculptTests(unittest.TestCase):
    def fixture(self):
        y,x=np.mgrid[:81,:81]
        image=Image.fromarray(np.uint8(255*(.5+.5*np.sin(x/9)*np.cos(y/13))))
        ids=np.minimum(x//21,3)
        settings=dict(width=20,height=20,pitch=.25,base=.6,depth=3,contrast=1,invert=False)
        snap=(.1,[5,15,25,35],np.array([.6,1.6,2.6,3.6]),[],['#000000','#555555','#aaaaaa','#ffffff'],[],dict(first=.2,border=0,sculpt_enabled=True,sculpt_depth=.6,sculpt_smooth=.5))
        return image,ids,settings,snap
    def test_bands_backing_depth_and_mesh(self):
        image,ids,settings,snap=self.fixture();z=color_surface(image,ids,settings,snap)
        np.testing.assert_array_equal(z[ids==0],.6)
        for i in range(1,4):
            values=z[ids==i]
            self.assertGreater(np.ptp(values),.3)
            self.assertGreaterEqual(values.min()+1e-8,snap[2][i]-.6)
            self.assertGreater(values.min(),snap[2][i-1])
            self.assertLessEqual(values.max(),snap[2][i]+1e-8)
        v,f,_=make_mesh(image,**settings,heights=z);self.assertGreater(validate(v,f),0)
        self.assertEqual(v[:,2].min(),0)
        np.testing.assert_allclose((z-.2)/.1,np.rint((z-.2)/.1),atol=1e-8)
    def test_smoothing_depth_zero_and_legacy(self):
        image,ids,settings,snap=self.fixture()
        z=color_surface(image,ids,settings,snap)
        snap[-1]['sculpt_smooth']=0
        self.assertFalse(np.array_equal(z,color_surface(image,ids,settings,snap)))
        snap[-1]['sculpt_depth']=0
        np.testing.assert_array_equal(color_surface(image,ids,settings,snap),snap[2][ids])
        snap[-1]['sculpt_enabled']=False
        np.testing.assert_array_equal(color_surface(image,ids,settings,snap),snap[2][ids])
    def test_flat_image_and_depth_clamp(self):
        image,ids,settings,snap=self.fixture()
        np.testing.assert_array_equal(color_surface(Image.new('L',image.size,128),ids,settings,snap),snap[2][ids])
        snap[-1]['sculpt_depth']=20
        z=color_surface(image,ids,settings,snap)
        for i in range(1,4):self.assertGreaterEqual(z[ids==i].min()+1e-8,snap[2][i-1]+.1)
    def test_invalid(self):
        for opt in [dict(sculpt_enabled='yes'),dict(sculpt_depth=-1),dict(sculpt_smooth=float('nan')),dict(sculpt_depth=21)]:
            with self.assertRaises(ValueError):sculpt_options(opt)
    def test_side_lighting_only_changes_render(self):
        model=preview_mesh(Image.linear_gradient('L'),dict(width=20,height=20,pitch=1,base=.6,depth=3,contrast=1,invert=False))
        saved=model[0].copy()
        a=render_model(*model,(240,240));b=render_model(*model,(240,240),side_light=True)
        self.assertFalse(np.array_equal(a,b));np.testing.assert_array_equal(model[0],saved)
