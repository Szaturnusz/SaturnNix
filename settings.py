import json, os, tempfile
from pathlib import Path
from localization import LANGUAGES
DEFAULTS={'language':'hu','theme':'Dark','folder':str(Path.home()/'Downloads'/'YT_Music'),'fragments':2,'threads':2,'autoplay':False,'notifications':False,'mini_start':False,'restore_session':False,'last_track':'','volume':100,'repeat_track':False,'shuffle_tracks':False,'last_position_ms':0,'auto_update':True,'last_update_check':0}
def load(path):
    try:
        raw=json.loads(Path(path).read_text(encoding="utf-8")); result=DEFAULTS.copy()
        if isinstance(raw.get('language'),str) and raw['language'] in LANGUAGES: result['language']=raw['language']
        if raw.get('theme') in ('Light','Dark','System'): result['theme']=raw['theme']
        if isinstance(raw.get('folder'),str) and raw['folder']: result['folder']=raw['folder']
        for k in ('fragments','threads'):
            if type(raw.get(k)) is int: result[k]=max(1,min(4,raw[k]))
        for k in ('autoplay','notifications','mini_start','restore_session','repeat_track','shuffle_tracks','auto_update'):
            if type(raw.get(k)) is bool: result[k]=raw[k]
        if type(raw.get('volume')) is int: result['volume']=max(0,min(100,raw['volume']))
        if type(raw.get('last_position_ms')) is int: result['last_position_ms']=max(0,min(7*24*3600*1000,raw['last_position_ms']))
        if type(raw.get('last_update_check')) is int: result['last_update_check']=max(0,raw['last_update_check'])
        if isinstance(raw.get('last_track'),str): result['last_track']=raw['last_track']
        return result
    except (OSError,ValueError,AttributeError,TypeError): return DEFAULTS.copy()
def save(path, values):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False,encoding='utf8') as f:
        tmp=f.name; json.dump(values,f,ensure_ascii=False)
    try: os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
