"""Houses that stand here and there in open country, each on ground of its own: python3 -m tools.houses.scattered plan.json OUT [--shifts]

`massing.py` measures a row of houses from the street they stand on. On a hillside there is no such street: one house stands above the road and the next one below it,
and half of them stand under trees. This takes every house of a map that tools/streets has built, measures it from its own ground, and dresses it with `dress.py`.

plan.json, its files named from where the plan lies:
  map       the folder with map.osm, map.json and changes.json, as for tools/streets
  town      the folder that tools/streets made of it: its ground, its lanes and its buildings
  outlines  instead of `map` and `town`, for a place that was not built by tools/streets: [{"id", "ring": [[x, z], ...]}] or a file of that, with `use`, `name` and `height` in metres where somebody
            knows them. With it go `ground`, an .npz as tools/measuring/ground.py writes it, `frame`, as in its plan, and `streets`, [[[x, z], ...]], the lines that a house may face
  surveys   addresses of laser surveys as for tools/measuring/lidar.py, the best first. A house takes the first that has seen it
  points    where to keep what was fetched, a .npz. It is asked for once
  style     the styles, as for dress.py. `named` goes by the ids of the map
  photo     {"file", "area": {"at": [x, z]}, "step", "lift", "gain"}: an aerial photograph as tools/measuring/aerial.py makes it, for the colours of the roofs. May be left out
  most      how high a house may stand over its lowest ground, 11 metres: what is higher is a tree beside it
  given     {ID: {"at": [x, z], "yaw", "parts": [...]}}: what somebody measured by hand, as massing.py would write it, with heights over the floor. It goes before everything, and stands just there, also where the outline went out of a road.
            An ID that the map has not is one more thing: `use` says what, and `over` how high it begins, such as the lantern on a tower
  roofs     what roofs may be here, as in massing.py
  wings     true: a house that bends is cut where it does, and each wing measured in its own frame. The others are named ID and a letter, which no other house may have
  unseen    {"eave": 2.7, "rise": 1.3}: the house that is guessed where no survey saw a roof. A height that the map or the town knows goes before it

What comes out is OUT, for addons/anka_world/fronts, with houses.json in it: besides what massing.py says, `base` is how high the floor of a house stands, `deep` how far the ground
falls away below that, `soil` for each part how high the ground stands at each of its walls, but for the highest quarter, in the order of dress.py, `home` the middle of its outline in the town, whose section it is drawn with, and `seen` whether a survey knows its roof.

`--shifts` says instead which outlines do not lie where the laser saw their house. Who draws a map from a picture taken at an angle draws what stands on a rock beside itself.
Look at them, and what is right goes into changes.json of the map, where the town and everything after it find it too: "shift": {"way/ID": [metres east, metres south]}. Where
tools/streets/straighten.py writes that file, it goes into `changes` of its plan, or it is lost with the next one.

An outline that is a circle, or several of them side by side, becomes as many round towers with a flat roof or a cone: a tank for water, or a house made of such tanks.

A house stands on the ground at its front. Where the hill is higher behind it the wall is blind as far as the soil goes, and where it falls away the wall goes down to it.
Needs numpy, scipy, shapely, mapbox_earcut, Pillow, and laspy with lazrs to fetch.
"""
import argparse
import json
import math
import sys
import urllib.error
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon

from ..landscape.heights import unpack
from ..streets.town import Map, polygons
from . import massing
from .massing import corners

AROUND = 8.0      # metres around a house where the survey is asked for the ground
ENOUGH = 30       # points of ground that say how a survey lies to our heights
STEP = 1.1        # metres that a front may stand over its ground, for a few steps
MOST = 11.0       # metres. Three storeys and a roof on a slope
POOR = 1.5        # metres between a roof and its points. That is a tangle of boughs
CLEAN = 0.9       # metres, for the nearest nine tenths of them. A tall house with a machine on its roof and a court is far off in a few places and right everywhere else, which boughs never are
ROUND = 0.85      # of an outline: if circles fill so much of it, it is round
EDGE = 0.5        # metres in from the walls: the laser sees the roof there, and not what lies below
STANDS = 1.5      # metres over the ground beside it: lower than that is no roof
LOW = 0.5         # metres, and that is no part of a house that has others
SMALL = 0.1       # of a house: so much of it may be lower than a room
LEAST = 1.2       # metres from the floor to the eaves of that
LOWEST = 2.1      # no floor so high that the eaves come nearer to it


class Ground:
    """The heights of a town in open country, as the game has them."""

    def __init__(self, town):
        self.what = json.loads((town / "town.json").read_text())["land"]
        self.y = unpack(self.what, (town / self.what["file"]).read_bytes())[0]

    def __call__(self, x, z):
        w = self.what
        spots = [(np.asarray(z, float) - w["z"]) / w["cell"], (np.asarray(x, float) - w["x"]) / w["cell"]]
        return ndimage.map_coordinates(self.y, spots, order=1, mode="nearest")


class Grid:
    """The heights that tools/measuring/ground.py wrote, or anybody else on such a grid."""

    def __init__(self, file):
        with np.load(file) as d: self.y, self.at, self.step = d["height"].astype(float), d["at"].astype(float), float(d["step"])
        if not np.isfinite(self.y).all(): raise SystemExit(f"{file} has holes")

    def __call__(self, x, z): return ndimage.map_coordinates(self.y, [(np.asarray(z, float) - self.at[1]) / self.step, (np.asarray(x, float) - self.at[0]) / self.step], order=1, mode="nearest")


class Frame:
    """The degrees of a plan's `frame`, as streets.town.Plane has those of a map."""

    def __init__(self, frame):
        (lon, lat), (x, z), (self.east, self.north) = frame["at"], frame["is"], frame["metres"]
        self.lon, self.lat = lon - x / self.east, lat + z / self.north

    def metres(self, lon, lat): return ((lon - self.lon) * self.east, (self.lat - lat) * self.north)


def fetched(plan, here, plane, rings):
    """The points around these outlines, of each survey: [{x, z, y, kind, nth}]."""
    file = here / plan["points"]
    names = []
    if file.is_file():
        with np.load(file) as d: names = d["names"].tolist() if "names" in d else []
    # A survey that was asked for and has nothing here is in the list as well.
    if not file.is_file() or set(plan["surveys"]) - set(names):
        names = plan["surveys"]
        from ..measuring import lidar
        out, near = {}, shapely.union_all([shapely.box(*Polygon(r).buffer(AROUND).bounds) for r in rings])
        boxes = [shapely.box(*p.bounds).bounds for p in polygons(near)]
        lon, lat = (lambda x: plane.lon + x / plane.east), (lambda z: plane.lat - z / plane.north)
        for k, survey in enumerate(plan["surveys"]):
            got = []
            for i in range(0, len(boxes), 24):
                print(f"\r{survey.rsplit('/', 1)[-1]}: {i} of {len(boxes)} places", end="", file=sys.stderr, flush=True)
                try: got.append(lidar.fetch(survey, [(lon(a), lat(d), lon(c), lat(b)) for a, b, c, d in boxes[i:i + 24]]))
                # It may cover a part of the ground only.
                except SystemExit as no:
                    if "nothing in these boxes" not in str(no): raise
                # Not every survey is kept as points.
                except urllib.error.HTTPError as no:
                    if no.code not in (403, 404): raise
                    break
            print(file=sys.stderr)
            if not got: continue
            one = {key: np.concatenate([g[key] for g in got]) for key in ("lon", "lat", "z", "kind", "nth")}
            x, z = plane.metres(one["lon"], one["lat"])
            for key, value in dict(x=x.astype("f8"), z=z.astype("f8"), y=one["z"].astype("f4"), kind=one["kind"].astype("u1"), nth=one["nth"].astype("u1")).items(): out[f"{key}{k}"] = value
        file.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(file, names=np.array(names), **out)
    with np.load(file) as d:
        found = [{key: d[f"{key}{k}"] for key in ("x", "z", "y", "kind", "nth")} for k in map(names.index, plan["surveys"]) if f"x{k}" in d]
    for one in found:
        fine = ~np.isin(one["kind"], (7, 18)) & np.isfinite(one["x"]) & np.isfinite(one["z"]) & np.isfinite(one["y"])
        for key in one: one[key] = one[key][fine]
        one["tree"] = cKDTree(np.c_[one["x"], one["z"]])
    return found


def rounds(ring):
    """The circles that an outline is made of, [[x, z, radius]], such as tanks, or [] for any other house. Somebody who draws a circle on a map sets a point every few metres along it."""
    p = np.asarray(ring, float)[:, :2]
    p = p[np.hypot(*(p - np.roll(p, 1, 0)).T) > 0.02]
    if len(p) < 7: return []
    shape = Polygon(p).buffer(0)
    if not shape.area: return []
    arcs = []
    for i in range(len(p)):
        for many in range(len(p), 6, -1):
            q = p[(i + np.arange(many)) % len(p)]
            to = q.mean(0)
            a = np.linalg.lstsq(np.c_[2 * (q - to), np.ones(many)], ((q - to) ** 2).sum(1), rcond=None)[0]
            r = math.sqrt(max(a[2] + a[0] ** 2 + a[1] ** 2, 0))
            off = q - to - a[:2]
            if not 1.2 < r < 15 or np.abs(np.hypot(*off.T) - r).max() > 0.05 * r: continue
            # Four corners lie on a circle too, and so do the eight of a square that has lost them. An arc drawn by points goes round in small turns.
            turn = np.angle(np.exp(1j * np.diff(np.unwrap(np.arctan2(off[:, 1], off[:, 0])))))
            if np.abs(turn).max() < 0.95 and abs(turn.sum()) > math.radians(150) and (np.sign(turn) == np.sign(turn[0])).all():
                arcs.append((many, *(to + a[:2]), r))
                break
    out = []
    for _, x, z, r in sorted(arcs, reverse=True):
        if all(math.hypot(x - o[0], z - o[1]) > 0.5 * (r + o[2]) for o in out) and Point(x, z).buffer(r).intersection(shape).area > 0.85 * math.pi * r * r: out.append([x, z, r])
    return out if shapely.union_all([Point(x, z).buffer(r) for x, z, r in out]).intersection(shape).area > ROUND * shape.area else []


def cylinders(circles, x=None, z=None, high=None, roof=None, eave=None, rise=0.0, steep=0.35):
    """A house of them, as high as these points lie in each, or as high as it is said. `roof` tells which points are any. One that shows none is as high as the broadest that does, with a flat roof,
    and where half of the house or more shows none it is None."""
    at = np.mean([[max(c[k] + s * c[2] for c in circles) for k in (0, 1)] if s > 0 else [min(c[k] + s * c[2] for c in circles) for k in (0, 1)] for s in (-1, 1)], 0)
    parts, blind = [], []
    for cx, cz, r in circles:
        top, up = eave, min(rise, min(steep, 0.35) * r)
        if x is not None:
            d = np.hypot(x - cx, z - cz)
            here = d < r - EDGE
            h, d = high[here & roof], d[here & roof]
            if len(h) < 8 or len(h) < 0.5 * here.sum():
                blind.append(len(parts))
                h, d = np.zeros(1), np.zeros(1)
            good, up, top = np.ones(len(h), bool), 0.0, float(np.median(h))
            # A line from the wall to the middle, without boughs and chimneys. Points at one spot make none.
            for _ in range(4):
                if np.ptp(d[good]) < 0.4 * r: break
                line = np.polyfit(d[good], h[good], 1)
                left = np.abs(np.polyval(line, d) - h)
                good = left <= max(2.5 * np.median(left), 0.15)
            else:
                # Eaves in the ground are none: such points lie on a bough and not on a roof.
                if 0.35 <= -line[0] * r <= r and np.polyval(line, r) >= LEAST: up, top = -line[0] * r, float(np.polyval(line, r))
        parts.append({"box": [round(float(v), 2) for v in (cx - r - at[0], cz - r - at[1], cx + r - at[0], cz + r - at[1])], "round": True, "roof": "cone" if up else "flat", "eave": round(top, 2), "rise": round(float(up), 2), "way": 0})
    if blind:
        sized = {k: c[2] ** 2 for k, c in enumerate(circles)}
        if sum(sized[k] for k in blind) >= 0.5 * sum(sized.values()): return None
        like = max(sized.keys() - set(blind), key=sized.get)
        for k in blind: parts[k].update(roof="flat", eave=parts[like]["eave"], rise=0.0)
    return {"at": np.round(at, 2).tolist(), "yaw": 0.0, "parts": parts, "blind": blind}


def seen(ring, survey, ground, by, most, roofs=massing.USUAL):
    """The house as this survey has it, its heights those of our own ground, or None. `by` is how far the house was moved since."""
    shape = Polygon(ring)
    middle = np.array(shape.centroid.coords[0])
    reach = max(np.hypot(*(np.asarray(ring)[:, :2] - middle).T)) + AROUND
    near = np.array(survey["tree"].query_ball_point(middle, reach), int)
    if len(near) < ENOUGH: return None
    x, z, y, kind, nth = (survey[k][near] for k in ("x", "z", "y", "kind", "nth"))
    open_ = (kind == 2) & ~shapely.contains_xy(shape.buffer(0.5), x, z)
    if open_.sum() < ENOUGH: return None
    # Two surveys never agree about the height of the same hill to the last decimetre, and ours may have been graded for a road.
    high = y - float(np.median(y[open_] - ground(x[open_] + by[0], z[open_] + by[1])))
    keep = (nth == 1) & ~massing.leafy(x, z, y, nth)
    if keep.sum() < ENOUGH: return None
    # From the lowest ground that the house touches, so that nothing of it is taken for soil.
    edge = np.asarray(ring)[:, :2]
    low = float(ground(edge[:, 0] + by[0], edge[:, 1] + by[1]).min())
    x, z, high, soil = x[keep], z[keep], high[keep], kind[keep] == 2
    # A bare slope has a roof's shape. What is soil to the survey is none, and nothing stands there.
    inner = shapely.contains_xy(shape.buffer(-EDGE), x, z)
    if not inner.any() or np.mean(~soil[inner] & (high[inner] - ground(x[inner] + by[0], z[inner] + by[1]) > STANDS)) < 0.3: return None
    high = np.where(soil, 0.0, high - low)
    circles = rounds(edge)
    roof = ~soil & (high + low - ground(x + by[0], z + by[1]) > LOW)
    one = cylinders(circles, x, z, high, roof) if circles else massing.house(edge, cKDTree(np.c_[x, z]), high, roofs=roofs)
    if not one: return None
    unseen = [one["parts"][k] for k in one.pop("blind", [])]
    # What stands higher than any house here is a tree, and what it hides is not known. Where it hides half of a house, neither is the house.
    area = lambda parts: sum((p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]) for p in parts)
    fine = [p for p in one["parts"] if p["eave"] + p["rise"] <= most]
    if not fine or area(fine) < 0.5 * max(area(one["parts"]), shape.area): return None
    # How far the rest of it is from what was seen there, for one bough over a long inn says nothing against its roof.
    own = (np.c_[x, z] - one["at"]) @ massing.basis(one["yaw"]).T
    left = []
    for p in fine:
        if any(p is q for q in unseen): continue
        # Half of a tower's points may be soil beside its true wall. `cylinders` has weighed that.
        here = massing.within(p, *own.T, EDGE) & (roof | (not circles))
        left.append(massing.top_at(p, *own[here].T) - high[here])
    left = np.concatenate(left)
    one["off"] = round(math.sqrt(np.mean(left ** 2)), 2) if len(left) else 0.0
    if not one["off"] <= POOR:
        one["off"] = round(math.sqrt(np.mean(np.sort(left ** 2)[:math.ceil(0.9 * len(left))])), 2)
        if not one["off"] <= CLEAN: return None
    under = max(fine, key=lambda p: area([p]))
    return {**one, "parts": [p if p in fine else {**p, "roof": "flat", "eave": under["eave"], "rise": 0.0, "way": 0} for p in one["parts"]], "from": low}


def shift(ring, survey, ground, by, far=8.0, cell=0.5, high=2.0):
    """How far beside its outline the house stands: ([east, south], how much of the outline it fills there, and here), or None where it stands well enough or nothing is clear."""
    edge = np.asarray(ring)[:, :2]
    low, top = edge.min(0), edge.max(0)
    around = 2.0
    corner = low - far - around
    size = np.ceil((top - low + 2 * (far + around)) / cell).astype(int)[::-1]
    middle = (low + top) / 2
    near = np.array(survey["tree"].query_ball_point(middle, float(np.hypot(*(top - low))) / 2 + (far + around) * 1.5), int)
    if len(near) < ENOUGH: return None
    x, z, y, kind, nth = (survey[k][near] for k in ("x", "z", "y", "kind", "nth"))
    over = y - ground(x + by[0], z + by[1])
    soil = kind == 2
    if soil.sum() < ENOUGH: return None
    over -= np.median(over[soil])
    keep = (nth == 1) & ~massing.leafy(x, z, y, nth)
    at = np.floor((np.c_[z, x] - corner[::-1]) / cell).astype(int)
    keep &= ((at >= 0) & (at < size)).all(1)
    stands, known = np.zeros(size), np.zeros(size)
    np.maximum.at(stands, tuple(at[keep].T), (over[keep] > high).astype(float))
    np.maximum.at(known, tuple(at[keep].T), 1.0)
    gz, gx = np.mgrid[:size[0], :size[1]] * cell + cell / 2
    shape = Polygon(edge)
    inner = shapely.contains_xy(shape, gx + corner[0], gz + corner[1]).astype(float)
    outer = shapely.contains_xy(shape.buffer(around), gx + corner[0], gz + corner[1]).astype(float) - inner
    if inner.sum() < 20: return None
    n = int(far / cell)
    fill = lambda what, mask, i, j: float((np.roll(what, (-i, -j), (0, 1)) * mask).sum())
    best = {}
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if i * i + j * j > n * n: continue
            if fill(known, inner, i, j) < 0.6 * inner.sum(): continue
            here = fill(stands, inner, i, j) / inner.sum()
            best[i, j] = here - fill(stands, outer, i, j) / outer.sum(), here
    if not best: return None
    (i, j), (worth, here) = max(best.items(), key=lambda b: b[1][0] - 0.002 * math.hypot(*b[0]))
    now = best.get((0, 0), (0.0, 0.0))
    # It has to be plain: a house that is all there, with nothing beside it, and that was not there before.
    if here < 0.85 or worth < 0.6 or worth - now[0] < 0.25: return None
    return [round(j * cell, 1), round(i * cell, 1)], round(here, 2), round(now[1], 2)


def guessed(ring, eave, rise, steep=0.7):
    """A house that nobody has seen: the outline cut into boxes, and a roof along the longest of them."""
    if circles := rounds(ring): return {**{k: v for k, v in cylinders(circles, eave=eave, rise=rise, steep=steep).items() if k != "blind"}, "off": 0.0}
    shape, yaw = Polygon(ring), massing.heading(ring)
    turn = massing.basis(yaw)
    own = np.asarray(ring)[:, :2] @ turn.T
    low, top = own.min(0), own.max(0)
    size = np.maximum(1, np.round((top - low) / massing.CELL).astype(int))
    xs, zs = (np.arange(n) * massing.CELL - (n - 1) * massing.CELL / 2 for n in size)
    gx, gz = np.meshgrid(xs, zs)
    mid = (low + top) / 2
    spots = (np.c_[gx.ravel(), gz.ravel()] + mid) @ turn
    inside = shapely.contains_xy(shape, spots[:, 0], spots[:, 1]).reshape(gx.shape)
    parts = []
    for z0, x0, z1, x1, fit in massing.cut(np.full(gx.shape, eave), inside):
        if fit[3] < eave / 2: continue
        box = [xs[x0] - 0.25, zs[z0] - 0.25, xs[x1 - 1] + 0.25, zs[z1 - 1] + 0.25]
        w, d = box[2] - box[0], box[3] - box[1]
        if min(w, d) < massing.NARROW - 0.01: continue
        # A small part beside the house has a flat roof, for ours would run into the wall.
        parts.append({"box": [round(float(v), 2) for v in box], "roof": "gable", "eave": round(eave, 2), "rise": round(min(rise, min(steep, 0.7) * min(w, d) / 2), 2), "way": 0 if w >= d else 1})
    if not parts:
        w, d = (np.maximum(top - low, 1.0) / 2).tolist()
        parts = [{"box": [round(-w, 2), round(-d, 2), round(w, 2), round(d, 2)], "roof": "flat", "eave": round(eave, 2), "rise": 0.0, "way": 0}]
    area = lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1])
    largest = max(parts, key=area)
    for p in parts:
        if p is not largest: p.update(roof="flat", eave=round(max(p["eave"] - 0.2, 2.2), 2), rise=0.0, way=0)
    return {"at": np.round(mid @ turn, 2).tolist(), "yaw": round(yaw, 5), "parts": parts, "off": 0.0}


def settled(one, ground):
    """The house on its ground: `base`, `deep`, and `soil` for each wall. Its heights count from `from` before, and from `base` afterwards. A guess has no `from`: it is as high as it is over its own floor."""
    front = max(p["box"][3] for p in one["parts"])
    facing = [p for p in one["parts"] if p["box"][3] > front - 1.5]
    walls = []
    for p in one["parts"]:
        c = corners(one, p)
        # Half a metre before the wall, in the order of dress.py: +z, +x, -z, -x.
        middle = c.mean(0)
        sides = []
        for a, b in ((3, 2), (2, 1), (1, 0), (0, 3)):
            along = np.linspace(c[a], c[b], 7)
            out = (c[a] + c[b]) / 2 - middle
            out = out / max(np.hypot(*out), 1e-6) * 0.5
            spots = along + out
            if p.get("round"):
                # The quarter of the circle that looks there.
                r, way = np.hypot(*(c[a] - middle)) / math.sqrt(2), math.atan2(out[1], out[0])
                t = way + np.linspace(-1, 1, 7) * math.pi / 4
                spots = middle + (r + 0.5) * np.c_[np.cos(t), np.sin(t)]
            sides.append(ground(*spots.T))
        walls.append(sides)
    every = np.concatenate([np.concatenate(s) for s in walls])
    before = np.concatenate([s[0] for p, s in zip(one["parts"], walls) if any(p is q for q in facing)])
    # Rather on the high side of its ground, but nobody climbs a ladder to the front door.
    base = min(float(np.quantile(every, 0.8)), float(np.quantile(before, 0.5)) + STEP)
    if "from" in one:
        # A lean-to under the hill may be lower than anybody stands, but it does not pull a whole inn into the ground.
        eaves = sorted((p["eave"] + one["from"], (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1])) for p in one["parts"])
        less = np.cumsum([a for _, a in eaves])
        lowest = eaves[int((less > SMALL * less[-1]).argmax())][0]
        base = max(min(base, lowest - LOWEST, eaves[0][0] - LEAST), float(every.min()))
    by = one.get("from", base) - base
    # On top of another one there is no soil.
    if "over" in one: return {**{k: v for k, v in one.items() if k != "over"}, "base": round(base + one["over"], 2), "deep": 0.0}
    parts = [{**p, "eave": round(p["eave"] + by, 2), "soil": [round(max(float(np.quantile(s, 0.75)) - base, 0.0), 2) for s in sides]} for p, sides in zip(one["parts"], walls)]
    return {**{k: v for k, v in one.items() if k != "from"}, "parts": parts, "base": round(base, 2), "deep": round(max(base - float(every.min()), 0.0), 2)}


def simple(name, ring):
    """An outline as a polygon. Whoever mends a wrong one without a word loses half of a house, or builds over a courtyard."""
    try: shape = Polygon(ring)
    except ValueError as no: raise SystemExit(f"The outline of {name} is no ring: {no}")
    if not shape.is_valid or shape.is_empty: raise SystemExit(f"The outline of {name} is no simple ring: {shapely.is_valid_reason(shape)}. Give each piece of it on its own")
    return shape


def opened(plan, here):
    """What both ways of looking at it need: the surveys, the ground, the lanes, and every house as it stands on the map and as the laser saw it."""
    if "outlines" in plan:
        rows = plan["outlines"] if isinstance(plan["outlines"], list) else json.loads((here / plan["outlines"]).read_text())
        out = []
        for one in rows:
            shape = simple(one["id"], one["ring"])
            high = one.get("height")
            row = {"use": one.get("use", "yes"), "name": one.get("name", ""), "middle": np.round(shape.centroid.coords[0], 2).tolist(), "height": high, "known": "guess" if high is None else "height"}
            out.append((row, str(one["id"]), np.array(shape.exterior.coords[:-1]), np.zeros(2)))
        return fetched(plan, here, Frame(plan["frame"]), [r[2] for r in out]), Grid(here / plan["ground"]), [LineString(line) for line in plan.get("streets", [])], out
    source = json.loads((here / plan["map"] / "map.json").read_text())
    changes = here / plan["map"] / "changes.json"
    changes = json.loads(changes.read_text()) if changes.is_file() else {}
    # As the houses stand in the game, and as they stood when the laser saw them.
    now, then = Map(here / plan["map"] / "map.osm", changes), Map(here / plan["map"] / "map.osm", {k: v for k, v in changes.items() if k not in ("move", "aside")})
    for one in (now, then): one.place(source["box"])
    town = here / plan["town"]
    ground = Ground(town)
    lanes = [LineString(np.reshape(row["points"], (-1, 3))[:, ::2]) for row in json.loads((town / "network.json").read_text())["lanes"]]
    rows = []
    for row in json.loads((town / "buildings.json").read_text()):
        for k, (shape, was) in enumerate(zip(polygons(now.area(row["id"])), polygons(then.area(row["id"])))):
            by = np.array(shape.centroid.coords[0]) - was.centroid.coords[0]
            rows.append((row, row["id"] if k == 0 else f"{row['id']}-{k}", np.array(was.exterior.coords[:-1]), by))
    return fetched(plan, here, now.plane, [r[2] for r in rows]), ground, lanes, rows


def shifts(plan, here):
    surveys, ground, _, rows = opened(plan, here)
    out = {}
    for row, name, ring, by in rows:
        found = next((f for f in (shift(ring, s, ground, by) for s in surveys) if f), None)
        if found: out[name] = found
    return out


def make(plan, here):
    surveys, ground, lanes, rows = opened(plan, here)
    if plan.get("wings"):
        by_hand, cut = plan.get("given", {}), []
        taken = {r[1] for r in rows} | by_hand.keys()
        for row, name, ring, by in rows:
            pieces = [ring] if name in by_hand or rounds(np.asarray(ring)[:, :2]) else massing.wings(ring)
            # The largest keeps the name, and what is known about it.
            for k, piece in enumerate(pieces):
                own = name + "abcdefghijklmnop"[k - 1] if k else name
                if k and own in taken: raise SystemExit(f"{own} would be a wing of {name}, and is another house")
                cut.append((row, own, piece, by))
        rows = cut
    streets = shapely.STRtree(lanes)
    out, blind, given, roofs = [], plan.get("unseen", {}), plan.get("given", {}), massing.usual(plan)
    for name, one in given.items():
        if lost := {"at", "yaw", "parts"} - one.keys(): raise SystemExit(f"{name} is given without {', '.join(sorted(lost))}")
    for row, name, ring, by in rows:
        one = given.get(name) and {**given[name], "off": 0.0} or next((o for o in (seen(ring, s, ground, by, plan.get("most", MOST), roofs) for s in surveys) if o), None)
        known = one is not None or name in given
        if not known:
            # Heights of the town are those of a flat roof: half of ours lies under its eaves.
            rise = blind.get("rise", 1.3)
            eave = max(row["height"] - rise / 2, 2.2) if row["known"] != "guess" else blind.get("eave", 2.7)
            one = guessed(ring, eave, rise, roofs["steep"])
        if name not in given: one = {**one, "at": np.round(np.array(one["at"]) + by, 2).tolist()}
        if lanes and name not in given: one = massing.face(one, lanes[streets.nearest(Point(one["at"]))])
        out.append({"id": name, "use": row["use"], **({"name": row["name"]} if row["name"] else {}), "home": row["middle"], "seen": known, **settled(one, ground)})
    for name in given.keys() - {r[1] for r in rows}:
        if "use" not in given[name]: raise SystemExit("The map has no " + name)
    out += [{"id": name, "seen": True, "off": 0.0, **settled(one, ground)} for name, one in given.items() if name not in {r[1] for r in rows}]
    if "photo" in plan:
        from PIL import Image
        from .tones import read
        photo = plan["photo"]
        Image.MAX_IMAGE_PIXELS = None
        # Its roof lies in the picture where the laser saw it, and not where the house went out of a road.
        was = {name: by for _, name, _, by in rows if name not in given}
        there = [{**one, "at": (np.array(one["at"]) - was.get(one["id"], 0)).tolist()} for one in out]
        read(there, np.asarray(Image.open(here / photo["file"]).convert("RGB")), np.array(photo["area"]["at"]), photo["step"], photo.get("lift", 0.0), photo.get("gain", 1.0))
        out = [{**one, "at": own["at"]} for one, own in zip(there, out)]
    return {"houses": out}


def main(file, out):
    here, plan = file.resolve().parent, json.loads(file.read_text())
    said = make(plan, here)
    from .dress import dress
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(said, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    did = dress(said, json.loads((here / plan["style"]).read_text()), out, text.encode())
    (out / "houses.json").write_text(text + "\n")
    rows = said["houses"]
    off = [h["off"] for h in rows if h["seen"]]
    print(len(rows), "houses,", len(off), "with the roof that a survey saw, off by", round(float(np.median(off)), 2) if off else 0.0, "m;", sum("roof" in h or "deck" in h for h in rows), "with its colour;", did)


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("plan", type=Path)
    ask.add_argument("out", type=Path, nargs="?")
    ask.add_argument("--shifts", action="store_true", help="only say which outlines lie beside their houses")
    a = ask.parse_args()
    if a.shifts:
        for name, (by, there, before) in shifts(json.loads(a.plan.read_text()), a.plan.resolve().parent).items(): print(json.dumps(name), json.dumps(by), f"fills {there:.0%} of its outline there, and {before:.0%} where it is")
    elif a.out: main(a.plan, a.out)
    else: ask.error("where to?")
