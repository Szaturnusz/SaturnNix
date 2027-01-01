import json, urllib.request
from packaging.version import Version
CURRENT='4.1.0'
URL='https://api.github.com/repos/Szaturnusz/SaturnNix/releases/latest'
RELEASES_PAGE='https://github.com/Szaturnusz/SaturnNix/releases'

def check_due(last,now): return not last or last>now or now-last>=86400
def check():
    req=urllib.request.Request(URL,headers={'Accept':'application/vnd.github+json','User-Agent':'SaturnNix Audio Studio'})
    with urllib.request.urlopen(req,timeout=10) as response:
        if response.geturl()!=URL: raise ValueError('Unexpected release endpoint')
        raw=response.read(1024*1024+1)
    if len(raw)>1024*1024: raise ValueError('Release response too large')
    data=json.loads(raw)
    tag=data['tag_name']
    if not isinstance(tag,str) or len(tag)>64: raise ValueError('Invalid release tag')
    tag=tag.removeprefix('v')
    return tag if Version(tag)>Version(CURRENT) else None
