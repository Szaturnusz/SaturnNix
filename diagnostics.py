"""Local diagnostics; no network or personal paths in output."""
import importlib.metadata as md
import platform, shutil, subprocess, sys

def report():
    lines=[f'Python: {platform.python_version()}',f'OS: {platform.system()} {platform.machine()}']
    for name in ('customtkinter','yt-dlp','psutil','mutagen','shazamio','python-vlc','Pillow'):
        try: version=md.version(name)
        except md.PackageNotFoundError: version='missing'
        lines.append(f'{name}: {version}')
    for name in ('ffmpeg','ffprobe'):
        if not shutil.which(name): lines.append(f'{name}: missing'); continue
        try:
            r=subprocess.run([name,'-version'],capture_output=True,text=True,timeout=5)
            lines.append(r.stdout.splitlines()[0] if r.returncode==0 and r.stdout else f'{name}: failed')
        except (OSError,subprocess.TimeoutExpired): lines.append(f'{name}: failed')
    return '\n'.join(lines)
if __name__=='__main__': print(report())

def preflight():
    """Probe executable and native library availability without installing or networking."""
    rows=[]
    for name in ('ffmpeg','ffprobe'):
        found=bool(shutil.which(name)); ok=False
        if found:
            try: ok=subprocess.run([name,'-version'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5).returncode==0
            except (OSError,subprocess.TimeoutExpired): pass
        rows.append((name,ok,True))
    try:
        import vlc
        ok=bool(vlc.libvlc_get_version())
    except Exception:ok=False
    rows.append(('VLC / libVLC',ok,True))
    for module in ('yt_dlp','mutagen','numpy','customtkinter'):
        try:
            __import__(module);ok=True
        except Exception:ok=False
        rows.append((module,ok,True))
    if sys.platform.startswith('linux'):
        try:import dbus_next;ok=True
        except ImportError:ok=False
        rows.append(('MPRIS / D-Bus',ok,False))
    return rows

def repair_hint(rows,system=None):
    system=system or platform.system()
    missing={name for name,ok,required in rows if not ok and required}
    packages=[]
    if missing & {'ffmpeg','ffprobe'}:packages.append('ffmpeg')
    if 'VLC / libVLC' in missing:packages.append('vlc')
    if packages and system=='Linux':return 'sudo apt install '+' '.join(packages)
    if packages and system=='Windows':return 'FFmpeg (https://ffmpeg.org/download.html)\nVLC (https://www.videolan.org/vlc/)'
    return ''
