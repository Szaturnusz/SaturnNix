"""Install our own Cinnamon applet into the user profile without moving other applets."""
import ast, json, os, shutil, subprocess
from pathlib import Path

UUID='saturnix-panel@szaturnusz'
FILES=('applet.js','metadata.json','stylesheet.css','record.png')

def gget(key):
    s=subprocess.check_output(['gsettings','get','org.cinnamon',key],text=True,timeout=5).strip()
    if s.startswith('@as '):s=s[4:]
    return ast.literal_eval(s)

def gset(key,value):
    subprocess.run(['gsettings','set','org.cinnamon',key,repr(value)],check=True,timeout=5)

def own(entry):
    fields=entry.split(':')
    return len(fields)>=5 and fields[3].lstrip('!')==UUID

def install_panel(marker=None,force=False):
    if 'cinnamon' not in os.environ.get('XDG_CURRENT_DESKTOP','').lower():return False
    source=Path(__file__).with_name('cinnamon-panel')
    dest=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'cinnamon/applets'/UUID
    previous=gget('enabled-applets')
    existing=[e for e in previous if own(e)]
    if not existing and marker and Path(marker).exists() and not force:return False
    was_missing=not (dest/'applet.js').exists()
    if dest.exists() and (dest/'metadata.json').exists():
        info=json.loads((dest/'metadata.json').read_text())
        if info.get('uuid')!=UUID:raise RuntimeError('Applet destination conflicts')
    dest.mkdir(parents=True,exist_ok=True)
    changed=False
    for name in FILES:
        if not (dest/name).exists() or (dest/name).read_bytes()!=(source/name).read_bytes():
            shutil.copy2(source/name,dest/name);changed=True
    if existing:
        if was_missing:
            # Restore just the formerly missing own entry.
            import time
            gset('enabled-applets',[e for e in previous if not own(e)])
            time.sleep(.4)
            gset('enabled-applets',previous)
        elif force or changed:
            # Cinnamon caches the JS module; reload just this applet, never the desktop.
            subprocess.run(['gdbus','call','--session','--dest','org.Cinnamon','--object-path','/org/Cinnamon','--method','org.Cinnamon.ReloadXlet',UUID,'APPLET'],check=True,timeout=5,stdout=subprocess.DEVNULL)

    else:
        panels=gget('panels-enabled')
        if not panels:return False
        # Prefer the least occupied centre zone of a horizontal panel.
        choices=[p for p in panels if p.split(':')[-1] in ('top','bottom')] or panels
        def occupancy(p):
            prefix='panel'+p.split(':')[0]+':center:'
            return sum(e.startswith(prefix) for e in previous)
        panel=min(choices,key=occupancy).split(':')[0]
        used=[int(e.split(':')[2]) for e in previous if e.startswith('panel'+panel+':center:')]
        order=max(used,default=-1)+1
        instance=gget('next-applet-id')
        gset('next-applet-id',instance+1)
        gset('enabled-applets',previous+[f'panel{panel}:center:{order}:{UUID}:{instance}'])
    if marker:
        marker=Path(marker);marker.parent.mkdir(parents=True,exist_ok=True);marker.write_text('installed\n')
    return True

if __name__=='__main__':
    print(install_panel(Path.home()/'.ytdownmp3/cinnamon-panel-installed',force=True))
