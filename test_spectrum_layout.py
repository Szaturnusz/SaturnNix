import ast
import unittest
from pathlib import Path

class SpectrumLayoutTests(unittest.TestCase):
    def test_spectrum_geometry_not_changed_by_animation(self):
        tree=ast.parse(Path(__file__).with_name('main.py').read_text(encoding='utf-8'))
        tick=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='spectrum_tick')
        self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr in {'pack','pack_forget','grid','grid_remove','place','place_forget'} for n in ast.walk(tick)))
        history=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='history')
        self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr=='pack_forget' and 'spectrum_canvas' in ast.unparse(n) for n in ast.walk(history)))
