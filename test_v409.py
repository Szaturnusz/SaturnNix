import unittest,tempfile,pathlib,threading,queue,json,types,subprocess,wave,shutil,time,sys
from unittest.mock import patch,Mock
from engine import convert,quality_args
from diagnostics_helpers import estimate_size
from diagnostics import preflight,repair_hint
from job_queue import DurableQueue
from localization import LANGUAGES,V409_KEYS,translate

def job(path):
    return (str(path),str(pathlib.Path(path).parent),'WAV',False,True,False,False,
            {'threads':1,'fragments':1,'wave_bits':24,'channels':2,'sample_rate':48000})
class AudioOutput(unittest.TestCase):
    def test_validate(self):
        self.assertIn('2',quality_args('WAV',None,48000,False,24,2))
        for args in [('MP3',None,None,False,24,2),('WAV',None,None,False,20,2),('WAV',None,None,False,24,3)]:
            with self.assertRaises(ValueError):quality_args(*args)
        self.assertEqual(estimate_size({'duration':2,'sample_rate':48000,'channels':1},'WAV',sample_rate=48000,wave_bits=24,channels=2),576044)
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg absent')
    def test_real_wav_bitdepth_channels(self):
        with tempfile.TemporaryDirectory() as d:
            src=pathlib.Path(d)/'fixture.wav'
            with wave.open(str(src),'wb') as w:w.setparams((1,2,44100,0,'NONE','not compressed')); w.writeframes(b'\0\0'*22050)
            original=src.read_bytes()
            for bits in (16,24,32):
                for channels in (1,2):
                    with self.subTest(bits=bits,channels=channels):
                        updates=[]
                        out=convert(src,d,'WAV',sample_rate=48000,wave_bits=bits,channels=channels,stats=updates.append,log=lambda _:None)
                        stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]))['streams'][0]
                        self.assertEqual(stream['bits_per_sample'],bits);self.assertEqual(stream['channels'],channels);self.assertEqual(stream['sample_rate'],'48000')
                        self.assertEqual(updates[-1][1],out.stat().st_size)
                        self.assertEqual(src.read_bytes(),original)
class QueueControls(unittest.TestCase):
    def test_exact_cancel_and_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);path=root/'jobs.json';q=DurableQueue(path)
            for name in ('a','b','c'):q.put_nowait(job(root/(name+'.wav')))
            ids=[j[-1]['job_id'] for j in q.queue];self.assertEqual(len(set(ids)),3)
            q.get_nowait();cancel=threading.Event()
            self.assertEqual(q.cancel_job(ids[1],cancel),'pending');self.assertFalse(cancel.is_set())
            self.assertEqual(q.cancel_job(ids[0],cancel),'active');self.assertTrue(cancel.is_set())
            q.finish();q.close()
            q=DurableQueue(path);self.assertEqual(q.qsize(),1);j=q.get_nowait();self.assertEqual(j[-1]['job_id'],ids[2]);self.assertEqual(j[-1]['wave_bits'],24);self.assertEqual(j[-1]['channels'],2);q.finish();q.close()
    def test_legacy_job_migration_and_atomic_remove(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);p=root/'jobs.json';old=list(job(root/'a.wav'));old[-1]={}
            p.write_text(json.dumps({'version':1,'pending':[old],'active':None,'failed':[]}))
            q=DurableQueue(p);ident=q.queue[0][-1]['job_id'];self.assertEqual(len(ident),32)
            with patch('job_queue.os.replace',side_effect=OSError('disk')):
                with self.assertRaises(OSError):q.remove_pending(ident)
            self.assertEqual(q.qsize(),1);self.assertTrue(q.remove_pending(ident));q.close()
class Playback(unittest.TestCase):
    def test_prepared_media_reuse(self):
        from player import Player
        p=Player.__new__(Player);p.vlc=types.SimpleNamespace(MediaParseFlag=types.SimpleNamespace(local=0));p.instance=Mock();p.player=Mock();p.eq_enabled=False;p.eq_values=[0]*10;p.eq_preamp=0;p.prepared_media=None;p.prepared_path=None
        media=Mock();p.instance.media_new_path.return_value=media;p.player.play.return_value=0
        p.prepare('fixture.wav');p.prepare('fixture.wav');p.play('fixture.wav')
        p.instance.media_new_path.assert_called_once_with('fixture.wav');media.parse_with_options.assert_called_once()
        p.player.set_media.assert_called_once_with(media);media.release.assert_called_once();self.assertIsNone(p.prepared_media)
    def test_app_starts_before_art(self):
        from main import App
        order=[];p=types.SimpleNamespace(play=lambda path:order.append('audio'),volume=lambda v:None)
        a=types.SimpleNamespace(playing_path=None,resume_target=None,volume_value=50,get_player=lambda:p,select_track=lambda path:order.append('art'),selected_media={},config={},highlight_tracks=lambda *a:None)
        App.play_track(a,'fixture.wav');self.assertEqual(order,['audio','art'])
class DependencyChecks(unittest.TestCase):
    def test_repair_hint(self):
        self.assertEqual(repair_hint([('ffmpeg',False,True),('ffprobe',False,True),('VLC / libVLC',False,True)],'Linux'),'sudo apt install ffmpeg vlc')
        self.assertEqual(repair_hint([('MPRIS / D-Bus',False,False)],'Linux'),'')
    def test_preflight_actual(self):
        rows=preflight();names={row[0] for row in rows}
        self.assertTrue({'ffmpeg','ffprobe','VLC / libVLC','yt_dlp'}<=names)
        self.assertTrue(all(type(ok) is bool for _,ok,_ in rows))
    def test_languages(self):
        for lang in LANGUAGES:
            for key in V409_KEYS:self.assertTrue(translate(lang,key))

@unittest.skipUnless(sys.platform.startswith('linux'),'Linux dummy-output integration')
class NativePlayback(unittest.TestCase):
    def test_two_silent_tracks_with_vlc_dummy_output(self):
        try:
            import vlc
            if not vlc.libvlc_get_version():self.skipTest('VLC unavailable')
        except Exception:self.skipTest('VLC unavailable')
        from player import Player
        with tempfile.TemporaryDirectory() as d:
            paths=[]
            for name in ('a','b'):
                f=pathlib.Path(d)/(name+'.wav');paths.append(str(f))
                with wave.open(str(f),'wb') as w:w.setparams((1,2,44100,0,'NONE','not compressed'));w.writeframes(b'\0\0'*22050)
            p=Player.__new__(Player)
            p.vlc=vlc;p.instance=vlc.Instance('--no-video','--aout=dummy','--quiet')
            if p.instance is None:self.skipTest('VLC dummy output unavailable')
            p.player=p.instance.media_player_new();p.eq=vlc.AudioEqualizer();p.eq_enabled=False;p.eq_values=[0]*10;p.eq_preamp=0;p.prepared_media=None;p.prepared_path=None
            try:
                p.play(paths[0]);p.prepare(paths[1]);self.assertEqual(p.prepared_path,paths[1])
                deadline=time.monotonic()+5
                while p.player.get_state()!=vlc.State.Ended and time.monotonic()<deadline:time.sleep(.02)
                self.assertEqual(p.player.get_state(),vlc.State.Ended)
                p.play(paths[1]);self.assertIsNone(p.prepared_media)
                deadline=time.monotonic()+5
                while p.player.get_state()!=vlc.State.Ended and time.monotonic()<deadline:time.sleep(.02)
                self.assertEqual(p.player.get_state(),vlc.State.Ended)
            finally:p.close()
