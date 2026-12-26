"""The bodies of real houses out of a laser survey: which boxes each is made of, how high, under what roof.

    python3 -m tools.houses.massing plan.json houses.json [--sheets FOLDER]

An outline on a map says where a house stands. The laser says the rest: a garage of one storey at the street, a house of three behind it, a
gable, a flat roof with a well in it. Every outline is cut into rectangles along its own walls, one cut at a time, wherever a cut explains the
heights better than one roof does, and every rectangle gets the roof that fits it best.

plan.json, its files named from where the plan lies:
  points    a .npz of `lidar.py`, or one with x, y, z in the place's metres (y up)
  frame     {"at": [lon, lat], "is": [x, z], "metres": [per degree east, per degree north]}, for points in degrees
  outlines  a .json list of {"ring": [[x, z], ...], "id": anything}, in the place's metres
  line      [[x, z], ...] of the street they stand on. Heights are measured from it, for a game often has it level where the real one is not
  datum     instead of a line: the height of the survey that is 0 in the place
  least     how high something has to be to be a building, 1.9
  gone      ids of outlines of houses that stand there no more
  new       {"within": [from, to], "least": m2}: also find what is on no map, so far from the street and at least so large
  keep      ids of houses with a real tower or crown on top, which would otherwise be taken for a tree or a chimney and cut off
  edges     {"within": [from, to], "high": [1.1, 4.5], "open": [[from, to], ...]}: also read the walls, gates and hedges between the houses, so far from
            the street, but none in the stretches named there, such as before a car park of the place's own
  open      [[from, to], ...] metres along the line where the place wants nothing to stand
  roofs     {"steep": 1.2, "lean": 0.5, "eave": 1.5}: the most that a roof here rises in a metre, with two slopes and with one, and its lowest eaves. Where roofs
            are low, what fits a steeper one is a bough over a flat one, or a step
  clear     metres from the line that stay free. What stands nearer moves back, and `moved` says how far

houses.json: {"houses": [{"id", "at": [x, z], "yaw", "parts": [{"box": [x0, z0, x1, z1], "roof": "flat|shed|gable|hip", "eave", "rise", "way"}], "off": metres}]}
  box   in the house's own frame: metres from `at`, x along its front. `yaw` turns that frame into the place's, about +Y
  way   a shed rises towards it, a ridge lies along it: 0 is x, 1 is z, and a shed may have 2 and 3 for the other two
  yard  with `clear`: metres of free ground from its front to there, at the left and at the right corner of the front as x runs
  off   how far the heights of the survey lie from this roof, the mean of all. What stands on a roof counts

Needs numpy, scipy and shapely.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely import affinity, ops
from shapely.geometry import LineString, Point, Polygon

CELL = 0.5
LEAST = 1.9      # lower than this is a wall, a car, a deck
NARROW = 2.5     # no part is narrower
WORTH = 3.0      # cubic metres that a cut has to put right before it is made
PITCH = (0.09, 1.2)
LEAN = 0.5       # a roof with one slope is no steeper: what looks like one is a step that has not been cut yet
EAVE = 1.5       # no roof comes down lower. What seems to is a high part beside a low one, not cut yet
RUN = 4.0        # a roof that is no longer than this is taken as flat
SEEN = (0.25, 0.7)   # the share of a house on the map, and of one that only the laser knows, where it has seen a roof and not leaves
ROOFS = ("flat", "shed", "gable", "hip")
USUAL = {"steep": PITCH[1], "lean": LEAN, "eave": EAVE}     # what `roofs` in a plan may say otherwise, for a place where no roof is as steep


def usual(plan):
    """What roofs may be here."""
    said = plan.get("roofs", {})
    if lost := said.keys() - USUAL.keys(): raise SystemExit(f"roofs says {', '.join(sorted(lost))}, and may say {', '.join(USUAL)}")
    return {**USUAL, **said}


def heading(ring):
    """The way the walls run: the angle about Y that most of an outline agrees on, within a quarter turn."""
    p = np.asarray(ring, float)
    d = np.diff(np.vstack([p, p[:1]]), axis=0)
    long = np.hypot(*d.T)
    a = np.arctan2(-d[:, 1], d[:, 0])
    return float(np.angle((long * np.exp(4j * a)).sum()) / 4)


def agreed(walls):
    """How far walls, each given as its way and length, run along or square to each other, from 0 to 1, and how long they are together."""
    d = np.asarray(walls, float)
    long = np.hypot(*d.T)
    return abs((long * np.exp(4j * np.arctan2(-d[:, 1], d[:, 0]))).sum()) / max(long.sum(), 1e-9), float(long.sum())


def wings(ring, bent=0.93, least=40.0, deep=4):
    """An outline whose walls do not all run one way, as an inn with two wings around its yard, cut where it bends: rings, the largest first. Each then gets its own
    frame, for a wing in the frame of another one becomes a staircase. An outline that no single cut makes much straighter stays whole."""
    shape = Polygon(ring)
    if not deep or not shape.is_valid or shape.area < 2 * least: return [np.asarray(ring, float)]
    own = np.asarray(shapely.geometry.polygon.orient(shape).exterior.coords[:-1])
    if agreed(np.roll(own, -1, 0) - own)[0] >= bent: return [np.asarray(ring, float)]
    n, far = len(own), np.hypot(*(own.max(0) - own.min(0)))
    same, long = agreed(np.roll(own, -1, 0) - own)
    now, best = (1 - same) * long, None
    turn = lambda i: np.cross(np.append(own[i] - own[i - 1], 0), np.append(own[(i + 1) % n] - own[i], 0))[2]
    for i in range(n):
        # Only from a corner that points into the house, on along one of its walls or over to another corner.
        if turn(i) >= -1e-9: continue
        ways = [own[i] - own[i - 1], own[i] - own[(i + 1) % n]] + [own[j] - own[i] for j in range(n) if j not in (i, (i + 1) % n, (i - 1) % n)]
        for w, way in enumerate(ways):
            way = way / max(np.hypot(*way), 1e-9)
            pieces = [g for g in ops.split(shape, LineString([own[i] - way * 1e-6, own[i] + way * (far if w < 2 else np.hypot(*ways[w]) + 1e-6)])).geoms if g.area > 1e-6]
            if len(pieces) != 2 or min(g.area for g in pieces) < least: continue
            # The cut itself is no wall and says nothing.
            cost = 0.0
            for g in pieces:
                p = np.asarray(g.exterior.coords)
                walls = [k for k in range(len(p) - 1) if shape.exterior.distance(Point((p[k] + p[k + 1]) / 2)) < 0.01]
                same, long = agreed(p[[k + 1 for k in walls]] - p[walls])
                cost += (1 - same) * long
            if best is None or cost < best[0]: best = (cost, pieces)
    if best is None or best[0] > 0.5 * now: return [np.asarray(ring, float)]
    out = [r for g in best[1] for r in wings(g.exterior.coords[:-1], bent, least, deep - 1)]
    return sorted(out, key=lambda r: -Polygon(r).area)


def basis(yaw):
    """The place's directions of a frame's x and z."""
    return np.array([[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]])


def _fits(h, x, z, roofs=USUAL):
    """What each roof makes of these heights: [(squares left over, roof, way, eave, rise)]. x and z run from the middle of the rectangle."""
    n = h.size
    mean = h.mean()
    out = [(float(((h - mean) ** 2).sum()), "flat", 0, float(mean), 0.0)]
    a, b = np.abs(x).max() + CELL / 2, np.abs(z).max() + CELL / 2
    dx, dz = a - np.abs(x), b - np.abs(z)
    # A roof that grows with this over the rectangle, and how far it grows from eave to top.
    for f, roof, way, run in ((x + a, "shed", 0, 2 * a), (z + b, "shed", 1, 2 * b), (dz, "gable", 0, b), (dx, "gable", 1, a),
                              (np.minimum(dx, dz), "hip", 0 if a >= b else 1, min(a, b))):
        if 2 * (a if roof == "shed" and way == 0 else b if roof == "shed" else min(a, b)) < RUN: continue
        m = f.mean()
        var = ((f - m) ** 2).sum()
        if var < 1e-6: continue
        slope = float(((f - m) * (h - mean)).sum() / var)
        if roof == "shed" and slope < 0: turned, up = way + 2, -slope
        else: turned, up = way, slope
        if not PITCH[0] <= up <= roofs["lean" if roof == "shed" else "steep"]: continue
        left = float(((h - mean - slope * (f - m)) ** 2).sum())
        low = mean - slope * m if slope > 0 else mean + slope * (run - m)
        if low >= roofs["eave"]: out.append((left, roof, turned, float(low), float(up * run)))
    return out


def _best(h, x, z, plain, roofs=USUAL):
    """The roof for these cells and what it costs. A flat one is believed first: the others have to earn it."""
    fits = _fits(h, x, z, roofs)
    if h.mean() < plain: return fits[0]
    return min(fits, key=lambda f: f[0] + (0 if f[1] == "flat" else 0.35 * WORTH / CELL**2 + 0.01 * h.size))


def cut(high, inside, least=LEAST, roofs=USUAL):
    """Rectangles of a grid of heights, `high[z, x]`, where `inside` says: [(z0, x0, z1, x1, fit)]. Cells outside count as nothing standing there."""
    high = np.where(inside, high, 0.0)
    high = np.where(high < least, 0.0, high)
    worth, narrow = WORTH / CELL**2, int(round(NARROW / CELL))
    Z, X = np.mgrid[0:high.shape[0], 0:high.shape[1]] * CELL

    def fit(z0, x0, z1, x1):
        x, z = X[z0:z1, x0:x1], Z[z0:z1, x0:x1]
        return _best(high[z0:z1, x0:x1].ravel(), (x - x.mean()).ravel(), (z - z.mean()).ravel(), least, roofs)

    def go(z0, x0, z1, x1, now, deep):
        if now[0] <= worth or deep > 9: return [(z0, x0, z1, x1, now)]
        best = None
        for axis, a, b in ((0, z0, z1), (1, x0, x1)):
            for at in range(a + 1, b):
                # A sliver along the edge may be where nothing stands. A sliver of house is a mistake of the map.
                parts = ((z0, x0, at, x1), (at, x0, z1, x1)) if axis == 0 else ((z0, x0, z1, at), (z0, at, z1, x1))
                if min(at - a, b - at) < narrow and not any(high[p[0]:p[2], p[1]:p[3]].mean() < least / 2 for p in parts): continue
                two = [fit(*p) for p in parts]
                cost = two[0][0] + two[1][0]
                if best is None or cost < best[0]: best = (cost, parts, two)
        if best is None: return [(z0, x0, z1, x1, now)]
        halves = [go(*p, f, deep + 1) for p, f in zip(best[1], best[2])]
        found = halves[0] + halves[1]
        # A cut that helps nothing by itself may open the way to one that does.
        if now[0] - sum(f[4][0] for f in found) < worth * (len(found) - 1): return [(z0, x0, z1, x1, now)]
        return found

    whole = (0, 0, *high.shape)
    return go(*whole, fit(*whole), 0)


def heights(ground, points, spots, reach=1.5):
    """How high it is at each spot: the middle one of the points in its cell, or the nearest there is."""
    found = points.query_ball_point(spots, CELL * 0.62)
    far, near = points.query(spots, workers=2)
    return np.array([np.median(ground[f]) if len(f) else ground[n] if d < reach else np.nan for f, n, d in zip(found, near, far)])


def house(ring, tree, high, least=LEAST, yaw=None, keep=False, rough=False, roofs=USUAL):
    """One house. `tree` holds the points on the ground, `high` how high each is over the street. A `rough` outline is one that the laser drew itself, in steps."""
    shape = Polygon(ring).buffer(2.0 if rough else 0, join_style=2)
    yaw = heading(ring) if yaw is None else yaw
    turn = basis(yaw)
    p = np.asarray(shape.exterior.coords if shape.geom_type == "Polygon" else max(shape.geoms, key=lambda g: g.area).exterior.coords)
    own = p @ turn.T
    low, top = own.min(0), own.max(0)
    size = np.maximum(1, np.round((top - low) / CELL).astype(int))
    mid = (low + top) / 2
    xs, zs = (np.arange(n) * CELL - (n - 1) * CELL / 2 for n in size)
    gx, gz = np.meshgrid(xs, zs)
    spots = (np.c_[gx.ravel(), gz.ravel()] + mid) @ turn
    inside = shapely.contains_xy(shape, spots[:, 0], spots[:, 1]).reshape(gx.shape)
    h = heights(high, tree, spots).reshape(gx.shape)
    if rough:
        # In its own frame its walls are straight: what the laser saw standing there, without what is narrower than a part.
        block = np.ones((int(NARROW / CELL),) * 2)
        inside &= ndimage.median_filter(np.nan_to_num(h), 3) > least
        inside = ndimage.binary_opening(np.pad(ndimage.binary_fill_holes(inside), 6), block)[6:-6, 6:-6]
        # Of a neighbour nothing.
        label, _ = ndimage.label(inside)
        own_ = label[shapely.contains_xy(Polygon(ring), spots[:, 0], spots[:, 1]).reshape(gx.shape) & inside]
        if not len(own_): return {"parts": []}
        inside = label == np.bincount(own_).argmax()
    # A round thing seen here and there between leaves is a tree, whatever the map says.
    seen = (tree.query_ball_point(spots[inside.ravel()], CELL * 0.75, return_length=True) > 0).mean() if inside.any() else 0.0
    if seen < SEEN[rough]: return {"parts": []}
    # Under a crown of a tree nobody knows. The roof next to it goes on there.
    blind = ~np.isfinite(h) | ~inside
    if blind.all() or (blind & inside).sum() > 0.8 * inside.sum(): return {"parts": []}
    h = h[tuple(ndimage.distance_transform_edt(blind, return_distances=False, return_indices=True))]
    # Chimneys, dishes and people go, edges stay.
    h = ndimage.median_filter(h, 3, mode="nearest")
    # Along a wall the laser has seen both the roof and what lies below: what is a step further in says how high it is there.
    deep = ndimage.binary_erosion(np.pad(inside, 1), np.ones((3, 3)))[1:-1, 1:-1]
    if rough: deep &= h > least
    if deep.any(): h = h[tuple(ndimage.distance_transform_edt(~deep, return_distances=False, return_indices=True))]
    parts, off = [], []
    for z0, x0, z1, x1, (left, roof, way, eave, rise) in cut(h, inside, least, roofs):
        if eave + rise / 2 < least: continue
        if min(z1 - z0, x1 - x0) * CELL < NARROW - 0.01: continue
        box = [float(xs[x0] - CELL / 2), float(zs[z0] - CELL / 2), float(xs[x1 - 1] + CELL / 2), float(zs[z1 - 1] + CELL / 2)]
        parts.append({"box": [round(v, 2) for v in box], "roof": roof, "eave": round(eave, 2), "rise": round(rise, 2), "way": way})
        off.append((left, (z1 - z0) * (x1 - x0)))
    at = mid @ turn
    cells = sum(n for _, n in off)
    return {"at": [round(float(v), 2) for v in at], "yaw": round(yaw, 5), "parts": level(tidy(parts) if not keep else parts),
            "off": round(math.sqrt(sum(l for l, _ in off) / cells), 2) if cells else 0.0}


def tidy(parts, small=21.0, over=2.2, alone=14.0):
    """Without small towers. What stands far over all its neighbours on a few square metres is a crown, a mast or a crane, and the roof beside it goes on under it.
    A real tower of that size can be named in the plan under `keep`.
    A crown is often cut in two, and neither half may speak for the other: what hangs together over the rest is one thing."""
    area = lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1])
    top = lambda p: p["eave"] + p["rise"]
    touch = lambda p, q: min(p["box"][2], q["box"][2]) - max(p["box"][0], q["box"][0]) > -0.01 and min(p["box"][3], q["box"][3]) - max(p["box"][1], q["box"][1]) > -0.01
    parts = list(parts)
    before = None
    # Again until nothing changes: once the higher half of a crown is gone, the lower one stands alone.
    while before != parts:
        before = list(parts)
        for line in sorted({top(p) for p in parts}):
            left = {i for i, p in enumerate(parts) if top(p) > line + over}
            while left:
                some, new = set(), {left.pop()}
                while new:
                    some |= new
                    new = {j for j in left if any(touch(parts[j], parts[i]) for i in new)}
                    left -= new
                beside = [q for j, q in enumerate(parts) if j not in some and any(touch(q, parts[i]) for i in some)]
                if not beside or max(map(top, beside)) > line or sum(area(parts[i]) for i in some) >= small: continue
                most = max(beside, key=area)
                for i in some: parts[i] = {**parts[i], "roof": "flat", "eave": most["eave"], "rise": 0.0, "way": 0}
    # And what stands by itself beside the house, as small as a tree.
    return [p for p in parts if len(parts) == 1 or area(p) >= alone or any(touch(p, q) for q in parts if q is not p)]


def level(parts, near=0.4):
    """Flat roofs that touch and are almost as high are one roof."""
    flat = [p for p in parts if p["roof"] == "flat"]
    up = {id(p): p for p in flat}
    def top(p):
        while up[id(p)] is not p: p = up[id(p)]
        return p
    for i, p in enumerate(flat):
        for q in flat[:i]:
            a, b = p["box"], q["box"]
            touch = min(a[2], b[2]) - max(a[0], b[0]) > -0.01 and min(a[3], b[3]) - max(a[1], b[1]) > -0.01
            if touch and abs(p["eave"] - q["eave"]) < near: up[id(top(p))] = top(q)
    groups = {}
    for p in flat: groups.setdefault(id(top(p)), []).append(p)
    for group in groups.values():
        area = [(p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]) for p in group]
        height = round(sum(p["eave"] * a for p, a in zip(group, area)) / sum(area), 2)
        for p in group: p["eave"] = height
    return parts


def _steps(line):
    way = LineString(line)
    s = np.arange(0, way.length + 1, 1.0)
    return s, np.array([way.interpolate(v).coords[0][:2] for v in s])


def _along(line, x, z):
    return cKDTree(_steps(line)[1]).query(np.c_[x, z], workers=4)[1]


def over(line, x, z, y, reach=5.0):
    """Heights over the street next to them: the street's own points, evened out along it."""
    s, at = _steps(line)
    far, near = cKDTree(at).query(np.c_[x, z], workers=4)
    on = far < reach
    # Cars stand on it. Most of it is bare.
    base = np.array([np.nan] * len(s))
    order = np.argsort(near[on], kind="stable")
    k, first = np.unique(near[on][order], return_index=True)
    for i, part in zip(k, np.split(y[on][order], first[1:])): base[i] = np.percentile(part, 25)
    known = np.isfinite(base)
    if not known.any(): raise SystemExit("The survey has no point on this street")
    base = ndimage.gaussian_filter1d(np.interp(s, s[known], base[known]), 8, mode="nearest")
    return y - base[near], base


def leafy(x, z, y, nth, cell=1.0, share=0.18):
    """Which points stand in a crown. A pulse goes on through leaves and comes back again from further down; a roof sends it back once."""
    low = np.array([x.min(), z.min()])
    at = ((np.c_[x, z] - low) / cell).astype(int)
    size = at.max(0) + 1
    key = at[:, 1] * size[0] + at[:, 0]
    first, later = (np.bincount(key[m], minlength=size.prod()).reshape(size[::-1]).astype(float) for m in (nth == 1, nth > 1))
    # An edge of a roof does the same along one line. A crown does it all over.
    first, later = (ndimage.uniform_filter(v, 3) for v in (first, later))
    crown = ndimage.binary_opening(later > share * np.maximum(first, 1e-6), np.ones((3, 3)))
    return crown[at[:, 1], at[:, 0]]


def read(plan, here):
    d = np.load(here / plan["points"])
    if "lon" in d:
        f = plan["frame"]
        x = f["is"][0] + (d["lon"] - f["at"][0]) * f["metres"][0]
        z = f["is"][1] - (d["lat"] - f["at"][1]) * f["metres"][1]
        y = d["z"]
    else:
        x, z, y = d["x"], d["z"], d["y"]
    good = ~np.isin(d["kind"], (7, 18)) if "kind" in d else np.isfinite(y)
    nth = d["nth"][good] if "nth" in d else np.ones(good.sum(), int)
    x, z, y = x[good], z[good], y[good].astype(float)
    crown = leafy(x, z, y, nth)
    keep, green = (nth == 1) & ~crown, (nth == 1) & crown
    return (x[keep], z[keep], y[keep]), (x[green], z[green], y[green])


def make(plan, here):
    (x, z, y), green = read(plan, here)
    if "line" in plan:
        high, base = over(plan["line"], x, z, y)
        green = (*green[:2], green[2] - base[_along(plan["line"], *green[:2])])
    else: high, green = y - plan["datum"], (*green[:2], green[2] - plan["datum"])
    rows = json.loads((here / plan["outlines"]).read_text()) if isinstance(plan["outlines"], str) else plan["outlines"]
    tree = cKDTree(np.c_[x, z])
    street = LineString(plan["line"]) if "line" in plan else None
    rows = [r for r in rows if r.get("id") not in plan.get("gone", [])]
    if "new" in plan: rows = rows + newer(rows, x, z, high, plan)
    out, roofs = [], usual(plan)
    for row in rows:
        # The laser's own outline is a staircase, and does not say how the walls run. The street does.
        yaw = None
        if row.get("new") and street:
            s = street.project(Polygon(row["ring"]).centroid)
            a, b = (street.interpolate(v).coords[0] for v in (max(0, s - 4), min(street.length, s + 4)))
            yaw = math.atan2(-(b[1] - a[1]), b[0] - a[0])
        one = house(row["ring"], tree, high, plan.get("least", LEAST), yaw, row.get("id") in plan.get("keep", []), row.get("new", False), roofs)
        if not one["parts"]: continue
        if street: one = face(one, street)
        out.append({"id": row.get("id", len(out)), **({"new": True} if row.get("new") else {}), **one})
    between = edges(plan, out, x, z, high, green) if "edges" in plan else []
    if street: out, between = fitted(plan, street, out, between)
    return {"houses": out, **({"edges": between} if "edges" in plan else {})}


def fitted(plan, street, houses, between):
    """What a place needs otherwise than the real street has it: `open` stretches where nothing stands, and `clear` metres kept free along the street."""
    def reach(points):
        p = shapely.points(np.asarray(points, float))
        s = shapely.line_locate_point(street, p)
        return s.min(), s.max(), shapely.distance(p, street).min()

    def back(shape):
        """How far to move away from the street, as a vector, or None where that much room cannot be had. On a bend the street may come closest to the middle of a
        wall, and after a move to another one. In a corner it is close on two sides, and the way out is found in turns."""
        by, clear = np.zeros(2), plan.get("clear", 0)
        for _ in range(200):
            now = affinity.translate(shape, *by)
            near = now.distance(street)
            if near >= clear - 0.005: return by
            # Away from the nearest place on the street. A house that stands on the street goes to where its middle is.
            if near > 0.01: a, b = (np.array(p[:2]) for p in shapely.shortest_line(street, now).coords)
            else:
                b = np.array(now.centroid.coords[0])
                a = np.array(street.interpolate(street.project(Point(b))).coords[0][:2])
            by = by + (b - a) / max(np.hypot(*(b - a)), 1e-6) * (clear - near + 0.002)
        return None

    shut = lambda points: any(a < reach(points)[1] - 1 and reach(points)[0] + 1 < b for a, b in plan.get("open", []))
    kept = []
    for one in houses:
        points = np.concatenate([corners(one, p) for p in one["parts"]])
        if shut(points): continue
        by = back(shapely.union_all([Polygon(corners(one, p)) for p in one["parts"]]))
        if by is None:
            print("house", one["id"], "is left out: no room beside the street", file=sys.stderr)
            continue
        if "clear" in plan: one = {**one, "parts": [{**p, "yard": np.round(shapely.distance(shapely.points(corners(one, p)[[3, 2]] + by), street) - plan["clear"], 2).tolist()} for p in one["parts"]]}
        kept.append({**one, "at": np.round(np.array(one["at"]) + by, 2).tolist(), **({"moved": round(float(np.hypot(*by)), 2)} if by.any() else {})})
    left = []
    for one in between:
        points = np.array([one["from"], one["to"]])
        if any(a < reach(points)[1] and reach(points)[0] < b for a, b in plan.get("open", []) + plan["edges"].get("open", [])): continue
        by = back(LineString(points))
        if by is None: continue
        points = np.round(points + by, 2)
        left.append({**one, "from": points[0].tolist(), "to": points[1].tolist()})
    return kept, left


def corners(one, part):
    """The corners of a part in the place, in turn."""
    x0, z0, x1, z1 = part["box"]
    return np.array([[x0, z0], [x1, z0], [x1, z1], [x0, z1]]) @ basis(one["yaw"]) + one["at"]


def edges(plan, houses, x, z, high, green, step=0.5):
    """What stands between the houses along the street: [{"from": [x, z], "to": [x, z], "high", "green"}]. Walls, gates and fences on one hand, hedges
    on the other. `edges` in the plan is {"within": [from, to] metres from the street, "high": [least, most]}."""
    street, (a, b), (least, most) = LineString(plan["line"]), plan["edges"]["within"], plan["edges"].get("high", [1.1, 4.5])
    built = shapely.union_all([Polygon(corners(h, p)) for h in houses for p in h["parts"]]).buffer(0.4)
    s = np.arange(0, street.length, step)
    at = np.array([street.interpolate(v).coords[0][:2] for v in s])
    rows = []
    gx, gz, gy = green
    for px, pz, py, leaf in ((x, z, high, False), (gx, gz, gy, True)):
        ok = (py > least) & (py < most + 1.5)
        p = np.c_[px[ok], pz[ok]]
        far, k = cKDTree(at).query(p, distance_upper_bound=b + 1)
        good = np.isfinite(far) & (far >= a) & (far <= b)
        good[good] &= ~shapely.contains_xy(built, p[good][:, 0], p[good][:, 1])
        rows.append((k[good], far[good], py[ok][good], leaf, p[good]))
    way = np.gradient(at, axis=0)
    out = []
    for side in (1, -1):
        # What stands across the street is another row.
        half = []
        for k, far, hh, leaf, p in rows:
            here = np.sign(way[k, 0] * (p - at[k])[:, 1] - way[k, 1] * (p - at[k])[:, 0]) == side
            half.append((k[here], far[here], hh[here], leaf, p[here]))
        out += _row(half, at, step, least, most)
    return out


def _row(rows, at, step, least, most):
    cells = {}
    for k, far, hh, leaf, p in rows:
        for i, f, v, q in zip(k, far, hh, p): cells.setdefault(int(i), []).append((f, v, leaf, q))
    out, run = [], []

    def close():
        if len(run) * step >= 1.5:
            hh, ff = np.median([r[1] for r in run]), np.median([r[0] for r in run])
            ends = []
            for i in (run[0][3], run[-1][3]):
                q = np.median([v[4] for v in run if v[3] == i], 0)
                way = (q - at[i]) / max(np.hypot(*(q - at[i])), 1e-6)
                ends.append((at[i] + way * ff))
            if least <= hh <= most and np.hypot(*(ends[1] - ends[0])) > step: out.append({"from": np.round(ends[0], 2).tolist(), "to": np.round(ends[1], 2).tolist(), "high": round(float(hh), 2), "green": bool(np.mean([r[2] for r in run]) > 0.5)})
        run.clear()

    for i in range(len(at)):
        here = cells.get(i, [])
        if len(here) < 3:
            close()
            continue
        # The nearest thing to the street that is there.
        near = np.percentile([c[0] for c in here], 20)
        mine = [c for c in here if c[0] < near + 0.8]
        one = (near, float(np.percentile([c[1] for c in mine], 85)), np.mean([c[2] for c in mine]) > 0.5, i, np.mean([c[3] for c in mine], 0))
        if run and (abs(one[1] - run[-1][1]) > 0.7 or one[2] != run[-1][2] or abs(one[0] - run[-1][0]) > 0.7): close()
        run.append(one)
    close()
    return out


def newer(rows, x, z, high, plan):
    """Outlines of what stands there and is on no map: wherever the laser found something high and even. `new` in the plan is
    {"within": [from, to] metres from the street, "least": square metres}. A crown of a tree is not even."""
    street, (a, b) = LineString(plan["line"]), plan["new"]["within"]
    low = np.array([x.min(), z.min()])
    size = np.ceil((np.array([x.max(), z.max()]) - low) / CELL).astype(int) + 1
    cell = ((np.c_[x, z] - low) / CELL).astype(int)
    key = cell[:, 1] * size[0] + cell[:, 0]
    n = np.bincount(key, minlength=size.prod())
    mean = np.bincount(key, high, size.prod()) / np.maximum(n, 1)
    rough = np.sqrt(np.maximum(np.bincount(key, high**2, size.prod()) / np.maximum(n, 1) - mean**2, 0))
    seen = (n > 0).reshape(size[::-1])
    near = tuple(ndimage.distance_transform_edt(~seen, return_distances=False, return_indices=True))
    mean, rough = mean.reshape(seen.shape)[near], ndimage.median_filter(rough.reshape(seen.shape)[near], 5)
    step = ndimage.generic_gradient_magnitude(ndimage.median_filter(mean, 3), ndimage.sobel) / 8 / CELL
    up = (mean > plan.get("least", LEAST) + 0.4) & (mean < 16) & (rough < 0.18) & (ndimage.median_filter(step, 5) < 0.9)
    Z, X = np.nonzero(ndimage.binary_dilation(up))
    spots = np.c_[X + 0.5, Z + 0.5] * CELL + low
    far = shapely.distance(shapely.points(spots), street)
    known = shapely.union_all([Polygon(r["ring"]).buffer(1.0) for r in rows])
    keep = (far >= a) & (far <= b) & ~shapely.contains_xy(known, spots[:, 0], spots[:, 1])
    left = np.zeros_like(up)
    left[Z[keep], X[keep]] = up[Z[keep], X[keep]]
    left = ndimage.binary_opening(left, np.ones((6, 6)))
    label, count = ndimage.label(left)
    out = []
    for k in range(1, count + 1):
        zz, xx = np.nonzero(label == k)
        if len(zz) * CELL**2 < plan["new"]["least"]: continue
        shape = shapely.union_all(shapely.box(xx * CELL + low[0], zz * CELL + low[1], (xx + 1) * CELL + low[0], (zz + 1) * CELL + low[1]))
        shape = shape.buffer(0.6, join_style=2).buffer(-0.6, join_style=2).simplify(0.6)
        if shape.geom_type != "Polygon": continue
        out.append({"id": f"laser-{round(shape.centroid.x)}-{round(shape.centroid.y)}", "ring": [list(map(float, c)) for c in shape.exterior.coords[:-1]], "new": True})
    return out


def within(part, x, z, edge=0.0):
    """Which places in the frame of its house lie in a part, so many metres in from its walls."""
    x0, z0, x1, z1 = part["box"]
    if part.get("round"): return np.hypot(np.asarray(x) - (x0 + x1) / 2, np.asarray(z) - (z0 + z1) / 2) < (x1 - x0) / 2 - edge
    return (x > x0 + edge) & (x < x1 - edge) & (z > z0 + edge) & (z < z1 - edge)


def top_at(part, x, z):
    """How high the roof of a part is over places in the frame of its house."""
    x0, z0, x1, z1 = part["box"]
    u, v = np.clip((x - x0) / (x1 - x0), 0, 1), np.clip((z - z0) / (z1 - z0), 0, 1)
    a, b = (x1 - x0) / 2, (z1 - z0) / 2
    if part["roof"] == "flat": f = 0 * u
    elif part["roof"] == "shed": f = (u, v, 1 - u, 1 - v)[part["way"]]
    elif part["roof"] == "cone": f = 1 - np.minimum(np.hypot(2 * u - 1, 2 * v - 1), 1)
    elif part["roof"] == "gable": f = 1 - np.abs(2 * v - 1) if part["way"] == 0 else 1 - np.abs(2 * u - 1)
    else: f = np.minimum(np.minimum(u, 1 - u) * 2 * a, np.minimum(v, 1 - v) * 2 * b) / min(a, b)
    return part["eave"] + part["rise"] * f


def face(one, street):
    """Turned so that the front, where z is greatest, looks at the street."""
    at = np.array(one["at"])
    to = np.array(street.interpolate(street.project(Point(at))).coords[0][:2]) - at
    own = basis(one["yaw"]) @ to
    quarter = 0 if abs(own[1]) >= abs(own[0]) and own[1] > 0 else 2 if abs(own[1]) >= abs(own[0]) else 1 if own[0] > 0 else 3
    return turned(one, quarter)


def turned(one, quarter):
    """The same house in a frame turned by so many quarters."""
    for _ in range(quarter % 4):
        one = {**one, "yaw": round(math.remainder(one["yaw"] + math.pi / 2, math.tau), 5), "parts": [_quarter(p) for p in one["parts"]]}
    return one


def _quarter(p):
    # x' = -z, z' = x
    x0, z0, x1, z1 = p["box"]
    way = p["way"]
    if p["roof"] == "shed": way = {0: 1, 1: 2, 2: 3, 3: 0}[way]
    elif p["roof"] != "flat": way = 1 - way
    return {**p, "box": [round(-z1, 2) + 0.0, x0, round(-z0, 2) + 0.0, x1], "way": way}


def sheets(said, plan, here, folder, wide=150, many=30):
    """Pictures to look through, the worst house first: on the left what the laser saw of each, on the right what was made of it, both lit from the side
    and coloured by height, the street below."""
    from PIL import Image, ImageDraw
    (x, z, y), _ = read(plan, here)
    high = over(plan["line"], x, z, y)[0] if "line" in plan else y - plan["datum"]
    tree = cKDTree(np.c_[x, z])
    Path(folder).mkdir(parents=True, exist_ok=True)
    rows = sorted(said["houses"], key=lambda h: -h["off"])

    def paint(h, metres):
        dz, dx = np.gradient(h, metres)
        lit = np.clip(0.75 + 0.35 * np.clip(dx + dz, -1, 1), 0.3, 1.0)
        t = np.clip(h / 12, 0, 1)
        return (np.stack([0.25 + 0.75 * t, 0.35 + 0.5 * np.sin(np.pi * t), 0.9 - 0.75 * t], -1) * (255 * lit)[..., None]).astype("u1")

    for k in range(0, len(rows), many):
        some = rows[k:k + many]
        sheet = Image.new("RGB", (wide * 2 * 5 + 50, (wide + 18) * math.ceil(len(some) / 5)))
        for i, one in enumerate(some):
            box = np.array([p["box"] for p in one["parts"]])
            middle, half = (box[:, :2].min(0) + box[:, 2:].max(0)) / 2, (box[:, 2:].max(0) - box[:, :2].min(0)).max() / 2 + 2
            gx, gz = np.meshgrid(*(np.linspace(-half, half, wide) + m for m in middle))
            seen = np.nan_to_num(heights(high, tree, np.c_[gx.ravel(), gz.ravel()] @ basis(one["yaw"]) + one["at"])).reshape(gx.shape)
            made = np.zeros_like(seen)
            for p in one["parts"]: made = np.maximum(made, np.where((gx > p["box"][0]) & (gx < p["box"][2]) & (gz > p["box"][1]) & (gz < p["box"][3]), top_at(p, gx, gz), 0))
            at = (i % 5 * (2 * wide + 10), i // 5 * (wide + 18))
            for j, h in enumerate((seen, made)): sheet.paste(Image.fromarray(paint(h, 2 * half / wide)), (at[0] + j * wide, at[1] + 16))
            ImageDraw.Draw(sheet).text((at[0] + 2, at[1] + 2), f"{one['id']}  off {one['off']} m, {2 * half:.0f} m wide", fill="white")
        sheet.save(Path(folder) / f"houses-{k // many:02d}.jpg", quality=85)


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("plan")
    ask.add_argument("out")
    ask.add_argument("--sheets", help="a folder for pictures of what was seen beside what was made")
    a = ask.parse_args()
    here, plan = Path(a.plan).resolve().parent, json.loads(Path(a.plan).read_text())
    said = make(plan, here)
    if a.sheets: sheets(said, plan, here, a.sheets)
    Path(a.out).write_text(json.dumps(said, separators=(",", ":")))
    found = said["houses"]
    print(len(found), "houses,", sum(len(h["parts"]) for h in found), "parts, roofs off by", round(float(np.median([h["off"] for h in found])), 2) if found else 0.0, "m,", len(said.get("edges", [])), "walls and hedges between them")
