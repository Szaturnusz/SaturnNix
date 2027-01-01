import subprocess, tempfile, pathlib, os, threading, json, shutil, errno, math, time
FORMATS={'MP3':('libmp3lame','mp3'),'AAC':('aac','aac'),'OGG':('libvorbis','ogg'),'OPUS':('libopus','opus'),'FLAC':('flac','flac'),'WAV':('pcm_s16le','wav'),'M4A':('aac','m4a')}
def supported_url(url, playlist=False):
    """Validate the existing permitted web source before any network request."""
    from urllib.parse import urlsplit, parse_qs
    if not isinstance(url,str) or any(c.isspace() or ord(c)<32 for c in url):
        raise ValueError('Érvényes YouTube HTTPS cím szükséges')
    try:
        u=urlsplit(url)
        if u.scheme!='https' or u.username is not None or u.password is not None or u.port not in (None,443) or u.hostname not in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be','music.youtube.com'):
            raise ValueError
        params=parse_qs(u.query)
        if u.hostname=='youtu.be':
            valid=bool(u.path.strip('/')) and '/' not in u.path.strip('/')
        elif u.path=='/playlist':
            if not playlist: raise ValueError('playlist')
            valid=bool(params.get('list'))
        elif u.path=='/watch': valid=bool(params.get('v'))
        else: valid=any(u.path.startswith(prefix) and len(u.path)>len(prefix) and '/' not in u.path[len(prefix):].strip('/') for prefix in ('/shorts/','/live/','/embed/'))
        if not valid: raise ValueError
    except ValueError as exc:
        if str(exc)=='playlist': raise ValueError('A lejátszási lista letöltését külön engedélyezd.') from None
        raise ValueError('Érvényes YouTube HTTPS cím szükséges') from None
    return url

BITRATES=(96,128,160,192,256,320)
COMPRESSED=frozenset(('MP3','AAC','M4A','OGG','OPUS'))
BITRATES_BY_FORMAT={fmt:tuple(v for v in BITRATES if v<=({'OGG':160,'OPUS':256}.get(fmt,320))) for fmt in COMPRESSED}
SAMPLE_RATES={'MP3':(32000,44100,48000),'AAC':(32000,44100,48000,96000),'M4A':(32000,44100,48000,96000),'OGG':(32000,44100,48000),'OPUS':(48000,),'FLAC':(32000,44100,48000,96000),'WAV':(32000,44100,48000,96000)}
def quality_args(fmt,bitrate=None,sample_rate=None,normalize=False,wave_bits=None,channels=None):
    if fmt not in FORMATS: raise ValueError('Invalid audio format')
    if bitrate is not None and (type(bitrate) is not int or fmt not in COMPRESSED or bitrate not in BITRATES_BY_FORMAT[fmt]): raise ValueError('Invalid bitrate')
    if sample_rate is not None and (type(sample_rate) is not int or sample_rate not in SAMPLE_RATES[fmt]): raise ValueError('Invalid sample rate')
    if wave_bits is not None and (fmt!='WAV' or type(wave_bits) is not int or wave_bits not in (16,24,32)): raise ValueError('Invalid WAV bit depth')
    if channels is not None and (type(channels) is not int or channels not in (1,2)): raise ValueError('Invalid channel count')
    args=[]
    if channels is not None: args+=['-ac',str(channels)]
    if sample_rate is not None: args+=['-ar',str(sample_rate)]
    elif fmt=='FLAC' and normalize: args+=['-ar','48000']
    if bitrate is not None: args+=['-b:a',str(bitrate)+'k']
    elif fmt=='OGG': args+=['-q:a','6']
    elif fmt in ('MP3','AAC','M4A','OPUS'): args+=['-b:a','192k' if fmt=='OPUS' else '320k']
    return args

def transient_error(exc):
    import re
    # Only retry temporary transport failures, never authorization or format errors.
    text=str(exc).lower()
    if any(v in text for v in ('403','401','429','private','not available','video unavailable','copyright','sign in','drm','requested format','unsupported','cancel','megszakítva')): return False
    return isinstance(exc,(TimeoutError,ConnectionError)) or bool(re.search(r'\b(502|503|504)\b|timed? out|timeout|connection reset|connection refused|temporarily unavailable|temporary failure|remote end closed|network is unreachable',text))

def run_download(ydl_factory,options,url,cancel,log):
    for attempt in range(3):
        if cancel.is_set(): raise RuntimeError('Megszakítva')
        try:
            with ydl_factory(options) as y:
                if y.download([url]): raise RuntimeError('Letöltési hiba')
            return
        except Exception as exc:
            if cancel.is_set(): raise RuntimeError('Megszakítva') from None
            if attempt==2 or not transient_error(exc): raise
            log('Újrapróbálás: '+str(attempt+1)+'/2')
            if cancel.wait(2**attempt): raise RuntimeError('Megszakítva') from None

def audio_duration(source):
    try:
        value=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(source.resolve())],stderr=subprocess.DEVNULL,timeout=8).strip())
        return value if math.isfinite(value) and value>0 else 0
    except (OSError,ValueError,subprocess.SubprocessError): return 0

def conversion_fraction(path,duration):
    if not duration: return 0.0
    try:
        with path.open('rb') as f:
            f.seek(max(0,path.stat().st_size-8192)); data=f.read().decode('ascii','ignore')
        values=[line.split('=',1)[1] for line in data.splitlines() if line.startswith('out_time_us=')]
        elapsed=int(values[-1])/1_000_000 if values else 0
        return max(0.0,min(.98,elapsed/duration))
    except (OSError,ValueError,IndexError): return 0.0

def convert(source, folder, fmt, normalize=False, cancel=None, log=print, trim=False, threads=2, metadata=None, art=None, progress=None, bitrate=None, sample_rate=None, stats=None, wave_bits=None, channels=None):
    if cancel and cancel.is_set(): raise RuntimeError("Megszakítva")
    quality=quality_args(fmt,bitrate,sample_rate,normalize,wave_bits,channels)
    codec, ext=FORMATS[fmt]; codec='pcm_s'+str(wave_bits or 16)+'le' if fmt=='WAV' else codec; folder=pathlib.Path(folder); folder.mkdir(parents=True,exist_ok=True)
    source=pathlib.Path(source); target=folder/(source.stem+'.'+ext)
    from diagnostics_helpers import probe_audio,estimate_size,estimate_eta
    info=probe_audio(source) if stats else None
    duration=info['duration'] if info is not None else audio_duration(source) if progress else 0
    size=estimate_size(info,fmt,bitrate,sample_rate,normalize,trim,wave_bits,channels) if info is not None else None
    if stats: stats(('estimate',size,None,trim))
    start=time.monotonic()
    if progress: progress((0.0,'Konvertálás'))
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        out=pathlib.Path(tmp)/('audio.'+ext)
        args=['ffmpeg','-nostdin','-v','error','-filter_threads',str(max(1,min(4,threads))),'-i',str(source),'-map','0:a:0','-map_metadata','-1','-c:a',codec,'-threads',str(max(1,min(4,threads)))]
        filters=[]
        if trim: filters.append('silenceremove=start_periods=1:start_duration=0.5:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_duration=0.5:start_threshold=-50dB,areverse')
        if normalize: filters.append('loudnorm=I=-14:TP=-1.5:LRA=11')
        if filters: args+=['-af',','.join(filters)]
        progress_path=pathlib.Path(tmp)/'progress.txt'
        if progress: args+=['-progress',str(progress_path),'-nostats']
        if fmt=='AAC': args+=['-f','adts']
        # loudnorm can internally upsample to 192 kHz; on some Windows FFmpeg
        # builds FLAC receives an invalid 192000-sample frame. Resample the
        # FLAC output to a standard 48 kHz rate only when normalization is on.
        args+=quality
        with open(pathlib.Path(tmp)/'error.log','w+') as err:
            p=subprocess.Popen(args+[str(out)],stderr=err)
            last=0.0
            while p.poll() is None:
                if progress:
                    fraction=conversion_fraction(progress_path,duration)
                    if fraction>last:
                        last=fraction; progress((fraction,'Konvertálás'))
                        if stats: stats(('estimate',size,estimate_eta(time.monotonic()-start,fraction),trim))
                if cancel and cancel.wait(.2):
                    p.terminate()
                    try: p.wait(timeout=3)
                    except subprocess.TimeoutExpired: p.kill(); p.wait()
                    raise RuntimeError('Megszakítva')
                if not cancel: threading.Event().wait(.2)
            if p.returncode: err.seek(0); raise RuntimeError(err.read())
        if cancel and cancel.is_set(): raise RuntimeError("Megszakítva")
        if progress: progress((.98,'Metaadatok és mentés'))
        from track_metadata import read_track
        from metadata_writer import write_tags
        tags=read_track(source)
        values={k:tags[k] for k in tags['embedded_fields']}
        values.update({k:v for k,v in (metadata or {}).items() if v})
        art = art or tags['art']
        if values or art:
            write_tags(out,values,art)
            verified=read_track(out)
            if art and not verified['art']: raise RuntimeError('Borítókép visszaolvasása sikertelen')
            for key in ('title','artist','album'):
                if values.get(key) and verified.get(key)!=str(values[key]): raise RuntimeError('Metaadat ellenőrzési hiba: '+key)
        if cancel and cancel.is_set(): raise RuntimeError('Megszakítva')
        i=1
        while True:
            try:
                try:
                    os.link(out,target)
                except OSError as exc:
                    if exc.errno not in (errno.EPERM, errno.EOPNOTSUPP, errno.EXDEV, errno.ENOSYS, errno.EACCES): raise
                    # Exclusive creation prevents overwriting an existing file.
                    with out.open('rb') as src:
                        with target.open('xb') as dst:
                            try: shutil.copyfileobj(src,dst)
                            except BaseException:
                                dst.close(); target.unlink(missing_ok=True); raise
                break
            except FileExistsError:
                target=folder/(source.stem+f' ({i}).'+ext); i+=1
        log(str(target))
        if stats: stats(('actual',target.stat().st_size,0,False))
        if progress: progress((1.0,'Kész'))
        return target

def download_progress(data):
    total=data.get('total_bytes') or data.get('total_bytes_estimate') or 0
    done=data.get('downloaded_bytes') or 0
    fraction=max(0.0,min(1.0,done/total)) if total>0 else 0.0
    speed=data.get('speed') or 0
    eta=data.get('eta')
    return fraction, f'{fraction:.1%} | {speed/1048576:.2f} MiB/s | ETA: {eta if eta is not None else "–"} s'

def download(url, folder, fmt, normalize, cancel, log, trim=False, threads=2, fragments=2, sponsor=False, artwork=False, progress=None, playlist=False, bitrate=None, sample_rate=None, stats=None, wave_bits=None, channels=None):
    if cancel.is_set(): raise RuntimeError("Megszakítva")
    supported_url(url,playlist)
    quality_args(fmt,bitrate,sample_rate,normalize,wave_bits,channels)
    import yt_dlp
    with tempfile.TemporaryDirectory() as tmp:
        def hook(d):
            if cancel.is_set(): raise RuntimeError('Megszakítva')
            if d['status']=='downloading' and progress:
                progress(download_progress(d))
            elif d['status']=='finished' and progress:
                progress((1.0, 'Letöltve – feldolgozás'))
        opts={'format':'bestaudio/best','outtmpl':tmp+'/%(title).150B [%(id)s].%(ext)s','progress_hooks':[hook],'noplaylist':not playlist,'playlistend':50,'quiet':True,'writeinfojson':True,'concurrent_fragment_downloads':max(1,min(4,fragments)),'socket_timeout':20,'retries':3,'fragment_retries':3,'extractor_retries':2,'continuedl':True,'overwrites':False}
        if artwork: opts['writethumbnail']=True
        if sponsor:
            opts['postprocessors']=[{'key':'SponsorBlock','categories':['sponsor','selfpromo','interaction','intro','outro','music_offtopic']},{'key':'ModifyChapters','remove_sponsor_segments':['sponsor','selfpromo','interaction','intro','outro','music_offtopic']}]
        run_download(yt_dlp.YoutubeDL,opts,url,cancel,log)
        results=[]
        for p in pathlib.Path(tmp).iterdir():
            if cancel.is_set(): raise RuntimeError('Megszakítva')
            if p.is_file() and p.suffix.lower() in ('.webm','.m4a','.mp4','.opus','.ogg','.mp3','.wav','.flac','.aac','.mkv'):
                info={}
                sidecar=p.with_suffix('.info.json')
                if not sidecar.exists():
                    sidecar=next((x for x in p.parent.glob('*.info.json') if x.name.removesuffix('.info.json')==p.stem),sidecar)
                if sidecar.exists():
                    info=json.loads(sidecar.read_text(encoding='utf-8'))
                metadata={'title':info.get('track') or info.get('title'),'artist':info.get('artist') or info.get('creator') or info.get('uploader') or info.get('channel'),'album':info.get('album'),'date':info.get('release_date') or info.get('release_year'),'tracknumber':info.get('track_number'),'genre':info.get('genre')}
                art=None
                if artwork:
                    for ext in ('.jpg','.jpeg','.png','.webp','.avif'):
                        image=p.with_suffix(ext)
                        if image.is_file():
                            art=image.read_bytes(); break
                    if art is None:
                        log('A letöltéshez nem érkezett borítókép')
                output=convert(p,folder,fmt,normalize,cancel,log,trim,threads,metadata,art=art,progress=progress,bitrate=bitrate,sample_rate=sample_rate,stats=stats,wave_bits=wave_bits,channels=channels)
                results.append(output)
        if not results: raise RuntimeError("Nem található feldolgozható hangfájl")
        return results
