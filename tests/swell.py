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


late = swell.late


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
    depth = np.full((101, 101), 100.0)
    depth[:, 50:] = 1.5
    a2, b2 = late(depth, 8.0, (1, 0), 95.0, 1.0), late(depth, 8.0, (1, 1e-16), 95.0, 1.0)
    assert np.abs(a2 - b2).max() < 1e-6, ("a hair off the axis, over a shelf", np.abs(a2 - b2).max())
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


def look(row, data, at, x, z):
    """What the sea shows at these points of the road's metres: between the points of the picture, and beyond its edge as there."""
    i, j = (np.clip((np.asarray(v, float) - at[k] - row[a]) / row["cell"], 0, n - 1) for v, k, a, n in ((z, 1, "z", row["rows"]), (x, 0, "x", row["columns"])))
    a, b = np.minimum(i.astype(int), row["rows"] - 2), np.minimum(j.astype(int), row["columns"] - 2)
    u, v = i - a, j - b
    return (data[a, b] * (1 - v) + data[a, b + 1] * v) * (1 - u) + (data[a + 1, b] * (1 - v) + data[a + 1, b + 1] * v) * u


def sea_of(shelf, ground, places, way, owns=None, size=(400, 360), other=None):
    """Stretches at `places` over one `ground`, each [west, north, east, south] of the road in `owns`, checked for that they are one sea. `other`: the ground as the last of them has it."""
    rows = []
    for k, (dx, dz) in enumerate(places):
        f = other if other and k == len(places) - 1 else ground
        place(shelf / f"s{k}", lambda x, z: f(x + dx, z + dz), size=size)
        rows.append({"id": f"s{k}", "at": [dx, dz], **({"own": [v - (dx, dz)[n % 2] for n, v in enumerate(owns[k])]} if owns else {})})
    told = swell.road({"level": 0.0, "way": way, "length": 95, "swell": 1.0}, rows, shelf)
    assert len(told) == len(rows) and all("late" in t for t in told), told
    seas = [read(shelf / r["id"]) for r in rows]
    w = np.array(way) / math.hypot(*way) / float(speeds(95.0, 1e4))
    for (row, data), at in zip(seas, places):
        # No crest jumps from one point to the next: between two of them it takes no longer than over water of half its height.
        z, x = np.mgrid[0:row["rows"], 0:row["columns"]] * 8.0
        z, x = z + at[1] + row["z"], x + at[0] + row["x"]
        there = np.any([(x >= dx) & (x <= dx + size[0] * 2) & (z >= dz) & (z <= dz + size[1] * 2) for dx, dz in places], axis=0) & (ground(x, z) < 0)
        for axis, k in ((1, 0), (0, 1)):
            both = there[:, 1:] & there[:, :-1] if axis else there[1:] & there[:-1]
            most = np.abs(np.diff(data, axis=axis) / 8 + w[k])[both].max()
            assert most < 1.05 / float(speeds(95.0, 0.5)), ("a crest breaks off within a stretch", shelf.name, at, most)
    for k in range(len(rows) - 1):
        # Along their line both show the same, however far out one looks.
        side = swell.common(owns[k], owns[k + 1])
        a, b = max(owns[k][1 - side], owns[k + 1][1 - side]), min(owns[k][3 - side], owns[k + 1][3 - side])
        line = next(v for v in owns[k][side::2] if any(abs(v - o) < 1e-6 for o in owns[k + 1][side::2]))
        along = np.arange(-3000, 4000, 3.0)
        x, z = (along, np.full(len(along), line)) if side == 1 else (np.full(len(along), line), along)
        assert a < b
        off = np.abs(look(*seas[k], places[k], x, z) - look(*seas[k + 1], places[k + 1], x, z)).max()
        assert off < 1e-6, ("a crest breaks off at a line", shelf.name, k, off)
    return lambda k, x, z: float(look(*seas[k], places[k], x, z))


def onward(folder):
    """A road's stretches are one sea, whatever each could know by itself, along the road and against it."""
    # A shore that wanders, with a bank before it that is shallow over the edges of all three maps.
    def wander(x, z): return np.maximum((x - 620 - 60 * np.sin(z / 170)) / 30, -14) + 9 * np.exp(-((x - 250) / 90) ** 2 - ((z - 700) / 500) ** 2)
    places = [(0, 0), (192, 512), (128, 1024)]
    owns = [[500, 100, 800, 612], [692, 612, 992, 1124], [628, 1124, 928, 1524]]
    for name, way in (("down", [1, 0.35]), ("up", [1, -0.8])): sea_of(folder / name, wander, places, way, owns)
    sea_of(folder / "back", wander, places[::-1], [1, 0.35], owns[::-1])

    def bank(x, z): return np.where((x >= 64) & (x <= 144), -1.5, -100.0)
    two, lines = [(0, 0), (192, 384)], [[200, 100, 700, 576], [200, 576, 700, 1000]]
    sea_of(folder / "bank", bank, two, [1, 0.35], lines)
    # A rock that only one of two maps has.
    sea_of(folder / "rock", bank, two, [1, 0.35], lines, other=lambda x, z: np.where((x >= 350) & (x <= 354) & (z >= 568) & (z <= 592), 3.0, bank(x, z)))
    # A wall that shuts the first map ends within the second.
    get = sea_of(folder / "wall", lambda x, z: np.where((x >= 304) & (x <= 320) & (z < 880), 5.0, -100.0), two, [1, 0], lines)
    assert all(19.7 < get(k, 352, 576) < 24 for k in (0, 1)), ("a wave came through a wall", get(0, 352, 576), get(1, 352, 576))
    # One that nothing comes into by itself, with land where the swell runs in.
    sea_of(folder / "calm", lambda x, z: np.where(x < 64, 5.0, -5.0), two, [1, 0], lines)
    # A road that turns towards the swell: what lies behind a bank does not come from the stretch before.
    turn = [(0, 0), (0, 576), (-384, 576)]
    get = sea_of(folder / "turn", lambda x, z: np.where((x >= -256) & (x <= -192), -1.5, -100.0), turn, [1, 0.8], [[100, 100, 700, 640], [100, 640, 700, 1200], [-300, 640, 100, 1200]])
    # Nobody has a map west of the first one, so the swell comes in there as over deep water, and from that corner it is this far.
    w = np.array([1, 0.8]) / math.hypot(1, 0.8)
    least = (math.hypot(176, 936 - 576) - np.dot(w, (176, 936 - 576))) / float(speeds(95.0, 100.0))
    assert all(least < get(k, 176, 936) < least * 1.5 for k in (1, 2)), ("a wave runs against itself", least, get(1, 176, 936), get(2, 176, 936))

    # Cut into three, a sea is what it is in one piece.
    whole = folder / "whole"
    place(whole / "s", wander, size=(400, 760))
    swell.swell({"level": 0.0, "way": [1, -0.8], "length": 95, "swell": 1.0}, whole / "s")
    get = sea_of(folder / "cut", wander, [(0, 0), (0, 400), (0, 800)], [1, -0.8], [[500, 100, 800, 560], [500, 560, 800, 960], [500, 960, 800, 1500]])
    row, data = read(whole / "s")
    for k, z in ((0, 300), (1, 700), (2, 1200)):
        for x in range(40, 560, 40): assert abs(get(k, x, z) - look(row, data, (0, 0), x, z)) < 0.1, ("cut up it is another sea", x, z, get(k, x, z), look(row, data, (0, 0), x, z))


def again(folder):
    """Where the water is gone, its waves go as well."""
    sea = {"level": 0.0, "way": [1, 0], "length": 95, "swell": 1.0}
    place(folder / "s", lambda x, z: np.full_like(x, -5.0))
    swell.swell(sea, folder / "s")
    assert (folder / "s/swell.json").exists()
    raw, what = heights.pack(np.full((301, 401), 5.0), np.zeros((300, 400), "u1"))
    (folder / "s/town/land.bin").write_bytes(raw)
    (folder / "s/town/town.json").write_text(json.dumps({"land": {"file": "land.bin", "cell": 2.0, "x": 0.0, "z": 0.0, "columns": 401, "rows": 301, **what}}))
    assert "no water" in swell.swell(sea, folder / "s") and not list((folder / "s").glob("swell.*"))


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
    again(folder / "swell_again")
    files(folder / "swell_place")
    print("PASS a swell over a beach on either side of the sea, a shelf, round a rock and a wall, and along the stretches of roads")
