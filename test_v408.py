import unittest,tempfile,pathlib,threading,queue,json,types,subprocess,wave,shutil,time,os,sys,asyncio
from unittest.mock import patch,Mock
from engine import convert
from job_queue import DurableQueue
from diagnostics_helpers import estimate_size,estimate_eta,error_category,safe_error
from release_check import check_due
from settings import load,save
from localization import LANGUAGES,V408_KEYS,translate

def job(path):
    return (str(path),str(pathlib.Path(path).parent),'MP3',False,True,False,False,
            {'threads':1,'fragments':1,'bitrate':128,'sample_rate':48000})

class NewQueueTests(unittest.TestCase):
    def test_failed_job_persist_and_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);path=root/'jobs.json'
            q=DurableQueue(path);q.put_nowait(job(root/'fixture.wav'));a=q.get_nowait()
            q.finish(error=('Átmeneti hálózati hiba','503'));self.assertEqual(q.unfinished_tasks,0);q.close()
            q=DurableQueue(path);self.assertEqual(len(q.failed),1);ident=q.failed[0]['id'];self.assertEqual(q.failed[0]['job'],a)
            self.assertTrue(q.retry_failed(ident));self.assertFalse(q.retry_failed(ident));self.assertFalse(q.failed);self.assertEqual(q.qsize(),1);q.close()
            q=DurableQueue(path);self.assertTrue(q.restored);self.assertEqual(q.get_nowait(),a);q.finish();q.close()
    def test_failed_retry_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);q=DurableQueue(root/'jobs.json');q.put_nowait(job(root/'a.wav'));q.get_nowait();q.finish(error=('Hiba','fixture'))
            ident=q.failed[0]['id']
            with patch('job_queue.os.replace',side_effect=OSError('disk')):
                with self.assertRaises(OSError):q.retry_failed(ident)
            self.assertEqual(len(q.failed),1);self.assertEqual(q.qsize(),0)
            self.assertTrue(q.dismiss_failed(ident));q.close()
    def test_worker_records_error(self):
        from main import App
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);q=DurableQueue(root/'jobs.json');q.put_nowait(job(root/'absent.wav'))
            a=types.SimpleNamespace(jobs=q,queue_run=threading.Event(),shutdown=threading.Event(),cancel=threading.Event(),events=queue.Queue(),tr=lambda x:x);a.queue_run.set()
            with patch('main.convert',side_effect=FileNotFoundError('missing')):
                worker=threading.Thread(target=App.work,args=(a,),daemon=True);worker.start()
                try:
                    deadline=time.monotonic()+3
                    while q.unfinished_tasks and time.monotonic()<deadline: time.sleep(.025)
                    self.assertEqual(q.unfinished_tasks,0);self.assertEqual(q.failed[0]['category'],'Hiányzó fájl vagy program')
                finally:a.shutdown.set();a.queue_run.set();worker.join(3);q.close()

class EstimateTests(unittest.TestCase):
    def test_estimates(self):
        info={'duration':60,'sample_rate':48000,'channels':2}
        self.assertEqual(estimate_size(info,'MP3',128),960000)
        self.assertEqual(estimate_size(info,'WAV',sample_rate=48000),11520044)
        self.assertIsNone(estimate_size(info,'FLAC'))
        self.assertIsNone(estimate_size(info,'OGG'))
        self.assertIsNone(estimate_size(info,'WAV',normalize=True))
        self.assertEqual(estimate_eta(5,.25),15)
        self.assertIsNone(estimate_eta(.1,.2))
        self.assertIsNone(estimate_eta(5,0))
    def test_error_category_and_redaction(self):
        self.assertEqual(error_category(RuntimeError('HTTP 503')),'Átmeneti hálózati hiba')
        self.assertEqual(error_category(RuntimeError('403 Forbidden')),'Hozzáférési vagy szolgáltatási korlát')
        self.assertEqual(error_category(PermissionError('permission denied')),'Mentési vagy jogosultsági hiba')
        self.assertNotIn('secret',safe_error(RuntimeError('fail https://example.com/a?token=secret')))
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg absent')
    def test_real_conversion_size(self):
        with tempfile.TemporaryDirectory() as d:
            source=pathlib.Path(d)/'silence.wav'
            with wave.open(str(source),'wb') as w:w.setparams((1,2,44100,0,'NONE','not compressed'));w.writeframes(b'\0\0'*44100)
            updates=[]
            out=convert(source,d,'WAV',sample_rate=48000,progress=lambda _:None,stats=updates.append,log=lambda _:None)
            self.assertEqual(updates[0],('estimate',96044,None,False))
            self.assertEqual(updates[-1],('actual',out.stat().st_size,0,False))
            self.assertLess(abs(updates[0][1]-updates[-1][1]),256)

class ReleaseTests(unittest.TestCase):
    def test_daily_check(self):
        self.assertTrue(check_due(0,100))
        self.assertFalse(check_due(100,200))
        self.assertTrue(check_due(100,86500))
        self.assertTrue(check_due(1000,100))
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'settings.json';save(p,{'auto_update':False,'last_update_check':300})
            self.assertFalse(load(p)['auto_update']);self.assertEqual(load(p)['last_update_check'],300)
    def test_localizations(self):
        for lang in LANGUAGES:
            for k in V408_KEYS:self.assertTrue(translate(lang,k))
            self.assertIn('9.9.9',translate(lang,'Új kiadás: {version}').format(version='9.9.9'))

@unittest.skipUnless(sys.platform.startswith('linux') and os.environ.get('SATURNIX_MPRIS_TEST')=='1','Isolated Linux D-Bus session only')
class MprisIntegration(unittest.TestCase):
    def test_session_bus(self):
        from mpris_control import MediaBridge,snapshot,track_id,NAME,PATH
        from dbus_next.aio import MessageBus
        from dbus_next import Variant
        events=queue.Queue();bridge=MediaBridge(events)
        try:
            self.assertTrue(bridge.ready.wait(3),bridge.error)
            bridge.update(snapshot('fixture.wav','Test track','Artist','Album','Playing',250,15000,55,False,False,True))
            async def client():
                bus=await MessageBus().connect()
                try:
                    intro=await bus.introspect(NAME,PATH);o=bus.get_proxy_object(NAME,PATH,intro)
                    p=o.get_interface('org.mpris.MediaPlayer2.Player');props=o.get_interface('org.freedesktop.DBus.Properties')
                    for _ in range(20):
                        status=await props.call_get('org.mpris.MediaPlayer2.Player','PlaybackStatus')
                        if status.value=='Playing':break
                        await asyncio.sleep(.1)
                    self.assertEqual(status.value,'Playing')
                    meta=await props.call_get('org.mpris.MediaPlayer2.Player','Metadata')
                    self.assertEqual(meta.value['xesam:title'].value,'Test track')
                    self.assertNotIn('xesam:url',meta.value)
                    await p.call_play_pause();await p.call_next()
                    await p.call_set_position(track_id('wrong'),1000000)
                    await p.call_set_position(track_id('fixture.wav'),1000000)
                    await props.call_set('org.mpris.MediaPlayer2.Player','Volume',Variant('d',.25))
                finally:bus.disconnect()
            asyncio.run(client())
            got=[events.get(timeout=2) for _ in range(4)]
            self.assertEqual(got,[('media',('toggle',None)),('media',('next',None)),('media',('seek_us',1000000)),('media',('volume',25))])
            self.assertTrue(events.empty())
        finally:bridge.close()
