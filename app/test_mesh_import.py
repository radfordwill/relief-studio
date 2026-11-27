import tempfile
import unittest
import zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from relief import make_mesh,export
from mesh_import import read_mesh,analyze

class MeshImportTests(unittest.TestCase):
    def fixture(self):
        image=Image.fromarray(np.tile(np.array([0,0,85,85,170,170,255,255],dtype=np.uint8),(7,1)))
        return make_mesh(image,width=7,height=6,base=.6,depth=1.2,pitch=1)[:2]

    def test_roundtrip_stl_and_3mf(self):
        v,f=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            for suffix in ('.stl','.3mf'):
                p=Path(d)/('relief'+suffix);export(p,v,f);before=p.read_bytes()
                vv,ff,notes,original=read_mesh(p);r=analyze(vv,ff,1)
                self.assertEqual(original,before);self.assertEqual(p.read_bytes(),before)
                self.assertEqual(r['up'],'+Z');self.assertAlmostEqual(r['base'],.6,places=5)
                self.assertAlmostEqual(r['depth'],1.2,places=5)
                self.assertEqual(r['image'].getpixel((0,0)),(0,0,0))
                self.assertEqual(r['image'].getpixel((7,0)),(255,255,255))

    def test_rotated_and_translated(self):
        v,f=self.fixture();v=v[:,[2,0,1]]+[12,34,56]
        r=analyze(v,f,1)
        self.assertEqual(r['up'],'+X');self.assertAlmostEqual(r['depth'],1.2)

    def test_reject_overhang_and_open_mesh(self):
        v,f=self.fixture()
        with self.assertRaises(ValueError):analyze(v,f,1,'-Z')
        from relief import write_stl
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'open.stl';write_stl(p,v,f[:-1])
            with self.assertRaises(ValueError):read_mesh(p)

    def test_transformed_3mf_units(self):
        v,f=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.3mf';export(p,v,f)
            with zipfile.ZipFile(p) as z:files={n:z.read(n) for n in z.namelist()}
            files['3D/3dmodel.model']=files['3D/3dmodel.model'].replace(b'unit="millimeter"',b'unit="centimeter"').replace(b'<item objectid="1"/>',b'<item objectid="1" transform="1 0 0 0 1 0 0 0 1 2 3 4"/>')
            with zipfile.ZipFile(p,'w') as z:
                for n,data in files.items():z.writestr(n,data)
            vv,ff,_,_=read_mesh(p);r=analyze(vv,ff,10)
            self.assertAlmostEqual(r['width'],70);self.assertAlmostEqual(r['base'],6)

    def test_sample_budget_and_invalid_spacing(self):
        v,f=self.fixture()
        for pitch in (0,-1,float('nan'),.001):
            with self.assertRaises(ValueError):analyze(v,f,pitch)

if __name__=='__main__':unittest.main()
