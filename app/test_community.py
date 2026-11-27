"""Community migration regressions: real GUI paths without activation or a network."""
import ast
import os
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch


class CommunityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.env = patch.dict(os.environ, {'LOCALAPPDATA': cls.folder.name})
        cls.env.start()
        cls.old_state = Path(cls.folder.name) / 'Relief Studio Live-3db2e4a470ba' / 'activation.bin'
        cls.old_state.parent.mkdir()
        cls.old_state.write_bytes(b'corrupt old activation must be ignored')
        cls.preferences = patch('preferences.write_preferences')
        cls.preferences.start()
        cls.network = patch('socket.create_connection', side_effect=AssertionError('No activation network allowed'))
        cls.network.start()
        from app import App
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.app = App(cls.root, startup_tutorial=False)
        cls.app.sample()
        cls.app.colors()
        cls.root.update()
        cls.color = cls.app.active_color()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()
        cls.network.stop()
        cls.preferences.stop()
        cls.env.stop()
        cls.folder.cleanup()

    def test_no_activation_initialization_or_state_mutation(self):
        self.assertFalse(hasattr(self.app, 'license'))
        self.assertIsNotNone(self.color)
        self.assertEqual(self.old_state.read_bytes(), b'corrupt old activation must be ignored')
        self.assertEqual(list(Path(self.folder.name).rglob('*.*')), [self.old_state])

    def test_precision_controls_follow_print_mode_only(self):
        with patch.object(self.color, 'mode_id', return_value='detected'):
            self.color.refresh_access()
            for widget in (self.color.detail_box, self.color.custom_toggle, self.color.reset_count_button,
                           self.color.sculpt_toggle, *self.color.sculpt_boxes):
                self.assertEqual(str(widget.cget('state')), 'normal')
        with patch.object(self.color, 'mode_id', return_value='two_layers'):
            self.color.refresh_access()
            self.assertEqual(str(self.color.sculpt_toggle.cget('state')), 'disabled')
        self.color.refresh_access()

    def test_editing_workflows_open_without_an_entitlement(self):
        with patch.object(self.color, 'mode_id', return_value='detected'):
            with patch('region_ui.RegionPicker') as picker:
                self.color.pick_region()
                picker.assert_called_once_with(self.color)
            with patch('connected_height_ui.ConnectedHeightWindow') as connected:
                self.color.raise_connected()
                connected.assert_called_once_with(self.color)
        with patch('nesting_ui.NestingWindow') as compact:
            self.color.compact_relief()
            compact.assert_called_once_with(self.color)

    def test_exports_reach_save_dialog_without_an_entitlement(self):
        for native in (False, True, 'flash'):
            with self.subTest(native=native):
                with patch('color_ui.filedialog.asksaveasfilename', return_value='') as save_dialog, \
                     patch.object(self.color.profiles, 'settings', return_value={}), \
                     patch('flash_ui.choose_settings', return_value={}), \
                     patch('color_ui.messagebox.showerror') as errors:
                    self.color.save('.3mf', native=native)
                    errors.assert_not_called()
                    save_dialog.assert_called_once()

    def test_removed_activation_modules_are_not_imported(self):
        removed = {'license_ui', 'license_storage', 'offline_license', 'online_activation', 'test_licensing_core'}
        for file in Path(__file__).parent.glob('*.py'):
            if file.name.startswith('test_'):
                continue
            for node in ast.walk(ast.parse(file.read_text(encoding='utf-8'))):
                modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) else []
                self.assertTrue(removed.isdisjoint(modules), file.name)
