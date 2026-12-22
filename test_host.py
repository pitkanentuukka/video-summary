"""Run with: python3 -m unittest"""
import json
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import host

ID = "arj7oStGLkU"


class VideoId(unittest.TestCase):
    def test_accepts_youtube_links(self):
        for url in (f"https://www.youtube.com/watch?v={ID}",
                    f"https://www.youtube.com/watch?list=PL1&v={ID}&t=5s",
                    f"https://m.youtube.com/shorts/{ID}?feature=share",
                    f"https://youtu.be/{ID}?si=x"):
            self.assertEqual(host.video_id(url), ID, url)

    def test_rejects_everything_else(self):
        for url in ("https://example.com/", "https://www.youtube.com/@TED",
                    f"https://evil.example/https://youtu.be/{ID}",
                    f"https://youtu.be/{ID}extra", "--exec=x"):
            with self.assertRaises(host.UserError, msg=url):
                host.video_id(url)


class Tracks(unittest.TestCase):
    def pick(self, manual, auto, language="fi-FI"):
        return host.pick_track({"subtitles": dict.fromkeys(manual), "duration": 1,
                                "automatic_captions": dict.fromkeys(auto),
                                "language": language})

    def test_order(self):
        self.assertEqual(self.pick(["en", "fi"], ["fi-orig"]), "fi")
        self.assertEqual(self.pick(["en"], ["en", "fi", "fi-orig"]), "fi-orig")
        self.assertEqual(self.pick(["sv", "en"], [], None), "en")

    def test_none(self):
        with self.assertRaises(host.UserError):
            self.pick(["live_chat"], [])

    def test_unavailable_explains_why(self):
        cases = [({"live_status": "is_upcoming"}, "", "hasn't been published"),
                 ({"live_status": "is_live", "duration": 5}, "", "Live streams"),
                 ({}, "WARNING: Your yt-dlp version is older than 90 days\n"
                      "WARNING: [youtube] Sign in to confirm you're not a bot\n"
                      "WARNING: Requested format is not available\n",
                  "not a bot"),
                 ({}, "", "private, removed")]
        for info, stderr, expected in cases:
            with self.assertRaisesRegex(host.UserError, expected):
                host.pick_track(info, stderr)


class Text(unittest.TestCase):
    def test_transcript(self):
        def ev(ms, text):
            return {"tStartMs": ms, "segs": [{"utf8": text}]}
        events = [ev(0, "one"), ev(900, "\n"), ev(10000, "two"), ev(3661000, "three"), {}]
        self.assertEqual(host.parse_json3({"events": events}),
                         "[0:00] one two\n[1:01:01] three")

    def test_language_rule(self):
        self.assertEqual(host.language_rule(["English"]), "Write in English.")
        self.assertIn("Finnish or English, otherwise in Finnish",
                      host.language_rule(["Finnish", "English"]))


class NativeMessaging(unittest.TestCase):
    def test_round_trip(self):
        data = json.dumps({"url": "https://example.com/\n\u00e4"}).encode()
        p = subprocess.run([sys.executable, host.__file__], timeout=20, capture_output=True,
                           input=struct.pack("=I", len(data)) + data)
        size, = struct.unpack("=I", p.stdout[:4])
        self.assertEqual(len(p.stdout), size + 4)
        self.assertIn("doesn't look like", json.loads(p.stdout[4:])["error"])


class FakeServer(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        self.server.seen = (self.path, {k.lower(): v for k, v in self.headers.items()}, body)
        status, reply = self.server.reply
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())

    def log_message(self, *args):
        pass


class Providers(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), FakeServer)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr, host, "CONFIG", host.CONFIG)
        host.CONFIG = Path(tmp.name, "config.json")

    def config(self, **values):
        host.CONFIG.write_text(json.dumps(values))
        return host.load_config()

    def ask(self, reply, status=200, transcript="words", **values):
        self.server.reply = (status, reply)
        url = f"http://127.0.0.1:{self.server.server_port}/v1/"
        return host.summarise(self.config(base_url=url, **values), {"title": "T"}, transcript)

    def chat(self, text, tokens=1000):
        return {"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": tokens}}

    def test_openai_style(self):
        answer = self.ask(self.chat("<think>hm</think>\n\nSummary"),
                          provider="openrouter", model="a/b", api_key="k")
        self.assertEqual(answer, "Summary")
        path, headers, body = self.server.seen
        self.assertEqual((path, body["model"]), ("/v1/chat/completions", "a/b"))
        self.assertEqual(headers["authorization"], "Bearer k")
        self.assertEqual([m["role"] for m in body["messages"]], ["system", "user"])

    def test_local_needs_no_key(self):
        self.ask(self.chat("ok"), provider="custom", model="fast")
        self.assertNotIn("authorization", self.server.seen[1])

    def test_anthropic(self):
        reply = {"content": [{"type": "thinking", "thinking": "x"}, {"type": "text", "text": "ok"}]}
        self.assertEqual(self.ask(reply, provider="anthropic", api_key="k"), "ok")
        path, headers, body = self.server.seen
        self.assertEqual((path, body["model"]), ("/v1/messages", host.CLAUDE_MODEL))
        self.assertEqual(headers["x-api-key"], "k")

    def test_errors_are_explained(self):
        cases = [({"error": {"message": "no credit"}}, 402, "words", "402: no credit"),
                 ({"error": {"message": "upstream"}}, 200, "words", "upstream"),
                 (self.chat("ok", 2048), 200, "word " * 20000, "too long"),
                 (self.chat(""), 200, "words", "empty"),
                 ({}, 200, "words", "unexpected format")]
        for reply, status, transcript, expected in cases:
            with self.assertRaisesRegex(host.UserError, expected):
                self.ask(reply, status, transcript, provider="ollama", model="m")

    def test_config(self):
        self.assertEqual(host.load_config()["model"], host.CLAUDE_MODEL)
        self.assertEqual(self.config(provider="ollama", model="m")["base_url"],
                         "http://localhost:11434/v1")
        for bad in ({"provider": "nope"}, {"provider": "openrouter"},
                    {"provider": "custom", "model": "m"}, {"languages": []}):
            with self.assertRaises(host.UserError, msg=bad):
                self.config(**bad)


if __name__ == "__main__":
    unittest.main()
