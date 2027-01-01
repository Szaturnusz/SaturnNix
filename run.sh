#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -x .venv/bin/python ]]; then
    exec .venv/bin/python main.py
fi
shared="${XDG_DATA_HOME:-$HOME/.local/share}/ytdownmp3/venv/bin/python"
if [[ -x "$shared" ]]; then
    exec "$shared" main.py
fi
printf '%s\n' 'A Python-környezet hiányzik. Lásd README.md (forrásból futtatás).' >&2
exit 1
