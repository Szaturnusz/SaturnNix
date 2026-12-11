import json, urllib.request
from packaging.version import Version
CURRENT='4.0.3'
URL='https://api.github.com/repos/Szaturnusz/YTDownMp3/releases/latest'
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
