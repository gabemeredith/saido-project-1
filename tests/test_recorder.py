"""Server round trip: upload a WAV, see it in status, re-upload keeps the old take."""
import io
import json
import struct
import sys
import threading
import urllib.error
import urllib.request
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "recorder"))
import server  # noqa: E402


def make_wav(rate=24_000, secs=1.0, amp=0.5):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        n = int(rate * secs)
        w.writeframes(struct.pack(f"<{n}h", *([int(amp * 32767)] * n)))
    return buf.getvalue()


@pytest.fixture
def base(tmp_path):
    srv = server.make_server(port=0, recordings=tmp_path)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", tmp_path
    srv.shutdown()


def post(url, body):
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "audio/wav"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def get(url):
    with urllib.request.urlopen(url) as r:
        return json.load(r)


def test_sentences_served(base):
    url, _ = base
    s = get(url + "/api/sentences")
    assert len(s) >= 100 and s[0]["id"] == "s001"


def test_upload_status_and_replace(base):
    url, rec = base
    code, j = post(url + "/api/take?speaker=t&sid=s001&cond=unsure", make_wav())
    assert code == 200 and j["seconds"] == 1.0
    assert get(url + "/api/status?speaker=t")["done"] == ["s001_unsure"]
    code, j = post(url + "/api/take?speaker=t&sid=s001&cond=unsure", make_wav(secs=2))
    assert j["replaced"] is True
    assert len(list((rec / "t" / "_replaced").glob("*.wav"))) == 1


@pytest.mark.parametrize("qs,body", [
    ("speaker=Bad Name&sid=s001&cond=unsure", make_wav()),
    ("speaker=t&sid=nope&cond=unsure", make_wav()),
    ("speaker=t&sid=s001&cond=meh", make_wav()),
    ("speaker=t&sid=s001&cond=unsure", make_wav(rate=48_000)),
    ("speaker=t&sid=s001&cond=unsure", b"x" * 100),
])
def test_rejects_bad_input(base, qs, body):
    url, _ = base
    code, _ = post(url + "/api/take?" + qs.replace(" ", "%20"), body)
    assert code == 400


def test_sentences_have_no_hedges():
    """Hedge words would let a text-only model cheat. Keep the text neutral."""
    banned = {"maybe", "probably", "think", "guess", "uh", "um", "perhaps", "might"}
    for s in server.load_sentences():
        words = set(s["text"].lower().split())
        assert not words & banned, s
        assert not any(c in s["text"] for c in "?!.,"), s
