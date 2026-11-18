"""Tiny local server for recording confident vs. unsure sentence pairs.

Zero dependencies (Python stdlib only). Run:

    python3 recorder/server.py            # then open http://localhost:8765

The browser does all the audio work (capture, trim, resample to 24 kHz mono,
encode 16-bit WAV). This server only validates and saves the files to

    data/recordings/<speaker>/<sentence_id>_<confident|unsure>.wav

Re-recording a take never deletes the old one: it is moved to
data/recordings/<speaker>/_replaced/ with a timestamp.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import time
import wave
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).resolve().parent / "static"
SENTENCES = ROOT / "data" / "sentences.txt"
RECORDINGS = ROOT / "data" / "recordings"

CONDITIONS = ("confident", "unsure")
SPEAKER_RE = re.compile(r"^[a-z0-9_-]{1,32}$")
MAX_BYTES = 20 * 1024 * 1024
EXPECTED_RATE = 24_000


def load_sentences(path: Path = SENTENCES) -> list[dict]:
    """Parse `id<TAB>text` lines. Blank lines and lines starting with # are ignored."""
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        sid, text = line.split("\t", 1)
        out.append({"id": sid.strip(), "text": text.strip()})
    return out


def wav_info(path: Path) -> dict:
    with wave.open(str(path), "rb") as w:
        return {
            "rate": w.getframerate(),
            "channels": w.getnchannels(),
            "sampwidth": w.getsampwidth(),
            "seconds": round(w.getnframes() / w.getframerate(), 3),
        }


class Handler(SimpleHTTPRequestHandler):
    sentences: list[dict] = []
    recordings: Path = RECORDINGS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    # ---------- helpers ----------
    def _json(self, obj, status=HTTPStatus.OK):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _err(self, msg, status=HTTPStatus.BAD_REQUEST):
        self._json({"error": msg}, status)

    def _params(self):
        q = parse_qs(urlparse(self.path).query)
        return {k: v[0] for k, v in q.items()}

    def _validate(self, p, need_cond=True):
        speaker, sid, cond = p.get("speaker", ""), p.get("sid", ""), p.get("cond", "")
        if not SPEAKER_RE.match(speaker):
            return None, "speaker must be 1-32 chars of a-z 0-9 _ -"
        if sid and sid not in {s["id"] for s in self.sentences}:
            return None, f"unknown sentence id {sid!r}"
        if need_cond and cond not in CONDITIONS:
            return None, f"cond must be one of {CONDITIONS}"
        return (speaker, sid, cond), None

    def log_message(self, fmt, *args):  # quieter console
        if "/api/take" in (args[0] if args else ""):
            super().log_message(fmt, *args)

    # ---------- routes ----------
    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/sentences":
            return self._json(self.sentences)
        if route == "/api/status":
            vals, err = self._validate(self._params(), need_cond=False)
            if err:
                return self._err(err)
            d = self.recordings / vals[0]
            done = sorted(f.stem for f in d.glob("*.wav")) if d.exists() else []
            return self._json({"done": done})
        if route == "/api/audio":
            vals, err = self._validate(self._params())
            if err:
                return self._err(err)
            f = self.recordings / vals[0] / f"{vals[1]}_{vals[2]}.wav"
            if not f.exists():
                return self._err("not recorded", HTTPStatus.NOT_FOUND)
            data = f.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/take":
            return self._err("not found", HTTPStatus.NOT_FOUND)
        vals, err = self._validate(self._params())
        if err:
            return self._err(err)
        speaker, sid, cond = vals
        if not sid:
            return self._err("sid required")
        n = int(self.headers.get("Content-Length", 0))
        if n <= 44 or n > MAX_BYTES:
            return self._err(f"bad body size {n}")
        body = self.rfile.read(n)
        if body[:4] != b"RIFF" or body[8:12] != b"WAVE":
            return self._err("body is not a WAV file")

        d = self.recordings / speaker
        d.mkdir(parents=True, exist_ok=True)
        final = d / f"{sid}_{cond}.wav"
        tmp = d / f".{sid}_{cond}.tmp"
        tmp.write_bytes(body)
        try:
            info = wav_info(tmp)
        except (wave.Error, EOFError) as e:
            tmp.unlink(missing_ok=True)
            return self._err(f"unreadable WAV: {e}")
        if info["rate"] != EXPECTED_RATE or info["channels"] != 1 or info["sampwidth"] != 2:
            tmp.unlink(missing_ok=True)
            return self._err(f"expected 24kHz mono 16-bit, got {info}")

        replaced = None
        if final.exists():
            bak = d / "_replaced"
            bak.mkdir(exist_ok=True)
            replaced = bak / f"{sid}_{cond}.{int(time.time())}.wav"
            shutil.move(str(final), replaced)
        tmp.replace(final)

        entry = {"t": time.time(), "speaker": speaker, "sid": sid, "cond": cond, **info}
        with (d / "log.jsonl").open("a") as f:
            f.write(json.dumps(entry) + "\n")
        return self._json({"ok": True, "file": f"{speaker}/{final.name}",
                           "replaced": bool(replaced), **info})


def make_server(host="127.0.0.1", port=8765, recordings: Path = RECORDINGS,
                sentences: Path = SENTENCES) -> ThreadingHTTPServer:
    Handler.sentences = load_sentences(sentences)
    Handler.recordings = recordings
    return ThreadingHTTPServer((host, port), Handler)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    srv = make_server(a.host, a.port)
    print(f"Recorder: {len(Handler.sentences)} sentences -> http://localhost:{a.port}")
    print(f"Saving to {RECORDINGS}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
