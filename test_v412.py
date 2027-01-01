"""Artwork, close behavior and Cinnamon installation regression tests."""
import io, os, tempfile, unittest, threading, json
from pathlib import Path
from unittest.mock import patch,Mock
from PIL import Image
from panel_artwork import PanelArtwork
from panel_install import install_panel,UUID

class PanelTests(unittest.TestCase):
    def test_artwork_cache_is_bounded_and_private(self):
        cache=PanelArtwork();root=cache.root
        try:
            fallback=cache.create(None)
            self.assertEqual(fallback,cache.create(None))
            for i in range(12):
                data=io.BytesIO();Image.new('RGB',(16,16),(i*17,20,45)).save(data,format='PNG')
                uri=cache.create(data.getvalue())
                self.assertTrue(uri.startswith(root.as_uri()))
            self.assertLessEqual(len(list(root.glob('*.png'))),8)
            self.assertEqual(len(cache.files),8)
        finally:cache.close()
        self.assertFalse(root.exists())
    def test_close_buttons_call_exit_without_question(self):
        from main import App
        target=Mock();target.shutdown=threading.Event()
        with patch('main.messagebox.askyesno',side_effect=AssertionError('unexpected question')):
            App.close_app(target);App.close_mini(target)
        self.assertEqual(target.exit_app.call_count,2);target.mini_player.assert_not_called();target.restore_main.assert_not_called()
    def test_install_preserves_other_applets_and_respects_removal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);marker=root/'marker'
            config={'enabled-applets':['panel1:left:0:menu@cinnamon.org:0','panel1:right:5:sound@cinnamon.org:9'],'panels-enabled':['1:0:bottom'],'next-applet-id':20}
            def write(k,v):config[k]=v
            original=list(config['enabled-applets'])
            with patch.dict(os.environ,{'XDG_CURRENT_DESKTOP':'X-Cinnamon','XDG_DATA_HOME':d}),patch('panel_install.gget',side_effect=lambda k:config[k]),patch('panel_install.gset',side_effect=write):
                self.assertTrue(install_panel(marker))
                self.assertEqual(config['enabled-applets'][:-1],original)
                self.assertEqual(config['enabled-applets'][-1],f'panel1:center:0:{UUID}:20')
                self.assertTrue((root/'cinnamon/applets'/UUID/'applet.js').is_file())
                config['enabled-applets']=original
                self.assertFalse(install_panel(marker))
                self.assertEqual(config['enabled-applets'],original)
