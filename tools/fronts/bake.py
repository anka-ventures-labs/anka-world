"""Fronts for every house of a town: python3 -m tools.fronts.bake TOWN STYLES.json CHOICE.json OUT

TOWN is what tools/streets/build.py wrote. STYLES.json says what each style is made of, CHOICE.json which building
has which style. OUT gets records.bin, roofs.bin and index.json for addons/anka_world/fronts. README.md explains both.

A wall is cut into upright strips. A strip is one kind of cell (a window, a balcony, a shop) repeated up a number of
storeys. Near the eye each cell is geometry, far away the whole strip is one quad, and both come from the same record.
"""
import json
import math
import random
import sys
import zlib
from pathlib import Path

import mapbox_earcut
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

VERSION = 1
FIELDS = 20                 # what a MultiMesh with colours and custom data takes: 12 for the place, 4 and 4
TILE = 6                    # sections along each side of what is drawn far away in one go


def outlines(town):
    """[(row of buildings.json, [outer ring, holes...])] from the walls that the town keeps for feet."""
    town = Path(town)
    plan, rows = json.loads((town / "town.json").read_text()), json.loads((town / "buildings.json").read_text())
    walls = np.fromfile(town / "walls.bin", "<f4").reshape(-1, 5)
    rings = []
    for section in plan["sections"]:
        first, count = section["walls"]
        part, start = walls[first:first + count], 0
        for k in range(count):
            # Stored from b to a. A ring ends where it began.
            if np.abs(part[k, :2] - part[start, 2:4]).max() < 1e-3:
                rings.append(dict(section=section["id"], ring=part[start:k + 1, 2:4].astype(float), top=float(part[start, 4])))
                start = k + 1
        if start != count: raise SystemExit(f"{section['id']} has a wall that does not close")
    for r in rings:
        x, z = r["ring"].T
        r["area"] = float(np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1))) / 2
        r["shape"] = Polygon(r["ring"])
    # Outer rings run one way and holes the other. A hole belongs to the ring around it.
    sign = math.copysign(1, sum(math.copysign(1, r["area"]) for r in rings))
    outer, holes = [r for r in rings if r["area"] * sign > 0], [r for r in rings if r["area"] * sign <= 0]
    tree = STRtree([r["shape"] for r in outer])
    for r in outer: r["holes"] = []
    for h in holes:
        inside = [k for k in tree.query(h["shape"], "intersects") if outer[k]["shape"].buffer(0.05).covers(h["shape"])]
        if inside: outer[min(inside, key=lambda k: outer[k]["shape"].area)]["holes"].append(h["ring"])
    # A building of several parts has its middle between them, so the nearest part of the right height is taken.
    found, middles = [], STRtree([Point(b["middle"]) for b in rows])
    points = [Point(b["middle"]) for b in rows]
    for r in outer:
        near = [k for k in middles.query(r["shape"].buffer(0.5), "intersects") if abs(rows[k]["top"] - r["top"]) < 0.02]
        if not near: near = [k for k in middles.query(r["shape"].buffer(60), "intersects") if abs(rows[k]["top"] - r["top"]) < 0.02]
        if not near: raise SystemExit("walls.bin and buildings.json are not of the same town")
        row = rows[min(near, key=lambda k: (r["shape"].distance(points[k]), points[k].distance(r["shape"].centroid)))]
        found.append((row, r))
    return plan, found


def tidy(ring, least=0.25):
    """Without corners on a straight line or steps too small to hold a strip."""
    points = [p for k, p in enumerate(ring) if np.hypot(*(p - ring[k - 1])) > least] if len(ring) > 4 else list(ring)
    for _ in range(3):
        kept = []
        for k, p in enumerate(points):
            a, b = p - points[k - 1], points[(k + 1) % len(points)] - p
            turn = abs(a[0] * b[1] - a[1] * b[0]) / max(np.hypot(*a) * np.hypot(*b), 1e-9)
            if turn > 0.035 or a @ b < 0: kept.append(p)
        if len(kept) < 3 or len(kept) == len(points): break
        points = kept
    return np.array(points) if len(points) >= 3 else np.array(ring)


def taken(all_, name):
    """A style with what it takes over from another."""
    own = all_[name]
    return {**taken(all_, own["like"]), **own} if "like" in own else dict(own)


def stacked(row, r, parts):
    """A building whose map knows its parts: each stands on the highest that lies under all of it."""
    made, turn = [], math.copysign(1, r["area"])
    for part in sorted(parts, key=lambda p: (p["high"], -Polygon(p["ring"]).area)):
        ring = np.array(part["ring"], float)
        x, z = ring.T
        if (np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1))) * turn < 0: ring = ring[::-1]
        made.append(dict(section=r["section"], ring=ring, holes=[], shape=Polygon(ring), area=turn, top=row["foot"] + 0.3 + part["high"], style=part.get("style")))
    for k, part in enumerate(made):
        under = [p["top"] for p in made[:k] if p["top"] < part["top"] - 0.5 and p["shape"].buffer(0.3).covers(part["shape"])]
        yield dict(row, foot=max(under) - 0.3 if under else row["foot"], fronts=row["fronts"] if not under else [], raised=bool(under)), part


class Bake:
    def __init__(self, styles, kinds):
        self.styles, self.kinds, self.at = styles, {k: i for i, k in enumerate(kinds)}, {}
        self.least = {k: sum(v.get(m, 0.0) for m in ("left", "right", "door_left", "door_right")) + 0.45 if v.get("back") != "blind" else 0.0 for k, v in kinds.items()}
        self.tall = {k: sum(v.get(m, 0.0) for m in ("sill", "head", "arch", "door_sill", "door_head")) + 0.6 if v.get("back") != "blind" else 0.0 for k, v in kinds.items()}
        self.rows = styles["palettes"]
        self.palettes = {k: i for i, k in enumerate(self.rows)}
        self.strips, self.blocks, self.flats, self.used = {}, {}, {}, set()
        # Each wall of each body as it is built: x, z, x, z, top, foot, with the house to the left as in walls.bin. Far off the sun sees no more of it.
        self.boxes = []

    def kind(self, name):
        if name not in self.kinds: raise SystemExit(f"No kind {name}")
        self.used.add(name)
        return self.kinds[name]

    def strip(self, section, name, palette, at, y, along, width, height, floors, seed, deep=0.0):
        """`at` is the lower left corner as seen from outside."""
        out = (-along[1], along[0])
        self.strips.setdefault(section, []).append((along[0], 0, out[0], at[0], 0, 1, 0, y, along[1], 0, out[1], at[1], self.kind(name), self.palettes[palette], floors, 0, width, height, deep, seed))

    def block(self, section, name, palette, at, y, along, size, seed):
        """A body on a rectangle: `at` is the corner from which it runs `size[0]` along and `size[2]` out."""
        out = (-along[1], along[0])
        self.blocks.setdefault(section, []).append((along[0], 0, out[0], at[0], 0, 1, 0, y, along[1], 0, out[1], at[1], self.kind(name), self.palettes[palette], 1, 0, *size, seed))

    def screen(self, section, said):
        """A sheet of cells before a wall whose top slopes: from, to (left to right as seen), low, high [left, right], out, step, kind, palette."""
        a, b = np.array(said["from"], float), np.array(said["to"], float)
        length = float(np.hypot(*(b - a)))
        along = (b - a) / length
        out, count = np.array([-along[1], along[0]]) * said.get("out", 0.5), max(1, round(length / said.get("step", 1.5)))
        for k in range(count):
            t = (k + 0.5) / count
            high = said["high"][0] * (1 - t) + said["high"][1] * t - said["low"]
            if high > 0.3: self.strip(section, said["kind"], said["palette"], a + along * length * k / count + out, said["low"], along, length / count, high, 1, round(k * 0.618 % 1, 4))

    def flat(self, section, rings, y, palette, slot):
        flat = np.concatenate(rings)
        index = np.asarray(mapbox_earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)), int).reshape(-1, 3)
        if not len(index): return
        a, b, c = (flat[index[:, k]] for k in range(3))
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        # The engine shows the side from which three corners run clockwise.
        index = np.where((area < 0)[:, None], index[:, ::-1], index)
        p = flat[index].reshape(-1, 2)
        self.flats.setdefault(section, []).append(np.column_stack([p[:, 0], np.full(len(p), y), p[:, 1], np.full(len(p), self.palettes[palette] * 16 + slot)]))

    def layout(self, row, length, dice):
        """[(kind, width)] that fills a wall. `repeat` is stretched to a whole number of turns. `walls` are walls that were
        read off a photograph from end to end: the one nearest in length is stretched to fit, if it fits within a fifth."""
        seen = row.get("walls")
        if seen:
            best = min(seen, key=lambda w: abs(math.log(length / w["long"])))
            if abs(math.log(length / best["long"])) < 0.2:
                by = length / sum(w for _, w in best["cells"])
                cells = [(self.pick(name, dice), w * by) for name, w in best["cells"]]
                return [(name if w >= self.least[name] else row.get("plain", "wall"), w) for name, w in cells]
        ends = [(k, w) for k, w in row.get("ends", [])]
        room = length - 2 * sum(w for _, w in ends)
        turn = row["repeat"]
        long = sum(w for _, w in turn)
        if room < row.get("least", 0.6) * long:
            for one in row.get("short", []):
                if length >= one["from"]: return self.layout(one, length, dice)
            # What does not fit whole may fit in part: a shop window, where two of them and a door do not.
            if len(turn) > 1 and self.styles.get("fewer"): return self.layout({**row, "repeat": turn[:-1]}, length, dice)
            return [(row.get("plain", "wall"), length)]
        count = max(1, round(room / long))
        by = room / (count * long)
        middle = []
        for k in range(count):
            part = [(self.pick(name, dice), w * by) for name, w in turn]
            middle += part[::-1] if row.get("mirror") and k % 2 else part
        # An opening keeps its wall on both sides. Where that does not fit, there is none.
        return [(name if width >= self.least[name] else row.get("plain", "wall"), width) for name, width in ends + middle + ends[::-1]]

    @staticmethod
    def pick(name, dice): return dice.choice(name) if isinstance(name, list) else name

    def wall(self, section, palette, a, b, zones, role, dice, turned=False):
        length = float(np.hypot(*(b - a)))
        if length < 0.02: return
        along = (b - a) / length
        for y, height, floors, rows, paint in zones:
            row = rows.get(role) or rows.get("side") or rows["front"]
            if isinstance(row, str): row = dict(repeat=[[row, 3.0]], least=0, plain=row)
            at = 0.0
            strips = self.layout(row, length, dice)
            for name, width in strips[::-1] if turned else strips:
                if width > 0.02:
                    if height < self.tall[name]: name = row.get("plain", "wall")
                    self.strip(section, name, paint or palette, a + along * at, y, along, width, height, floors, round(dice.random(), 4))
                at += width

    def zones(self, style, foot, top, dice):
        """The storeys of a style, stretched to the height that the town gives the building."""
        crown = style.get("parapet", 0.0)
        ground = foot + 0.3
        high = top - ground - crown
        fixed = [z for z in style["zones"] if "floors" in z]
        free = next((z for z in style["zones"] if "floors" not in z), None)
        storey = style["storey"]
        size = lambda z: z.get("height", storey)
        used = sum(size(z) * z["floors"] for z in fixed)
        if free is None or high < used + 0.6 * size(free):
            # Too low for all of it: as many storeys as fit, from the ground up.
            count, plan = max(1, round((high - size(style["zones"][0])) / storey) + 1), []
            plan = [(style["zones"][0], 1)] + ([(free or style["zones"][-1], count - 1)] if count > 1 else [])
        else:
            count = max(1, round((high - used) / size(free)))
            plan = [(z, z.get("floors", count)) for z in style["zones"]]
        by = high / sum(size(z) * n for z, n in plan)
        y, made = ground, []
        for k, (z, n) in enumerate(plan):
            h = size(z) * by
            # The lowest storey reaches down to the foot, which lies below the ground.
            made.append((y if k else foot, h if k else h + 0.3 / n, n, z["rows"], z.get("palette")))
            y += h * n
        if crown: made.append((y, crown, 1, style["crown"], None))
        return made, y

    def house(self, row, r, style_name, choice, near):
        style = taken(self.styles["styles"], style_name)
        dice = random.Random(f"{row['id']} {r['ring'][0].tolist()}")
        foot, top = row["foot"], r["top"]
        section, ring = r["section"], tidy(r["ring"])
        # What stands on another part has no ground floor.
        if row.get("raised"): style["zones"] = [z for z in style["zones"] if "floors" not in z] or style["zones"]
        options = style["palettes"]
        base = choice.get("palette") or dice.choice(options)
        zones, deck = self.zones(style, foot, top, dice)
        streets = [LineString([f[:2], f[2:4]]) for f in row["fronts"]]
        for inner in r["holes"]:
            for a, b in zip(inner, np.roll(inner, -1, 0)):
                self.wall(section, base, a, b, zones, "side", dice)
                if np.hypot(*(b - a)) > 0.02: self.boxes.append((*b, *a, top, foot))
        edges, roles = list(zip(ring, np.roll(ring, -1, 0))), []
        for a, b in edges:
            middle, long = (a + b) / 2, float(np.hypot(*(b - a)))
            out = np.array([-(b - a)[1], (b - a)[0]]) / max(long, 1e-9)
            role = "side"
            probe = Point(middle + out * 0.7)
            neighbour = near(probe, r)
            if neighbour is not None and neighbour > top - 1.5: role = "party"
            elif long > 2 and any(s.distance(Point(middle)) < 0.4 for s in streets): role = "front"
            roles.append([role, long])
        if style.get("face") and not any(x[0] == "front" for x in roles):
            free = [k for k, x in enumerate(roles) if x[0] == "side"]
            if free:
                want = np.array(choice["facing"]) if "facing" in choice else None
                def score(k):
                    a, b = edges[k]
                    out = np.array([-(b - a)[1], (b - a)[0]]) / max(roles[k][1], 1e-9)
                    return (out @ want if want is not None else 0) * 10 + (-abs(roles[k][1] - 5) if style["face"] == "narrow" else roles[k][1])
                roles[max(free, key=score)][0] = "front"
        # The wall across from a front is a back, which may be as good as a front where shops look both ways.
        fronts = [np.array([-(b - a)[1], (b - a)[0]]) / max(x[1], 1e-9) for (a, b), x in zip(edges, roles) if x[0] == "front"]
        for (a, b), x in zip(edges, roles):
            out = np.array([-(b - a)[1], (b - a)[0]]) / max(x[1], 1e-9)
            if x[0] == "side" and any(out @ f < -0.8 for f in fronts): x[0] = "back"
        # The side of a corner house looks at the street too: it touches a front, and nothing stands within a few steps of it.
        if any("corner" in z[3] for z in zones):
            for k, ((a, b), x) in enumerate(zip(edges, roles)):
                out = np.array([-(b - a)[1], (b - a)[0]]) / max(x[1], 1e-9)
                beside = {roles[k - 1][0], roles[(k + 1) % len(roles)][0]}
                if x[0] == "side" and x[1] > 2.5 and "front" in beside and all(near(Point((a + b) / 2 + out * s), r) is None for s in (1.5, 3.0, 4.5)): x[0] = "corner"
        unit = style.get("unit")
        painted = {}
        self.boxes += [(*b, *a, top, foot) for (a, b), x in zip(edges, roles) if x[1] > 0.02]
        for k, ((a, b), (role, long)) in enumerate(zip(edges, roles)):
            count = max(1, round(long / unit)) if unit and role in ("front", "back") and long > 1.5 * unit else 1
            if style.get("pair") and role in ("front", "back") and long > 7: count = 2
            for i in range(count):
                p, q = a + (b - a) * i / count, a + (b - a) * (i + 1) / count
                # Both ends of a unit that goes through the block wear one colour.
                key = i if role == "front" else count - 1 - i
                look = painted.setdefault((key, count), dice.choice(options)) if count > 2 and style.get("motley", True) else base
                # The two halves of a pair look at each other in a mirror.
                self.wall(section, look, p, q, zones, role, dice, bool(style.get("pair") and count == 2 and i))
        self.flat(section, [ring, *r["holes"]], deck, base, style.get("deck", 12))
        self.crown(section, style, base, ring, deck, top, dice, roles, edges, r["holes"])

    def neighbours(self, signs, sight=40):
        """No two shops of one trade side by side, and none of one name in sight of each other: a board that would repeat a near one takes another, as far as the list goes round. `signs` as
        fronts.gd has them, chosen by the seed as anka_row() does in front.gdshaderinc. `sight`: metres that a name is read across, more on an open road than in a lane."""
        if len(signs) < 4: return
        if not sight > 0: raise SystemExit(f"signs_sight is {sight}, and wants metres")
        own = {i for name, i in self.kinds.items() if (lambda k: k.get("hood") and k.get("hood_slot") == "sign" and k.get("room", 4.5) > 7)(taken(self.styles["kinds"], name))}
        trade = [s.get("trade", s["say"]) if isinstance(s, dict) else s for s in signs]
        hung = {}
        for section in sorted(self.strips):
            rows = self.strips[section]
            for n, row in enumerate(rows):
                if row[12] not in own: continue
                p = (row[3] + row[0] * row[16] / 2, row[11] + row[8] * row[16] / 2)
                cell = [int(v // sight) for v in p]
                seen = [(math.dist(p, q), r) for i in (-1, 0, 1) for j in (-1, 0, 1) for q, r in hung.get((cell[0] + i, cell[1] + j), [])]
                best = None
                for k in range(max(14, 2 * len(signs))):
                    seed = round((row[19] + k * 0.2137) % 1, 4)
                    r = min(int(seed * 3 % 1 * len(signs) * 0.9999), len(signs) - 1)
                    bad = sum(20 if d < 8 else 4 for d, o in seen if d < 16 and trade[o] == trade[r]) + sum(1 for d, o in seen if d < sight and o == r)
                    if best is None or bad < best[0]: best = (bad, seed, r)
                    if not bad: break
                rows[n] = (*row[:19], best[1])
                hung.setdefault(tuple(cell), []).append((p, best[2]))

    def crown(self, section, style, palette, ring, deck, top, dice, roles, edges, holes=()):
        """What stands on the roof: bodies on the outline's rectangle, one for each unit where the style has units."""
        shape = Polygon(ring)
        box = np.array(shape.minimum_rotated_rectangle.exterior.coords)[:4]
        front = next((k for k, x in enumerate(roles) if x[0] == "front"), None)
        sides = [box[(k + 1) % 4] - box[k] for k in range(4)]
        if front is not None:
            a, b = edges[front]
            first = max(range(4), key=lambda k: sides[k] @ (b - a) / max(np.hypot(*sides[k]), 1e-9))
        else: first = max(range(4), key=lambda k: np.hypot(*sides[k]))
        # Left to right as seen from the front, and away from the viewer.
        corner, x, z = box[first], sides[first], sides[(first + 1) % 4]
        if x[0] * z[1] - x[1] * z[0] > 0: corner, z = corner + z, -z
        wide, deep = float(np.hypot(*x)), float(np.hypot(*z))
        if wide < 1.5 or deep < 1.5: return
        x, z = x / wide, z / deep
        full = shape.area / (wide * deep)
        unit = style.get("unit")
        count = 2 if style.get("pair") and wide > 7 else max(1, round(wide / unit)) if unit and wide > 1.5 * unit else 1
        for one in style.get("roof", []):
            if full < one.get("fill", 0.0) or wide * deep < one.get("area", 0): continue
            # One for each so many metres of the front, such as dormers, or one for each house of the block.
            many = max(1, round(wide / one["every"])) if "every" in one else 1 if one.get("whole") else count
            for i in range(many):
                if dice.random() > one.get("share", 1.0): continue
                u = wide / many
                over = one.get("over", 0.0)
                size = lambda v, of: v if v > 1 else v * of
                pick = lambda v: dice.uniform(*v) if isinstance(v, list) else v
                w, d, h = size(pick(one.get("wide", 1.0)), u), size(pick(one.get("deep", 1.0)), deep), pick(one.get("high", 1.0))
                if one.get("pitch"): h = math.tan(math.radians(one["pitch"])) * (min(w, d) / 2 + over)
                w, d = w + 2 * over, d + 2 * over
                put = lambda v, free: free * dice.random() if v == "any" else free * v
                loose, spot = "any" in (one.get("x"), one.get("z")), None
                for _ in range(14 if loose else 1):
                    px, pz = put(one.get("x", 0.5), u - w), put(one.get("z", 0.5), deep - d)
                    near = corner + x * (u * i + px) + z * pz
                    whole = Polygon([near, near + x * w, near + x * w + z * d, near + z * d])
                    # A roof covers its house. Anything else stands on it with its whole foot.
                    # Beside an L of a house its rectangle is empty: with `inside` in the styles, so much of a body has to lie over the house. What does not fit
                    # covers the largest wing that it can.
                    least = self.styles.get("inside", 0.0)
                    if least:
                        room = Polygon(ring, holes).buffer(one.get("over", 0) + 0.3)
                        over_house = lambda p: room.intersection(p).area >= least * p.area
                        if not over_house(whole):
                            if loose: continue
                            best = None
                            for fw in (1.0, 0.85, 0.7, 0.55, 0.4):
                                for fd in (1.0, 0.85, 0.7, 0.55, 0.4):
                                    if fw * w < 2 or fd * d < 2 or best and fw * fd <= best[0]: continue
                                    for sx in (0.0, 0.5, 1.0):
                                        for sz in (0.0, 0.5, 1.0):
                                            n = near + x * w * (1 - fw) * sx + z * d * (1 - fd) * sz
                                            p = Polygon([n, n + x * w * fw, n + x * w * fw + z * d * fd, n + z * d * fd])
                                            if (not best or fw * fd > best[0]) and over_house(p): best = (fw * fd, n, p, w * fw, d * fd, px + w * (1 - fw) * sx, pz + d * (1 - fd) * sz)
                            if not best: continue
                            _, near, whole, w, d, px, pz = best
                            if one.get("pitch"): h = math.tan(math.radians(one["pitch"])) * min(w, d) / 2
                    if (shape.buffer(-0.2).covers(whole) if loose else shape.buffer(one.get("over", 0) + 0.6).covers(whole.centroid)): spot = near; break
                if spot is None: continue
                y = (top if one.get("on") == "top" else deck) + one.get("lift", 0.0)
                name = one["kind"]
                if one.get("faces"):
                    # A gable that looks to the front: its ridge runs back from the wall, and in a pair the second mirrors the first.
                    side = u - w - px if style.get("pair") and i else px
                    start = corner + x * (u * i + side) - z * over
                    self.block(section, name, palette, start, y, z, (d, h, w), round(dice.random(), 4))
                    continue
                if name == "hip":
                    # The ridge starts half the shorter side in, whichever that is.
                    if d > w: x2, z2, start, w, d = z, -x, corner + x * (u * i + px + w) + z * pz, d, w
                    else: x2, z2, start = x, z, corner + x * (u * i + px) + z * pz
                    inset = min(0.5, d / 2 / w)
                    name = min((k for k in self.styles["kinds"] if self.styles["kinds"][k].get("body") == "hip"), key=lambda k: abs(self.styles["kinds"][k]["inset"] - inset))
                else: x2, z2, start = x, z, corner + x * (u * i + px) + z * pz
                # The body runs towards the viewer from its far edge.
                at = start + z2 * d
                self.block(section, name, palette, at, y, x2, (w, h, d), round(dice.random(), 4))


def bake(town, styles, choice, out):
    plan, found = outlines(town)
    tree = STRtree([r["shape"] for _, r in found])
    work = Bake(styles, styles["kinds"])

    def near(probe, own):
        """How high the house stands that is a hand's breadth away, or None."""
        tops = [found[k][1]["top"] for k in tree.query(probe, "intersects") if found[k][1] is not own]
        return max(tops, default=None)
    count = {}
    for row, r in found:
        one = choice.get(row["id"]) or {}
        if isinstance(one, str): one = {"style": one}
        name = one.get("style") or styles["usual"]
        if name == "none": continue
        # A place may know better than the town how high a house is drawn.
        if "height" in one: r = {**r, "top": row["foot"] + 0.3 + one["height"]}
        count[name] = count.get(name, 0) + 1
        if one.get("parts"):
            for lower, part in stacked(row, r, one["parts"]): work.house(lower, part, part["style"] or name, one, near)
        else: work.house(row, r, name, one, near)
        for screen in one.get("screens", []): work.screen(r["section"], screen)
    made_from = dict(walls=zlib.crc32((Path(town) / "walls.bin").read_bytes()), buildings=len(found))
    return save(work, styles, out, count, made_from)


def save(work, styles, out, count, made_from):
    """What a Bake holds as the files of fronts.gd. `count` says how many houses wear each style."""
    kinds = list(styles["kinds"])
    work.neighbours(styles.get("signs", []), styles.get("signs_sight", 40))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    names = lambda s: tuple(int(v) for v in s.split("_")[1:])
    there = sorted({*work.strips, *work.blocks, *work.flats}, key=lambda s: (names(s)[0] // TILE, names(s)[1] // TILE, names(s)))
    records, flats, sections, counted, lying = [], [], [], 0, 0
    for name in there:
        i, j = names(name)
        row = dict(id=name, tile=[i // TILE, j // TILE])
        ends = []
        for key in ("strips", "blocks"):
            rows = np.array(sorted(getattr(work, key).get(name, []), key=lambda r: r[12]), "<f4").reshape(-1, FIELDS)
            records.append(rows)
            row[key] = [counted, len(rows)]
            counted += len(rows)
            if len(rows): ends.append(rows[:, [3, 7, 11]]), ends.append(rows[:, [3, 7, 11]] + np.column_stack([np.zeros(len(rows)), rows[:, 17] * rows[:, 14], np.zeros(len(rows))]))
        flat = np.concatenate(work.flats[name]).astype("<f4") if name in work.flats else np.zeros((0, 4), "<f4")
        flats.append(flat)
        row["flats"] = [lying, len(flat)]
        lying += len(flat)
        ends.append(flat[:, :3])
        ends = np.concatenate(ends)
        row["low"], row["high"] = np.round(ends.min(0) - 2, 2).tolist(), np.round(ends.max(0) + 2, 2).tolist()
        sections.append(row)
    # A place may have no house at all, and is read like any other.
    records, flats = np.concatenate([*records, np.zeros((0, FIELDS), "<f4")]), np.concatenate([*flats, np.zeros((0, 4), "<f4")])
    (out / "records.bin").write_bytes(records.tobytes())
    (out / "roofs.bin").write_bytes(flats.tobytes())
    (out / "boxes.bin").write_bytes(np.array(work.boxes, "<f4").reshape(-1, 6).tobytes())
    index = dict(version=VERSION, fields=FIELDS, kinds=kinds, palettes=list(work.palettes), sections=sections, boxes=len(work.boxes), houses=count, made_from=made_from)
    (out / "index.json").write_text(json.dumps(index, separators=(",", ":")) + "\n")
    cells = {k: 0 for k in kinds}
    for r in records: cells[kinds[int(r[12])]] += int(r[14])
    return dict(houses=made_from["buildings"], styles=count, records=len(records), cells=sum(cells.values()), roof_triangles=len(flats) // 3, unused=sorted(set(kinds) - work.used), megabytes=round((records.nbytes + flats.nbytes) / 1e6, 1))


if __name__ == "__main__":
    if len(sys.argv) != 5: raise SystemExit(__doc__)
    print(json.dumps(bake(sys.argv[1], *[json.loads(Path(p).read_text()) for p in sys.argv[2:4]], sys.argv[4]), ensure_ascii=False))
