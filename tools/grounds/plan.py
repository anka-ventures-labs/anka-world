"""What lies on the ground of a school, a hospital, a temple or an estate, out of its outline: plan(). No files and no town, only shapes, so any place may ask.

The map has the outline and the name. It has no wall, no gate and no path, so where those are is worked out here by rules: a stand-in, not a survey.
x is east, z is south, metres. Needs numpy, shapely and scipy.
"""
import heapq
import math

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import linemerge, unary_union

MITRE = dict(join_style="mitre", mitre_limit=2.0)
RANK = {"motorway": 0, "trunk": 1, "primary": 5, "secondary": 6, "tertiary": 6, "unclassified": 5, "residential": 5, "living_street": 4, "pedestrian": 3, "service": 2}


def polygons(shape, least=0.0):
    if shape is None or shape.is_empty: return []
    return [p for p in getattr(shape, "geoms", [shape]) if isinstance(p, Polygon) and p.area > least] if not isinstance(shape, Polygon) else [shape] if shape.area > least else []


def lines(shape):
    if shape is None or shape.is_empty: return []
    out = [g for g in getattr(shape, "geoms", [shape]) if g.geom_type in ("LineString", "LinearRing") and g.length > 1e-6]
    merged = linemerge(out) if len(out) > 1 else out[0] if out else None
    return [] if merged is None else list(getattr(merged, "geoms", [merged]))


def tidy(shape, by):
    """Without necks and slivers thinner than twice `by`, corners kept."""
    return shape.buffer(-by, **MITRE).buffer(by * 1.001, **MITRE).buffer(0)


def over(base, more):
    """What is known of one plot over what its kind says."""
    if not (isinstance(base, dict) and isinstance(more, dict)): return more
    return {**base, **{k: over(base.get(k), v) for k, v in more.items()}}


class Around:
    """What a plot lies among. `houses`: [(shape, id, height of its top over the sea)]. `streets`: [(LineString, half its width, kind, name)]. `taken`: carriageways and pavements of the public, and water, as one shape.
    `asphalt`: carriageways alone, drives too. `posts`: [(x, z)] of lamps, poles and trees that a gate must not open against."""

    def __init__(self, houses, streets, taken=None, posts=(), footways=(), asphalt=None):
        self.houses, self.streets, self.posts, self.footways = list(houses), list(streets), np.array(posts, float).reshape(-1, 2), list(footways)
        self.taken, self.asphalt = taken if taken is not None else Polygon(), asphalt if asphalt is not None else Polygon()
        self.solid = unary_union([h[0] for h in self.houses]) if self.houses else Polygon()


def frame(line, s):
    """The point after s metres of a line, and which way it goes there."""
    a, b = (np.array(line.interpolate(min(max(t, 0), line.length)).coords[0]) for t in (s - 0.05, s + 0.05))
    way = (b - a) / max(np.hypot(*(b - a)), 1e-9)
    return (a + b) / 2, way


def lengthwise(way, road, most=12.0):
    """How many metres of a way lie along a road and not over it: all stretches that are longer than the road is wide there, but for a fifth. Zero for one that crosses squarely, or nearly so."""
    if road is None or road.is_empty: return 0.0
    out = 0.0
    for l in lines(way.intersection(road)):
        if l.length < 1.0: continue
        p = np.array(l.interpolate(0.5, True).coords[0])
        across = most
        for t in np.linspace(0, math.pi, 24, endpoint=False):
            d = np.array([math.cos(t), math.sin(t)]) * most
            for piece in lines(LineString([p - d, p + d]).intersection(road)):
                if piece.distance(Point(p)) < 1e-6: across = min(across, piece.length)
        if l.length > min(across * 1.2 + 0.4, most): out += l.length
    return out


def route(start, goal, free, road=None, step=1.0, room=2.0):
    """The shortest way on foot from one point to another within `free`, a little off its edges, as few straight pieces. None if there is none. Along a `road` only where nothing else is left: it goes across."""
    x0, z0, x1, z1 = free.bounds
    step = max(step, math.sqrt((x1 - x0) * (z1 - z0) / 90000))
    n, m = int((x1 - x0) / step) + 2, int((z1 - z0) / step) + 2
    X, Z = np.meshgrid(x0 + np.arange(n) * step, z0 + np.arange(m) * step)
    shapely.prepare(free)
    inside = shapely.contains_xy(free, X, Z)
    edge = shapely.distance(free.boundary, shapely.points(X, Z))
    cost = np.where(edge < room, 1 + 1.5 * (1 - edge / room), 1.0)
    if road is not None and not road.is_empty:
        # Nobody walks right beside the wheels either, where there is room.
        near_road = road.buffer(0.4)
        cost = np.where(shapely.contains_xy(near_road, X, Z), cost * 8, np.where(shapely.contains_xy(road.buffer(1.2), X, Z), cost * 2.5, cost))
    else: near_road = Polygon()
    spots = np.argwhere(inside)
    if not len(spots): return None
    near = lambda p: tuple(spots[np.argmin(np.hypot(X[inside] - p[0], Z[inside] - p[1]))])
    a, b = near(start), near(goal)
    best, back, queue = {a: 0.0}, {}, [(0.0, a)]
    while queue:
        d, at = heapq.heappop(queue)
        if at == b: break
        if d > best[at]: continue
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                j, i = at[0] + dj, at[1] + di
                if not (dj or di) or not (0 <= j < m and 0 <= i < n) or not inside[j, i]: continue
                e = d + math.hypot(di, dj) * float(cost[j, i])
                if e < best.get((j, i), 1e18): best[(j, i)] = e; back[(j, i)] = at; heapq.heappush(queue, (e, (j, i)))
    if b not in best: return None
    way = [b]
    while way[-1] != a: way.append(back[way[-1]])
    points = [np.asarray(start, float), *[np.array([X[p], Z[p]]) for p in way[::-1]], np.asarray(goal, float)]
    # From each point as far as one sees.
    out, k = [points[0]], 0
    # A straight piece may lie on the road for no longer than the steps that it stands for.
    steps = [near_road.intersection(LineString([p, q])).length if not near_road.is_empty and np.hypot(*(q - p)) > 1e-9 else 0.0 for p, q in zip(points, points[1:])]
    on = np.concatenate([[0.0], np.cumsum(steps)])
    short = lambda i, j: near_road.is_empty or near_road.intersection(LineString([points[i], points[j]])).length <= on[j] - on[i] + 0.7
    wide = free.buffer(0.05)
    while k < len(points) - 1:
        j = next((j for j in range(len(points) - 1, k + 1, -1) if wide.covers(LineString([points[k], points[j]])) and short(k, j)), k + 1)
        out.append(points[j])
        k = j
    return LineString(out)


class Plot:
    def __init__(self, plot, around, how, dice):
        self.kind, self.name, self.around, self.how, self.dice = plot["kind"], plot.get("name") or "", around, how, dice
        shape = plot["shape"] if "shape" in plot else Polygon(plot["ring"], plot.get("holes", []))
        self.shape = shape if shape.is_valid else shape.buffer(0)
        self.said = {"name": self.name, "kind": self.kind, "square_metres": round(self.shape.area), **({"known_from": how["from"]} if "from" in how else {})}
        self.walks = [LineString(w) for w in plot.get("walks", [])]
        self.gates, self.edge, self.rows, self.trees, self.beds, self.benches, self.things, self.ways = [], [], [], [], [], [], [], []
        self.named = None
        self.court = self.paths = self.fields = self.rounds = self.road = Polygon()

    def note(self, what, many=1): self.said.setdefault("not", {})[what] = self.said.get("not", {}).get(what, 0) + many

    def cut(self, others):
        """What is left of the outline once streets, water and other plots have theirs. A drive that lies in it for the most part is its own."""
        whole, near = self.shape.area, self.shape.buffer(30)
        streets = [s for s in self.around.streets if s[0].intersects(near)]
        deep = self.shape.buffer(-2.0)
        ends = lambda s: sum(deep.contains(Point(s[0].coords[k])) for k in (0, -1))
        # One that ends in it is the way in from the street.
        self.own = [s for s in streets if s[2] in ("service", "pedestrian", "track") and (s[0].intersection(self.shape).length > 0.6 * s[0].length or ends(s) == 1)]
        # One that runs along the edge, half in and half out, belongs to the street: no wall stands down the middle of it.
        rest = self.shape.difference(unary_union([s[0].buffer(s[1] + 2.5) for s in streets if s[2] not in ("service", "pedestrian", "track")])).boundary
        along = lambda s: s[0].intersection(rest.buffer(s[1] + 0.5)).length
        self.own = [s for s in self.own if along(s) < max(0.5 * s[0].length, 20.0)]
        own = self.own
        # The map's lanes end where a junction begins, a few steps before the street they lead to.
        self.own = [(self.reaching(s, [o for o in streets if o is not s and not any(o is q for q in self.own)]), *s[1:]) for s in self.own]
        drive = unary_union([s[0].buffer(s[1] + 0.6, cap_style="flat") for s in self.own]) if self.own else Polygon()
        self.public = [s for s in streets if not any(s is o for o in own)]
        # What lies beside a drive goes with it, but for the streets of others.
        public = unary_union([s[0].buffer(s[1]) for s in self.public]) if self.public else Polygon()
        shape = self.shape
        for what, other in (("street_or_water", shapely.difference(shapely.intersection(self.around.taken, near), unary_union([drive.buffer(0.6), drive.buffer(6.0).intersection(deep)]).difference(public))), ("other_plots", others)):
            left = shape.difference(other)
            if shape.area - left.area > 1: self.said.setdefault("cut", {})[what] = round(shape.area - left.area)
            shape = left
        # A finger from the kerb, so that the foot of a wall stands on its own ground.
        shape = tidy(shape.buffer(-0.3, **MITRE), 1.2)
        # What a corner of a drive leaves over is no ground of its own.
        self.parts = [Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > 60.0]).simplify(0.28).buffer(0) for p in polygons(shape, self.how.get("least", 150.0))]
        if not self.parts: self.note("ground left")
        self.shape = unary_union(self.parts) if self.parts else Polygon()
        # Where the map's lanes have ended already, in a junction, there is asphalt all the same.
        self.drive = unary_union([drive, self.around.asphalt]).intersection(self.shape)
        # Whatever cars drive or park on, in it and before it.
        self.road = (self.around.asphalt.intersection(self.shape.buffer(25)) if not self.around.asphalt.is_empty else drive).buffer(0)
        self.inside = [h for h in self.around.houses if h[0].intersects(self.shape)]
        self.solid = unary_union([h[0] for h in self.inside]) if self.inside else Polygon()
        self.said["houses"] = len(self.inside)
        if whole - self.shape.area > 0.5 * whole: self.note("half of its outline")
        return bool(self.parts)

    def reaching(self, street, others, far=9.0):
        """The line of a drive, gone on to the street that it comes from, if there is one ahead."""
        c = [np.array(p) for p in street[0].coords]
        for end in (0, -1):
            a, b = c[end], c[1 if end == 0 else -2]
            out = (a - b) / max(np.hypot(*(a - b)), 1e-9)
            # No further than the edge of the first street it meets.
            met = LineString([a, a + out * far]).intersection(unary_union([s[0].buffer(s[1]) for s in others]))
            ahead = a + out * (min(met.distance(Point(a)) + 0.1, far) if not met.is_empty else far)
            if not self.shape.buffer(-2.0).contains(Point(ahead)) and self.around.taken.intersects(LineString([a, ahead])):
                if end == 0: c.insert(0, ahead)
                else: c.append(ahead)
        return LineString(c)

    def main_house(self):
        """The largest one, and the middle of its longest wall that looks at `to`."""
        return max((h[0] for h in self.inside), key=lambda s: s.area, default=None)

    def door(self, house, to):
        """Where one goes in, seen from a gate: the middle of a wall that is long and near, and which way it looks. A place that knows its front says a point near it."""
        best, front = None, self.how.get("front")
        if front and house.distance(Point(front)) < 25: to = front
        else: front = None
        for p in polygons(house):
            ring = np.array(p.exterior.coords)
            if p.exterior.is_ccw: ring = ring[::-1]
            for a, b in zip(ring, ring[1:]):
                long = np.hypot(*(b - a))
                if long < 3: continue
                middle, out = (a + b) / 2, np.array([(b - a)[1], -(b - a)[0]]) / long
                if p.contains(Point(middle + out * 0.3)): out = -out
                if self.solid.contains(Point(middle + out * 2.0)) or not self.shape.contains(Point(middle + out * 1.5)): continue
                away = np.asarray(to) - middle
                score = np.hypot(*away) - 0.6 * min(long, 40) - 12 * (out @ away > 0) if not front else LineString([a, b]).distance(Point(front))
                if best is None or score < best[0]: best = (score, middle, out, long)
        return best and best[1:]

    # The edge.

    def fence(self):
        self.outline = unary_union([LineString(r.coords) for p in self.parts for r in (p.exterior, *p.interiors)])
        self.open = lines(self.outline.difference(self.solid.buffer(0.35)))
        look = self.how.get("edge", "none")
        if look == "none": self.open = []
        self.place_gates()
        left = unary_union(self.open) if self.open else LineString()
        for g in self.gates:
            left = left.difference(Point(g["at"]).buffer(g["wide"] / 2 + g["post"]))
        where = self.how.get("name", {}).get("on", "wall")
        if where == "roof" and self.name and self.inside:
            # Letters that stand on the edge of the roof, over the way in.
            house = self.main_house()
            door = self.door(house, next((g["at"] for g in self.gates if g["main"]), self.shape.centroid.coords[0]))
            if door: self.named = {"at": (door[0] + door[1] * 0.1).tolist(), "turn": math.atan2(*door[1]), "long": door[2] * 0.8, "top": next(h[2] for h in self.inside if h[0] is house)}
            else: self.note("the name")
        if self.how.get("panel") and self.name and where == "wall":
            # Beside the main gate, else beside another, else as a board on the bars.
            for g in sorted(self.gates, key=lambda g: not g["main"]):
                there = self.panel(g, left)
                if there is not None: left = there; break
            else: self.board(left)
        bay = self.how.get("bay", 3.0)
        for line in lines(left):
            c = np.array(line.simplify(0.05).coords)
            for a, b in zip(c, c[1:]):
                long = np.hypot(*(b - a))
                if long < 0.25: continue
                n = max(1, round(long / bay))
                turn = math.atan2(-(b - a)[1], (b - a)[0])
                for k in range(n): self.edge.append((*(a + (b - a) * (k + 0.5) / n), turn, long / n, k == n - 1))
            if len(c) > 1: self.rows.append(c)
        self.said["edge_metres"] = round(sum(e[3] for e in self.edge))

    def panel(self, gate, left):
        """The wall beside the gate that the name stands on, and maybe a guard behind it. On the side with more room."""
        long, along = self.how["panel"]["long"], np.array([math.cos(gate["turn"]), -math.sin(gate["turn"])])
        best = None
        for side in (1, -1):
            a = np.array(gate["at"]) + along * side * (gate["wide"] / 2 + gate["post"])
            line = LineString([a, a + along * side * long])
            on = line.buffer(0.15, cap_style="flat").intersection(left).length
            if not line.buffer(0.3).intersects(self.around.solid) and on > 0.9 * long and (best is None or on > best[0] + 0.1): best = (on, side, line)
        if best is None: return None
        _, side, line = best
        middle = np.array(line.interpolate(0.5, True).coords[0])
        gate["panel"] = {"at": middle.tolist(), "long": long, "side": side}
        return left.difference(line.buffer(0.2, cap_style="flat"))

    def board(self, left):
        """The name where no wall for it fits: on the edge, as near to the gate as it goes straight for long enough and a street looks at it."""
        gate = next((np.array(g["at"]) for g in self.gates if g["main"]), None)
        long, best = min(self.how["panel"]["long"], 3.6), None
        for line in lines(left) if gate is not None else []:
            for s in np.arange(long / 2 + 0.3, line.length - long / 2 - 0.3, 0.5):
                p, way = frame(line, s)
                if frame(line, s - long / 2)[1] @ way < 0.995 or frame(line, s + long / 2)[1] @ way < 0.995: continue
                out = self.outward(p, way)
                if self.street_at(p, out) is None: continue
                away = np.hypot(*(p - gate))
                if best is None or away < best[0]: best = (away, p, out)
        if best is None: self.note("the name")
        else: self.named = {"at": best[1].tolist(), "turn": math.atan2(*best[2]), "long": long}

    def outward(self, p, way):
        out = np.array([way[1], -way[0]])
        return -out if self.shape.contains(Point(p + out * 0.6)) else out

    def street_at(self, p, out, far=22.0):
        """The best street that lies out there: (rank, metres to its edge, its name)."""
        best = None
        for line, half, kind, name in self.public:
            d = line.distance(Point(p)) - half
            if d > far: continue
            q = np.array(line.interpolate(line.project(Point(p))).coords[0]) - p
            if q @ out < 0.55 * np.hypot(*q): continue
            score = RANK.get(kind, 4) - d / 8 + (0.5 if name else 0)
            if best is None or score > best[0]: best = (score, d, name)
        return best

    def place_gates(self):
        how = self.how.get("gate")
        if not how or not self.open: return
        post = how.get("post", 0.6)
        def put(line, s, wide, main, drive, post=post):
            p, way = frame(line, s)
            out = self.outward(p, way)
            self.gates.append({"at": [float(v) for v in p], "turn": math.atan2(out[0], out[1]), "out": out, "wide": float(wide), "post": post, "main": main, "drive": drive})
        # A drive of the map goes through, wherever it does.
        spans = []
        for line in self.open:
            found = []
            for part in lines(line.intersection(self.drive.buffer(0.4))):
                c = [line.project(Point(q)) for q in part.coords]
                found.append((min(c), max(c)))
            for a, b in sorted(found):
                if spans and spans[-1][0] is line and a < spans[-1][2] + 1.5: spans[-1][2] = max(spans[-1][2], b)
                else: spans.append([line, a, b])
        # One that only runs along inside the edge does not go through it.
        across = lambda line, a, b: any(self.drive.intersects(LineString([p + out * 0.2, p + out * 1.5])) or self.around.asphalt.intersects(LineString([p, p + out * 2.5])) for p, way in [frame(line, (a + b) / 2)] for out in [self.outward(p, way)])
        spans = [s for s in spans if 1.6 < s[2] - s[1] < 18 and across(*s)]
        for line, a, b in spans:
            a, b = max(a - 0.2, post), min(b + 0.2, line.length - post)
            # Where a drive widens into the street the wall goes on over its corners.
            if b - a > 9.0: a, b = (a + b) / 2 - 4.2, (a + b) / 2 + 4.2
            if b - a < 2.2: self.note("gates at drives"); continue
            put(line, (a + b) / 2, max(b - a, 3.4), False, True)
        # One towards the best street, near the door, on a straight stretch, with nothing in its way.
        main, want = self.main_house(), how.get("many", 1)
        wide, small = how.get("wide", 7.0), how.get("small", 2.4)
        spots = []
        for line in self.open:
            for s in np.arange(wide / 2 + post + 0.5, line.length - wide / 2 - post - 0.4, 1.0):
                (p, way), (_, a), (_, b) = frame(line, s), frame(line, s - wide / 2 - post), frame(line, s + wide / 2 + post)
                if a @ way < 0.995 or b @ way < 0.995: continue
                out = self.outward(p, way)
                street = self.street_at(p, out)
                if street is None: continue
                clear = LineString([p - out * 7, p + out * max(street[1], 1.0)]).buffer(wide / 2 - 0.2, cap_style="flat")
                if clear.intersects(self.around.solid): self.note("spots for a gate that would open into a house"); continue
                score = street[0]
                if len(self.around.posts):
                    d = self.around.posts - p
                    ahead, aside = d @ out, np.abs(d @ way)
                    if ((ahead > -1.5) & (ahead < max(street[1], 2) + 0.5) & (aside < wide / 2)).any(): score -= 1.6
                if main is not None: score -= main.distance(Point(p)) / 25
                score -= 1.0 * (min(s, line.length - s) < wide)
                spots.append((score, line, s, p, street[2]))
        spots.sort(key=lambda s: -s[0])
        around = sum(l.length for l in self.open)
        for k in range(want):
            here = [s for s in spots if all(np.hypot(*(s[3] - g["at"])) > (max(0.2 * around, 30) if not g["drive"] else g["wide"] / 2 + wide / 2 + 2) for g in self.gates)]
            if k == 0 and any(g["drive"] for g in self.gates):
                # Where a drive goes out to the street, that is the way in.
                self.main = max((g for g in self.gates if g["drive"]), key=lambda g: ((self.street_at(np.array(g["at"]), g["out"]) or (-9,))[0]))
                self.main["main"] = True
                continue
            if not here: self.note("gates"); continue
            _, line, s, _, _ = here[0]
            put(line, s, wide if k == 0 else small, k == 0, False)
        # A street that cuts a ground in two leaves a part that needs a way in of its own.
        for part in self.parts if len(self.parts) > 1 else []:
            if any(part.distance(Point(g["at"])) < 0.5 for g in self.gates): continue
            here = [s for s in spots if part.distance(Point(s[3])) < 0.5]
            if not here: self.note("gates of a part"); continue
            put(here[0][1], here[0][2], small, False, False)
        # Cars fill the gate of a drive, so whoever walks has a small one of his own beside it.
        foot, thin = how.get("foot", 1.6), min(post, 0.45)
        for part in self.parts:
            here = [g for g in self.gates if part.distance(Point(g["at"])) < 0.5]
            if not here or any(not g["drive"] for g in here): continue
            by = max(here, key=lambda g: g["main"])
            found = []
            for line in self.open:
                if line.distance(part) > 0.5: continue
                for s in np.arange(foot / 2 + thin + 0.3, line.length - foot / 2 - thin - 0.3, 1.0):
                    (p, way), (_, a), (_, b) = frame(line, s), frame(line, s - foot / 2 - thin), frame(line, s + foot / 2 + thin)
                    away = np.hypot(*(p - by["at"]))
                    if away > 40 or a @ way < 0.98 or b @ way < 0.98 or any(np.hypot(*(p - g["at"])) < g["wide"] / 2 + g["post"] + foot / 2 + thin + 0.2 for g in self.gates): continue
                    out = self.outward(p, way)
                    before = LineString([p - out * 1.6, p + out * 1.2]).buffer(foot / 2, cap_style="flat")
                    if self.street_at(p, out) is None or before.intersects(self.around.solid) or before.intersects(self.road): continue
                    found.append((away, line, s, p, out))
            found.sort(key=lambda f: f[0])
            last = None
            for away, line, s, p, out in found:
                # Two steps further along the edge each time, until there is a way to the door that no car has to stop for.
                if last is not None and np.hypot(*(p - last)) < 2.0: continue
                last = p
                # To the main door, or if a drive cuts that off, to the nearest.
                to = next((main_ for main_ in {by["main"]: 0, False: 0} if self.walk(p, out, main_)[0] is not None), None)
                if to is None: continue
                put(line, s, foot, False, False, thin)
                self.gates[-1].update(foot=True, far=to)
                break
            else: self.note("a gate for those on foot")
        self.said["gates"] = len(self.gates)

    def walk(self, p, out, main):
        """The way from a gate to a door, and that door. None if there is none, or only one along a drive."""
        house = min((h[0] for h in self.beside(p)), key=lambda s: s.distance(Point(p)), default=None) if not main else self.main_house()
        door = house is not None and self.door(house, p)
        if not door: return None, None, "doors for a gate"
        way = route(p - out * 1.6, door[0] + door[1], self.shape.buffer(-1.0).difference(self.solid.buffer(0.9)), self.road)
        if way is None: return None, door, "ways to a door"
        way = LineString([p + out * 0.4, *way.coords])
        return (None, door, "walks that would run along a drive") if lengthwise(way, self.road) else (way, door, "")

    def beside(self, p):
        """The houses that one reaches from there without going over a street."""
        part = min(self.parts, key=lambda q: q.distance(Point(p)))
        return [h for h in self.inside if h[0].intersects(part)]

    # What lies in it.

    def lay(self):
        """The court and the paths to every door, as shapes."""
        how, free = self.how, self.shape.difference(self.solid.buffer(0.05))
        court = how.get("court")
        if court and self.inside:
            ground = self.shape.buffer(-court.get("border", 2.4), **MITRE)
            near = self.solid.buffer(court.get("reach", 24.0), **MITRE) if court.get("reach") else ground
            self.court = tidy(ground.intersection(near).difference(self.solid), 1.6).difference(self.solid)
            self.court = unary_union([p for p in polygons(self.court, court.get("least", 60.0))])
        self.fields = Polygon()
        bands = (court or {}).get("bands")
        if bands and not self.court.is_empty:
            # Strips of another stone, straight along the front and across it.
            door = self.door(self.main_house(), self.shape.centroid.coords[0])
            out = door[1] if door else np.array([0.0, 1.0])
            o, a = door[0] if door else np.array(self.court.centroid.coords[0]), np.array([-out[1], out[0]])
            far, strips = 400.0, []
            for way, side, every in ((a, out, bands.get("every", 9.0)), (out, a, bands.get("across", 0))):
                if every: strips += [LineString([o + side * k * every - way * far, o + side * k * every + way * far]).buffer(bands.get("wide", 1.8) / 2, cap_style="flat") for k in range(-60, 61)]
            self.fields = unary_union([s for s in strips if s.intersects(self.court)]).intersection(self.court)
        ways, wide = [], how.get("path", 2.6)
        gates = [g for g in self.gates if g["main"]] + [g for g in self.gates if not g["main"]]
        for g in gates:
            p, out = np.array(g["at"]), g["out"]
            if g["drive"]: continue
            way, door, why = self.walk(p, out, g["main"] or g.get("far", False))
            if way is None: self.note(why); continue
            self.ways.append(way)
            # One stops a step before the door, the paving goes on.
            way = LineString([*way.coords, door[0] + door[1] * 0.3])
            ways.append(way.buffer((g["wide"] if g["main"] else max(wide, g["wide"])) / 2, cap_style="flat", **MITRE))
        # From the first door to the others.
        linked = [d for d in (self.door(h[0], np.array(self.shape.centroid.coords[0])) for h in sorted(self.inside, key=lambda h: h[0] is not self.main_house()) if h[0].area > how.get("house", 60.0)) if d]
        known = unary_union([w.intersection(self.shape) for w in [*self.around.footways, *self.walks]]) if self.walks or self.around.footways else None
        if how.get("link", True) and known is not None and not known.is_empty and not self.gates:
            # Where the map has walks between the houses, each door leads to the nearest.
            for d in linked:
                start = d[0] + d[1] * 1.6
                goal = np.array(known.interpolate(known.project(Point(start))).coords[0])
                if np.hypot(*(goal - start)) < wide: continue
                way = route(start, goal, self.shape.difference(self.solid.buffer(0.9)), self.road) if np.hypot(*(goal - start)) < how.get("lead", 40.0) else None
                if way is None: self.note("ways from a door"); continue
                if lengthwise(way, self.road): self.note("walks that would run along a drive"); continue
                self.ways.append(way)
                ways.append(LineString([d[0], *way.coords]).buffer(wide / 2, cap_style="flat", **MITRE))
        elif how.get("link", True) and len(linked) > 1:
            spots = [d[0] + d[1] * 1.6 for d in linked]
            done, rest = [0], list(range(1, len(spots)))
            tried, why = set(), {}
            while rest:
                pairs = [(i, j) for i in done for j in rest if (i, j) not in tried]
                # Who is reached from none of the nearest three stays by himself.
                if not pairs:
                    for j in rest: self.note(why.get(j, "ways between houses"))
                    break
                i, j = min(pairs, key=lambda e: np.hypot(*(spots[e[0]] - spots[e[1]])))
                tried.add((i, j))
                if not any(p.buffer(0.5).contains(Point(spots[i])) and p.buffer(0.5).contains(Point(spots[j])) for p in self.parts):
                    why.setdefault(j, "houses over a street")
                    continue
                way = route(spots[i], spots[j], self.shape.buffer(-1.0).difference(self.solid.buffer(0.9)), self.road) if sum(t[1] == j for t in tried) < 4 else None
                if way is None: why.setdefault(j, "ways between houses"); continue
                if lengthwise(way, self.road): why[j] = "walks that would run along a drive"; continue
                rest.remove(j); done.append(j)
                self.ways.append(way)
                ways.append(unary_union([way.buffer(wide / 2, cap_style="square", **MITRE), *[LineString([linked[k][0], spots[k]]).buffer(wide / 2, cap_style="flat") for k in (i, j)]]))
        for k, d in enumerate(linked if how.get("porch") else []):
            if k == 0 or d[2] > 14: self.things.append(("porch", float(d[0][0]), float(d[0][1]), math.atan2(*d[1])))
        self.paths = unary_union(ways).intersection(self.shape.buffer(0.5)).difference(self.solid).difference(self.drive) if ways else Polygon()
        self.court = self.court.difference(self.drive)
        self.fields = self.fields.intersection(self.court)
        trodden = [w.intersection(self.shape).buffer(1.2) for w in [*self.around.footways, *self.walks]]
        self.hard = unary_union([self.court, self.paths, self.drive, *trodden])
        self.said["court_square_metres"], self.said["paths_square_metres"] = round(self.court.area), round(self.paths.difference(self.court).area)


    # What grows and stands on it.

    def furnish(self):
        """Trees in rows, beds before the walls, benches, a flag and a rack: places, and which way each looks."""
        how, hard, used = self.how, self.hard, []
        gates = [(np.array(g["at"]), g["wide"] / 2 + 2.0) for g in self.gates] + [(np.array(g["panel"]["at"]), g["panel"]["long"] / 2 + 0.6) for g in self.gates if "panel" in g]
        # The distance to nothing is no number.
        far = lambda shape, p: 1e9 if shape.is_empty else shape.distance(Point(p))
        clear = lambda p, gap: all(np.hypot(*(p - g)) > r for g, r in gates) and all(np.hypot(*(p - u)) > max(gap, r) for u, r in used)

        def room(p, gap, walls):
            """Whether something fits there, so far from its like and from walls, off the drives and the gates."""
            return self.shape.contains(Point(p)) and far(self.around.solid, p) > walls and far(self.drive, p) > 1.2 and clear(p, gap)

        def rows(shape, every, start=0.0):
            for p in polygons(shape):
                many = max(int(p.exterior.length / every), 1)
                for k in range(many): yield frame(p.exterior, (k + 0.5 + start) % many * p.exterior.length / many)

        def tree(p, paved):
            self.trees.append((float(p[0]), float(p[1]), paved))
            used.append((p, 1.0))
        walk = unary_union([w.buffer(1.6) for w in self.ways]) if self.ways else Polygon()
        said = how.get("trees", {})
        if said.get("edge"):
            for p, _ in rows(self.shape.buffer(-said["edge"].get("in", 1.2), **MITRE), said["edge"]["every"]):
                if room(p, said["edge"]["every"] * 0.6, 2.2) and far(hard, p) > 0.5: tree(p, False)
                else: self.note("trees along the edge")
        if said.get("court") and self.court.area > said["court"].get("least", 250):
            # Round the court, so that its middle stays free to play and to line up in.
            for p, _ in rows(self.court.buffer(-said["court"].get("in", 2.6), **MITRE), said["court"]["every"], 0.25):
                if room(p, said["court"]["every"] * 0.7, 3.2) and not walk.contains(Point(p)): tree(p, True)
                else: self.note("trees round the court")
        if said.get("along"):
            for line in self.lanes():
                for s in np.arange(said["along"]["every"] / 2, line.length, said["along"]["every"]):
                    p, way = frame(line, s)
                    p = p + np.array([-way[1], way[0]]) * said["along"].get("off", 2.4) * self.dice.choice((-1, 1))
                    if room(p, said["along"]["every"] * 0.6, 2.6) and far(hard, p) > 0.6: tree(p, False)
        if said.get("groups"):
            # A few together, wherever the lawn is wide enough for them.
            group = said["groups"]
            x0, z0, x1, z1 = self.shape.bounds
            for x in np.arange(x0 + group["every"] / 2, x1, group["every"]):
                for z in np.arange(z0 + group["every"] / 2, z1, group["every"]):
                    middle = np.array([x, z]) + self.dice.uniform(-0.3, 0.3, 2) * group["every"]
                    turn = self.dice.uniform(0, math.tau)
                    for k in range(int(self.dice.integers(group["many"][0], group["many"][1] + 1))):
                        p = middle + (0 if k == 0 else group["apart"] * self.dice.uniform(0.9, 1.5)) * np.array([math.cos(turn + k * 2.4), math.sin(turn + k * 2.4)])
                        if room(p, group["apart"] * 0.8, 4.0) and far(hard, p) > 1.0: tree(p, False)
        if how.get("flag") and self.court.area > 100:
            to = next((np.array(g["at"]) for g in self.gates if g["main"]), np.array(self.court.centroid.coords[0]))
            door = self.door(self.main_house(), to)
            # In the court, before the door, with room for a class to stand round it.
            x0, z0, x1, z1 = self.court.bounds
            X, Z = np.meshgrid(np.arange(x0, x1, 1.5), np.arange(z0, z1, 1.5))
            inner = shapely.contains_xy(self.court.buffer(-2.5), X, Z)
            ahead = door[0] + door[1] * 7 if door else to
            spots = sorted(np.column_stack([X[inner], Z[inner]]), key=lambda p: np.hypot(*(p - ahead)))
            spot = next((p for p in spots[:400] if room(p, 3.0, 2.0)), None)
            if spot is None: self.note("a flag")
            else:
                self.things.append(("flagpole", float(spot[0]), float(spot[1]), math.atan2(*(door[1] if door else (0.0, 1.0)))))
                used.append((spot, 2.0))
        if how.get("racks") and self.gates:
            # Inside, near the gate, against the edge.
            gate = np.array(next((g for g in self.gates if g["main"]), self.gates[0])["at"])
            line = sorted(rows(self.shape.buffer(-1.7, **MITRE), 2.2), key=lambda f: np.hypot(*(f[0] - gate)))
            left = how["racks"]
            for p, way in line:
                if left and np.hypot(*(p - gate)) > 5 and room(p, 1.6, 1.5):
                    out = self.outward(p, way)
                    self.things.append(("rack", float(p[0]), float(p[1]), math.atan2(-out[0], -out[1])))
                    used.append((p, 1.2))
                    left -= 1
            if left: self.note("racks", left)
        seats = how.get("benches")
        if seats:
            found = []
            for p, way in rows(self.court.buffer(-0.7, **MITRE), seats["every"], 0.4) if self.court.area > 100 else []:
                into = np.array([-way[1], way[0]])
                found.append((p, into if self.court.contains(Point(p + into * 2)) else -into))
            for line in self.lanes() if seats.get("lanes") else []:
                for s in np.arange(seats["every"] * 0.6, line.length, seats["every"]):
                    p, way = frame(line, s)
                    side = np.array([-way[1], way[0]]) * self.dice.choice((-1, 1))
                    found.append((p + side * seats.get("off", 1.7), -side))
            for p, into in found:
                if room(p, 1.1, 0.8) and not walk.contains(Point(p)):
                    self.benches.append((float(p[0]), float(p[1]), math.atan2(into[0], into[1])))
                    used.append((p, 1.0))
                else: self.note("benches")
        # A tree in the court stands in a round of grass, where a place has them so.
        wide = (said.get("court") or {}).get("round", 0)
        self.rounds = unary_union([Point(x, z).buffer(wide, 6) for x, z, paved in self.trees if paved]).intersection(self.court) if wide else Polygon()
        ways = unary_union([w.buffer(2.0) for w in self.ways] + [self.drive.buffer(0.3)])
        shrub = lambda p: self.beds.append((float(p[0]), float(p[1])))
        if how.get("beds"):
            # Against the walls, a few metres on and a few off, but not before a door or in a path.
            bed = how["beds"]
            for k, (p, _) in enumerate(rows(self.solid.buffer(bed.get("off", 0.7), **MITRE), bed["every"])):
                on = (k * bed["every"]) % bed.get("turn", 12.0) < bed.get("turn", 12.0) * bed.get("share", 0.5)
                if on and self.shape.contains(Point(p)) and far(ways, p) > 0 and far(self.around.solid, p) > 0.4 and clear(p, 0.9): shrub(p)
        if how.get("hedge"):
            for p, _ in rows(self.shape.buffer(-0.55, **MITRE), how["hedge"].get("every", 0.55)):
                if far(self.outline, p) < 0.8 and far(hard, p) > 0.4 and far(self.around.solid, p) > 0.5 and all(np.hypot(*(p - g)) > r - 1.4 for g, r in gates): shrub(p)
        self.said.update(trees=len(self.trees), benches=len(self.benches), shrubs=len(self.beds), **{k: sum(t[0] == k for t in self.things) for k in ("flagpole", "rack") if any(t[0] == k for t in self.things)})

    def lanes(self):
        """The footways of the map in it, and those that were laid here."""
        found = [f.intersection(self.shape) for f in [*self.around.footways, *self.walks] if f.intersects(self.shape)] + self.ways
        return [l for f in found for l in lines(f) if l.length > 6]


def closed(plots):
    """Whether a wall of these plots stands between two points."""
    shut = [LineString([a, b]) for one in plots if one.how.get("edge", "none") != "none" for c in one.rows for a, b in zip(c, c[1:])]
    # The wall with the name is one too.
    for g in (g for one in plots for g in one.gates if "panel" in g):
        half = np.array([math.cos(g["turn"]), -math.sin(g["turn"])]) * g["panel"]["long"] / 2
        shut.append(LineString([g["panel"]["at"] - half, g["panel"]["at"] + half]))
    tree = shapely.STRtree(shut) if shut else None
    return lambda a, b: tree is not None and len(tree.query(LineString([a, b]).buffer(0.85), "intersects")) > 0


def mended(paths, plots):
    """Lines that people walk, [(kind, [(x, z), ...])], with the edges of these plots in their way: whatever crosses a wall ends there, and each gate is joined to the walk outside,
    so that whoever wants to go in goes through it."""
    crosses, out = closed(plots), []
    for kind, points in paths:
        part = [np.asarray(points[0], float)]
        for p in points[1:]:
            p = np.asarray(p, float)
            if crosses(part[-1], p):
                if len(part) > 1: out.append((kind, part))
                part = []
            part.append(p)
        if len(part) > 1: out.append((kind, part))
    said = []
    for one in plots:
        for way in one.ways:
            # Nobody turns a corner on a tree, so there is a point every few metres.
            c = np.array(way.coords)
            line = [c[0]] + [a + (b - a) * k / n for a, b in zip(c, c[1:]) for n in [max(1, math.ceil(np.hypot(*(b - a)) / 3))] for k in range(1, n + 1)]
            gate = next((g for g in one.gates if np.hypot(*(c[0] - g["at"])) < 1.0), None)
            if gate is None:
                out.append(("path", line))
                continue
            near = []
            for k, (kind, points) in enumerate(out):
                if kind == "path" and any(k == j for j in said): continue
                for i, p in enumerate(points):
                    away = np.hypot(*(p - c[0]))
                    if away < 16 and (p - np.array(gate["at"])) @ gate["out"] > 0.2: near.append((away, k, i))
            # The nearest that one reaches without going through a wall or along a road, best without going over one.
            best = None
            for far, k, i in sorted(near):
                if best is not None and far > best[0]: break
                link = LineString([c[0], out[k][1][i]])
                over_ = link.intersection(one.road).length
                if not crosses(c[0], out[k][1][i]) and not lengthwise(link, one.road) and (best is None or far + 2 * over_ < best[0]): best = (far + 2 * over_, k, i)
            if best is None: one.note("walks outside a gate")
            else:
                _, k, i = best
                kind, points = out[k]
                line = [points[i], *line]
                if 0 < i < len(points) - 1:
                    out[k] = (kind, points[:i + 1])
                    out.append((kind, points[i:]))
            said.append(len(out))
            out.append(("path", line))
    return out


def astray(plots):
    """Whether somebody who goes straight from one point to another in a ground, or out of it, would walk along a road."""
    def look(p, q):
        line = LineString([p, q])
        return any(line.distance(one.shape) < 1.0 and lengthwise(line, one.road) > 0 for one in plots if one.parts)
    return look


def plan(plots, around, kinds, seed=7):
    """One Plot for each outline whose kind has rules, the small ones before the large that they lie in."""
    done, taken = [], []
    order = sorted((p for p in plots if p["kind"] in kinds), key=lambda p: (kinds[p["kind"]].get("edge", "none") == "none", Polygon(p["ring"]).area if "ring" in p else p["shape"].area))
    for row in order:
        one = Plot(row, around, over(kinds[row["kind"]], row.get("own") or {}), None)
        # Dice of its own by where it lies: another plot more or less changes nothing here.
        one.dice = np.random.default_rng((seed, *(int(abs(v) * 10) for v in one.shape.centroid.coords[0])))
        near = [t for t in taken if t.intersects(one.shape)]
        if one.cut(unary_union(near) if near else Polygon()):
            one.fence()
            one.lay()
            one.furnish()
            taken.append(one.shape.buffer(0.3))
        done.append(one)
    return done
