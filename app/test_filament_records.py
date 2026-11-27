import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from filament_records import FilamentColor,normalize_hex,validate_filament,same_filament
from filament_library import load_library,save_library
from print_palette import filament_slots,ranked_colors
from native_3mf import native_metadata
from connected_height import connected_mask

def record(td=2,name='White'):
    return dict(brand='Test',product='Range',material='PLA',name=name,color='#FFFFFF',td=td,source='Measured test')

class FilamentRecordTests(unittest.TestCase):
    def test_swap_guides_use_library_identity_not_only_stage_label(self):
        from colors import guide
        color=FilamentColor('#FFFFFF',dict(record(name='Ivory White'),brand='Example',product='Matte PLA'))
        for stage in ('Filament 1','Picked color','Border','My custom highlight'):
            text=guide([stage],[color],[4],.08)
            self.assertIn(stage,text)
            self.assertIn('Example Matte PLA · Ivory White',text)
            metadata=native_metadata(dict(filament_settings_id=['PLA']),[color],[stage],[4],.08,12)
            embedded=metadata['Metadata/relief_swap_guide.txt'].decode()
            self.assertIn('1. '+stage+' — Example Matte PLA · Ivory White',embedded)
    def test_duplicate_has_independent_identity_and_unique_name(self):
        from filament_library import duplicate_record
        original=dict(record(),catalog_id='catalog-white',personal=False)
        first=duplicate_record(original,[original])
        second=duplicate_record(original,[original,first])
        self.assertNotIn('catalog_id',first)
        self.assertTrue(first['personal'])
        self.assertNotEqual(first['record_id'],second['record_id'])
        self.assertNotEqual(first['name'],second['name'])
        first['td']=9
        self.assertEqual(original['td'],2)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'library.json'
            save_library([original,first,second],path)
            self.assertEqual(len(load_library(path)),3)
    def test_unknown_td_roundtrip_labels_suggestions_and_export(self):
        from filament_records import assignment_label,filament_label
        from filament_library import personal_suggestions
        unknown=record(None,'Apple Green');known=record(2,'White')
        color=FilamentColor('#FFFFFF',unknown)
        self.assertIn('Apple Green',assignment_label(color))
        self.assertIn('TD unknown',filament_label(color))
        self.assertEqual(personal_suggestions([unknown,known],'#FFFFFF',2)[0]['td'],2)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'library.json';save_library([unknown],path)
            self.assertIsNone(load_library(path)[0]['td'])
        data=native_metadata(dict(filament_settings_id=['PLA']),[color],['Stage'],[2],.2,12)
        saved=json.loads(data['Metadata/relief_filaments.json'])
        self.assertIsNone(saved['filaments'][0]['td'])

    def test_personal_stars_persist_sort_and_legacy_manual_records(self):
        from filament_library import is_personal
        with tempfile.TemporaryDirectory() as folder:
            catalog=Path(folder)/'catalog.json';personal=Path(folder)/'personal.json'
            a=dict(record(),catalog_id='a',brand='AAA')
            z=dict(record(),catalog_id='z',brand='ZZZ')
            save_library([a,z],catalog)
            save_library([dict(z,personal=True)],personal)
            rows=load_library(personal,catalog)
            self.assertEqual(rows[0]['catalog_id'],'z');self.assertTrue(is_personal(rows[0]))
            self.assertFalse(is_personal(rows[1]))
            save_library([dict(z,personal=False)],personal)
            self.assertFalse(any(is_personal(r) for r in load_library(personal,catalog)))
            self.assertTrue(is_personal(record()))

    def test_suggestions_color_first_td_tiebreak_and_no_unstarred(self):
        from filament_library import personal_suggestions
        low=dict(record(1),personal=True);high=dict(record(5),personal=True)
        other=dict(record(3),color='#000000',personal=True)
        unstarred=dict(record(3),personal=False)
        ranked=personal_suggestions([low,high,other,unstarred],'#FFFFFF',4.9)
        self.assertEqual([r['td'] for r in ranked],[5,1,3])
        self.assertEqual(personal_suggestions([unstarred],'#FFFFFF'),[])
        with self.assertRaises(ValueError):personal_suggestions([low],'#FFFFFF',float('nan'))

    def test_hex_and_td_validation(self):
        self.assertEqual(normalize_hex(' ffcc00 '),'#FFCC00')
        for color in ('xyz','#123','1234567'):
            with self.assertRaises(ValueError):normalize_hex(color)
        for td in (0,-1,float('nan'),float('inf'),True):
            with self.assertRaises(ValueError):validate_filament(record(td))

    def test_identity_not_only_color_and_metadata_is_copied(self):
        r=record();a=FilamentColor('#FFFFFF',r);b=FilamentColor('#FFFFFF',record(4))
        r['td']=100
        self.assertEqual(a.filament['td'],2)
        self.assertFalse(same_filament(a,b));self.assertFalse(same_filament(a,'#FFFFFF'))
        self.assertEqual(filament_slots([a,b,a,'#FFFFFF'])[1],[1,2,1,3])
        self.assertEqual(len(ranked_colors([dict(color=a),dict(color=b)],'#ffffff')),2)
        data=native_metadata(dict(filament_settings_id=['PLA']*2),[a,b,a],['a','b','a'],[2,4,6],.2,12)
        config=json.loads(data['Metadata/project_settings.config'])
        self.assertEqual(len(config['filament_colour']),2)
        saved=json.loads(data['Metadata/relief_filaments.json'])
        self.assertEqual([r['td'] for r in saved['filaments']],[2,4]);self.assertEqual(saved['stage_slots'],[1,2,1])

    def test_library_roundtrip_and_bundled_catalog(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'library.json';save_library([record()],path)
            self.assertEqual(load_library(path),[record()])
        catalog=Path(__file__).with_name('filament_catalog.json')
        with tempfile.TemporaryDirectory() as folder:
            bundled=load_library(Path(folder)/'none.json',catalog)
            self.assertEqual(len(bundled),5)
            self.assertTrue(all(r['td'] is None for r in bundled))
            self.assertTrue(all(r['brand']=='Generic example' for r in bundled))

    def test_connected_area_distinguishes_same_hex_different_filaments(self):
        colors=[FilamentColor('#FFFFFF',record(2)),FilamentColor('#FFFFFF',record(4))]
        mask,chosen=connected_mask(np.array([[0,1]],dtype=np.uint8),colors,(0,0))
        self.assertEqual(mask.tolist(),[[True,False]]);self.assertEqual(chosen.filament['td'],2)
