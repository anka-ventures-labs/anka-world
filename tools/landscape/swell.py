"""How a swell bends along a coast: python3 -m tools.landscape.swell SEA.json STRETCH            one alone
                                        python3 -m tools.landscape.swell SEA.json ROAD.json FOLDER   all stretches of a road that are there

A wave slows down where it gets shallow, so the end of a crest that comes near the shore first falls behind and the crest turns: it runs onto nearly every beach from in front, whatever way it had
out at sea, closes up, and goes round rocks. Drawn as a plane wave it would run along a coast in stripes. This reckons for every place how much later the crests come there than they would over deep
water, out of the bed that STRETCH/town/land.bin has, and writes STRETCH/swell.json and swell.bin for onward/stretch.gd and water/sea.gd.

SEA.json has "sea", as a place's data for onward/stretch.gd: "level", "way" [x, z] that the swell runs out at sea, "length" from crest to crest there and "swell", its height, in metres.
ROAD.json is the list of onward.py. Along a road all stretches are one sea: each goes on from what the others have found, again and again until nowhere anything comes earlier, so no crest breaks off
where one ends. After one of them has changed do all of them again.
--cell 8    metres between two points

It is the first arrival after Fermat, the eikonal equation with the speed of linear waves of that one period, solved by sweeping. Land stops a wave. What it leaves out: how waves gather behind a shoal
and spread behind a rock, currents, and waves thrown back by a cliff. Where the water is shallower than half the height of a wave, a broken one runs on as fast as in that depth. The swell comes in as
over deep water through the side of the survey that it meets most squarely, so let that lie well out at sea: that side is another one when `way` turns past 45 degrees. Beside the other one it comes
through, the bed is taken to go on as it is at the edge.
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


def _edges(ring, slow, land, open_, plane, cell, way, deep):
    """Lets the swell into `ring`, the outermost points around a ground, where they are `open_`, which means that no other ground knows more. The others keep what those have found."""
    # Turned so that it comes from the first row and the first column, most of all through the first column.
    flip = (slice(None, None, -1 if way[1] < 0 else 1), slice(None, None, -1 if way[0] < 0 else 1))
    views = [v[flip] for v in (ring, plane, slow, land, open_)]
    squarely, beside = abs(way[0]), abs(way[1])
    if squarely < beside: views, squarely, beside = [v.T for v in views], beside, squarely
    r, p, s, land, open_ = views
    r[:, 0] = np.where(open_[:, 0], np.where(land[:, 0], np.inf, p[:, 0]), r[:, 0])
    if beside == 0: return
    # Over a bed that is the same all along, a crest keeps its speed along it: Snell. So the rest of its slowness runs away from the first column, or from where another ground ends, up to the first land.
    run = np.sqrt(np.maximum(s[0] ** 2 - (deep * beside) ** 2, 0)) * cell
    for k in range(1, r.shape[1]):
        if open_[0, k]: r[0, k] = np.inf if land[0, k] else r[0, k - 1] + run[k]


def reach(grounds, cell, way, length, high):
    """Seconds by which the crests come later than over deep water, on several grounds that are one sea: [(depth, (row, column) of its first point)], a depth of 0 on land. Where grounds lie over each
    other they have to be the same. Infinity on all of a ground to which no swell finds a way, not even over land from the next one."""
    way = np.array(way, float) / math.hypot(*way)
    period = math.sqrt(2 * math.pi * length / G)
    turn, deep = 2 * math.pi / period, 1 / (length / period)
    sizes = [d.shape for d, _ in grounds]
    # Each with a ring around it. `near`: which others cover a part of that, and which.
    near = [[] for _ in grounds]
    for a, (_, p) in enumerate(grounds):
        for b, (_, q) in enumerate(grounds):
            low = [max(p[k] - 1, q[k]) for k in (0, 1)]
            high_ = [min(p[k] + sizes[a][k] + 1, q[k] + sizes[b][k]) for k in (0, 1)]
            if a != b and all(l < h for l, h in zip(low, high_)):
                near[a].append((b, tuple(slice(l - v + 1, h - v + 1) for l, h, v in zip(low, high_, p)), tuple(slice(l - v + 1, h - v + 1) for l, h, v in zip(low, high_, q))))
    slow = [np.pad(numbers(length, np.maximum(d, high / 2)) / turn, 1, mode="edge") for d, _ in grounds]
    land = [np.pad(d <= 0, 1, mode="edge") for d, _ in grounds]
    planes, opens = [], []
    for k, (d, at) in enumerate(grounds):
        z, x = np.mgrid[at[0] - 1:at[0] + d.shape[0] + 1, at[1] - 1:at[1] + d.shape[1] + 1] * cell
        planes.append(deep * (x * way[0] + z * way[1]))
        alone = np.ones(z.shape, bool)
        alone[1:-1, 1:-1] = False
        for _, mine, _ in near[k]: alone[mine] = False
        opens.append(alone)
    time = [np.full(p.shape, np.inf) for p in planes]

    def spread(cost, free, enters):
        todo = set(range(len(grounds)))
        while todo:
            for k in sorted(todo):
                todo.discard(k)
                t = time[k].copy()
                for other, mine, theirs in near[k]: t[mine] = np.minimum(t[mine], time[other][theirs])
                if enters: _edges(t, slow[k], land[k], opens[k], planes[k], cell, way, deep)
                t = settle(t, cost[k], free[k])
                earlier = t < time[k] - 1e-3
                time[k] = t
                if earlier.any(): todo |= {other for other, _, _ in near[k]}

    spread([np.where(l, np.inf, s * cell) for l, s in zip(land, slow)], [np.ones(l.shape, bool) for l in land], True)
    # On land and in pools nobody comes to: as from the nearest water. A picture is read between its points.
    spread([s * cell for s in slow], [~np.isfinite(t) for t in time], False)
    return [np.maximum(t - p, 0)[1:-1, 1:-1] for t, p in zip(time, planes)]


def late(depth, cell, way, length, high): return reach([(depth, (0, 0))], cell, way, length, high)[0]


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


def write(folder, sea, out, where):
    out = np.rint(out / FINE) * FINE
    raw = out.astype("<f4").tobytes()
    (folder / "swell.bin").write_bytes(zlib.compress(raw, 9))
    row = {"version": 1, "about": "Seconds by which the swell comes later than over deep water: tools/landscape/swell.py", "way": sea["way"], "length": sea["length"], "swell": sea["swell"], "level": sea["level"],
        **where, "columns": out.shape[1], "rows": out.shape[0], "bytes": len(raw)}
    (folder / "swell.json").write_text(json.dumps(row, indent=1) + "\n")
    return f"{folder.name}: {out.shape[1]} by {out.shape[0]} points {where['cell']:g} m apart, up to {out.max():.0f} s late, {(folder / 'swell.bin').stat().st_size / 1e6:.2f} MB"


def common(one, two):
    """0 if the line between two grounds, west, north, east, south, runs from north to south, 1 if from west to east, None if they have none."""
    for side in range(4):
        # The other one's opposite side, and along the line they have to touch.
        across = 1 - side % 2
        if abs(one[side] - two[(side + 2) % 4]) < 1e-6 and min(one[across + 2], two[across + 2]) > max(one[across], two[across]): return side % 2
    return None


def road(sea, rows, shelf, cell=8.0):
    """All stretches of a road as one sea."""
    rows = [r for r in rows if (shelf / r["id"] / "town/town.json").exists()]
    grounds, wheres = [], []
    for row in rows:
        for old in ("swell.json", "swell.bin"): (shelf / row["id"] / old).unlink(missing_ok=True)
        depth, where = bed(shelf / row["id"], sea["level"], cell)
        first = wheres[0] if wheres else where
        at = [(where[a] + row["at"][k] - first[a] - rows[0]["at"][k]) / where["cell"] for a, k in (("z", 1), ("x", 0))]
        if where["cell"] != first["cell"] or any(abs(v - round(v)) > 1e-6 for v in at): raise SystemExit(f"The points of {row['id']} and of {rows[0]['id']} do not fall together: use another --cell")
        at = tuple(map(round, at))
        # Two maps of the same water may differ by a rock. The one before is right.
        for theirs, there in grounds: _lay(depth, at, theirs, there)
        grounds.append((depth, at))
        wheres.append(where)
    if not any((d > 0).any() for d, _ in grounds): return [f"{row['id']}: no water" for row in rows]
    lates, told = reach(grounds, wheres[0]["cell"], sea["way"], sea["length"], sea["swell"]), []
    # How late it would be far inland nobody asks.
    most = max((late[d > 0].max() for (d, _), late in zip(grounds, lates) if (d > 0).any() and np.isfinite(late).all()), default=0) + 5
    lates = [np.where(np.isfinite(late), np.minimum(late, most), late) for late in lates]
    for k, (row, (depth, at), where) in enumerate(zip(rows, grounds, wheres)):
        if not (depth > 0).any(): told.append(f"{row['id']}: no water")
        elif not np.isfinite(lates[k]).all(): told.append(f"{row['id']}: no swell comes in, its waves run straight")
        else:
            # The sea is cut along the line to the next one as far as one sees, and beyond a picture its edge goes on. So along their line both pictures reach equally far.
            low, high = list(at), [a + n for a, n in zip(at, depth.shape)]
            for other in (k - 1, k + 1):
                if not 0 <= other < len(rows) or "own" not in row or not np.isfinite(lates[other]).all(): continue
                line = common(*([v + r["at"][n % 2] for n, v in enumerate(r["own"])] for r in (row, rows[other])))
                if line is None: continue
                (theirs, there) = grounds[other]
                low[line == 1], high[line == 1] = min(low[line == 1], there[line == 1]), max(high[line == 1], there[line == 1] + theirs.shape[line == 1])
            size = [b - a for a, b in zip(low, high)]
            out = np.full(size, np.nan)
            for (_, there), found in list(zip(grounds, lates))[::-1]:
                if np.isfinite(found).all(): _lay(out, low, found, there)
            # Where nobody has a map, as at the nearest point that has one.
            out = out[tuple(ndimage.distance_transform_edt(np.isnan(out), return_distances=False, return_indices=True))]
            told.append(write(shelf / row["id"], sea, out, {"x": where["x"] + (low[1] - at[1]) * where["cell"], "z": where["z"] + (low[0] - at[0]) * where["cell"], "cell": where["cell"]}))
    return told


def _lay(over, at, what, there):
    """Puts one picture onto another where both lie over each other, each with its first point at (row, column)."""
    low, high = [max(a, b) for a, b in zip(at, there)], [min(a + n, b + m) for a, n, b, m in zip(at, over.shape, there, what.shape)]
    if all(a < b for a, b in zip(low, high)):
        over[tuple(slice(a - o, b - o) for a, b, o in zip(low, high, at))] = what[tuple(slice(a - o, b - o) for a, b, o in zip(low, high, there))]


def swell(sea, folder, cell=8.0):
    """One stretch alone."""
    return road(sea, [{"id": folder.name, "at": [0, 0]}], folder.parent, cell)[0]


if __name__ == "__main__":
    args = sys.argv[1:]
    cell = 8.0
    if "--cell" in args:
        k = args.index("--cell")
        cell = float(args[k + 1])
        del args[k:k + 2]
    if len(args) not in (2, 3): raise SystemExit(__doc__)
    sea = json.loads(Path(args[0]).read_text())["sea"]
    if len(args) == 2: print(swell(sea, Path(args[1]).resolve(), cell))
    else: print("\n".join(road(sea, json.loads(Path(args[1]).read_text()), Path(args[2]), cell)))
