<div align="center">

<img src="app_icon.png" alt="SaturnNix Audio Studio logo" width="120">

# SaturnNix Audio Studio

**Convert. Organize. Listen.**

Free desktop audio converter, music player and media library for Linux and Windows.

[![Version](https://img.shields.io/badge/version-4.1.3-blue)](https://github.com/Szaturnusz/SaturnNix/releases/tag/v4.1.3)
![Edition](https://img.shields.io/badge/edition-Free-2563eb)
![Linux](https://img.shields.io/badge/Linux-DEB-FCC624?logo=linux&logoColor=black)
![Windows](https://img.shields.io/badge/Windows-x64-0078D4?logo=windows)
![Languages](https://img.shields.io/badge/languages-14-5865F2)
[![Build](https://github.com/Szaturnusz/SaturnNix/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/Szaturnusz/SaturnNix/actions/workflows/build.yml)

[Downloads](#downloads) · [What's new](#whats-new-in-413) · [Features](#features) · [Screenshots](#screenshots) · [Installation](#installation) · [Support](#support)

</div>

## Downloads

**Latest stable release: 4.1.3 – Free Edition**

| Platform | Package | Download |
| --- | --- | --- |
| Linux Mint / Ubuntu / Debian | DEB installer | [Download DEB](https://github.com/Szaturnusz/SaturnNix/releases/download/v4.1.3/saturnix-audio_4.1.3_all.deb) |
| Windows x64 | EXE installer | [Download EXE](https://github.com/Szaturnusz/SaturnNix/releases/download/v4.1.3/SaturnNix-Setup-4.1.3.exe) |
| Windows x64 | Portable ZIP | [Download ZIP](https://github.com/Szaturnusz/SaturnNix/releases/download/v4.1.3/SaturnNix-4.1.3-Windows-Portable.zip) |

[Release notes and all downloads](https://github.com/Szaturnusz/SaturnNix/releases/tag/v4.1.3)

## About

SaturnNix Audio Studio brings local audio conversion, authorized online audio downloading, a searchable music library and a vinyl-inspired player into one application. Developed by **Szaturnusz**, Hungary.

## What's new in 4.1.3

- **Native Cinnamon panel player (Linux Mint):** animated vinyl artwork and individual previous, play/pause and next controls appear in available panel space only when the main or mini window is minimized. Clicking the record restores the main window.
- **Automatic panel layout:** adapts to free space without covering other applets; hides if too little space remains, and stops its animation when restored or closed.
- **Mini player:** explicit sidebar button or Ctrl + Shift + M switches to the compact player without interrupting playback. Its restore button returns to the main window.
- **Clean window behavior:** X exits directly without a popup or opening another window. Removed the duplicate menu-based notification-area icon.
- **Shared playback:** panel, keyboard, mini and main controls use the same VLC engine, MPRIS metadata and current cover. Linux desktops without Cinnamon retain ordinary window minimization and compatible MPRIS controls.
- **Stable foundation:** retains the responsive layout, persistent conversion queue, seven output formats, per-job audio quality options, next-track preparation, equalizer, diagnostics, 14 languages and optional update checks.

See [panel behavior and compatibility](docs/4.1.3-panel-visibility.md) for details.

## Features

### Audio conversion

- Convert audio files locally with FFmpeg; local conversion does not require an online source.
- Accept supported HTTPS YouTube links only for content you have permission to download. A single video is selected by default; optional playlists are limited to 50 entries.
- Choose output folder, format and available quality parameters. Optional volume normalization and silence trimming at the start and end.
- Optional metadata, artwork, SponsorBlock and online music recognition where supported.
- Existing output files are never silently overwritten; network retries are bounded.

### Audio formats

| Format | Extension | Type |
| --- | --- | --- |
| MP3 | `.mp3` | Lossy |
| AAC | `.aac` | AAC in ADTS stream |
| M4A | `.m4a` | AAC in MPEG-4 container |
| OGG | `.ogg` | Vorbis |
| OPUS | `.opus` | Opus |
| FLAC | `.flac` | Lossless compressed |
| WAV | `.wav` | Uncompressed integer PCM (16/24/32-bit) |

Supported options vary by encoder and format. Metadata and artwork support also varies by format and external player. Converting lossy audio to FLAC/WAV does not restore lost sound quality.

### Library and playback

- Search by title, artist or album; display embedded artwork and track information.
- Animated vinyl record, audio-driven spectrum and timeline, ten-band playback equalizer (Flat, Bass, Rock, Electronic and Vocal presets).
- Compact Mini Player via sidebar or Ctrl + Shift + M, background playback and shared play/pause, seeking, volume, repeat and shuffle controls.
- Linux Mint Cinnamon native minimized-only panel controls with a spinning record containing the current track artwork. Click the record to restore the main window. Other Linux desktops use compatible MPRIS controls; the Cinnamon panel is not available on Windows.
- Prepares the next local track close to the end of playback to reduce transitions. LibVLC 3 does not guarantee sample-accurate gapless playback. Equalizer effects do not change original audio files.

### Settings and diagnostics

- Light, dark and system appearance; configurable resource usage, audio settings and language.
- CPU and memory monitoring; temperatures only where sensors are available.
- FFmpeg/FFprobe and VLC dependency checks, optional Linux MPRIS status, manual yt-dlp update and optional GitHub release checking.
- Saved local queue, settings and playback position. Resuming an interrupted job starts that job again; existing output files remain protected.

### Keyboard shortcuts (focused application window)

| Shortcut | Action |
| --- | --- |
| Ctrl + Space | Play / pause |
| Ctrl + Left / Right | Previous / next track |
| Ctrl + Up / Down | Volume up / down |
| Ctrl + M | Mute |
| Ctrl + Shift + Left / Right | Seek backward / forward |
| Ctrl + Shift + S | Stop |
| Ctrl + Shift + M | Open Mini Player |

## Screenshots

The main-window screenshots show the earlier 4.0-series interface. The Cinnamon panel image is a screenshot of the current native 4.1.3 controls.

### Audio converter

![Audio converter](docs/screenshots/converter.png)

### Vinyl Music Studio

![Vinyl Music Studio](docs/screenshots/library.png)

### Mini Player

![Mini Player](docs/screenshots/mini-player.png)

### Native Cinnamon panel player (4.1.3)

![Minimized-only Cinnamon panel: spinning vinyl, previous, play/pause and next](docs/screenshots/cinnamon-panel.png)

Appears only while a SaturnNix window is minimized; restoring the app hides it.

### Equalizer

![Equalizer](docs/screenshots/equalizer.png)

### Settings Center

![Settings Center](docs/screenshots/settings.png)

### Diagnostics

![Diagnostics](docs/screenshots/diagnostics.png)

## Installation

### Linux – DEB package (recommended)

Download the DEB package above and open a terminal in the download directory:

```bash
sudo apt install ./saturnix-audio_4.1.3_all.deb
saturnix-audio
```

The package declares Python 3, venv, Tk, FFmpeg and VLC dependencies. On first launch, Internet access may be required to install Python packages into the user-owned virtual environment. Launch from the application menu or the terminal as a normal user, not as root. The package replaces the legacy `ytdownmp3` package while retaining its user configuration directory. On Cinnamon, first normal launch installs the SaturnNix panel applet for the current user. Removing it from the panel is respected.

### Windows x64 – EXE installer

1. Install FFmpeg and FFprobe (both available on PATH) and VLC Media Player separately.
2. Download and run `SaturnNix-Setup-4.1.3.exe`.
3. Start SaturnNix Audio Studio from the Start menu.

The installer is per-user and does not require administrative privileges. The compiled application contains its Python runtime; a separate Python installation is not needed to use it.

### Windows x64 – portable

1. Install FFmpeg, FFprobe and VLC as described above.
2. Download and extract the complete portable ZIP to a folder.
3. Run `SaturnNix.exe` and keep the extracted files together.

## Run or build from source

The verified release sources are available through the [v4.1.3 tag](https://github.com/Szaturnusz/SaturnNix/tree/v4.1.3).

### Linux

```bash
git clone --branch v4.1.3 https://github.com/Szaturnusz/SaturnNix.git
cd SaturnNix
bash install-linux.sh
bash run.sh
```

To build the Linux DEB from the source directory:

```bash
bash build_linux.sh
sudo apt install ./dist/saturnix-audio_4.1.3_all.deb
```

### Windows

Use 64-bit Python 3.12 (the CI-tested version), FFmpeg/FFprobe on PATH and 64-bit VLC. To build the installer, install Inno Setup 6 as well. Run the following in Command Prompt from the source directory:

```bat
run.bat
```

Create the portable application and EXE installer:

```bat
build_windows.bat
```

For the portable build only, use `build_windows.bat --portable`. Output is written to `dist\SaturnNix\` and `dist\SaturnNix-Setup-4.1.3.exe` (when building the installer).

## Supported languages

| Language | Native name | Code |
| --- | --- | --- |
| Hungarian | Magyar | `hu` |
| English | English | `en` |
| German | Deutsch | `de` |
| French | Français | `fr` |
| Spanish | Español | `es` |
| Italian | Italiano | `it` |
| Russian | Русский | `ru` |
| Swedish | Svenska | `sv` |
| Norwegian | Norsk | `no` |
| Slovak | Slovenčina | `sk` |
| Romanian | Română | `ro` |
| Croatian | Hrvatski | `hr` |
| Turkish | Türkçe | `tr` |
| Greek | Ελληνικά | `el` |

Some third-party messages or untranslated strings may appear in English or Hungarian. Translation feedback is welcome.

## Technology

| Component | Technology |
| --- | --- |
| Application | Python 3 |
| Desktop interface | CustomTkinter / Tkinter |
| Audio conversion | FFmpeg / FFprobe |
| Authorized online downloads | yt-dlp |
| Playback | VLC / python-vlc |
| Metadata and artwork | Mutagen / Pillow |
| Optional music recognition | ShazamIO |
| Spectrum and system monitoring | NumPy / psutil |
| Linux media controls | D-Bus / MPRIS 2 |
| Native Cinnamon panel | Cinnamon applet / CJS, St and Clutter |
| Packaging | DEB / PyInstaller / Inno Setup |

## Development and testing

The modular source separates the interface, conversion engine, job queue, library, player, metadata, localization and diagnostics.

Run the automated suite after installing dependencies:

```bash
python -m unittest discover -v
```

Use the installed project's virtual environment Python if it is not already activated.

The [GitHub Actions build](https://github.com/Szaturnusz/SaturnNix/actions/workflows/build.yml) runs Linux and Windows verification, including Linux GUI and isolated MPRIS tests, plus Windows portable and installed executable smoke tests. Version 4.1.3 was locally verified on Linux Mint Cinnamon with real minimize/restore transitions, a native panel applet, pause/resume, previous/next and cover restoration, using silent test fixtures. Audio devices and display behavior can vary on individual computers.

## Privacy and responsible use

Local playback and conversion do not require online recognition. Optional recognition sends audio data to an external service. Downloads, online artwork, SponsorBlock and release checks may also contact external services. Use these features only as appropriate.

Download or convert material only when you have the necessary rights or permission, in compliance with applicable law and service terms. SaturnNix Audio Studio does not grant rights to third-party content.

## Support

- [Report bugs or request features](https://github.com/Szaturnusz/SaturnNix/issues)
- [View official release notes and downloads](https://github.com/Szaturnusz/SaturnNix/releases)

Include your app version, operating system, affected format, steps to reproduce and relevant error messages. Remove private information from logs before sharing.

## License

Free Edition describes the product edition, not an open-source license. Third-party components remain subject to their own license terms.

---

<div align="center">

**SaturnNix Audio Studio · Developed by Szaturnusz**

Made in Hungary · Free Edition · 4.1.3

</div>
