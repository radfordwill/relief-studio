import unittest,tempfile,json
from pathlib import Path
from filament_library import save_library,read_records,export_personal,import_personal

class LibraryTransferTests(unittest.TestCase):
    def test_roundtrip_merge_backup_and_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'old.json';dest=root/'new.json';out=root/'transfer.json'
            a=dict(brand='Example',product='PLA',material='PLA',name='Blue',color='#1234AB',td=2.8,source='Measured',personal=True,record_id='one')
            b=dict(a,name='Red',color='#AA2211',record_id='two')
            catalog=dict(a,catalog_id='catalog',record_id='catalog',personal=False)
            save_library([a,b,catalog],source)
            self.assertEqual(export_personal(out,source),2)
            self.assertEqual(read_records(out),[a,b])
            edited=dict(a,td=3.1);save_library([edited],dest)
            self.assertEqual(import_personal(out,dest),(1,1))
            self.assertEqual(read_records(dest),[edited,b])
            self.assertEqual(len(list(root.glob('new.json.before-import-*.bak'))),1)
            before=dest.read_bytes()
            self.assertEqual(import_personal(out,dest),(0,2))
            self.assertEqual(dest.read_bytes(),before)
            out.write_text(json.dumps(dict(version=1,filaments=[a,dict(b,td=-1)])))
            with self.assertRaises(ValueError):import_personal(out,dest)
            self.assertEqual(dest.read_bytes(),before)
            with self.assertRaises(ValueError):export_personal(source,source)

    def test_starred_catalog_entries_transfer(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'source.json';dest=root/'dest.json'
            r=dict(brand='Example',product='PLA',material='PLA',name='White',color='#FFFFFF',td=None,source='Unknown TD',catalog_id='white',personal=False)
            save_library([r],dest);save_library([dict(r,personal=True)],source)
            self.assertEqual(import_personal(source,dest),(1,0))
            self.assertTrue(read_records(dest)[0]['personal'])
