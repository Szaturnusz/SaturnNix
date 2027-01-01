#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
pkg="$root/pkg"
mkdir -p "$pkg/DEBIAN" "$pkg/opt/saturnix-audio" "$pkg/usr/bin" "$pkg/usr/share/applications" dist
cp settings_center.py control_center.py modern_picker.py mini_player.py main.py engine.py job_queue.py diagnostics_helpers.py mpris_control.py tray_control.py panel_artwork.py panel_install.py player.py settings.py covers.py recognition.py diagnostics.py update_engine.py localization.py release_check.py track_metadata.py studio_assets.py metadata_writer.py library_tools.py visualizer.py vinyl.py app_icon.png requirements.txt "$pkg/opt/saturnix-audio/"
cp -r cinnamon-panel "$pkg/opt/saturnix-audio/"
cat > "$pkg/DEBIAN/control" <<CONTROL
Package: saturnix-audio
Version: 4.1.3
Architecture: all
Conflicts: ytdownmp3
Replaces: ytdownmp3
Maintainer: Szaturnusz
Depends: python3, python3-venv, python3-tk, ffmpeg, vlc
Description: SaturnNix Audio Studio - Professional Audio Suite
 A modern audio converter, music player and media library manager.
 .
 Features include MP3, AAC, M4A, WAV, FLAC, OGG and OPUS conversion,
 animated vinyl artwork, real-time spectrum visualization, a 10-band
 equalizer with sound profiles, and a compact mini player with background
 playback. Music recognition, metadata management, embedded artwork,
 parallel downloads, light and dark themes, and 14 interface languages
 are also supported.
 .
 Free Edition for Linux. Developed by Szaturnusz.
CONTROL
cat > "$pkg/usr/bin/saturnix-audio" <<'RUN'
#!/bin/sh
set -eu
state="${XDG_STATE_HOME:-$HOME/.local/state}/saturnix-audio"
mkdir -p "$state"
exec >>"$state/startup.log" 2>&1
trap 'python3 -c "import tkinter as t; from tkinter import messagebox; r=t.Tk(); r.withdraw(); messagebox.showerror(\"SaturnNix Audio Studio\", \"Startup failed. See ~/.local/state/saturnix-audio/startup.log\")"' EXIT
v="${XDG_DATA_HOME:-$HOME/.local/share}/ytdownmp3/venv"
if [ ! -x "$v/bin/python" ]; then python3 -m venv "$v"; fi
if ! cmp -s /opt/saturnix-audio/requirements.txt "$v/.requirements"; then
 "$v/bin/python" -m pip install -r /opt/saturnix-audio/requirements.txt
 cp /opt/saturnix-audio/requirements.txt "$v/.requirements"
fi
"$v/bin/python" /opt/saturnix-audio/main.py
trap - EXIT
RUN
chmod 755 "$pkg/usr/bin/saturnix-audio"
mkdir -p "$pkg/usr/share/icons/hicolor/256x256/apps"
cp app_icon.png "$pkg/usr/share/icons/hicolor/256x256/apps/saturnix-audio.png"
cat > "$pkg/usr/share/applications/saturnix-audio.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=SaturnNix Audio Studio
Exec=saturnix-audio
Icon=/usr/share/icons/hicolor/256x256/apps/saturnix-audio.png
StartupWMClass=SaturnNix
Terminal=false
Categories=AudioVideo;Audio;
DESKTOP
cat > "$pkg/DEBIAN/postinst" <<'POST'
#!/bin/sh
set -e
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
 gtk-update-icon-cache -f -t /usr/share/icons/hicolor || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
 update-desktop-database /usr/share/applications || true
fi
POST
chmod 755 "$pkg/DEBIAN/postinst"
dpkg-deb --root-owner-group --build "$pkg" dist/saturnix-audio_4.1.3_all.deb
