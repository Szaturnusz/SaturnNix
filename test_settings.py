import unittest,tempfile
from pathlib import Path
from settings import load,save,DEFAULTS
class SettingsTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'; save(p,dict(DEFAULTS,theme='Light',threads=99)); self.assertEqual(load(p)['threads'],4); self.assertEqual(load(p)['theme'],'Light')
    def test_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'; p.write_text('{'); self.assertEqual(load(p),DEFAULTS)
