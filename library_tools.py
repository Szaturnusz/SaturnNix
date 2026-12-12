"""Bounded waveform preview and exact-file duplicate detection."""
import hashlib
import subprocess
import struct
from pathlib import Path

def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def duplicates(paths):
    groups={}
    for path in dict.fromkeys(paths):
        try: groups.setdefault((Path(path).stat().st_size,digest(path)),[]).append(path)
        except OSError: continue
    return [g for g in groups.values() if len(g)>1]

def waveform(path):
    # First 60 seconds only; bounded decoded data.
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-t','60','-vn','-ac','1','-ar','2000','-f','s16le','pipe:1'],timeout=30)
    samples=[abs(v[0]) for v in struct.iter_unpack('<h',raw)]
    if not samples: return []
    step=max(1,(len(samples)+199)//200)
    return [max(samples[i:i+step])/32768 for i in range(0,len(samples),step)]
