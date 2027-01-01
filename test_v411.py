"""Shared media state, event routing and real mini player regression coverage."""
import os, queue, pathlib, tempfile, time, unittest, wave, traceback
from tray_control import media_snapshot, enqueue_action
from localization import LANGUAGES

class TrayStateTests(unittest.TestCase):
    def test_media_snapshot_state(self):
        state=media_snapshot('/fixture.wav','Fixture','Artist','Album','Playing',1,10,35,False,False,True)
        self.assertEqual(state['position'],1000)
        self.assertEqual(state['length'],10000)
        self.assertEqual(state['volume'],.35)
        self.assertTrue(state['has_next'])
        self.assertEqual(state['status'],'Playing')
        self.assertEqual(media_snapshot(volume=110)['volume'],1)
        self.assertEqual(media_snapshot(position=-1)['position'],0)
    def test_actions_are_whitelisted(self):
        events=queue.Queue()
        for action in ('mini','toggle','previous','next','stop','mute','volume_up','volume_down','raise','exit','invalid'):
            enqueue_action(events,action)
        self.assertEqual([events.get_nowait()[1] for _ in range(10)],[('mini',None),('toggle',None),('previous',None),('next',None),('stop',None),('mute',None),('volume_delta',5),('volume_delta',-5),('raise',None),('exit',None)])
        self.assertTrue(events.empty())

@unittest.skipUnless(os.environ.get('SATURNIX_GUI_TEST')=='1','Opt-in native GUI test')
class MiniTrayGUI(unittest.TestCase):
    def pump(self,app,seconds=.2):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:app.update();time.sleep(.02)
    def test_mini_and_tray_share_player(self):
        import vlc
        from main import App
        from player import Player
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);app=App(data_dir=root/'data',test_mode=True);errors=[]
            app.report_callback_exception=lambda t,v,tb:errors.append(''.join(traceback.format_exception(t,v,tb)))
            app.config['auto_update']=False
            app.deiconify();app.geometry('780x600+0+0')
            try:
                self.pump(app)
                paths=[]
                for name in ('one','two'):
                    f=root/(name+'.wav')
                    with wave.open(str(f),'wb') as w:w.setparams((1,2,44100,0,'NONE','not compressed'));w.writeframes(b'\0\0'*441000)
                    paths.append(str(f));app.db.execute('INSERT INTO history VALUES (?,?)',('2027-01-01',str(f)))
                app.db.commit()
                self.assertTrue(app.mini_button.winfo_ismapped())
                app.mini_button.invoke();self.pump(app,.35)
                self.assertEqual(app.state(),'withdrawn'); self.assertEqual(app.mini.state(),'normal')
                self.assertEqual(app.selected,paths[-1])
                mini=app.mini;app.mini_player();self.assertIs(mini,app.mini)
                self.assertGreaterEqual(mini.restore_button.winfo_height(),30)
                p=Player.__new__(Player);p.vlc=vlc;p.instance=vlc.Instance('--no-video','--aout=dummy','--quiet')
                self.assertTrue(p.instance)
                p.player=p.instance.media_player_new();p.eq=vlc.AudioEqualizer();p.eq_enabled=False;p.eq_values=[0]*10;p.eq_preamp=0;p.prepared_media=None;p.prepared_path=None
                app.player=p
                enqueue_action(app.events,'toggle')
                self.pump(app,1.3);self.assertTrue(p.player.is_playing());self.assertIs(p,app.player)
                enqueue_action(app.events,'volume_down');self.pump(app,.7);self.assertEqual(app.volume_value,95)
                enqueue_action(app.events,'next');self.pump(app,.85);self.assertEqual(app.playing_path,paths[0])
                mini.restore_button.invoke();self.pump(app,.25)
                self.assertEqual(app.state(),'normal');self.assertIsNone(app.mini);self.assertTrue(p.player.is_playing())
                app.mini_player();self.pump(app,.3);app.restore_main();self.pump(app,.25)
                self.assertEqual(app.state(),'normal');self.assertTrue(p.player.is_playing())
                enqueue_action(app.events,'stop');self.pump(app,.7);self.assertIsNone(app.playing_path)
                self.assertFalse(errors,errors)
            finally:
                app.exit_app()
                deadline=time.monotonic()+6
                while time.monotonic()<deadline:
                    try:
                        if not app.winfo_exists():break
                        app.update();time.sleep(.03)
                    except Exception:break
                self.assertFalse(errors,errors)
