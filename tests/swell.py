"""How a swell bends, against what is known of it: python3 tests/swell.py FOLDER"""
import json
import math
import sys
import warnings
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.landscape import heights, swell

warnings.simplefilter("error")
G = 9.81


def speeds(length, depth):
    beat = math.sqrt(G * 2 * math.pi / length)
    return beat / swell.numbers(length, depth)


def dispersion():
    d = np.geomspace(0.05, 400, 200)
    for length in (30.0, 110.0, 340.0):
        k, deep = swell.numbers(length, d), 2 * math.pi / length
        assert np.abs(k * np.tanh(k * d) / deep - 1).max() < 1e-6, "not a wave of water"


def deep():
    for way in ((1, 0.35), (-0.4, 1), (0, -1)):
        out = swell.late(np.full((80, 120), 900.0), 10.0, way, 110.0, 1.5)
        assert out.max() < 1e-2, ("late over deep water", way, out.max())


def beach(turn, flip):
    """A plain beach, met aslant. After Snell a crest keeps its speed along the shore, so its angle follows from the depth."""
    cell, n = 5.0, 400
    x = np.arange(n) * cell
    depth = np.tile(np.maximum(40 - x / 45, 0.0), (500, 1))
    way = np.array([math.cos(turn), math.sin(turn)])
    if flip: depth = depth[:, ::-1]; way = way * (-1, 1)
    high = 1.0
    out = swell.late(depth, cell, way, 110.0, high)
    if flip: out = out[:, ::-1]
    c0 = speeds(110.0, 1e4)
    # Seconds a metre towards the shore and along it.
    towards, beside = np.gradient(out, cell, axis=1) + math.cos(turn) / c0, np.gradient(out, cell, axis=0) + math.sin(turn) / c0
    for at in (1000, 1500, 1700):
        k, d = round(at / cell), 40 - at / 45
        c = float(speeds(110.0, max(d, high / 2)))
        # Its first step over the edge of the survey is not from deep water, and is known.
        want = math.degrees(math.asin(math.sin(turn) * c / c0))
        got = math.degrees(math.atan2(np.median(beside[250:450, k]), np.median(towards[250:450, k])))
        assert abs(got - want) < 1.5, ("a crest turns otherwise than after Snell", turn, flip, at, want, got)
    return out


def shelf():
    """Straight on over a shelf, it comes later by the difference of two known speeds."""
    depth = np.full((60, 300), 500.0)
    depth[:, 100:] = 5.0
    out = swell.late(depth, 4.0, (1, 0), 95.0, 1.0)
    want = 4.0 * 150 * (1 / float(speeds(95.0, 5.0)) - 1 / float(speeds(95.0, 500.0)))
    assert abs(out[30, 250] - want) < 0.03 * want + 0.2, (out[30, 250], want)


def rock():
    """Round a rock and on: behind it a crest is late, and both sides are alike."""
    z, x = np.mgrid[-200:201, -200:301] * 4.0
    away = np.hypot(x, z)
    depth = np.where(away < 60, 0.0, np.minimum((away - 60) / 4, 60))
    out = swell.late(depth, 4.0, (1, 0), 110.0, 1.5)
    assert np.allclose(out, out[::-1], atol=0.02), "the two sides of a rock differ"
    behind, beside = out[200, 200 + 30], out[200 - 150, 200 + 30]
    assert behind > beside + 2, ("the rock does not hold it up", behind, beside)
    # Nobody waits for one that climbs over the rock.
    over = 2 * 60 / float(speeds(110.0, 0.75))
    assert behind < over, ("it went over the rock and not round it", behind, over)


def files(folder):
    """Into the folder of a stretch and back."""
    folder.mkdir(parents=True)
    (folder / "town").mkdir()
    z, x = np.mgrid[0:301, 0:401] * 2.0
    y = (x - 500) / 25
    raw, what = heights.pack(y, np.zeros((300, 400), "u1"))
    (folder / "town/land.bin").write_bytes(raw)
    (folder / "town/town.json").write_text(json.dumps({"land": {"file": "land.bin", "cell": 2.0, "x": -40.0, "z": 60.0, "columns": 401, "rows": 301, **what}}))
    sea = {"level": 1.0, "way": [1, 0.5], "length": 110, "swell": 1.6}
    did = swell.swell(sea, folder)
    row = json.loads((folder / "swell.json").read_text())
    data = np.frombuffer(zlib.decompress((folder / "swell.bin").read_bytes()), "<f2").reshape(row["rows"], row["columns"])
    assert (row["columns"], row["rows"], row["cell"], row["x"], row["z"]) == (101, 76, 8.0, -40.0, 60.0) and data.min() >= 0 and np.isfinite(data).all()
    # Later and later towards the beach, and no more than a little on the land.
    line = data[40].astype(float)
    assert line[60] > line[40] > line[20] >= 0 and data.max() <= data[:, :66].max() + 5.1, (line[[20, 40, 60]], data.max())
    assert did["packed"] < did["bytes"]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    dispersion()
    deep()
    a, b = beach(math.radians(40), False), beach(math.radians(40), True)
    assert np.allclose(a, b, atol=0.02), "a coast that faces west and one that faces east differ"
    beach(math.radians(20), False)
    shelf()
    rock()
    files(folder / "swell_place")
    print("PASS a swell over a beach on either side of the sea, a shelf and a rock")
