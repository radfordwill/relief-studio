import unittest
import numpy as np
from PIL import Image
from connected_height import connected_mask,encode_mask,decode_mask,stage_counts
from region_color import selection_mask,validate_selection
from colors import labels,custom_bands
from relief import make_mesh,validate

class ConnectedHeightTests(unittest.TestCase):
    def test_only_connected_equal_filaments_including_diagonals(self):
        ids=np.array([[0,1,1,0],[1,2,1,1],[1,1,0,1]],dtype=np.uint8)
        mask,color=connected_mask(ids,['#ff0000','#000000','#FF0000'],(0,0))
        self.assertEqual(mask.sum(),3);self.assertFalse(mask[0,3])
        self.assertEqual(color,'#ff0000')

    def test_saved_mask_restores_and_resizes(self):
        mask=np.array([[True,False],[False,True]])
        selection=encode_mask(mask);validate_selection(selection)
        np.testing.assert_array_equal(decode_mask(selection),mask)
        resized=selection_mask(Image.new('RGB',(8,8)),selection,(4,4))
        self.assertEqual(resized.sum(),8)
        with self.assertRaises(ValueError):validate_selection(dict(mask_png='bad data'))

    def test_raised_stage_preserves_other_heights_and_mesh_is_closed(self):
        image=Image.new('RGB',(5,3),'black');image.putpixel((0,1),(255,0,0));image.putpixel((4,1),(255,0,0))
        old=labels(image,[(0,0,0),(255,0,0)],image.size)
        mask,_=connected_mask(old,['#000000','#ff0000'],(0,.5))
        selection=encode_mask(mask)
        ids=labels(image,[(0,0,0),(255,0,0),(255,0,0)],image.size,dict(selections={'2':selection}))
        counts=stage_counts([3,5],2,2);ends,heights=custom_bands(counts,.4,.2,.2)
        self.assertEqual(counts,[3,2,2]);np.testing.assert_array_equal(ends,[3,5,7])
        grid=heights[ids];self.assertAlmostEqual(grid[1,0],1.4);self.assertAlmostEqual(grid[1,4],1.)
        v,f,_=make_mesh(image,width=4,height=2,pitch=1,heights=grid)
        self.assertGreater(validate(v,f),0)
        for bad in (0,-1,1.5,10001):
            with self.assertRaises(ValueError):stage_counts([3,5],2,bad)
