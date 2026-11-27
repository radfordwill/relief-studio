import unittest
import numpy as np
from PIL import Image
from colors import detect, labels

class OutlineTests(unittest.TestCase):
    def test_dark_ridge_without_new_stage_or_wraparound(self):
        data=np.full((15,15,3),150,dtype=np.uint8)
        data[:,7]=90
        im=Image.fromarray(data)
        palette=[(0,0,0),(150,150,150)]
        plain=labels(im,palette,im.size,{'color_metric':'oklab-v2'})
        ink=labels(im,palette,im.size,{'color_metric':'oklab-v2','outline_strength':1})
        self.assertTrue(np.all(plain[:,7]==1))
        self.assertTrue(np.all(ink[:,7]==0))
        self.assertTrue(np.all(ink[:,0]==1))
        self.assertTrue(np.all(ink[:,-1]==1))
        self.assertEqual(set(np.unique(ink)),{0,1})
        reverse=labels(im,palette[::-1],im.size,{'color_metric':'oklab-v2','outline_strength':1})
        np.testing.assert_array_equal(reverse,1-ink)

    def test_flat_fields_and_brightness_modes_unchanged(self):
        im=Image.new('RGB',(12,12),(100,100,100));p=[(0,0,0),(180,180,180)]
        for mode in ('detected','grayscale'):
            a=labels(im,p,im.size,{'mode':mode,'outline_strength':0})
            b=labels(im,p,im.size,{'mode':mode,'outline_strength':1})
            np.testing.assert_array_equal(a,b)

    def test_invalid_outline_strength_rejected(self):
        for value in (-1,2,float('nan')):
            with self.assertRaises(ValueError):
                labels(Image.new('RGB',(2,2)),[(0,0,0)],(2,2),{'outline_strength':value})

    def test_vivid_accents_stay_distinct(self):
        swatches=[(40,35,25),(80,85,55),(145,80,55),(200,185,140),(40,205,20),(190,235,15)]
        data=np.repeat(np.array(swatches,dtype=np.uint8),[400,240,140,120,50,50],axis=0)
        im=Image.fromarray(data.reshape(20,50,3))
        p=detect(im,6)
        self.assertEqual(len(p),6)
        self.assertIn(swatches[-1],p);self.assertIn(swatches[-2],p)
        self.assertEqual(p,detect(im,6))
        with self.assertRaises(ValueError):detect(im,6,'invalid')
