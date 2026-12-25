"""The map's lines of roads laid where the roads really are, on an aerial photograph: python3 -m tools.streets.straighten PLAN.json OUT.json

A street traced by hand lies some metres beside itself, most of all in the hills, and has a corner every 25 m. Here every road moves sideways until what lies
under it looks like one road from edge to edge, as smoothly as roads bend. Heights beside the map help, since a road is level across. OUT.json holds `lines` and `heights` for build's corrections.

  map      the folder that fetch.py filled
  photo    a picture made by tools/measuring/aerial.py, and `area` and `step` as given there. Metres east and south of the middle of the map's box
  roads    which `highway` values, such as ["primary", "unclassified"], with the width in metres that each has: {"primary": 7.3}
  reach    how far beside its line a road is looked for, 9 metres
  known    {"way/1": [[x, z, height], ...]}, the height only if known too: what was measured in a better way, as the deck of a bridge that stands high above the ground and so leans over in a photograph
  paint    {"photo", "area", "step", "roads": ["primary"]}: a picture as sharp as there is, 0.3 metres a pixel of NAIP, of the roads that have a yellow line along
           their middle. Asphalt, verge and gravel look alike from above, and an edge is found some 2 metres beside itself. The line is not. Where it is
           worn off or hidden the road goes on smoothly between what was seen, and `known` still counts for more. "reach" beside what was found, 6 metres.
           Where two roads run side by side a line belongs to the one whose place on the map is nearer. A carriageway of one way has its yellow line at the edge, so there only asphalt counts
           "older": ["2022.png"], pictures of the same size from other summers, the best first. A tree that hides the line in one leans another way in the next, or its shade does. They count
           only where those before them show nothing, and as far as they lie beside the first where both show the line, that is taken off
  changes  corrections of your own, as build.py takes them, such as {"remove": ["way/1"]}. They count here and go with the rest into OUT.json
  houses   {"clear": 1.0, "most": 8}: an outline that reaches into a road found here, or within `clear` metres of it, was traced beside itself, mostly under trees. It moves the shortest way
           out, not onto another road or house, and by no more than `most` metres. What finds no such place stays, and is named. Without this no house moves
  leave    ways that stay as they are, and so do those that end where they begin, such as a roundabout. Whatever meets them comes to them

Files are found from the folder of PLAN.json. Look at the result over the photograph (add PICTURE.png X,Z,WIDTH,DEPTH) before you build with it.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon

from .build import surveyed
from .ground import Slope
from .town import HERE, Map, number, one_sided

PATHS = ("footway", "path", "steps", "cycleway", "pedestrian", "bridleway")

STEP = 3.0
SIDE = 0.5
# How often the yellow line is looked for, each time from where it was found before.
TURNS = 4


def even(points, step):
    """The same line with a point every `step` metres."""
    points = np.asarray(points, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    at = np.linspace(0, s[-1], max(round(s[-1] / step), 1) + 1)
    return np.column_stack([np.interp(at, s, points[:, k]) for k in (0, 1)])


def across(line):
    d = np.gradient(line, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    return np.column_stack([-d[:, 1], d[:, 0]])


def smooth(line, metres, step=STEP):
    """Without its wiggles, both ends where they were."""
    if len(line) < 4: return line
    pad = min(len(line) - 1, math.ceil(3 * metres / step))
    whole = np.concatenate([2 * line[0] - line[pad:0:-1], line, 2 * line[-1] - line[-2:-pad - 2:-1]])
    return ndimage.gaussian_filter1d(whole, metres / step, axis=0)[pad:-pad]


def round_(town, way):
    """Whether it goes round in a ring, or is a part of one."""
    return town.ways[way][0] == town.ways[way][-1] or town.tags.get(way, {}).get("junction") in ("roundabout", "circular")


def chains(town, kinds):
    """Ways that go on into each other as one road, as lists of nodes. A ring is a road of its own, and no road comes back to where it has been."""
    ways = {w: [n for n in nodes if n in town.at] for w, nodes in town.ways.items() if town.tags.get(w, {}).get("highway") in kinds}
    ways = {w: n for w, n in ways.items() if len(n) > 1}
    at = lambda n: np.array(town.at[n])
    ends = {}
    for w, nodes in ways.items():
        if round_(town, w): continue
        for k in (0, -1): ends.setdefault(nodes[k], []).append((w, k))
    on = {}
    for node, meet in ends.items():
        pairs = []
        for i, (a, j) in enumerate(meet):
            for b, k in meet[i + 1:]:
                if a == b or town.tags[a]["highway"] != town.tags[b]["highway"]: continue
                u, v = (at(ways[w][1 if e == 0 else -2]) - at(node) for w, e in ((a, j), (b, k)))
                pairs.append((u @ v / (np.hypot(*u) * np.hypot(*v)), (a, j), (b, k)))
        for turn, a, b in sorted(pairs):
            if turn < -0.8 and a not in on and b not in on: on[a], on[b] = b, a
    done, out = set(), []
    for w in sorted(ways):
        if w in done: continue
        # Back to where it begins, then all the way along.
        end, seen = (w, 0), {w}
        while end in on and on[end][0] not in seen:
            b, k = on[end]
            seen.add(b)
            end = (b, -1 if k == 0 else 0)
        line, been = [], set()
        while True:
            b, k = end
            if been & set(ways[b][1:] if k == 0 else ways[b][:-1]):
                out.append(line)
                line, been = [], set()
            been |= set(ways[b])
            done.add(b)
            line.append((b, ways[b] if k == 0 else ways[b][::-1]))
            end = on.get((b, -1 if k == 0 else 0))
            if end is None or end[0] in done: break
        out.append(line)
    return out


def shifted(line, half, look, reach, given=None, ground=None, room=None):
    """How far to the right each point has to go. `look(points)` gives colours there, `room` how far it may go to the left and to the right."""
    side = np.arange(-reach - half - 2, reach + half + 2 + SIDE / 2, SIDE)
    n = across(line)
    strip = look(line[:, None] + side[None, :, None] * n[:, None])           # along, across, colour
    offs = np.arange(-reach, reach + SIDE / 2, SIDE)
    wide = np.abs(side[None] - offs[:, None])
    on, off = (wide < half - 0.4).astype(float), ((wide > half + 0.6) & (wide < half + 2.2)).astype(float)
    on, off = on / on.sum(1, keepdims=True), off / off.sum(1, keepdims=True)
    mean = np.einsum("os,lsc->loc", on, strip)
    varied = np.sqrt(np.maximum(np.einsum("os,lsc->loc", on, strip ** 2) - mean ** 2, 0)).sum(2)
    beside = np.einsum("os,lsc->loc", off, strip)
    best = np.full(len(line), len(offs) // 2)
    # A road is level across. In the hills that says more than its colour.
    tilt = 0
    if ground is not None:
        high = ground(line[:, None] + side[None, :, None] * n[:, None])
        tilt = np.einsum("os,ls->lo", on, high ** 2) - np.einsum("os,ls->lo", on, high) ** 2
        tilt = np.minimum(np.sqrt(np.maximum(tilt, 0)) / (0.05 * half), 6)
    fixed = None if given is None else np.isfinite(given)
    for turn in range(4):
        # What this road looks like within some 60 m of here, as far as it has been found.
        own = ndimage.median_filter(mean[np.arange(len(line)), best], size=(min(41, len(line) | 1), 1), mode="nearest")[:, None]
        cost = np.abs(mean - own).sum(2) + 0.8 * varied - 0.5 * np.abs(beside - own).sum(2)
        cost = cost / (np.std(cost) + 1e-9) + 0.02 * np.abs(offs)[None] + tilt
        if room is not None: cost[(offs[None] < room[0][:, None]) | (offs[None] > room[1][:, None])] += 1000
        if fixed is not None: cost[fixed] = 50 * np.abs(offs[None] - given[fixed][:, None])
        # The cheapest way along, where every change of side costs.
        turn_ = 1.5 * np.abs(offs[:, None] - offs[None]) ** 1.5
        total, back = cost[0], []
        for row in cost[1:]:
            way = total[None] + turn_
            back.append(way.argmin(1))
            total = way.min(1) + row
        k = [int(total.argmin())]
        for b in back[::-1]: k.append(int(b[k[-1]]))
        best = np.array(k[::-1])
    return offs[best]


def nearer(own, others):
    """Which places are clearly a road's own, much nearer to its line on the map than to any other road's, as a question for `painted`. None where no other road is near.
    Halfway lies often a strip of sand, which has asphalt on both of its sides like a line."""
    own, others = LineString(own), [o for o in map(LineString, others) if o.distance(LineString(own)) < 40]
    if not others: return None
    others = shapely.union_all(others)
    def mine(p):
        spots = shapely.points(p)
        return shapely.distance(own, spots) < 0.6 * shapely.distance(others, spots)
    return mine


def between(line, half, others):
    """How far to the left (below 0) and to the right each point may go before the asphalt there is more likely that of a road beside this one: halfway. `others` are lines and half their
    widths. What crosses this road, or meets it here, does not run beside it."""
    low, top = np.full(len(line), -np.inf), np.full(len(line), np.inf)
    n = across(line)
    way = np.column_stack([n[:, 1], -n[:, 0]])
    spots = shapely.points(line)
    for points, wide in others:
        other = LineString(points)
        s = shapely.line_locate_point(other, spots)
        at = lambda s: shapely.get_coordinates(shapely.line_interpolate_point(other, np.clip(s, 0, other.length)))
        to, along = at(s) - line, at(s + 1) - at(s - 1)
        side = (to * n).sum(1)
        beside = (np.abs((along * way).sum(1)) > 0.9 * np.hypot(*along.T)) & (np.abs((to * way).sum(1)) < 1.5) & (np.abs(side) > 0.75 * (half + wide))
        top = np.where(beside & (side > 0), np.minimum(top, side / 2), top)
        low = np.where(beside & (side < 0), np.maximum(low, side / 2), low)
    return low, top


def painted(line, look, reach, mine=None, near=0.15):
    """How far to the right of each point the yellow line lies, and NaN where nobody can tell. `mine(points)` says where it can be this road's, `near` how much each metre counts against a place."""
    fine = 0.25
    offs = np.arange(-reach - 2.5, reach + 2.5 + fine / 2, fine)
    n = across(line)
    way = np.column_stack([n[:, 1], -n[:, 0]])
    # A dash and the gap after it are 3 and 9 metres in a street, 2 and 5 or so elsewhere: a mean over the 3 metres round a point, and then along the way.
    strip = sum(look(line[:, None] + way[:, None] * k + offs[None, :, None] * n[:, None]) for k in (-1.0, 0.0, 1.0)) / 3
    yellow = strip[..., :2].mean(2) - strip[..., 2]
    yellow = ndimage.gaussian_filter1d(yellow, 1, axis=1)
    # Sand is yellow too, but a line has asphalt on both of its sides.
    side = round(1.5 / fine)
    yellow = ndimage.uniform_filter1d(yellow, 5, axis=0, mode="nearest")
    beside = np.maximum(np.roll(yellow, side, 1), np.roll(yellow, -side, 1))
    ridge = yellow - beside - np.maximum(beside - 0.06, 0)
    yellow = np.minimum(yellow - ndimage.uniform_filter1d(yellow, round(3.0 / fine), axis=1, mode="nearest"), 2 * ridge)
    inside = np.abs(offs) <= reach
    offs, yellow = offs[inside], yellow[:, inside]
    # Worn paint of a survey picture is still some 0.02 more yellow than the asphalt beside it, fresh paint five times that.
    gain = np.clip(yellow / 0.02, -2.0, 4.0) - near * np.abs(offs)
    if mine is not None: gain[~mine(line[:, None] + offs[None, :, None] * n[:, None])] = -4.0
    turn = 4.0 * np.abs(offs[:, None] - offs[None]) ** 1.5
    total, back = -gain[0], []
    for row in gain[1:]:
        ways = total[None] + turn
        back.append(ways.argmin(1))
        total = ways.min(1) - row
    k = [int(total.argmin())]
    for b in back[::-1]: k.append(int(b[k[-1]]))
    k = np.array(k[::-1])
    clear = ndimage.uniform_filter1d(gain[np.arange(len(k)), k], 7, mode="nearest") > 1.0
    return np.where(clear & (np.abs(offs[k]) < reach - 0.5), offs[k], np.nan)


def beside_it(off, sure, wide=100.0):
    """How far a second picture lies beside the first along a road, out of where both show its line (`sure`): from what is near, `wide` metres or so, and else from what is nearest."""
    both = np.flatnonzero(sure & np.isfinite(off))
    if not len(both): return np.zeros(len(off))
    out = np.empty(len(off))
    # Every point with every other one is half a gigabyte on a road of twenty kilometres.
    for a in range(0, len(off), 256):
        away = np.abs(np.arange(a, min(a + 256, len(off)))[:, None] - both[None]) * STEP
        weight = np.exp(-0.5 * (np.maximum(away - away.min(1, keepdims=True), 0) / wide) ** 2)
        out[a:a + 256] = (weight * off[both]).sum(1) / weight.sum(1)
    return out


def bridged_over(off, gap=150.0, fade=80.0):
    """The way to the line where it was seen. A short stretch without it takes the way from both of its ends. Further from any of the line, as beyond the
    photograph, nothing is known, and the road goes back to where it was within `fade` metres."""
    seen = np.flatnonzero(np.isfinite(off))
    at = np.arange(len(off))
    after = np.searchsorted(seen, at)
    a, b = seen[np.maximum(after - 1, 0)], seen[np.minimum(after, len(seen) - 1)]
    short = (a <= at) & (at <= b) & ((b - a) * STEP <= gap)
    k = np.clip(1 - np.minimum(np.abs(at - a), np.abs(at - b)) * STEP / fade, 0, 1)
    way = np.where(np.abs(at - a) <= np.abs(at - b), off[a], off[b])
    return np.where(short, np.interp(at, seen, off[seen]), way * k * k * (3 - 2 * k))


def width(tags, known, widths):
    """How wide the town may draw a way: as somebody measured it, as the plan has it, or as wide as its lanes, of which there is one each way unless the map says otherwise. `widths` as in rules.json."""
    kind, real = tags["highway"], number(tags.get("width:carriageway") or tags.get("width"))
    if real or kind in known: return real or known[kind]
    if kind in PATHS: return widths["Footway"]
    return (number(tags.get("lanes")) or (1 if one_sided(tags) else 2)) * widths.get(kind, widths["Driving"])


def aside(town, roads, clear, most, others=()):
    """Houses out of the roads: ({way: (metres east, metres south)}, [(way, metres or None where there is no room)]). Houses that share a corner move as one. `roads` are shapes, as wide as what is driven on.
    `others` are those of drives and paths, whose lines nobody corrected: a house may stand in one, as at the end of its own drive, but none moves further into one."""
    whole = {w: Polygon([town.at[n] for n in nodes]).buffer(0) for w, nodes in town.ways.items()
             if town.tags.get(w, {}).get("building", "no") != "no" and nodes[0] == nodes[-1] and len(nodes) > 3 and all(n in town.at for n in nodes)}
    whole = {w: p for w, p in sorted(whole.items()) if p.area > 1}
    on, home = {}, {w: w for w in whole}
    def root(w):
        while home[w] != w: w = home[w]
        return w
    for w in whole:
        for n in town.ways[w]: home[root(w)] = root(on.setdefault(n, w))
    groups = {}
    for w in whole: groups.setdefault(root(w), []).append(w)
    # A corner that a street or a fence shares is held by it.
    held = {n for w, nodes in town.ways.items() if w not in whole for n in nodes}
    shapes = {g: shapely.union_all([whole[w] for w in ways]) for g, ways in groups.items()}
    roads = [r.buffer(clear, cap_style="flat") for r in roads]
    tree, moved, told, others = shapely.STRtree(roads), {}, [], list(others)
    ways_by = shapely.STRtree(others)
    for g, shape in shapes.items():
        near = [roads[i] for i in tree.query(shape.buffer(most))]
        if not any(shape.intersection(r).area > 0.1 for r in near): continue
        # What it touched before, such as a porch drawn on its own, is no obstacle.
        houses = shapely.union_all([o for k, o in shapes.items() if k != g and o.distance(shape) < most and not o.intersects(shape)])
        full, paths = shapely.union_all(near), np.array([others[i] for i in ways_by.query(shape.buffer(most))], object)
        # Of each on its own: out of one drive is no leave to go into another.
        stood = shapely.area(shapely.intersection(shape, paths)) + 0.05
        place = None if any(n in held for w in groups[g] for n in town.ways[w]) else next(
            ((d * math.cos(a), d * math.sin(a)) for d in np.arange(0.5, most + 0.01, 0.25) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)
             if not (there := shapely.affinity.translate(shape, d * math.cos(a), d * math.sin(a))).intersects(full) and not there.intersects(houses) and (shapely.area(shapely.intersection(there, paths)) <= stood).all()), None)
        told += [(w, place and math.hypot(*place)) for w in groups[g]]
        if place:
            shapes[g] = shapely.affinity.translate(shape, *place)
            moved |= {w: place for w in groups[g]}
    return moved, told


def straighten(plan):
    from PIL import Image
    folder = Path(plan["map"])
    own = plan.get("changes", {})
    town = Map(folder / "map.osm", own)
    town.place(json.loads((folder / "map.json").read_text())["box"])
    Image.MAX_IMAGE_PIXELS = None
    # A sharp picture of five kilometres is large. It stays in bytes until somebody looks at it.
    photo = np.asarray(Image.open(plan["photo"]))[..., :3]
    (x0, z0), step, reach = plan["area"]["at"], plan["step"], plan.get("reach", 9.0)
    def seen(photo, x0, z0, step, beyond="nearest"):
        def look(p):
            at = [(p[..., 1] - z0) / step - 0.5, (p[..., 0] - x0) / step - 0.5]
            return np.stack([ndimage.map_coordinates(photo[..., c], at, output="f4", order=1, mode=beyond) for c in range(3)], -1) / 255
        return look
    look = seen(photo, x0, z0, step)
    paint, close = plan.get("paint"), None
    sharp = lambda file: seen(np.asarray(Image.open(file))[..., :3], *paint["area"]["at"], paint["step"], "constant")
    if paint: close = sharp(paint["photo"])
    survey = surveyed(folder)
    ground = Slope(survey) if survey else None
    known, lines, moved, told = plan.get("known", {}), {}, {}, []
    x1, z1 = x0 + photo.shape[1] * step, z0 + photo.shape[0] * step
    todo = []
    for chain in sorted(chains(town, plan["roads"]), key=lambda c: -sum(len(n) for _, n in c)):
        nodes = [n for k, (_, part) in enumerate(chain) for n in part[1 if k else 0:]]
        if round_(town, chain[0][0]) or any(w in plan.get("leave", []) for w, _ in chain):
            for n in nodes: moved[n] = np.array(town.at[n])
        else: todo.append((chain, nodes))
    fixed = set(moved)
    # Every road there is, those that stay where they are as well.
    roads = [(chain[0][0], town.tags[chain[0][0]]["highway"], [town.at[n] for k, (_, part) in enumerate(chain) for n in part[1 if k else 0:]]) for chain in chains(town, plan["roads"])]
    for chain, nodes in todo:
        kind = town.tags[chain[0][0]]["highway"]
        half = plan["roads"][kind] / 2
        raw = np.array([town.at[n] for n in nodes])
        line = smooth(even(raw, STEP), 6.0)
        if len(line) < 8 or not ((line > (x0 + 20, z0 + 20)) & (line < (x1 - 20, z1 - 20))).all(1).any(): continue
        given = np.full(len(line), np.nan)
        for w, _ in chain:
            if w not in known: continue
            deck = even([p[:2] for p in known[w]], 0.5)
            n = across(line)
            for i, p in enumerate(line):
                rel = deck - p
                j = np.abs(rel @ np.array([-n[i][1], n[i][0]])).argmin()
                if abs(rel[j] @ np.array([-n[i][1], n[i][0]])) < STEP and abs(rel[j] @ n[i]) < reach * 2: given[i] = rel[j] @ n[i]
        # What stays where it is and joins this road on its way is passed through.
        for n in set(nodes[1:-1]) & fixed:
            i = np.hypot(*(line - moved[n]).T).argmin()
            given[i] = (moved[n] - line[i]) @ across(line)[i]
        # Where the yellow line is seen from the map's own line, the search for asphalt has to pass there. In the shade of trees it would go off into the verge.
        one_way = [LineString([town.at[n] for n in part]) for w, part in chain if one_sided(town.tags[w])]
        has_line = paint and kind in paint["roads"] and len(one_way) < len(chain)
        mine = nearer(raw, [o for w, k, o in roads if w != chain[0][0] and k in paint["roads"]]) if has_line else None
        def yellow(line, reach, close=close, near=0.15):
            off = painted(line, close, reach, mine, near)
            if one_way:
                both = shapely.union_all([LineString([town.at[n] for n in part]) for w, part in chain if not one_sided(town.tags[w])])
                spots = shapely.points(line)
                off[shapely.distance(shapely.union_all(one_way), spots) < shapely.distance(both, spots)] = np.nan
            return off
        holds = np.where(np.isfinite(given), given, yellow(line, reach)) if has_line else given
        off = shifted(line, half, look, reach, holds if np.isfinite(holds).any() else None, ground and (lambda p: ground(p[..., 0], p[..., 1])),
                      between(line, half, [(o, plan["roads"][k] / 2) for w, k, o in roads if w != chain[0][0]]))
        found = line + off[:, None] * across(line)
        off = ndimage.gaussian_filter1d(off, 2.0)
        found = smooth(line + off[:, None] * across(line), 7.0)
        lined = 0.0
        if has_line:
            # From where it was found first the line may be out of reach, or so far off that the white one at the edge looks better. Closer by it is looked for once more.
            held = (line + given[:, None] * across(line))[np.isfinite(given)]
            for turn in range(TURNS):
                off = yellow(found, paint.get("reach", 6.0))
                for i, p in enumerate(found):
                    if len(held) and np.hypot(*(held - p).T).min() < STEP: off[i] = 0.0
                sure = np.isfinite(off)
                lined = float(sure.mean())
                if not sure.any(): break
                found = found + ndimage.gaussian_filter1d(bridged_over(off), 4.0 / STEP, mode="nearest")[:, None] * across(found)
                if np.abs(off[sure]).max() < 0.5: break
            # Where the newest shows nothing at all, there is nothing to lay the others against, and they count as they lie.
            for file in paint.get("older", []):
                # One at a time: each is as large as the first.
                other, first = sharp(file), sure
                for turn in range(TURNS):
                    # Where the first shows nothing, the road may have gone far astray. What it does show on both sides holds the search.
                    off = yellow(found, max(reach, paint.get("reach", 6.0)), other, 0.05)
                    off = np.where(first, 0.0, off - beside_it(off, first))
                    for i, p in enumerate(found):
                        if len(held) and np.hypot(*(held - p).T).min() < STEP: off[i] = 0.0
                    sure = np.isfinite(off)
                    if not sure.any(): break
                    found = found + ndimage.gaussian_filter1d(bridged_over(off), 4.0 / STEP, mode="nearest")[:, None] * across(found)
                    if np.abs(off[sure]).max() < 0.5: break
                del other
                lined = float(sure.mean())
        # Where this road meets another, that one has to follow.
        for i, node in enumerate(nodes):
            near = found[np.hypot(*(found - raw[i]).T).argmin()]
            if node not in moved: moved[node] = near
        spots = [int(np.hypot(*(found - moved[n]).T).argmin()) for n in nodes]
        begin = 0
        for w, part in chain:
            last = begin + len(part) - 1
            a, b = spots[begin], spots[last]
            mid = found[min(a, b) + 1:max(a, b)][::1 if a <= b else -1]
            whole = [moved[part[0]], *mid, moved[part[-1]]]
            for n in part[1:-1]:
                if n not in fixed: continue
                k = min(range(len(whole) - 1), key=lambda k: LineString(whole[k:k + 2]).distance(Point(moved[n])))
                whole.insert(k + 1, moved[n])
            whole = np.array(whole)
            lines[w] = [part, whole]
            begin = last
        told.append((chain[0][0], town.tags[chain[0][0]].get("name", ""), len(line) * STEP, *(float(f(np.hypot(*(found - line).T))) for f in (np.median, np.max)), lined))
    degrees = lambda x, z: [round(town.plane.lon + x / town.plane.east, 8), round(town.plane.lat - z / town.plane.north, 8)]
    clear = dict(own.get("aside", {}))
    if plan.get("houses"):
        there = [LineString(whole).buffer(plan["roads"][town.tags[w]["highway"]] / 2, cap_style="flat") for w, (_, whole) in lines.items() if town.tags[w].get("tunnel", "no") == "no" and "covered" not in town.tags[w]]
        # Every other way as well, where it ends up: those that are not in the plan, too short to be looked for or left alone.
        rules = json.loads((HERE / "rules.json").read_text())["widths"] | (json.loads((folder / "rules.json").read_text()).get("widths", {}) if (folder / "rules.json").exists() else {})
        rest = [LineString([moved.get(n, town.at[n]) for n in nodes]).buffer(width(town.tags[w], plan["roads"], rules) / 2, cap_style="flat") for w, nodes in town.ways.items()
                if "highway" in town.tags.get(w, {}) and w not in lines and town.tags[w].get("tunnel", "no") == "no" and "covered" not in town.tags[w] and len(nodes) > 1 and all(n in town.at for n in nodes)]
        out_of, houses = aside(town, there, plan["houses"].get("clear", 1.0), plan["houses"].get("most", 8.0), rest)
        # Kept beside `shift`, which has been counted already: corners in degrees would be shifted once more by whoever reads them.
        clear |= {w: [round(a + b, 2) for a, b in zip(clear.get(w, (0, 0)), by)] for w, by in out_of.items()}
        for w, by in houses: print(f"{w} {town.tags[w].get('name') or 'a house'}: " + (f"{by:.1f} m out of the road" if by else "stands in the road, and there is no room beside it"))
    out = {}
    for w, (part, whole) in lines.items():
        # The first and last way of a chain were read backwards where the map draws them so.
        if town.ways[w][0] != part[0]: whole = whole[::-1]
        # Between what stays exactly where it is.
        stay = [0, *(k for k in range(1, len(whole) - 1) if any((whole[k] == moved[n]).all() for n in part[1:-1] if n in fixed)), len(whole) - 1]
        whole = np.concatenate([whole[:1], *(np.array(LineString(whole[a:b + 1]).simplify(0.06).coords)[1:] for a, b in zip(stay, stay[1:]))])
        out[w] = [degrees(x, z) for x, z in whole]
    high = {w: [[*degrees(*p[:2]), p[2]] for p in line] for w, line in known.items() if len(line[0]) > 2}
    return town, own | dict(lines=own.get("lines", {}) | out, heights=own.get("heights", {}) | high, move=own.get("move", {}) | {"node/" + n: degrees(*p) for n, p in moved.items() if n not in fixed}, **({"aside": clear} if clear else {})), told, (photo, x0, z0, step)


def sheet(town, lines, photo, at, size, out, grow=2):
    """Old lines in red and new ones in yellow over a piece of the photograph."""
    from PIL import Image, ImageDraw
    picture, x0, z0, step = photo
    i, j, w, h = (round(v / step) for v in (at[0] - x0, at[1] - z0, *size))
    im = Image.fromarray(picture[max(j, 0):j + h, max(i, 0):i + w]).resize((w * grow, h * grow))
    draw = ImageDraw.Draw(im)
    put = lambda p: tuple(((np.asarray(p) - (max(i, 0) * step + x0, max(j, 0) * step + z0)) / step * grow).tolist())
    for w_, line in lines.items():
        draw.line([put(town.at[n]) for n in town.ways[w_] if n in town.at], fill=(255, 60, 60))
        draw.line([put(town.plane.metres(*p)) for p in line], fill=(255, 240, 0))
    im.save(out)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5): raise SystemExit(__doc__)
    plan = json.loads(Path(sys.argv[1]).read_text())
    if plan.get("paint", {}).get("older"): plan["paint"]["older"] = [str(Path(sys.argv[1]).parent / p) for p in plan["paint"]["older"]]
    for of, k in ((plan, "map"), (plan, "photo"), (plan.get("paint", {}), "photo")):
        if k in of: of[k] = str(Path(sys.argv[1]).parent / of[k])
    town, found, told, photo = straighten(plan)
    Path(sys.argv[2]).write_text(json.dumps(found, separators=(",", ":")) + "\n")
    for way, name, long, half, most, lined in told: print(f"{way} {name or 'unnamed'}: {long:.0f} m, moved {half:.1f} m, at most {most:.1f}" + (f", its yellow line seen on {lined:.0%}" if lined else ""))
    if len(sys.argv) == 5:
        x, z, w, h = map(float, sys.argv[4].split(","))
        sheet(town, found["lines"], photo, (x, z), (w, h), sys.argv[3])
