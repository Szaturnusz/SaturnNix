import unittest, tempfile, pathlib, shutil, subprocess, wave, math, struct, json
from engine import convert, FORMATS
from unittest.mock import patch, MagicMock
import release_check

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg tools missing')
class AudioIntegration(unittest.TestCase):
    def test_all_formats(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'tone.wav'
            with wave.open(str(p),'wb') as w:
                w.setparams((1,2,44100,0,'NONE','not compressed'))
                w.writeframes(b''.join(struct.pack('<h',int(10000*math.sin(2*math.pi*440*i/44100))) for i in range(44100)))
            for fmt in FORMATS:
                with self.subTest(fmt=fmt):
                    out=convert(p,d,fmt,normalize=True,log=lambda _:None)
                    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]))
                    self.assertEqual(info['streams'][0]['codec_type'],'audio')
                    self.assertGreater(out.stat().st_size,0)

class ReleaseTests(unittest.TestCase):
    def test_release(self):
        with patch('release_check.urllib.request.urlopen') as mock:
            response=mock.return_value.__enter__.return_value
            response.geturl.return_value=release_check.URL
            from packaging.version import Version
            current=Version(release_check.CURRENT)
            newer=f'{current.major}.{current.minor}.{current.micro+1}'
            response.read.return_value=json.dumps({'tag_name':'v'+newer}).encode()
            self.assertEqual(release_check.check(),newer)
            response.read.return_value=json.dumps({'tag_name':'v'+release_check.CURRENT}).encode()
            self.assertIsNone(release_check.check())
            response.geturl.return_value='https://example.com'
            with self.assertRaises(ValueError): release_check.check()
            response.geturl.return_value=release_check.URL
            response.read.return_value=b'x'*(1024*1024+1)
            with self.assertRaises(ValueError): release_check.check()
