<div align="center">

<img src="app_icon.png" alt="SaturnNix Audio Studio logo" width="120">

# SaturnNix Audio Studio

**Convert. Organize. Listen.**

Free desktop audio converter, music player and media library for Linux and Windows.

[![Version](https://img.shields.io/badge/version-4.1.0-blue)](https://github.com/Szaturnusz/SaturnNix/releases/tag/v4.1.0)
![Edition](https://img.shields.io/badge/edition-Free-2563eb)
![Linux](https://img.shields.io/badge/Linux-DEB-FCC624?logo=linux&logoColor=black)
![Windows](https://img.shields.io/badge/Windows-x64-0078D4?logo=windows)
![Languages](https://img.shields.io/badge/languages-14-5865F2)
[![Build](https://github.com/Szaturnusz/SaturnNix/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/Szaturnusz/SaturnNix/actions/workflows/build.yml)

[Downloads](#downloads) · [What's new](#whats-new-in-410) · [Features](#features) · [Screenshots](#screenshots) · [Installation](#installation) · [Support](#support)

</div>

## Downloads

**Latest stable release: 4.1.0 – Free Edition**

| Platform | Package | Download |
| --- | --- | --- |
| Linux Mint / Ubuntu / Debian | DEB installer | [Download DEB](https://github.com/Szaturnusz/SaturnNix/releases/download/v4.1.0/saturnix-audio_4.1.0_all.deb) |
| Windows x64 | EXE installer | [Download EXE](https://github.com/Szaturnusz/SaturnNix/releases/download/v4.1.0/SaturnNix-Setup-4.1.0.exe) |
| Windows x64 | Portable ZIP | [Download ZIP](https://github.com/Szaturnusz/SaturnNix/releases/download/v4.1.0/SaturnNix-4.1.0-Windows-Portable.zip) |

[Release notes and all downloads](https://github.com/Szaturnusz/SaturnNix/releases/tag/v4.1.0)

## About

SaturnNix Audio Studio brings local audio conversion, authorized online audio downloading, a searchable music library and a vinyl-inspired player into one application. Developed by **Szaturnusz**, Hungary.

## What's new in 4.1.0

- **Responsive interface:** improved narrow-window layouts, scrolling, player artwork, track list and Settings Center.
- **Reliable queue:** up to 100 conversion jobs, saved locally; explicit resume after restart, individual cancellation and failed-job retry.
- **Audio quality:** format-specific bitrate and sample rate, mono/stereo selection, WAV 16-, 24- or 32-bit integer PCM.
- **Progress:** measured FFmpeg progress, estimated output size and time remaining when enough information is available.
- **Playback:** saved volume, shuffle, repeat and last played position; next-track preparation and smoother playback timeline.
- **Desktop integration:** configurable equalizer, keyboard shortcuts, Linux MPRIS media controls and dependency diagnostics.
- **Release checks:** optional daily checks for official GitHub versions, without automatic downloads or installation.
- **Stability:** safe shutdown, bounded caches and automatic regression tests on Linux and Windows.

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
- Compact Mini Player, background playback and shared play/pause, seeking, volume, repeat and shuffle controls.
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

## Screenshots

These are real screenshots from the earlier 4.0-series interface. Version 4.1.0 improves the layout; the live interface may differ.

### Audio converter

![Audio converter](docs/screenshots/converter.png)

### Vinyl Music Studio

![Vinyl Music Studio](docs/screenshots/library.png)

### Mini Player

![Mini Player](docs/screenshots/mini-player.png)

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
sudo apt install ./saturnix-audio_4.1.0_all.deb
saturnix-audio
```

The package declares Python 3, venv, Tk, FFmpeg and VLC dependencies. On first launch, Internet access may be required to install Python packages into the user-owned virtual environment. Launch from the application menu or the terminal as a normal user, not as root. The package replaces the legacy `ytdownmp3` package while retaining its user configuration directory.

### Windows x64 – EXE installer

1. Install FFmpeg and FFprobe (both available on PATH) and VLC Media Player separately.
2. Download and run `SaturnNix-Setup-4.1.0.exe`.
3. Start SaturnNix Audio Studio from the Start menu.

The installer is per-user and does not require administrative privileges. The compiled application contains its Python runtime; a separate Python installation is not needed to use it.

### Windows x64 – portable

1. Install FFmpeg, FFprobe and VLC as described above.
2. Download and extract the complete portable ZIP to a folder.
3. Run `SaturnNix.exe` and keep the extracted files together.

## Run or build from source

The verified release sources are available through the [v4.1.0 tag](https://github.com/Szaturnusz/SaturnNix/tree/v4.1.0).

### Linux

```bash
git clone --branch v4.1.0 https://github.com/Szaturnusz/SaturnNix.git
cd SaturnNix
bash install-linux.sh
bash run.sh
```

To build the Linux DEB from the source directory:

```bash
bash build_linux.sh
sudo apt install ./dist/saturnix-audio_4.1.0_all.deb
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

For the portable build only, use `build_windows.bat --portable`. Output is written to `dist\SaturnNix\` and `dist\SaturnNix-Setup-4.1.0.exe` (when building the installer).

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
| Packaging | DEB / PyInstaller / Inno Setup |

## Development and testing

The modular source separates the interface, conversion engine, job queue, library, player, metadata, localization and diagnostics.

Run the automated suite after installing dependencies:

```bash
python -m unittest discover -v
```

Use the installed project's virtual environment Python if it is not already activated.

The [4.1.0 release build](https://github.com/Szaturnusz/SaturnNix/actions/runs/53195921115) passed Linux and Windows CI, including Linux GUI and isolated MPRIS tests, plus Windows portable and installed executable smoke tests. Local validation also exercised multiple audio formats, a 100-job queue, a five-minute conversion, output collision handling and compact/normal GUI layouts. Audio devices and display behavior can vary on individual computers.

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

Made in Hungary · Free Edition · 4.1.0

</div>
