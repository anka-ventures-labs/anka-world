"""An open arch bridge from its measures: python3 -m tools.streets.bridge PLAN.json MAP_FOLDER TOWN OUT

The town draws the road on the bridge. This makes all that carries it, along the same line and under the same heights, down into the surveyed ground: slab and
beams, railings with openings, pairs of columns with ties, two ribs, towers, abutments. A laser survey from the air gives nearly every number: lay its points
out along the deck and look at them from the side and in slices (tools/measuring/README.md).

Lengths in metres. `s` runs along the road from `zero`, `o` across it, y in the heights of the survey.
  way      the bridge on the map, "way/1"
  zero     [x, z] where s is 0. `towards` [x, z] a point where s is more
  ends     [s, s] of the slab
  half     where the road that the town draws ends, 3.66, and `kerb` where the kerb begins, if there is a strip of concrete between
  deck     {"edge": 4.45, "slab": 0.35, "beams": [2.6, 0.5, 1.5]}        to its edge, thickness, and the beams' place, breadth and depth. `row`: how many beams from side to side, 2. `arched`: how much
           higher their underside is halfway between two columns, 0. Beyond the last column they are as thin as that all along
           Or one hollow girder instead of beams: `box`: {"half": [3.3, 2.7], "deep": [2.3, 5.6], "on": [s, ...]}, half its breadth above and below, its depth halfway and over its
           piers, and where those are. Its underside is curved between them, and on towards the banks as far as half way to the next pier
  rail     {"in": 3.95, "out": 4.3, "high": 1.15, "foot": 0.3, "cap": 0.2, "pitch": 0.6, "open": 0.3, "posts": [s, ...]}   `open` 0 for a solid barrier.
           `bars`: [[0.45, 0.8], ...] for one to look through: beams from and to those heights on a post every `pitch`, and `pipe`: 1.05 the height of a handrail of steel, 0 for none
  finishes {"concrete": "pale_concrete"}: another name for one of its finishes, for a bridge that is newer or darker than others of the same game
  bents    [s, ...]   pairs of columns. Over an arch they stand on it
  column   {"at": 2.65, "along": 0.65, "across": 1.2, "tie": 9.5}        a tie across every so many metres
  arch     {"top": [[s, y], ...], "deep": [1.52, 2.74], "at": 2.6, "across": 1.37}     the upper side as measured, depth at the crown and at the springing.
           `struts`: [s, ...] where its ribs are tied, otherwise below each pair of columns, and `strut`: [0.6, 0.85] how long and deep those are.
           A list of them for several in a row. `half`: true for one that springs from its lower end only, and is closed at the other
  towers   [{"s": [s, s], "steps": [[y, out], ...], "in": 3.0, "over": 1.3, "wall": 0.8}]   how far out it reaches below each height, over the rail
  piers    [{"s": [s, s], "out": 3.2, "in": 0.65, "panel": [0.65, 0.4], "ties": 2.8, "plinth": {"s": [s, s], "out": 3.6, "top": y}}]   two walls below the beams from `in` to
           `out`, with a panel so far from their edges and so deep, tied every so many metres
  abutments [[s, s], ...]   solid down to the ground

OUT gets bridge.json, with the railings as walls, and pieces for addons/anka_world/streets/bridge.gd.
"""
import json
import math
import re
import sys
import tempfile
from pathlib import Path

import mapbox_earcut
import numpy as np
import shapely
from shapely.geometry import LineString, Point

from tools.solids.glb import save
from .build import Part, replace
from ..landscape.heights import unpack
from .ground import Slope
from .town import Map

PIECE = 36.0
MADE = "atum-world tools/streets/bridge"


class Bridge:
    def __init__(self, plan, line, street, land):
        self.plan, self.street, self.land = plan, street, land
        self.zero = line.project(Point(plan["zero"]))
        self.turn = 1 if line.project(Point(plan["towards"])) > self.zero else -1
        self.line, self.faces = line, {}
        arches = plan.get("arch") or []
        self.arches = [self.rib(r) for r in ([arches] if isinstance(arches, dict) else arches)]

    def spot(self, s, o=0.0):
        """x and z of a place on the bridge."""
        s, o = np.broadcast_arrays(np.asarray(s, float), np.asarray(o, float))
        q = self.zero + self.turn * s
        def at(v):
            p = shapely.get_coordinates(shapely.line_interpolate_point(self.line, np.clip(v, 0, self.line.length).ravel())).reshape(*v.shape, 2)
            for end, past in ((0.0, np.minimum(v, 0)), (self.line.length, np.maximum(v - self.line.length, 0))):
                a, b = (np.array(self.line.interpolate(max(min(end + d, self.line.length), 0)).coords[0]) for d in (-1, 1))
                p = p + past[..., None] * (b - a) / np.hypot(*(b - a))
            return p
        # A bend of the road's line is a corner. The bridge goes round it smoothly.
        d = at(q + 1.5) - at(q - 1.5)
        d = d / np.hypot(d[..., 0], d[..., 1])[..., None] * self.turn
        return at(q) + np.stack([-d[..., 1], d[..., 0]], -1) * o[..., None]

    def deck(self, s):
        """The height of the road. Past the ends it goes on as it was."""
        s = np.asarray(s, float)
        a, b = self.plan["ends"]
        p = self.spot(np.clip(s, a, b))
        return self.street(p[..., 0], p[..., 1])

    def bottom(self, s0, s1, o0, o1):
        """Below the lowest ground under a footprint."""
        s, o = np.meshgrid(np.linspace(s0, s1, 4), np.linspace(o0, o1, 4))
        p = self.spot(s, o)
        return float(self.land(p[..., 0], p[..., 1]).min()) - 1.2

    def put(self, finish, s, o, y, uv, index):
        """Triangles by their places. Each face gets its own points, so that edges stay sharp."""
        s, o, y, uv = (np.asarray(v, float) for v in (s, o, y, uv))
        finish = self.plan.get("finishes", {}).get(finish, finish)
        xz = self.spot(s, o)
        at, index = np.column_stack([xz[:, 0], y, xz[:, 1]]), np.asarray(index, int).reshape(-1, 3)
        key = (finish, math.floor(s.mean() / PIECE))
        a, b, c = (at[index[:, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        long = np.linalg.norm(n, axis=1)
        keep = long > 1e-8
        index, n = index[keep], n[keep] / long[keep][:, None]
        normal = np.zeros_like(at)
        for k in range(3): np.add.at(normal, index[:, k], n)
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
        self.faces.setdefault(key, []).append((at, normal, uv, index))

    def sheet(self, finish, s, o, y, uv):
        """A grid of points, rows by columns, as one face. Seen from the side on which its rows run up and its columns to the right."""
        s, o, y = np.broadcast_arrays(*(np.asarray(v, float) for v in (s, o, y)))
        h, w = s.shape
        k = np.arange(h * w).reshape(h, w)
        a, b, c, d = k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, 1:].ravel(), k[1:, :-1].ravel()
        # Longer than a piece goes to pieces, so that far ones are drawn with less.
        tri = np.concatenate([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])
        self.put(finish, s.ravel(), o.ravel(), y.ravel(), np.stack([np.broadcast_to(uv[0], s.shape).ravel(), np.broadcast_to(uv[1], s.shape).ravel()], 1), tri)

    def beam(self, finish, s0, s1, o0, o1, low, high, step=3.0, ends=True, faces="tblr"):
        """A body along the road from s0 to s1. low and high are heights, or give them for every s."""
        n = max(1, math.ceil((s1 - s0) / step))
        marks = np.linspace(s0, s1, n + 1)
        # In pieces that belong to one part of the bridge each.
        cuts = [i for i in range(1, n) if math.floor(marks[i] / PIECE) != math.floor(marks[i - 1] / PIECE)]
        for i, j in zip([0, *cuts], [*cuts, n]):
            s = marks[i:j + 1]
            l, h = (np.asarray(v(s) if callable(v) else np.full(len(s), v), float) for v in (low, high))
            if "r" in faces: self.sheet(finish, np.stack([s, s])[:, ::-1], o1, np.stack([l, h])[:, ::-1], (np.stack([s, s])[:, ::-1], np.stack([l, h])[:, ::-1]))
            if "l" in faces: self.sheet(finish, np.stack([s, s]), o0, np.stack([l, h]), (np.stack([s, s]), np.stack([l, h])))
            if "t" in faces: self.sheet(finish, np.stack([s, s]), np.array([[o0], [o1]]), np.stack([h, h]), (np.stack([s, s]), np.array([[o0], [o1]])))
            if "b" in faces: self.sheet(finish, np.stack([s, s]), np.array([[o1], [o0]]), np.stack([l, l]), (np.stack([s, s]), np.array([[o1], [o0]])))
        if ends:
            for s, a, b in ((s0, o1, o0), (s1, o0, o1)):
                l, h = (float(np.asarray(v(np.array([s])))[0]) if callable(v) else v for v in (low, high))
                self.sheet(finish, np.full((2, 2), s), np.array([[a, b]] * 2), np.array([[l, l], [h, h]]), (np.array([[a, b]] * 2), np.array([[l, l], [h, h]])))

    def post(self, finish, s0, s1, o0, o1, low, high): self.beam(finish, s0, s1, o0, o1, low, high, step=99, faces="tblr")

    # The parts.

    def beams(self, s):
        """How far the beams reach below the road."""
        p, s = self.plan["deck"], np.asarray(s, float)
        if box := p.get("box"):
            on = np.array(sorted(box["on"]), float)
            reach = np.diff(on).min() / 2 if len(on) > 1 else (self.plan["ends"][1] - self.plan["ends"][0]) / 2
            u = np.abs(s[..., None] - on).min(-1) / reach
            return box["deep"][0] + (box["deep"][1] - box["deep"][0]) * (1 - np.minimum(u, 1)) ** 2
        deep, rise = p["beams"][2], p.get("arched", 0)
        if not rise: return np.full(s.shape, float(deep))
        marks = np.array(sorted([*self.plan["bents"], *(v for q in self.plan.get("piers", []) for v in q["s"])]), float)
        # Two in one place carry the same end of an arch.
        marks = marks[np.r_[True, np.diff(marks) > 0.1]] if len(marks) else marks
        if len(marks) < 2: return np.full(s.shape, float(deep))
        i = np.searchsorted(marks, s).clip(1, len(marks) - 1)
        u = 2 * (s - marks[i - 1]) / (marks[i] - marks[i - 1]) - 1
        # Past the last one they stay deep until its column ends.
        past = np.maximum(marks[0] - s, s - marks[-1])
        return deep - rise * np.where(past > 0, np.clip(past - self.plan["column"]["along"], 0, 1), 1 - np.minimum(u ** 2, 1))

    def slab(self):
        p, (a, b) = self.plan["deck"], self.plan["ends"]
        rail, half = self.plan["rail"], self.plan.get("half", 3.66)
        road = self.deck
        self.beam("concrete", a, b, -p["edge"], p["edge"], lambda s: road(s) - 0.04 - p["slab"], lambda s: road(s) - 0.04, faces="blr")
        # A thicker band along the edge, as a shadow line under the railing.
        for side in (-1, 1):
            o = sorted((side * (p["edge"] - 0.02), side * (p["edge"] + 0.12)))
            self.beam("concrete", a, b, *o, lambda s: road(s) - 0.14, lambda s: road(s) + 0.1)
            # The kerb slopes up from the road to the railing.
            kerb = max(self.plan.get("kerb", half), half)
            s = np.arange(a, b + 3, 3.0).clip(a, b)
            for i in range(len(s) - 1):
                t = s[i:i + 2]
                y = road(t)
                if kerb > half + 0.05:
                    flat = np.array([[half - 0.02], [kerb]]) if side > 0 else np.array([[-kerb], [0.02 - half]])
                    self.sheet("concrete", np.stack([t] * 2), flat, np.stack([y, y]) - 0.01, (np.stack([t] * 2), flat))
                near, mid, far = np.full(2, side * (kerb - 0.02)), np.full(2, side * (kerb + 0.14)), np.full(2, side * p["edge"])
                rows = np.stack([near, mid, far]) if side > 0 else np.stack([far, mid, near])
                lift = np.array([-0.03, 0.2, 0.22] if side > 0 else [0.22, 0.2, -0.03])[:, None]
                self.sheet("concrete", np.stack([t] * 3), rows, y[None] + lift, (np.stack([t] * 3), rows))
        if box := p.get("box"):
            (top, low), s = box["half"], np.arange(a, b + 1.5, 1.5).clip(a, b)
            # A point of it where it is deepest, above its columns, and none close beside that.
            on = np.array([v for v in box["on"] if a < v < b], float)
            s = np.unique(np.concatenate([[a, b], on, *([v] for v in s if a < v < b and np.abs(v - on).min(initial=9) > 0.1)]))
            for i in range(len(s) - 1):
                t = s[i:i + 2]
                # Its walls end inside the slab, however the two are cut into pieces.
                up, down = road(t) + 0.06 - p["slab"], road(t) - self.beams(t)
                along = np.stack([t, t])
                self.sheet("concrete", along, np.array([[-low], [-top]]), np.stack([down, up]), (along, np.stack([down, up])))
                self.sheet("concrete", along[:, ::-1], np.array([[low], [top]]), np.stack([down, up])[:, ::-1], (along[:, ::-1], np.stack([down, up])[:, ::-1]))
                self.sheet("concrete", along, np.array([[low], [-low]]), np.stack([down, down]), (along, np.array([[low], [-low]])))
            for v, way in ((a, 1), (b, -1)):
                up, down = float(road(v)) + 0.06 - p["slab"], float(road(v) - self.beams(v))
                o = np.array([[low, -low], [top, -top]]) * way
                self.sheet("concrete", np.full((2, 2), v), o, np.array([[down] * 2, [up] * 2]), (o, np.array([[down] * 2, [up] * 2])))
            return
        at, wide, deep = p["beams"]
        many = p.get("row", 2)
        arched = p.get("arched", 0)
        for o in np.linspace(-at, at, many): self.beam("concrete", a, b, o - wide / 2, o + wide / 2, lambda s: road(s) - self.beams(s), lambda s: road(s) - 0.05 - p["slab"], step=0.6 if arched else 3.0, faces="blr")
        for s in (self.plan["bents"] if arched else np.arange(a + 1, b, 6.3)) if many > 1 else []:
            self.beam("concrete", s - 0.15, s + 0.15, -at, at, lambda v: self.deck(v) - deep * 0.8, lambda v: self.deck(v) - p["slab"], faces="blr")

    def rail(self):
        r, (a, b) = self.plan["rail"], self.plan["ends"]
        solid = [(t["s"][0], t["s"][1]) for t in self.plan.get("towers", [])]
        posts = sorted(r["posts"])
        wide = 0.42
        for side in (-1, 1):
            o0, o1 = sorted((side * r["in"], side * r["out"]))
            for s in posts:
                if any(x - 0.3 < s < y + 0.3 for x, y in solid): continue
                self.beam("concrete", s - wide / 2, s + wide / 2, o0 - 0.05, o1 + 0.05, lambda v: self.deck(v) + 0.05, lambda v: self.deck(v) + r["high"] + 0.06, step=9)
            marks = sorted({a, b, *(s for s in posts if a < s < b), *(v for x in solid for v in x)})
            for s0, s1 in zip(marks, marks[1:]):
                if any(x <= (s0 + s1) / 2 <= y for x, y in solid): continue
                in0, in1 = s0 + (wide / 2 if s0 in posts else 0), s1 - (wide / 2 if s1 in posts else 0)
                self.panel(in0, in1, o0, o1, r)

    def panel(self, s0, s1, o0, o1, r):
        """One length of railing, pierced by narrow openings with round heads."""
        if "bars" in r:
            road, posts = self.deck, max(1, round((s1 - s0) / r["pitch"]))
            for low, high in r["bars"]: self.beam("concrete", s0, s1, o0, o1, lambda s: road(s) + low, lambda s: road(s) + high, step=3)
            tall = max(high for _, high in r["bars"])
            for s in s0 + (np.arange(posts) + 0.5) * (s1 - s0) / posts: self.beam("concrete", s - 0.15, s + 0.15, o0 + 0.04, o1 - 0.04, lambda v: road(v) - 0.05, lambda v: road(v) + tall - 0.02, step=9, faces="lr")
            if r.get("pipe"):
                m = (o0 + o1) / 2
                self.beam("steel", s0, s1, m - 0.03, m + 0.03, lambda s: road(s) + r["pipe"] - 0.06, lambda s: road(s) + r["pipe"], step=3)
                for s in s0 + (np.arange(posts) + 0.5) * (s1 - s0) / posts: self.beam("steel", s - 0.02, s + 0.02, m - 0.02, m + 0.02, lambda v: road(v) + tall - 0.02, lambda v: road(v) + r["pipe"] - 0.05, step=9, faces="lr")
            return
        if not r["open"]:
            road = self.deck
            self.beam("concrete", s0, s1, o0, o1, lambda s: road(s), lambda s: road(s) + r["high"], step=3)
            return
        count = max(int((s1 - s0 - 0.3) / r["pitch"]), 0)
        first = (s0 + s1) / 2 - (count - 1) / 2 * r["pitch"]
        low, high, half = r["foot"] + 0.05, r["high"] - r["cap"] - 0.08, r["open"] / 2
        road = self.deck
        self.beam("concrete", s0, s1, o0 - 0.04, o1 + 0.04, lambda s: road(s) + r["high"] - r["cap"], lambda s: road(s) + r["high"], step=3)
        self.beam("concrete", s0, s1, o0 - 0.03, o1 + 0.03, lambda s: road(s) + 0.0, lambda s: road(s) + r["foot"], step=3, faces="tlr")
        t = np.linspace(0, math.pi, 6)
        top = r["high"] - r["cap"]
        a = s0
        for i in range(count):
            m = first + i * r["pitch"]
            b = first + (i + 0.5) * r["pitch"] if i < count - 1 else s1
            outer = np.array([(a, r["foot"]), (b, r["foot"]), (b, top), (a, top)])
            hole = np.array([(m - half, low), *zip(m - half * np.cos(t), high - half + half * np.sin(t)), (m + half, low)])
            flat = np.concatenate([outer, hole])
            index = np.asarray(mapbox_earcut.triangulate_float64(flat, np.array([4, len(flat)], np.uint32)), int).reshape(-1, 3)
            p, q, w = (flat[index[:, k]] for k in range(3))
            ccw = (q[:, 0] - p[:, 0]) * (w[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (w[:, 0] - p[:, 0]) > 0
            index = np.where(ccw[:, None], index, index[:, ::-1])
            y = road(flat[:, 0]) + flat[:, 1]
            self.put("concrete", flat[:, 0], np.full(len(flat), o0), y, np.column_stack([flat[:, 0], y]), index[:, ::-1])
            self.put("concrete", flat[:, 0], np.full(len(flat), o1), y, np.column_stack([flat[:, 0], y]), index)
            ring = np.concatenate([hole, hole[:1]])
            y = road(ring[:, 0]) + ring[:, 1]
            long = np.r_[0, np.cumsum(np.hypot(*np.diff(ring, axis=0).T))]
            self.sheet("concrete", np.stack([ring[:, 0]] * 2), np.array([[o0], [o1]]), np.stack([y, y]), (np.stack([long] * 2), np.array([[0.0], [o1 - o0]])))
            a = b

    def rib(self, r):
        """An arch with a smooth line, of the fourth degree, through what was measured, which has the noise of a laser on rough concrete."""
        p = np.array(r["top"], float)
        s = np.linspace(p[0, 0], p[-1, 0], 61)
        mid, half = (p[0, 0] + p[-1, 0]) / 2, (p[-1, 0] - p[0, 0]) / 2
        y = np.polyval(np.polyfit((p[:, 0] - mid) / half, p[:, 1], 4), (s - mid) / half)
        crown = s[y.argmax()]
        # Half an arch springs from its lower end, and hangs in the air at the other.
        free = [0 if y[0] > y[-1] else -1] if r.get("half") else []
        if free: crown = s[free[0]]
        return {**r, "s": s, "y": y, "crown": crown, "reach": half * (2 if free else 1), "free": free}

    def arch_below(self, s):
        """The arch that carries what stands there, also at the very end of a half one."""
        return next((r for r in self.arches if r["s"][0] < s < r["s"][-1] or any(abs(s - r["s"][k]) < 0.01 for k in r["free"])), None)

    def hangs(self, s):
        """Metres from the road down to the lower side of what carries it, where a column takes it."""
        d = self.plan["deck"]
        return float(self.beams(s)) if d.get("box") else d["beams"][2]

    def bents(self):
        c = self.plan.get("column")
        if self.plan.get("bents") and (box := self.plan["deck"].get("box")) and c["at"] + c["across"] / 2 > box["half"][1] + 0.05: raise ValueError("its columns stand beside its girder and not below it")
        for s in self.plan.get("bents", []):
            on = self.arch_below(s)
            a, b = s - c["along"] / 2, s + c["along"] / 2
            # A girder that is deepest there is higher over the edges of the column, which goes up into it.
            under = np.linspace(a - 0.22, b + 0.22, 9) if self.plan["deck"].get("box") else [s]
            high = max(float(self.deck(v)) - self.hangs(v) for v in under) + 0.05
            foot = float(np.interp([a, b], on["s"], on["y"]).min()) - 0.3 if on else min(self.bottom(a, b, k - 0.6, k + 0.6) for k in (-c["at"], c["at"]))
            if high - foot < 0.4: continue
            for side in (-1, 1):
                o0, o1 = sorted((side * (c["at"] - c["across"] / 2), side * (c["at"] + c["across"] / 2)))
                self.post("concrete", a, b, o0, o1, foot, high)
                # A little wider where it takes the beam.
                if high - foot > 3:
                    for lift, more in ((0.0, 0.22), (0.45, 0.1)): self.post("concrete", a - more, b + more, o0, o1, high - lift - 0.45, high - lift)
            y = high - c["tie"] * 0.55
            while y > foot + 2.0:
                self.beam("concrete", s - 0.2, s + 0.2, -c["at"] + c["across"] / 2, c["at"] - c["across"] / 2, y - 0.75, y, ends=True, faces="tb")
                y -= c["tie"]

    def arch(self, r):
        s, y = r["s"], r["y"]
        rise = np.gradient(y, s)
        across = np.column_stack([rise, -np.ones_like(s)]) / np.hypot(rise, 1)[:, None]        # from the upper side into the rib
        crown, foot = r["deep"]
        u = np.abs((s - r["crown"]) / r["reach"]).clip(0, 1)
        under = np.column_stack([s, y]) + across * (crown + (foot - crown) * u ** 1.6)[:, None]
        long = np.r_[0, np.cumsum(np.hypot(np.diff(s), np.diff(y)))]
        cuts = sorted({0, len(s) - 1, *(i for i in range(1, len(s)) if math.floor(s[i] / PIECE) != math.floor(s[i - 1] / PIECE))})
        for side in (-1, 1):
            o0, o1 = sorted((side * (r["at"] - r["across"] / 2), side * (r["at"] + r["across"] / 2)))
            for i, j in zip(cuts, cuts[1:]):
                k = slice(i, j + 1)
                S, Y, L = np.stack([under[k, 0], s[k]]), np.stack([under[k, 1], y[k]]), np.stack([long[k]] * 2)
                H = np.stack([np.zeros(j + 1 - i), np.hypot(*(np.column_stack([s, y]) - under)[k].T)])
                self.sheet("concrete", S, o0, Y, (L, H))
                self.sheet("concrete", S[:, ::-1], o1, Y[:, ::-1], (L[:, ::-1], H[:, ::-1]))
                self.sheet("concrete", np.stack([s[k]] * 2), np.array([[o0], [o1]]), np.stack([y[k]] * 2), (L, np.array([[o0], [o1]])))
                self.sheet("concrete", np.stack([under[k, 0]] * 2), np.array([[o1], [o0]]), np.stack([under[k, 1]] * 2), (L, np.array([[o1], [o0]])))
            for k in r["free"]:
                a, b = (o1, o0) if k == 0 else (o0, o1)
                ends = np.stack([under[k], (s[k], y[k])])
                self.sheet("concrete", ends[:, :1].repeat(2, 1), np.array([[a, b]] * 2), ends[:, 1:].repeat(2, 1), (np.array([[a, b]] * 2), ends[:, 1:].repeat(2, 1)))
        inner, (along, deep) = r["at"] - r["across"] / 2, r.get("strut", (0.6, 0.85))
        for m in r["struts"] if "struts" in r else [v for v in self.plan["bents"] if s[0] + 2 < v < s[-1] - 2]:
            t = float(np.interp(m, s, y))
            self.beam("concrete", m - along / 2, m + along / 2, -inner, inner, t - 0.25 - deep, t - 0.25, faces="tb")

    def piers(self):
        for p in self.plan.get("piers", []):
            (a, b), out, inner = p["s"], p["out"], p["in"]
            edge, back = p.get("panel", (0, 0))
            low, m = self.bottom(a, b, -out, out), (a + b) / 2
            # Up into the beams, however high those are arched there.
            box = "box" in self.plan["deck"]
            top = (lambda s: self.deck(s) - self.beams(s) + 0.05) if box else lambda s: self.deck(s) - self.plan["deck"]["beams"][2] + self.plan["deck"].get("arched", 0) + 0.02
            for side in (-1, 1):
                o0, o1 = sorted((side * inner, side * (out - back)))
                self.beam("concrete", a, b, o0, o1, low, top, step=1.0 if box else 99)
                o0, o1 = sorted((side * (out - back - 0.02), side * out))
                for s0, s1 in ((a, a + edge), (b - edge, b)) if back else ():
                    self.beam("concrete", s0, s1, o0, o1, low, top, step=99)
            y = float(top(m)) if box else float(self.deck(m)) - self.plan["deck"]["beams"][2]
            while p.get("ties") and y > low + 1:
                self.beam("concrete", m - (b - a) / 4, m + (b - a) / 4, -inner, inner, y - 0.5, y, ends=True, faces="tb")
                y -= p["ties"]
            if q := p.get("plinth"): self.post("concrete", *q["s"], -q["out"], q["out"], self.bottom(*q["s"], -q["out"], q["out"]), q["top"])

    def towers(self):
        for t in self.plan.get("towers", []):
            a, b = t["s"]
            reach = max(o for _, o in t["steps"])
            low = self.bottom(a - 0.4, b + 0.4, -reach, reach)
            top = float(self.deck((a + b) / 2)) + t["over"]
            for side in (-1, 1):
                marks = [top] + [y for y, _ in t["steps"][1:]] + [low]
                for k, ((_, out), h, l) in enumerate(zip(t["steps"], marks, marks[1:])):
                    more = 0.12 * k
                    o0, o1 = sorted((side * (t["in"] - 0.1 * k), side * out))
                    self.post("concrete", a - more, b + more, o0, o1, l, h)
                    # Two shallow ribs up its broad faces.
                    if k == 0:
                        for end, way in ((a, -1), (b, 1)):
                            s0, s1 = sorted((end, end + way * 0.18))
                            for m in (0.22, 0.78):
                                c = o0 + (o1 - o0) * m
                                self.post("concrete", s0, s1, c - 0.3, c + 0.3, l, top - t["over"] - 0.9)
                o0, o1 = sorted((side * (self.plan["rail"]["in"] - 0.1), side * (t["steps"][0][1] + 0.1)))
                self.post("concrete", a - 0.1, b + 0.1, o0, o1, top - 0.25, top + 0.05)
            # The wall between, set back, with an opening under the road.
            m, w = (a + b) / 2, t["wall"]
            self.beam("concrete", m - w, m + w, -t["in"] - 0.1, t["in"] + 0.1, low, float(self.deck(m)) - self.hangs(m) - 3.2, faces="t")
            self.beam("concrete", m - w, m + w, -t["in"] - 0.1, t["in"] + 0.1, float(self.deck(m)) - self.hangs(m) - 0.9, float(self.deck(m)) - 0.4, faces="b")

    def abutments(self):
        edge = self.plan["deck"]["edge"]
        for a, b in self.plan.get("abutments", []):
            low = self.bottom(a, b, -edge, edge)
            self.beam("masonry", a, b, -edge - 0.05, edge + 0.05, low, lambda s: self.deck(s) - 0.75)
            self.beam("concrete", a, b, -edge - 0.25, edge + 0.25, lambda s: self.deck(s) - 0.8, lambda s: self.deck(s) - 0.35)

    def make(self):
        for r in self.arches: self.arch(r)
        for part in (self.slab, self.rail, self.bents, self.piers, self.towers, self.abutments): part()
        return self

    def walls(self):
        """The railings, as lines that stop feet and wheels: x, z, x, z, top, foot. Whoever walks far enough below the foot is not stopped."""
        out, r, (a, b) = [], self.plan["rail"], self.plan["ends"]
        s = np.linspace(a, b, max(2, math.ceil((b - a) / 4)))
        for side in (-1, 1):
            p, y = self.spot(s, side * r["in"]), self.deck(s) + r["high"]
            for i in range(len(s) - 1): out.append([*p[i].round(3).tolist(), *p[i + 1].round(3).tolist(), round(float(y[i]), 2), round(float(y[i]) - r["high"], 2)])
        return out


def grids(town):
    """The heights of a built town: of its streets, and of the ground."""
    made = json.loads((town / "town.json").read_text())
    land, street = made["land"], made["slope"]
    y, _ = unpack(land, (town / land["file"]).read_bytes())
    i, j = (round((street[k] - land[k]) / land["cell"]) for k in ("x", "z"))
    high = y[j:j + street["rows"], i:i + street["columns"]].copy()
    high.ravel()[street["points"]] = street["y"]
    return Slope({**street, "y": high}), Slope({**land, "y": y})


def made_here(out):
    """The files of an earlier bridge in that folder. Its own bridge.json names them."""
    try: book = json.loads((out / "bridge.json").read_text())
    except (OSError, ValueError): return []
    # Those of the first days do not say who made them.
    if not isinstance(book, dict) or book.get("made", MADE) != MADE or not {"way", "pieces", "walls"} <= set(book): return []
    return [p for name in ("bridge.json", *(n for n in book["pieces"] if re.fullmatch(r"piece_\d+\.glb\.bin", str(n)))) if (p := out / name).is_file()]


def build(plan, folder, town, out, kind=None):
    folder, town, out = Path(folder), Path(town), Path(out)
    changes = folder / "changes.json"
    streets = Map(folder / "map.osm", json.loads(changes.read_text()) if changes.exists() else None)
    streets.place(json.loads((folder / "map.json").read_text())["box"])
    made = (kind or Bridge)(plan, LineString(streets.line(plan["way"])), *grids(town)).make()
    out.parent.mkdir(parents=True, exist_ok=True)
    # Beside its place until it is whole. Nothing goes but what an earlier bridge there says is its own.
    target, out = out, Path(tempfile.mkdtemp(prefix="bridge", dir=out.parent))
    names, total = [], 0
    for k in sorted({k for _, k in made.faces}):
        pieces = []
        for finish in sorted({f for f, j in made.faces if j == k}):
            rows = made.faces[(finish, k)]
            at = np.cumsum([0] + [len(r[0]) for r in rows])
            pieces.append(Part((finish, *(np.concatenate([r[c] for r in rows]) for c in range(3)), np.concatenate([r[3] + n for r, n in zip(rows, at)]))))
            total += len(pieces[-1][3])
        names.append(f"piece_{k + 100}.glb.bin")
        save(out / names[-1], f"piece_{k + 100}", pieces)
    (out / "bridge.json").write_text(json.dumps(dict(version=1, made=MADE, way=plan["way"], pieces=names, triangles=total, walls=made.walls()), separators=(",", ":")) + "\n")
    target.mkdir(exist_ok=True)
    old = made_here(target)
    if any((target / new.name).exists() and target / new.name not in old for new in out.iterdir()): raise SystemExit(f"{target} holds other files with the names of a bridge. The new one is in {out}")
    replace(old, out, target)
    out.rmdir()
    return total


if __name__ == "__main__":
    if len(sys.argv) != 5: raise SystemExit(__doc__)
    print(sys.argv[4], build(json.loads(Path(sys.argv[1]).read_text()), *sys.argv[2:]), "triangles")
