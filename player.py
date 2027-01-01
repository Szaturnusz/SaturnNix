"""Non-destructive playback using VLC's native equalizer."""
FREQUENCIES=(60,170,310,600,1000,3000,6000,12000,14000,16000)
PRESETS={'Semleges':(0,)*10,'Basszus':(6,5,3,1,0,0,0,0,0,0),'Rock':(4,3,0,-2,-1,2,4,3,2,1),'Elektronikus':(5,4,1,0,-2,1,3,4,3,2),'Énekhang':(-3,-2,0,2,4,4,2,0,-1,-2)}

VLC_EQ_GAIN_OFFSET = 20 * __import__("math").log10(4)

def native_preamp(preamp):
    # VLC graphic EQ applies a fixed quarter-scale gain in its active path.
    # Its native preamp is limited to +/-20 dB.
    return max(-20.0, min(20.0, float(preamp) + VLC_EQ_GAIN_OFFSET))

def safe_preamp(values, preamp):
    return min(float(preamp), -max(0, max(values)))

class Player:
    def __init__(self):
        import vlc
        self.vlc=vlc; self.instance=vlc.Instance('--no-video'); self.player=self.instance.media_player_new(); self.eq=vlc.AudioEqualizer(); self.eq_enabled=True; self.eq_values=[0.0]*10; self.eq_preamp=0.0; self.prepared_path=None; self.prepared_media=None
    def discard_prepared(self):
        if self.prepared_media is not None:
            try:self.prepared_media.release()
            except Exception:pass
        self.prepared_path=None;self.prepared_media=None
    def prepare(self,path):
        path=str(path)
        if self.prepared_path==path:return
        self.discard_prepared();self.prepared_media=self.instance.media_new_path(path);self.prepared_path=path
        try:self.prepared_media.parse_with_options(self.vlc.MediaParseFlag.local,1000)
        except Exception:pass
    def play(self,path):
        path=str(path)
        if self.prepared_path==path and self.prepared_media is not None:
            media=self.prepared_media;self.prepared_media=None;self.prepared_path=None
        else:
            self.discard_prepared();media=self.instance.media_new_path(path)
        try:
            self.player.set_media(media);self._apply_eq()
            if self.player.play()==-1:raise RuntimeError('A VLC nem tudta elindítani a zeneszámot.')
        finally:media.release()
    def pause(self): self.player.pause()
    def stop(self): self.discard_prepared(); self.player.stop()
    def volume(self,value): self.player.audio_set_volume(int(value))
    def _apply_eq(self):
        # A neutral EQ must use the exact same signal path as disabled EQ.
        active=self.eq_enabled and (any(abs(v)>1e-6 for v in self.eq_values) or abs(self.eq_preamp)>1e-6)
        self.player.set_equalizer(self.eq if active else None)
    def band(self,index,value):
        self.eq_values[index]=float(value)
        self.eq.set_amp_at_index(float(value),index); self._apply_eq()
    def configure_eq(self, values, preamp=0, enabled=True):
        if len(values)!=10: raise ValueError('Expected 10 bands')
        for i,value in enumerate(values): self.eq.set_amp_at_index(float(value),i)
        self.eq_values=list(map(float,values)); self.eq_preamp=float(preamp)
        self.eq.set_preamp(native_preamp(self.eq_preamp)); self.eq_enabled=bool(enabled)
        self._apply_eq()
    def close(self):
        self.stop(); self.player.release(); self.eq.release(); self.instance.release()


def choose_track(paths,current,delta,shuffle=False):
    """Avoid immediately repeating the current track when shuffling."""
    import random
    paths=list(paths)
    if not paths: return None
    if shuffle:
        return random.choice([path for path in paths if path!=current] or paths)
    index=paths.index(current) if current in paths else (-1 if delta>0 else 0)
    return paths[(index+delta)%len(paths)]
