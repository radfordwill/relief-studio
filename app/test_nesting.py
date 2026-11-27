import unittest,tempfile,zipfile,json
from pathlib import Path
import numpy as np
from PIL import Image
from nesting import suggestions,plan,region_mesh,validate_parts,export_parts

class NestingTests(unittest.TestCase):
    def setup_plan(self):
        palette=[(i,i,i) for i in (0,40,80,120,160,200)]
        image=Image.fromarray(np.tile(np.array(palette,dtype=np.uint8),(4,1,1)))
        colors=['#000000','#00aa00','#ffffff','#000000','#0088ff','#ffffff']
        snapshot=(.2,np.arange(2,8),np.arange(2,8)*.2,palette,colors,['Stage']*6,dict(first=.2,border=0,mapping={}))
        settings=dict(width=6,height=4,pitch=1,base=.4,depth=1,contrast=1,invert=False)
        return image,settings,snapshot

    def test_suggestions_require_same_direction(self):
        self.assertEqual(suggestions(self.setup_plan()[2][4]),[3])
        self.assertEqual(suggestions(['#808080','#ffffff','#808080','#000000']),[])
        self.assertEqual(suggestions(['#000000','#ffffff','#008800','#000000','#ffffff']),[])

    def test_all_small_masks_are_closed_including_diagonal_contacts(self):
        for bits in range(1,512):
            mask=np.array([(bits>>i)&1 for i in range(9)],bool).reshape(3,3)
            v,f=region_mesh(mask,.4,.8,3,3)
            self.assertAlmostEqual(validate_parts(v,f),mask.sum()*.4)

    def test_nesting_reduces_height_without_changing_top_colors(self):
        image,settings,snapshot=self.setup_plan()
        original=plan(image,settings,snapshot)
        compact=plan(image,settings,snapshot,[3])
        np.testing.assert_array_equal(original[0],compact[0])
        self.assertAlmostEqual(original[1].max(),1.4)
        self.assertAlmostEqual(compact[1].max(),.8)
        for stage,mask,lo,hi in compact[2]:
            self.assertGreater(validate_parts(*region_mesh(mask,lo,hi,6,4)),0)

    def test_zip_material_parts_and_invalid_anchors(self):
        image,settings,snapshot=self.setup_plan()
        with self.assertRaises(ValueError):plan(image,settings,snapshot,[2])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'compact.zip'
            export_parts(path,image,settings,snapshot,[3],.5)
            with zipfile.ZipFile(path) as archive:
                report=json.loads(archive.read('parts.json'))
                self.assertEqual(len(report['parts']),4)
                self.assertLess(report['new_height'],report['original_height'])
                self.assertIn('ONE multipart object',archive.read('READ ME.txt').decode())

    def test_texture_never_opens_a_gap_under_next_material(self):
        mask=np.ones((2,2),bool)
        v,f=region_mesh(mask,.4,np.array([[.6,1],[.6,1]]),2,2)
        top=v[:len(v)//2]
        np.testing.assert_allclose(top[top[:,0]>=1,2],1)
        self.assertGreater(validate_parts(v,f),0)
