#!/usr/bin/env bash
# Sets up the helper for Firefox and packs the extension. Safe to run again:
# that also updates yt-dlp.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
DIR="$PWD"

case "$(uname -s)" in
  Linux|Darwin) ;;
  *) echo "On Windows, run install.ps1 in PowerShell instead." >&2; exit 1 ;;
esac

PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null || {
  echo "Python 3.10 or newer is needed. Set PYTHON=/path/to/python3 if it isn't the default." >&2
  exit 1
}

echo "Installing yt-dlp into $DIR/.venv"
[ -x .venv/bin/python ] || "$PYTHON" -m venv .venv || {
  echo "Couldn't create a virtual environment (on Debian/Ubuntu: apt install python3-venv)." >&2
  exit 1
}
.venv/bin/python -m pip install --quiet --disable-pip-version-check --upgrade yt-dlp

chmod +x host.py
.venv/bin/python register.py

if ! command -v claude >/dev/null && [ ! -f "$HOME/.config/video-summary/config.json" ]; then
  echo "Claude Code was not found: choose another model provider as described in README.md."
fi
