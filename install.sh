#!/usr/bin/env bash
# Sets up the helper for Firefox and packs the extension. Safe to run again:
# that also updates yt-dlp.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
DIR="$PWD"

case "$(uname -s)" in
  Linux)  HOSTS="$HOME/.mozilla/native-messaging-hosts" ;;
  Darwin) HOSTS="$HOME/Library/Application Support/Mozilla/NativeMessagingHosts" ;;
  *) echo "Only Linux and macOS are supported." >&2; exit 1 ;;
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
mkdir -p "$HOSTS"
.venv/bin/python - "$DIR" "$HOSTS/video_summary.json" <<'PY'
import json, pathlib, shlex, sys, zipfile
root = pathlib.Path(sys.argv[1])
launcher = root / "run-host"
launcher.write_text(f'#!/bin/sh\nexec {shlex.quote(str(root / ".venv/bin/python"))} '
                    f'{shlex.quote(str(root / "host.py"))} "$@"\n')
launcher.chmod(0o755)
pathlib.Path(sys.argv[2]).write_text(json.dumps({
    "name": "video_summary",
    "description": "Subtitles and summaries for the Video Summary extension",
    "path": str(launcher),
    "type": "stdio",
    "allowed_extensions": ["video-summary@local"],
}, indent=2) + "\n")
with zipfile.ZipFile(root / "video-summary.xpi", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted((root / "extension").iterdir()):
        z.write(f, f.name)
PY

echo "Helper registered. Extension packed: $DIR/video-summary.xpi"
if ! command -v claude >/dev/null && [ ! -f "$HOME/.config/video-summary/config.json" ]; then
  echo "Claude Code was not found: choose another model provider as described in README.md."
fi
