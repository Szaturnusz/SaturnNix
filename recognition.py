"""Optional online recognition; never rename or overwrite the audio on failure."""
import asyncio
from pathlib import Path

def recognize(path, timeout=45):
    async def run():
        from shazamio import Shazam
        client=Shazam()
        method=getattr(client,'recognize',None) or client.recognize_song
        result=await asyncio.wait_for(method(str(path)),timeout)
        track=result.get('track',{})
        album=next((m.get('text') for s in track.get('sections',[]) if s.get('type')=='SONG' for m in s.get('metadata',[]) if m.get('title')=='Album'),None)
        return {k:v for k,v in {'title':track.get('title'),'artist':track.get('subtitle'),'album':album}.items() if v}
    return asyncio.run(run())

def tag(path, metadata):
    from metadata_writer import write_tags
    write_tags(path, metadata)
