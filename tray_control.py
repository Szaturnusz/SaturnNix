"""Shared playback state and media action helpers; no menu or tray backend."""

ACTIONS={'raise':None,'mini':None,'toggle':None,'previous':None,'next':None,'stop':None,'mute':None,'volume_up':5,'volume_down':-5,'exit':None}

def media_snapshot(path='',title='',artist='',album='',status='Stopped',position=0,length=0,volume=100,repeat=False,shuffle=False,has_next=False):
    return {'path':path,'title':title,'artist':artist,'album':album,'status':status,'position':max(0,int(position))*1000,'length':max(0,int(length))*1000,'volume':max(0,min(100,volume))/100,'repeat':bool(repeat),'shuffle':bool(shuffle),'has_next':bool(has_next)}

def enqueue_action(events,action):
    if action not in ACTIONS:return
    if action in ('volume_up','volume_down'):events.put(('media',('volume_delta',ACTIONS[action])))
    else:events.put(('media',(action,None)))
