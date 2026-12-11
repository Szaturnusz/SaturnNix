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
