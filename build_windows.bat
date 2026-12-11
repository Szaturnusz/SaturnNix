@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv || exit /b 1
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || exit /b 1
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onedir --windowed --icon app_icon.ico --add-data "app_icon.png;." --name SaturnNix --collect-all customtkinter --collect-all shazamio --hidden-import vlc main.py || exit /b 1
