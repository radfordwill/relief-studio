import tempfile
import unittest
from pathlib import Path
from PIL import Image
from relief import open_image
from filament_records import FilamentColor,filament_label

class ImportTests(unittest.TestCase):
    def test_heic_decode_and_rgb_project_source(self):
        from pillow_heif import register_heif_opener
        register_heif_opener()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'photo.HEIC'
            Image.new('RGB',(24,32),(210,40,60)).save(path,format='HEIF',quality=95)
            image=open_image(path)
            self.assertEqual(image.size,(24,32));self.assertEqual(image.mode,'RGB')
            self.assertLess(max(abs(a-b) for a,b in zip(image.getpixel((12,16)),(210,40,60))),12)

    def test_unspecified_product_is_hidden_not_lost(self):
        record=dict(brand='Example',product='Not specified in source',material='PLA',name='Warm Yellow',color='#FFFF00',td=None,source='Test')
        color=FilamentColor('#FFFF00',record)
        self.assertNotIn('Not specified',filament_label(color))
        self.assertIn('Warm Yellow',filament_label(color))
        self.assertEqual(color.filament['product'],'Not specified in source')
