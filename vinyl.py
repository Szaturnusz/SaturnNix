"""Small, bounded-cost vinyl artwork renderer."""
from PIL import Image, ImageDraw, ImageOps
import io

def record(art=None, size=184):
    n=size*2; im=Image.new('RGBA',(n,n)); d=ImageDraw.Draw(im)
    d.ellipse((4,4,n-5,n-5),fill='#10131b',outline='#64748b',width=3)
    for r in range(n//2-10,n//4,-5):
        d.ellipse((n//2-r,n//2-r,n//2+r,n//2+r),outline='#303846',width=2)
    for a in (30,210):
        d.arc((12,12,n-13,n-13),a,a+36,fill='#536078',width=5)
    s=n//2; pos=(n-s)//2
    label=Image.new('RGBA',(s,s),'#455fc0')
    if art and len(art)<20_000_000:
        try:
            with Image.open(io.BytesIO(art)) as src:
                label=ImageOps.fit(src.convert('RGBA'),(s,s))
        except (OSError,ValueError,Image.DecompressionBombError): pass
    mask=Image.new('L',(s,s)); ImageDraw.Draw(mask).ellipse((0,0,s-1,s-1),fill=255)
    im.paste(label,(pos,pos),mask)
    d.ellipse((n//2-5,n//2-5,n//2+5,n//2+5),fill='#10131b',outline='#aab8d0')
    return im.resize((size,size),Image.Resampling.LANCZOS)

def thumbnail(art=None, size=44):
    im=Image.new('RGB',(size,size),'#784e76')
    if art and len(art)<20_000_000:
        try:
            with Image.open(io.BytesIO(art)) as src:
                im=ImageOps.fit(src.convert('RGB'),(size,size))
        except (OSError,ValueError,Image.DecompressionBombError): pass
    else:
        d=ImageDraw.Draw(im); d.ellipse((9,9,size-9,size-9),outline='#f0c2db',width=2); d.ellipse((size//2-2,size//2-2,size//2+2,size//2+2),fill='#f0c2db')
    mask=Image.new('L',(size,size)); ImageDraw.Draw(mask).rounded_rectangle((0,0,size-1,size-1),radius=6,fill=255); im.putalpha(mask); return im
