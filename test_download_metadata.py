import unittest, tempfile, pathlib, subprocess, threading, sys, types, json
from unittest.mock import patch
from PIL import Image
from engine import download, FORMATS
from track_metadata import read_track
class DownloadMetadata(unittest.TestCase):
    def test_sidecar_all_formats(self):
        class Fake:
            def __init__(self,opts): self.opts=opts
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def download(self,urls):
                p=pathlib.Path(self.opts['outtmpl']).parent/'Artist - Title [id]'
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=0.3','-metadata','title=Wrong title','-c:a','libopus',str(p)+'.webm'],check=True)
                pathlib.Path(str(p)+'.info.json').write_text(json.dumps({'track':'Title','artist':'Artist','album':'Album'}))
                Image.new('RGB',(64,32),'blue').save(str(p)+'.webp')
                return 0
        with tempfile.TemporaryDirectory() as d, patch.dict(sys.modules,{'yt_dlp':types.SimpleNamespace(YoutubeDL=Fake)}):
            for fmt in FORMATS:
                with self.subTest(fmt=fmt):
                    out=download('https://youtube.com/watch?v=id',pathlib.Path(d)/fmt,fmt,False,threading.Event(),lambda _:None,artwork=True)[0]
                    m=read_track(out)
                    self.assertEqual((m['title'],m['artist'],m['album']),('Title','Artist','Album'))
                    self.assertTrue(m['art'])
