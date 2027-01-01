"""Stability tests; synthetic local fixtures only."""
import unittest,tempfile,pathlib,threading,queue,json,types,subprocess,wave,shutil,time,os,concurrent.futures,hashlib
from engine import convert
from job_queue import DurableQueue
from settings import load,save
from release_check import URL,RELEASES_PAGE

def job(source,folder,fmt='MP3'):
    return (str(source),str(folder),fmt,False,True,False,False,
            {'threads':1,'fragments':1,'bitrate':128 if fmt=='MP3' else None,'sample_rate':48000})
class Stability(unittest.TestCase):
    def test_queue_capacity_pressure_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);path=root/'jobs.json';q=DurableQueue(path)
            for i in range(100):q.put_nowait(job(root/f'{i}.wav',root))
            self.assertEqual(q.qsize(),100);ids=[j[-1]['job_id'] for j in q.queue];self.assertEqual(len(set(ids)),100)
            with self.assertRaises(queue.Full):q.put_nowait(job(root/'extra.wav',root))
            for identifier in ids[::4]:self.assertTrue(q.remove_pending(identifier))
            active=q.get_nowait();q.close()
            restored=DurableQueue(path);self.assertEqual(restored.qsize(),75);self.assertTrue(restored.interrupted)
            self.assertEqual(restored.get_nowait()[-1]['job_id'],active[-1]['job_id']);restored.finish()
            observed=[]
            while not restored.empty():
                item=restored.get_nowait();observed.append(item[-1]['job_id']);restored.finish()
            self.assertEqual(len(observed),74);self.assertEqual(len(set(observed)),74);self.assertEqual(restored.unfinished_tasks,0);restored.close()
            final=DurableQueue(path);self.assertFalse(final.restored);final.close()
    def test_old_settings_preserved_and_update_target(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'settings.json'
            old={'language':'de','theme':'Light','folder':'custom-folder','fragments':3,'threads':1,'autoplay':True,'notifications':True,'mini_start':True,'restore_session':True,'last_track':'fixture.wav','volume':28,'repeat_track':True,'shuffle_tracks':True,'last_position_ms':12345,'auto_update':False,'last_update_check':300}
            p.write_text(json.dumps(old));before=p.read_bytes()
            new=load(p)
            self.assertEqual({k:new[k] for k in old},old);self.assertEqual(p.read_bytes(),before)
            save(p,new);self.assertEqual(load(p),new)
        self.assertIn('/Szaturnusz/SaturnNix/',URL);self.assertIn('/Szaturnusz/SaturnNix/',RELEASES_PAGE)
    @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg absent')
    def test_parallel_output_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);f=root/'fixture.wav'
            with wave.open(str(f),'wb') as w:w.setparams((1,2,48000,0,'NONE','not compressed'));w.writeframes(b'\0\0'*12000)
            before=hashlib.sha256(f.read_bytes()).digest()
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                results=list(pool.map(lambda _:convert(f,root,'MP3',threads=1,bitrate=128,log=lambda _:None),range(6)))
            self.assertEqual(len(set(results)),6);self.assertTrue(all(x.stat().st_size>0 for x in results))
            self.assertEqual(hashlib.sha256(f.read_bytes()).digest(),before)
    @unittest.skipUnless(os.environ.get('SATURNIX_STRESS_TEST')=='1' and shutil.which('ffmpeg') and shutil.which('ffprobe'),'Opt-in long encoding test')
    def test_five_minute_conversion(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);source=root/'long_fixture.wav'
            with wave.open(str(source),'wb') as w:
                w.setparams((2,2,48000,0,'NONE','not compressed'))
                block=b'\0\0\0\0'*48000
                for _ in range(300):w.writeframesraw(block)
            original=source.stat().st_size
            for fmt,bitrate,bits,channels in [('MP3',128,None,2),('FLAC',None,None,2),('WAV',None,24,1)]:
                with self.subTest(fmt=fmt):
                    progress=[];est=[]
                    start=time.monotonic()
                    result=convert(source,root,fmt,threads=1,bitrate=bitrate,sample_rate=48000,wave_bits=bits,channels=channels,normalize=(fmt=='FLAC'),progress=progress.append,stats=est.append,log=lambda _:None)
                    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(result)]))
                    self.assertAlmostEqual(float(info['format']['duration']),300,delta=.2)
                    self.assertEqual(info['streams'][0]['channels'],channels)
                    self.assertEqual(progress[-1][0],1.0);self.assertEqual(est[-1][1],result.stat().st_size)
                    print(f'LONG {fmt}: {time.monotonic()-start:.2f} s, {result.stat().st_size:,} bytes',flush=True)
            self.assertEqual(source.stat().st_size,original)
    @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg absent')
    def test_worker_twelve_jobs(self):
        from main import App
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);src=root/'one.wav'
            with wave.open(str(src),'wb') as w:w.setparams((1,2,48000,0,'NONE','not compressed'));w.writeframes(b'\0\0'*12000)
            q=DurableQueue(root/'jobs.json')
            for i in range(12):q.put_nowait(job(src,root/'out',('MP3','FLAC','WAV')[i%3]))
            app=types.SimpleNamespace(jobs=q,queue_run=threading.Event(),shutdown=threading.Event(),cancel=threading.Event(),events=queue.Queue(),tr=lambda x:x);app.queue_run.set()
            worker=threading.Thread(target=App.work,args=(app,),daemon=True);worker.start()
            try:
                deadline=time.monotonic()+35
                while q.unfinished_tasks and time.monotonic()<deadline:time.sleep(.05)
                self.assertEqual(q.unfinished_tasks,0);self.assertEqual(len(list((root/'out').iterdir())),12)
                self.assertEqual(len(q.failed),0)
                self.assertEqual(sum(event[0]=='done' for event in list(app.events.queue)),12)
            finally:app.shutdown.set();app.cancel.set();app.queue_run.set();worker.join(3);q.close()
