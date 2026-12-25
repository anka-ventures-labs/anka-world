"""Roads through open country: the ground made as level across them as roads are, bridges carried over it, and what the town leaves to the landscape.

A height model knows a road as bumps. Here every road gets one smooth height along its middle, all roads together, so that they meet where they meet.
The ground takes that height across the road and a little beyond, and eases back into its own. A bridge spans what lies between its ends, and the
ground below it stays as it was surveyed. `heights` among the corrections, {"way/1": [[lon, lat, height], ...]}, tells what was measured on a deck.
`decks`, {"way/1": [[lon, lat], [lon, lat]]}, tells where a bridge begins and ends that is shorter than its line on the map: before and after it the road lies on the ground.
"""
import math

import numpy as np
import shapely
from scipy import sparse
from scipy.sparse.linalg import spsolve
from shapely.ops import substring

from .town import join

STEP = 2.0
# What was measured on a deck counts as much more than a point of the ground, and is not doubted.
KNOWN = 30.0
# beside: metres next to a road that the town draws. ease: metres from the road's own level back to the ground. smooth: waves in the ground shorter than
# this do not reach the road. doubt: metres off a smooth road at which the ground there begins to count for less. deck: how thick a bridge is at least, so that no ground comes through it.
# How far below the asphalt the ground stays where both would lie at the end of a bridge.
LOWER = 0.2
USUAL = {"beside": 4.0, "ease": 6.0, "smooth": 60.0, "doubt": 0.7, "deck": 1.5}


def spans(road): return road.tags.get("bridge", "no") not in ("no", "abandoned")


def pieces(roads, town):
    """(road, line, whether it is a bridge) for all of each road, a bridge without its banks."""
    decks = {w: [town.plane.metres(*p) for p in ends] for w, ends in town.changes.get("decks", {}).items()}
    if lost := set(decks) - set(town.ways): raise SystemExit("The map has no " + ", ".join(sorted(lost)))
    for r, road in sorted(roads.items()):
        ends = [road.line.project(shapely.Point(p)) for w in road.ways if w in decks for p in decks[w]]
        if not spans(road) or not ends:
            yield road, road.line, spans(road)
            continue
        a, b, long = min(ends), max(ends), road.line.length
        for s, t, over in ((0, a, False), (a, b, True), (b, long, False)):
            if t - s > 0.5: yield road, substring(road.line, s, t), over


def profiles(roads, heights, how, known={}):
    """A height every two metres or so along each road, bent as little as the ground allows. Returns id -> (metres along, heights)."""
    count, want, weight = 0, [], []
    rows, cols, vals, n = [], [], [], 0
    def add(high, sure):
        nonlocal count
        want.append(high); weight.append(sure)
        count += 1
        return count - 1
    knot, along, ends = {}, {}, {}
    for r, road in sorted(roads.items()):
        long = road.line.length
        parts = max(math.ceil(long / STEP), 2)
        s = np.linspace(0, long, parts + 1)
        at = shapely.get_coordinates(shapely.line_interpolate_point(road.line, s))
        y, sure = heights(at[:, 0], at[:, 1]), 0.0 if spans(road) else 1.0
        sure = np.full(len(s), sure)
        for w in road.ways:
            if w not in known: continue
            p = np.asarray(known[w], float)
            q = shapely.line_locate_point(road.line, shapely.points(p[:, :2]))
            on, order = (s >= q.min()) & (s <= q.max()), np.argsort(q)
            y, sure = np.where(on, np.interp(s, q[order], p[order, 2]), y), np.where(on, KNOWN, sure)
        ids = []
        for k in range(parts + 1):
            end = road.ends[0] if k == 0 else road.ends[1] if k == parts else None
            if end is None: ids.append(add(y[k], sure[k]))
            elif end not in knot:
                knot[end] = add(y[k], sure[k])
                ids.append(knot[end])
            else:
                i = knot[end]
                # The ends of a bridge lie where the roads to it do.
                if sure[k] > weight[i]: want[i], weight[i] = y[k], sure[k]
                ids.append(i)
        along[r] = (s, ids)
        ends.setdefault(road.ends[0], []).append((r, 1, at[1] - at[0], s[1]))
        ends.setdefault(road.ends[1], []).append((r, -2, at[-2] - at[-1], s[1]))
    def bend(a, b, c, h, k, stiff):
        """No bend at b, h after a and k before c."""
        nonlocal n
        w = 2 / (h + k) * stiff * math.sqrt((h + k) / 2 / STEP)
        for i, v in ((a, w / h), (b, -w / h - w / k), (c, w / k)): rows.append(n); cols.append(i); vals.append(v)
        n += 1
    soft = (how["smooth"] / (2 * math.pi)) ** 2
    for r, (s, ids) in along.items():
        h = s[1]
        # A bridge is as good as straight, whatever its ends would like.
        for a, b, c in zip(ids, ids[1:], ids[2:]): bend(a, b, c, h, h, soft * (30 if spans(roads[r]) else 1))
    for i, meet in ends.items():
        for x, (r, k, d, h) in enumerate(meet):
            for q, l, e, g in meet[x + 1:]:
                # Whoever drives straight on across a junction feels no step in it.
                if d @ e < -0.85 * math.hypot(*d) * math.hypot(*e): bend(along[r][1][k], knot[i], along[q][1][l], h, g, soft)
    b = sparse.csr_matrix((vals, (rows, cols)), shape=(n, count))
    want, sure = np.array(want), np.array(weight)
    if not sure.any(): raise SystemExit("Bridges alone make no road")
    w = sure
    for _ in range(12):
        y = spsolve((b.T @ b + sparse.diags(w + 1e-9)).tocsc(), (w + 1e-9) * want)
        # Where the ground is far from every smooth road, it is a bank beside the line or the hole that was left when a bridge was taken out of the model.
        w = sure / (1 + ((want - y) / how["doubt"]) ** 2 * (sure < KNOWN)) ** 2
    return {r: (s, y[ids]) for r, (s, ids) in along.items()}


def seams(own, hides, x, z, land, street):
    """Where the ground of the town ends above that of the landscape, as [(a, b, heights below, heights above)], with the landscape on the right from a to b. Beside the asphalt one sees into it."""
    out = []
    for down in (False, True):
        first, second = (own[:, :-1], own[:, 1:]) if down else (own[:-1], own[1:])
        for j, i in zip(*np.nonzero(first != second)):
            a, b = ((j, i + 1), (j + 1, i + 1)) if down else ((j + 1, i), (j + 1, i + 1))
            if not (hides[a] or hides[b]): continue
            # Along x the right is where z grows, along z it is where x falls.
            if first[j, i] == down: a, b = b, a
            out.append(tuple((float(x[k]), float(z[n])) for n, k in (a, b)) + tuple((float(of[a]), float(of[b])) for of in (land, street)))
    return out


def grade(ground, town, made, rules):
    """ground is { cell, x, z, y: rows from north to south }. Returns what streets lie on, what the landscape is, the cells that streets own, and
    the shape in which the town draws."""
    how, cell = USUAL | (rules["country"] if isinstance(rules["country"], dict) else {}), ground["cell"]
    raw = np.asarray(ground["y"], float)
    x, z = ground["x"] + np.arange(raw.shape[1]) * cell, ground["z"] + np.arange(raw.shape[0]) * cell
    x0, z0, x1, z1 = town.box.bounds
    # A box in degrees is a tenth of a millimetre off.
    if x0 < x[0] - 0.01 or z0 < z[0] - 0.01 or x1 > x[-1] + 0.01 or z1 > z[-1] + 0.01: raise SystemExit("The heights do not cover the map")
    from .ground import Slope
    heights = Slope(dict(cell=cell, x=x[0], z=z[0], columns=len(x), rows=len(z), y=raw))
    roads = {r: road for r, road in made["roads"].items() if not road.foot}
    known = {w: [[*town.plane.metres(*p[:2]), p[2]] for p in line] for w, line in town.changes.get("heights", {}).items()}
    if lost := set(known) - set(town.ways): raise SystemExit("The map has no " + ", ".join(sorted(lost)))
    found = profiles(roads, heights, how, known)
    gx, gz = np.meshgrid(x, z)
    spots = shapely.points(gx, gz)
    flat, ease = cell * 1.5, how["ease"]
    total, share, cover = np.zeros((3, *raw.shape))
    deck = np.full(raw.shape, np.nan)
    parts = list(pieces(roads, town))
    def near(line, reach, cap):
        a0, b0, a1, b1 = line.buffer(reach).bounds
        i0, i1, j0, j1 = np.searchsorted(x, a0), np.searchsorted(x, a1), np.searchsorted(z, b0), np.searchsorted(z, b1)
        part = (slice(j0, j1), slice(i0, i1))
        inside = shapely.contains_xy(line.buffer(reach, cap_style=cap), gx[part], gz[part])
        return part, inside
    for road, line, over in parts:
        s, y = found[road.id]
        reach = road.half + flat
        if over:
            part, inside = near(line, reach, "flat")
            deck[part] = np.where(inside, np.interp(shapely.line_locate_point(road.line, spots[part]), s, y), deck[part])
            continue
        part, inside = near(line, reach + ease, "round")
        d = shapely.distance(line, spots[part])
        t = np.clip((d - reach) / ease, 0, 1)
        w = np.where(inside, 1 - t * t * (3 - 2 * t), 0)
        # Where two roads run together, whoever is nearer counts more.
        k = w / (d / road.half + 0.3) ** 2
        total[part] += k * np.interp(shapely.line_locate_point(road.line, spots[part]), s, y)
        share[part] += k
        cover[part] = np.maximum(cover[part], w)
    land = np.where(share > 0, raw * (1 - cover) + total / np.maximum(share, 1e-9) * cover, raw)
    street = np.where(np.isnan(deck), land, deck)
    # Cells beside a road are the town's, whole ones, so that it and the landscape meet along straight lines.
    boxes = shapely.box(gx[:-1, :-1], gz[:-1, :-1], gx[1:, 1:], gz[1:, 1:])
    beside = join([line.buffer(r.half + max(how["beside"], max(r.walk) + cell)) for r, line, over in parts if not over] + [r.line.buffer(r.half + 0.5) for r in made["roads"].values() if r.foot and not spans(r)])
    own = np.zeros(boxes.shape, bool)
    shapely.prepare(beside)
    own |= shapely.intersects(beside, boxes) & shapely.covers(town.box, boxes)
    decks = [(r, line) for r, line, over in parts if over]
    bridged = np.zeros(boxes.shape, bool)
    for road, line in decks:
        back = min(cell * 1.5, line.length / 3)
        under = substring(line, back, line.length - back).buffer(road.half + how["beside"], cap_style="flat")
        bridged |= shapely.intersects(under, boxes)
    own &= ~bridged
    # Nothing of the ground comes through a bridge.
    free = np.ones(raw.shape, bool)
    for a in (slice(None, -1), slice(1, None)):
        for b in (slice(None, -1), slice(1, None)): free[a, b] &= ~own
    land = np.where(free & ~np.isnan(deck), np.minimum(np.where(np.isnan(deck), 0, land), deck - how["deck"]), land)
    # Where both draw, both have the height of the road, or there is a step between them at the end of a bridge.
    land = np.where(free, land, street)
    # The two meet in steps under a bridge that runs aslant, and a cell of the landscape with three corners there would lie in the road. It stays a hand below it, where the road covers that.
    hides = np.zeros(raw.shape, bool)
    for a in (slice(None, -1), slice(1, None)):
        for b in (slice(None, -1), slice(1, None)): hides[a, b] |= bridged
    hides &= ~free
    if hides.any(): hides[hides] = shapely.contains(join([r.strip(max(r.half - 0.2, 0.1)) for r in roads.values()]), spots[hides])
    land = np.where(hides, street - LOWER, land)
    # In the steps in which both are kept.
    from ..landscape.heights import even
    town.seams = seams(own, hides, x, z, even(land), even(street))
    town.own = join([*boxes[own], *(r.strip(r.half) for r in roads.values() if spans(r))]).intersection(town.box)
    return street, land, own, found
