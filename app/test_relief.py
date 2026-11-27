import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image
from relief import make_mesh, validate, export, dimensions, heightmap

class ReliefTests(unittest.TestCase):
    def test_solid_dimensions_and_orientation(self):
        image = Image.fromarray(np.array([[0,64],[128,255]],dtype=np.uint8))
        v,f,p = make_mesh(image,width=2,height=3,pitch=3,depth=2,base=.5)
        validate(v,f)
        np.testing.assert_allclose(v.min(axis=0),[0,0,0])
        np.testing.assert_allclose(v.max(axis=0),[2,3,2.5])
        self.assertEqual(v[0,2],.5+128/255*2)
        self.assertEqual(v[2,2],.5) # image top is positive Y
        self.assertEqual(len(set(f.ravel())),len(v))

    def test_flat_volume(self):
        for color in [0,127,255]:
            v,f,_ = make_mesh(Image.new('L',(3,3),color),width=5,height=7,base=.6,depth=0,pitch=2)
            self.assertAlmostEqual(validate(v,f),21.)

    def test_inversion(self):
        image = Image.fromarray(np.array([[0,255]],dtype=np.uint8))
        self.assertEqual(np.asarray(heightmap(image,invert=True)).ravel().tolist(),[255,0])

    def test_reject_invalid(self):
        for values in [(0,2,1),(2,2,0),(float('nan'),2,1),(1000,1000,.01)]:
            with self.assertRaises(ValueError):
                dimensions(*values)
        with self.assertRaises(ValueError):
            make_mesh(Image.new('L',(2,2)),base=0)

    def test_export_roundtrips(self):
        v,f,_ = make_mesh(Image.linear_gradient('L'),width=8,height=12,pitch=1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            export(path/'test.3mf',v,f)
            with zipfile.ZipFile(path/'test.3mf') as z:
                xml = z.read('3D/3dmodel.model')
                self.assertNotIn(b'ns0:',xml)
                root = ET.fromstring(xml)
                ns = {'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
                self.assertEqual(root.attrib['unit'],'millimeter')
                self.assertEqual(len(root.findall('.//m:object',ns)),1)
                self.assertEqual(root.find('m:build/m:item',ns).attrib['objectid'],'1')
                rv = np.array([[float(e.attrib[k]) for k in ['x','y','z']] for e in root.findall('.//m:vertex',ns)])
                rf = np.array([[int(e.attrib[k]) for k in ['v1','v2','v3']] for e in root.findall('.//m:triangle',ns)])
                validate(rv,rf)
                np.testing.assert_allclose(rv,v,atol=1e-8)
                np.testing.assert_array_equal(rf,f)
            export(path/'test.stl',v,f)
            raw = (path/'test.stl').read_bytes()
            self.assertEqual(int.from_bytes(raw[80:84],'little'),len(f))
            self.assertEqual(len(raw),84+50*len(f))
            records = np.frombuffer(raw[84:],dtype=[('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attr','<u2')])
            rv, inverse = np.unique(records['vertices'].reshape(-1,3),axis=0,return_inverse=True)
            validate(rv,inverse.reshape(-1,3))

if __name__ == '__main__':
    unittest.main()
