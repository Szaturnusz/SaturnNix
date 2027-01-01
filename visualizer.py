"""Bounded FFT analysis of decoded source audio, synchronized to VLC time."""
import math, subprocess, array, sys

def spectrum(samples, bands=24):
    n=len(samples)
    if not n or n & (n-1): raise ValueError('power of two required')
    a=[complex(v*(0.5-0.5*math.cos(2*math.pi*i/max(1,n-1)))) for i,v in enumerate(samples)]
    j=0
    for i in range(1,n):
        bit=n>>1
        while j & bit: j^=bit; bit>>=1
        j^=bit
        if i<j: a[i],a[j]=a[j],a[i]
    m=2
    while m<=n:
        w=complex(math.cos(-2*math.pi/m),math.sin(-2*math.pi/m))
        for k in range(0,n,m):
            z=1
            for i in range(k,k+m//2):
                t=z*a[i+m//2]; a[i+m//2]=a[i]-t; a[i]+=t; z*=w
        m*=2
    edges=[max(1,round((n//2)**(i/bands))) for i in range(bands+1)]
    return [min(1, max(0,(20*math.log10(max(1e-8,max(abs(v) for v in a[lo:max(lo+1,hi)])/n/32768))+75)/75)) for lo,hi in zip(edges,edges[1:])]

def analyze(path, seconds, mode="spectrum"):
    result=subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1','-ss',str(max(0,seconds)),'-i',str(path),'-vn','-ac','1','-ar','16000','-t','0.064','-f','s16le','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=4,check=True)
    data=array.array('h'); data.frombytes(result.stdout)
    if sys.byteorder!='little': data.byteswap()
    samples=(list(data)+[0]*1024)[:1024]
    return waveform(samples) if mode=="waveform" else spectrum(samples)


def waveform(samples, points=64):
    if not samples: return [0.0]*points
    return [max(-1.0,min(1.0,samples[min(len(samples)-1,i*len(samples)//points)]/32768)) for i in range(points)]

# Decode contiguous blocks once, rather than launching FFmpeg per display frame.
FPS = 30
BLOCK_SECONDS = 8
RATE = 24000

def analyze_block(path, start):
    import numpy as np
    n = 2048
    hop = RATE // FPS
    raw = subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1','-ss',str(max(0,start-1)),'-i',str(path),'-ss',str(min(1,start)),'-vn','-ac','1','-ar',str(RATE),'-t',str(BLOCK_SECONDS+n/RATE),'-f','s16le','pipe:1'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15, check=True).stdout
    pcm = np.frombuffer(raw, dtype='<i2').astype(np.float32)/32768
    pcm = np.pad(pcm, (0,max(0,BLOCK_SECONDS*RATE+n-len(pcm))))
    frames = np.lib.stride_tricks.sliding_window_view(pcm,n)[::hop][:BLOCK_SECONDS*FPS]
    mag = abs(np.fft.rfft(frames*np.hanning(n),axis=1))/(n/4)
    edges = np.geomspace(35,11000,25)
    bands = []
    for lo,hi in zip(edges,edges[1:]):
        a=max(1,round(lo*n/RATE)); b=max(a+1,round(hi*n/RATE))
        bands.append(mag[:,a:b].max(axis=1))
    db=20*np.log10(np.maximum(np.stack(bands,axis=1),1e-8))
    return np.clip((db+60)/60,0,1).astype(np.float32)

def smooth_bands(previous, target):
    return [p+(v-p)*(.85 if v>p else .28) for p,v in zip(previous,target)]


def display_time(sample, raw, now, active):
    """Monotonic presentation clock; absorb small decoder timestamp jumps."""
    if not active:
        return None, raw
    if sample is None:
        return (raw, now, raw, now), raw
    last_raw, last_change, shown, last_now = sample
    if raw != last_raw:
        last_change = now
    predicted = shown + max(0, min(.25, now-last_now))
    if abs(raw-predicted) > .85 and raw != last_raw:
        predicted = raw
    else:
        predicted = max(shown, predicted + max(-.012, min(.012, (raw-predicted)*.08)))
        predicted = min(predicted, max(shown, raw+.65))
    return (raw,last_change,predicted,now), predicted
