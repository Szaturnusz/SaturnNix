"""Linux MPRIS 2 session-bus integration. No network listener, no external files."""
import asyncio,threading,hashlib,math
from dbus_next import Variant
from dbus_next.aio import MessageBus
from dbus_next.constants import PropertyAccess,RequestNameReply,NameFlag
from dbus_next.service import ServiceInterface,method,dbus_property,signal

NAME='org.mpris.MediaPlayer2.SaturnNix'
PATH='/org/mpris/MediaPlayer2'
NO_TRACK='/org/mpris/MediaPlayer2/TrackList/NoTrack'
def track_id(path):
    return '/org/saturnix/track/'+hashlib.sha256(path.encode('utf-8')).hexdigest() if path else NO_TRACK

def snapshot(path='',title='',artist='',album='',status='Stopped',position=0,length=0,volume=100,repeat=False,shuffle=False,has_next=False):
    return {'path':path,'title':title,'artist':artist,'album':album,'status':status,'position':max(0,int(position))*1000,'length':max(0,int(length))*1000,'volume':max(0,min(100,volume))/100,'repeat':bool(repeat),'shuffle':bool(shuffle),'has_next':bool(has_next)}

class RootInterface(ServiceInterface):
    def __init__(self,command):
        super().__init__('org.mpris.MediaPlayer2');self.command=command
    @method()
    def Raise(self): self.command('raise',None)
    @method()
    def Quit(self): pass
    @dbus_property(access=PropertyAccess.READ)
    def CanQuit(self)->'b':return False
    @dbus_property(access=PropertyAccess.READ)
    def CanRaise(self)->'b':return True
    @dbus_property(access=PropertyAccess.READ)
    def HasTrackList(self)->'b':return False
    @dbus_property(access=PropertyAccess.READ)
    def Identity(self)->'s':return 'SaturnNix Audio Studio'
    @dbus_property(access=PropertyAccess.READ)
    def DesktopEntry(self)->'s':return 'saturnix-audio'
    @dbus_property(access=PropertyAccess.READ)
    def SupportedUriSchemes(self)->'as':return []
    @dbus_property(access=PropertyAccess.READ)
    def SupportedMimeTypes(self)->'as':return []

class PlayerInterface(ServiceInterface):
    def __init__(self,command):
        super().__init__('org.mpris.MediaPlayer2.Player');self.command=command;self.state=snapshot()
    @method()
    def Next(self):self.command('next',None)
    @method()
    def Previous(self):self.command('previous',None)
    @method()
    def Pause(self):self.command('pause',None)
    @method()
    def PlayPause(self):self.command('toggle',None)
    @method()
    def Stop(self):self.command('stop',None)
    @method()
    def Play(self):self.command('play',None)
    @method()
    def Seek(self,Offset:'x'):
        if self.CanSeek:self.command('seek_us',max(0,min(self.state['length'],self.state['position']+Offset)))
    @method()
    def SetPosition(self,TrackId:'o',Position:'x'):
        if self.CanSeek and TrackId==track_id(self.state['path']) and 0<=Position<=self.state['length']:
            self.command('seek_us',Position)
    @method()
    def OpenUri(self,Uri:'s'):pass
    @signal()
    def Seeked(self,position:'x')->'x':return position
    @dbus_property(access=PropertyAccess.READ)
    def PlaybackStatus(self)->'s':return self.state['status']
    @dbus_property()
    def LoopStatus(self)->'s':return 'Track' if self.state['repeat'] else 'None'
    @LoopStatus.setter
    def LoopStatus(self,value:'s'):
        if value in ('Track','None'):self.command('repeat',value=='Track')
    @dbus_property()
    def Rate(self)->'d':return 1.0
    @Rate.setter
    def Rate(self,value:'d'):pass
    @dbus_property()
    def Shuffle(self)->'b':return self.state['shuffle']
    @Shuffle.setter
    def Shuffle(self,value:'b'):self.command('shuffle',value)
    @dbus_property(access=PropertyAccess.READ)
    def Metadata(self)->'a{sv}':
        s=self.state
        m={'mpris:trackid':Variant('o',track_id(s['path']))}
        if s['path']:
            m.update({'xesam:title':Variant('s',s['title']),'xesam:artist':Variant('as',[s['artist']] if s['artist'] else []),'xesam:album':Variant('s',s['album']),'mpris:length':Variant('x',s['length'])})
        return m
    @dbus_property()
    def Volume(self)->'d':return self.state['volume']
    @Volume.setter
    def Volume(self,value:'d'):
        if math.isfinite(value):self.command('volume',round(max(0,min(1,value))*100))
    @dbus_property(access=PropertyAccess.READ)
    def Position(self)->'x':return self.state['position']
    @dbus_property(access=PropertyAccess.READ)
    def MinimumRate(self)->'d':return 1.0
    @dbus_property(access=PropertyAccess.READ)
    def MaximumRate(self)->'d':return 1.0
    @dbus_property(access=PropertyAccess.READ)
    def CanGoNext(self)->'b':return self.state['has_next']
    @dbus_property(access=PropertyAccess.READ)
    def CanGoPrevious(self)->'b':return self.state['has_next']
    @dbus_property(access=PropertyAccess.READ)
    def CanPlay(self)->'b':return bool(self.state['path'])
    @dbus_property(access=PropertyAccess.READ)
    def CanPause(self)->'b':return self.state['status'] in ('Playing','Paused')
    @dbus_property(access=PropertyAccess.READ)
    def CanSeek(self)->'b':return self.CanPause and self.state['length']>0
    @dbus_property(access=PropertyAccess.READ)
    def CanControl(self)->'b':return True
    def refresh(self,new):
        props=('PlaybackStatus','LoopStatus','Shuffle','Metadata','Volume','CanGoNext','CanGoPrevious','CanPlay','CanPause','CanSeek')
        old={p:getattr(self,p) for p in props}; self.state=new
        changes={p:getattr(self,p) for p in props if old[p]!=getattr(self,p)}
        if changes:self.emit_properties_changed(changes)

class MediaBridge:
    def __init__(self,events):
        self.events=events;self.lock=threading.Lock();self.latest=snapshot();self.seeked=None;self.stop_event=threading.Event();self.ready=threading.Event();self.error=None
        self.thread=threading.Thread(target=self._thread,daemon=True);self.thread.start()
    def command(self,name,value):self.events.put(('media',(name,value)))
    def update(self,state,seeked=None):
        with self.lock:
            self.latest=state
            if seeked is not None:self.seeked=seeked
    def _thread(self):
        try:asyncio.run(self._run())
        except Exception as exc:self.error=str(exc)
    async def _run(self):
        bus=await MessageBus().connect()
        try:
            root=RootInterface(self.command);player=PlayerInterface(self.command)
            bus.export(PATH,root);bus.export(PATH,player)
            result=await bus.request_name(NAME,NameFlag.DO_NOT_QUEUE)
            if result!=RequestNameReply.PRIMARY_OWNER:raise RuntimeError('MPRIS name is already in use')
            self.ready.set()
            while not self.stop_event.is_set():
                with self.lock:
                    current=self.latest;seeked=self.seeked;self.seeked=None
                player.refresh(current)
                if seeked is not None:player.Seeked(int(seeked))
                await asyncio.sleep(.2)
        finally:bus.disconnect()
    def close(self):
        self.stop_event.set()
        if self.thread.is_alive():self.thread.join(.6)
