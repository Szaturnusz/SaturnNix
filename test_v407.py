import unittest,tempfile,pathlib,threading,queue,json,types,subprocess,wave,shutil,time
from unittest.mock import patch,Mock
from engine import quality_args,run_download,transient_error,convert,FORMATS
from job_queue import DurableQueue
from settings import load,save
from localization import LANGUAGES,V407_KEYS,translate

def job(path,fmt='MP3'):
    return (str(path),str(pathlib.Path(path).parent),fmt,False,True,False,False,
            {'threads':2,'fragments':2,'bitrate':128 if fmt=='MP3' else None,'sample_rate':48000})
class QualityTests(unittest.TestCase):
    def test_quality_options(self):
        self.assertIn('128k',quality_args('MP3',128,44100))
        self.assertIn('44100',quality_args('MP3',128,44100))
        self.assertIn('320k',quality_args('MP3'))
        self.assertIn('48000',quality_args('FLAC',normalize=True))
        for fmt,bitrate,rate in [('WAV',128,44100),('OPUS',128,44100),('MP3',128,96000),('MP3',111,44100),('FLAC',None,1)]:
            with self.assertRaises(ValueError): quality_args(fmt,bitrate,rate)
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable')
    def test_all_encoders_custom_rate(self):
        with tempfile.TemporaryDirectory() as d:
            src=pathlib.Path(d)/'silence.wav'
            with wave.open(str(src),'wb') as w: w.setparams((2,2,44100,0,'NONE','not compressed')); w.writeframes(b'\0\0\0\0'*22050)
            for fmt in FORMATS:
                with self.subTest(fmt=fmt):
                    result=convert(src,d,fmt,bitrate=128 if fmt not in ('WAV','FLAC') else None,sample_rate=48000,log=lambda _:None)
                    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(result)]))
                    self.assertEqual(info['streams'][0]['sample_rate'],'48000')
class RetryTests(unittest.TestCase):
    def test_transient_and_permanent(self):
        self.assertTrue(transient_error(TimeoutError('timed out')))
        self.assertTrue(transient_error(RuntimeError('HTTP Error 503: Service Unavailable')))
        for reason in ('403 Forbidden','429 Too Many Requests','private video','Requested format is not available','DRM','not available due to copyright'):
            self.assertFalse(transient_error(RuntimeError(reason)))
    def test_retry_success_and_cancel(self):
        attempts=[]
        class Y:
            def __init__(self,options): pass
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def download(self,urls):
                attempts.append(urls)
                if len(attempts)==1: raise TimeoutError('timed out')
                return 0
        event=Mock();event.is_set.return_value=False;event.wait.return_value=False
        logs=[]
        run_download(Y,{},'fixture',event,logs.append)
        self.assertEqual(len(attempts),2); self.assertEqual(len(logs),1)
        attempts.clear(); event.wait.return_value=True
        with self.assertRaisesRegex(RuntimeError,'Megszakítva'): run_download(Y,{},'fixture',event,logs.append)
        self.assertEqual(len(attempts),1)
    def test_permanent_not_retried(self):
        calls=[]
        class Y:
            def __init__(self,opts): calls.append(1)
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def download(self,urls): raise RuntimeError('403 Forbidden')
        with self.assertRaises(RuntimeError):run_download(Y,{},'fixture',threading.Event(),print)
        self.assertEqual(len(calls),1)
class QueueTests(unittest.TestCase):
    def test_restore_active_and_pending(self):
        with tempfile.TemporaryDirectory() as d:
            f=pathlib.Path(d)/'queue.json';a=job(pathlib.Path(d)/'a.wav');b=job(pathlib.Path(d)/'b.wav')
            q=DurableQueue(f)
            q.put_nowait(a);q.put_nowait(b);self.assertEqual(q.get_nowait()[0],a[0])
            self.assertEqual(q.qsize(),1)
            with self.assertRaises(RuntimeError): DurableQueue(f)
            q.close()
            restored=DurableQueue(f)
            self.assertTrue(restored.restored and restored.interrupted)
            self.assertEqual(restored.get_nowait()[0],a[0]);restored.finish()
            self.assertEqual(restored.get_nowait()[0],b[0]);restored.finish(keep=True)
            self.assertEqual(restored.qsize(),1);restored.close()
            restored=DurableQueue(f);self.assertEqual(restored.get_nowait()[0],b[0]);restored.finish();restored.close()
            restored=DurableQueue(f);self.assertFalse(restored.restored);restored.close()
    def test_clear_preserves_active(self):
        with tempfile.TemporaryDirectory() as d:
            f=pathlib.Path(d)/'queue.json'; q=DurableQueue(f)
            q.put_nowait(job(pathlib.Path(d)/'a.wav'));q.put_nowait(job(pathlib.Path(d)/'b.wav'))
            active=q.get_nowait();q.clear_pending();self.assertEqual(q.qsize(),0)
            self.assertEqual(json.loads(f.read_text())['active'][0],active[0]);q.finish();q.close()
    def test_atomic_save_failure(self):
        with tempfile.TemporaryDirectory() as d:
            f=pathlib.Path(d)/'queue.json';q=DurableQueue(f)
            q.put_nowait(job(pathlib.Path(d)/'a.wav'))
            with patch('job_queue.os.replace',side_effect=OSError('disk')):
                with self.assertRaises(OSError): q.put_nowait(job(pathlib.Path(d)/'b.wav'))
                with self.assertRaises(OSError): q.get_nowait()
            self.assertEqual(q.qsize(),1);self.assertIsNone(q.active);q.close()
class ResumeTests(unittest.TestCase):
    def test_resume_at_playing_state(self):
        from main import App
        p=Mock();p.get_length.return_value=20000;p.get_state.return_value='playing';p.set_time.return_value=0
        app=types.SimpleNamespace(pending_seek=('a.wav',7500,time.monotonic()+5),playing_path='a.wav',player=types.SimpleNamespace(player=p,vlc=types.SimpleNamespace(State=types.SimpleNamespace(Playing='playing',Paused='paused'))))
        App.apply_pending_seek(app);p.set_time.assert_called_once_with(7500);self.assertIsNone(app.pending_seek)
        p.set_time.reset_mock();app.pending_seek=('a.wav',19500,time.monotonic()+5)
        App.apply_pending_seek(app);p.set_time.assert_not_called();self.assertIsNone(app.pending_seek)
    def test_checkpoint_settings(self):
        from main import App
        p=Mock();p.get_time.return_value=8000;p.get_length.return_value=20000
        app=types.SimpleNamespace(player=types.SimpleNamespace(player=p),playing_path='a.wav',pending_seek=None,config={})
        App.remember_position(app);self.assertEqual(app.config['last_position_ms'],8000)
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/'settings.json';save(path,app.config)
            self.assertEqual(load(path)['last_position_ms'],8000);self.assertEqual(load(path)['last_track'],'a.wav')
    def test_localizations(self):
        for lang in LANGUAGES:
            for k in V407_KEYS: self.assertTrue(translate(lang,k))

class ResourceTests(unittest.TestCase):
    def test_bounded_thumbnail_cache(self):
        from track_metadata import cached_library_track
        from PIL import Image
        import io
        image=Image.new('RGB',(800,800),'blue'); buf=io.BytesIO(); image.save(buf,format='PNG'); art=buf.getvalue()
        original={'title':'Fixture','artist':'','album':'','art':art}
        cache={}
        with patch('track_metadata.read_track',return_value=original) as reader:
            for i in range(10): cached_library_track(cache,str(i),limit=4)
            self.assertEqual(len(cache),4)
            self.assertNotIn('art',cache['9'])
            self.assertEqual(cache['9']['thumb'].size,(44,44))
            self.assertEqual(original['art'],art)
            cached_library_track(cache,'9',limit=4)
            self.assertEqual(reader.call_count,10)
    def test_mono_encoder_limits(self):
        with self.assertRaises(ValueError): quality_args('OPUS',320,48000)
        with self.assertRaises(ValueError): quality_args('OGG',192,32000)

class WorkerIntegration(unittest.TestCase):
    def make_app(self,q):
        return types.SimpleNamespace(jobs=q,queue_run=threading.Event(),shutdown=threading.Event(),cancel=threading.Event(),events=queue.Queue(),tr=lambda x:x)
    @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg unavailable')
    def test_restored_queue_runs_only_after_resume(self):
        from main import App
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); source=root/'fixture.wav'; registry=root/'jobs.json'
            with wave.open(str(source),'wb') as w: w.setparams((1,2,44100,0,'NONE','not compressed')); w.writeframes(b'\0\0'*22050)
            q=DurableQueue(registry); q.put_nowait(job(source)); q.close()
            q=DurableQueue(registry); a=self.make_app(q); worker=threading.Thread(target=App.work,args=(a,),daemon=True); worker.start()
            try:
                self.assertTrue(q.restored);time.sleep(.12)
                self.assertEqual(q.qsize(),1); self.assertFalse((root/'fixture.mp3').exists())
                a.queue_run.set()
                until=time.monotonic()+8
                while q.unfinished_tasks and time.monotonic()<until:time.sleep(.05)
                self.assertEqual(q.unfinished_tasks,0); self.assertTrue((root/'fixture.mp3').is_file())
                self.assertTrue(any(event[0]=='done' for event in list(a.events.queue)))
            finally:
                a.shutdown.set();a.cancel.set();a.queue_run.set();worker.join(3);q.close()
    def test_shutdown_preserves_interrupted_job(self):
        from main import App
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/'jobs.json';q=DurableQueue(path);q.put_nowait(job(pathlib.Path(d)/'fixture.wav'))
            a=self.make_app(q);a.queue_run.set();started=threading.Event()
            def convert_mock(*args,**kwargs):
                started.set();a.cancel.wait(3);raise RuntimeError('Megszakítva')
            with patch('main.convert',side_effect=convert_mock):
                worker=threading.Thread(target=App.work,args=(a,),daemon=True);worker.start()
                try:self.assertTrue(started.wait(3))
                finally:a.shutdown.set();a.cancel.set();worker.join(4);q.close()
            self.assertFalse(worker.is_alive())
            resumed=DurableQueue(path)
            self.assertTrue(resumed.restored);self.assertEqual(resumed.qsize(),1);resumed.close()
