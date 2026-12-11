import unittest,tempfile,subprocess,io
from pathlib import Path
from PIL import Image
from metadata_writer import write_tags
from track_metadata import read_track
from engine import convert,FORMATS
class MetadataRoundtrip(unittest.TestCase):
    def test_all_formats(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/'source.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=1',str(source)],check=True)
            b=io.BytesIO(); Image.new('RGB',(32,32),'red').save(b,'PNG')
            tags={'title':'Árvíztűrő','artist':'Teszt előadó','album':'Album','genre':'Techno','date':'2025','tracknumber':'2/10','composer':'Szerző','comment':'Megjegyzés','lyrics':'Szöveg'}
            write_tags(source,tags,b.getvalue())
            for fmt in FORMATS:
                with self.subTest(fmt=fmt):
                    out=convert(source,root/fmt,fmt,log=lambda _:None)
                    m=read_track(out)
                    if fmt=='AAC':
                        self.assertEqual(out.suffix,'.aac')
                        probe=subprocess.check_output(['ffprobe','-v','error','-show_entries','format=format_name','-of','default=nw=1:nk=1',str(out)],text=True).strip()
                        self.assertEqual(probe,'aac')
                        subprocess.run(['ffmpeg','-v','error','-i',str(out),'-map','0:a:0','-f','null','-'],check=True)
                    for key,value in tags.items(): self.assertEqual(m.get(key),value,key)
                    self.assertTrue(m['art'])
