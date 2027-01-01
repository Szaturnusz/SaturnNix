import unittest, threading, tempfile, pathlib, wave, shutil, queue, sys, types
from unittest.mock import patch, Mock
from engine import supported_url,download,convert,conversion_fraction
from player import choose_track
from settings import load,save,DEFAULTS
from localization import LANGUAGES,CORE_KEYS,translate

class CoreTests(unittest.TestCase):
    def test_links(self):
        for link in ('https://youtube.com/watch?v=id','https://youtu.be/example','https://music.youtube.com/watch?v=abc&list=xyz','https://www.youtube.com/shorts/id','https://www.youtube.com/live/id'):
            self.assertEqual(supported_url(link),link)
        for link in ('https://youtube.com/','https://youtube.com/watch','https://example.com/song','http://youtube.com/watch?v=id','https://user@youtube.com/watch?v=id','https://youtube.com:444/watch?v=id','https://youtube.com/watch?v=id\n'):
            with self.subTest(link=link),self.assertRaises(ValueError): supported_url(link)
    def test_playlist_opt_in(self):
        url='https://youtube.com/playlist?list=example'
        with self.assertRaisesRegex(ValueError,'lista'): supported_url(url)
        self.assertEqual(supported_url(url,True),url)
        observed=[]
        class Fake:
            def __init__(self,options): observed.append(options)
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def download(self,urls): return 1
        with tempfile.TemporaryDirectory() as d,patch.dict(sys.modules,{'yt_dlp':types.SimpleNamespace(YoutubeDL=Fake)}):
            for flag in (False,True):
                with self.assertRaises(RuntimeError): download('https://youtube.com/watch?v=id&list=example',d,'MP3',False,threading.Event(),lambda _:None,playlist=flag)
            self.assertTrue(observed[0]['noplaylist'])
            self.assertFalse(observed[1]['noplaylist'])
            self.assertEqual(observed[1]['playlistend'],50)
    def test_actual_ffmpeg_progress(self):
        if not (shutil.which('ffmpeg') and shutil.which('ffprobe')): self.skipTest('FFmpeg unavailable')
        with tempfile.TemporaryDirectory() as d:
            src=pathlib.Path(d)/'fixture.wav'
            with wave.open(str(src),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','not compressed')); w.writeframes(b'\0\0'*16000)
            data=src.read_bytes(); updates=[]
            out=convert(src,d,'WAV',progress=updates.append,log=lambda _:None)
            self.assertEqual(data,src.read_bytes())
            self.assertEqual(updates[0],(0.0,'Konvertálás'))
            self.assertEqual(updates[-1],(1.0,'Kész'))
            self.assertIn((.98,'Metaadatok és mentés'),updates)
            self.assertTrue(out.is_file())
    def test_progress_parsing(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'progress.txt'
            p.write_text('out_time_us=2000000\nprogress=continue\nout_time_us=4000000\nprogress=continue\n')
            self.assertAlmostEqual(conversion_fraction(p,10),.4)
            self.assertEqual(conversion_fraction(p,0),0)
            self.assertEqual(conversion_fraction(p,1),.98)
    def test_player_shuffle_and_sequence(self):
        paths=['a','b','c']
        for _ in range(20): self.assertIn(choose_track(paths,'a',1,True),('b','c'))
        self.assertEqual(choose_track(paths,'a',-1),'c')
        self.assertEqual(choose_track(paths,'b',1),'c')
        self.assertEqual(choose_track(['a'],'a',1,True),'a')
        self.assertIsNone(choose_track([],'a',1,True))
    def test_settings_migration(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'settings.json'
            save(p,{'volume':27,'repeat_track':True,'shuffle_tracks':True})
            a=load(p)
            self.assertEqual(a['volume'],27)
            self.assertTrue(a['repeat_track'] and a['shuffle_tracks'])
            save(p,{'volume':-200,'repeat_track':'bad','shuffle_tracks':1})
            a=load(p); self.assertEqual(a['volume'],0); self.assertFalse(a['repeat_track'] or a['shuffle_tracks'])
            save(p,{})
            self.assertEqual(load(p),DEFAULTS)
    def test_ui_rejects_before_queuing(self):
        from main import App
        app=types.SimpleNamespace(url=Mock(),is_local=App.is_local,playlist=Mock(),jobs=queue.Queue(),tr=lambda key:key)
        app.url.get.return_value='https://example.com/song'
        app.playlist.get.return_value=False
        with patch('main.messagebox.showwarning') as warning: App.add(app)
        warning.assert_called_once(); self.assertTrue(app.jobs.empty())
    def test_localization(self):
        for lang in LANGUAGES:
            for key in CORE_KEYS: self.assertTrue(translate(lang,key))
