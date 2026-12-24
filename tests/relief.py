"""tools/measuring/relief.py on invented sand, whose depth in metres is known and which its height picture does not say."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.measuring import relief  # noqa: E402

N, SIZE = 512, 8.0
rng = np.random.default_rng(5)
kx, ky = relief.waves((N, N), SIZE / N)
k = np.hypot(kx, ky)


def sand(short, long):
    """Repeating hills between two lengths in metres, 1 cm on average."""
    keep = (k > 2 * np.pi / long) & (k < 2 * np.pi / short)
    a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * keep / np.maximum(k, 1e-9)).real
    return a / a.std() * 0.01


def pictures(folder, h, name="", down=False):
    """As a library gives them: heights stretched to the full range, and normals."""
    f = np.fft.fft2(h)
    x, y = np.fft.ifft2(1j * kx * f).real, np.fft.ifft2(1j * ky * f).real
    n = np.stack([-x, y * (-1 if down else 1), np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(np.round((h - h.min()) / np.ptp(h) * 65535).astype("u2")).save(folder / f"{name}h.png")
    Image.fromarray(np.round((n * 0.5 + 0.5) * 255).astype("u1")).save(folder / f"{name}n.png")
    return folder / f"{name}h.png", folder / f"{name}n.png"


def refuses(what, *args):
    said = subprocess.run([sys.executable, "-m", "tools.measuring.relief", *map(str, args)], cwd=ROOT, capture_output=True, text=True)
    assert said.returncode and what in said.stderr, (args, said.stderr)


def read(path, span=0.16):
    return (np.asarray(Image.open(path).convert("L")).astype(float) / 255 - 0.5) * span


with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    steps, swell = sand(0.1, 0.9), 4 * sand(3.9, 9)
    both = steps + swell
    h, n = pictures(work, both)
    out = work / "out.webp.bin"
    run = lambda *more: json.loads(subprocess.run([sys.executable, "-m", "tools.measuring.relief", h, n, out, "--size", "8", *map(str, more)], cwd=ROOT, check=True,
                                                  capture_output=True, text=True).stdout.splitlines()[-1].split("}")[0] + "}")
    about = run("--across", 512, "--upto", 1.8)
    assert abs(about["scan_depth"] / np.ptp(both) - 1) < 0.02 and about["agreement"] > 0.98, about
    got = read(out)
    # The swell is gone, the steps are what they were, to the grey step of the picture.
    assert got.shape == (N, N) and np.abs(got - steps).max() < 0.0022, np.abs(got - steps).max()
    # It repeats: across the edge it is no rougher than elsewhere.
    assert np.abs(got[0] - got[-1]).max() <= np.abs(np.diff(got, axis=0)).max() * 1.05
    # Turned as a picture is turned, clockwise. A quarter as deep where it is made half as large and half as deep again.
    run("--across", 512, "--upto", 1.8, "--turn", 90)
    assert np.abs(read(out) - np.rot90(steps, -1)).max() < 0.0022
    small = run("--across", 256, "--upto", 1.8, "--shrink", 2, "--flatten", 0.5, "--range", 0.04)
    assert small["metres"] == 4 and abs(read(out, 0.04).std() / steps.std() - 0.25) < 0.01, small
    # What must not pass: green the wrong way up, pictures of two scans, a range too small, odd sizes and turns.
    a = [h, n, out, "--size", 8, "--across", 512]
    refuses("agree by", *a, "--green-down")
    other, _ = pictures(work, sand(0.1, 0.9), "other")
    refuses("agree by", other, *a[1:])
    refuses("beyond a range", *a, "--range", 0.01)
    refuses("does not go into", *a[:-1], 300)
    refuses("90 degrees", *a, "--turn", 45)
    Image.new("L", (N, N), 128).save(work / "flat_h.png")
    Image.new("RGB", (N, N), (128, 128, 255)).save(work / "flat_n.png")
    out.unlink()
    refuses("no relief", work / "flat_h.png", work / "flat_n.png", *a[2:])
    refuses("no relief", work / "flat_h.png", *a[1:])
    refuses("no relief", h, work / "flat_n.png", *a[2:])
    assert not out.exists()
    # And green down, said, is right.
    h, n = pictures(work, both, "down", True)
    assert abs(run("--across", 512, "--green-down")["scan_depth"] / np.ptp(both) - 1) < 0.02
print("RELIEF OK, depth from normals, swells, turns and what is refused")
