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


def late(*args): return swell.late(*args)[0]


def dispersion():
    d = np.geomspace(0.05, 400, 200)
    for length in (30.0, 110.0, 340.0):
        k, deep = swell.numbers(length, d), 2 * math.pi / length
        assert np.abs(k * np.tanh(k * d) / deep - 1).max() < 1e-6, "not a wave of water"


def deep():
    for way in ((1, 0.35), (-0.4, 1), (0, -1)):
        out = late(np.full((80, 120), 900.0), 10.0, way, 110.0, 1.5)
        assert out.max() < 1e-2, ("late over deep water", way, out.max())


def beach(turn, flip):
    """A plain beach, met aslant. After Snell a crest keeps its speed along the shore, so its angle follows from the depth."""
    cell, n = 5.0, 400
    x = np.arange(n) * cell
    depth = np.tile(np.maximum(40 - x / 45, 0.0), (500, 1))
    way = np.array([math.cos(turn), math.sin(turn)])
    if flip: depth = depth[:, ::-1]; way = way * (-1, 1)
    high = 1.0
    out = late(depth, cell, way, 110.0, high)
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
    out = late(depth, 4.0, (1, 0), 95.0, 1.0)
    want = 4.0 * 150 * (1 / float(speeds(95.0, 5.0)) - 1 / float(speeds(95.0, 500.0)))
    assert abs(out[30, 250] - want) < 0.03 * want + 0.2, (out[30, 250], want)


def rock():
    """Round a rock and on: behind it a crest is late, and both sides are alike."""
    z, x = np.mgrid[-200:201, -200:301] * 4.0
    away = np.hypot(x, z)
    depth = np.where(away < 60, 0.0, np.minimum((away - 60) / 4, 60))
    out = late(depth, 4.0, (1, 0), 110.0, 1.5)
    assert np.allclose(out, out[::-1], atol=0.02), "the two sides of a rock differ"
    behind, beside = out[200, 200 + 30], out[200 - 150, 200 + 30]
    assert behind > beside + 2, ("the rock does not hold it up", behind, beside)


def wall():
    """Nothing runs through land: behind a wall in deep water it comes round its ends."""
    z, x = np.mgrid[-110:111, -60:61] * 8.0
    depth = np.where((np.abs(x) <= 8) & (np.abs(z) <= 640), 0.0, 500.0)
    out, c0 = late(depth, 8.0, (1, 0), 95.0, 1.2), float(speeds(95.0, 500.0))
    want = (math.hypot(640, 32) - 40 + 8) / c0
    got = out[110, 60 + 5]
    assert want * 0.98 < got < want * 1.1, ("a wave went through a wall or never came", got, want)
    # The land itself has numbers that go on from the water, since a picture is read between its points.
    assert np.isfinite(out).all()


def edges():
    """Water that is shallow at the edge of the survey as well. A way that is a hair off the axis is still that way, and one aslant runs straight on over an even bed."""
    even = np.full((65, 641), 5.0)
    a, b = late(even, 8.0, (1, 0), 95.0, 1.0), late(even, 8.0, (1, 1e-16), 95.0, 1.0)
    assert np.allclose(a, b, atol=0.01), ("a hair off the axis changes everything", a[32, 500], b[32, 500])
    c0, c = float(speeds(95.0, 1e4)), float(speeds(95.0, 5.0))
    assert abs(a[32, 500] - 501 * 8 * (1 / c - 1 / c0)) < 1.0, a[32, 500]
    for way in ((0.9, 0.3), (0.9, -0.3), (-0.3, 0.9), (0.3, -0.9)):
        out = late(np.full((300, 300), 5.0), 8.0, way, 95.0, 1.0)
        w = np.array(way) / math.hypot(*way)
        main = int(abs(w[1]) > abs(w[0]))
        along = w[1 - main] / c0
        g = [np.gradient(out, 8.0, axis=1 - k)[5:-5, 5:-5] + w[k] / c0 for k in (0, 1)]
        assert np.abs(g[1 - main] - along).max() < 1e-3 and np.abs(np.abs(g[main]) - math.sqrt(1 / c**2 - along**2)).max() < 1e-3, ("not straight on", way)


def place(folder, height, at=(0.0, 0.0), size=(400, 300)):
    """A stretch with a ground of `height(x, z)`, 2 m from point to point, its first corner at `at` in its own metres."""
    (folder / "town").mkdir(parents=True)
    z, x = np.mgrid[0:size[1] + 1, 0:size[0] + 1] * 2.0
    raw, what = heights.pack(height(x + at[0], z + at[1]), np.zeros(size[::-1], "u1"))
    (folder / "town/land.bin").write_bytes(raw)
    (folder / "town/town.json").write_text(json.dumps({"land": {"file": "land.bin", "cell": 2.0, "x": at[0], "z": at[1], "columns": size[0] + 1, "rows": size[1] + 1, **what}}))


def read(folder):
    row = json.loads((folder / "swell.json").read_text())
    return row, np.frombuffer(zlib.decompress((folder / "swell.bin").read_bytes()), "<f4").reshape(row["rows"], row["columns"]).astype(float)


def mirrored(folder):
    """The points of the picture lie where it says, in the middle of what they are the mean of: a beach in the east and one in the west are alike."""
    sea = {"level": 0.0, "length": 95, "swell": 1.0}
    place(folder / "east", lambda x, z: (x - 600) / 25)
    place(folder / "west", lambda x, z: (200 - x) / 25)
    swell.swell({**sea, "way": [1, 0]}, folder / "east")
    swell.swell({**sea, "way": [-1, 0]}, folder / "west")
    a, b = read(folder / "east")[1], read(folder / "west")[1][:, ::-1]
    assert np.abs(a - b).max() < 0.05, ("the ground is moved by part of a cell", np.abs(a - b).max())


def fine(folder):
    """Far over a shelf the crests keep their distance: what is written tells tenths of a second after minutes."""
    place(folder / "shelf", lambda x, z: np.full_like(x, -1.5), size=(2560, 40))
    swell.swell({"level": 0.0, "way": [1, 0], "length": 95, "swell": 1.0}, folder / "shelf")
    step = np.diff(read(folder / "shelf")[1][10])
    assert step.mean() > 1 and np.ptp(step) < 0.04, ("crests stand at uneven distances", step.min(), step.max())


def onward(folder):
    """Over the line between two stretches a crest goes on, whatever each could know by itself. Both ways along the road."""
    for name, way in (("down", [1, 0.35]), ("up", [1, -0.8])):
        shelf = folder / name
        rows = []
        for k, (dx, dz) in enumerate(((0, 0), (192, 512), (128, 1024))):
            # A shore that wanders, with a bank before it that is shallow over the edges of all three maps.
            def ground(x, z, dx=dx, dz=dz):
                e, s = x + dx, z + dz
                return np.maximum((e - 620 - 60 * np.sin(s / 170)) / 30, -14) + 9 * np.exp(-((e - 250) / 90) ** 2 - ((s - 700) / 500) ** 2)
            rows.append({"id": f"s{k}", "at": [dx, dz], "own": [500, 100 if k else 0, 800, 500 if k == 2 else 612]})
            place(shelf / f"s{k}", ground, size=(400, 360))
        told = swell.road({"level": 0.0, "way": way, "length": 95, "swell": 1.0}, rows, shelf)
        assert len(told) == 3, told
        most = 0
        for a, b in zip(rows, rows[1:]):
            (p, one), (q, two) = read(shelf / a["id"]), read(shelf / b["id"])
            line, x = a["at"][1] + a["own"][3], np.arange(200, 760, 8)
            # The points on both sides of the line.
            get = lambda r, row, data: data[[math.floor((line - row["at"][1]) / 8), math.ceil((line - row["at"][1]) / 8)]][:, (x - row["at"][0]) // 8]
            wet = np.array([v < -0.5 for v in ((x - 620 - 60 * math.sin(line / 170)) / 30)])
            off = np.abs(get(p, a, one) - get(q, b, two))[:, wet]
            assert off.max() < 0.05, ("a crest breaks off at the line", name, a["id"], off.max())
            # The one that takes over would have found something else by itself.
            later, first, other = (b, p, one) if name == "down" else (a, q, two)
            alone = swell.late(swell.bed(shelf / later["id"], 0.0, 8.0)[0], 8.0, way, 95, 1.0)[0]
            most = max(most, np.abs(get(first, a if later is b else b, other) - get(first, later, alone))[:, wet].max())
        assert most > 0.3, ("it proves nothing: each finds the same by itself", name, most)


def files(folder):
    """Into the folder of a stretch and back."""
    place(folder, lambda x, z: (x - 460) / 25, at=(-40.0, 60.0))
    print(swell.swell({"level": 1.0, "way": [1, 0.5], "length": 110, "swell": 1.6}, folder))
    row, data = read(folder)
    assert (row["columns"], row["rows"], row["cell"], row["x"], row["z"]) == (101, 76, 8.0, -40.0, 60.0) and data.min() >= 0 and np.isfinite(data).all()
    # Later and later towards the beach, and no more than a little on the land.
    line = data[40]
    assert line[60] > line[40] > line[20] >= 0 and data.max() <= data[:, :66].max() + 5.1, (line[[20, 40, 60]], data.max())


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    dispersion()
    deep()
    a, b = beach(math.radians(40), False), beach(math.radians(40), True)
    assert np.allclose(a, b, atol=0.02), "a coast that faces west and one that faces east differ"
    beach(math.radians(20), False)
    shelf()
    rock()
    wall()
    edges()
    mirrored(folder / "swell_mirror")
    fine(folder / "swell_fine")
    onward(folder / "swell_road")
    files(folder / "swell_place")
    print("PASS a swell over a beach on either side of the sea, a shelf, round a rock and a wall, and along two roads")
