import ast
import unittest
from pathlib import Path

class LibraryLayoutTests(unittest.TestCase):
    def test_ctk_place_does_not_pass_dimensions(self):
        tree = ast.parse(Path(__file__).with_name('main.py').read_text(encoding='utf-8'))
        history = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'history')
        labels = {'now_label','track_label','artist_label','album_label','format_label'}
        found = set()
        for n in ast.walk(history):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'place':
                target = n.func.value
                if isinstance(target, ast.Attribute) and target.attr in labels:
                    found.add(target.attr)
                    self.assertFalse({'width','height'} & {k.arg for k in n.keywords})
        self.assertEqual(found, labels)
