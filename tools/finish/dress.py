"""Finishes a town that tools/streets has built: python3 -m tools.finish.dress TOWN OUT [PACK|by latitude] [OVER.json]

Out of the plan alone it works out what lies where on the ground, what was dug up and filled, how much sky every spot sees, which house has which
front, and where trees, lamps, drains and litter stand, by the rules of a finish pack (addons/anka_world/finish/packs). addons/anka_world/finish/finish.gd
shows it. OVER.json holds the place's own values, each with where it is from, laid over the pack. The same town and words give the same files.
Needs numpy, scipy, opencv, shapely and mapbox_earcut. Eight seconds for 0.2 square kilometres, two and a half minutes for nine.
"""
import json
import math
import random
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np
import shapely

from tools.fronts import bake
from tools.grounds import plan as grounds_, town as grounds_town
from tools.planting import draw

from tools.streets.ground import Mesh, Slope

from . import views
from .land import CODE, Land, away, points, walk

HERE = Path(__file__).resolve().parent
VERSION, MADE = 1, "atum-world tools/finish"


def packs():
    """In the engine, or beside the game of a place."""
    for top in (HERE.parent.parent, HERE.parent.parent.parent / "game"):
        if (at := top / "addons/anka_world/finish/packs").is_dir(): return at
    raise SystemExit("No finish packs beside these tools")


def laid(base, more):
    """`more` over `base`. Lists and single values are replaced, words are kept beside each other, and null takes one away."""
    if not (isinstance(base, dict) and isinstance(more, dict)): return more
    # A choice of kinds is one thing: half of the old one and half of the new one is neither.
    out = {**base, **{k: v if k in ("kinds", "style") and all(isinstance(x, (int, float)) for x in v.values()) else laid(base.get(k), v) for k, v in more.items() if v is not None}}
    return {k: v for k, v in out.items() if k not in more or more[k] is not None}


def pack(name, latitude=None):
    if name == "by latitude": name = "tropical_city" if abs(latitude) < 23.5 else "dry_coast" if abs(latitude) < 42 else "temperate_brick"
    path = packs() / (name + ".json")
    if not path.is_file(): raise SystemExit(f"No finish called {name}. There are: {', '.join(sorted(p.stem for p in packs().glob('*.json') if p.stem != 'base'))}")
    own = json.loads(path.read_text())
    return name, laid(pack(own.pop("like"))[1], own) if "like" in own else own


def suited(walls):
    """What people of a style of house add to their fronts, and how many of its shops have a sign: `dress` and `sign_share` by style. Each such style gets kinds of its own."""
    kinds, styles = dict(walls["kinds"]), dict(walls["styles"])
    for name in sorted({*walls.get("dress", {}), *walls.get("sign_share", {})} & {*styles}):
        want = {k: v for k, v in walls.get("dress", {}).get(name, {}).items() if k in ("ac", "washing", "plants", "shut", "screen")}
        if name in walls.get("sign_share", {}): want["signs"] = walls["sign_share"][name]
        def own(cell):
            if isinstance(cell, dict): return {k: own(v) for k, v in cell.items()}
            if isinstance(cell, list): return [own(v) for v in cell]
            if not isinstance(cell, str) or cell not in walls["kinds"] or "body" in walls["kinds"][cell]: return cell
            whole = bake.taken(walls["kinds"], cell)
            stands = whole.get("out", 0) > 0.6 or whole.get("deep", 0) > 0.6
            got = {k: v for k, v in want.items() if (k == "signs" and whole.get("hood", 0) > 0.3) or (k == "ac" and (stands or whole.get("ac", 0) > 0)) or (k in ("washing", "plants") and stands and whole.get("room", 4.5) < 7) or (k in ("shut", "screen") and whole.get("back", "glass") == "glass" and whole.get("room", 4.5) < 7)}
            if not got: return cell
            kinds[f"{cell} of {name}"] = {**whole, **got}
            return f"{cell} of {name}"
        whole = bake.taken(walls["styles"], name)
        styles[name] = {**{k: v for k, v in whole.items() if k != "like"}, "zones": own(whole.get("zones", []))}
    return {**walls, "kinds": kinds, "styles": styles}


def unsold(walls, name):
    """The same style of house without shops: whoever has one on the ground floor gets the windows of the floor above there. Made when first asked for."""
    own, whole = name + " without shops", bake.taken(walls["styles"], name)
    zones = whole.get("zones", [])
    def sells(cell):
        if isinstance(cell, dict): return any(sells(v) for v in cell.values())
        if isinstance(cell, list): return any(sells(v) for v in cell)
        return isinstance(cell, str) and cell in walls["kinds"] and bake.taken(walls["kinds"], cell).get("room", 4.5) > 7
    if not any(sells(z.get("rows", {})) for z in zones): return name
    plain = next((z["rows"] for z in zones if not sells(z.get("rows", {}))), None)
    if plain is None: return name
    if own not in walls["styles"]: walls["styles"][own] = {**{k: v for k, v in whole.items() if k != "like"}, "zones": [{**z, "rows": plain} if sells(z.get("rows", {})) else z for z in zones]}
    return own


def varied(walls, seed=1):
    """Each paint a few times over, a little lighter or darker, warmer or colder, older or younger: no two neighbours bought the same tin."""
    many, how, dice = walls.get("vary", 1), walls.get("differ", {}), random.Random(seed)
    if many < 2: return walls
    palettes, copies = {}, {}
    named = {p for s in walls["styles"].values() for p in s.get("palettes", [])}
    for name, row in walls["palettes"].items():
        palettes[name] = row
        if name not in named: continue
        copies[name] = [name]
        whole = bake.taken(walls["palettes"], name)
        for k in range(1, many):
            light, hue = 1 + dice.uniform(-1, 1) * how.get("light", 0), [1 + dice.uniform(-1, 1) * how.get("hue", 0) for _ in range(3)]
            shade = lambda text: "#" + "".join(f"{min(255, max(0, round(int(text[1 + 2 * i:3 + 2 * i], 16) * light * hue[i]))):02x}" for i in range(3))
            palettes[f"{name} {k + 1}"] = {"like": name, "age": round(min(1, max(0, whole.get("age", 0.3) + dice.uniform(-1, 1) * how.get("age", 0))), 2), **{s: [shade(whole[s][0]), whole[s][1]] for s in ("wall", "accent", "trim") if s in whole}}
            copies[name].append(f"{name} {k + 1}")
    styles = {k: {**s, "palettes": [c for p in s["palettes"] for c in copies.get(p, [p])]} if "palettes" in s else s for k, s in walls["styles"].items()}
    return {**walls, "palettes": palettes, "styles": styles}


# What the land map says of a plot that is paved at its edges and lawn within: paving.gd, split().
SPLIT = 255


class Dress:
    def __init__(self, town, how, seed=7):
        self.town, self.how, self.dice = Path(town), how, np.random.default_rng(seed)
        plan = json.loads((self.town / "town.json").read_text())["box"]
        side = max(plan[2] - plan[0], plan[3] - plan[1])
        # Fine where the town is small. What a large one holds must still fit into memory.
        self.land = Land(town, 0.25 if side < 800 else 0.5 if side < 2200 else 1.0)
        self.rows = list(how["ground"]["rows"])
        self.taken, self.things, self.plants, self.trunks = {}, {}, {}, []
        self.plots, self.yards, self.shut = [], set(), None

    # Schools, temples and the like, each on a ground of its own: tools/grounds.

    def grounds(self):
        """Where their walls, gates, courts and paths are. Before all others, so that lamps and trees keep out of the gates."""
        L, how = self.land, self.how.get("grounds") or {}
        self.plots = grounds_town.planned(L, how)
        if not self.plots: return []
        flats, data, walls, names, boards, at = [], [], [], [], [], 0
        ground = Slope(L.plan["slope"]) if L.plan["slope"] else Slope()
        for k, one in enumerate(self.plots):
            if not one.parts: continue
            if one.how.get("lawn", "grass"):
                for p in one.parts: self.how["ground"].setdefault("areas", []).append({"row": one.how.get("lawn", "grass"), "ring": [list(c) for c in p.exterior.coords]})
            closed = one.how.get("edge", "none") != "none"
            if closed:
                self.yards |= {h[1] for h in one.inside}
                if self.shut is None: self.shut = np.zeros(L.what.shape, np.uint8)
                for p in one.parts: cv2.fillPoly(self.shut, [np.round((np.array(p.exterior.coords) - L.box[:2]) / L.cell - 0.5).astype(np.int32)], 1)
            court = one.how.get("court", {})
            for row, shape in ((court.get("row", "path"), one.court.difference(one.fields).difference(one.rounds)), (court.get("bands", {}).get("row", "path"), one.fields.difference(one.rounds)),
                               ("grass", one.rounds), (one.how.get("path_row", "path"), one.paths.difference(one.court))):
                if row not in self.rows: raise SystemExit(f"{one.name or one.kind} wants a ground called {row}. There are: {', '.join(self.rows)}")
                mesh = Mesh()
                for p in grounds_.polygons(shape, 0.3):
                    x, z = p.representative_point().coords[0]
                    mesh.level(p, ground, float(L.height(x, z) - L.base(x, z)) + 0.015)
                if not mesh.count: continue
                _, points_, _, _, index = mesh.piece(row)
                flats.append({"row": row, "plot": k, "at": at, "points": len(points_), "corners": int(index.size)})
                data += [np.asarray(points_, "<f4").tobytes(), np.asarray(index, "<u4").tobytes()]
                at += points_.size + index.size
            look = one.how.get("edge", "none")
            for x, z, turn, long, last in one.edge:
                self.put("edge " + look, (x, z), turn, 0)
                self.things["edge " + look][-1] += [round(long / one.how.get("bay", 3.0), 4), 1, 1]
            high = how.get("looks", {}).get(look, {}).get("high", 2.0)
            for c in one.rows:
                for a, b in zip(c, c[1:]):
                    y = float(L.height(*((a + b) / 2)))
                    walls.append([round(float(v), 3) for v in (*a, *b, y + high, y - 0.5)])
                for p in c: self.put("pier " + look, p, 0, 0)
            # Beside the gate, or on the beam over it.
            beam = how.get("looks", {}).get(look, {}).get("gate", {}).get("arch", 0) > 0 and one.how.get("name", {}).get("on", "wall") == "wall"
            for g in one.gates:
                self.take(*g["at"], g["wide"] / 2 + 1)
                for u in (1.5, 3.0, 4.5, 6.0): self.take(*(np.array(g["at"]) + g["out"] * u), max(g["wide"] / 2, 1.2))
                names.append({"plot": k, "look": look, "at": [round(float(v), 3) for v in (g["at"][0], L.height(*g["at"]), g["at"][1])], "turn": round(g["turn"], 4), "wide": round(g["wide"], 2), "post": g["post"],
                              "main": g["main"], "drive": g["drive"], "name": one.name if "panel" in g or beam and g["main"] else "", **({"own": one.how["name"]} if "name" in one.how and ("panel" in g or beam and g["main"]) else {}), **({"panel": {**g["panel"], "at": [round(v, 3) for v in g["panel"]["at"]]}} if "panel" in g else {})})
            if one.named: boards.append({"plot": k, "look": look, "name": one.name, "long": round(one.named["long"], 2), "turn": round(one.named["turn"], 4), **({"roof": True} if "top" in one.named else {}), **({"own": one.how["name"]} if "name" in one.how else {}),
                                         "at": [round(float(v), 3) for v in (one.named["at"][0], one.named.get("top", L.height(*one.named["at"])), one.named["at"][1])]})
            for x, z, paved in one.trees: self.take(x, z, 2.0)
            for x, z, turn in one.benches: self.put("bench", (x, z), turn, 1.2)
            for kind, x, z, turn in one.things: self.put(kind, (x, z), turn, 1.2)
            for x, z in one.beds: self.take(x, z, 0.4)
        (self.out / "grounds.bin").write_bytes(b"".join(data))
        (self.out / "grounds.json").write_text(json.dumps({"flats": flats, "walls": walls, "gates": names, "boards": boards}, ensure_ascii=False, separators=(",", ":")) + "\n")
        return [one.said for one in self.plots]

    def outside(self):
        """Houses that stand on no closed ground: nobody parks, sells or eats before the others."""
        return [h for h in self.land.houses if h["id"] not in self.yards]

    # The ground, seen from above.

    def ground(self):
        L, how = self.land, self.how["ground"]
        kind = np.full(L.what.shape, self.rows.index(how["wild"]), np.uint8)
        kind[(L.off_house < how["house_reach"]) | (L.off_road < 1.5)] = self.rows.index(how["near_house"])
        # Only plain ground asks this map. The border between two kinds wanders, so what lies beside a road must not say "road".
        self.soft = np.isin(kind, [i for i, r in enumerate(self.rows) if r in ("soil", "grass", "leaves", "sand")]) & (L.what == CODE["ground"]) | np.isin(L.what, [CODE["grass"], CODE["wood"], CODE["sand"]])
        # Blades of grass stand where the ground is lawn, not on its last hand's breadth.
        self.areas(kind)
        lawn = L.what == CODE["grass"]
        if "grass" in self.rows: lawn |= (L.what == CODE["ground"]) & (kind == self.rows.index("grass"))
        if "split" in how: lawn |= (kind == SPLIT) & (L.off_road > how["split"]["metres"][0]) & (L.off_house > how["split"]["metres"][1]) & (L.what == CODE["ground"])
        # No blade grows through the paving of a court.
        for one in self.plots:
            for p in grounds_.polygons(one.hard.difference(one.rounds)) if one.parts else []:
                paved = np.zeros(lawn.shape, np.uint8)
                pix = lambda r: np.round((np.array(r.coords) - L.box[:2]) / L.cell - 0.5).astype(np.int32)
                cv2.fillPoly(paved, [pix(p.exterior), *[pix(h) for h in p.interiors]], 1)
                lawn &= paved == 0
        into = away(~lawn, L.cell) if lawn.any() else np.zeros(lawn.shape, np.float32)
        self.save("lawn.bin", np.clip(into * 100, 0, 255).round(), L.raised * 255)
        self.lawns = bool(lawn.any())
        by = round(1.0 / L.cell)
        coarse = kind[by // 2::by, by // 2::by]
        lines, label, spots = np.ones(coarse.shape, np.uint8), np.zeros(coarse.shape, np.uint8), []
        for lane in L.lanes:
            p = points(lane)
            for a, b in zip(p, p[1:]):
                turn = math.atan2(b[1] - a[1], b[0] - a[0]) % math.pi
                q = [tuple(np.round((v - L.box[:2]) - 0.5).astype(int).tolist()) for v in (a, b)]
                cv2.line(label, *q, int(round(turn / math.pi * 255)), 1)
                cv2.line(lines, *q, 0, 1)
            if "junction" not in lane: spots.append(walk(p, 0.25)[0])
        if spots:
            _, index = cv2.distanceTransformWithLabels(lines, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            bearing = np.zeros(index.max() + 1, np.uint8)
            bearing[index[lines == 0]] = label[lines == 0]
            bearing = bearing[index]
        else: bearing = label
        # Metres from the middle of the nearest lane, off the kerb, off a wall.
        lane_off = np.full(L.what.shape, 2.55, np.float32)
        if spots:
            from scipy.spatial import cKDTree
            j, i = np.nonzero(L.road)
            lane_off[j, i] = cKDTree(np.concatenate(spots)).query(np.column_stack([L.box[0] + (i + 0.5) * L.cell, L.box[1] + (j + 0.5) * L.cell]), distance_upper_bound=2.55)[0].clip(0, 2.55)
        kerb = np.where(L.road, away(~L.road, L.cell), L.off_road)
        byte = lambda a: np.clip(a, 0, 255).round().astype(np.uint8)
        self.save("land.bin", coarse, bearing)
        # For whoever wants to know where water or road is, by the numbers of FINISH: paving/lies.gdshaderinc. A map of its own, so that nobody borrows a channel of the others.
        self.save("lies.bin", L.what[by // 2::by, by // 2::by])
        self.save("near.bin", byte(lane_off * 100), byte(kerb * 40), byte(L.off_house * 32))
        self.maps = {"town": [L.box[0], L.box[1], float(coarse.shape[1]), float(coarse.shape[0])], "town_near": [L.box[0], L.box[1], L.wide * L.cell, L.deep * L.cell], "town_mend": [L.box[0], L.box[1], L.wide * L.cell, L.deep * L.cell]}

    def areas(self, kind):
        """Plain ground that the place knows better: polygons with the name of a row, or "split" for a plot that is paved at its edges and lawn within."""
        L = self.land
        for row in self.how["ground"].get("areas", []):
            if row["row"] not in self.rows and row["row"] != "split": raise SystemExit(f"No ground called {row['row']}. There are: split, {', '.join(self.rows)}")
            ring = np.round((np.array(row["ring"], float) - L.box[:2]) / L.cell - 0.5).astype(np.int32)
            cv2.fillPoly(kind, [ring], SPLIT if row["row"] == "split" else self.rows.index(row["row"]))

    def mended(self):
        """What was dug up and filled: trenches along and across the streets, and patches. As metres into the nearest one."""
        L, how, out = self.land, self.how["ground"]["mended"], []
        dice = self.dice
        def put(at, way, long, wide): out.append(np.array([at + way * a * long / 2 + np.array([-way[1], way[0]]) * b * wide / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
        for lanes in L.streets().values():
            line, width = points(lanes[0]), sum(l["width"] for l in lanes)
            for one, step in (("trenches", how["trenches"]["every"]), ("patches", how["patches"]["every"]), ("walks", how["walks"]["every"])):
                at, way = walk(line, step, dice.uniform(1, step))
                for p, w in zip(at, way):
                    side = np.array([-w[1], w[0]])
                    if one == "patches": put(p + side * dice.uniform(-0.5, 0.5) * width + w * dice.uniform(-6, 6), w, dice.uniform(*how[one]["size"]) * 1.4, dice.uniform(*how[one]["size"]))
                    elif one == "walks": put(p + side * (width / 2 + 1.2) * dice.choice([-1, 1]), side, 3.0, dice.uniform(*how[one]["wide"]))
                    elif dice.random() < 0.5: put(p, side, width + 0.6, dice.uniform(*how[one]["wide"]))
                    else: put(p + side * dice.uniform(-0.35, 0.35) * width, w, dice.uniform(6, 24), dice.uniform(*how[one]["wide"]))
        # Whoever sets a cover digs a square round it.
        for x, _, z, turn, _ in self.things.get("manhole", []): put(np.array([x, z]), np.array([math.cos(turn), -math.sin(turn)]), *dice.uniform(1.0, 1.35, 2))
        number = np.zeros(L.what.shape, np.uint8)
        field = np.full(L.what.shape, -1.28, np.float32)
        for k, corners in enumerate(out):
            c = (corners - L.box[:2]) / L.cell - 0.5
            pad = 1.3 / L.cell
            x0, z0 = np.maximum(np.floor(c.min(0) - pad).astype(int), 0)
            x1, z1 = np.minimum(np.ceil(c.max(0) + pad).astype(int) + 1, [L.wide, L.deep])
            if x1 <= x0 or z1 <= z0: continue
            x, z = np.meshgrid(np.arange(x0, x1), np.arange(z0, z1))
            # Exact, so that an edge is straight though the squares are coarse.
            middle, a, b = c.mean(0), c[1] - c[0], c[3] - c[0]
            la, lb = np.hypot(*a), np.hypot(*b)
            u, v = ((x - middle[0]) * a[0] + (z - middle[1]) * a[1]) / la, ((x - middle[0]) * b[0] + (z - middle[1]) * b[1]) / lb
            d = np.minimum(la / 2 - abs(u), lb / 2 - abs(v)) * L.cell
            here = field[z0:z1, x0:x1]
            better = d > here
            here[better] = d[better]
            number[z0:z1, x0:x1][better] = 1 + int(dice.integers(255))
        self.save("mend.bin", np.clip((field / 2.56 + 0.5) * 255, 0, 255).round().astype(np.uint8), number)
        return len(out)

    def seams(self):
        """Long cracks: across a street where it moves with the seasons, along it where two lanes were laid at different times. Some were sealed."""
        L, how, dice, out = self.land, self.how["ground"].get("cracks"), self.dice, []
        if not how: return 0
        def line(points_, sealed):
            """Kept where it lies on the road, in pieces."""
            points_ = np.asarray(points_)
            on = L.at(points_[:, 0], points_[:, 1]) == CODE["road"]
            wide = dice.uniform(*how["sealed" if sealed else "open"])
            y, new = L.base(points_[:, 0], points_[:, 1]), True
            for (x, z), h, good in zip(points_, y, on):
                if good: out.append([x, h, z, wide, (2 if new else 0) + sealed])
                new = not good
        def wander(a, b, sway, step=0.22):
            """From a to b by halves, each middle pushed aside: the way a crack finds."""
            p, long = np.array([a, b], float), np.hypot(*(np.subtract(b, a)))
            while long / (len(p) - 1) > step:
                d = np.diff(p, axis=0)
                middle = (p[:-1] + p[1:]) / 2 + np.column_stack([-d[:, 1], d[:, 0]]) * dice.normal(0, sway, len(d))[:, None]
                p = np.insert(p, np.arange(1, len(p)), middle, axis=0)
            return p
        for lanes in L.streets().values():
            whole = sum(l["width"] for l in lanes)
            line_ = points(lanes[0])
            for p, w in zip(*walk(line_, how["across"], dice.uniform(1, how["across"]))):
                side, slant = np.array([-w[1], w[0]]), dice.normal(0, 1.4)
                a, b = p - side * (whole + 1) + w * slant, p + side * (whole + 1) - w * slant
                # Some stop half way.
                if dice.random() < 0.35: b = a + (b - a) * dice.uniform(0.35, 0.7)
                sealed = dice.random() < how["mended"]
                made = wander(a, b, 0.11)
                line(made, sealed)
                if dice.random() < 0.4:
                    k = int(dice.integers(len(made) // 4, 3 * len(made) // 4))
                    line(wander(made[k], made[k] + w * dice.uniform(-5, 5) + side * dice.uniform(-1.5, 1.5), 0.13), sealed)
            for lane in lanes:
                at, way = walk(points(lane), 0.4, 0.0)
                if len(at) < 12: continue
                edge = at + np.column_stack([-way[:, 1], way[:, 0]]) * (lane["width"] / 2 - 0.12)
                k = 0
                while k < len(edge) - 8:
                    n = int(dice.integers(12, 70))
                    if dice.random() < how["along"]:
                        part = edge[k:k + n] + np.cumsum(dice.normal(0, 0.012, (len(edge[k:k + n]), 2)), axis=0)
                        line(part, dice.random() < how["mended"])
                    k += n
        (self.out / "seams.bin").write_bytes(np.array(out, "<f4").reshape(-1, 5).tobytes())
        return sum(r[4] > 1.5 for r in out)

    def sky(self, cell=1.0, bounced=0.4):
        """How much of the sky each spot sees over the houses and under the trees, as environment/field.gd would find it, for the whole town at once."""
        L = self.land
        box = np.array(L.box)
        middle, side = (box[:2] + box[2:]) / 2, float(max(box[2] - box[0], box[3] - box[1]) + 60) / 0.74
        cell = max(cell, side / 2048)
        n = int(math.ceil(side / cell))
        side = n * cell
        x = middle[0] - side / 2 + (np.arange(n) + 0.5) * cell
        z = middle[1] - side / 2 + (np.arange(n) + 0.5) * cell
        X, Z = np.meshgrid(x, z)
        base = L.height(X, Z).astype(np.float32)
        top = np.zeros((n, n), np.float32)
        spot = lambda ring: np.round((np.array(ring) - middle + side / 2) / cell * 256 - 128).astype(np.int32)
        for row, r in bake.outlines(self.town)[1]:
            for_, high = [spot(r["ring"])], float(row["top"])
            mask = np.zeros((n, n), np.uint8) if len(r["holes"]) else None
            if mask is None: cv2.fillPoly(top, for_, high, shift=8)
            else:
                cv2.fillPoly(mask, [*for_, *[spot(h) for h in r["holes"]]], 1, shift=8)
                top[mask == 1] = high
        crown = np.zeros((n, n), np.float32)
        for cx, _, cz, high, reach in self.trunks: cv2.circle(crown, tuple(np.round((np.array([cx, cz]) - middle + side / 2) / cell - 0.5).astype(int).tolist()), max(1, round(reach / cell)), high, -1)
        house = top > 0
        def share(high):
            sees = np.zeros((n, n), np.float32)
            for a in np.arange(16) * math.pi / 8:
                steep = np.zeros((n, n), np.float32)
                for d in (1.2, 2.2, 3.5, 5.5, 8.5, 13, 20, 32, 50):
                    if d < cell * 0.9: continue
                    move = np.float32([[1, 0, -math.cos(a) * d / cell], [0, 1, -math.sin(a) * d / cell]])
                    steep = np.maximum(steep, (cv2.warpAffine(high, move, (n, n)) - base) / d)
                sees += 1 / (1 + steep ** 2)
            return sees / 16
        solid = share(top)
        leafy = share(np.maximum(top, crown)) * np.where(crown > 0, 0.45, 1.0) if self.trunks else solid
        sees = solid * (1 - 0.6 * (1 - np.minimum(leafy / np.maximum(solid, 1e-3), 1)))
        sees = sees + (1 - sees) * bounced
        # Beside a wall, two squares are mixed: the one inside the house must not be darker or lighter than the one outside.
        _, near = cv2.distanceTransformWithLabels(house.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        value = np.ones(near.max() + 1, np.float32)
        value[near[~house]] = sees[~house]
        sees = np.where(house, value[near], sees)
        wide = cv2.dilate(top, np.ones((3, 3)))
        out = np.dstack([sees, np.ones_like(sees), np.maximum(np.where(house, top, wide) - base, 0), base]).astype("<f2")
        (self.out / "sky.bin").write_bytes(zlib.compress(out.tobytes(), 6))
        return {"size": n, "frame": [float(middle[0]), float(middle[1]), 1 / side, 0.0]}

    # What stands on it.

    def clear(self, x, z, gap):
        """Whether nothing stands within `gap` metres. If so, this now does."""
        i, j = math.floor(x / 8), math.floor(z / 8)
        n = math.ceil(gap / 8)
        for a in range(i - n, i + n + 1):
            for b in range(j - n, j + n + 1):
                if any((p[0] - x) ** 2 + (p[1] - z) ** 2 < max(gap, p[2]) ** 2 for p in self.taken.get((a, b), [])): return False
        return True

    def take(self, x, z, gap): self.taken.setdefault((math.floor(x / 8), math.floor(z / 8)), []).append((x, z, gap))

    def pick(self, shares): return str(self.dice.choice(list(shares), p=np.array(list(shares.values()), float) / sum(shares.values())))

    def sides(self, step, kerb, walk_=0.0, start=0.5, only=None):
        """Spots along the kerbs, on both sides of every street: (x, z), the way to the road, whether it is the left one, metres of pavement there."""
        L = self.land
        for road, lanes in sorted(L.streets().items()):
            if only is not None and road != only and not (isinstance(only, (set, frozenset)) and road in only): continue
            for left in (0, 1):
                # The lane that lies furthest out on this side, or the only one from its other side.
                lane = lanes[0]
                line = points(lane)
                at, way = walk(line, step, step * (start if not left else (start + 0.5) % 1.0))
                for p, w in zip(at, way):
                    out = np.array([-w[1], w[0]]) * (1 if left else -1)
                    s = np.arange(0.5, 16, L.cell)
                    q = p + np.outer(s, out)
                    what = L.at(q[:, 0], q[:, 1])
                    past = np.flatnonzero(what != CODE["road"])
                    if not len(past): continue
                    k = past[0]
                    # Another road may follow behind a strip. Houses end the pavement.
                    run = np.flatnonzero(np.isin(what[k:], [CODE["road"], CODE["house"], CODE["water"], 0]))
                    wide = (run[0] if len(run) else len(s) - k) * L.cell
                    spot = p + out * (s[k] + kerb)
                    if wide < max(walk_, kerb + 0.2) or what[min(k + 2, len(what) - 1)] not in (CODE["pavement"], CODE["kerb"], CODE["path"], CODE["grass"], CODE["ground"]): continue
                    if L.off(L.off_road, *spot) < kerb * 0.6: continue
                    # The drives of a school are streets on the map, but the town sets no posts and plants no trees along them.
                    if self.shut is not None and L.off(self.shut, *spot): continue
                    yield spot, -out, left, float(wide), road

    def put(self, kind, spot, turn, gap, size=1.0, lift=0.0):
        x, z = float(spot[0]), float(spot[1])
        self.things.setdefault(kind, []).append([round(x, 3), round(float(self.land.height(x, z)) + lift, 3), round(z, 3), round(float(turn), 3), round(float(size), 3)])
        if gap: self.take(x, z, gap)

    def poles(self, only=None):
        """Poles with their cables along every street, or along those in `only`, a set of the names that land.streets() has."""
        L, how, last = self.land, self.how["things"]["pole"], {}
        for spot, way, left, _, road in self.sides(how["every"], how["kerb"], 0.0, 0.25, only):
            if left or not self.clear(*spot, 1.5) or L.off(L.off_house, *spot) < 0.35: continue
            self.put("pole", spot, math.atan2(way[0], way[1]), 1.2)
            row = len(self.things["pole"]) - 1
            if road in last and np.hypot(*(spot - last[road][1])) < how["every"] * 1.4: self.things.setdefault("wires", []).append([last[road][0], row])
            last[road] = (row, spot)

    def furniture(self):
        L, how = self.land, self.how["things"]
        facing = lambda way: math.atan2(way[0], way[1])
        if "pole" in how: self.poles()
        if "lamp" in how:
            for spot, way, left, _, _ in self.sides(how["lamp"]["every"], how["lamp"]["kerb"], 0.0, 0.0):
                if self.clear(*spot, how["lamp"]["every"] * 0.45) and L.off(L.off_house, *spot) > 0.35: self.put("lamp", spot, facing(way), 1.0)
        # A lamp keeps others away only while lamps are set.
        for cell in self.taken.values(): cell[:] = [(x, z, min(g, 1.2)) for x, z, g in cell]
        for kind in ("bin", "bollard"):
            if kind not in how: continue
            for spot, way, _, _, _ in self.sides(how[kind]["every"], how[kind]["kerb"], 1.6, 0.35):
                if self.clear(*spot, 1.6): self.put(kind, spot, facing(way), 1.0)
        if "drain" in how:
            for spot, way, _, _, _ in self.sides(how["drain"]["every"], 0.0, 0.0, 0.6):
                p = spot + way * 0.42
                if L.at(*p) == CODE["road"]: self.put("drain", p, facing(way), 0)
        if "manhole" in how:
            for road, lanes in L.streets().items():
                for lane in lanes:
                    for p, w in zip(*walk(points(lane), how["manhole"]["every"], self.dice.uniform(2, how["manhole"]["every"]))):
                        p = p + np.array([-w[1], w[0]]) * self.dice.uniform(-0.8, 0.8)
                        if L.at(*p) == CODE["road"] and self.dice.random() < 0.7: self.put("manhole", p, self.dice.uniform(0, 6.28), 0)

    def tree(self, kind, x, z, size):
        x, z = float(x), float(z)
        self.plants.setdefault(kind, []).append([x, float(self.land.height(x, z)), z, float(self.dice.uniform(0, 6.283)), float(size)])

    @staticmethod
    def tall(sheet): return {k: [max(v["height"] for v in p["variants"]), max(v["reach"] for v in p["variants"])] for k, p in sheet.items()}

    def grown(self, sheet, kind, x, z, size):
        """A tree, and what of it stands in the way of light and views if it is one."""
        self.tree(kind, x, z, size)
        high, reach = self.tall({kind: sheet[kind]})[kind]
        if high > 3: self.trunks.append([x, 0, z, float(self.land.height(x, z)) + high * size, reach * size])

    def green_grounds(self, sheet):
        """What grows on the grounds of schools and the like, which were planned before all plants. In paving a tree stands in an edging. A place that plants its streets itself calls this alone."""
        how, tall = self.how["plants"], self.tall(sheet)
        for one in self.plots:
            said, low = one.how.get("trees", {}), [k for k in how["yard"]["kinds"] if k in tall and tall[k][0] < 3] or [k for k in tall if tall[k][0] < 3]
            high = {k: v for k, v in (said.get("kinds") or {k: v for k, v in how["street"]["kinds"].items() if k in tall and tall[k][0] >= 3}).items() if k in sheet}
            kind = self.pick(high) if high else None
            for x, z, paved in one.trees if kind else []:
                size = min(self.dice.uniform(*said.get("size", [0.6, 0.85])), max(float(one.around.solid.distance(grounds_.Point(x, z))) - 0.3, 0.6) / tall[kind][1])
                self.grown(sheet, kind, x, z, size)
                if paved and not (said.get("court") or {}).get("round"): self.put("pit", (x, z), 0.0, 0)
                if paved and (said.get("court") or {}).get("stakes"): self.put("stakes", (x, z), float(self.dice.uniform(0, 6.28)), 0)
            for x, z in one.beds if low else []: self.tree(str(self.dice.choice([k for k in one.how.get("shrubs", low) if k in sheet] or low)), x, z, self.dice.uniform(*one.how.get("shrub_size", [0.4, 0.6])))

    def green(self, sheet):
        L, how = self.land, self.how["plants"]
        tall, grown = self.tall(sheet), lambda *of: self.grown(sheet, *of)
        for name in how["street"]["kinds"], how["yard"]["kinds"]:
            for k in name:
                if k not in sheet: raise SystemExit(f"The pack wants the plant {k}, which its plants do not have: {', '.join(sheet)}")
        self.green_grounds(sheet)
        # A street may have trees of its own, by its name or by its kind.
        streets, mine, order = L.streets(), {}, {}
        for road, lanes in sorted(streets.items()):
            own = {**how["street"], **how["street"].get("by_kind", {}).get(lanes[0].get("kind"), {}), **how["street"].get("named", {}).get(lanes[0].get("name"), {})}
            if "tree" in own: own["kinds"] = {k: 1 for k in ([own["tree"]] if isinstance(own["tree"], str) else own["tree"])}
            for k in [*own["kinds"], *([own["median"]] if own.get("median") else [])]:
                if k not in sheet: raise SystemExit(f"{lanes[0].get('name')} wants the tree {k}, which the plants do not have: {', '.join(sheet)}")
            mine[road] = own
        def along(kind_of):
            for road, own in mine.items(): yield from ((*spot, own) for spot in self.sides(own["every"], own["kerb"], kind_of(own), 0.5, road))
        # Down the middle first, between two carriageways of one street, for a kerb side tree would take the place.
        for spot, way, _, wide, road, own in along(lambda own: 0.0):
            if not own.get("median") or not 1.6 < wide < 16 or L.at(*(spot - way * (wide - own["kerb"] + 0.8))) != CODE["road"]: continue
            middle, side = spot - way * (wide / 2 - own["kerb"]), -way
            many = own.get("rows", 1)
            for k in range(many):
                p = middle + side * (k - (many - 1) / 2) * own.get("apart", 5.0)
                if self.clear(*p, own["every"] * 0.6) and L.at(*p) not in (CODE["road"], CODE["house"], CODE["water"]):
                    grown(own["median"], *p, self.dice.uniform(*own["size"]))
                    self.take(*p, own["every"] * 0.45)
        for spot, way, _, wide, road, row in along(lambda own: own["walk"]):
            # One kind down a street, unless its own list mixes them.
            kind = self.pick(row["kinds"]) if "tree" in row else order.setdefault(road, self.pick(row["kinds"]))
            size = self.dice.uniform(*row["size"])
            # A crown may lean over the street, not into rooms.
            room = float(L.off(L.off_house, *spot)) - 0.3
            if self.dice.random() > row["share"] or not self.clear(*spot, row["clear"]) or room < 1.0: continue
            size = min(size, max(room / tall[kind][1], 0.0) if tall[kind][1] else size)
            if size < 0.45: continue
            grown(kind, *spot, size)
            # An edging belongs in paving. In a lawn a tree stands in the grass.
            if L.off(self.soft, *spot): self.take(*spot, row["clear"])
            else: self.put("pit", spot, math.atan2(way[0], way[1]), row["clear"])
        # Hedges and flowers in rows beside a kerb.
        for bed in how.get("beds", []):
            near = [np.array(h["middle"]) for h in L.houses if h["name"] == bed.get("beside")]
            if "beside" in bed and not near: raise SystemExit("No house called " + bed["beside"])
            for line in bed["rows"]:
                for road, lanes in sorted(streets.items()):
                    if lanes[0].get("name") != bed.get("street", lanes[0].get("name")) or lanes[0].get("kind") != bed.get("along", lanes[0].get("kind")): continue
                    for spot, way, _, wide, _ in self.sides(line.get("every", 0.55), line["off"], 0.0, 0.5, road):
                        if near and min(np.hypot(*(spot - n)) for n in near) > bed.get("within", 60.0): continue
                        if L.at(*spot) in (CODE["road"], CODE["house"], CODE["water"]) or not self.clear(*spot, 0.25): continue
                        self.tree(str(self.dice.choice(line["plants"])), *spot, self.dice.uniform(*line.get("size", [0.85, 1.15])))
        row = how["street"]
        # Trees that the map knows.
        for x, z in L.plan["trees"]:
            if L.at(x, z) in (CODE["road"], CODE["house"], CODE["water"]) or not self.clear(x, z, 1.5): continue
            kind = self.pick(row["kinds"])
            size = min(self.dice.uniform(*row["size"]), (float(L.off(L.off_house, x, z)) - 0.3) / tall[kind][1])
            if size < 0.25: continue
            grown(kind, x, z, size)
            self.take(x, z, 2.0)
        yard = how["yard"]
        free = np.isin(L.what, [CODE["grass"], CODE["wood"]]) | (L.what == CODE["ground"]) & (L.off_road > 2.0)
        # Whoever has a ground with an edge has planted it already.
        if self.shut is not None: free &= self.shut == 0
        free &= (L.off_house > 2.6) & (L.off_road > 1.2) & (away(L.what == CODE["path"], L.cell) > 1.0)
        spots = np.argwhere(free)
        want = int(len(spots) * L.cell ** 2 / yard["gap"] ** 2 * 1.4 * yard["share"])
        for j, i in spots[self.dice.permutation(len(spots))[:want]]:
            x, z = L.box[0] + (i + 0.5) * L.cell, L.box[1] + (j + 0.5) * L.cell
            if not self.clear(x, z, yard["gap"] * 0.8): continue
            kind = self.pick(yard["kinds"])
            size = min(self.dice.uniform(*row["size"]) * 1.1, max(float(L.off_house[j, i]) - 0.5, 0.5) / tall[kind][1])
            if size < 0.4: continue
            grown(kind, x, z, size)
            self.take(x, z, 1.5)
        # In a tub beside a door.
        tubs = how.get("tubs")
        if tubs:
            for house in self.outside():
                for f in house["fronts"]:
                    a, b = np.array(f[:2]), np.array(f[2:4])
                    long = np.hypot(*(b - a))
                    if long < 2.5: continue
                    along = (b - a) / long
                    for t in np.arange(0.35, long, 4.2):
                        if self.dice.random() > tubs["share"]: continue
                        for out in (np.array([-along[1], along[0]]), np.array([along[1], -along[0]])):
                            p = a + along * t + out * 0.42
                            if L.at(*(a + along * t + out * 0.9)) in (CODE["pavement"], CODE["path"], CODE["ground"]) and L.off(L.off_house, *p) > 0.1 and L.off(L.off_road, *p) > 1.0 and self.clear(*p, 0.8):
                                size = self.dice.uniform(*tubs["size"])
                                self.put("tub", p, math.atan2(out[0], out[1]), 0.6, size)
                                self.tree(tubs["kind"], *p, size)
                                self.plants[tubs["kind"]][-1][1] += 0.42 * size
                                break

    def footways(self):
        """Lines that people walk: along the middle of each pavement, or the edge of a street that has none, and over the street where two of them end."""
        L, lines = self.land, []
        # A lane without a pavement is walked along its edge, but not the drive of a school: tools/grounds has laid its walks.
        inside = shapely.union_all([p.shape for p in self.plots]) if self.plots else None
        if inside is not None: shapely.prepare(inside)
        for lanes in L.streets().values():
            for side in (-1, 1):
                at, way = walk(points(lanes[0]), 3.0, 0.5)
                part = []
                for p, w in [*zip(at, way), (None, None)]:
                    spot = None
                    if p is not None:
                        out = np.array([-w[1], w[0]]) * side
                        s = np.arange(0.4, 15, L.cell)
                        q = p + np.outer(s, out)
                        what = L.at(q[:, 0], q[:, 1])
                        past = np.flatnonzero(what != CODE["road"])
                        if len(past):
                            run = np.flatnonzero(~np.isin(what[past[0]:], [CODE[k] for k in ("pavement", "path", "kerb", "ground", "grass")]))
                            wide = (run[0] if len(run) else len(s) - past[0]) * L.cell
                            spot = p + out * (s[past[0]] + min(wide / 2, 1.6) if wide > 1.3 else max(s[past[0]] - 0.6, 0.3))
                            if L.off(L.off_house, *spot) < 0.45 or inside is not None and L.at(*spot) == CODE["road"] and shapely.contains_xy(inside, *spot): spot = None
                    if spot is not None and (not part or np.hypot(*(spot - part[-1])) < 4.5): part.append(spot)
                    else:
                        if len(part) > 2: lines.append(("sidewalk", part))
                        part = [spot] if spot is not None else []
        if self.plots: lines = [(kind, list(p)) for kind, p in grounds_.mended(lines, self.plots)]
        shut, astray = grounds_.closed(self.plots), grounds_.astray(self.plots)
        # From where one ends to the next, if no house stands between.
        ends = [(k, e, l[e]) for k, (_, l) in enumerate(lines) for e in (0, -1)]
        spots = np.array([e[2] for e in ends]).reshape(-1, 2)
        over = []
        for i, (k, _, p) in enumerate(ends):
            d = np.hypot(*(spots - p).T)
            for j in np.argsort(d)[1:6]:
                if d[j] > 16 or ends[j][0] == k or j < i: continue
                between = p + np.outer(np.linspace(0, 1, 12), spots[j] - p)
                if L.off(L.off_house, between[:, 0], between[:, 1]).min() > 0.4 and not shut(p, spots[j]) and not astray(p, spots[j]): over.append(("crossing" if (L.at(between[:, 0], between[:, 1]) == CODE["road"]).any() else "sidewalk", [p, spots[j]]))
        return [{"kind": kind, "points": [round(float(c), 2) for p in line for c in p]} for kind, line in lines + over]

    def scooters(self):
        """Rows of them before the houses, nose to the wall, where people can still pass."""
        L, how = self.land, self.how["things"].get("scooter")
        if not how: return
        for house in self.outside():
            for f in house["fronts"]:
                a, b = np.array(f[:2]), np.array(f[2:4])
                long = np.hypot(*(b - a))
                if long < 2.5 or self.dice.random() > how["share"]: continue
                along = (b - a) / long
                out = np.array([-along[1], along[0]])
                if L.at(*((a + b) / 2 + out * 0.7)) == CODE["house"]: out = -out
                s = self.dice.uniform(0.6, max(0.7, long - 1.5))
                for _ in range(int(self.dice.integers(how["row"][0], how["row"][1] + 1))):
                    p = a + along * s + out * (1.15 + self.dice.uniform(-0.08, 0.08))
                    s += self.dice.uniform(0.66, 0.85)
                    if s > long: break
                    foot = p + np.outer(np.linspace(-0.95, how["room"] - 1.1, 8), out)
                    if not np.isin(L.at(foot[:, 0], foot[:, 1]), [CODE[k] for k in ("pavement", "path", "kerb", "ground")]).all() or not all(self.clear(*(p + out * u), 0.5) for u in (-0.7, 0, 0.7)): continue
                    self.put("scooter", p, math.atan2(out[0], out[1]) + self.dice.normal(0, how.get("disorder", 0.07)), 0.5)

    def lanes(self):
        """Where the pavement is too narrow for a row of scooters: one lengthwise by the wall here and there, and plants in tubs. `lane` of the pack's things."""
        L, how = self.land, self.how["things"].get("lane")
        if not how: return
        free = [CODE[k] for k in ("pavement", "path", "kerb", "ground")]
        # The squares of the ground take up to half a metre before a wall for the house.
        steps = np.arange(0.5, how["walk"][1] + 0.3, 0.1)
        for house in L.houses:
            for f in house["fronts"]:
                a, b = np.array(f[:2]), np.array(f[2:4])
                long = np.hypot(*(b - a))
                if long < 2.5: continue
                along = (b - a) / long
                out = np.array([-along[1], along[0]])
                if L.at(*((a + b) / 2 + out * 0.7)) == CODE["house"]: out = -out
                s = self.dice.uniform(0.4, 1.6)
                while s < long - 0.4:
                    what, here = self.pick({"nothing": max(1.0 - how["scooter"] - how["tub"], 0.0), "scooter": how["scooter"], "tub": how["tub"]}), s
                    s += self.dice.uniform(*how["every"])
                    if what == "nothing": continue
                    # As wide as the pavement is all along the thing.
                    half = 0.9 if what == "scooter" else 0.25
                    if here < half or here > long - half: continue
                    line = [L.at(*(a + along * (here + u) + np.outer(steps, out)).T) for u in (-half, 0, half)]
                    wide = min(float(steps[np.flatnonzero(~np.isin(w, free))[0]]) if (~np.isin(w, free)).any() else float(steps[-1]) for w in line)
                    if not how["walk"][0] <= wide <= how["walk"][1]: continue
                    size = self.dice.uniform(*how["size"])
                    p = a + along * here + out * (0.42 if what == "scooter" else 0.12 + 0.3 * size)
                    if not self.clear(*p, 1.0 if what == "scooter" else 0.6): continue
                    # Not in the next house, where a wall ends or turns.
                    if any(L.off(L.off_house, *(p + along * u + out * v)) < 0.02 for u in (-half, 0, half) for v in (0, 0.2)): continue
                    if what == "scooter": self.put("scooter", p, math.atan2(along[0], along[1]) + math.pi * int(self.dice.integers(2)) + self.dice.normal(0, 0.05), 0.9)
                    else:
                        self.put("tub", p, math.atan2(out[0], out[1]), 0.5, size)
                        self.tree(how["kind"], *p, size)
                        self.plants[how["kind"]][-1][1] += 0.42 * size

    def openings(self):
        """What the ground floor of every front has: shops with what they sell, doors and windows. Out of what tools/fronts has just baked."""
        index, walls = json.loads((self.out / "fronts/index.json").read_text()), self.how["walls"]
        L = self.land
        r = np.fromfile(self.out / "fronts/records.bin", "<f4").reshape(-1, index["fields"])
        r = np.concatenate([r[s["strips"][0]:sum(s["strips"])] for s in index["sections"]])
        r = r[r[:, 7] < self.land.base(r[:, 3], r[:, 11]) + 0.6]
        kinds = [bake.taken(walls["kinds"], k) for k in index["kinds"]]
        signs, self.cells, self.near_cells = walls.get("signs", []), [], {}
        for one in r:
            kind = kinds[int(one[12])]
            if "body" in kind or kind.get("back") == "blind": continue
            # The board over it, and so the trade, as anka_row() in the shader has it.
            sign = signs[min(int(one[19] * 3 % 1 * len(signs) * 0.9999), len(signs) - 1)] if signs and kind.get("room", 4.5) > 7 else None
            a = np.array([one[3], one[11]], float)
            cell = (a, a + np.array([one[0], one[8]], float) * one[16], kind.get("left", 0), kind.get("right", 0), kind.get("sill", 0) + kind.get("door_sill", 0), sign.get("trade", "") if isinstance(sign, dict) else "" if sign else None)
            if kind.get("room", 4.5) > 7 and kind.get("back", "glass") in ("glass", "shutter"):
                # What its lamps throw on the pavement at night: spill.gdshader.
                way = (cell[1] - a) / one[16]
                out = np.array([-way[1], way[0]])
                if L.at(*((a + cell[1]) / 2 + out * 0.6)) == CODE["house"]: out = -out
                p = a + way * (cell[2] + one[16] - cell[3]) / 2 + out * 0.03
                if L.at(*(p + out)) not in (CODE["house"], CODE["water"], 0):
                    self.things.setdefault("spill", []).append([round(float(v), 3) for v in (p[0], L.height(*(p + out * 0.6)), p[1], math.atan2(out[0], out[1]), 1, one[16] - cell[2] - cell[3], 1, 3.2)] + [round(float(one[19]), 4), int(one[12]), int(one[13]), int(kind.get("back", "glass") == "glass")])
            for k in {tuple(np.floor(p / 8).astype(int)) for p in cell[:2]}: self.near_cells.setdefault(k, []).append(len(self.cells))
            self.cells.append(cell)

    def along(self, a, b):
        """[(from, to, sill, trade)] in metres from a, of what opens in the wall from a to b. The trade is None where nobody sells anything."""
        long = np.hypot(*(b - a))
        way, out = (b - a) / long, []
        squares = {tuple(np.floor((a + way * s + [i * 8, j * 8]) / 8).astype(int)) for s in np.arange(0, long + 4, 4) for i in (-1, 0, 1) for j in (-1, 0, 1)}
        for k in sorted({k for q in squares for k in self.near_cells.get(q, [])}):
            p, q, left, right, sill, trade = self.cells[k]
            s, t = (p - a) @ way, (q - a) @ way
            if abs((p - a) @ [-way[1], way[0]]) > 0.5 or abs((q - a) @ [-way[1], way[0]]) > 0.5 or min(s, t) < -0.4 or max(s, t) > long + 0.4: continue
            out.append((s + left, t - right, sill, trade) if s < t else (t + right, s - left, sill, trade))
        return sorted(out, key=lambda o: o[0])

    def company(self):
        """People who sit, eat, sell and talk before the houses, with what they sit on: groups that the pack describes. Returns how many of each."""
        L, how = self.land, self.how["things"].get("company")
        self.guests, self.groups, count = [], [], {}
        if not how: return count
        kinds = {k: v["share"] for k, v in how["kinds"].items() if v["share"] > 0}
        free = [CODE[k] for k in ("pavement", "path", "kerb", "ground")]
        walls = how["wall"] if isinstance(how["wall"], list) else [how["wall"]]
        # A row of shops is one house on many maps, and one group before a hundred metres of them looks forsaken: `each` "shop" asks every shop.
        fronts = [(np.array(f[:2]), np.array(f[2:4])) for house in self.outside() for f in house["fronts"]]
        if how.get("each") == "shop": fronts = [one for a, b in fronts for one in self.shops(a, b) or [(a, b)]]
        for a, b in fronts:
            long = np.hypot(*(b - a))
            if not kinds or long < 2.5 or self.dice.random() > how["share"]: continue
            along = (b - a) / long
            out = np.array([-along[1], along[0]])
            if L.at(*((a + b) / 2 + out * 0.7)) == CODE["house"]: out = -out
            # Coffee is drunk before the shop that sells it. Who needs no shop stands anywhere.
            shops = [o for o in self.along(a, b) if o[3] is not None]
            shop = shops[int(self.dice.integers(len(shops)))] if shops else None
            fit = {k: v for k, v in kinds.items() if "trades" not in how["kinds"][k] or shop and (shop[3] in how["kinds"][k]["trades"] or shop[3] == "")}
            if shop and any("trades" in how["kinds"][k] for k in fit): fit = {k: v for k, v in fit.items() if "trades" in how["kinds"][k]}
            if not fit or not any("trades" in how["kinds"][k] for k in fit) and self.dice.random() > how.get("quiet", 0.3): continue
            name = self.pick(fit)
            kind = how["kinds"][name]
            wide, deep = kind["size"]
            if wide > long + 0.8: continue
            side = np.array([out[1], -out[0]])                    # +x of whoever has the wall behind
            at = (shop[0] + shop[1]) / 2 if shop and "trades" in kind else long * self.dice.uniform(0.2, 0.8)
            x, z = (g.ravel() for g in np.meshgrid(np.linspace(-wide / 2, wide / 2, 7), np.linspace(0, deep, 6)))
            for off in walls:
                foot = a + along * min(max(at, wide / 2 - 0.4), max(long - wide / 2 + 0.4, wide / 2 - 0.4)) + out * off
                spots = foot + np.outer(x, side) + np.outer(z, out)
                if np.isin(L.at(spots[:, 0], spots[:, 1]), free).all() and L.off(L.off_house, spots[:, 0], spots[:, 1]).min() >= 0.1: break
            else: continue
            near = [(foot + side * u + out * v) for u in np.arange(-wide / 2 + 0.4, wide / 2, 0.8) for v in np.arange(0.3, deep, 0.8)]
            if not all(self.clear(*p, 0.55) for p in near): continue
            turn = math.atan2(out[0], out[1])
            place = lambda u, v, loose: foot + side * (u + self.dice.normal(0, loose)) + out * (v + self.dice.normal(0, loose))
            for row in kind["things"]:
                what, u, v = row[:3]
                self.put(what, place(u, v, 0.04), turn + math.radians(row[3] if len(row) > 3 else 0) + self.dice.normal(0, 0.09), 0)
            for clip, u, v, faces in kind["people"]:
                if self.dice.random() > how["there"]: continue
                p = place(u, v, 0.03)
                # 0 looks to the street, 90 along the wall to its right as one leaves it, 180 at the wall. People look along -Z of their own.
                self.guests.append([clip, round(float(p[0]), 2), round(float(L.height(*p)), 3), round(float(p[1]), 2), round(turn + math.pi + math.radians(faces) + float(self.dice.normal(0, 0.12)), 3)])
            for p in near: self.take(*p, 0.55)
            middle = foot + out * deep / 2
            self.groups.append([round(float(v), 2) for v in (middle[0], L.height(*middle), middle[1], turn, wide, deep)])
            count[name] = count.get(name, 0) + 1
        return count

    def shops(self, a, b):
        """Each shop in the wall from a to b as a wall of its own, in the direction from a to b."""
        long = np.hypot(*(b - a))
        way, out = (b - a) / long, []
        squares = {tuple(np.floor((a + way * s + [i * 8, j * 8]) / 8).astype(int)) for s in np.arange(0, long + 4, 4) for i in (-1, 0, 1) for j in (-1, 0, 1)}
        for k in sorted({k for q in squares for k in self.near_cells.get(q, [])}):
            p, q, trade = self.cells[k][0], self.cells[k][1], self.cells[k][5]
            if trade is None or any(abs((x - a) @ [-way[1], way[0]]) > 0.5 or not -0.4 <= (x - a) @ way <= long + 0.4 for x in (p, q)): continue
            out.append((p, q) if (q - p) @ way > 0 else (q, p))
        return out

    def trim(self):
        """Pipes, gutters, meters, steps and gates on the houses. A thing here has a size of its own along each axis."""
        L, how = self.land, self.how["things"].get("trim")
        if not how: return
        tones = how["pipes"]["tones"]
        def on(kind, p, turn, size=(1, 1, 1), lift=None, tint=None):
            y = float(L.height(*(p + facing * 0.3))) if lift is None else lift
            self.things.setdefault(kind, []).append([round(float(v), 3) for v in (p[0], y, p[1], turn, 1.0, *size)] + ([tint] if tint else []))
        for house in L.houses:
            style = random.Random(house["id"] + " trim")
            tint = style.choice(tones)
            eave = style.random() < how["gutters"]["share"] and house["height"] <= how["gutters"]["below"]
            for f in house["fronts"]:
                a, b = np.array(f[:2]), np.array(f[2:4])
                long = np.hypot(*(b - a))
                if long < 2.0: continue
                along = (b - a) / long
                facing = np.array([-along[1], along[0]])
                if L.at(*((a + b) / 2 + facing * 0.7)) == CODE["house"]: facing = -facing
                turn = math.atan2(facing[0], facing[1])
                ground = float(L.height(*((a + b) / 2 + facing * 0.4)))
                high = house["top"] - ground
                if high < 2.5: continue
                # What opens stays free: pipes, meters and plants keep to the piers, and a step lies before a way in.
                open_ = self.along(a, b)
                piers = [s for s in (0.1, long - 0.1, *((p[1] + q[0]) / 2 for p, q in zip(open_, open_[1:]))) if not any(o[0] - 0.06 < s < o[1] + 0.06 for o in open_)]
                if piers and style.random() < how["pipes"]["share"]:
                    p = a + along * style.choice(piers)
                    # Not into a neighbour who stands further out.
                    if L.off(L.off_house, *(p + facing * 0.25)) > 0.12:
                        here = float(L.height(*(p + facing * 0.3)))
                        on("downpipe", p, turn, (1, round(house["top"] - here - 0.65, 2), 1), here + 0.35, tint)
                        on("spout", p, turn, tint=tint)
                if eave: on("gutter", (a + b) / 2, turn, (round(long, 2), 1, 1), house["top"] - 0.12, tint)
                if piers and "creepers" in how and long > 2.5 and style.random() < how["creepers"]["share"]:
                    grown = style.uniform(0.75, min(1.35, max(0.8, (high - 0.3) / 3.4)))
                    p = a + along * style.choice(piers)
                    if L.off(L.off_house, *(p + facing * 0.3)) > 0.15 and L.at(*(p + facing * 0.3)) != CODE["road"]: on(style.choice(["creeper", "creeper", "climber"]), p, turn, (round(grown, 2),) * 3)
                if piers and style.random() < how["meters"]["share"]:
                    p = a + along * style.choice(piers)
                    if L.off(L.off_house, *(p + facing * 0.3)) > 0.15: on("meters", p, turn)
                ways = [o for o in open_ if o[2] < 0.3 and o[1] - o[0] > 0.6]
                if ways and style.random() < how["steps"]["share"]:
                    way = style.choice(ways)
                    wide = min(way[1] - way[0] + 0.1, how["steps"]["wide"][1])
                    p = a + along * (way[0] + way[1]) / 2
                    if wide > 0.8 and L.at(*(p + facing * 0.5)) != CODE["road"]:
                        high_ = style.uniform(*how["steps"]["high"])
                        on("step", p, turn, (round(wide, 2), round(high_, 3), style.uniform(0.8, 1.3)), tint=style.choice(how["steps"]["tones"]))

    def gates(self):
        """Where a house stands back from the pavement, its yard is closed off with a gate."""
        L, how, dice = self.land, self.how["things"].get("gate"), self.dice
        if not how: return
        for house in self.outside():
            for f in house["fronts"][:1]:
                a, b = np.array(f[:2]), np.array(f[2:4])
                long = np.hypot(*(b - a))
                if long < 3 or dice.random() > how["share"]: continue
                along = (b - a) / long
                out = np.array([-along[1], along[0]])
                if L.at(*((a + b) / 2 + out * 0.7)) == CODE["house"]: out = -out
                s = np.arange(0.4, 14, L.cell)
                p = (a + b) / 2 + np.outer(s, out)
                what = L.at(p[:, 0], p[:, 1])
                yard = np.isin(what, [CODE[k] for k in ("ground", "grass")])
                far = np.flatnonzero(~yard)
                if not len(far) or not 2.0 < s[far[0]] < 12 or what[far[0]] not in (CODE["pavement"], CODE["path"], CODE["kerb"], CODE["road"]): continue
                spot = p[far[0]] - out * 0.35
                if self.clear(*spot, 1.6): self.put("gate", spot, math.atan2(out[0], out[1]), 1.6)

    def cars(self):
        """Cars on the paving before houses, along the wall in rows so many metres out, where a cart and two people still pass."""
        L, how = self.land, self.how["things"].get("car")
        if not how: return
        for house in self.outside():
            for f in house["fronts"]:
                a, b = np.array(f[:2]), np.array(f[2:4])
                long = np.hypot(*(b - a))
                if long < how.get("least", 7.0): continue
                along = (b - a) / long
                out = np.array([-along[1], along[0]])
                if L.at(*((a + b) / 2 + out * 0.7)) == CODE["house"]: out = -out
                for s in np.arange(3.2 + self.dice.uniform(0, 3), long - 3, how.get("step", 6.1)):
                    for off in how["off"]:
                        p = a + along * s + out * off
                        spots = np.array([p + along * u + out * v for u in np.linspace(-3, 3, 7) for v in (-1.9, -1, 0, 1, 1.9)])
                        if self.dice.random() > how["share"] or not np.isin(L.at(spots[:, 0], spots[:, 1]), [CODE[k] for k in ("pavement", "path", "ground")]).all(): continue
                        if not all(self.clear(*(p + along * u), 1.0) for u in (-2, -0.7, 0.7, 2)): continue
                        turn = math.atan2(along[0], along[1]) + (math.pi if self.dice.random() < 0.5 else 0) + self.dice.normal(0, 0.03)
                        self.put("car", p, turn, 0)
                        for u in (-2, -0.7, 0.7, 2): self.take(*(p + along * u), 1.0)

    def litter(self):
        """Where wind and brooms leave it: along kerbs, at the foot of walls, under trees."""
        L, how, dice = self.land, self.how["things"].get("litter"), self.dice
        if not how: return
        edge = (L.off_road > 0) & (L.off_road < 0.35) | L.road & (away(~L.road, L.cell) < 0.4)
        foot = np.isin(L.what, [CODE["pavement"], CODE["path"], CODE["ground"]]) & (L.off_house < 0.5) & (L.off_road < 9)
        spots = np.argwhere((edge | foot) & ~np.isin(L.what, [CODE["house"], CODE["water"], 0]))
        # Of about two squares across.
        length = len(spots) * L.cell ** 2 / 0.6
        for j, i in spots[dice.integers(0, len(spots), int(length / 10 * how["per_ten_metres"]))] if len(spots) else []:
            # A hair inside its square: places are written to the millimetre, and one on the edge would belong to the wall beside it.
            self.put("litter", (L.box[0] + (i + 0.01 + 0.98 * dice.random()) * L.cell, L.box[1] + (j + 0.01 + 0.98 * dice.random()) * L.cell), dice.uniform(0, 6.28), 0, dice.uniform(0.5, 1.4), 0.004)
        for x, _, z, _, reach in self.trunks:
            for _ in range(int(how["under_tree"])):
                a, r = dice.uniform(0, 6.28), reach * math.sqrt(dice.random()) * 1.1
                p = (round(x + math.cos(a) * r, 3), round(z + math.sin(a) * r, 3))
                if L.at(*p) not in (CODE["house"], CODE["water"], 0): self.put("litter", p, dice.uniform(0, 6.28), 0, dice.uniform(0.7, 1.7), 0.004)

    # Houses.

    def houses(self):
        walls, found, count = varied(suited(self.how["walls"])), bake.outlines(self.town)[1], {}
        area = {}
        for row, r in found: area[row["id"]] = area.get(row["id"], 0) + r["shape"].area
        choice = {}
        for row, _ in found:
            if row["id"] in choice: continue
            size = {"height": row["height"], "area": area[row["id"]], "fronts": len(row["fronts"])}
            for rule in walls["choose"]:
                if all(low <= size[k] <= high for k, (low, high) in ((k, rule[k]) for k in size if k in rule)) and row["use"] in rule.get("use", [row["use"]]): break
            else: raise SystemExit("No rule of the pack takes a house of " + str(size))
            dice = random.Random(row["id"])
            name = dice.choices(list(rule["style"]), list(rule["style"].values()))[0]
            # Nobody sells telephones out of a school.
            if row["id"] in self.yards and row["id"] not in walls.get("named", {}): name = unsold(walls, name)
            choice[row["id"]] = walls.get("named", {}).get(row["id"], name)
            count[name] = count.get(name, 0) + 1
        said = bake.bake(self.town, walls, choice, self.out / "fronts")
        self.how = {**self.how, "walls": walls}
        return {"styles": count, "strips": said["records"]}

    def posts(self):
        """What stands about, as x, z and radius: for whoever looks for a clear view."""
        wide = {"lamp": 0.12, "pole": 0.2, "bin": 0.35, "tub": 0.35, "cart": 1.0, "stand": 0.9, "table": 0.4, "low_table": 0.35, "crates": 0.25, "easel": 0.35, "gate": 1.2, "scooter": 0.6}
        out = [[r[0], r[2], w] for k, w in wide.items() for r in self.things.get(k, [])] + [[t[0], t[2], 0.22] for t in self.trunks]
        for x, _, z, turn, *_ in self.things.get("car", []): out += [[x + math.sin(turn) * u, z + math.cos(turn) * u, 1.1] for u in (-1.4, 0, 1.4)]
        return out + [[g[0], g[2], 0.8] for g in self.groups]

    def save(self, name, *layers):
        layers = [np.asarray(l, np.uint8) for l in layers]
        draw.write(self.out / name, np.dstack([*layers, *[np.zeros_like(layers[0])] * (3 - len(layers))]) / 255.0, 101)


def dress(town, out, name="by latitude", over=None, plants=None, seed=7):
    town, out = Path(town), Path(out)
    if out.exists() and any(out.iterdir()):
        try: mine = json.loads((out / "finish.json").read_text()).get("made") == MADE
        except (OSError, ValueError): mine = False
        if not mine: raise SystemExit(f"{out} holds something else")
    latitude = json.loads((town / "town.json").read_text())["latitude"]
    said, how = pack(name, latitude)
    (out / "fronts").mkdir(parents=True, exist_ok=True)
    # Whoever is refused half way finds the folder to be ours the next time.
    if not (out / "finish.json").exists(): (out / "finish.json").write_text(json.dumps({"made": MADE}) + "\n")
    how = laid(how, {k: v for k, v in (over or {}).items() if k not in ("about", "from")})
    if plants is None and "folder" in how["plants"]:
        # Its own, in the place's assets.
        plants = json.loads((town.resolve().parent.parent / how["plants"]["folder"] / "planting.json").read_text())["plants"]
    if plants is None:
        for top in (packs().parents[3] / "assets/finish",):
            if (top / said / "plants/planting.json").is_file(): plants = json.loads((top / said / "plants/planting.json").read_text())["plants"]
    d = Dress(town, how, seed)
    d.out = out
    report = {"pack": said}
    yards = d.grounds()
    if yards: report["grounds"] = yards
    d.ground()
    d.furniture()
    report["mended"] = d.mended()
    report["cracks"] = d.seams()
    report["houses"] = d.houses()
    d.openings()
    # Whoever sells comes before the scooters do: a row of them leaves no room for a table.
    report["company"] = d.company()
    d.gates()
    d.cars()
    d.scooters()
    d.lanes()
    if plants: d.green(plants)
    d.litter()
    sky = d.sky()
    d.trim()
    data, index, at = b"", {}, 0
    for kind, rows in sorted(d.plants.items()):
        index[kind] = [at, len(rows)]
        at += len(rows)
        data += np.array(rows, "<f4").tobytes()
    # Litter lies by the hundred thousand, so it goes the same way.
    rows = np.array(d.things.pop("litter", []), "<f4").reshape(-1, 5)
    litter = [at, len(rows)]
    (out / "plants.bin").write_bytes(data + rows.tobytes())
    report["plants"] = {k: v[1] for k, v in index.items()}
    report["things"] = {**{k: len(v) for k, v in sorted(d.things.items())}, "litter": litter[1]}
    write = lambda file, what: (out / file).write_text(json.dumps(what, ensure_ascii=False, separators=(",", ":")) + "\n")
    write("things.json", d.things)
    paths = d.footways()
    write("paths.json", {"lines": paths})
    write("company.json", {"people": d.guests, "groups": d.groups})
    report["footways"] = len(paths)
    # Who said what: the numbers of the pack are stand-ins, those of the place have a source of their own.
    write("finish.json", {"version": VERSION, "made": MADE, "pack": said, "chosen": name, "stand_in": how["from"], "over": over or {}, "maps": d.maps, "sky_map": sky, "plants_at": index, "litter_at": litter, "lawns": d.lawns, "report": report, "how": d.how})
    return report, d


def own_views(town, path, posts=()):
    """Street views in place of the starter's, as long as nobody has written any."""
    path = Path(path)
    try: rows = json.loads(path.read_text())
    except (OSError, ValueError): rows = []
    if any(r.get("from") not in ("starter", "chosen by rule") for r in rows): return 0
    made = [{**r, "from": "chosen by rule"} for r in views.rows(views.choose(Land(town), posts))]
    if made: path.write_text("[\n" + ",\n".join("  " + json.dumps(r) for r in made) + "\n]\n")
    return len(made)


def plots(town, name="by latitude", over=None):
    """The grounds of a town as dress() will lay them, for tools that come before it: the same words, the same plots. See tools/grounds/plan.py for what each has."""
    land = grounds_town.Bare(town)
    return grounds_town.planned(land, laid(pack(name, land.plan["latitude"])[1], {k: v for k, v in (over or {}).items() if k not in ("about", "from")}).get("grounds") or {})


def for_place(town):
    """After a build: the finish that data/place.json beside the town asks for, and street views if the place has none of its own."""
    data = Path(town).resolve().parent
    want = json.loads((data / "place.json").read_text())["finish"]
    report, d = dress(town, data / "finish", want["pack"], want.get("over"))
    report["views"] = own_views(town, data / "views.json", d.posts())
    return report


if __name__ == "__main__":
    if not 3 <= len(sys.argv) <= 5: raise SystemExit(__doc__)
    print(json.dumps(dress(sys.argv[1], sys.argv[2], *sys.argv[3:4], over=json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) == 5 else None)[0], ensure_ascii=False))
