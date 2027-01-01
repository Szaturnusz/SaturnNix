<div align="center">

<img src="app_icon.png" alt="SaturnNix Audio Studio logo" width="120">

# SaturnNix Audio Studio

**Convert. Organize. Listen.**

Modern desktop audio conversion and playback suite.

![Version](https://img.shields.io/badge/version-4.1.0-blue)
![Edition](https://img.shields.io/badge/edition-Free-2563eb)
![Linux](https://img.shields.io/badge/platform-Linux-FCC624?logo=linux&logoColor=black)
![Windows](https://img.shields.io/badge/Windows-build%20support-0078D4?logo=windows)
![FFmpeg](https://img.shields.io/badge/FFmpeg-audio-009639?logo=ffmpeg)
![VLC](https://img.shields.io/badge/VLC-playback-FF8800?logo=vlcmediaplayer)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Languages](https://img.shields.io/badge/languages-14-5865F2)

[Screenshots](#screenshots) · [Features](#features) · [Installation](#installation) · [Languages](#supported-languages) · [Releases](https://github.com/Szaturnusz/SaturnNix/releases) · [Report an issue](https://github.com/Szaturnusz/SaturnNix/issues)

</div>

## About

SaturnNix Audio Studio is the next generation of YTDownMp3, developed by **Szaturnusz** in Hungary. It combines audio conversion, online audio downloading, a searchable media library and a modern vinyl-inspired music player in a single desktop application.

The Free Edition focuses on everyday audio workflows, a consistent interface and configurable resource usage.

## Screenshots

Real application screenshots from pre-release builds of the 4.0 series. The final interface may differ slightly.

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

1. Download the package from [GitHub Releases](https://github.com/Szaturnusz/SaturnNix/releases), once published, or extract it from the supplied source archive.
2. Open a terminal in the directory containing the DEB file.
3. Install and launch:

```bash
sudo apt install ./saturnix-audio_4.1.0_all.deb
saturnix-audio
```

If installing from the extracted source directory, use `./dist/saturnix-audio_4.1.0_all.deb` instead. The application is also available from the desktop application menu.

Internet access is required on first launch to install Python dependencies into a user-owned virtual environment. Run the application as a regular user, not as root. The package replaces the legacy `ytdownmp3` package while retaining its user configuration directory.

### Linux — run from source

```bash
git clone https://github.com/Szaturnusz/SaturnNix.git
cd YTDownMp3
bash install-linux.sh
bash run.sh
```

Run these commands from the directory containing `main.py` and the installation scripts. If the repository contains an enclosing `Saturnix-Audio-Studio` directory, enter it first.

### Build a Linux DEB package

```bash
bash build_linux.sh
sudo apt install ./dist/saturnix-audio_4.1.0_all.deb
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

**4.1.0 — Free Edition**

- Expanded multilingual interface coverage.
- Translated additional settings, privacy and diagnostic descriptions.
- Retained the redesigned converter, vinyl player, Mini Player and equalizer.
- Linux DEB packaging with stable version numbering.

See [GitHub Releases](https://github.com/Szaturnusz/SaturnNix/releases) for published builds and future updates.

## Feedback and support

Report bugs or request features through [GitHub Issues](https://github.com/Szaturnusz/SaturnNix/issues). Include the application version, operating system, affected audio format, reproduction steps and relevant error messages. Remove private information from logs before sharing.

## License

Free Edition describes the product edition, not an open-source license. Refer to the repository's license terms, if provided. Third-party components remain subject to their respective licenses.

---

<div align="center">

**SaturnNix Audio Studio — Developed by Szaturnusz**

Made in Hungary · Free Edition · 4.1.0

</div>

## Fejlesztői indítás Linuxon
A projektmappában a `./run.sh` a projekt saját virtuális környezetét használja, vagy a már telepített SaturnNix meglévő Python-környezetét. A telepített alkalmazást nem írja felül.


## 4.0.6 – Core improvements
- Check supported links before queuing. Single track by default; enable the explicit playlist option for up to 50 entries.
- Local conversion reports measured FFmpeg progress when duration is known, followed by metadata and final saving. Unknown duration never fabricates a percentage.
- Remember volume, shuffle and repeat across clean restarts. Shuffle excludes the currently playing track if alternatives exist; player and mini-player share the same controls.
- No new web platforms, external services or playback modules.

## 4.0.7 – Reliability and quality
- Temporary network failures: bounded retry, never alternate sources or authorization bypass.
- Per-job bitrate/sample-rate options, with Auto preserving prior encoder defaults. Lossless formats disable bitrate, and each format exposes conservative bitrate/rate choices compatible with mono and stereo sources.
- Atomic local job queue; pending and interrupted work is restored paused on restart. Resume explicitly; interrupted tasks start from the beginning and existing files remain protected from overwrite. The pause button stops the next job, not the current one.
- Last played position is saved periodically and on exit. When that same track is played after restart it resumes from the saved position. Existing restore-session setting still determines whether the track is selected on launch.
- Bounded thumbnail metadata cache (512 entries), debounced library search, hidden player animations and spectrum timers slow down; background waveform decoding uses one FFmpeg thread.

## 4.0.8 – Usability and desktop support
- Failed jobs are preserved locally with a categorized, sanitized error. Retry or remove individual failed jobs from the queue; retry never overwrites existing output.
- File-size estimation uses local decoded media duration, codec and requested bitrate/rate; FLAC and automatic OGG yield no invented estimate. Conversion ETA uses measured progress. Size of saved output is shown afterward.
- Linux desktop media controls use the local MPRIS 2 session bus (title, state, volume, seek, next/previous). No network service. Keyboard shortcuts work in focused windows on Linux and Windows: Ctrl+Space play/pause, Ctrl+Left/Right previous/next, Ctrl+Up/Down volume, Ctrl+M mute, Ctrl+Shift+Left/Right seek, Ctrl+Shift+S stop.
- Optional daily check of official GitHub releases, enabled by default; no automatic download or installation. Disable in Settings.
- Linux DEB and Windows build workflow: on Windows with Python, FFmpeg/FFprobe, VLC and Inno Setup 6 installed, run build_windows.bat for the portable and per-user installer. Use --portable for portable only. The Windows application requires FFmpeg/FFprobe on PATH and VLC installed separately. No third-party binaries are embedded.

## 4.0.9 – Queue, audio output and playback polish
- Stable job IDs and per-job state/progress; remove a single pending job or cancel the exact active job without affecting another task. Existing queue files migrate automatically.
- WAV output now offers 16-, 24- or 32-bit integer PCM. All formats offer automatic, mono or stereo channel selection. Estimates reflect the chosen depth/channels.
- Local next-track media is prepared near the end of playback; audio starts before updating artwork. The playback transition/timeline is checked at 100 ms while playing rather than 500 ms, with a smoothed clock. LibVLC 3 does not guarantee sample-accurate truly gapless playback; this is a reduced-latency transition, not a crossfade or a change to the playback engine.
- Startup dependency checks are local and optional MPRIS is reported separately. Click the dependency status for diagnostics and OS-appropriate repair guidance; nothing is installed automatically.

## 4.1.0 – Stability release
- Adaptive compact layout: three format columns on narrow screens, responsive player artwork and timeline, minimum visible nested track-list area, scrollable outer player workspace on short windows, settings tabs above the form.
- Safe shutdown cancels Tk timers before destroying widgets and releases the journal lock; no production settings or media are changed by tests.
- Canonical GitHub repository: Szaturnusz/SaturnNix. Release checks no longer rely on the old redirecting URL.
- Release verification includes local multi-format encoding, queue persistence/pressure, collision safety, MPRIS, native silent VLC, actual small/normal desktop GUI, and extracted DEB runtime.
- Windows: independent build workflow compiles a portable application and per-user Inno Setup installer, then smoke-tests the installed executable.
