import unittest
import numpy as np
from PIL import Image
from region_color import selection_mask,validate_selection
from colors import labels,bordered_labels

class RegionTests(unittest.TestCase):
    def setUp(self):
        self.image=Image.new('RGB',(5,3),'black')
        self.image.putpixel((0,1),(255,255,0));self.image.putpixel((1,1),(240,240,0))
        self.image.putpixel((4,1),(255,255,0))
        self.selection=dict(point=[0,.5],tolerance=20,scope='all')

    def test_matching_and_connected(self):
        self.assertEqual(selection_mask(self.image,self.selection).sum(),3)
        self.assertEqual(selection_mask(self.image,dict(self.selection,scope='connected')).sum(),2)
        self.assertEqual(selection_mask(self.image,dict(self.selection,tolerance=0)).sum(),2)

    def test_regions_do_not_recolor_unselected_pixels_and_follow_reorder(self):
        palette=[(0,0,0),(255,255,255),(255,255,0)]
        selection=dict(self.selection,scope='connected')
        ids=labels(self.image,palette,self.image.size,dict(selections={'2':selection}))
        self.assertEqual(ids[1,0],2);self.assertNotEqual(ids[1,4],2)
        moved=labels(self.image,[palette[2],palette[0],palette[1]],self.image.size,dict(selections={'0':selection}))
        self.assertEqual(moved[1,0],0);self.assertNotEqual(moved[1,4],0)
        border=bordered_labels(self.image,palette,(9,7),8,6,1,dict(selections={'2':selection}))
        self.assertTrue(np.all(border[0]==3));self.assertIn(2,border)

    def test_invalid_selection(self):
        for change in (dict(point=[2,0]),dict(tolerance=float('nan')),dict(scope='invalid')):
            with self.assertRaises(ValueError):validate_selection(dict(self.selection,**change))

    def test_combined_paint_reuses_stage_and_last_paint_wins(self):
        palette=[(0,0,0),(255,255,255)]
        first=dict(stage=0,order=0,selection=self.selection)
        second=dict(stage=1,order=1,selection=dict(self.selection,scope='connected'))
        ids=labels(self.image,palette,self.image.size,dict(paint=[second,first]))
        self.assertEqual(ids[1,0],1)
        self.assertEqual(ids[1,4],0)
        self.assertEqual(ids[0,0],0)
        self.assertLessEqual(ids.max(),1)

    def test_merge_rows_preserves_source_classification_and_peaks(self):
        from region_color import merge_rows
        rows=[dict(source=[i,i,i],color=c,layers='2') for i,c in [(0,'#000000'),(120,'#ffffff'),(255,'#ffffff')]]
        merged=merge_rows(rows,1,2,[2,3,4])
        self.assertEqual([r['layers'] for r in merged],['2','7'])
        image=Image.fromarray(np.array([[[0,0,0],[120,120,120],[255,255,255]]],dtype=np.uint8))
        ids=labels(image,[r['source'] for r in merged],image.size,dict(sources={'1':merged[1]['sources']}))
        np.testing.assert_array_equal(ids,[[0,1,1]])
        self.assertNotIn('sources',rows[2])

    def test_combined_border_uses_existing_stage_and_stays_flat(self):
        from surface import color_surface
        ids=bordered_labels(self.image,[(0,0,0),(255,255,255)],(9,7),8,6,1,dict(border_stage=1))
        self.assertTrue(np.all(ids[0]==1));self.assertLessEqual(ids.max(),1)
        snapshot=(.1,[4,8],[.4,.8],[],['#000000','#ffffff'],[],dict(border=1,border_merged=True,surface_detail=1,first=.1))
        surface=color_surface(self.image,ids,dict(width=8,height=6,contrast=1,invert=False),snapshot)
        np.testing.assert_array_equal(surface[0],np.full(9,.8))

    def test_native_export_contains_selected_filament_and_watertight_mesh(self):
        import tempfile,json,zipfile
        from pathlib import Path
        from relief import make_mesh,validate
        from native_3mf import export_native
        from creality_profiles import Profiles,bundled_profiles
        palette=[(0,0,0),(255,255,255),(255,255,0)]
        ids=labels(self.image,palette,(5,3),dict(selections={'2':self.selection}))
        heights=np.array([.4,.6,.8])[ids]
        vertices,faces,_=make_mesh(self.image,width=4,height=2,pitch=1,heights=heights)
        self.assertGreater(validate(vertices,faces),0)
        self.assertEqual(vertices[:,2].max(),.8)
        profiles=Profiles(bundled_profiles());printer=profiles.printers()[0]
        settings=profiles.settings(printer,profiles.materials(printer)[0],3,.2)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'selected.3mf'
            export_native(path,vertices,faces,None,'Creality Print / CFS',['#000000','#ffffff','#ffff00'],['Black','White','Yellow'],np.array([2,3,4]),.2,profile_settings=settings)
            with zipfile.ZipFile(path) as archive:
                self.assertEqual(json.loads(archive.read('Metadata/project_settings.config'))['filament_colour'][-1],'#ffff00')
