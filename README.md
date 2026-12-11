<div align="center">

<img src="app_icon.png" alt="SaturnNix Audio Studio logo" width="120">

# SaturnNix Audio Studio

**Convert. Organize. Listen.**

Modern desktop audio conversion and playback suite.

![Version](https://img.shields.io/badge/version-4.0.3-blue)
![Edition](https://img.shields.io/badge/edition-Free-2563eb)
![Linux](https://img.shields.io/badge/platform-Linux-FCC624?logo=linux&logoColor=black)
![Windows](https://img.shields.io/badge/Windows-build%20support-0078D4?logo=windows)
![FFmpeg](https://img.shields.io/badge/FFmpeg-audio-009639?logo=ffmpeg)
![VLC](https://img.shields.io/badge/VLC-playback-FF8800?logo=vlcmediaplayer)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Languages](https://img.shields.io/badge/languages-14-5865F2)

[Screenshots](#screenshots) · [Features](#features) · [Installation](#installation) · [Languages](#supported-languages) · [Releases](https://github.com/Szaturnusz/YTDownMp3/releases) · [Report an issue](https://github.com/Szaturnusz/YTDownMp3/issues)

</div>

## About

SaturnNix Audio Studio is the next generation of YTDownMp3, developed by **Szaturnusz** in Hungary. It combines audio conversion, online audio downloading, a searchable media library and a modern vinyl-inspired music player in a single desktop application.

The Free Edition focuses on everyday audio workflows, a consistent interface and configurable resource usage.

## Screenshots

Real application screenshots from versions 4.0.2 and 4.0.3, captured on Linux Mint.

### Audio Converter

![Audio Converter](docs/screenshots/converter.webp)

### Vinyl Music Studio

![Vinyl Music Studio](docs/screenshots/library.webp)

### Mini Player

![Mini Player](docs/screenshots/mini-player.webp)

### 10-band Equalizer

![10-band Equalizer](docs/screenshots/equalizer.webp)

### Settings Center

![Settings Center](docs/screenshots/settings.webp)

### System Diagnostics

![System Diagnostics](docs/screenshots/diagnostics.webp)

## Features

### Audio converter

- Convert local audio files or download supported online audio using yt-dlp.
- Seven output formats, with separate AAC and M4A options.
- Optional volume normalization and silence trimming at the beginning and end of recordings.
- Optional SponsorBlock segment removal and online music recognition.
- Metadata and embedded artwork handling, where supported.
- Processing queue, progress information, cancellation and configurable output directory.
- Configurable FFmpeg threads and download fragments.
- Existing output files are not silently overwritten.

### Media library and player

- Search by title, artist or album.
- Display embedded artwork and track information.
- Animated vinyl record with album artwork.
- Audio-driven spectrum visualization.
- Playback controls, seeking, volume, repeat and shuffle.
- Scrollable track list and a dedicated playback area.

### Mini Player

- Compact vinyl-inspired playback interface.
- Continue playback after closing the main window, when selected.
- Minimize using the desktop window controls.
- Reopen the main window without starting a separate playback session.

### Equalizer

- Ten-band playback equalizer.
- Flat, Bass, Rock, Electronic and Vocal presets.
- Adjustable preamplification and automatic headroom compensation.
- Playback-only processing: original audio files remain unchanged.

### Settings and diagnostics

- Light, dark and system appearance modes.
- Modern file and folder selection.
- General settings, privacy information and About section.
- CPU and memory monitoring; temperature information where sensors are available.
- Dependency and version information.
- Manual yt-dlp update and GitHub release checking.

## Supported audio formats

| Format | Extension | Description |
| --- | --- | --- |
| MP3 | `.mp3` | Widely compatible lossy audio |
| AAC | `.aac` | AAC audio in an ADTS stream |
| M4A | `.m4a` | AAC audio in an MPEG-4 container |
| OGG | `.ogg` | Vorbis audio |
| OPUS | `.opus` | Efficient Opus audio |
| FLAC | `.flac` | Lossless compressed audio |
| WAV | `.wav` | Uncompressed PCM audio |

Artwork and metadata compatibility depends on the format and the external player. In particular, raw AAC and WAV tags may not be recognized by every application. Converting lossy audio to FLAC or WAV does not restore lost audio quality.

## Installation

### Linux — Debian package (recommended)

Designed for Linux Mint and compatible Debian/Ubuntu-based desktop systems.

1. Download the package from [GitHub Releases](https://github.com/Szaturnusz/YTDownMp3/releases), once published, or extract it from the supplied source archive.
2. Open a terminal in the directory containing the DEB file.
3. Install and launch:

```bash
sudo apt install ./saturnix-audio_4.0.3_all.deb
saturnix-audio
```

If installing from the extracted source directory, use `./dist/saturnix-audio_4.0.3_all.deb` instead. The application is also available from the desktop application menu.

Internet access is required on first launch to install Python dependencies into a user-owned virtual environment. Run the application as a regular user, not as root. The package replaces the legacy `ytdownmp3` package while retaining its user configuration directory.

### Linux — run from source

```bash
git clone https://github.com/Szaturnusz/YTDownMp3.git
cd YTDownMp3
bash install-linux.sh
bash run.sh
```

Run these commands from the directory containing `main.py` and the installation scripts. If the repository contains an enclosing `Saturnix-Audio-Studio` directory, enter it first.

### Build a Linux DEB package

```bash
bash build_linux.sh
sudo apt install ./dist/saturnix-audio_4.0.3_all.deb
```

### Windows — source and portable build

Windows build scripts are included. Install Python, FFmpeg (available on PATH) and VLC with matching Python architecture. Run `run.bat` to start from source or `build_windows.bat` to create a portable PyInstaller build in `dist/SaturnNix/`.

Windows runtime compatibility has not been fully validated for this release. The Linux DEB is the primary distribution package.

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

Version 4.0.2 expands translations for settings, privacy, diagnostics and converter descriptions. Some untranslated strings and third-party messages may still appear in English or Hungarian. Version 4.0.3 adds native settings header descriptions in all 14 languages and initializes localized widgets explicitly. Translation feedback is welcome.

## Technology

| Component | Technology |
| --- | --- |
| Application | Python |
| Desktop interface | CustomTkinter / Tkinter |
| Audio conversion | FFmpeg / FFprobe |
| Online downloads | yt-dlp |
| Playback | VLC / python-vlc |
| Metadata | Mutagen |
| Music recognition | ShazamIO |
| Artwork | Pillow |
| Spectrum processing | NumPy |
| System monitoring | psutil |
| Packaging | DEB / PyInstaller |

## Development and testing

The source is modular: `main.py` contains the main interface, `engine.py` handles conversion and downloading, `player.py` handles playback, `mini_player.py` provides the compact player, `visualizer.py` handles spectrum processing and `localization.py` contains translations.

After installing the dependencies, run the automated test suite:

```bash
.venv/bin/python -m unittest discover -v
```

Desktop rendering, audio device behavior, online services and every language still require runtime validation on target systems.

## Privacy and responsible use

Local conversion and playback can operate without online recognition. Optional online recognition sends audio data to an external service. Downloads, online artwork, SponsorBlock and update checks may contact external services. Use these features only when appropriate.

Download or convert content only when you have the necessary rights or permission, and comply with applicable laws and service terms. SaturnNix Audio Studio does not grant rights to third-party content.

## Release information

**4.0.3 — Free Edition**

- Expanded multilingual interface coverage.
- Translated additional settings, privacy and diagnostic descriptions.
- Retained the redesigned converter, vinyl player, Mini Player and equalizer.
- Linux DEB packaging with stable version numbering.

See [GitHub Releases](https://github.com/Szaturnusz/YTDownMp3/releases) for published builds and future updates.

## Feedback and support

Report bugs or request features through [GitHub Issues](https://github.com/Szaturnusz/YTDownMp3/issues). Include the application version, operating system, affected audio format, reproduction steps and relevant error messages. Remove private information from logs before sharing.

## License

Free Edition describes the product edition, not an open-source license. Refer to the repository's license terms, if provided. Third-party components remain subject to their respective licenses.

---

<div align="center">

**SaturnNix Audio Studio — Developed by Szaturnusz**

Made in Hungary · Free Edition · 4.0.3

</div>
