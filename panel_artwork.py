"""Private, bounded local artwork cache exposed only through session MPRIS."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
from collections import OrderedDict
from vinyl import record

class PanelArtwork:
    def __init__(self):
        self.temp=TemporaryDirectory(prefix='saturnix-panel-')
        self.root=Path(self.temp.name)
        self.files=OrderedDict()
    def create(self,art):
        data=art if isinstance(art,bytes) and len(art)<20_000_000 else b''
        key=hashlib.sha256(data).hexdigest()
        if key in self.files:
            self.files.move_to_end(key);return self.files[key].as_uri()
        path=self.root/(key+'.png')
        record(data or None,size=96).save(path,format='PNG')
        self.files[key]=path
        while len(self.files)>8:
            _,old=self.files.popitem(last=False)
            old.unlink(missing_ok=True)
        return path.as_uri()
    def close(self):
        self.temp.cleanup()
