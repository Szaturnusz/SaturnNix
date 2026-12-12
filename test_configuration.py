import unittest, tempfile, pathlib, json
from settings import load, DEFAULTS
class ConfigurationTests(unittest.TestCase):
    def test_invalid_language_types(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'settings.json'
            for value in ([], {}, None, 42):
                p.write_text(json.dumps({'language':value,'threads':3}))
                self.assertEqual(load(p)['language'],DEFAULTS['language'])
                self.assertEqual(load(p)['threads'],3)
    def test_invalid_root(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'settings.json'
            for value in ([], None, 42):
                p.write_text(json.dumps(value))
                self.assertEqual(load(p),DEFAULTS)
