"""A road in a gallery, which stones and snow slide over: python3 -m tools.streets.gallery PLAN.json MAP_FOLDER TOWN OUT

Rock sheds and avalanche galleries stand where a road runs below a face that keeps falling: open to the valley between pillars, closed to the hill, a roof with
earth on it that leads what falls over the road, and a wall across each end with a gate in it. The town draws the road on its own ground, and the ground goes up
the hill behind as it did before. This makes the rest, along the same line and under the same heights as tools/streets/bridge.py, whose files it writes too.
A laser from the air sees the roof and the tops of the walls. What is below comes from drawings and photographs.

Lengths in metres. `s` runs along the road from `zero`, `o` across it, more of it on the right of who goes that way, y in the heights of the survey.
  way      the road on the map, "way/1"
  zero     [x, z] where s is 0. `towards` [x, z] a point where s is more
  ends     [s, s] of the gallery
  half     where the road that the town draws ends, 3.66. From there to the walls the floor is concrete
  open     -1 or 1, the side of the valley
  walls    {"open": 8.8, "hill": 7.8, "thick": 1.8}   from the middle to their outer faces, and how thick the pillars are
  bays     how many openings, and `pillar` how broad what stands between them is, 3.0
  arcade   [4.3, 6.0]    over the road: where the arches of the openings spring, and their crowns. Towards the hill there are the same ones, walled up
  ceiling  {"side": 6.5, "middle": 7.6, "rib": [1.2, 0.5]}     over the road at the walls and in the middle, and the ribs below it from pillar to pillar
  roof     {"edge": [[s, y], ...], "slope": 0.06, "to": 21, "band": 2.6}     its upper side along the valley, how it climbs towards the hill, how far from the middle it
           goes until it lies in the ground there, and how far down from its edge a band of stone stands out
  heads    [{"s": [s, s], "gate": [5.2, 4.4, 6.0], "steps": [[o, y], ...], "band": [8.5, 11.0]}, ...]     the walls across the ends. `gate`: half as broad as it is, where its arch springs and
           its crown. `steps`: the height of the wall from there on until the next, in the order of o. The last one only says where the wall ends. `back`: the finish of the side
           that looks along the roof, `ashlar`
  stones   {"kinds": {"slate": 0.5, "slate_red": 0.5}, "high": 0.9, "long": [0.8, 1.8], "ring": 1.5, "band": "sandstone"}: the outer sides of those walls laid stone by stone, for stones
           that are as large as one sees them and not all of one colour, which no picture that repeats can show. Which finishes, and each one's share, how high a course is, from and
           to which length a stone, how far those over the gate reach out like a fan, 0 for none, and the finish of `band`. Without it they are of `ashlar` like the rest
  rail, finishes   as for a bridge, the railing on both sides

Its finishes are `ashlar`, `concrete`, `cover` for what lies on the roof, `steel`, and those that `stones` names.
"""
import json
import math
import sys
from pathlib import Path

import mapbox_earcut
import numpy as np

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from .bridge import PIECE, Bridge, build
from .town import Map


def bow(half, spring, crown, n=9):
    """The curve of a flat arch: places across from -half to half, and heights."""
    t = np.linspace(math.pi, 0, 2 * n + 1)
    return half * np.cos(t), spring + (crown - spring) * np.sin(t)


JOINT, PROUD = 0.022, 0.05        # metres: half a joint, and how far a stone stands out of it


class Gallery(Bridge):
    def __init__(self, plan, line, street, land):
        super().__init__(plan, line, street, land)
        self.side = plan["open"]
        walls, a, b = plan["walls"], *plan["ends"]
        self.valley, self.hill = self.side * walls["open"], -self.side * walls["hill"]
        # Faces towards the road.
        self.near, self.far = self.valley - self.side * walls["thick"], self.hill + self.side * walls["thick"]
        self.pillars = np.linspace(a + plan["pillar"] / 2, b - plan["pillar"] / 2, plan["bays"] + 1)

    def roof(self, s, o=None):
        """The height of its upper side."""
        r = self.plan["roof"]
        edge = np.interp(s, *np.array(r["edge"], float).T)
        return edge if o is None else edge + r["slope"] * (self.valley - np.asarray(o, float)) * self.side

    def along(self, finish, s, low, high, o, sees):
        """A standing face along the road, seen from less o (-1) or from more (1). In pieces that belong to one part each."""
        s, low, high = (np.asarray(v, float) for v in (s, low, high))
        part = np.floor((s[:-1] + s[1:]) / 2 / PIECE)
        cuts = [0, *(np.flatnonzero(np.diff(part)) + 1), len(s) - 1]
        for i, j in zip(cuts, cuts[1:]):
            S, Y = np.stack([s[i:j + 1]] * 2), np.stack([low[i:j + 1], high[i:j + 1]])
            if sees > 0: S, Y = S[:, ::-1], Y[:, ::-1]
            self.sheet(finish, S, o, Y, (S, Y))

    def flat(self, finish, s, y, o0, o1, sees):
        """A face that spans from o0 to o1 over a line of places along the road, seen from below (-1) or above (1)."""
        s, y = np.asarray(s, float), np.asarray(y, float)
        long = np.r_[0, np.cumsum(np.hypot(np.diff(s), np.diff(y)))]
        o0, o1 = sorted((o0, o1))
        O = np.array([[o0], [o1]] if sees > 0 else [[o1], [o0]])
        self.sheet(finish, np.stack([s] * 2), O, np.stack([y] * 2), (np.stack([long] * 2), O))

    # The parts.

    def arcade(self, face, inwards, back=None):
        """A row of arches along the road. `face` looks at the road and `back`, if there is one, away from it. `inwards` is the way from the wall to the road."""
        p, road = self.plan, self.deck
        spring, crown = p["arcade"]
        marks = self.pillars
        for m, n in zip(marks, marks[1:]):
            half = (n - m - p["pillar"]) / 2
            x, y = bow(half, spring, crown)
            s = np.r_[m, (m + n) / 2 + x, n]
            low = road(s) + np.r_[spring, y, spring]
            # Where a pillar begins the wall comes straight down to its head.
            self.along("ashlar", s, low, road(s) + p["ceiling"]["side"] + 0.1, face, inwards)
            if back is not None: self.along("ashlar", s, low, self.roof(s), back, -inwards)
            deep = back if back is not None else face - inwards * 0.7
            self.flat("ashlar", s[1:-1], low[1:-1], face, deep, -1)
        a, b = p["ends"]
        for m in marks:
            s0, s1 = max(m - p["pillar"] / 2, a), min(m + p["pillar"] / 2, b)
            o0, o1 = sorted((face, back if back is not None else face - inwards * 0.75))
            low = self.bottom(s0, s1, o0, o1)
            self.beam("ashlar", s0, s1, o0, o1, low, lambda s: road(s) + spring, step=99, faces="lr")
        # From the last pillars' middles to the ends.
        for s in ((a, marks[0]), (marks[-1], b)):
            s = np.array(s)
            self.along("ashlar", s, road(s) + spring, road(s) + p["ceiling"]["side"] + 0.1, face, inwards)
            if back is not None: self.along("ashlar", s, road(s) + spring, self.roof(s), back, -inwards)

    def sides(self):
        p, road, side = self.plan, self.deck, self.side
        a, b = p["ends"]
        self.arcade(self.near, -side, self.valley)
        self.arcade(self.far, side)
        s = np.linspace(a, b, max(2, math.ceil((b - a) / 3)) + 1)
        # The blind arches towards the hill, and below the open ones a wall down to the ground, a little back from the pillars.
        self.along("concrete", s, road(s) - 1.0, road(s) + p["arcade"][1] + 0.1, self.far - side * 0.7, side)
        out = self.valley - side * 0.5
        for m, n in zip(self.pillars, self.pillars[1:]):
            m, n = m + p["pillar"] / 2 - 0.05, n - p["pillar"] / 2 + 0.05
            self.beam("concrete", m, n, *sorted((out, out - side * 0.5)), self.bottom(m, n, *sorted((out, out - side * 0.5))), lambda v: road(v) + 0.05, ends=False, faces="tlr")
        # Two courses stand out along the top.
        band = p["roof"].get("band")
        if band:
            o = sorted((self.valley - side * 0.1, self.valley + side * 0.16))
            self.beam("ashlar", a, b, *o, lambda v: self.roof(v) - band, lambda v: self.roof(v) + 0.02)
            o = sorted((self.valley - side * 0.1, self.valley + side * 0.26))
            for y in (band, band * 0.45): self.beam("concrete", a, b, *o, lambda v, y=y: self.roof(v) - y - 0.12, lambda v, y=y: self.roof(v) - y + 0.12)

    def floor(self):
        """Concrete from the road to the walls, a finger above the ground that the town has beside its lanes."""
        half, (a, b) = self.plan.get("half", 3.66), self.plan["ends"]
        s = np.linspace(a, b, max(2, math.ceil((b - a) / 3)) + 1)
        for o0, o1 in ((half - 0.03, max(self.near, self.far)), (min(self.near, self.far), 0.03 - half)):
            for i in range(len(s) - 1): self.flat("concrete", s[i:i + 2], self.deck(s[i:i + 2]) + 0.015, o0, o1, 1)

    def cover(self):
        """The ceiling, its ribs, and what lies on the roof."""
        p, (a, b), c = self.plan, self.plan["ends"], self.plan["ceiling"]
        o0, o1 = sorted((self.near, self.far))
        o = np.linspace(o0, o1, 13)
        y = c["side"] + (c["middle"] - c["side"]) * (1 - ((o - (o0 + o1) / 2) / ((o1 - o0) / 2)) ** 2)
        s = np.linspace(a, b, max(2, math.ceil((b - a) / 3)) + 1)
        far = -self.side * p["roof"]["to"]
        across = np.linspace(*sorted((self.valley, far)), 9)
        for i in range(len(s) - 1):
            t = s[i:i + 2]
            down = lambda v: np.stack([np.broadcast_to(v[::-1, None], (len(v), 2))])[0]
            self.sheet("concrete", np.stack([t] * len(o)), o[::-1, None], self.deck(t)[None] + y[::-1, None], (np.stack([t] * len(o)), down(o)))
            self.sheet("cover", np.stack([t] * len(across)), across[:, None], self.roof(t[None], across[:, None]), (np.stack([t] * len(across)), np.broadcast_to(across[:, None], (len(across), 2))))
        wide, deep = c["rib"]
        for m in self.pillars:
            s0, s1 = max(m - wide / 2, a), min(m + wide / 2, b)
            for at, sees in ((s0, -1), (s1, 1)):
                O = np.stack([o] * 2) if sees > 0 else np.stack([o] * 2)[:, ::-1]
                Y = float(self.deck(at)) + (np.stack([y - deep, y + 0.05]) if sees > 0 else np.stack([y - deep, y + 0.05])[:, ::-1])
                self.sheet("ashlar", np.full(O.shape, at), O, Y, (O, Y))
            t = np.array([s0, s1])
            self.sheet("ashlar", np.stack([t] * len(o)), o[::-1, None], self.deck(t)[None] + y[::-1, None] - deep, (np.stack([t] * len(o)), np.broadcast_to(o[::-1, None], (len(o), 2))))

    def heads(self):
        middle = sum(self.plan["ends"]) / 2
        for number, h in enumerate(self.plan["heads"]):
            (a, b), (half, spring, crown), steps = h["s"], h["gate"], h["steps"]
            road = float(self.deck((a + b) / 2))
            x, y = bow(half, spring, crown)
            arch = lambda o: road + np.interp(o, x, y)
            edges = [o for o, _ in steps]
            outer = -1 if (a + b) / 2 < middle else 1
            # What one sees between stones is dark.
            behind = next(iter(self.plan["stones"]["kinds"])) if "stones" in self.plan else "ashlar"
            for (o0, top), (o1, _) in zip(steps, steps[1:]):
                marks = [o0, *(v for v in x if o0 < v < o1), o1]
                for c, d in zip(marks, marks[1:]):
                    gate = abs(c + d) / 2 < half
                    low = arch(np.array([c, d])) if gate else np.full(2, self.bottom(a, b, c, d))
                    for at, sees in ((a, -1), (b, 1)):
                        O, L = (np.array([c, d]), low) if sees > 0 else (np.array([d, c]), low[::-1])
                        rows = np.stack([O, O]), np.stack([L, np.full(2, top)])
                        self.sheet(behind if sees == outer else h.get("back", "ashlar"), np.full((2, 2), at), *rows, rows)
                    if gate: self.sheet("ashlar", np.array([[a, b]] * 2), np.array([[d, d], [c, c]]), np.stack([low[::-1]] * 2).T, (np.array([[a, b]] * 2), np.array([[d, d], [c, c]])))
                self.sheet("ashlar", np.array([[a, b]] * 2), np.array([[o0] * 2, [o1] * 2]), top, (np.array([[a, b]] * 2), np.array([[o0] * 2, [o1] * 2])))
            # The risers, the two ends, and the sides of the gate.
            tops = [t for _, t in steps[:-1]]
            foot = lambda o: self.bottom(a, b, o, o)
            for o, before, after in zip(edges, [None, *tops], [*tops, None]):
                low, high = sorted((before if before is not None else foot(o), after if after is not None else foot(o)))
                self.along("ashlar", [a, b], [low] * 2, [high] * 2, o, -1 if (before or -1e9) < (after or -1e9) else 1)
            for o, sees in ((-half, 1), (half, -1)): self.along("ashlar", [a, b], [self.bottom(a, b, o, o)] * 2, [road + spring] * 2, o, sees)
            if "stones" in self.plan: self.lay(h, a if outer < 0 else b, outer, np.random.default_rng(number + 1))
            elif "band" in h:
                s0, s1 = sorted(((a if outer < 0 else b) - outer * 0.05, (a if outer < 0 else b) + outer * 0.12))
                self.beam("ashlar", s0, s1, edges[0] - 0.12, edges[-1], *(road + v for v in h["band"]), step=99)

    def lay(self, h, at, way, dice):
        """The outer side of a wall across the road, stone by stone: courses of long and short ones, as high as the wall is there, and a fan of them over the gate."""
        p, (half, spring, crown), steps = self.plan["stones"], h["gate"], h["steps"]
        road = float(self.deck(sum(h["s"]) / 2))
        left, right = steps[0][0], steps[-1][0]
        foot = min(self.bottom(*h["s"], o, o) for o in np.linspace(left, right, 12))
        wall = unary_union([box(o0, foot, o1, top) for (o0, top), (o1, _) in zip(steps, steps[1:])])
        x, y = bow(half, spring, crown)
        gate = Polygon([(-half, foot - 1), *zip(x, road + y), (half, foot - 1)])
        kinds = list(p["kinds"])
        share = np.array([p["kinds"][k] for k in kinds], float)
        pick = lambda: kinds[dice.choice(len(kinds), p=share / share.sum())]
        fan, stones = Polygon(), []
        if p.get("ring"):
            # Wedges, each as broad at the gate as a stone is high, and not all as long.
            many = max(3, round(math.pi * (half + crown - spring) / 2 / p["high"])) | 1
            turn = np.linspace(math.pi, 0, many + 1)
            on = lambda q, out: ((half + out) * np.cos(q), road + spring + (crown - spring + out) * np.sin(q))
            for q0, q1 in zip(turn, turn[1:]):
                out = p["ring"] * dice.uniform(0.8, 1.1)
                q = np.linspace(q0, q1, 4)
                stones.append((pick(), Polygon([*zip(*on(q, 0)), *zip(*on(q[::-1], out))])))
            fan = unary_union([s.buffer(0.005) for _, s in stones])
        band = [road + v for v in h["band"]] if "band" in h else [math.inf] * 2
        # The band has courses of its own, and those above and below end at it.
        marks, high = [foot], max(top for _, top in steps)
        while marks[-1] < high - 0.05:
            to = marks[-1] + p["high"] * (1 if dice.random() < 0.7 else 0.55)
            for v in (*band, high):
                if marks[-1] + 0.05 < v < to + 0.3: to = v
            marks.append(to)
        for y0, y1 in zip(marks, marks[1:]):
            tan = band[0] - 0.01 < (y0 + y1) / 2 < band[1]
            o = left - dice.uniform(0, 1) * p["long"][0]
            while o < right:
                to = o + dice.uniform(*p["long"])
                # No splinter at the end of a course.
                if right - to < p["long"][0] / 2: to = right
                stones.append((p["band"] if tan else pick(), box(o, y0, to, y1).difference(fan)))
                o = to
        free = wall.difference(gate)
        for finish, stone in stones:
            seen = stone.intersection(free).buffer(-JOINT, join_style="mitre")
            for part in getattr(seen, "geoms", [seen]):
                if part.area > 0.03: self.stone(finish, part, at, way, dice)

    def stone(self, finish, shape, at, way, dice):
        """One stone in a wall across the road, with its sides."""
        ring = np.array(shape.simplify(0.004).normalize().exterior.coords)[:-1]
        if np.dot(ring[:, 0], np.roll(ring[:, 1], -1)) < np.dot(ring[:, 1], np.roll(ring[:, 0], -1)): ring = ring[::-1]
        index = np.asarray(mapbox_earcut.triangulate_float64(ring, np.array([len(ring)], np.uint32)), int).reshape(-1, 3)
        p, q, w = (ring[index[:, k]] for k in range(3))
        round_ = (q[:, 0] - p[:, 0]) * (w[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (w[:, 0] - p[:, 0]) > 0
        index = np.where((~round_ if way > 0 else round_)[:, None], index, index[:, ::-1])
        # Each is cut from another place, and the next one's grain runs another way.
        shift, turned = dice.uniform(0, 8, 2), dice.random() < 0.5
        cut = lambda v: (v[:, ::-1] if turned else v) + shift
        # A little uneven, as cut stones are.
        front = at + way * (PROUD + dice.uniform(-0.015, 0.015))
        self.put(finish, np.full(len(ring), front), ring[:, 0], ring[:, 1], cut(ring), index)
        for a, b in zip(ring, np.roll(ring, -1, 0)):
            c, d = (b, a) if way > 0 else (a, b)
            # The way out of the stone is to the right of a ring that goes round it to the left.
            side = np.array([c, d, d, c])
            self.put(finish, np.array([at, at, front, front]), side[:, 0], side[:, 1], cut(side) + np.array([[0, 0], [0, 0], [0.05, 0.05], [0.05, 0.05]]), np.array([[0, 1, 2], [0, 2, 3]]))

    def make(self):
        for part in (self.floor, self.sides, self.cover, self.heads, self.rail): part()
        return self


def stands(plan, folder):
    """The ground that a gallery takes, as round places [x, z, metres]: tools/landscape/growth.py keeps plants off it. A laser takes its roof for a wood."""
    folder = Path(folder)
    changes = folder / "changes.json"
    streets = Map(folder / "map.osm", json.loads(changes.read_text()) if changes.exists() else None)
    streets.place(json.loads((folder / "map.json").read_text())["box"])
    return roof(Gallery(plan, LineString(streets.line(plan["way"])), None, None))


def roof(made):
    plan = made.plan
    a, b = min(plan["ends"][0], *(h["s"][0] for h in plan["heads"])), max(plan["ends"][1], *(h["s"][1] for h in plan["heads"]))
    o0, o1 = sorted((made.valley, -made.side * plan["roof"]["to"]))
    out = []
    for v in np.linspace(o0, o1, math.ceil((o1 - o0) / 3) + 1):
        # In a bend its outer side is longer than its road.
        many = math.ceil((b - a) / 3) + 1
        while (np.hypot(*np.diff(spots := made.spot(np.linspace(a, b, many), v), axis=0).T) > 3).any(): many += 1
        out += [[*spot, 2.2] for spot in spots.round(2).tolist()]
    return out


if __name__ == "__main__":
    if len(sys.argv) != 5: raise SystemExit(__doc__)
    print(sys.argv[4], build(json.loads(Path(sys.argv[1]).read_text()), *sys.argv[2:], kind=Gallery), "triangles")
