"""The now-removed duplicate tray menu must not reappear."""
import unittest
from pathlib import Path
import tray_control

class MinimizedPanelContract(unittest.TestCase):
    def test_no_popup_tray_backend(self):
        from main import App
        self.assertFalse(hasattr(App,'start_tray'))
        self.assertFalse(hasattr(tray_control,'create_tray'))
        self.assertFalse(hasattr(tray_control,'tray_snapshot'))
        root=Path(__file__).parent
        self.assertFalse((root/'tray_linux.py').exists())
        self.assertNotIn('pystray',(root/'requirements.txt').read_text())
        self.assertNotIn('tray_linux.py',(root/'build_linux.sh').read_text())
    def test_native_minimized_gate(self):
        js=(Path(__file__).parent/'cinnamon-panel'/'applet.js').read_text()
        self.assertIn('global.display.get_tab_list',js)
        self.assertIn('windows.every(w=>w.minimized)',js)
        self.assertIn('!this.minimized()) {this.actor.hide();this.stopAnimation();return;}',js)
