import unittest
from unittest.mock import patch
from windows_integration import register_projects, open_command, PROG_ID

class Handle:
    def __init__(self, values): self.values=values
    def __enter__(self): return self
    def __exit__(self, *args): pass

class Registry:
    HKEY_CURRENT_USER=1
    REG_SZ=1
    def __init__(self): self.data={}
    def CreateKey(self, root, key):
        return Handle(self.data.setdefault(key, {}))
    def SetValueEx(self, handle, name, reserved, kind, value): handle.values[name]=value
    def QueryValueEx(self, handle, name):
        if name not in handle.values: raise FileNotFoundError()
        return handle.values[name], self.REG_SZ

class WindowsIntegrationTests(unittest.TestCase):
    def test_register_quotes_paths_and_is_repeatable(self):
        registry=Registry()
        exe='C:/A folder/ReliefStudio.exe'
        register_projects(exe, registry, False)
        expected=dict((key,dict(value)) for key,value in registry.data.items())
        register_projects(exe, registry, False)
        self.assertEqual(registry.data,expected)
        self.assertEqual(registry.data['Software\\Classes\\'+PROG_ID+'\\shell\\open\\command'][''],open_command(exe))
        self.assertTrue(open_command(exe).endswith('" "%1"'))
        self.assertEqual(registry.data['Software\\Classes\\.relief'][''],PROG_ID)

    def test_existing_default_preserved(self):
        registry=Registry()
        registry.data['Software\\Classes\\.relief']={'':'OtherApp'}
        register_projects('C:/ReliefStudio.exe',registry,False)
        self.assertEqual(registry.data['Software\\Classes\\.relief'][''],'OtherApp')
        self.assertIn(PROG_ID,registry.data['Software\\Classes\\.relief\\OpenWithProgids'])
        self.assertFalse(any('UserChoice' in key for key in registry.data))

    def test_source_registration_explains_packaged_requirement(self):
        with patch('sys.frozen',False,create=True):
            with self.assertRaisesRegex(RuntimeError,'packaged'):
                register_projects()
