"""Explicit updates only inside the source installation virtual environment."""
import sys, subprocess

def update(log):
    if getattr(sys,'frozen',False) or sys.prefix==sys.base_prefix:
        raise RuntimeError('Update requires a source installation virtual environment.')
    result=subprocess.run([sys.executable,'-m','pip','install','--upgrade','yt-dlp'],capture_output=True,text=True,timeout=180)
    log(result.stdout)
    if result.returncode: raise RuntimeError(result.stderr)
