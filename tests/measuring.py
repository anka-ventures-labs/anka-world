"""Surfaces and furniture that fits, against slow and separately written answers.

python3 tests/measuring.py WORK     writes WORK/measuring.json and .bin for the Godot test
"""

import json
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from measuring import pack, reduce  # noqa: E402


# ---------- shapes ----------


def sheet(corner, u, v, cell=0.1):
    """A rectangle drawn as a grid of small ones, two triangles each, as a baked room has them."""
    corner, u, v = (np.array(a, float) for a in (corner, u, v))
    n, m = (max(1, round(np.linalg.norm(a) / cell)) for a in (u, v))
    at = lambda i, j: corner + u * i / n + v * j / m  # noqa: E731
    return np.array([t for i in range(n) for j in range(m) for t in
                     ([at(i, j), at(i + 1, j), at(i + 1, j + 1)], [at(i, j), at(i + 1, j + 1), at(i, j + 1)])])  # fmt: skip


def box(low, high, cell=0.1):
    (a, b, c), (d, e, f) = low, high
    x, y, z = (d - a, 0, 0), (0, e - b, 0), (0, 0, f - c)
    return np.concatenate([sheet((a, b, c), x, z, cell), sheet((a, e, c), x, z, cell), sheet((a, b, c), x, y, cell), sheet((a, b, f), x, y, cell),
                           sheet((a, b, c), y, z, cell), sheet((d, b, c), y, z, cell)])  # fmt: skip


def about_y(t, turn, move=(0, 0, 0), scale=1.0):
    """What a Godot node with this rotation, scale and place does to its points."""
    c, s = math.cos(turn), math.sin(turn)
    return np.asarray(t) * scale @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + move


def ball(at, r):
    p = lambda i, j: (math.sin(math.pi * i / 12) * math.cos(math.tau * j / 24), math.cos(math.pi * i / 12), math.sin(math.pi * i / 12) * math.sin(math.tau * j / 24))  # noqa: E731, E501
    return np.array(at) + r * np.array([t for i in range(12) for j in range(24) for t in ([p(i, j), p(i + 1, j), p(i + 1, j + 1)], [p(i, j), p(i + 1, j + 1), p(i, j + 1)])])


def cast(o, d, t):
    """Distance along a ray to the nearest of many triangles, by Moeller and Trumbore."""
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    with np.errstate(all="ignore"):
        s = o - t[:, 0]
        u = (s * p).sum(1) / det
        q = np.cross(s, e1)
        v = (q @ d) / det
        w = (e2 * q).sum(1) / det
        hit = (abs(det) > 1e-14) & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (w > 1e-6)
    return np.where(hit, w, np.inf)


# ---------- two places ----------


def places():
    """node: (owner, glass, triangles in the node, turn, place, scale of the node)."""
    still = (0.0, (0, 0, 0), 1.0)
    flat = box((0, 0, 0), (4, 2.7, 3))
    room = [
        ("shell", "", False, flat, *still),
        ("shell", "table", False, box((1, 0, 1), (2, 0.75, 1.6)), *still),
        ("cabinet", "cabinet", False, box((-0.4, 0, -0.2), (0.4, 1.8, 0.2)), 0.5, (3.2, 0, 0.7), 1.0),
        ("lamp", "lamp", False, ball((0, 0, 0), 0.5), 0.0, (2, 2.2, 2), 0.4),
        ("pane", "", True, sheet((0.02, 0.9, 1), (0, 0, 1), (0, 1, 0)), *still),
    ]
    c, s = math.cos(0.7), math.sin(0.7)
    yard = [
        ("ground", "", False, np.concatenate([sheet((-9, 0, -9), (8, 0, 0), (0, 0, 9), 1), sheet((-1, 0.3, -9), (6, 0, 0), (0, 0, 9), 1), sheet((-1, 0, -9), (0, 0.3, 0), (0, 0, 9), 1)]), *still),
        # A wall in its true direction within the node, so nothing in the numbers lies along an axis.
        ("ground", "wall", False, sheet((-7, 0, -7), (4 * c, 0, 4 * s), (0, 2, 0), 5), *still),
        ("ground", "wall", False, sheet((-7, 0, -7), (3, 0, 0), (0, 2, 0), 5), *still),
        ("gate", "gate", False, box((0, 0, -0.03), (1.2, 1.4, 0.03), 0.4), 2.2, (-3, 0, -2), 1.0),
        ("gate", "ball", False, ball((1.2, 1.5, 0), 0.12), 2.2, (-3, 0, -2), 1.0),
        ("ground", "ramp", False, sheet((2, 0.3, -3), (0, 0, 2), (1, 1.5, 0), 2), *still),
        ("ground", "shelf", False, sheet((2, 1, -6), (2, 0, 0), (0, 0, 1)), *still),
        ("ground", "", True, sheet((4, 0.3, -8), (0, 0, 2), (0, 1, 0)), *still),
    ]  # fmt: skip
    return dict(room=(room, (0.5, 0.2, 0.2), (3.5, 2.5, 2.8)), yard=(yard, (-8, 0.4, -8), (4, 2.2, -1)))


def pointing(name, parts, low, high, count):
    seen = [(node, owner, glass, about_y(t, turn, at, scale)) for node, owner, glass, t, turn, at, scale in parts]
    data, index = pack([(node, owner, glass, t) for node, owner, glass, t, *_ in parts])
    drawn = sum(len(p[3]) for p in parts)
    kept = len(data) // 36
    assert kept < drawn * dict(room=0.05, yard=0.3)[name], f"{name}: {kept} of {drawn} triangles"
    soup = np.frombuffer(data, "<f4").reshape(-1, 3, 3)
    where = {node: (turn, at, scale) for node, *_, turn, at, scale in parts}
    r = random.Random(name)
    rays = []
    while len(rays) < count:
        o = np.array([r.uniform(a, b) for a, b in zip(low, high)])
        d = np.array([r.gauss(0, 1) for _ in range(3)])
        d /= np.linalg.norm(d)
        spans = [cast(o, d, t).min() for *_, t in seen]
        k = int(np.argmin(spans))
        if not np.isfinite(spans[k]):
            continue
        near = sorted(spans)[1] - spans[k]
        after = min(cast(o, d, about_y(soup[c["first"] // 3 : (c["first"] + c["count"]) // 3], *where[c["node"]])).min() for c in index["chunks"])
        round_ = seen[k][1] in ("lamp", "ball")
        # Along a face, a rounding of 0.1 mm moves the hit by more than that.
        t = seen[k][3][int(cast(o, d, seen[k][3]).argmin())]
        n = np.cross(t[1] - t[0], t[2] - t[0])
        slack = 0.015 if round_ else 0.0002 + 0.0002 / max(0.01, abs(n @ d) / np.linalg.norm(n))
        if near > 0.03 and abs(after - spans[k]) > slack and not graze(seen, o, d, spans[k]):
            raise AssertionError(f"{name}: {after} instead of {spans[k]} at {seen[k][:2]}")
        if near > 0.03 and not graze(seen, o, d, spans[k]):
            rays.append(dict(o=o.tolist(), d=d.tolist(), distance=float(spans[k]), owner=seen[k][1], node=seen[k][0], glass=seen[k][2], slack=slack, normal=None if round_ else (-np.sign(n @ d) * n / np.linalg.norm(n)).tolist()))
    return dict(index=index, rays=rays, nodes={n: dict(turn=t, at=a, scale=s) for n, (t, a, s) in where.items()}), data


def graze(seen, o, d, span):
    """A ray along an edge: a hair beside it the answer is another."""
    side = np.cross(d, [0.3, 0.5, 0.8])
    side /= np.linalg.norm(side)
    up = np.cross(d, side)
    for n in range(8):
        shift = 0.02 * (math.cos(n * math.pi / 4) * side + math.sin(n * math.pi / 4) * up)
        if abs(min(cast(o + shift, d, t).min() for *_, t in seen) - span) > 0.1 * span + 0.05:
            return True
    return False


def halves():
    area = lambda t: np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2  # noqa: E731
    # One half of a cell drawn twice is not the whole cell. Triangles without area are dropped.
    t = np.array([[[0, 0, 0], [1, 0, 0], [1, 0, 1]]], float)
    r = reduce(np.concatenate([t, t]))
    assert np.isinf(cast(np.array([0.2, 1, 0.8]), np.array([0.0, -1, 0]), r)).all() and np.isfinite(cast(np.array([0.8, 1, 0.2]), np.array([0.0, -1, 0]), r)).any()
    assert len(reduce(np.zeros((3, 3, 3)))) == 0 and pack([("a", "", False, np.zeros((1, 3, 3)))])[0] == b""
    # Nor are two halves that lie over each other, though they have all four corners and its area.
    r = reduce(np.array([[[0, 0, 0], [1, 0, 0], [1, 0, 1]], [[0, 0, 0], [1, 0, 0], [0, 0, 1]]], float))
    assert np.isinf(cast(np.array([0.5, 1, 0.9]), np.array([0.0, -1, 0]), r)).all() and np.isfinite(cast(np.array([0.5, 1, 0.1]), np.array([0.0, -1, 0]), r)).any()
    # Nor a half and a sliver that ends in the middle of the far side.
    r = reduce(np.array([[[0, 0, 0], [1, 0, 0], [1, 0, 1]], [[0, 0, 0], [1, 0, 1], [0.5, 0, 1]]], float))
    assert np.isinf(cast(np.array([0.1, 1, 0.9]), np.array([0.0, -1, 0]), r)).all()
    # What is round and fine becomes coarser, by less than a cell of the grid.
    r = np.linalg.norm(reduce(ball((0, 0, 0), 0.12)).reshape(-1, 3), axis=1)
    assert len(r) < 0.8 * 3 * 576 and r.min() > 0.118 and r.max() < 0.1201, (len(r), r.min(), r.max())
    # A triangle without area does no harm to the rest.
    assert len(reduce(np.concatenate([t, np.zeros((1, 3, 3))]))) == 1
    # What only nearly follows an axis keeps its slant: 2 cm on 2 m.
    r = reduce(np.array([[[0, 0, 0], [2, 0, 0.02], [2, 1, 0.02]], [[0, 0, 0], [2, 1, 0.02], [0, 1, 0]]], float))
    assert abs(cast(np.array([0.1, 0.5, 1]), np.array([0.0, 0, -1]), r).min() - 0.999) < 1e-9
    # The order of the triangles does not matter, and no thin part vanishes.
    strip = sheet((0, 0, 0), (0.1, 0, 0), (0, 0, 0.008), 0.05)
    assert len(strip) == 4 and all(abs(area(reduce(strip[list(o)])) - 8e-4) < 1e-9 for o in ([0, 1, 2, 3], [0, 2, 1, 3], [3, 0, 1, 2], [1, 3, 2, 0]))
    for k in range(6):
        turn, tip = 0.4 * k, 0.3 + 0.2 * k
        along = np.array([math.cos(turn) * math.sin(tip), math.cos(tip), math.sin(turn) * math.sin(tip)])
        u = np.cross(along, [0.3, 0.1, 0.9])
        u /= np.linalg.norm(u)
        v = np.cross(along, u)
        ring = [0.003 * (math.cos(n * math.pi / 3) * u + math.sin(n * math.pi / 3) * v) for n in range(7)]
        rod = np.array([t for a, b in zip(ring, ring[1:]) for n in range(12) for c, d in [(along * n / 20, along * (n + 1) / 20)] for t in ([a + c, b + c, b + d], [a + c, b + d, a + d])])
        out = reduce(rod)
        for n in range(1, 24):
            look = math.cos(n) * u + math.sin(n) * v
            assert np.isfinite(cast(along * n / 40 - look, look, out).min()), f"through a rod of 6 mm at {n}, {k}"
    # What is finer than the grid all over, such as a small ball, still becomes few triangles.
    assert len(reduce(ball((0, 0, 0), 0.02))) < 100
    # Two slats in one block of the grid, each on its own.
    slat = lambda c: sheet((c, 0, c), (0.006, 0, 0.006), (0, 0.1, 0), 1)  # noqa: E731
    assert abs(area(reduce(np.concatenate([slat(0.004), slat(0.077)]))) - area(slat(0)) * 2) < 1e-9
    # A sliver beside half a cell is not the other half.
    r = reduce(np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 0, 0], [1, 1, 0], [0.999995, 1, 0]]], float))
    assert np.isinf(cast(np.array([0.8, 0.7, 1]), np.array([0.0, 0, -1]), r)).all()
    # The two faces of a thin board that follows no axis stay where they are.
    board = np.concatenate([sheet((0, 0, 0), (0.6, 0, 0.8), (0, 2, 0), 5), sheet((-0.0064, 0, 0.0048), (0.6, 0, 0.8), (0, 2, 0), 5)])
    assert np.array_equal(np.unique(reduce(board).reshape(-1, 3), axis=0), np.unique(board.reshape(-1, 3), axis=0))
    # An L of cells becomes a few rectangles over exactly the same floor.
    ell = np.concatenate([sheet((0, 0.3, 0), (0.8, 0, 0), (0, 0, 0.9)), sheet((0.8, 0.3, 0), (0.4, 0, 0), (0, 0, 0.4))])
    out = reduce(ell)
    assert len(out) <= 6 and abs(area(out) - area(ell)) < 1e-9 and (out[..., 1] == 0.3).all()


def clutter(seed, count):
    """Heaps of small and thin things, some drawn finely, turned anyhow. Whatever the drawn heap
    shows of itself must be found again, but for one ray in a hundred: a thin bar at an angle may become a ribbon."""
    r = random.Random(seed)
    asked = missed = 0
    for _ in range(count):
        parts = []
        for _ in range(r.randint(2, 6)):
            size = [r.choice((0.004, 0.01, 0.05, 0.3)) * r.uniform(0.7, 1.3) for _ in range(3)]
            t = box([-v / 2 for v in size], [v / 2 for v in size], r.choice((0.02, 0.1, 1)))
            q, _ = np.linalg.qr(np.array([[r.gauss(0, 1) for _ in range(3)] for _ in range(3)]))
            parts.append((t if r.random() < 0.3 else t @ q.T) + [r.uniform(0, 0.3) for _ in range(3)])
        t = np.concatenate(parts)
        t = t[r.sample(range(len(t)), len(t))]
        out = reduce(t)
        for _ in range(25):
            aim = t[r.randrange(len(t))].mean(0)
            d = np.array([r.gauss(0, 1) for _ in range(3)])
            d /= np.linalg.norm(d)
            before, after = cast(aim - 2 * d, d, t).min(), cast(aim - 2 * d, d, out).min()
            side = np.cross(d, [0.3, 0.5, 0.8])
            side /= np.linalg.norm(side)
            up = np.cross(d, side)
            around = [cast(aim - 2 * d + 0.017 * (math.cos(k) * side + math.sin(k) * up), d, t).min() for k in range(7)]
            if np.isfinite(around).all() and max(around) - min(around) < 0.05:
                asked += 1
                missed += abs(after - before) > 0.05
        # Every corner that is left was near one that was there.
        assert max(np.linalg.norm(t.reshape(-1, 3) - p, axis=1).min() for p in np.unique(out.reshape(-1, 3), axis=0)) < 0.028
    assert asked > 3 * count and missed <= 0.01 * asked, f"{missed} of {asked} rays go through small things"


# ---------- furniture ----------


def covers(b, x, z, grow=0.0):
    """Which points lie in a turned box, seen from above."""
    c, s = math.cos(b.get("rotation", 0.0)), math.sin(b.get("rotation", 0.0))
    dx, dz = x - b["at"][0], z - b["at"][2]
    return (abs(c * dx - s * dz) < b["size"][0] / 2 + grow) & (abs(s * dx + c * dz) < b["size"][2] / 2 + grow)


def grid(x0, x1, z0, z1, cell=0.02):
    return np.meshgrid(np.linspace(x0, x1, math.ceil((x1 - x0) / cell) + 1), np.linspace(z0, z1, math.ceil((z1 - z0) / cell) + 1))


def height(w, x, z):
    y = np.full(np.shape(x), np.nan)
    for f in w["floors"]:
        y[(x >= f["min_x"]) & (x <= f["max_x"]) & (z >= f["min_z"]) & (z <= f["max_z"])] = f["y"]
    return y


def answer(w, piece, at, quarter, slack):
    """The verdict from points 2 cm apart, for a piece that is larger by ``slack`` on each side."""
    y0 = float(height(w, np.array(at[0]), np.array(at[1])))
    if math.isnan(y0):
        return "no", "floor"
    a, b = (piece["size"][::-1] if quarter % 2 else piece["size"])
    x0, x1, z0, z1 = at[0] - a / 2 - slack, at[0] + a / 2 + slack, at[1] - b / 2 - slack, at[1] + b / 2 + slack
    if piece["height"] + 0.02 > w["ceiling"]:
        return "no", "headroom"
    x, z = grid(x0, x1, z0, z1)
    inside = lambda t, low, high: t["at"][1] + t["size"][1] / 2 > low + 0.03 and t["at"][1] - t["size"][1] / 2 < high  # noqa: E731
    for t in w["things"]:
        if inside(t, y0, y0 + piece["height"] + 0.02) and covers(t, x, z).any():
            return "no", "headroom" if t["at"][1] - t["size"][1] / 2 > y0 + 0.3 else "taken"
    if not (abs(height(w, x, z) - y0) < 0.005).all():
        return "no", "floor"
    for d in w["doors"]:
        for k in range(181):
            turn = d["angle"] * k / 180
            dx, dz = d["at"][0] - d["pivot"][0], d["at"][2] - d["pivot"][2]
            c, s = math.cos(turn), math.sin(turn)
            if covers(dict(at=[d["pivot"][0] + c * dx + s * dz, 0, d["pivot"][2] - s * dx + c * dz], size=d["size"], rotation=turn), x, z, 0.01).any():
                return "no", "door"
    for p in w["panels"]:
        for k in range(101):
            if covers(dict(p, at=[p["at"][0] + p["along"][0] * k / 100, 0, p["at"][2] + p["along"][2] * k / 100]), x, z).any():
                return "no", "door"
    # On foot: 5 cm cells, everything grown by the body.
    gx, gz = np.meshgrid(np.arange(-1, 6.0001, 0.05), np.arange(-1, 6.0001, 0.05))
    y = height(w, gx, gz)
    for t in w["things"]:
        foot, top = t["at"][1] - t["size"][1] / 2, t["at"][1] + t["size"][1] / 2
        y[covers(t, gx, gz, 0.184) & (foot < y + 1.9) & (top > y + 0.03)] = np.nan
    # In at the nearest place to stand on the level of the entrance, if the piece leaves it free.
    level = float(height(w, np.array(w["entrance"][0]), np.array(w["entrance"][2])))
    away = np.where(~(abs(y - level) < 0.005), 9, np.hypot(gx - w["entrance"][0], gz - w["entrance"][2]))
    y[(gx > x0 - 0.184) & (gx < x1 + 0.184) & (gz > z0 - 0.184) & (gz < z1 + 0.184)] = np.nan
    seen = ~np.isnan(y) & (away == away.min()) & (away < 1) & (w["ceiling"] >= 1.9)
    while True:
        more = seen.copy()
        for axis in (0, 1):
            step = abs(np.diff(y, axis=axis)) <= 0.2001
            first, second = (slice(None, -1), slice(1, None))
            i, j = ((first, slice(None)), (second, slice(None))) if axis == 0 else ((slice(None), first), (slice(None), second))
            more[j] |= seen[i] & step
            more[i] |= seen[j] & step
        if (more == seen).all():
            break
        seen = more
    for side in piece["access"]:
        sx, sz = {"front": (0, 1), "back": (0, -1), "left": (-1, 0), "right": (1, 0)}[side]
        for _ in range(quarter):
            sx, sz = sz, -sx
        d = piece["clearance"]
        x_, z_ = grid(x0 if sx == 0 else (x1 if sx > 0 else x0 - d), x1 if sx == 0 else (x1 + d if sx > 0 else x0), z0 if sz == 0 else (z1 if sz > 0 else z0 - d), z1 if sz == 0 else (z1 + d if sz > 0 else z0))
        if not (abs(height(w, x_, z_) - y0) < 0.005).all() or any(inside(t, y0, y0 + 1.9) and covers(t, x_, z_).any() for t in w["things"]):
            continue
        # Before the middle of that side, as far off as a body needs, in one of the four cells around.
        off = max(d / 2, 0.189)
        gx, gz = ((at[0] + sx * (a / 2 + slack + off) + 1) / 0.05, (at[1] + sz * (b / 2 + slack + off) + 1) / 0.05)
        if any(seen[j, i] for i in (math.floor(gx), math.ceil(gx)) for j in (math.floor(gz), math.ceil(gz)) if max(i, j) < 141):
            return "fits", ""
    return "tight", "access"


def furniture(count):
    r = random.Random(7)
    worlds, found = [], {}
    while min([found.get(k, 0) for k in ("fits", "access", "taken", "floor", "door", "headroom")]) < count:
        split = r.uniform(1.5, 3.5)
        w = dict(floors=[dict(min_x=0, max_x=split, min_z=0, max_z=5, y=0), dict(min_x=split, max_x=5, min_z=0, max_z=5, y=r.choice((0, 0, 0.15, 0.4)))],
                 ceiling=r.choice((2.7, 2.7, 1.0)), entrance=[r.uniform(0.2, 4.8), 0, r.uniform(0.2, 1)], things=[], doors=[], panels=[])  # fmt: skip
        for _ in range(r.randint(0, 5)):
            foot = r.choice((0, 0, 0, 1.0, 2.2))
            tall = r.uniform(0.2, 1.5)
            w["things"].append(dict(at=[r.uniform(0, 5), foot + tall / 2, r.uniform(0, 5)], size=[r.uniform(0.05, 1.5), tall, r.uniform(0.1, 1.5)], rotation=r.choice((0, r.uniform(-3, 3)))))
        wide = r.uniform(0.6, 1)
        p = [r.uniform(1, 4), 0, r.uniform(1, 4)]
        w["doors"].append(dict(pivot=p, at=[p[0] + wide / 2, 1, p[2]], size=[wide, 2, 0.04], angle=r.choice((-1, 1)) * r.uniform(1, 2)))
        turn = r.choice((0, math.pi / 2, r.uniform(0, 3)))
        w["panels"].append(dict(at=[r.uniform(0, 4), 1, r.uniform(0, 4)], size=[0.8, 2, 0.06], rotation=turn, along=[0.8 * math.cos(turn), 0, -0.8 * math.sin(turn)]))
        tries = []
        for _ in range(12):
            piece = dict(size=[r.uniform(0.4, 2), r.uniform(0.4, 2)], height=r.uniform(0.4, 1.2), clearance=r.uniform(0.05, 0.8), access=r.choice((["front"], ["left", "right"], ["back"])))
            at, quarter = [r.uniform(-0.2, 5), r.uniform(-0.2, 5)], r.randint(0, 3)
            answers = {answer(w, piece, at, quarter, s) for s in (-0.025, -0.01, 0, 0.01, 0.025)}
            if len(answers) == 1:
                (state, reason) = answers.pop()
                found[reason or state] = found.get(reason or state, 0) + 1
                tries.append(dict(piece=piece, at=at, quarter=quarter, state=state, reason=reason))
        worlds.append(dict(w, tries=tries))
    return worlds, found


if __name__ == "__main__":
    work = Path(sys.argv[1])
    with np.errstate(all="raise"):
        halves()
    clutter(1, 120)
    out, blob = {}, b""
    for name, (parts, low, high) in places().items():
        out[name], data = pointing(name, parts, low, high, 150)
        (work / f"measuring_{name}.bin").write_bytes(data)
    out["furniture"], found = furniture(12)
    (work / "measuring.json").write_text(json.dumps(out))
    print(f"PASS measuring surfaces: a room and a yard, {sum(found.values())} pieces of furniture judged by points")
