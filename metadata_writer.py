"""Native tags for supported containers; never write placeholder metadata."""
from mutagen import File
from mutagen.id3 import TIT2,TPE1,TALB,TPE2,TCON,TDRC,TRCK,TPOS,TCOM,COMM,USLT,TCOP,TPUB,TSRC,APIC
from mutagen.mp4 import MP4,MP4Cover
from mutagen.wave import WAVE
from mutagen.mp3 import MP3
from mutagen.flac import FLAC,Picture
from mutagen.id3 import ID3, ID3NoHeaderError
from mutagen.aac import AAC
import base64,io
from PIL import Image
FIELDS={'title':('TIT2','©nam'),'artist':('TPE1','©ART'),'album':('TALB','©alb'),'albumartist':('TPE2','aART'),'genre':('TCON','©gen'),'date':('TDRC','©day'),'tracknumber':('TRCK','trkn'),'discnumber':('TPOS','disk'),'composer':('TCOM','©wrt'),'comment':('COMM','©cmt'),'lyrics':('USLT','©lyr'),'copyright':('TCOP','cprt'),'publisher':('TPUB','----:com.apple.iTunes:LABEL'),'isrc':('TSRC','----:com.apple.iTunes:ISRC')}

def write_tags(path, metadata, art=None):
    audio=File(path)
    if audio is None: raise ValueError('Unsupported audio container')
    raw_aac=isinstance(audio,AAC)
    if raw_aac:
        try: audio.tags=ID3(path)
        except ID3NoHeaderError: audio.tags=ID3()
    elif audio.tags is None: audio.add_tags()
    for key,(id3,mp4) in FIELDS.items():
        value=metadata.get(key)
        if not value: continue
        value=str(value)
        if isinstance(audio,(WAVE,MP3,AAC)):
            cls=globals()[id3]; audio.tags.delall(id3)
            audio.tags.add(cls(encoding=3,text=value,**({'lang':'eng','desc':''} if id3 in ('COMM','USLT') else {})))
        elif isinstance(audio,MP4):
            if mp4 in ('trkn','disk'):
                parts=value.split('/'); audio[mp4]=[(int(parts[0]),int(parts[1]) if len(parts)>1 else 0)] if all(x.isdigit() for x in parts) and len(parts)<=2 else audio.get(mp4,[])
            elif mp4.startswith('----'): audio[mp4]=[value.encode()]
            else: audio[mp4]=[value]
        else: audio[key]=[value]
    if art:
        with Image.open(io.BytesIO(art)) as im:
            if im.width*im.height>25_000_000: raise ValueError('Artwork too large')
            im.thumbnail((1200,1200)); im=im.convert('RGB'); buf=io.BytesIO(); im.save(buf,'JPEG',quality=92); data=buf.getvalue(); w,h=im.size
        pic=Picture(); pic.type=3; pic.mime='image/jpeg'; pic.data=data; pic.width=w; pic.height=h; pic.depth=24
        if isinstance(audio,(WAVE,MP3,AAC)):
            audio.tags.delall('APIC'); audio.tags.add(APIC(mime='image/jpeg',type=3,desc='Cover',data=data))
        elif isinstance(audio,MP4): audio['covr']=[MP4Cover(data,imageformat=MP4Cover.FORMAT_JPEG)]
        elif isinstance(audio,FLAC): audio.clear_pictures(); audio.add_picture(pic)
        else: audio['metadata_block_picture']=[base64.b64encode(pic.write()).decode('ascii')]
    if raw_aac: audio.tags.save(path, v2_version=3)
    else: audio.save()
