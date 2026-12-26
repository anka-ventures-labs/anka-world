"""A car park, a forecourt or a yard beside a road, out of a laser survey and a plan drawn over aerial photographs.

    python3 -m tools.streets.lot fit plan.json sheets.json      the heights of its surfaces, from the survey
    python3 -m tools.streets.lot tone plan.json tone.png a.tif b.tif ...          if there are aerial photographs of several years
    python3 -m tools.streets.lot make plan.json sheets.json lot.json

Everything lies in metres along a line, usually the middle of the road, and out from it to the `side`: 1 is the left of the way the line runs, -1 the right. So a kerb that follows
a bend is one straight entry. addons/anka_world/streets/lot.gd shows lot.json, stands cars in its stalls and tells where one can walk and drive.

plan.json:
  line     [[x, z] or [x, y, z], ...]   metres, z to the south. A height is that of the road there, 0 where it says none
  side     1 or -1
  survey, frame    a laser store and where it lies, as in tools/measuring/stones.py. Only `fit` needs them
  datum    {"out": [a, b], "step": 10, "stiff": 3}   where the road's own height is read, which then becomes the line's
  sheets   {name: {"along": [a, b], "out": [a, b], "step": [4, 1], "stiff": 1}}   a surface without a break, so one for the road's edge, one for the pavement, one for the yard
           "meets": [{"sheet": other, "along": [a, b], "out": [a, b], "taper": 1}]   comes down to another one there: a dropped kerb. It is wholly the other at the first `out`
           "copies": other, "by": 0.12   another one, higher by so much, instead of a fit
           "level": 0   as high as the line all over, or by so much more
  areas    [{"finish", "sheet", "outline": [[along, out], ...], "holes": [[[along, out], ...], ...], "drive": true, "walk": true}]
  faces    [{"finish", "line": [[along, out], ...], "top": sheet, "bottom": sheet or metres below}]   upright, seen from the left of its line on a plan with along to the right and out up
  rows     [{"along": first line, "pitch", "count", "out": [a, b], "lean": metres along per metre out, "nose": "in" or "out", "sheet", "paint": "white", "closed": [stalls that nobody parks in]}]
           or {"across": first line out, "pitch", "count", "along": [a, b], "lean": metres out per metre along, "nose": "on" or "back" along the line, ...} for stalls that lie along the road.
           Its lines are painted, and each stall stands in lot.json with the slope of its ground
  marks    [{"paint", "sheet", and one of
            "line": [[along, out], ...], "width": 0.1, "dash": [on, off]
            "fill": [[along, out], ...]
            "hatch": [[along, out], ...], "width", "every", "turn": degrees
            "arrow": [along, out], "turn": degrees, 0 along the line, "long": 3
            "wheelchair": [along, out], "turn", "size": 1.2}]
  things   [{"kind", "at": [along, out], "sheet", "turn": degrees, 0 along the line and 90 out from it, "to": [along, out] for a wall, and whatever else the place wants to know}]
           come out with their place and heading in the world, for the game to put something there
  tone     {"picture": file, "along": [a, b], "out": [a, b], "grey": the value that is left as it is, "least": 0.8, "most": 1.2}   stains and patches of the real ground, which `tone` takes out of
           photographs that rasterio opens. What was there in one year only, as most cars, falls out. What is darker or lighter than the last two is taken for something else that stood there
  grain    [1, 0.7]   how fine the ground is cut, along and out

Needs numpy, scipy, shapely and mapbox_earcut, a tone Pillow, `tone` rasterio, and `fit` laspy and lazrs.
"""
import argparse
import json
import math
from pathlib import Path

import mapbox_earcut
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

FLOOR = 1e-6


class Line:
    """The line that everything is laid out along."""

    def __init__(self, points, side=1):
        at = np.asarray(points, float)
        if at.ndim != 2 or len(at) < 2 or at.shape[1] not in (2, 3) or side not in (1, -1):
            raise SystemExit("A line needs two points or more and a side, 1 or -1")
        self.flat = at[:, [0, -1]]
        self.high = at[:, 1] if at.shape[1] == 3 else np.zeros(len(at))
        steps = np.hypot(*np.diff(self.flat, axis=0).T)
        if steps.min() < FLOOR:
            raise SystemExit("Two points of the line are the same")
        self.along = np.r_[0, np.cumsum(steps)]
        ways = np.diff(self.flat, axis=0) / steps[:, None]
        mean = np.r_[ways[:1], ways[:-1] + ways[1:], ways[-1:]]
        if np.hypot(*mean.T).min() < 0.5:
            raise SystemExit("The line turns back on itself")
        self.ways = mean / np.hypot(*mean.T)[:, None]
        self.side = side

    def frame(self, along):
        """Place, way and outward way at so many metres. Goes straight on past either end."""
        along = np.asarray(along, float)
        inside = np.clip(along, 0, self.along[-1])
        at = np.stack([np.interp(inside, self.along, self.flat[:, i]) for i in (0, 1)], -1)
        way = np.stack([np.interp(inside, self.along, self.ways[:, i]) for i in (0, 1)], -1)
        way /= np.linalg.norm(way, axis=-1, keepdims=True)
        # Left of somebody who walks to the north (-z) is the west (-x).
        out = np.stack([way[..., 1], -way[..., 0]], -1) * self.side
        return at + way * (along - inside)[..., None], way, out

    def world(self, along, out):
        at, _, away = self.frame(along)
        return at + away * np.asarray(out, float)[..., None]

    def height(self, along):
        return np.interp(along, self.along, self.high)

    def back(self, x, z):
        """Metres along and out of points in the world. Not a number for one that no way out leads to, as inside of a bend."""
        at = np.stack([np.asarray(x, float), np.asarray(z, float)], -1)
        marks = np.unique(np.concatenate([np.linspace(a, b, max(2, math.ceil(b - a) + 1)) for a, b in zip(self.along, self.along[1:])]))
        here, way, _ = self.frame(marks)
        along = np.full(len(at), np.nan)
        for i in range(0, len(at), 4096):
            some = at[i : i + 4096]
            # How far ahead of each mark a point lies. Where that turns to behind, its own place is in between, and there may be several.
            ahead = some @ way.T - (here * way).sum(-1)
            far = ((some[:, None] - here[None]) ** 2).sum(-1)
            turns = np.where((ahead[:, :-1] >= 0) & (ahead[:, 1:] <= 0), np.minimum(far[:, :-1], far[:, 1:]), np.inf)
            best, rows = turns.argmin(1), np.arange(len(some))
            near = turns[rows, best]
            low, high = marks[best].copy(), marks[best + 1].copy()
            for _ in range(40):
                middle = (low + high) / 2
                spot, on, _ = self.frame(middle)
                past = ((some - spot) * on).sum(-1) > 0
                low, high = np.where(past, middle, low), np.where(past, high, middle)
            found = np.where(np.isfinite(near), (low + high) / 2, np.nan)
            # Past either end the line goes straight on.
            for end, behind in ((0, ahead[:, 0] < 0), (-1, ahead[:, -1] > 0)):
                aside = far[:, end] - ahead[:, end] ** 2
                take = behind & (aside < near)
                found, near = np.where(take, marks[end] + ahead[:, end], found), np.where(take, aside, near)
            along[i : i + 4096] = found
        spot, _, out = self.frame(along)
        return along, ((at - spot) * out).sum(-1)


# Heights

def axis(ends, step):
    count = max(1, math.ceil((ends[1] - ends[0]) / step - FLOOR))
    return np.linspace(ends[0], ends[1], count + 1)


def bilinear(along, out, s, d):
    """Rows of (index, weight) of the four corners around each point. Past the edge the edge goes on."""
    i = np.clip(np.searchsorted(along, s, "right") - 1, 0, len(along) - 2)
    j = np.clip(np.searchsorted(out, d, "right") - 1, 0, len(out) - 2)
    u = np.clip((s - along[i]) / (along[i + 1] - along[i]), 0, 1)
    v = np.clip((d - out[j]) / (out[j + 1] - out[j]), 0, 1)
    w = len(out)
    at = np.stack([i * w + j, i * w + j + 1, (i + 1) * w + j, (i + 1) * w + j + 1], -1)
    return at, np.stack([(1 - u) * (1 - v), (1 - u) * v, u * (1 - v), u * v], -1)


def fit(s, d, h, spec):
    """A smooth sheet through the ground among points that also hold cars, people and leaves. Those lie above it, so they are the ones that lose their say."""
    from scipy import sparse
    from scipy.sparse.linalg import spsolve

    along, out = axis(spec["along"], spec.get("step", [4, 1])[0]), axis(spec["out"], spec.get("step", [4, 1])[1])
    inside = (s >= along[0]) & (s <= along[-1]) & (d >= out[0]) & (d <= out[-1])
    s, d, h = s[inside], d[inside], h[inside]
    if len(h) < 20:
        raise SystemExit("The survey has nothing there")
    at, weight = bilinear(along, out, s, d)
    count = len(along) * len(out)
    rows = np.repeat(np.arange(len(h)), 4)
    model = sparse.csr_matrix((weight.ravel(), (rows, at.ravel())), (len(h), count))
    # It bends little from one knot to the next, whichever way.
    bends = []
    grid = np.arange(count).reshape(len(along), len(out))
    for lines in (grid, grid.T):
        if lines.shape[0] < 3:
            continue
        a, b, c = lines[:-2].ravel(), lines[1:-1].ravel(), lines[2:].ravel()
        n = np.arange(len(a))
        bends.append(sparse.csr_matrix((np.r_[np.ones(len(a)), -2 * np.ones(len(a)), np.ones(len(a))], (np.r_[n, n, n], np.r_[a, b, c])), (len(a), count)))
    bend = sparse.vstack(bends) if bends else sparse.csr_matrix((0, count))
    stiff = spec.get("stiff", 1.0) * len(h) / count
    # Start from the low ones. A car's roof must not lift the first guess.
    cell = at[np.arange(len(h)), weight.argmax(1)]
    order = np.lexsort((h, cell))
    first = np.r_[0, np.flatnonzero(np.diff(cell[order])) + 1]
    low = np.full(count, np.nan)
    many = np.diff(np.r_[first, len(h)])
    low[cell[order][first]] = h[order][first + (many * 0.2).astype(int)]
    trust = (np.abs(h - low[cell]) < 0.25).astype(float) + 1e-6
    for _ in range(12):
        weighted = model.multiply(trust[:, None]).tocsr()
        ground = spsolve((model.T @ weighted + stiff * bend.T @ bend + 1e-9 * sparse.eye(count)).tocsc(), model.T @ (trust * h))
        off = h - model @ ground
        # 3 cm of noise either way. Above that is something on the ground, below it a stray return.
        trust = np.where(off > 0, 1 / (1 + (off / 0.03) ** 4), 1 / (1 + (off / 0.06) ** 2)) + 1e-6
    kept = trust > 0.5
    return {
        "along": [round(float(v), 3) for v in along], "out": [round(float(v), 3) for v in out],
        "height": [[round(float(v), 3) for v in row] for row in ground.reshape(len(along), len(out))],
        "points": int(kept.sum()), "of": int(len(h)), "off": round(float(np.sqrt(np.mean(off[kept] ** 2))), 4),
    }


def survey(plan, line):
    """The survey's points beside the line: along, out, and height over the road."""
    from tools.measuring import lidar

    lon, lat = plan["frame"]["at"]
    x0, z0 = plan["frame"]["is"]
    east, north = plan["frame"]["metres"]
    ends = [spec[k] for spec in plan["sheets"].values() if "along" in spec for k in ("along", "out")]
    a = min(e[0] for e in ends[::2]), max(e[1] for e in ends[::2])
    zone = plan.get("datum", {"out": ends[1]})["out"]
    o = min([zone[0]] + [e[0] for e in ends[1::2]]), max([zone[1]] + [e[1] for e in ends[1::2]])
    # In pieces, or the box around a slanting strip would be mostly something else.
    boxes = []
    cuts = axis(a, 40)
    for first, last in zip(cuts, cuts[1:]):
        some = line.world(np.array([first, first, last, last]), np.array([*o, *o]))
        west, south = lon + (some[:, 0].min() - x0) / east, lat - (some[:, 1].max() - z0) / north
        boxes.append([west, south, lon + (some[:, 0].max() - x0) / east, lat - (some[:, 1].min() - z0) / north])
    got = lidar.fetch(plan["survey"], boxes)
    s, d = line.back((got["lon"] - lon) * east + x0, (lat - got["lat"]) * north + z0)
    keep = (s >= a[0]) & (s <= a[1]) & (d >= o[0]) & (d <= o[1]) & ~np.isin(got["kind"], (7, 18))
    return s[keep], d[keep], got["z"][keep]


def level(s, d, h, plan, line):
    """Heights over the road, which may itself climb in the survey and lie flat in the game."""
    spec = plan.get("datum")
    if not spec:
        return h - line.height(s), None
    road = fit(s, d, h, {"along": [float(s.min()), float(s.max())], "out": spec["out"], "step": [spec.get("step", 10), 100], "stiff": spec.get("stiff", 3)})
    mean = np.mean(road["height"], 1)
    return h - np.interp(s, road["along"], mean), [[a, round(float(v), 3)] for a, v in zip(road["along"], mean)]


class Sheets:
    """Every sheet's height over the line, from what `fit` saved and what the plan says of it."""

    def __init__(self, plan, fitted):
        self.plan, self.fitted = plan["sheets"], fitted

    def at(self, name, s, d, seen=()):
        if name not in self.plan or name in seen:
            raise SystemExit(f"No such sheet, or one that rests on itself: {name}")
        spec = self.plan[name]
        s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float))
        if "copies" in spec:
            h = self.at(spec["copies"], s, d, (*seen, name)) + spec.get("by", 0)
        elif "level" in spec:
            h = np.full(s.shape, float(spec["level"]))
        else:
            sheet = self.fitted.get(name)
            if sheet is None:
                raise SystemExit(f"{name} has not been fitted")
            at, weight = bilinear(np.array(sheet["along"]), np.array(sheet["out"]), s.ravel(), d.ravel())
            h = (np.array(sheet["height"]).ravel()[at] * weight).sum(-1).reshape(s.shape)
        for meet in spec.get("meets", []):
            taper = max(meet.get("taper", 1.0), FLOOR)
            a, b = meet["along"]
            near = np.clip(1 + np.minimum(s - a, b - s) / taper, 0, 1)
            first, last = meet["out"]
            near = near * np.clip((last - d) / (last - first), 0, 1)
            # From the other's height at its edge, not from wherever that goes on to.
            h = h + near * (self.at(meet["sheet"], s, np.full(s.shape, float(first)), (*seen, name)) - h)
        return h


# Shapes, all in metres along and out

def polygons(shape):
    return [p for p in getattr(shape, "geoms", [shape]) if isinstance(p, Polygon) and p.area > 1e-6]


def cut(shape, along, out):
    """The shape in pieces that lie on one cell each, so that it follows its ground."""
    west, south, east, north = shape.bounds
    along = along[(along > west) & (along < east)]
    out = out[(out > south) & (out < north)]
    along, out = np.r_[west, along, east], np.r_[south, out, north]
    a, o = np.meshgrid(np.arange(len(along) - 1), np.arange(len(out) - 1), indexing="ij")
    cells = shapely.box(along[a.ravel()], out[o.ravel()], along[a.ravel() + 1], out[o.ravel() + 1])
    shapely.prepare(shape)
    whole = shapely.contains_properly(shape, cells) | shapely.covers(shape, cells)
    rest = shapely.intersection(cells[~whole], shape)
    return list(cells[whole]) + [p for piece in rest for p in polygons(piece)]


def triangles(pieces):
    """Corners and triangles of many pieces, corners shared. Counter-clockwise with along to the right and out up."""
    at, index, known = [], [], {}
    for piece in pieces:
        rings = [np.asarray(r.coords)[:-1] for r in (piece.exterior, *piece.interiors)]
        points = np.concatenate(rings)
        made = mapbox_earcut.triangulate_float64(points, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        names = []
        for p in points:
            key = (round(p[0], 4), round(p[1], 4))
            if key not in known:
                known[key] = len(at)
                at.append(key)
            names.append(known[key])
        for a, b, c in made:
            u, v = points[b] - points[a], points[c] - points[a]
            turn = u[0] * v[1] - u[1] * v[0]
            if abs(turn) > 1e-8:
                index += [names[a], names[b], names[c]] if turn > 0 else [names[a], names[c], names[b]]
    return np.array(at, float).reshape(-1, 2), np.array(index, int)


def turned(shape, mark, at):
    return affinity.translate(affinity.rotate(shape, mark.get("turn", 0), (0, 0)), *at)


def wheelchair(size):
    """The sign of access in one piece, `size` high, up along +out: somebody leaning forward in a wheel."""
    sit = LineString([(-0.10, 0.27), (-0.07, -0.02), (0.17, -0.02), (0.27, -0.33), (0.38, -0.29)]).buffer(0.05, cap_style="flat", join_style="mitre")
    arm = LineString([(-0.09, 0.13), (0.13, 0.13)]).buffer(0.04, cap_style="flat")
    head = Point(-0.11, 0.41).buffer(0.075)
    ring = Point(-0.02, -0.2).buffer(0.29).difference(Point(-0.02, -0.2).buffer(0.21))
    # Open where the legs come out of it.
    ring = ring.difference(Polygon([(0.02, -0.12), (0.5, 0.35), (0.5, -0.22), (0.22, -0.2)])).difference(box(-0.3, 0.02, 0.3, 0.3))
    return affinity.scale(unary_union([sit, arm, head, ring]), size, size, origin=(0, 0))


def painted(mark):
    """One mark's outline."""
    width = mark.get("width", 0.1)
    if "line" in mark:
        way = LineString(mark["line"])
        if "dash" in mark:
            on, off = mark["dash"]
            cuts = np.arange(0, way.length, on + off)
            return unary_union([substring(way, c, min(c + on, way.length)).buffer(width / 2, cap_style="flat", join_style="mitre") for c in cuts])
        return way.buffer(width / 2, cap_style="flat", join_style="mitre")
    if "fill" in mark:
        return Polygon(mark["fill"])
    if "hatch" in mark:
        room = Polygon(mark["hatch"])
        far = math.hypot(room.bounds[2] - room.bounds[0], room.bounds[3] - room.bounds[1])
        middle = room.centroid
        lines = [LineString([(-far, y), (far, y)]).buffer(width / 2, cap_style="flat") for y in np.arange(-far, far, mark.get("every", 0.9))]
        return turned(unary_union(lines), mark, (middle.x, middle.y)).intersection(room)
    if "arrow" in mark:
        long = mark.get("long", 3.0)
        head = min(1.1, long * 0.4)
        shaft = box(-long / 2, -0.08, long / 2 - head, 0.08)
        return turned(unary_union([shaft, Polygon([(long / 2 - head, -0.35), (long / 2, 0), (long / 2 - head, 0.35)])]), mark, mark["arrow"])
    if "wheelchair" in mark:
        return turned(wheelchair(mark.get("size", 1.2)), mark, mark["wheelchair"])
    raise SystemExit(f"Nothing to paint in {mark}")


def stalls(row):
    """(middle, way of the nose) of each stall and the lines between them."""
    if "across" in row:
        # The same row with the two ways exchanged.
        if row.get("nose", "on") not in ("on", "back"):
            raise SystemExit("A row across has its noses on or back")
        turned_ = {k: v for k, v in row.items() if k != "across"} | {"along": row["across"], "out": row["along"], "nose": "out" if row.get("nose", "on") == "on" else "in"}
        middles, nose, lines = stalls(turned_)
        return [(s, d) for d, s in middles], nose[::-1], [[point[::-1] for point in line] for line in lines]
    if row.get("nose", "out") not in ("in", "out"):
        raise SystemExit("A row has its noses in or out")
    (a, b), lean = row["out"], row.get("lean", 0.0)
    nose = 1 if row.get("nose", "out") == "out" else -1
    lines = [[[row["along"] + i * row["pitch"], a], [row["along"] + i * row["pitch"] + lean * (b - a), b]] for i in range(row["count"] + 1)]
    middles = [(row["along"] + (i + 0.5) * row["pitch"] + lean * (b - a) / 2, (a + b) / 2) for i in range(row["count"])]
    return middles, (lean * nose, float(nose)), lines


# The whole

class Tone:
    def __init__(self, spec, folder):
        from PIL import Image

        self.spec = spec
        self.light = np.asarray(Image.open(folder / spec["picture"]).convert("L"), float) / 255 / spec["grey"]

    def at(self, s, d):
        """How light the ground is there, 1 being its finish as it is. The picture's rows run out from the line, its columns along it."""
        from scipy.ndimage import map_coordinates

        (a, b), (c, e) = self.spec["along"], self.spec["out"]
        rows, columns = self.light.shape
        where = [(d - c) / (e - c) * rows - 0.5, (s - a) / (b - a) * columns - 0.5]
        return map_coordinates(self.light, where, order=1, mode="nearest")


def middle_of(looks, finishes, least, most, step):
    """The ground of several pictures [picture, out, along, colour] as shares of its finish's own colour. `finishes` numbers them, 0 for none of the lot."""
    from scipy.ndimage import binary_dilation, gaussian_filter

    share = np.ones(looks.shape)
    for finish in np.unique(finishes[finishes > 0]):
        here = finishes == finish
        share[:, here] = looks[:, here] / np.maximum(np.median(looks[:, here], 1, keepdims=True), 1e-6)
    share = np.median(share, 0)
    light = share.mean(-1)
    # A car that comes to the same place every year may be as light as the ground, but seldom of its hue.
    strange = (light < least) | (light > most) | (share.max(-1) - share.min(-1) > 0.1)
    known = (finishes > 0) & ~binary_dilation(strange, iterations=max(1, round(0.4 / step)))
    # What was taken out goes on from around it.
    weight = gaussian_filter(known.astype(float), 1.5 / step)
    around = gaussian_filter(np.where(known, light, 0), 1.5 / step)
    around = np.where(weight > 0.02, around / np.maximum(weight, 0.02), 1.0)
    return np.clip(gaussian_filter(np.where(known, light, around), 0.3 / step), least, most)


def tone(plan, files, step=0.25):
    """The picture that plan["tone"] names, as bytes, from photographs of several years."""
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window
    from scipy.ndimage import map_coordinates

    spec, line = plan["tone"], Line(plan["line"], plan.get("side", 1))
    (a, b), (c, e) = spec["along"], spec["out"]
    s, d = np.meshgrid(a + (np.arange(round((b - a) / step)) + 0.5) * step, c + (np.arange(round((e - c) / step)) + 0.5) * step)
    x, z = np.moveaxis(line.world(s, d), -1, 0)
    lon0, lat0 = plan["frame"]["at"]
    x0, z0 = plan["frame"]["is"]
    east, north = plan["frame"]["metres"]
    looks = []
    for file in files:
        with rasterio.open(file) as photo:
            at = np.array(transform("EPSG:4326", photo.crs, (lon0 + (x - x0) / east).ravel(), (lat0 - (z - z0) / north).ravel()))
            columns, rows = ~photo.transform * at
            left, top = int(columns.min()) - 2, int(rows.min()) - 2
            if left < 0 or top < 0 or columns.max() + 2 > photo.width or rows.max() + 2 > photo.height:
                raise SystemExit(f"{file} does not show all of it")
            seen = photo.read([1, 2, 3], window=Window(left, top, int(columns.max()) + 3 - left, int(rows.max()) + 3 - top)).astype(float)
            looks.append(np.stack([map_coordinates(one, [rows - top - 0.5, columns - left - 0.5], order=1, mode="nearest").reshape(s.shape) for one in seen], -1))
    names = {}
    finishes = np.zeros(s.shape, int)
    for area in plan["areas"]:
        finishes[shapely.contains_xy(Polygon(area["outline"]).buffer(-step), s, d)] = names.setdefault(area["finish"], len(names) + 1)
    share = middle_of(np.array(looks), finishes, spec.get("least", 0.8), spec.get("most", 1.2), step)
    return np.round(share * spec["grey"] * 255).clip(0, 255).astype("u1")


def make(plan, fitted, folder=Path(".")):
    line = Line(plan["line"], plan.get("side", 1))
    sheets = Sheets(plan, fitted)
    stains = Tone(plan["tone"], folder) if "tone" in plan else None
    grain = plan.get("grain", [1.0, 0.7])
    shapes = [Polygon(a["outline"], a.get("holes", [])) for a in plan["areas"]]
    for area, shape in zip(plan["areas"], shapes):
        if not shape.is_valid or shape.area < 0.01:
            raise SystemExit(f"The outline of an area of {area['finish']} crosses itself")
    if not shapes: raise SystemExit("A plan needs an area")
    every = unary_union(shapes)
    lap = sum(s.area for s in shapes) - every.area
    if lap > 0.05 * len(shapes):
        raise SystemExit(f"Areas lie on each other over {lap:.1f} square metres")
    west, south, east, north = every.bounds
    # One grid for all, so that neighbours share their corners and paint lies on the same cells as its ground.
    along = np.arange(math.floor(west / grain[0]), math.ceil(east / grain[0]) + 1) * grain[0]
    out = np.arange(math.floor(south / grain[1]), math.ceil(north / grain[1]) + 1) * grain[1]
    meshes = {}

    def world(s, d, h):
        flat = line.world(s, d)
        return np.stack([flat[:, 0], line.height(s) + h, flat[:, 1]], -1)

    def add(kind, finish, at, lay, index, shade=None):
        """Triangles that face up when they run counter-clockwise on the plan with out to the left of along, as on the left side."""
        if not len(index):
            return
        mesh = meshes.setdefault((kind, finish), {"kind": kind, "finish": finish, "at": [], "normal": [], "lay": [], "tone": [], "index": []})
        faces = index.reshape(-1, 3)
        turn = np.cross(at[faces[:, 1]] - at[faces[:, 0]], at[faces[:, 2]] - at[faces[:, 0]])
        if not np.isfinite(at).all():
            raise SystemExit(f"{finish} has no height or place somewhere")
        if kind != "face":
            # Corners in one line on the plan are not quite in one line round a bend: such a needle may come out turned over, and is left out. Anything wider is a fold.
            over = turn[:, 1] < 0
            longest = np.max([np.linalg.norm(at[faces[:, i]] - at[faces[:, i - 1]], axis=1) for i in range(3)], axis=0)
            if (turn[over, 1] < -0.002 * longest[over]).any():
                raise SystemExit(f"{finish} reaches past the middle of a bend, where the ground would fold over")
            faces, turn = faces[~over], turn[~over]
        normal = np.zeros_like(at)
        for i in range(3):
            np.add.at(normal, faces[:, i], turn)
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
        first = len(mesh["at"])
        mesh["at"] += at.round(4).tolist()
        mesh["normal"] += normal.round(4).tolist()
        mesh["lay"] += lay.round(4).tolist()
        mesh["tone"] += (np.ones(len(at)) if shade is None else shade.round(3)).tolist()
        mesh["index"] += (faces + first).ravel().tolist()

    def flat(kind, finish, sheet, shape, shaded):
        for one in polygons(shape):
            at, index = triangles(cut(one, along, out))
            if not len(index):
                continue
            if line.side < 0:
                index = index.reshape(-1, 3)[:, ::-1].ravel()
            s, d = at.T
            add(kind, finish, world(s, d, sheets.at(sheet, s, d)), at, index, np.full(len(s), float(shaded)) if not isinstance(shaded, bool) else stains.at(s, d) if shaded and stains else None)

    for area, shape in zip(plan["areas"], shapes):
        flat("ground", area["finish"], area["sheet"], shape, area.get("tone", True))
    for face in plan.get("faces", []):
        way = LineString(face["line"])
        cuts = sorted({0.0, way.length, *(way.project(Point(p)) for p in way.coords), *np.arange(0, way.length, grain[0])})
        at = np.array([way.interpolate(c).coords[0] for c in cuts])
        s, d = at.T
        top = sheets.at(face["top"], s, d)
        foot = sheets.at(face["bottom"], s, d) if isinstance(face["bottom"], str) else top - face["bottom"]
        n = len(cuts)
        run = np.arange(n - 1)
        index = np.stack([run, run + 1, run + n, run + 1, run + n + 1, run + n], -1).ravel()
        if line.side < 0:
            index = index.reshape(-1, 3)[:, ::-1].ravel()
        lay = np.r_[np.c_[cuts, np.zeros(n)], np.c_[cuts, top - foot]]
        add("face", face["finish"], np.r_[world(s, d, top), world(s, d, foot)], lay, index)

    places = []
    for number, row in enumerate(plan.get("rows", [])):
        middles, nose, lines = stalls(row)
        if row.get("paint"):
            flat("paint", row["paint"], row["sheet"], unary_union([painted({"line": one, "width": row.get("width", 0.1)}) for one in lines]), False)
        for i, (s, d) in enumerate(middles):
            here, way, away = line.frame(s)
            ahead = way * nose[0] + away * nose[1]
            ahead /= np.linalg.norm(ahead)
            # The ground under its wheels.
            step = np.array(nose) / np.hypot(*nose)
            feet = np.array([[s, d]] * 4) + np.array([[1.4, 0.8], [1.4, -0.8], [-1.4, 0.8], [-1.4, -0.8]]) @ np.array([step, [-step[1], step[0]]])
            corners = world(*feet.T, sheets.at(row["sheet"], *feet.T))
            up = np.cross(corners[0] - corners[3], corners[1] - corners[2])
            up *= np.sign(up[1]) / np.linalg.norm(up)
            middle = line.world(s, d)
            stall = {"row": number, "at": [round(float(v), 3) for v in (middle[0], corners[:, 1].mean(), middle[1])], "nose": [round(float(v), 4) for v in ahead], "up": [round(float(v), 4) for v in up]}
            if i in row.get("closed", []):
                stall["closed"] = True
            places.append(stall)
    for mark in plan.get("marks", []):
        flat("paint", mark["paint"], mark["sheet"], painted(mark), False)

    things = []
    for thing in plan.get("things", []):
        row = {k: v for k, v in thing.items() if k not in ("at", "to", "turn", "sheet")}
        for key, name in (("at", "at"), ("to", "end")):
            if key in thing:
                s, d = (np.array([v], float) for v in thing[key])
                row[name] = world(s, d, sheets.at(thing["sheet"], s, d))[0].round(3).tolist()
        _, way, away = line.frame(thing["at"][0])
        turn = math.radians(thing.get("turn", 0))
        row["nose"] = (way * math.cos(turn) + away * math.sin(turn)).round(4).tolist()
        things.append(row)

    def edges(which):
        shape = unary_union([s.buffer(0.005, join_style="mitre") for a, s in zip(plan["areas"], shapes) if a.get(which, True)])
        rings = []
        for one in polygons(shape):
            for ring in (one.exterior, *one.interiors):
                some = np.asarray(ring.segmentize(4.0).coords)[:-1]
                rings.append(line.world(*some.T).round(3).tolist())
        return rings

    return {"meshes": list(meshes.values()), "stalls": places, "things": things, "walk": edges("walk"), "drive": edges("drive"), "ground": edges("all")}


def main():
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("do", choices=("fit", "tone", "make"))
    ask.add_argument("plan", type=Path)
    ask.add_argument("files", type=Path, nargs="+")
    said = ask.parse_args()
    plan = json.loads(said.plan.read_text())
    if isinstance(plan["line"], str):
        plan["line"] = json.loads((said.plan.parent / plan["line"]).read_text())
    if said.do == "fit":
        line = Line(plan["line"], plan.get("side", 1))
        s, d, h = survey(plan, line)
        h, road = level(s, d, h, plan, line)
        sheets = {name: fit(s, d, h, spec) for name, spec in plan["sheets"].items() if "along" in spec}
        for name, sheet in sheets.items():
            print(f"{name}: {sheet['points']} of {sheet['of']} points, {sheet['off'] * 100:.1f} cm off it")
        said.files[0].write_text(json.dumps({"road": road, "sheets": sheets}, separators=(",", ":")) + "\n")
        return
    if len(said.files) < 2:
        ask.error(f"{said.do} needs a file to read and one to write")
    if said.do == "tone":
        from PIL import Image

        Image.fromarray(tone(plan, said.files[1:])).save(said.files[0])
        return
    lot = make(plan, json.loads(said.files[0].read_text())["sheets"], said.plan.parent)
    said.files[1].write_text(json.dumps(lot, separators=(",", ":")) + "\n")
    print({m["finish"] + " " + m["kind"]: len(m["index"]) // 3 for m in lot["meshes"]}, len(lot["stalls"]), "stalls")


if __name__ == "__main__":
    main()
