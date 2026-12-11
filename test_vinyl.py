import unittest,io
from PIL import Image
from vinyl import record
from studio_assets import decode
class VinylTests(unittest.TestCase):
    def test_record(self):
        b=io.BytesIO(); Image.new('RGB',(80,40),'red').save(b,format='PNG'); im=record(b.getvalue()); self.assertEqual(im.size,(184,184)); self.assertEqual(im.getpixel((0,0))[3],0); self.assertGreater(im.getpixel((80,80))[0],200); self.assertNotEqual(im.tobytes(),im.rotate(16).tobytes())
    def test_fallback(self):
        self.assertEqual(record(b'bad').size,(184,184))
    def test_icons(self):
        for name in ('repeat','shuffle'):
            for mode in ('light','dark'): self.assertEqual(decode(name,mode).size,(96,96))
