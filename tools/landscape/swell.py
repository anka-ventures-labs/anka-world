"""How a swell bends along a coast: python3 -m tools.landscape.swell SEA.json STRETCH            one alone
                                        python3 -m tools.landscape.swell SEA.json ROAD.json FOLDER   all stretches of a road that are there

A wave slows down where it gets shallow, so the end of a crest that comes near the shore first falls behind and the crest turns: it runs onto nearly every beach from in front, whatever way it had
out at sea, closes up, and goes round rocks. Drawn as a plane wave it would run along a coast in stripes. This reckons for every place how much later the crests come there than they would over deep
water, out of the bed that STRETCH/town/land.bin has, and writes STRETCH/swell.json and swell.bin for onward/stretch.gd and water/sea.gd.

SEA.json has "sea", as a place's data for onward/stretch.gd: "level", "way" [x, z] that the swell runs out at sea, "length" from crest to crest there and "swell", its height, in metres.
ROAD.json is the list of onward.py. Along a road each stretch takes over the waves of the one before it at their line, seen as the swell runs, so that no crest breaks off there. After one of them
has changed do all of them again: it takes half a second each.
--cell 8    metres between two points

It is the first arrival after Fermat, the eikonal equation with the speed of linear waves of that one period, solved by sweeping. Land stops a wave. What it leaves out: how waves gather behind a shoal
and spread behind a rock, currents, and waves thrown back by a cliff. Where the water is shallower than half the height of a wave, a broken one runs on as fast as in that depth. The swell comes in as
over deep water through the side of the survey that it meets most squarely, so let that lie well out at sea. Beside the other one it comes through, the bed is taken to go on as it is at the edge.
"""
import json
import math
import sys
import zlib
from pathlib import Path

import numpy as np
from scipy import ndimage

from .heights import unpack

G = 9.81
# Steps in which seconds are written.
FINE = 1 / 64


class Calm(Exception):
    """Water into which no swell comes."""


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


def _sweep(time, cost, free):
    """One pass from the first corner to the last, a diagonal at a time. The outermost points stay, and all that are not `free`."""
    rows, columns = time.shape
    t, f, may = time.ravel(), cost.ravel(), free.ravel()
    for k in range(2, rows + columns - 3):
        first, last = max(1, k - columns + 2), min(rows - 2, k - 1)
        at = slice(first * columns + k - first, last * columns + k - last + 1, columns - 1)
        def by(n): return t[at.start + n:at.stop + n:at.step]
        a, b, c = np.minimum(by(-columns), by(columns)), np.minimum(by(-1), by(1)), f[at]
        # Nothing has come to some yet: they lie at infinity.
        with np.errstate(invalid="ignore"):
            low, off = np.minimum(a, b), np.abs(a - b)
            new = np.where(off < c, low + (off + np.sqrt(np.maximum(2 * c * c - off * off, 0))) / 2, low + c)
        t[at] = np.where(may[at], np.fmin(t[at], new), t[at])


def settle(time, cost, free, most=400):
    """Sweeps from all four corners until nothing comes earlier any more."""
    for go in range(most):
        before = time.copy()
        for up, left in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            turned = np.ascontiguousarray(time[::up, ::left])
            _sweep(turned, np.ascontiguousarray(cost[::up, ::left]), np.ascontiguousarray(free[::up, ::left]))
            time = turned[::up, ::left]
        new = before != time
        if not new.any() or (before[new] - time[new]).max() < 1e-3: return np.array(time)
    raise SystemExit("The swell does not settle: are there numbers in the bed that are none?")


def _edges(slow, dry, cell, way, deep):
    """The front on a ring around the ground, infinity where none comes in."""
    rows, columns = dry.shape
    ring = np.full((rows + 2, columns + 2), np.inf)
    z, x = np.mgrid[-1:rows + 1, -1:columns + 1] * cell
    plane = deep * (x * way[0] + z * way[1])
    s, land = np.pad(slow, 1, mode="edge"), np.pad(dry, 1, mode="edge")
    # Turned so that it comes from the first row and the first column, most of all through the first column.
    flip = (slice(None, None, -1 if way[1] < 0 else 1), slice(None, None, -1 if way[0] < 0 else 1))
    views = [v[flip] for v in (ring, plane, s, land)]
    squarely, beside = abs(way[0]), abs(way[1])
    if squarely < beside: views, squarely, beside = [v.T for v in views], beside, squarely
    r, p, s, land = views
    r[:, 0] = np.where(land[:, 0], np.inf, p[:, 0])
    if beside > 0:
        # Over a bed that is the same all along, a crest keeps its speed along it: Snell. So the rest of its slowness runs away from the first column, up to the first land.
        on = np.sqrt(np.maximum(s[0] ** 2 - (deep * beside) ** 2, 0))
        r[0] = np.where(np.logical_or.accumulate(land[0]), np.inf, p[0, 0] + np.r_[0, np.cumsum((on[1:] + on[:-1]) / 2)] * cell)
    return ring, plane


def late(depth, cell, way, length, high, known=None):
    """Seconds by which the crests come later than over deep water, at every point of `depth`, which is 0 on land. `known`: what another one has found already, nan elsewhere."""
    way = np.array(way, float) / math.hypot(*way)
    period = math.sqrt(2 * math.pi * length / G)
    turn, deep = 2 * math.pi / period, 1 / (length / period)
    dry = depth <= 0
    slow = numbers(length, np.maximum(depth, high / 2)) / turn
    ring, plane = _edges(slow, dry, cell, way, deep)
    time, cost = ring.copy(), np.pad(slow * cell, 1, mode="edge")
    free, land = np.ones(time.shape, bool), np.pad(dry, 1, mode="edge")
    if known is not None:
        there = np.pad(np.isfinite(known) & ~dry, 1)
        time[there] = (np.pad(np.where(np.isfinite(known), known, 0), 1) + plane)[there]
        free &= ~there
    time = settle(time, np.where(land, np.inf, cost), free)
    # On land and in pools nobody comes to: as from the nearest water. A picture is read between its points.
    time = settle(time, cost, ~np.isfinite(time))
    out = (time - plane)[1:-1, 1:-1]
    if not np.isfinite(out).all(): raise Calm
    return np.maximum(out, 0), dry


def bed(folder, level, cell):
    """The ground of a stretch: metres of water around each point, 0 where most of it is land, and where that lies."""
    head = json.loads((folder / "town/town.json").read_text()).get("land")
    if head is None: raise SystemExit(f"{folder}/town has no ground")
    y, _ = unpack(head, (folder / "town" / head["file"]).read_bytes())
    step = max(round(cell / head["cell"]), 1)
    # The mean of a square with the point in its middle: those on its edge count half.
    part = np.ones(step + 1) if step % 2 == 0 else np.ones(step)
    if step % 2 == 0: part[[0, -1]] = 0.5
    def around(v):
        for axis in (0, 1): v = ndimage.convolve1d(v, part / part.sum(), axis=axis, mode="nearest")
        return v[::step, ::step]
    wet = around((y < level).astype(float))
    return np.where(wet < 0.5, 0, around(np.maximum(level - y, 0.0))), {"x": head["x"], "z": head["z"], "cell": step * head["cell"]}


def write(folder, sea, out, dry, where):
    # How late it would be far inland nobody asks.
    if (~dry).any(): out = np.minimum(out, out[~dry].max() + 5)
    out = np.rint(out / FINE) * FINE
    raw = out.astype("<f4").tobytes()
    (folder / "swell.bin").write_bytes(zlib.compress(raw, 9))
    row = {"version": 1, "about": "Seconds by which the swell comes later than over deep water: tools/landscape/swell.py", "way": sea["way"], "length": sea["length"], "swell": sea["swell"], "level": sea["level"],
        **where, "columns": out.shape[1], "rows": out.shape[0], "bytes": len(raw)}
    (folder / "swell.json").write_text(json.dumps(row, indent=1) + "\n")
    return f"{folder.name}: {out.shape[1]} by {out.shape[0]} points {where['cell']:g} m apart, up to {out.max():.0f} s late, {(folder / 'swell.bin').stat().st_size / 1e6:.2f} MB"


def swell(sea, folder, cell=8.0):
    depth, where = bed(folder, sea["level"], cell)
    if not (depth > 0).any(): return f"{folder.name}: no water"
    try: out, dry = late(depth, where["cell"], sea["way"], sea["length"], sea["swell"])
    except Calm: raise SystemExit(f"No swell comes into {folder.name}: it meets nothing but land at the side that it runs from")
    return write(folder, sea, out, dry, where)


def before_line(one, two):
    """What lies on the side of `one` of the line between two grounds, west, north, east, south, each as [west, north, east, south]. Without a common line its own ground."""
    for side in range(4):
        # The other one's opposite side, and along the line they have to touch.
        across = 1 - side % 2
        if abs(one[side] - two[(side + 2) % 4]) < 1e-6 and min(one[across + 2], two[across + 2]) > max(one[across], two[across]):
            return [one[k] if k == side else math.inf * (-1 if k < 2 else 1) for k in range(4)]
    return one


def road(sea, rows, shelf, cell=8.0):
    """All stretches one after another, as the swell runs along them."""
    rows = [r for r in rows if (shelf / r["id"] / "town/town.json").exists()]
    if len(rows) > 1 and np.dot(np.subtract(rows[-1]["at"], rows[0]["at"]), sea["way"]) < 0: rows = rows[::-1]
    told, last = [], None
    for row in rows:
        folder = shelf / row["id"]
        depth, where = bed(folder, sea["level"], cell)
        for old in ("swell.json", "swell.bin"): (folder / old).unlink(missing_ok=True)
        if not (depth > 0).any():
            told.append(f"{row['id']}: no water")
            last = None
            continue
        own = [v + row["at"][k % 2] for k, v in enumerate(row["own"])]
        corner = [where["x"] + row["at"][0], where["z"] + row["at"][1]]
        known = None
        if last:
            off = [(corner[k] - last["corner"][k]) / where["cell"] for k in (0, 1)]
            if where["cell"] != last["cell"] or any(abs(v - round(v)) > 1e-6 for v in off): raise SystemExit(f"The points of {row['id']} and of the stretch before it do not fall together: use another --cell")
            known, theirs = np.full(depth.shape, np.nan), last["out"]
            i, j = round(off[0]), round(off[1])
            x, z = (np.arange(n) * where["cell"] + c for n, c in zip(depth.shape[::-1], corner))
            # All of its map up to the line that both share, since the sea is cut along that as far as one sees, and a point beyond: the line may run between two.
            a, b, c, d = np.array(before_line(last["own"], own)) + np.array([-1, -1, 1, 1]) * where["cell"]
            xs = np.flatnonzero((x >= a) & (x <= c) & (np.arange(len(x)) + i >= 0) & (np.arange(len(x)) + i < theirs.shape[1]))
            zs = np.flatnonzero((z >= b) & (z <= d) & (np.arange(len(z)) + j >= 0) & (np.arange(len(z)) + j < theirs.shape[0]))
            if len(xs) and len(zs):
                got = theirs[np.ix_(zs + j, xs + i)]
                known[np.ix_(zs, xs)] = np.where(last["dry"][np.ix_(zs + j, xs + i)], np.nan, got)
        try: out, dry = late(depth, where["cell"], sea["way"], sea["length"], sea["swell"], known)
        except Calm:
            told.append(f"{row['id']}: no swell comes in, its waves run straight")
            last = None
            continue
        last = {"corner": corner, "cell": where["cell"], "out": out, "dry": dry, "own": own}
        told.append(write(folder, sea, out, dry, where))
    return told


if __name__ == "__main__":
    args = sys.argv[1:]
    cell = 8.0
    if "--cell" in args:
        k = args.index("--cell")
        cell = float(args[k + 1])
        del args[k:k + 2]
    if len(args) not in (2, 3): raise SystemExit(__doc__)
    sea = json.loads(Path(args[0]).read_text())["sea"]
    if len(args) == 2: print(swell(sea, Path(args[1]), cell))
    else: print("\n".join(road(sea, json.loads(Path(args[1]).read_text()), Path(args[2]), cell)))
