"""Local diagnostic summaries and honest media-size/time estimates."""
import math,re,subprocess,json
from pathlib import Path

def safe_error(exc):
    text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',str(exc))
    text=' '.join(text.split())
    text=re.sub(r'https?://[^\s]+', '[URL]',text)
    return text[:1000] or type(exc).__name__

def error_category(exc):
    from engine import transient_error
    text=str(exc).lower()
    if any(v in text for v in ('403','401','private','drm','copyright','sign in','429')): return 'Hozzáférési vagy szolgáltatási korlát'
    if transient_error(exc): return 'Átmeneti hálózati hiba'
    if isinstance(exc,FileNotFoundError) or 'no such file' in text or 'not found' in text: return 'Hiányzó fájl vagy program'
    if isinstance(exc,PermissionError) or 'permission denied' in text or 'no space left' in text: return 'Mentési vagy jogosultsági hiba'
    if any(v in text for v in ('requested format','invalid','encoder','codec','unsupported')): return 'Formátum- vagy kódolási hiba'
    return 'Feldolgozási hiba'

def probe_audio(path):
    try:
        raw=subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=sample_rate,channels,duration:format=duration','-of','json',str(Path(path).resolve())],timeout=8,stderr=subprocess.DEVNULL)
        obj=json.loads(raw); stream=obj['streams'][0]
        duration=float(obj.get('format',{}).get('duration') or stream.get('duration') or 0)
        if not math.isfinite(duration) or duration<=0: duration=0
        return {'duration':duration,'sample_rate':int(stream.get('sample_rate') or 0),'channels':int(stream.get('channels') or 0)}
    except (OSError,ValueError,TypeError,KeyError,IndexError,subprocess.SubprocessError): return {'duration':0,'sample_rate':0,'channels':0}

def estimate_size(info,fmt,bitrate=None,sample_rate=None,normalize=False,trim=False,wave_bits=None,channels=None):
    """Approximate byte count; FLAC/VBR cannot be predicted without encoding."""
    duration=info.get('duration',0)
    if not duration or not math.isfinite(duration): return None
    if fmt=='FLAC' or (fmt=='OGG' and bitrate is None): return None
    if fmt=='WAV':
        if normalize and sample_rate is None: return None
        rate=sample_rate or info.get('sample_rate',0); channels=channels or info.get('channels',0)
        if not rate or not channels:return None
        return int(duration*rate*channels*((wave_bits or 16)//8))+44
    rate=bitrate or (192 if fmt=='OPUS' else 320)
    return int(duration*rate*1000/8)

def estimate_eta(elapsed,fraction):
    if not math.isfinite(elapsed) or not math.isfinite(fraction) or elapsed<.4 or not .02<=fraction<1: return None
    return max(0,round(elapsed*(1-fraction)/fraction))
