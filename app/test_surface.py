import unittest
import numpy as np
from PIL import Image
from surface import color_surface
from relief import make_mesh,validate

class SurfaceTests(unittest.TestCase):
    def test_texture_stays_in_its_band_and_keeps_peak(self):
        image=Image.fromarray(np.array([[0,128,255],[0,128,255],[0,128,255]],np.uint8))
        ids=np.array([[0,0,0],[1,1,1],[2,2,2]])
        settings=dict(width=2,height=2,pitch=1,base=.4,depth=1,contrast=1,invert=False)
        snapshot=(.2,[2,5,7],np.array([.4,1,1.4]),[],['#000000','#ffffff','#ff0000'],[],dict(first=.2,border=1,surface_detail=1))
        z=color_surface(image,ids,settings,snapshot)
        np.testing.assert_allclose(z[0],.4);np.testing.assert_allclose(z[2],1.4)
        self.assertAlmostEqual(z[1].max(),1);self.assertGreaterEqual(z[1].min(),.6)
        self.assertGreater(np.ptp(z[1]),0)
        v,f,_=make_mesh(image,**settings,heights=z);self.assertGreater(validate(v,f),0)

    def test_zero_texture_matches_previous_heights(self):
        ids=np.array([[0,1],[1,0]])
        snapshot=(.2,[2,3],np.array([.4,.6]),[],['#000000','#ffffff'],[],dict(first=.2,border=0))
        np.testing.assert_array_equal(color_surface(Image.new('L',(2,2)),ids,{},snapshot),snapshot[2][ids])
