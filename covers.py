"""Atomic artwork update using the same native tag writer as conversion."""
import pathlib, tempfile, shutil, os

def embed(path,image):
    from metadata_writer import write_tags
    from track_metadata import read_track
    path=pathlib.Path(path); image=pathlib.Path(image)
    if image.stat().st_size>20_000_000: raise ValueError('Túl nagy borítókép')
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        copy=pathlib.Path(tmp)/path.name; shutil.copy2(path,copy)
        write_tags(copy,{},image.read_bytes())
        if not read_track(copy)['art']: raise ValueError('Borítókép visszaolvasása sikertelen')
        os.replace(copy,path)
