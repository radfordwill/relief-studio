import unittest
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image
from colors import detect, labels, bands, guide, perceptual_rgb
from relief import make_mesh, validate, export

class ColorTests(unittest.TestCase):
    def test_shaded_art_retains_dark_separation_and_green(self):
        swatches=[(35,30,20),(75,73,45),(145,80,50),(160,150,100),(130,210,25),(245,245,240)]
        pixels=np.repeat(np.array(swatches,dtype=np.uint8),[300,250,150,120,150,30],axis=0)
        image=Image.fromarray(pixels.reshape(20,50,3))
        palette=detect(image,6)
        self.assertEqual(len(palette),6)
        ids=labels(image,palette,image.size,{'color_metric':'oklab-v1'})
        np.testing.assert_array_equal(np.array(palette,dtype=np.uint8)[ids],np.array(image))
        for count in (2,4,5,6):
            self.assertEqual(len(detect(image,count)),count)

    def test_perceptual_matching_and_legacy_mapping(self):
        image=Image.fromarray(np.array([[(180,180,80),(80,130,50),(90,40,60)]],dtype=np.uint8))
        palette=[(40,35,25),(130,200,30),(190,170,130)]
        rgb=np.asarray(image,dtype=float)
        expected=((rgb[:,:,None,:]-np.array(palette))**2).sum(axis=3).argmin(axis=2)
        np.testing.assert_array_equal(labels(image,palette,image.size),expected)
        a=perceptual_rgb(rgb)*[1,1.3,1.3]
        b=perceptual_rgb(palette)*[1,1.3,1.3]
        expected=((a[:,:,None,:]-b)**2).sum(axis=3).argmin(axis=2)
        np.testing.assert_array_equal(labels(image,palette,image.size,{'color_metric':'oklab-v1'}),expected)
        np.testing.assert_allclose(perceptual_rgb([[0,0,0],[255,255,255]])[:,0],[0,100],atol=.001)

    def test_duplicate_whites_do_not_consume_slots(self):
        pixels = [(255,255,255)]*300 + [(245,245,245)]*250 + [(230,232,231)]*200
        pixels += [(0,0,0)]*100 + [(220,20,20)]*60 + [(20,30,210)]*50 + [(245,200,15)]*40
        image = Image.fromarray(np.array(pixels,dtype=np.uint8).reshape(20,50,3))
        six = detect(image,6)
        self.assertEqual(len(six),5)
        self.assertEqual(sum(min(c)>=220 and max(c)-min(c)<=25 for c in six),1)
        self.assertIn((220,20,20),six)
        self.assertIn((20,30,210),six)
        self.assertEqual(len(detect(image,4)),4)
        self.assertEqual(detect(image,4),detect(image,4))

    def setUp(self):
        self.image = Image.fromarray(np.array([[[0,0,0],[255,0,0]],[[0,0,255],[255,255,255]]],dtype=np.uint8))

    def test_palette_and_assignment(self):
        palette = detect(self.image,4)
        self.assertEqual(set(palette),{(0,0,0),(255,0,0),(0,0,255),(255,255,255)})
        ids = labels(self.image,palette,(2,2))
        np.testing.assert_array_equal(np.array(palette)[ids],np.array(self.image))
        reversed_ids = labels(self.image,palette[::-1],(2,2))
        np.testing.assert_array_equal(reversed_ids,len(palette)-1-ids)

    def test_layer_alignment_and_guide(self):
        ends, heights = bands(6,.64,1.76,.08)
        self.assertEqual(ends[0],8)
        self.assertEqual(ends[-1],30)
        self.assertTrue(np.all(np.diff(ends)>=1))
        np.testing.assert_allclose(heights/.08,ends)
        text = guide(['black','white'],['#000000','#ffffff'],np.array([8,12]),.08)
        self.assertIn('start before layer 9',text)
        self.assertIn('Previous layer top: 0.640 mm',text)
        self.assertIn('top Z is 0.720 mm',text)

    def test_color_mesh(self):
        palette = detect(self.image,4)
        ids = labels(self.image,palette,(2,2))
        _,heights = bands(4,.64,1.76,.08)
        v,f,_ = make_mesh(self.image,width=2,height=2,pitch=2,heights=heights[ids])
        validate(v,f)
        np.testing.assert_allclose(v[:4,2].reshape(2,2),heights[ids][::-1])
        self.assertEqual(v[:,2].min(),0)

    def test_flat_and_invalid(self):
        self.assertEqual(len(detect(Image.new('RGB',(10,10),'red'),6)),1)
        for args in [(6,.64,.08,.08),(2,.64,1,0),(2,.64,1,float('nan'))]:
            with self.assertRaises(ValueError): bands(*args)
        ends,heights = bands(1,.65,1.76,.08)
        self.assertAlmostEqual(heights[0],.72)

    def test_embedded_materials(self):
        palette = detect(self.image,4)
        ids = labels(self.image,palette,(2,2))
        _,heights = bands(4,.64,1.76,.08)
        v,f,_ = make_mesh(self.image,width=2,height=2,pitch=2,heights=heights[ids])
        names = ['Black & gray','Blue "PLA"','Red <warm>','White']
        colors = ['#000000','#0000ff','#ff0000','#ffffff']
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'colored.3mf'
            export(path,v,f,color_plan=dict(names=names,colors=colors,heights=heights.tolist()))
            with zipfile.ZipFile(path) as z:
                root = ET.fromstring(z.read('3D/3dmodel.model'))
            ns = {'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
            materials = root.findall('m:resources/m:basematerials/m:base',ns)
            self.assertEqual([e.attrib['name'] for e in materials],names)
            self.assertEqual([e.attrib['displaycolor'] for e in materials],[c.upper()+'FF' for c in colors])
            triangles = root.findall('.//m:triangle',ns)
            self.assertEqual(len(triangles),len(f))
            for t in triangles:
                self.assertEqual(t.attrib['pid'],'2')
                self.assertEqual(t.attrib['p1'],t.attrib['p2'])
                self.assertEqual(t.attrib['p1'],t.attrib['p3'])
                self.assertLess(int(t.attrib['p1']),len(colors))
            rv = np.array([[float(e.attrib[k]) for k in ('x','y','z')] for e in root.findall('.//m:vertex',ns)])
            rf = np.array([[int(e.attrib[k]) for k in ('v1','v2','v3')] for e in triangles])
            validate(rv,rf)
            np.testing.assert_allclose(rv,v)
            self.assertEqual(len(root.findall('.//m:object',ns)),1)

if __name__ == '__main__': unittest.main()
