"""Checks tools/sound_bank.py on made-up recordings with known answers."""
import hashlib
import http.server
import io
import json
import os
import struct
import sys
import tempfile
import threading
import wave
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import sound_bank as bank

rate = 44100
rng = np.random.default_rng(4)
t = np.arange(rate * 6) / rate


def level(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)


# A loop has no step at its seam: the jump there is no larger than elsewhere.
noise = bank.band(rng.normal(0, 0.1, len(t)), rate, 100, 4000)
(x, _, _), = bank.cut(noise, rate, {"from": "n", "loop": 1.0})
assert abs(len(x) - 5 * rate) < 2
assert abs(x[0] - x[-1]) < np.abs(np.diff(x)).max() * 1.01
halves = [level(p) for p in np.array_split(x, 10)]
assert max(halves) - min(halves) < 1.5, "the crossfade keeps the level"
assert abs(bank.loudness(x, rate, True) - bank.LOUDNESS) < 0.1

# Quiet and loud recordings come out equally loud.
outs = [next(iter(bank.cut(noise * g, rate, {"from": "n"})))[0] for g in (0.02, 1.0)]
assert abs(level(outs[0]) - level(outs[1])) < 0.1

# A walk becomes single steps, each starting just before it lands.
walk = rng.normal(0, 0.0005, len(t))
for i, s in enumerate(np.arange(0.4, 5.4, 0.55)):
    n = int(s * rate)
    walk[n:n + 2000] += rng.normal(0, 0.2, 2000) * np.exp(-np.arange(2000) / 400) * (1 + 0.1 * (i % 3))
steps = list(bank.cut(walk, rate, {"from": "w", "hits": 6, "gap": 0.35, "length": 0.3}))
assert len(steps) == 6
for x, _, peak in steps:
    assert 0.0 < peak < 0.08, peak
    assert abs(x[0]) < 1e-3 and abs(x[-1]) < 1e-3
try:
    list(bank.cut(walk, rate, {"from": "w", "hits": 40, "gap": 0.35, "length": 0.3}))
    raise AssertionError("accepted more steps than there are")
except SystemExit:
    pass

try:
    list(bank.cut(walk, rate, {"from": "w", "hits": 6, "gap": 0.005, "length": 0.3}))
    raise AssertionError("accepted a gap shorter than it can see")
except SystemExit:
    pass

# Cleaning takes steady hiss down and leaves the event.
hiss = rng.normal(0, 0.01, len(t))
event = np.zeros(len(t))
event[2 * rate:2 * rate + 8000] = 0.3 * np.sin(2 * np.pi * 900 * t[:8000])
out = bank.clean(hiss + event, rate, 20)
assert level(out[4 * rate:5 * rate]) < level(hiss) - 14
assert abs(level(out[2 * rate + 1500:2 * rate + 6500]) - level(event[2 * rate + 1500:2 * rate + 6500])) < 0.5

# The whole way through Godot, twice, with the same bytes. A changed
# recording and a source nobody uses are both refused.
with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    with wave.open(str(work / "a.wav"), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes((np.clip(walk, -1, 1) * 32767).astype("<i2").tobytes())
    source = {"title": "Walk", "by": "Test", "license": "CC0-1.0", "page": "none"}
    recipe = {"name": "s", "sources": {"a": source}, "clips": {
        "hum": {"from": "a", "loop": 1, "wide": True},
        "step": [{"from": "a", "hits": 3, "gap": 0.35, "length": 0.3}]}}
    results = []
    for i in range(2):
        (work / "r.json").write_text(json.dumps(recipe))
        bank.main(work / "r.json", work, work / f"out{i}")
        results.append([(work / f"out{i}" / f).read_bytes() for f in ("s.bin", "s.json")])
    assert results[0] == results[1]
    index = json.loads(results[0][1])
    assert index["recipe"] == hashlib.sha256((work / "r.json").read_bytes()).hexdigest()
    assert index["credits"]["a"]["by"] == "Test" and len(index["clips"]["step"]) == 3
    assert index["clips"]["hum"][0]["stereo"] and index["clips"]["hum"][0]["loop"]
    for change in ({"a": {**source, "sha256": "0"}}, {"a": source, "b": source}):
        (work / "r.json").write_text(json.dumps({**recipe, "sources": change}))
        try:
            bank.main(work / "r.json", work, work / "bad")
            raise AssertionError("accepted a wrong recipe")
        except SystemExit:
            pass

# A float recording, from inside an archive on a server, of which only a part is sent.
class Server(http.server.BaseHTTPRequestHandler):
    sent = 0

    def do_GET(self):
        a, b = (int(v) for v in self.headers["Range"][6:].split("-"))
        part = archive[a:b + 1]
        Server.sent += len(part)
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {a}-{a + len(part) - 1}/{len(archive)}")
        self.send_header("Content-Length", str(len(part)))
        self.end_headers()
        self.wfile.write(part)

    def log_message(self, *_):
        pass


wide = np.stack([walk, walk * 0.5], 1).astype("<f4").tobytes()
sound = (b"RIFF" + struct.pack("<I", 48 + len(wide)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 2, rate, rate * 8, 8, 32)
         + b"LIST" + struct.pack("<I", 3) + b"odd\0" + b"data" + struct.pack("<I", len(wide)) + wide)
packed = io.BytesIO()
with zipfile.ZipFile(packed, "w") as z:
    z.writestr("before.bin", rng.bytes(6_000_000))
    z.writestr("in/shot.wav", sound)
archive = packed.getvalue()
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
threading.Thread(target=server.serve_forever, daemon=True).start()
with tempfile.TemporaryDirectory() as work:
    path = bank.fetch("shot", {"url": f"http://127.0.0.1:{server.server_port}/a.zip", "member": "in/shot.wav",
                               "sha256": hashlib.sha256(sound).hexdigest()}, Path(work))
    x, found = bank.read(path)
assert found == rate and len(x) == len(walk) and np.allclose(x, walk * 0.75, atol=1e-6)
assert Server.sent < len(archive) * 0.6, "fetched the whole archive"
server.shutdown()
print("PASS sound bank")
