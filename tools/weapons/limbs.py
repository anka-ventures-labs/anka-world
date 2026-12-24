"""Shafts, prongs, sockets and rings made from measures, and how grown wood and forged iron look on them. Used by dress.py.

A recipe's ``limbs`` are bodies swept along a line:

    {"name": "Spike", "material": "Head", "finish": "iron", "path": [[x, y, z], ...], "size": [[wide, thick], ...],
     "corner": [2, 1.4, ...], "sides": 24, "step": 0.02, "ends": [0.004, 0], "uneven": 0.03, "knots": [[along, degrees, size, high], ...]}

``size`` is the whole width and thickness at each point of the path in metres, or one diameter. ``corner`` is the shape of the section: 2 is round,
1 a diamond, 4 nearly a square, for all or for each point. ``ends`` rounds the first and the last end over so many metres, down to
``blunt``, the share of the thickness that stays flat (a half). ``knots`` are swellings where
a twig was, metres from the start and degrees round. ``uneven`` is how much the thickness wavers, as a share, about every 25 mm. A path that ends where it began is a ring.
The line and the frame are those of tools/solids/tube.py. Each limb is unrolled in strips, and all of a material share one picture at one scale.

A finish with ``wood`` or ``forged`` gets a grain or hammer marks in colour, gloss and relief: see `wood` and `iron`. Lengths are metres.
Needs numpy and scipy."""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.solids.tube import tube  # noqa: E402

GAP = .004  # of the picture, between two strips


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def limb(recipe):
    """One closed body, unrolled in metres. `pack` gives it its place in the picture."""
    points = np.array(recipe["path"], float)
    size = np.array([[s, s] if np.isscalar(s) else s for s in recipe["size"]], float) / 2
    corner = np.broadcast_to(np.asarray(recipe.get("corner", 2), float), len(points))
    ring = np.allclose(points[0], points[-1])
    sides, step = recipe.get("sides", 24), recipe.get("step", .02)
    if len(size) != len(points) or sides % 4:
        raise ValueError(f"{recipe['name']}: a size for each point of the path, and sides by fours")
    at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    long = at[-1]
    # Rows where something happens: at each point given, round each knot and over the rounded ends.
    ends, blunt, knots = recipe.get("ends", [0, 0]), recipe.get("blunt", .5), recipe.get("knots", [])
    bow = np.array([0, .06, .22, .5, 1])
    rows = [np.linspace(0, long, max(int(long / step), 2) + 1), at, bow * ends[0], long - bow * ends[1]]
    rows += [k[0] + k[2] * np.linspace(-1.5, 1.5, 9) for k in knots]
    rows = np.sort(np.concatenate(rows))
    rows = rows[(rows >= 0) & (rows <= long)]
    rows = rows[np.r_[True, np.diff(rows) > 2e-4]]
    rows[-1] = long
    kind = "periodic" if ring else "natural"
    curve = CubicSpline(at, points, bc_type=kind)
    line, onward = curve(rows), unit(curve(rows, 1))
    half, power = PchipInterpolator(at, size)(rows), PchipInterpolator(at, corner)(rows)[:, None]
    if "uneven" in recipe and not ring:
        steps = max(int(long / .025), 3) + 1
        rng = np.random.default_rng([ord(letter) for letter in recipe["name"]])
        half = half * (1 + recipe["uneven"] * PchipInterpolator(np.linspace(0, long, steps), rng.uniform(-1, 1, (steps, 2)))(rows))
    for end, far in ((ends[0], rows), (ends[1], long - rows)):
        if end:
            share = np.clip(far / end, 0, 1)
            half = half * (blunt + (1 - blunt) * np.sqrt(1 - (1 - share) ** 2))[:, None]

    skin = tube(line, 1.0, sides)[0]
    way = np.asarray(skin[1]).reshape(len(rows), sides + 1, 3)
    side = way[:, 0] - onward * (way[:, 0] * onward).sum(1, keepdims=True)  # its way along is that of evenly spaced rows
    side = unit(side)[:, None]
    up = np.cross(onward, side[:, 0])[:, None]
    angle = np.linspace(0, 2 * np.pi, sides + 1)
    round_ = lambda v: np.sign(v) * np.abs(np.where(np.abs(v) < 1e-9, 0, v)) ** (2 / power)
    grid = line[:, None] + side * (round_(np.cos(angle))[..., None] * half[:, None, :1]) + up * (round_(np.sin(angle))[..., None] * half[:, None, 1:])
    grid[:, -1] = grid[:, 0]
    if ring:
        grid[-1] = grid[0]
    marks = []
    for along, degrees, wide, high in knots:
        turn = np.radians(degrees)
        near = np.argmin(abs(rows - along))
        out = side[near, 0] * np.cos(turn) + up[near, 0] * np.sin(turn)
        spot = line[near] + out * half[near].mean()
        far = np.linalg.norm(grid - spot, axis=2)
        grid += (grid - line[:, None]) / np.linalg.norm(grid - line[:, None], axis=2, keepdims=True).clip(1e-6) * (high * np.exp(-(far / (.62 * wide)) ** 2))[..., None]
        marks.append((spot + out * high, out, wide))

    # Directions from the shape itself, so that swellings and flats shade as they are.
    around = np.roll(grid[:, :-1], -1, 1) - np.roll(grid[:, :-1], 1, 1)
    if ring:
        onward = np.r_[grid[1:], grid[1:2]] - np.r_[grid[-2:-1], grid[:-1]]
    else:
        onward = np.gradient(grid, axis=0)
    normal = np.cross(around, onward[:, :-1])
    normal *= np.sign((normal * way[:, :-1]).sum((1, 2)).sum() or 1)
    normal = unit(normal)
    normal = np.concatenate([normal, normal[:, :1]], 1)

    # Unrolled: x along, y round, in metres, the longest way round for the whole length.
    girth = np.linalg.norm(np.diff(grid, axis=1), axis=2).sum(1).max()
    u, v = np.meshgrid(rows, np.linspace(0, girth, sides + 1), indexing="ij")
    quads = np.arange(len(rows) - 1)[:, None] * (sides + 1) + np.arange(sides)
    a, b, c, d = quads, quads + 1, quads + sides + 1, quads + sides + 2
    face = np.stack([np.stack([a, c, b], -1), np.stack([b, c, d], -1)], 2).reshape(-1, 3)
    spot, flat = [grid.reshape(-1, 3)], [np.c_[u.ravel(), v.ravel()]]
    normals, faces, charts = [normal.reshape(-1, 3)], [face], [np.zeros(len(rows) * (sides + 1), int)]
    if not ring:
        for k, sign in ((0, -1), (-1, 1)):
            first = sum(map(len, spot))
            out = unit(line[k] - line[k - sign])
            spot.append(np.r_[line[k][None], grid[k]])
            normals.append(np.broadcast_to(out, (sides + 2, 3)))
            r = np.linalg.norm(grid[k] - line[k], axis=1)
            flat.append(np.r_[[[0, 0]], np.c_[r * np.cos(angle), r * np.sin(angle)]] + r.max())
            faces.append(first + np.c_[np.zeros(sides, int), np.arange(1, sides + 1), np.arange(2, sides + 2)])
            charts.append(np.full(sides + 2, len(charts)))
    piece = dict(name=recipe["name"], material=recipe.get("material", recipe["name"]), spot=np.concatenate(spot), normal=np.concatenate(normals),
                 uv=np.concatenate(flat), face=np.concatenate(faces), chart=np.concatenate(charts), knots=marks, whole=long)
    corner_a, corner_b, corner_c = (piece["spot"][piece["face"][:, k]] for k in range(3))
    way = np.cross(corner_b - corner_a, corner_c - corner_a)
    wrong = (way * piece["normal"][piece["face"]].sum(1)).sum(1) < 0
    piece["face"][wrong] = piece["face"][wrong][:, ::-1]
    return piece


def cut(piece, longest):
    """The body's charts, its skin in strips no longer than this: [(corners in the piece, places in metres, faces)]."""
    out = []
    for chart in range(piece["chart"].max() + 1):
        face = piece["face"][piece["chart"][piece["face"][:, 0]] == chart]
        x = piece["uv"][face][..., 0]
        low, high = x.min(1), x.max(1)  # the rows a triangle lies between. Both of a quad go together
        parts = max(int(np.ceil(np.ptp(x) / longest)), 1) if chart == 0 else 1
        which = np.minimum(((low + high) / 2 - x.min()) / (np.ptp(x) / parts), parts - 1).astype(int)
        for k in range(parts):
            if (which == k).any():
                used, again = np.unique(face[which == k], return_inverse=True)
                out.append((used, piece["uv"][used] - piece["uv"][used].min(0), again.reshape(-1, 3)))
    return out


def shelves(sizes, scale):
    """Where each strip goes when all are laid on shelves, highest first, or nothing if they do not fit."""
    places, x, y, high = [None] * len(sizes), GAP, GAP, 0
    for k in sorted(range(len(sizes)), key=lambda k: -sizes[k][1]):
        w, h = sizes[k] * scale
        if x + w + GAP > 1:
            x, y, high = GAP, y + high + GAP, 0
        if x + w + GAP > 1 or y + h + GAP > 1:
            return None
        places[k] = (x, y)
        x, high = x + w + GAP, max(high, h)
    return places


def pack(pieces):
    """Gives the limbs of one material their places in its picture, all at the largest scale that fits."""
    low, high, best = 0., 4 / min(p["whole"] for p in pieces), None
    for _ in range(40):
        scale = (low + high) / 2
        strips = [cut(p, (1 - 2.5 * GAP) / scale) for p in pieces]
        places = shelves([np.ptp(s[1], axis=0) for row in strips for s in row], scale)
        if places is None:
            high = scale
        else:
            low, best = scale, (scale, strips, places)
    scale, strips, places = best
    places, out = iter(places), []
    for p, row in zip(pieces, strips):
        start = np.cumsum([0] + [len(s[0]) for s in row])
        used = np.concatenate([s[0] for s in row])
        out.append({**p, "spot": p["spot"][used], "normal": p["normal"][used], "uv": np.concatenate([s[1] * scale + next(places) for s in row]),
                    "face": np.concatenate([s[2] + k for s, k in zip(row, start)])})
        out[-1].pop("chart")
    return out


def slopes(height, place, tangent, normal, owner):
    """How far the surface leans, along the texture's two directions, from a relief in metres."""
    out = np.zeros((*height.shape, 2))
    side = unit(tangent[..., :3])
    over = np.cross(normal, side) * np.sign(tangent[..., 3:] + 1e-9)
    for axis in (0, 1):
        there, back = np.roll(owner, -1, axis), np.roll(owner, 1, axis)
        good = (owner >= 0) & (there == owner) & (back == owner)
        step = np.roll(place, -1, axis) - np.roll(place, 1, axis)
        rise = np.roll(height, -1, axis) - np.roll(height, 1, axis)
        far = (step ** 2).sum(-1)
        good &= (far > 1e-14) & (far < 1e-4)
        lean = np.where(good, rise / np.maximum(far, 1e-14), 0)[..., None] * step
        out[..., 0] -= (lean * side).sum(-1)
        out[..., 1] -= (lean * over).sum(-1)
    return out


def close(spot, mine, others, reach):
    """1 in the open, less where another body stands within `reach`: the dark of a joint."""
    points = [p["spot"] for p in others if p["name"] != mine]
    points += [p["spot"][p["face"]].mean(1) for p in others if p["name"] != mine]
    if not points:
        return np.ones(len(spot))
    far = cKDTree(np.concatenate(points)).query(spot, distance_upper_bound=reach * 3, workers=-1)[0]
    return 1 - .85 * np.exp(-(np.where(np.isfinite(far), far, 1e3) / reach) ** 2)


def cloud(place, grain, seed):
    """Smooth noise in space, about -1 to 1. As dress.cloud, ten times as fast: a table of 64 steps each way that repeats."""
    table = np.random.default_rng(seed).uniform(-1, 1, (64, 64, 64)).astype("f4")
    total = np.zeros(len(place), "f4")
    for octave in range(4):
        at = place * 2 ** octave / grain + seed * 17.31 + octave * 7.7
        cell = np.floor(at)
        at -= cell
        at = cell % 64 + at * at * (3 - 2 * at)
        total += ndimage.map_coordinates(table, at.T, order=1, mode="grid-wrap", output="f4") * .5 ** octave
    return total * (1.6 / 1.875)


def ramp(x, low, high):
    x = np.clip((x - low) / (high - low), 0, 1)
    return x * x * (3 - 2 * x)


def mix(a, b, share):
    return a + (b - a) * share[..., None]


def wood(spot, normal, look, base, rough, knots, linear, seed):
    """A shaft of one grown piece: lines along the grain that go round each knot, pores, skin of the bark left in hollows, the flats of the scraper,
    and where hands were a darker polish. ``wood``: "dark" the colour of lines and pores, "lines" and "pores" how strong, "bark" {"colour", "much"},
    "scraped" how deep in metres, "hands" [[place along the axis, reach, how much], ...] with "handled" their colour. "axis" is the grain's way, Z."""
    plan = look["wood"]
    axis = unit(np.array(plan.get("axis", [0, 0, 1]), float))
    along = spot @ axis
    q = spot - along[:, None] * axis
    eyes = []
    for centre, out, wide in knots:
        near = np.flatnonzero(((spot - centre) ** 2).sum(1) < (6 * wide) ** 2)
        side = unit(np.cross(out, axis))
        up, over = (spot[near] - centre) @ axis, (spot[near] - centre) @ side
        front = ramp((spot[near] - centre) @ out / wide, -1.1, -.35)  # nothing of it on the far side
        q[near] -= side * (over * .8 * front * np.exp(-(up / (1.5 * wide)) ** 2 - (over / (1.2 * wide)) ** 2))[:, None]
        eyes.append((near, np.hypot(up / 1.3, over) / (.5 * wide) + 9 * (1 - front)))
    line = lambda fine, long, k: cloud(q + (along * fine / long)[:, None] * axis, fine, seed + k)
    rings, fibre = line(.0045, .16, 11), line(.0011, .035, 12)
    pores = ramp(line(.0006, .009, 13), .12, .5) * ramp(rings, -.35, .45)
    flats = line(.0085, .11, 14)
    broad = cloud(spot, .13, seed + 15)
    dark, strong = linear(plan["dark"]), plan.get("lines", .5)
    colour = mix(base * (1 + .22 * strong * fibre + .1 * broad)[:, None], dark, np.clip(strong * ramp(rings, .0, .75), 0, 1) * .6)
    colour = mix(colour, dark * .7, pores * plan.get("pores", .5))
    height = plan.get("scraped", .0002) * flats + .00003 * fibre - .00007 * pores
    rough = rough + .06 * fibre + .1 * pores
    hands = np.zeros(len(spot))
    for place, reach, much in plan.get("hands", ()):
        hands = np.maximum(hands, much * np.exp(-((along - place) / reach) ** 2 * (1 + .5 * broad)))
    hands = np.clip(hands * (1 + .35 * cloud(spot, .02, seed + 16)), 0, 1)
    colour = mix(colour, colour * linear(plan.get("handled", [214, 170, 118])) / linear([225, 205, 172]), hands)
    colour = mix(colour, dark * .45, hands * pores * .5)
    rough = rough - .2 * hands
    if "bark" in plan:
        left = ramp(line(.0032, .034, 17) + .8 * broad - .5 * flats, 1.25 - plan["bark"]["much"], 1.45 - plan["bark"]["much"]) * (1 - .8 * hands)
        colour = mix(colour, linear(plan["bark"]["colour"]) * (1 + .5 * fibre)[:, None], left * .85)
        height, rough = height + .00012 * left, rough + .18 * left
    sawn = ramp(abs(normal @ axis), .6, .9)  # the ends show their years
    year = np.hypot(q[:, 0] + .0011, np.linalg.norm(q[:, 1:], axis=1)) * (1 + .12 * cloud(spot, .009, seed + 18))
    colour = mix(colour, mix(base * .72, dark * .8, ramp(np.sin(year * 2 * np.pi / .0016), .3, 1) * .55 + ramp(-year, -.0022, -.0008) * .3), sawn)
    height, rough = height * (1 - sawn), rough + .15 * sawn
    for near, eye in eyes:
        eye = eye * (1 + .3 * flats[near] + .12 * fibre[near])
        inside, lip = ramp(-eye, -1.05, -.75), np.exp(-((eye - 1.05) / .16) ** 2)
        ring = .5 + .5 * np.sin(eye * 13 + 3 * fibre[near])
        c = mix(colour[near], dark * (.6 + .25 * ring)[:, None], inside * .8)
        c = mix(c, dark * .3, np.maximum(lip * .75, ramp(-eye, -.34, -.12) * .9))
        colour[near] = mix(c, dark, np.exp(-((eye - 1.2) / .9) ** 2) * (eye > 1) * .35)
        height[near] += -.0003 * ramp(-eye, -.4, 0) - .00025 * lip + .0001 * inside * ring
        rough[near] += .08 * inside
    return colour, rough, height


def iron(spot, normal, look, base, rough, metal, area, linear, seed):
    """Forged iron: one shallow bowl beside the other where the hammer fell, a dark skin of scale that has flaked, rust in what is low, and bright steel
    where it was ground. ``forged``: "blow" how wide a hammer mark is, "deep" how deep, "scale" and "rust" colours, "flaked" how much of the skin is gone,
    "ground" [[x, y, z, reach], ...] places where it is ground and "bright" their colour."""
    plan = look["forged"]
    blow, deep = plan.get("blow", .013), plan.get("deep", .0004)
    rng = np.random.default_rng(seed + 5)
    count = max(int(1.6 * area / blow ** 2), 8)
    # Which side a blow fell on counts too, or it would show through a thin prong.
    both = lambda pick: np.c_[spot[pick], normal[pick] * blow * 1.1]
    centre = rng.permutation(len(spot))[:count]
    far, which = cKDTree(both(centre)).query(both(slice(None)), 5, workers=-1)
    hard = rng.uniform(0, .5, count + 1)[np.minimum(which, count)]
    bowl = np.where(np.isfinite(far), (far / blow) ** 2, 9.) + hard
    height = -np.log(np.exp(-9 * bowl).sum(1)) / 9 * 2.2 * deep
    fine, flake = cloud(spot, .0016, seed + 21), cloud(spot, .013, seed + 22)
    ragged = flake + .45 * cloud(spot, .0035, seed + 23) + .25 * fine
    high = height / deep - np.median(height / deep)  # the ridges between the bowls lose their scale first
    bare = ramp(ragged + .35 * high, .75 - plan.get("flaked", .5), 1.1 - plan.get("flaked", .5))
    pits = ramp(-cloud(spot, .0026, seed + 24) - .3 * high, .5, .8)
    colour = mix(np.broadcast_to(linear(plan["scale"]), spot.shape) * (1 + .3 * fine + .25 * flake)[:, None], base * (1 + .15 * fine)[:, None], bare)
    rough = .62 + .1 * fine + (rough - .02 * fine - .62) * bare
    metal = .72 + (metal - .72) * bare
    height = height - .00003 * bare - .00012 * pits + .000012 * fine
    rust = ramp(cloud(spot, .024, seed + 25) + .5 * pits + .3 * fine - .3 * high, .3, 1.1) * plan.get("rusty", .5)
    colour, rough, metal = mix(colour, linear(plan["rust"]) * (1 + .4 * fine)[:, None], rust), rough + (.85 - rough) * rust, metal * (1 - .75 * rust)
    ground = np.zeros(len(spot))
    for x, y, z, reach in plan.get("ground", ()):
        ground = np.maximum(ground, 1 - ramp(np.linalg.norm(spot - (x, y, z), axis=1) / reach + .22 * flake + .1 * fine, .55, 1))
    if ground.any():
        streak = cloud(spot * (1, 1, .06), .0009, seed + 26)
        colour = mix(colour, linear(plan["bright"]) * (1 + .18 * streak - .35 * pits)[:, None], ground * .92)
        rough, metal = rough + (.33 + .12 * streak + .2 * pits - rough) * ground, metal + (1 - metal) * ground
        height = height * (1 - .65 * ground) + .000008 * streak * ground
    return colour, rough, metal, height
