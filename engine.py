import subprocess, tempfile, pathlib, os, threading, json, shutil, errno
FORMATS={'MP3':('libmp3lame','mp3'),'AAC':('aac','aac'),'OGG':('libvorbis','ogg'),'OPUS':('libopus','opus'),'FLAC':('flac','flac'),'WAV':('pcm_s16le','wav'),'M4A':('aac','m4a')}
def convert(source, folder, fmt, normalize=False, cancel=None, log=print, trim=False, threads=2, metadata=None, art=None):
    if cancel and cancel.is_set(): raise RuntimeError("Megszakítva")
    codec, ext=FORMATS[fmt]; folder=pathlib.Path(folder); folder.mkdir(parents=True,exist_ok=True)
    source=pathlib.Path(source); target=folder/(source.stem+'.'+ext)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        out=pathlib.Path(tmp)/('audio.'+ext)
        args=['ffmpeg','-nostdin','-v','error','-filter_threads',str(max(1,min(4,threads))),'-i',str(source),'-map','0:a:0','-map_metadata','-1','-c:a',codec,'-threads',str(max(1,min(4,threads)))]
        filters=[]
        if trim: filters.append('silenceremove=start_periods=1:start_duration=0.5:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_duration=0.5:start_threshold=-50dB,areverse')
        if normalize: filters.append('loudnorm=I=-14:TP=-1.5:LRA=11')
        if filters: args+=['-af',','.join(filters)]
        if fmt=='AAC': args+=['-f','adts']
        # loudnorm can internally upsample to 192 kHz; on some Windows FFmpeg
        # builds FLAC receives an invalid 192000-sample frame. Resample the
        # FLAC output to a standard 48 kHz rate only when normalization is on.
        if fmt=='FLAC' and normalize: args+=['-ar','48000']
        if fmt=='OGG': args+=['-q:a','6']
        if fmt in ('MP3','AAC','M4A','OPUS'): args+=['-b:a','192k' if fmt=='OPUS' else '320k']
        with open(pathlib.Path(tmp)/'error.log','w+') as err:
            p=subprocess.Popen(args+[str(out)],stderr=err)
            while p.poll() is None:
                if cancel and cancel.wait(.2):
                    p.terminate()
                    try: p.wait(timeout=3)
                    except subprocess.TimeoutExpired: p.kill(); p.wait()
                    raise RuntimeError('Megszakítva')
                if not cancel: threading.Event().wait(.2)
            if p.returncode: err.seek(0); raise RuntimeError(err.read())
        if cancel and cancel.is_set(): raise RuntimeError("Megszakítva")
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
        log(str(target)); return target

def download_progress(data):
    total=data.get('total_bytes') or data.get('total_bytes_estimate') or 0
    done=data.get('downloaded_bytes') or 0
    fraction=max(0.0,min(1.0,done/total)) if total>0 else 0.0
    speed=data.get('speed') or 0
    eta=data.get('eta')
    return fraction, f'{fraction:.1%} | {speed/1048576:.2f} MiB/s | ETA: {eta if eta is not None else "–"} s'

def download(url, folder, fmt, normalize, cancel, log, trim=False, threads=2, fragments=2, sponsor=False, artwork=False, progress=None):
    if cancel.is_set(): raise RuntimeError("Megszakítva")
    from urllib.parse import urlparse
    u=urlparse(url)
    if u.scheme!='https' or u.username or u.password or u.port not in (None,443) or u.hostname not in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be','music.youtube.com'): raise ValueError('Érvényes YouTube HTTPS cím szükséges')
    import yt_dlp
    with tempfile.TemporaryDirectory() as tmp:
        def hook(d):
            if cancel.is_set(): raise RuntimeError('Megszakítva')
            if d['status']=='downloading' and progress:
                progress(download_progress(d))
            elif d['status']=='finished' and progress:
                progress((1.0, 'Letöltve – feldolgozás'))
        opts={'format':'bestaudio/best','outtmpl':tmp+'/%(title).150B [%(id)s].%(ext)s','progress_hooks':[hook],'noplaylist':False,'playlistend':50,'quiet':True,'writeinfojson':True,'concurrent_fragment_downloads':max(1,min(4,fragments)),'socket_timeout':20,'retries':2}
        if artwork: opts['writethumbnail']=True
        if sponsor:
            opts['postprocessors']=[{'key':'SponsorBlock','categories':['sponsor','selfpromo','interaction','intro','outro','music_offtopic']},{'key':'ModifyChapters','remove_sponsor_segments':['sponsor','selfpromo','interaction','intro','outro','music_offtopic']}]
        with yt_dlp.YoutubeDL(opts) as y:
            if y.download([url]): raise RuntimeError('Letöltési hiba')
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
                output=convert(p,folder,fmt,normalize,cancel,log,trim,threads,metadata,art=art)
                results.append(output)
        if not results: raise RuntimeError("Nem található feldolgozható hangfájl")
        return results
