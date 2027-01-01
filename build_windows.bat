@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller || exit /b 1
.venv\Scripts\python.exe -m unittest discover -v || exit /b 1
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --icon app_icon.ico --add-data "app_icon.png;." --name SaturnNix --collect-all customtkinter --collect-all shazamio --hidden-import vlc main.py || exit /b 1
if /I "%~1"=="--portable" exit /b 0
set "ISCC="
for /f "delims=" %%i in ('where ISCC.exe 2^>nul') do if not defined ISCC set "ISCC=%%i"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (
  echo Install Inno Setup 6 to build the Windows installer.
  echo A portable build is available under dist\SaturnNix.
  exit /b 1
)
"%ISCC%" setup_windows.iss || exit /b 1
echo Windows installer: dist\SaturnNix-Setup-4.1.3.exe
