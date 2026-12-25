"""Fronts for houses that were measured: python3 -m tools.houses.dress houses.json styles.json OUT

houses.json comes from `massing.py`: every house as boxes with their own height and roof. styles.json says what stands along a wall, as for
`tools/fronts` (its README has the words), and OUT is read by `addons/anka_world/fronts` together with the styles.json that is written there. What this adds to `tools/fronts.bake`, which knows one height for a house:

- A wall is only where nothing of its own house stands before it, and begins over the roof that does. So a window is never cut by the roof of the garage.
- Roles of a wall: `street` is what looks at the street and stands nearest to it, `front` looks there from further back or higher up, `back` looks
  away from it, `side` to a neighbour at some distance, `party` at one within `near` metres (1.6). A missing role takes `side`, then `front`.
- `under`: what stands below the ground floor, on piles over a beach or a slope: {"kind", "deep": metres, "roles": [...]}
- `foot`: how far every other wall goes on below the ground, 0.6. Give it more where the ground falls away beside the houses
- `low`: no storey is lower than this. Without it a wall of a storey and a half becomes two that nobody can stand in
- `most`: {"door": 1}: how many of a kind one house has. The widest part at the street comes first
- `room`: {"door": [0.8, 1.95, "low door"]}: the least width and height of an opening, and what stands there where it has less. Without a third
  word, behind a wall or a hedge that was measured, or where that does not fit either, the wall stays blind
- `edges`: {"wall": {"kinds": [...], "palettes": [...]}, "hedge": {...}} for what the survey found between the houses along the street. `share` of its height is
  drawn, for a hedge whose leaves somebody else plants around it
- `yard`: {"palette", "slot", "high", "most", "beyond"}: a slab from the street walls to the pavement, where massing.py was told what is `clear`, and so many
  metres further, for a pavement with gaps
- `lamps`: kinds with a light over them. They are listed in doors.json as `architecture/entry_lights.gd` wants them

A part with `round` is a cylinder as broad as its box, with a flat roof or a `cone`, for which `kinds` need one with that body.

    "roofs": {"roof": [{"warm": [1.7, 99], "skin": "tile"}, {"skin": "shingle"}], "deck": [{"skin": "felt"}]}
                                                                                              the skin over the colour that tones.py read, by red over blue
    "choose": [{"style": {"low": 1, "boards": 2}, "high": [0, 4.5], "pitched": true, "warm": [1.7, 99], "area": [0, 300], "round": false, "use": ["shed"], "id": [...]}, ...]    the first that fits, by dice
    "named": {"ID": {"style": "boards", "palette": "grey"}}                                    what somebody has seen goes before all rules

A house of `scattered.py` stands on ground of its own: `base` is the height of its floor, `deep` how far its lowest wall goes down below that, and `soil` of a part how high the ground
stands before each of its walls: a window is never below the grass.

Needs numpy, shapely and mapbox_earcut.
"""
import json
import math
import random
import sys
import zlib
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

from tools.fronts.bake import Bake, save, taken
from tools.houses.massing import basis, corners, top_at, within

TILE = 64.0
SLOTS = {"wall": 0, "accent": 1, "trim": 2, "base": 5, "roof": 6, "deck": 12}
SLIVER = 0.3        # metres. Less of a wall than this stays blind
SOIL = 1.0       # metres of soil before a wall: up to the sill of an ordinary window it hides nothing
STAIR = 0.3         # metres of soil before a wall that a door still opens over
TUCK = 0.03         # metres. So far a wall goes on down into the roof before it, or light would show in the seam


def hexed(linear):
    """A linear colour as styles write one."""
    return "#%02x%02x%02x" % tuple(round(255 * min(max(12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055, 0), 1)) for v in linear)


def exposed(parts, k):
    """What of the walls of part k can be seen: [(side, from, to, low, above)]. `side` 0 is +z, 1 +x, 2 -z, 3 -x, and from and to run left to right as seen
    from outside, in metres along x or z. `above` is the height over which nothing of the same house stands before it, and `low` where that begins: a sloping
    roof before a wall hides more of it at one end than at the other. A house with a round part asks `clear`."""
    x0, z0, x1, z1 = parts[k]["box"]
    out = []
    for side in range(4):
        low, high = (x0, x1) if side % 2 == 0 else (z0, z1)
        line = (z1, x1, z0, x0)[side]
        step = 0.1 if side < 2 else -0.1
        others = [q for i, q in enumerate(parts) if i != k]
        cuts = {low, high}
        for q in others:
            b = q["box"]
            across = (b[1], b[3]) if side % 2 == 0 else (b[0], b[2])
            if across[0] < line + step < across[1]:
                cuts |= {min(max(v, low), high) for v in ((b[0], b[2]) if side % 2 == 0 else (b[1], b[3]))}
        cuts = sorted(cuts)
        run = []
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 0.02: continue
            mid = (a + b) / 2
            tops = [0.0, 0.0, 0.0]
            for q in others:
                for i, t in enumerate((a, mid, b)):
                    # What stands there is asked a step in front of the wall, and how high it is right at the wall: a roof may climb away from it.
                    x, z = (mid, line + step) if side % 2 == 0 else (line + step, mid)
                    if within(q, x, z): tops[i] = max(tops[i], float(top_at(q, *((t, line) if side % 2 == 0 else (line, t)))))
            low, above = min(tops), max(tops)
            if run and abs(run[-1][3] - above) < 0.15 and (low == 0) == (run[-1][2] == 0): run[-1] = [run[-1][0], b, min(run[-1][2], low), max(run[-1][3], above)]
            else: run.append([a, b, low, above])
        for a, b, low, above in run:
            if low > parts[k]["eave"] - 0.1: continue
            # Left to right as seen from outside: the far side and the left one run backwards.
            out.append((side, *((a, b) if side in (0, 3) else (b, a)), low, min(above, parts[k]["eave"])))
    return out


def wall_ends(part, side, a, b):
    x0, z0, x1, z1 = part["box"]
    if side == 0: return (a, z1), (b, z1)
    if side == 1: return (x1, a), (x1, b)
    if side == 2: return (a, z0), (b, z0)
    return (x0, a), (x0, b)


def footprint(part):
    """The outline of a part in the frame of its house, as its walls are built, the corners of a round one on its circle."""
    x0, z0, x1, z1 = part["box"]
    if not part.get("round"): return np.array([[x0, z0], [x1, z0], [x1, z1], [x0, z1]])
    r, t = (x1 - x0) / 2, np.arange(sides((x1 - x0) / 2)) * math.tau / sides((x1 - x0) / 2)
    return np.c_[(x0 + x1) / 2 + r * np.cos(t), (z0 + z1) / 2 + r * np.sin(t)]


def clear(parts, k):
    """What `exposed` says, for a house that has a round part: (side, from, to, low, above), with places for from and to. Every wall is cut where the outline of another part crosses it, so that what is drawn as it
    is built closes as it is built."""
    ring, tight = footprint(parts[k]), 1e-5
    others = [(q, footprint(q), i < k) for i, q in enumerate(parts) if i != k]
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        # Left to right as seen from outside.
        a, b = b, a
        long = float(np.hypot(*(b - a)))
        if long < 0.02: continue
        along = (b - a) / long
        out = np.array([-along[1], along[0]])
        side = (0 if out[1] > 0 else 2) if abs(out[1]) >= abs(out[0]) - 1e-9 else 1 if out[0] > 0 else 3
        cuts, stands = {0.0, long}, []
        for q, shape, before in others:
            # Two boxes stand a step apart at most and are one house. What touches a circle does so at one point. The outline is convex: a line goes in once and out once.
            step = tight if q.get("round") or parts[k].get("round") else 0.1
            # Where the walls of two parts are one, the first has it.
            for start in (a + out * step, a - out * tight)[: 1 + before]:
                from_, to = 0.0, long
                for c, d in zip(shape, np.roll(shape, -1, 0)):
                    e = d - c
                    gap, slope = e[0] * (start - c)[1] - e[1] * (start - c)[0], e[0] * along[1] - e[1] * along[0]
                    if abs(slope) < 1e-12:
                        if gap <= 0: to = -1.0
                    elif slope > 0: from_ = max(from_, -gap / slope)
                    else: to = min(to, -gap / slope)
                if to - from_ < 1e-3: continue
                stands.append((q, from_, to))
                cuts |= {from_, to}
        cuts, run = sorted(cuts), []
        for u, v in zip(cuts, cuts[1:]):
            if v - u < 1e-6: continue
            here = [q for q, from_, to in stands if from_ <= (u + v) / 2 <= to]
            tops = [max([float(top_at(q, *(a + along * t))) for q in here], default=0.0) for t in (u, (u + v) / 2, v)]
            low, above = min(tops), max(tops)
            if run and abs(run[-1][3] - above) < 0.15 and (low == 0) == (run[-1][2] == 0): run[-1] = [run[-1][0], v, min(run[-1][2], low), max(run[-1][3], above)]
            else: run.append([u, v, low, above])
        for u, v, low, above in run:
            if low > parts[k]["eave"] - 0.1: continue
            yield side, tuple(a + along * u), tuple(a + along * v), low, min(above, parts[k]["eave"])


def sides(r):
    """A multiple of four, so that one of them looks straight at the street."""
    return max(2, min(6, round(math.tau * r / 6))) * 4


class Walls(Bake):
    """A Bake that knows what a house has already: `most` of a style, as {"door": 1, "garage": 2}, and how high the storey is. What is left over
    of a wall gets none, and neither does a storey too low for it."""
    most, spent, high, inside, edges, base, soil, blank = {}, {}, 99.0, False, None, 0.0, 0.0, "blind"

    def strip(self, section, name, palette, at, y, along, width, height, floors, seed, deep=0.0):
        # Nobody has a door behind a hedge. The hedge was seen, the door was not.
        if y < 0.5 + self.base and name in self.styles.get("room", {}) and self.edges is not None:
            along, middle = np.asarray(along), np.asarray(at) + np.asarray(along) * width / 2
            out, half = np.array([-along[1], along[0]]), along * max(width / 2 - 0.4, 0.2)
            if len(self.edges.query(Polygon([middle - half + out * 0.1, middle + half + out * 0.1, middle + half + out * 3, middle - half + out * 3]), "intersects")): name = self.blank
        super().strip(section, name, palette, at, y, along, width, height, floors, seed, deep)

    def fitting(self, name, wide):
        """`name`, or the kind named for a lower storey, or None where somebody would have to stoop."""
        for _ in range(3):
            least = self.styles.get("room", {}).get(name)
            if not least: return name
            kind = self.styles["kinds"][name]
            if wide - kind.get("left", 0) - kind.get("right", 0) >= least[0] - 1e-6 and self.high - kind.get("head", 0) - kind.get("sill", 0) >= least[1] - 1e-6: return name
            if len(least) < 3: return None
            name = least[2]
        return None

    def layout(self, row, length, dice):
        # A short wall asks once more with another row: only the whole wall is counted.
        if self.inside: return super().layout(row, length, dice)
        out, plain = [], row.get("plain", "wall")
        self.inside = True
        cells = super().layout(row, length, dice)
        self.inside = False
        # Nothing opens into a bank: `soil` is how high it lies over the foot of this storey.
        shut = lambda name: self.styles["kinds"][name].get("sill", 0) < self.soil - STAIR
        if shut(plain): plain = self.blank
        for name, wide in cells:
            # A low door is the door of its house as well: it is counted under the name that was asked for.
            asked, name = name, self.fitting(name, wide) or plain
            if shut(name): name = plain
            if name != plain and asked in self.most:
                self.spent[asked] = self.spent.get(asked, 0) + 1
                if self.spent[asked] > self.most[asked]: name = plain
            # One blind piece after the other is one wall.
            if out and name == plain == out[-1][0]: out[-1] = (name, out[-1][1] + wide)
            else: out.append((name, wide))
        return out


class Dress:
    def __init__(self, styles):
        self.styles, self.work = styles, Walls(styles, styles["kinds"])
        self.hips = {k: v["inset"] for k, v in styles["kinds"].items() if v.get("body") == "hip"}
        self.doors = []
        self.cone = next((k for k, v in styles["kinds"].items() if v.get("body") == "cone"), None)
        self.lean = next((k for k, v in styles["kinds"].items() if v.get("body") == "lean"), None)

    def painted(self, name, one):
        """The palette `name` with this house's own roof and deck, where a photograph has told them (tones.py)."""
        said = {}
        for slot, seen in (("roof", one.get("roof")), ("deck", one.get("deck"))):
            rule = self.styles.get("roofs", {}).get(slot)
            if not seen or not rule: continue
            warm = seen[0] / max(seen[2], 1e-3)
            said[slot] = [hexed(seen), next((r["skin"] for r in rule if r.get("warm", [0, 99])[0] <= warm < r.get("warm", [0, 99])[1]), rule[-1]["skin"])]
        if not said: return name
        full = "%s %s" % (name, " ".join(v for pair in said.values() for v in pair))
        if full not in self.work.palettes:
            self.styles["palettes"][full] = {"like": name, **said}
            self.work.palettes[full] = len(self.work.palettes)
        return full

    def choose(self, one, dice):
        named = self.styles.get("named", {}).get(str(one["id"]))
        if named and "style" in named: return dict(named)
        seen = one.get("roof") or one.get("deck")
        warm = seen[0] / max(seen[2], 1e-3) if seen else None
        area = lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1])
        whole = sum(map(area, one["parts"]))
        high = sum(area(p) * (p["eave"] + p["rise"] / 2) for p in one["parts"]) / whole
        pitched = sum(area(p) for p in one["parts"] if p["roof"] != "flat") > 0.5 * whole
        for rule in self.styles.get("choose", []):
            if "id" in rule and one["id"] not in rule["id"]: continue
            if "use" in rule and one.get("use") not in rule["use"]: continue
            if "round" in rule and rule["round"] != all(p.get("round", False) for p in one["parts"]): continue
            if "high" in rule and not rule["high"][0] <= high < rule["high"][1]: continue
            if "pitched" in rule and rule["pitched"] != pitched: continue
            if "warm" in rule and (warm is None or not rule["warm"][0] <= warm < rule["warm"][1]): continue
            if "area" in rule and not rule["area"][0] <= whole < rule["area"][1]: continue
            return {**(named or {}), "style": dice.choices(list(rule["style"]), list(rule["style"].values()))[0]}
        return {**(named or {}), "style": self.styles["usual"]}

    def house(self, one, tree, shapes, own):
        work, dice = self.work, random.Random(f"{one['id']} {one['at']}")
        choice = self.choose(one, dice)
        style = taken(self.styles["styles"], choice["style"])
        palette = self.painted(choice.get("palette") or dice.choice(style["palettes"]), one)
        parts, turn, at = one["parts"], basis(one["yaw"]), np.array(one["at"])
        # Where a town goes on in the next one, each draws the sections in its own ground. So a house has to lie in the section that the town has it in, by the middle of its outline.
        section = "h_%d_%d" % tuple(math.floor(v / TILE) for v in one.get("home", one["at"]))
        place = lambda x, z: np.array([x, z]) @ turn + at
        line = max(p["box"][3] for p in parts)
        base, foot = one.get("base", 0.0), max(style.get("foot", 0.6), one.get("deep", 0.0) + 0.3)
        work.base = base
        storey, parapet = style["storey"], style.get("parapet", 0.0)
        ground, upper = style["zones"][0], style["zones"][-1]
        work.blank = style.get("plain", "blind")
        work.most, work.spent = style.get("most", {}), {}
        # What a house has only once goes where there is most room for it.
        for k, part in sorted(enumerate(parts), key=lambda p: (round(line - p[1]["box"][3], 0) > 1, p[1]["box"][0] - p[1]["box"][2])):
            eave, flat = part["eave"], part["roof"] == "flat"
            many = max(1, min(round(eave / storey), int(eave / style.get("low", 0.1))))
            # A garage under a high roof keeps a door of its own size, with blind wall over it.
            each = min(eave / many, storey * 1.08)
            walls = clear(parts, k) if any(q.get("round") for q in parts) else ((side, *wall_ends(part, side, a, b), low, above) for side, a, b, low, above in exposed(parts, k))
            for side, a, b, low, above in walls:
                p, q = place(*a), place(*b)
                if np.hypot(*(q - p)) < 0.02: continue
                low = max(low - TUCK, 0.0)
                soil = part.get("soil", (0, 0, 0, 0))[side]
                buried = above == 0 and soil > SOIL
                if soil > SOIL: above = min(max(above, soil), eave)
                deep = line - part["box"][3]
                role = "side"
                if side == 0: role = "street" if deep < style.get("reach", 1.5) and (above == 0 or buried) else "front"
                elif side == 2: role = "back"
                out = np.array([-(q - p)[1], (q - p)[0]]) / np.hypot(*(q - p))
                near = style.get("near", 1.6)
                strip = Polygon([p + out * 0.05, q + out * 0.05, q + out * near, p + out * near])
                # A few centimetres of a neighbour do not make a party wall.
                if any(i not in own and shapes[i].intersection(strip).area > 0.3 * strip.area for i in tree.query(strip)): role = "party"
                wide = float(np.hypot(*(q - p)))
                # Storeys that stand whole over what lies before the wall. The rest of it is blind.
                first = 0 if above == 0 else math.ceil((above + 0.12) / each - 1e-6)
                blind = min(first * each, eave) - low
                zones = []
                plain = {"front": style.get("plain", "blind")}
                if blind > 0.02: zones.append((low, blind, 1, plain, None))
                for n in range(first, many):
                    zone = ground if n == 0 else upper
                    zones.append((n * each, each, 1, zone["rows"] if wide > SLIVER else plain, zone.get("palette")))
                rest = eave - many * each
                if rest > 0.02 and first <= many: zones.append((eave - rest, rest, 1, plain, None))
                crown = parapet if flat else 0.0
                if crown: zones.append((eave, crown, 1, style.get("crown", plain), None))
                under = style.get("under")
                if above == 0 or buried:
                    if under and role in under.get("roles", ["back", "side", "party", "front"]):
                        deeper = max(under["deep"], one.get("deep", 0.0) + 0.3)
                        zones.append((-deeper, deeper, 1, {"front": under["kind"]}, under.get("palette")))
                    else: zones.append((-foot, foot, 1, plain, None))
                for z in zones:
                    # What stands below the floor, such as piles, is no storey that anybody would enter.
                    work.high, work.soil = z[1], soil - z[0] if z[0] >= 0 else 0.0
                    z = (z[0] + base, *z[1:])
                    # What has no row for the street looks at it as any front does.
                    work.wall(section, palette, p, q, [z], "front" if role == "street" and "street" not in z[3] and "front" in z[3] else role, dice)
                if role == "street" and not part.get("round"): self.yard(section, part, a[0], b[0], place)
                work.boxes.append((*q, *p, base + eave + crown, base + low))
            self.roof(section, part, place, palette, style, base)
        return choice["style"]

    def yard(self, section, part, a, b, place):
        """The slab in front of a street wall, out to where the pavement ends: `yard` in the styles is {"palette", "slot", "high", "most"}."""
        said, free = self.styles.get("yard"), part.get("yard")
        if not said or not free or max(free) + said.get("beyond", 0.1) < 0.1 or max(free) > said.get("most", 12): return
        x0, _, x1, z = part["box"]
        far = lambda x: z + free[0] + (free[1] - free[0]) * (x - x0) / (x1 - x0) + said.get("beyond", 0.1)
        self.work.flat(section, [np.array([place(a, z), place(b, z), place(b, far(b)), place(a, far(a))])], self.work.base + said.get("high", 0.05), said["palette"], SLOTS[said.get("slot", "base")])

    def roof(self, section, part, place, palette, style, base=0.0):
        x0, z0, x1, z1 = part["box"]
        ring = np.array([place(*c) for c in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])
        if part.get("round"): ring = np.array([place(*c) for c in footprint(part)])
        if part["roof"] == "cone" and self.cone:
            over = style.get("over", 0.3)
            slope = part["rise"] / ((x1 - x0) / 2)
            start, along, long, deep = self.frame(x0 - over, z0 - over, x1 + over, z1 + over, 0)
            self.body(section, self.cone, palette, place, start, along, (long, part["rise"] + slope * over, deep), base + part["eave"] - slope * over + 0.05)
            return
        if part["roof"] in ("flat", "cone"):
            self.work.flat(section, [ring], base + part["eave"], palette, style.get("deck", 12))
            return
        over, w, d = style.get("over", 0.3), x1 - x0, z1 - z0
        way, rise = part["way"], part["rise"]
        if part["roof"] == "shed":
            # It rises towards `way`, and the body rises away from its own front.
            quarter = {3: 0, 0: 1, 1: 2, 2: 3}[way]
            start, along, long, deep = self.frame(x0, z0, x1, z1, quarter)
            self.body(section, self.lean, palette, place, start, along, (long, rise, deep), base + part["eave"])
            return
        # The ridge lies along the body's x. The roof goes on over the walls at its own slope.
        if part["roof"] == "hip": way = 0 if w >= d else 1
        start, along, long, deep = self.frame(x0 - over, z0 - over, x1 + over, z1 + over, 0 if way == 0 else 1)
        slope = rise / ((d if way == 0 else w) / 2)
        inset = min(0.5, deep / 2 / long) if part["roof"] == "hip" else 0.0
        name = min(self.hips, key=lambda k: abs(self.hips[k] - inset))
        self.body(section, name, palette, place, start, along, (long, rise + slope * over, deep), base + part["eave"] - slope * over + 0.05)

    @staticmethod
    def frame(x0, z0, x1, z1, quarter):
        """A rectangle seen from its side `quarter` (0: +z, 1: -x, 2: -z, 3: +x): the far left corner, the way along and both lengths."""
        w, d = x1 - x0, z1 - z0
        return {0: ((x0, z0), (1, 0), w, d), 1: ((x1, z0), (0, 1), d, w), 2: ((x1, z1), (-1, 0), w, d), 3: ((x0, z1), (0, -1), d, w)}[quarter]

    def body(self, section, name, palette, place, start, along, size, y):
        a, b = place(*start), place(start[0] + along[0], start[1] + along[1])
        self.work.block(section, name, palette, a, y, b - a, size, 0.5)

    def edge(self, one, k):
        """A wall, a gate or a hedge between two houses."""
        said = self.styles.get("edges", {}).get("hedge" if one["green"] else "wall")
        if not said: return
        dice = random.Random(f"{k} {one['from']}")
        a, b = np.array(one["from"]), np.array(one["to"])
        long = float(np.hypot(*(b - a)))
        if long < 0.05: return
        along, thick = (b - a) / long, said.get("thick", 0.2)
        section = "h_%d_%d" % tuple(math.floor(v / TILE) for v in (a + b) / 2)
        out = np.array([-along[1], along[0]])
        self.work.block(section, dice.choice(said["kinds"]), dice.choice(said["palettes"]), a - out * thick / 2, -0.2, along, (long, one["high"] * said.get("share", 1.0) + 0.2, thick), round(dice.random(), 4))


def dress(said, styles, out, source=b""):
    styles = {**styles, "palettes": dict(styles["palettes"])}
    made = Dress(styles)
    shapes, owner = [], []
    for i, one in enumerate(said["houses"]):
        for part in one["parts"]: shapes.append(Polygon(footprint(part) @ basis(one["yaw"]) + one["at"] if part.get("round") else corners(one, part))), owner.append(i)
    tree, count = STRtree(shapes), {}
    made.work.edges = STRtree([LineString([one["from"], one["to"]]).buffer(0.4) for one in said.get("edges", []) if one["from"] != one["to"]])
    for i, one in enumerate(said["houses"]):
        own = {k for k, o in enumerate(owner) if o == i}
        name = made.house(one, tree, shapes, own)
        count[name] = count.get(name, 0) + 1
    for k, one in enumerate(said.get("edges", [])): made.edge(one, k)
    did = save(made.work, styles, out, count, dict(houses=zlib.crc32(source), buildings=len(said["houses"])))
    # The doors of the street, for what lights them: architecture/entry_lights.gd reads these as they are.
    names, lit = list(styles["kinds"]), styles.get("lamps", [])
    doors = []
    for r in (r for rows in made.work.strips.values() for r in rows):
        kind = styles["kinds"][names[int(r[12])]]
        if names[int(r[12])] not in lit: continue
        head = r[17] - kind.get("head", 0.0)
        doors.append({"at": [round(r[3] + r[0] * r[16] / 2, 3), round(r[7], 3), round(r[11] + r[8] * r[16] / 2, 3)], "yaw": round(math.atan2(-r[8], r[0]), 5), "width": round(r[16] - kind.get("left", 0) - kind.get("right", 0), 3), "height": round(head, 3), "recess": 0.0, "seed": r[19]})
    (Path(out) / "doors.json").write_text(json.dumps(doors, separators=(",", ":")) + "\n")
    # With the palettes that were made on the way: fronts.gd wants the very styles that the records were made with.
    (Path(out) / "styles.json").write_text(json.dumps(styles, ensure_ascii=False, separators=(",", ":")) + "\n")
    return did


if __name__ == "__main__":
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    raw = Path(sys.argv[1]).read_bytes()
    print(json.dumps(dress(json.loads(raw), json.loads(Path(sys.argv[2]).read_text()), sys.argv[3], raw), ensure_ascii=False))
