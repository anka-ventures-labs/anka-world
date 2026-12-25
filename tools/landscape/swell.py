"""How a swell bends along a coast: python3 -m tools.landscape.swell SEA.json STRETCH

A wave slows down where it gets shallow, so the end of a crest that comes near the shore first falls behind and the crest turns: it runs onto nearly every beach from in front, whatever way it had
out at sea, closes up, and goes round rocks. Drawn as a plane wave it would run along a coast in stripes. This reckons for every place how much later the crests come there than they would over deep
water, out of the bed that STRETCH/town/land.bin has, and writes STRETCH/swell.json and swell.bin for onward/stretch.gd and water/sea.gd.

SEA.json has "sea", as a place's data for onward/stretch.gd: "level", "way" [x, z] that the swell runs out at sea, "length" from crest to crest there and "swell", its height, in metres.
--cell 8    metres between two points

It is the first arrival after Fermat, the eikonal equation with the speed of linear waves of that one period, solved by sweeping. What it leaves out: how waves gather behind a shoal and spread behind
a rock, currents, and waves thrown back by a cliff. Where the water is shallower than half the height of a wave, a broken one runs on as fast as in that depth. Beyond the survey its edge goes on.
"""
import json
import math
import sys
import zlib
from pathlib import Path

import numpy as np

from .heights import unpack

G = 9.81
# So far the edge of the survey is drawn out on the sides from which the swell comes, since nobody knows how it is bent already where it crosses that line.
BEFORE = 1600.0


def numbers(length, depth):
    """Radians to the metre of a wave over these depths that is `length` long over deep water."""
    deep = 2 * math.pi / length
    x = deep * np.maximum(np.asarray(depth, float), 1e-3)
    # Eckart's guess, and four steps of Newton. The error is then far below a millionth.
    k = x / np.sqrt(np.tanh(x))
    for _ in range(4):
        t = np.tanh(k)
        k -= (k * t - x) / (t + k * (1 - t * t))
    return k / np.maximum(np.asarray(depth, float), 1e-3)


def _sweep(time, cost):
    """One pass from the first corner to the last, a diagonal at a time. The outermost points stay."""
    rows, columns = time.shape
    t, f = time.ravel(), cost.ravel()
    for k in range(2, rows + columns - 3):
        first, last = max(1, k - columns + 2), min(rows - 2, k - 1)
        at = slice(first * columns + k - first, last * columns + k - last + 1, columns - 1)
        def by(n): return t[at.start + n:at.stop + n:at.step]
        a, b, c = np.minimum(by(-columns), by(columns)), np.minimum(by(-1), by(1)), f[at]
        # Nothing has come to some yet: they lie at infinity.
        with np.errstate(invalid="ignore"):
            low, off = np.minimum(a, b), np.abs(a - b)
            new = np.where(off < c, low + (off + np.sqrt(np.maximum(2 * c * c - off * off, 0))) / 2, low + c)
        t[at] = np.fmin(t[at], new)


def arrival(slow, cell, way, deep, most=40):
    """Seconds until a front comes to each point, over ground that takes `slow` seconds a metre. It runs `way` and enters as a straight one, of `deep` seconds a metre, through the sides it comes from."""
    rows, columns = slow.shape
    time = np.full((rows + 2, columns + 2), np.inf)
    z, x = np.mgrid[-1:rows + 1, -1:columns + 1] * cell
    plane = deep * (x * way[0] + z * way[1])
    if way[0] > 0: time[:, 0] = plane[:, 0]
    if way[0] < 0: time[:, -1] = plane[:, -1]
    if way[1] > 0: time[0] = plane[0]
    if way[1] < 0: time[-1] = plane[-1]
    cost = np.pad(slow * cell, 1, mode="edge")
    for go in range(most):
        before = time.copy()
        for up, left in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            turned = np.ascontiguousarray(time[::up, ::left])
            _sweep(turned, np.ascontiguousarray(cost[::up, ::left]))
            time = turned[::up, ::left]
        known = np.isfinite(time[1:-1, 1:-1])
        if known.all() and (before[1:-1, 1:-1] - time[1:-1, 1:-1]).max() < 1e-3: break
    else: raise SystemExit("The swell does not settle: are there numbers in the bed that are none?")
    return time[1:-1, 1:-1], plane[1:-1, 1:-1]


def late(depth, cell, way, length, high):
    """Seconds by which the crests come later than over deep water, at every point of `depth`."""
    way = np.array(way, float) / math.hypot(*way)
    period = math.sqrt(2 * math.pi * length / G)
    more = math.ceil(BEFORE / cell)
    pad = [(more if way[1] > 0 else 0, more if way[1] < 0 else 0), (more if way[0] > 0 else 0, more if way[0] < 0 else 0)]
    wide = np.pad(np.maximum(depth, high / 2), pad, mode="edge")
    turn = 2 * math.pi / period
    time, plane = arrival(numbers(length, wide) / turn, cell, way, 2 * math.pi / length / turn)
    out = time - plane
    return np.maximum(out[pad[0][0]:out.shape[0] - pad[0][1], pad[1][0]:out.shape[1] - pad[1][1]], 0)


def swell(sea, folder, cell=8.0):
    head = json.loads((folder / "town/town.json").read_text()).get("land")
    if head is None: raise SystemExit(f"{folder}/town has no ground")
    y, _ = unpack(head, (folder / "town" / head["file"]).read_bytes())
    step = max(round(cell / head["cell"]), 1)
    depth = np.maximum(sea["level"] - y, 0)
    # The mean around each point and not one of many.
    rows, columns = ((n - 1) // step + 1 for n in depth.shape)
    whole = np.pad(depth, [(step // 2, step), (step // 2, step)], mode="edge")[:rows * step, :columns * step]
    out = late(whole.reshape(rows, step, columns, step).mean((1, 3)), step * head["cell"], sea["way"], sea["length"], sea["swell"])
    # How late it would be on dry land nobody asks.
    out = np.minimum(out, out[whole[step // 2::step, step // 2::step][:rows, :columns] > 0].max(initial=0) + 5)
    raw = out.astype("<f2").tobytes()
    (folder / "swell.bin").write_bytes(zlib.compress(raw, 9))
    row = {"version": 1, "about": "Seconds by which the swell comes later than over deep water: tools/landscape/swell.py", "way": sea["way"], "length": sea["length"], "swell": sea["swell"], "level": sea["level"],
        "x": head["x"], "z": head["z"], "cell": step * head["cell"], "columns": columns, "rows": rows, "bytes": len(raw)}
    (folder / "swell.json").write_text(json.dumps(row, indent=1) + "\n")
    return {**row, "most": float(out.max()), "packed": (folder / "swell.bin").stat().st_size}


if __name__ == "__main__":
    args = sys.argv[1:]
    cell = 8.0
    if "--cell" in args:
        k = args.index("--cell")
        cell = float(args[k + 1])
        del args[k:k + 2]
    if len(args) != 2: raise SystemExit(__doc__)
    did = swell(json.loads(Path(args[0]).read_text())["sea"], Path(args[1]), cell)
    print(f"{did['columns']} by {did['rows']} points {did['cell']:g} m apart, up to {did['most']:.0f} s late, {did['packed'] / 1e6:.2f} MB")
