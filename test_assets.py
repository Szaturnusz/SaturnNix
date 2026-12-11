import unittest
from studio_assets import decode,_DATA
class AssetTests(unittest.TestCase):
    def test_all_png(self):
        for ident in _DATA:
            with self.subTest(ident=ident):
                im=decode(*ident.split(':')); self.assertEqual(im.size,(96,96)); self.assertEqual(im.mode,'RGBA'); self.assertIsNotNone(im.getbbox())
