"""Registers the helper with Firefox and packs the extension.

Called by install.sh and install.ps1 with the Python of the virtual environment.
"""
import json
import shlex
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "video_summary"


def write_launcher():
    if sys.platform == "win32":
        launcher = ROOT / "run-host.bat"
        # %~dp0 is the folder of the .bat, so its own text stays plain ASCII.
        launcher.write_text('@echo off\n"%~dp0.venv\\Scripts\\python.exe" "%~dp0host.py" %*\n')
    else:
        launcher = ROOT / "run-host"
        python = shlex.quote(str(ROOT / ".venv/bin/python"))
        launcher.write_text(f'#!/bin/sh\nexec {python} {shlex.quote(str(ROOT / "host.py"))} "$@"\n')
        launcher.chmod(0o755)
    return launcher


def register(launcher):
    if sys.platform == "win32":
        folder = ROOT
    elif sys.platform == "darwin":
        folder = Path.home() / "Library/Application Support/Mozilla/NativeMessagingHosts"
    else:
        folder = Path.home() / ".mozilla/native-messaging-hosts"
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / f"{NAME}.json"
    manifest.write_text(json.dumps({
        "name": NAME,
        "description": "Subtitles and summaries for the Video Summary extension",
        "path": str(launcher),
        "type": "stdio",
        "allowed_extensions": ["video-summary@pitkanentuukka.github.io"],
    }, indent=2) + "\n")
    if sys.platform == "win32":
        import winreg
        key = rf"Software\Mozilla\NativeMessagingHosts\{NAME}"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, str(manifest))


def pack():
    xpi = ROOT / "video-summary.xpi"
    with zipfile.ZipFile(xpi, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((ROOT / "extension").iterdir()):
            z.write(f, f.name)
    return xpi


if __name__ == "__main__":
    register(write_launcher())
    print(f"Helper registered. Extension packed: {pack()}")
