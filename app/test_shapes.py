import unittest,tempfile,zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from relief import make_mesh,validate,export,dimensions
from shapes import contains,mask,frame_image,cut_preview,detection_image,validate_shape
from colors import bordered_labels,frame_mask

class ShapeTests(unittest.TestCase):
    def test_smooth_closed_footprints_and_dimensions(self):
        for kind,w,h in [('Circle',30,30),('Oval',30,50),('Rounded rectangle',30,50)]:
            for pitch in (1,1.1,3):
                shape=dict(kind=kind,radius=7)
                v,f,_=make_mesh(Image.new('L',(20,20),0),width=w,height=h,pitch=pitch,shape=shape,base=1,depth=0)
                vol=validate(v,f)
                np.testing.assert_allclose(v.min(axis=0),[0,0,0],atol=1e-8)
                np.testing.assert_allclose(v.max(axis=0),[w,h,1],atol=1e-8)
                self.assertTrue(contains(v[:,0],v[:,1],w,h,shape).all())
                area=np.pi*w*h/4 if kind!='Rounded rectangle' else w*h-(4-np.pi)*49
                self.assertLess(abs(vol-area)/area,.04)

    def test_border_and_color_mesh_export(self):
        image=Image.new('RGB',(40,50),'red')
        for kind in ('Circle','Oval','Rounded rectangle'):
            s=dict(kind=kind,radius=5);w=30;h=30 if kind=='Circle' else 40
            size=dimensions(w,h,1)
            ids=bordered_labels(image,[(255,0,0)],size,w,h,2,{'shape':s})
            self.assertTrue(np.all(ids[~mask(size,w,h,s,2)]==1))
            np.testing.assert_array_equal(frame_mask(size,w,h,2,s),~mask(size,w,h,s,2))
            v,f,_=make_mesh(image,width=w,height=h,pitch=1,shape=s,heights=np.array([1.,2.])[ids]);validate(v,f)
            nx,ny=size;top=v[:nx*ny];boundary=np.r_[np.arange(nx),np.arange((ny-1)*nx,ny*nx),np.arange(0,nx*ny,nx),np.arange(nx-1,nx*ny,nx)]
            self.assertTrue(np.all(top[boundary,2]==2))
            with tempfile.TemporaryDirectory() as d:
                for ext in ('stl','3mf'):
                    path=Path(d)/('shape.'+ext);export(path,v,f);self.assertGreater(path.stat().st_size,100)

    def test_framing_alpha_and_hidden_colors(self):
        image=Image.new('RGB',(100,50),'red');image.paste('blue',(50,0,100,50))
        shape=dict(kind='Circle',zoom=2,x=1,y=0)
        framed=frame_image(image,(41,41),30,30,shape)
        self.assertEqual(framed.getpixel((20,20)),(255,0,0))
        preview=cut_preview(framed,30,30,shape)
        self.assertEqual(preview.getpixel((0,0))[3],0)
        self.assertEqual(preview.getpixel((20,20))[3],255)
        im=Image.new('RGB',(41,41),'red');a=np.array(im);a[~mask(im.size,30,30,shape)]=[0,0,255]
        packed=detection_image(Image.fromarray(a),dict(width=30,height=30,shape=shape))
        self.assertTrue(np.all(np.array(packed)==[255,0,0]))

    def test_invalid_shapes(self):
        for shape in ({'kind':'bad'},{'kind':'Circle'},{'kind':'Oval','zoom':0},{'kind':'Rounded rectangle','radius':40}):
            with self.assertRaises(ValueError):validate_shape(shape,30,50)
        with self.assertRaises(ValueError):make_mesh(Image.new('L',(2,2)),width=1,height=1,pitch=1,shape={'kind':'Circle'})

    def test_native_color_assignment_and_project_roundtrip(self):
        import json
        from colors import bands
        from native_3mf import export_native
        from creality_profiles import Profiles,bundled_profiles
        from project import save_project,load_project
        shape=dict(kind='Rounded rectangle',radius=5,zoom=1.5,x=.5,y=-.25)
        settings=dict(width=30.,height=40.,pitch=1.,base=.6,depth=1.,contrast=1.,invert=False,shape=shape)
        im=Image.new('RGB',(30,40),'red');ends,heights=bands(2,.6,1.,.1,.2)
        ids=bordered_labels(im,[(255,0,0)],(31,41),30,40,2,{'shape':shape})
        v,f,_=make_mesh(im,**settings,heights=heights[ids]);validate(v,f)
        profiles=Profiles(bundled_profiles());printer=profiles.printers()[0]
        config=profiles.settings(printer,profiles.materials(printer)[0],2,.1)
        config['_relief_first_layer']=.2
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'shape.3mf'
            export_native(path,v,f,None,'Creality Print / CFS',['#ff0000','#ffffff'],['Red','Border'],ends,.1,profile_settings=config)
            with zipfile.ZipFile(path) as z:
                config=json.loads(z.read('Metadata/project_settings.config'))
                self.assertEqual(config['filament_colour'],['#ff0000','#ffffff'])
            path=Path(folder)/'shape.relief';data=dict(version=1,settings=settings,color=None)
            save_project(path,im,data);_,restored=load_project(path);self.assertEqual(data,restored)
