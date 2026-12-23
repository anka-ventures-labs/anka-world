"""One packed sound bank from field recordings, described by a recipe.

Reads recordings, cuts them, takes out rumble and hiss, makes seamless loops,
splits a walk into single steps, brings everything to one loudness and hands
the result to Godot for compression. audio/bank.gd plays the bank.

Usage: python3 tools/sound_bank.py RECIPE.json SOURCES OUT_DIR
Set GODOT to the Godot executable. Needs numpy. Writes OUT_DIR/NAME.bin and
NAME.json, which holds the SHA-256 of the recipe it came from as "recipe", so
a build can tell when a bank is out of date. The same recordings and recipe give the same bytes with the same
Godot. A recording missing from SOURCES is downloaded when the recipe has an
address for it, and must match its recorded SHA-256. When the address is a .zip, "member" names the
recording inside, and only that part of the archive is fetched.

RECIPE.json:
  {"name": "sounds",
   "sources": {"317658": {"url": "https://...wav", "sha256": "...",
      "title": "...", "by": "...", "license": "CC0-1.0", "page": "https://..."}},
   "clips": {
     "surf": {"from": "317658", "at": [2, 22], "loop": 1.5, "wide": true},
     "wave": [{"from": "425074", "at": [0.4, 6]}, {"from": "...", "at": []}],
     "step_sand": {"from": "74924", "hits": 8, "gap": 0.35, "length": 0.45}}}

Every clip may set
  at      [start, end] in seconds. The whole recording by default
  low     high-pass corner in Hz, 30 by default
  high    low-pass corner in Hz
  clean   decibels of steady background hiss to take out, measured from the
          quietest moments of the same recording
  loop    seconds of crossfade for a seamless loop
  wide    a loop in stereo. The right ear hears the loop half a turn later,
          so the two sides never match and the sound has no single place
  hits    split into this many single events, at least `gap` apart and
          `length` long, keeping those nearest the usual loudness
  fade    [in, out] in seconds for a clip that does not loop
  rate    samples per second, 44100 by default
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import wave
import zipfile
from pathlib import Path

import numpy as np

LOUDNESS = -20.0  # K-weighted, over a loop or a one-shot's loudest 0.4 s
PEAK = 0.97


def read(path):
    raw = Path(path).read_bytes()
    at = 12
    while raw[:4] == b"RIFF" and at + 8 <= len(raw):  # 32-bit float, which Python's own reader refuses
        size = int.from_bytes(raw[at + 4:at + 8], "little")
        if raw[at:at + 4] == b"fmt ":
            kind, channels, rate = (int.from_bytes(raw[at + a:at + b], "little") for a, b in ((8, 10), (10, 12), (12, 16)))
            if kind != 3 or raw[at + 22:at + 24] != b"\x20\0":
                break
        elif raw[at:at + 4] == b"data":
            x = np.frombuffer(raw[at + 8:at + 8 + size // (4 * channels) * 4 * channels], "<f4").astype(float)
            return x.reshape(-1, channels).mean(1), rate
        at += 8 + size + size % 2
    with wave.open(str(path)) as w:
        size, channels, rate = w.getsampwidth(), w.getnchannels(), w.getframerate()
        raw = w.readframes(w.getnframes())
    if size == 2:
        x = np.frombuffer(raw, "<i2") / 32768
    elif size == 3:
        b = np.frombuffer(raw, "u1").reshape(-1, 3).astype(np.int32)
        x = ((b[:, 0] << 8 | b[:, 1] << 16 | b[:, 2] << 24) >> 8) / 8388608
    else:
        raise SystemExit(f"{path}: use 16 or 24-bit PCM")
    return x.reshape(-1, channels).mean(1), rate


def resample(x, rate, to):
    if rate == to:
        return x
    count = int(round(len(x) * to / rate))
    spectrum = np.fft.rfft(x)
    out = np.zeros(count // 2 + 1, complex)
    keep = min(len(out), len(spectrum))
    out[:keep] = spectrum[:keep]
    return np.fft.irfft(out, count) * count / len(x)


def band(x, rate, low, high=None):
    """Fourth-order corners without phase shift. Circular, so loops stay whole."""
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / rate), 1e-3)
    gain = 1 / np.sqrt(1 + (low / f) ** 8)
    if high:
        gain = gain / np.sqrt(1 + (f / high) ** 8)
    return np.fft.irfft(np.fft.rfft(x) * gain, len(x))


def weigh(x, rate):
    """The K curve of ITU-R BS.1770: a head's lift above 1.5 kHz, less bass."""
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / rate), 1e-3)
    shelf = np.sqrt((1 + (10 ** 0.2 * f / 1682) ** 4) / (1 + (f / 1682) ** 4))
    return np.fft.irfft(np.fft.rfft(x) * shelf / (1 + (38 / f) ** 2), len(x))


def loudness(x, rate, whole):
    power = weigh(x, rate) ** 2
    if whole or len(x) <= 0.4 * rate:
        # A click is judged over 0.4 s too, as an ear does.
        mean = power.sum() / (len(x) if whole else 0.4 * rate)
    else:
        total = np.concatenate([[0], np.cumsum(power)])
        n = int(0.4 * rate)
        mean = (total[n:] - total[:-n]).max() / n
    return 10 * np.log10(mean + 1e-12) - 0.691


def clean(x, rate, depth):
    """Turn down whatever is no louder than the recording's quiet moments."""
    n, hop = 2048, 512
    window = np.sqrt(np.hanning(n + 1)[:n])
    padded = np.pad(x, n)
    count = (len(padded) - n) // hop + 1
    frames = np.stack([padded[i * hop:i * hop + n] for i in range(count)]) * window
    S = np.fft.rfft(frames)
    power = np.abs(S) ** 2
    inside = power[(np.arange(count) * hop > n / 2) & (np.arange(count) * hop < len(x) - n / 2)]
    if len(inside) < 8:
        inside = power
    # A fifth of the moments of plain noise lie below 0.223 of its mean power.
    noise = np.percentile(inside, 20, axis=0) / 0.223
    gain = np.clip(1 - 2.5 * noise / (power + 1e-15), 0, 1)
    kernel = np.ones(5) / 5
    gain = np.apply_along_axis(lambda g: np.convolve(g, kernel, "same"), 1, gain)
    gain = np.maximum(gain, 10 ** (-depth / 20))
    frames = np.fft.irfft(S * gain, n) * window
    out = np.zeros(len(padded))
    scale = np.zeros(len(padded))
    for i in range(count):
        out[i * hop:i * hop + n] += frames[i]
        scale[i * hop:i * hop + n] += window ** 2
    return (out / np.maximum(scale, 1e-3))[n:n + len(x)]


def looped(x, rate, seconds):
    n = int(seconds * rate)
    if len(x) < 3 * n:
        raise SystemExit("a loop needs three times its crossfade")
    t = np.linspace(0, np.pi / 2, n)
    body = x[:-n].copy()
    body[:n] = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
    return body


def split(x, rate, count, gap, length, before=0.03):
    """Single events: local peaks of the 10 ms level, nearest the median one."""
    if gap < 0.02:
        raise SystemExit("gap must be at least 0.02 s")
    n = int(rate * 0.01)
    level = np.sqrt((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    level = np.convolve(level, np.ones(3) / 3, "same")
    reach, peaks, quiet = int(gap * 100), [], level.copy()
    while quiet.max() > 0:
        i = int(quiet.argmax())
        if peaks and quiet[i] < 0.12 * level[peaks[0]]:
            break
        peaks.append(i)
        quiet[max(0, i - reach):i + reach] = 0
    whole = [i for i in peaks if i * n - before * rate >= 0 and i * n + length * rate <= len(x)]
    if len(whole) < count:
        raise SystemExit(f"found {len(whole)} of {count} events")
    middle = np.median(np.log(level[whole]))
    chosen = sorted(sorted(whole, key=lambda i: abs(np.log(level[i]) - middle))[:count])
    out = []
    for i in chosen:
        a = int(i * n - before * rate)
        out.append(x[a:a + int((before + length) * rate)])
    return out


def faded(x, rate, ends):
    a, b = (min(len(x) // 2, max(1, int(s * rate))) for s in ends)
    x = x.copy()
    x[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x


def cut(x, rate, spec):
    a, b = spec.get("at") or (0, len(x) / rate)
    if b > len(x) / rate + 0.01:
        raise SystemExit(f"{spec['from']} ends at {len(x) / rate:.2f} s")
    if spec.get("clean"):
        x = clean(x, rate, spec["clean"])
    x = x[int(a * rate):int(b * rate)]
    to = spec.get("rate", 44100)
    corners = spec.get("low", 30), spec.get("high")
    if spec.get("loop"):
        parts = [band(resample(looped(x, rate, spec["loop"]), rate, to), to, *corners)]
    else:
        x = band(resample(x, rate, to), to, *corners)
        parts = split(x, to, spec["hits"], spec["gap"], spec["length"]) if spec.get("hits") else [x]
        length = len(parts[0]) / to
        parts = [faded(p, to, spec.get("fade", [0.004, min(0.4, length * 0.35)])) for p in parts]
    for p in parts:
        p *= 10 ** ((LOUDNESS - loudness(p, to, bool(spec.get("loop")))) / 20)
        # A slam's first instant may exceed what 16 bits hold. Round it over.
        over = np.abs(p).max()
        if over > PEAK:
            knee = 0.6
            rest = np.abs(p) > knee
            p[rest] = np.sign(p[rest]) * (knee + (PEAK - knee) * np.tanh((np.abs(p[rest]) - knee) / (PEAK - knee)))
        n = max(1, int(to * 0.05))
        power = np.convolve(weigh(p, to) ** 2, np.ones(n) / n, "same")
        yield p, to, round(float(power.argmax()) / to, 3)


class Remote(io.RawIOBase):
    """A file on a server, read piece by piece, for one recording out of a large archive."""

    def __init__(self, url):
        self.url, self.at = url, 0
        with self.ask("bytes=0-0") as answer:
            if answer.status != 206:
                raise SystemExit(f"{url} does not give out parts of the file")
            self.size = int(answer.headers["Content-Range"].split("/")[1])

    def ask(self, part):
        return urllib.request.urlopen(urllib.request.Request(self.url, headers={
            "User-Agent": "atum-world-sound-bank", "Range": part}), timeout=120)

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, by, start=0):
        self.at = by + (0, self.at, self.size)[start]
        return self.at

    def readinto(self, room):
        end = min(self.at + len(room), self.size)
        if end <= self.at:
            return 0
        with self.ask(f"bytes={self.at}-{end - 1}") as answer:
            got = answer.read()
        room[:len(got)] = got
        self.at += len(got)
        return len(got)


ARCHIVES = {}


def fetch(key, source, folder):
    path = folder / (key + ".wav")
    if not path.exists() and source.get("member"):
        if source["url"] not in ARCHIVES:
            ARCHIVES[source["url"]] = zipfile.ZipFile(io.BufferedReader(Remote(source["url"]), 1 << 19))
        path.write_bytes(ARCHIVES[source["url"]].read(source["member"]))
    elif not path.exists() and source.get("url"):
        request = urllib.request.Request(source["url"], headers={"User-Agent": "atum-world-sound-bank"})
        path.write_bytes(urllib.request.urlopen(request, timeout=120).read())
    if not path.exists():
        raise SystemExit(f"missing {path}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if source.get("sha256") and source["sha256"] != digest:
        raise SystemExit(f"{path} is not the recording in the recipe: {digest}")
    return path


def main(recipe_path, folder, out):
    text = Path(recipe_path).read_bytes()
    recipe = json.loads(text)
    folder, out = Path(folder), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    held, clips, used = {}, {}, set()
    with tempfile.TemporaryDirectory() as work:
        for name, specs in recipe["clips"].items():
            rows = []
            for spec in specs if isinstance(specs, list) else [specs]:
                key = str(spec["from"])
                if key not in recipe["sources"]:
                    raise SystemExit(f"{name}: {key} has no source record")
                used.add(key)
                if key not in held:
                    held[key] = read(fetch(key, recipe["sources"][key], folder))
                try:
                    parts = list(cut(*held[key], spec))
                except SystemExit as problem:
                    raise SystemExit(f"{name} / {key}: {problem}")
                for x, rate, peak in parts:
                    file = f"{name}-{len(rows)}.wav"
                    if spec.get("wide"):
                        x = np.stack([x, np.roll(x, len(x) // 2)], 1)
                    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
                    with wave.open(os.path.join(work, file), "wb") as w:
                        w.setnchannels(pcm.ndim)
                        w.setsampwidth(2)
                        w.setframerate(rate)
                        w.writeframes(pcm.tobytes())
                    rows.append({"file": file, "frames": len(pcm), "rate": rate,
                                 "stereo": pcm.ndim == 2, "loop": bool(spec.get("loop")),
                                 "peak": 0.0 if spec.get("loop") else peak, "from": key})
            clips[name] = rows
        unused = set(recipe["sources"]) - used
        if unused:
            raise SystemExit("sources without a clip: " + ", ".join(sorted(unused)))
        credits = {k: {f: v[f] for f in ("title", "by", "license", "page")} for k, v in recipe["sources"].items()}
        Path(work, "bank.json").write_text(json.dumps({"name": recipe["name"], "clips": clips, "credits": credits,
                                                      "recipe": hashlib.sha256(text).hexdigest()}))
        root = Path(__file__).resolve().parent.parent
        subprocess.run([os.environ.get("GODOT", "godot"), "--headless", "--no-header", "--path", str(root),
                        "--script", "res://tools/sound_pack.gd", "--", work, str(out.resolve())], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
