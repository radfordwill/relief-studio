import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from PIL import Image
from preferences import read_preferences,write_preferences
from color_ui import ColorWindow

class PreferenceTests(unittest.TestCase):
    def test_roundtrip_and_corrupt_preferences(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'preferences.json'
            data=dict(printer='K2',material='PLA',profiles_path='C:/profiles')
            write_preferences(data,path)
            self.assertEqual(read_preferences(path),data)
            path.write_text('broken')
            self.assertEqual(read_preferences(path),{})

    def test_count_change_rebuilds_existing_six_rows(self):
        rows=[dict(source=(i,i,i),color='#000000',name='name') for i in range(6)]
        state=SimpleNamespace(count=SimpleNamespace(get=lambda:'5'),applied_count=6,rows=rows,
                              image=Image.new('RGB',(2,2)),settings=dict(width=2,height=2),draw_rows=lambda:None,
                              palette_style=SimpleNamespace(get=lambda:'Preserve vivid accents'),
                              mode_id=lambda:'detected',applied_mode='detected')
        with patch('color_ui.detect',return_value=[(i,i,i) for i in range(5)]) as detection:
            ColorWindow.sync_palette(state)
            self.assertEqual(len(state.rows),5)
            self.assertEqual(state.applied_count,5)
            detection.assert_called_once_with(state.image,5,"vivid")
        state.rows.pop()
        ColorWindow.sync_palette(state)
        self.assertEqual(len(state.rows),4) # manual removal survives unchanged count
        state.count=SimpleNamespace(get=lambda:'invalid')
        with self.assertRaises(ValueError): ColorWindow.sync_palette(state)

