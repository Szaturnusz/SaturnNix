import tempfile, unittest, pathlib, shutil, wave, struct
from library_tools import duplicates,waveform
class LibraryTests(unittest.TestCase):
    def test_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            a,b,c=[pathlib.Path(d)/x for x in 'abc']; a.write_bytes(b'abc'); b.write_bytes(b'abc'); c.write_bytes(b'xyz')
            self.assertEqual(duplicates([a,b,c,a]),[[a,b]])
    @unittest.skipUnless(shutil.which('ffmpeg'),'ffmpeg required')
    def test_wave(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'a.wav'
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,8000,0,'NONE','not compressed')); f.writeframes(struct.pack('<h',10000)*8000)
            result=waveform(p); self.assertTrue(result); self.assertLessEqual(len(result),200); self.assertGreater(max(result),0)
