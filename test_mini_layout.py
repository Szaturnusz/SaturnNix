import ast, unittest
from pathlib import Path
class MiniLayoutTests(unittest.TestCase):
    def test_ctk_place_dimensions(self):
        tree=ast.parse(Path(__file__).with_name('mini_player.py').read_text(encoding='utf-8'))
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='place' and ast.unparse(n.func.value)!='self.canvas':
                self.assertFalse({'width','height'} & {k.arg for k in n.keywords})
    def test_restore_button(self):
        source=Path(__file__).with_name('mini_player.py').read_text(encoding='utf-8')
        self.assertIn("geometry('440x420')",source)
        self.assertIn("app.tr('Főablak megnyitása')",source)
        self.assertIn('command=app.restore_main',source)
        self.assertIn('height=34',source)

    def test_native_window_controls_only(self):
        source=Path(__file__).with_name('mini_player.py').read_text(encoding='utf-8')
        self.assertNotIn('textbtn(head',source)
        self.assertNotIn('toggle_pin',source)
        self.assertNotIn("attributes('-topmost',True)",source)
        self.assertIn("self.protocol('WM_DELETE_WINDOW',app.close_mini)",source)
