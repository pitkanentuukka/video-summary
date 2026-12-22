"""Checks extension -> helper -> panel in a real, headless Firefox.

Run the installer first, then:  python browser_test.py [path to firefox]
Uses a temporary profile. Needs no language model: it checks an error message and
a saved summary, which it adds to the cache and removes again.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import host

PORT = 2828
VIDEO = "arj7oStGLkU"
TITLE = "Testi: \u00e4\u00f6 \u65e5\u672c \U0001f600"
WINDOWS_FIREFOX = r"C:\Program Files\Mozilla Firefox\firefox.exe"
CLICK = "document.getElementById('video-summary_pitkanentuukka_github_io-BAP').click()"
PANEL = """const h = [...document.documentElement.children].find(e => e.shadowRoot);
           return h ? h.shadowRoot.querySelector('section').textContent : ''"""


class Marionette:
    """The few commands of Firefox's remote protocol that are needed here."""

    def __init__(self):
        for _ in range(120):
            try:
                self.socket = socket.create_connection(("127.0.0.1", PORT), timeout=60)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise SystemExit("Firefox didn't start.")
        self.stream = self.socket.makefile("rb")
        self.id = 0
        self.read()
        # Not from a script: newer versions refuse those on the built-in start page.
        print("Firefox", self.call("WebDriver:NewSession")["capabilities"]["browserVersion"])

    def read(self):
        size = b""
        while not size.endswith(b":"):
            byte = self.stream.read(1)
            if not byte:
                raise SystemExit("Firefox closed the connection.")
            size += byte
        return json.loads(self.stream.read(int(size[:-1])))

    def call(self, command, **params):
        self.id += 1
        data = json.dumps([0, self.id, command, params]).encode()
        self.socket.sendall(str(len(data)).encode() + b":" + data)
        _, _, error, result = self.read()
        if error:
            raise SystemExit(f"{command}: {error['message']}")
        return result

    def script(self, code, context="content"):
        self.call("Marionette:SetContext", value=context)
        result = self.call("WebDriver:ExecuteScript", script=code, args=[])
        self.call("Marionette:SetContext", value="content")
        return result["value"]


def check(firefox, url, expected):
    firefox.call("WebDriver:Navigate", url=url)
    firefox.script(CLICK, "chrome")
    text = ""
    for _ in range(80):
        text = firefox.script(PANEL)
        if expected in text:
            print("ok:", ascii(expected))
            return
        time.sleep(0.25)
    raise SystemExit(f"Expected {expected!a} in the panel, got {text!a}")


def main():
    program = (sys.argv[1] if len(sys.argv) > 1 else shutil.which("firefox")
               or shutil.which("firefox-esr") or WINDOWS_FIREFOX)
    cached = host.CACHE / f"{VIDEO}.json"
    if cached.exists():
        raise SystemExit(f"Move {cached} away first; this test writes there.")
    cached.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        # Lets the test click the toolbar button: older versions want the
        # command-line flag, newer ones the environment variable.
        env = {**os.environ, "MOZ_REMOTE_ALLOW_SYSTEM_ACCESS": "1"}
        process = subprocess.Popen([program, "--headless", "--no-remote", "--profile", profile,
                                    "--marionette", "--remote-allow-system-access"],
                                   env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            cached.write_text(json.dumps({
                "id": VIDEO, "model": host.load_config()["model"], "title": TITLE,
                "channel": "c", "duration": "1:00", "summary": "**Verdict:** ok"}))
            firefox = Marionette()
            xpi = Path(__file__).resolve().parent / "video-summary.xpi"
            firefox.call("Addon:Install", path=str(xpi), temporary=True)
            check(firefox, "https://example.com/", "This doesn't look like a YouTube video.")
            check(firefox, f"https://www.youtube.com/watch?v={VIDEO}", TITLE)
            firefox.call("Marionette:Quit", flags=["eForceQuit"])
        finally:
            cached.unlink(missing_ok=True)
            try:
                process.wait(20)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
