import io, unittest
from PIL import Image
from track_metadata import cover_thumbnail

class CoverTests(unittest.TestCase):
    def test_aspect_ratio(self):
        for dimensions in [(240,120),(120,240),(240,240)]:
            with self.subTest(dimensions=dimensions):
                b=io.BytesIO(); Image.new('RGB',dimensions,'red').save(b,'PNG')
                im=cover_thumbnail(b.getvalue())
                self.assertEqual(im.size,(120,120))
                self.assertEqual(im.getpixel((60,60)),(255,0,0))
                self.assertEqual(im.getpixel((0,0)),(255,0,0) if dimensions[0]==dimensions[1] else (23,35,56))
