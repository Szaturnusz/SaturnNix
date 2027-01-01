"""Read embedded tags without modifying audio files."""
from pathlib import Path
import base64, json, subprocess

def read_track(path):
    from mutagen import File
    result=dict(title=Path(path).stem,artist='Ismeretlen előadó',album='',duration=0,art=None,format=Path(path).suffix.lstrip('.').upper() or '?')
    from metadata_writer import FIELDS
    found=set()
    aliases_map={k:(a,b,k) for k,(a,b) in FIELDS.items()}
    try:
        from mutagen.aac import AAC
        audio=AAC(path) if Path(path).suffix.lower()=='.aac' else File(path)
        if audio is not None:
            result['duration']=getattr(audio.info,'length',0)
            tags=audio.tags or {}
            from mutagen.aac import AAC
            if isinstance(audio,AAC):
                from mutagen.id3 import ID3, ID3NoHeaderError
                try: tags=ID3(path)
                except ID3NoHeaderError: pass
            try:
                easy=File(path,easy=True)
                for key in FIELDS:
                    values=easy.get(key,[]) if easy is not None else []
                    if values: result[key]=str(values[0]); found.add(key)
            except Exception: pass
            for key,aliases in aliases_map.items():
                if key in found: continue
                for alias in aliases:
                    try: value=tags.get(alias)
                    except (ValueError, KeyError): continue
                    if not value and hasattr(tags,'getall'):
                        frames=tags.getall(alias); value=frames[0] if frames else None
                    if value:
                        value=getattr(value,'text',value)
                        value=value[0] if isinstance(value,(list,tuple)) else value
                        if isinstance(value,tuple): value='/'.join(map(str,value))
                        if isinstance(value,bytes): value=value.decode('utf-8','replace')
                        result[key]=str(value); found.add(key); break
            pictures=getattr(audio,'pictures',[])
            if pictures: result['art']=next((p.data for p in pictures if p.type==3),pictures[0].data)
            elif hasattr(tags,'getall'):
                pics=tags.getall('APIC'); result['art']=next((p.data for p in pics if p.type==3),pics[0].data if pics else None)
            elif tags.get('covr'): result['art']=bytes(tags['covr'][0])
            elif tags.get('metadata_block_picture'):
                from mutagen.flac import Picture
                for encoded in tags['metadata_block_picture']:
                    try:
                        picture=Picture(base64.b64decode(encoded)); result['art']=picture.data
                        if picture.type==3: break
                    except Exception: continue
            elif tags.get('coverart'):
                result['art']=base64.b64decode(tags['coverart'][0])
    except Exception: pass
    if len(found)<len(FIELDS) or not result['duration']:
        try:
            data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(Path(path).resolve())],timeout=5,stderr=subprocess.DEVNULL))
            streams=data.get('streams',[])
            data=data.get('format',{})
            tags={k.lower():v for stream in streams if stream.get('codec_type')=='audio' for k,v in stream.get('tags',{}).items()}
            tags.update({k.lower():v for k,v in data.get('tags',{}).items()})
            for key in FIELDS:
                if key not in found and tags.get(key): result[key]=tags[key]; found.add(key)
            if not result['duration']: result['duration']=float(data.get('duration',0))
        except Exception: pass
    result['embedded_fields']=found | {k for k in FIELDS if k not in ('title','artist','album') and result.get(k)}
    return result

def clock(seconds):
    seconds=max(0,int(seconds)); return f'{seconds//60}:{seconds%60:02d}'

def cover_thumbnail(data, size=120):
    from PIL import Image, ImageOps
    import io
    with Image.open(io.BytesIO(data)) as source:
        if source.width * source.height > 25_000_000:
            raise ValueError('Túl nagy borítókép')
        image = ImageOps.exif_transpose(source).convert('RGBA')
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
        canvas = Image.new('RGBA', (size, size), '#172338')
        canvas.alpha_composite(image, ((size-image.width)//2, (size-image.height)//2))
        return canvas.convert('RGB')


def cached_library_track(cache,path,limit=512):
    """Only keep bounded 44px thumbnails, not full embedded artworks."""
    if path in cache:
        return cache[path]
    from vinyl import thumbnail
    m=dict(read_track(path))
    m['thumb']=thumbnail(m.pop('art',None))
    if len(cache)>=limit: cache.pop(next(iter(cache)))
    cache[path]=m
    return m
