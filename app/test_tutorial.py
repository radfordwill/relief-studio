import tempfile
import unittest
from pathlib import Path
from preferences import read_preferences,write_preferences
from tutorial_ui import save_startup_choice

class TutorialTests(unittest.TestCase):
    def test_startup_choice_preserves_other_preferences(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'preferences.json'
            write_preferences(dict(printer='My printer',appearance='dark'),path)
            save_startup_choice(True,path)
            self.assertEqual(read_preferences(path),dict(printer='My printer',appearance='dark',tutorial_startup=False))
            save_startup_choice(False,path)
            self.assertTrue(read_preferences(path)['tutorial_startup'])
