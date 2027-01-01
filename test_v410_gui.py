"""Opt-in real Tk smoke tests. Uses isolated data and a transparent test window."""
import unittest,os,sys,tempfile,pathlib,time,traceback,wave
@unittest.skipUnless(os.environ.get('SATURNIX_GUI_TEST')=='1','Opt-in isolated GUI test')
class NativeGUI(unittest.TestCase):
    def pump(self,app,seconds=.1):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:app.update();time.sleep(.02)
    def test_real_layout_and_local_queue(self):
        from main import App
        from localization import LANGUAGES
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);app=App(data_dir=root/'data',test_mode=True);errors=[]
            app.report_callback_exception=lambda t,v,tb:errors.append(''.join(traceback.format_exception(t,v,tb)))
            app.config['auto_update']=False
            app.geometry('780x600+0+0');app.deiconify()
            try:
                for width,height in ((780,600),(1024,700),(1180,800)):
                    app.geometry(f'{width}x{height}+0+0')
                    for page,func in [('Konvertáló',app.show_converter),('Médiakönyvtár',app.history),('Equalizer',app.equalizer),('Beállítások',app.settings_page),('Diagnosztika',app.diagnostics)]:
                        app.navigate(page,func);self.pump(app,.09)
                        panel=app.pages[page]
                        self.assertGreater(panel.winfo_width(),450,(width,page))
                        self.assertLessEqual(panel.content.winfo_reqwidth(),panel.content.winfo_width()+8,(width,page,panel.content.winfo_reqwidth(),panel.content.winfo_width()))
                        if page=='Médiakönyvtár':self.assertGreaterEqual(panel.track_list.winfo_height(),175)
                app.geometry('780x600+0+0');app.navigate('Konvertáló',app.show_converter)
                for key in ('hu','en','de'):
                    app.set_language(LANGUAGES[key]);self.pump(app,.12)
                    panel=app.pages['Konvertáló'];self.assertLessEqual(panel.content.winfo_reqwidth(),panel.content.winfo_width()+8,key)
                app.set_language(LANGUAGES['hu'])
                source=root/'fixture.wav'
                with wave.open(str(source),'wb') as w:w.setparams((1,2,44100,0,'NONE','not compressed'));w.writeframes(b'\0\0'*88200)
                app.folder=str(root/'out');app.url.delete(0,'end');app.url.insert(0,str(source));app.fmt.set('WAV');app.wave_bits.set('24 bit');app.channels.set('2 (Stereo)');app.sample_rate.set('48000 Hz');app.add()
                deadline=time.monotonic()+10
                while (app.jobs.unfinished_tasks or not app.db.execute('SELECT count(*) FROM history').fetchone()[0]) and time.monotonic()<deadline:self.pump(app,.06)
                self.assertEqual(app.jobs.unfinished_tasks,0); result=next((root/'out').glob('*.wav'))
                self.assertEqual(app.db.execute('SELECT count(*) FROM history').fetchone()[0],1)
                app.navigate('Médiakönyvtár',app.history);self.pump(app,.15)
                self.assertIn(str(result),app.track_paths)
                # Real VLC playback on a dummy (silent) output; never play on user's speakers.
                import vlc
                from player import Player
                p=Player.__new__(Player);p.vlc=vlc;p.instance=vlc.Instance('--no-video','--aout=dummy','--quiet')
                if p.instance:
                    p.player=p.instance.media_player_new();p.eq=vlc.AudioEqualizer();p.eq_enabled=False;p.eq_values=[0]*10;p.eq_preamp=0;p.prepared_media=None;p.prepared_path=None
                    app.player=p;app.play_track(str(result))
                    deadline=time.monotonic()+3
                    while not p.player.is_playing() and time.monotonic()<deadline:self.pump(app,.03)
                    self.assertTrue(p.player.is_playing());app.seek_track(.3);app.stop_track()
                self.assertFalse(errors,errors)
            finally:
                app.exit_app();deadline=time.monotonic()+6;destroyed=False
                while time.monotonic()<deadline:
                    try:
                        if not app.winfo_exists():destroyed=True;break
                        app.update();time.sleep(.03)
                    except Exception:destroyed=True;break
                self.assertTrue(destroyed,remaining_errors(errors))
                self.assertFalse(errors,errors)
def remaining_errors(errors):return 'Window did not close: '+' | '.join(errors)
