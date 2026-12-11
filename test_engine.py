import unittest, tempfile, pathlib, wave, shutil, threading
from engine import convert, download
class EngineTests(unittest.TestCase):
    def test_cancel_before_conversion(self):
        event=threading.Event(); event.set()
        with self.assertRaises(RuntimeError): convert("missing.wav", ".", "MP3", cancel=event)
    def test_invalid_url(self):
        with self.assertRaises(ValueError):
            download('https://example.com', '.', 'MP3', False, threading.Event(), print)
    @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg missing')
    def test_preserve_and_collision(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'source.wav'
            with wave.open(str(p),'wb') as w:
                w.setparams((1,2,44100,0,'NONE','not compressed')); w.writeframes(b'\x00\x00'*44100)
            before=p.read_bytes(); a=convert(p,d,'WAV'); b=convert(p,d,'WAV')
            self.assertNotEqual(a,b); self.assertEqual(p.read_bytes(),before); self.assertTrue(a.exists())
if __name__=='__main__': unittest.main()

class FilesystemTests(unittest.TestCase):
    def test_link_fallback(self):
        import errno, tempfile, pathlib, wave, shutil
        from unittest.mock import patch
        from engine import convert
        if not shutil.which('ffmpeg'): self.skipTest('ffmpeg missing')
        with tempfile.TemporaryDirectory() as tmp:
            source=pathlib.Path(tmp)/'source.wav'
            with wave.open(str(source),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','not compressed')); w.writeframes(b'\0\0'*8000)
            with patch('engine.os.link',side_effect=OSError(errno.EOPNOTSUPP,'unsupported')):
                result=convert(source,tmp,'WAV')
            self.assertNotEqual(source,result)
            self.assertTrue(result.stat().st_size>0)
