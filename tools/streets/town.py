"""The map as shapes: reading, corrections, buildings, and the lanes and junctions between them.

Metres from the middle of the map, x to the east and z to the south, which is how the engine stands.
"""
import json
import math
import random
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
import shapely.ops
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import polygonize_full, unary_union
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
FOOT = {"Footway", "SharedUse"}
RANK = ["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "service", "track"]
TRODDEN = ("footway", "path", "steps")
DRIVES = ("service", "track")
# Only its side of the road matters: the streets are laid out here while lanes are made.
ANCHOR = {"right": (47.0, 2.4), "left": (52.2, -1.2)}
SPHERE = 6371000.0


class Plane:
    """Degrees to metres and back, exact enough for a town."""

    def __init__(self, lat, lon):
        self.lat, self.lon = lat, lon
        s = math.sin(math.radians(lat))
        a, e = 6378137.0, 0.00669437999014
        self.north = math.radians(a * (1 - e) / (1 - e * s * s) ** 1.5)
        self.east = math.radians(a / math.sqrt(1 - e * s * s)) * math.cos(math.radians(lat))

    def metres(self, lon, lat): return ((lon - self.lon) * self.east, (self.lat - lat) * self.north)


def polygons(shape):
    if shape.is_empty: return
    if shape.geom_type == "Polygon": yield shape
    elif hasattr(shape, "geoms"):
        for one in shape.geoms: yield from polygons(one)


# All shapes share corners on a grid of a millimetre, so that neighbours meet without slits.
GRID = 1e-3


def only(shape):
    """The areas in it, without the lines and points that a cut leaves behind."""
    return shape if shape.geom_type in ("Polygon", "MultiPolygon") else MultiPolygon(list(polygons(shape)))


def join(shapes):
    shapes = [p for s in shapes for p in polygons(s if s.is_valid else s.buffer(0))]
    return only(shapely.union_all(shapes, grid_size=GRID)) if shapes else Polygon()


def cut(a, b): return only(shapely.intersection(a, b, grid_size=GRID))


def less(a, b): return only(shapely.difference(a, b, grid_size=GRID))


class Map:
    def __init__(self, path, changes=None):
        root = ET.parse(path).getroot()
        self.tags, self.ways, self.relations, self.nodes = {}, {}, {}, {}
        self.changes = changes or {}
        gone, unused = set(self.changes.get("remove", [])), set(self.changes.get("remove", [])) | set(self.changes.get("tags", {}))
        for one in root:
            if one.tag not in ("node", "way", "relation"): continue
            name = one.tag + "/" + one.get("id")
            unused.discard(name)
            if name in gone: continue
            tags = {t.get("k"): t.get("v") for t in one.iter("tag")}
            tags.update(self.changes.get("tags", {}).get(name, {}))
            tags = {k: v for k, v in tags.items() if v is not None}
            if tags: self.tags[name] = tags
            if one.tag == "node": self.nodes[one.get("id")] = (float(one.get("lon")), float(one.get("lat")))
            elif one.tag == "way": self.ways[name] = [n.get("ref") for n in one.iter("nd")]
            else: self.relations[name] = [(m.get("type") + "/" + m.get("ref"), m.get("role")) for m in one.iter("member")]
        drawn = dict(self.nodes)
        for name, at in self.changes.get("move", {}).items():
            if name[5:] in self.nodes: self.nodes[name[5:]] = tuple(at)
        # Lines as straighten.py makes them. Whoever joins such a street in its middle still does.
        shared, last = {}, max(map(int, self.nodes.keys() | {n for nodes in self.ways.values() for n in nodes}), default=0)   # A corner that the extract lacks has a number too
        for name, nodes in self.ways.items():
            if "highway" in self.tags.get(name, {}):
                for n in set(nodes): shared[n] = shared.get(n, 0) + 1
        for name, line in self.changes.get("lines", {}).items():
            if name not in self.ways: raise SystemExit("The map has no " + name)
            nodes, new = self.ways[name], []
            for at in line[1:-1]:
                last += 1
                new.append(str(last))
                self.nodes[str(last)] = tuple(at)
            joins = [n for n in nodes[1:-1] if n in self.nodes and (shared[n] > 1 or "highway" in self.tags.get("node/" + n, {}))]
            for n in joins:
                x, y = self.nodes[n]
                wide = math.cos(math.radians(y))
                whole = np.array([self.nodes.get(m, (x, y)) for m in (nodes[0], *new, nodes[-1])])
                a, d = whole[:-1], np.diff(whole, axis=0)
                scale = np.array([wide, 1.0])
                t = np.clip((((x, y) - a) * scale * d * scale).sum(1) / np.maximum(((d * scale) ** 2).sum(1), 1e-18), 0, 1)
                k = int(np.hypot(*(((a + t[:, None] * d) - (x, y)) * scale).T).argmin())
                self.nodes[n] = tuple((a[k] + t[k] * d[k]).tolist())
                # Where the line has a point there already, this is that point. Two in one place would end the road between them.
                same = np.hypot(*((whole[k:k + 2] - self.nodes[n]) * scale).T) < 2e-7
                if same[0] and k > 0 and new[k - 1] not in joins: new[k - 1] = n
                elif same[1] and k < len(new) and new[k] not in joins: new[k] = n
                else: new.insert(k, n)
            self.ways[name] = [nodes[0], *new, nodes[-1]]
        # A correction that hits nothing is a typing mistake or an older map.
        if unused: raise SystemExit("The map has no " + ", ".join(sorted(unused)))
        # A house whose outline somebody drew anew, corner by corner.
        for name, ring in self.changes.get("outlines", {}).items():
            if name not in self.ways: raise SystemExit("The map has no " + name)
            new = [str(last + 1 + i) for i in range(len(ring))]
            last += len(ring)
            self.nodes.update(zip(new, map(tuple, ring)))
            drawn.update(zip(new, map(tuple, ring)))
            self.ways[name] = [*new, new[0]]
        # Whole outlines that go so many metres east and south: `shift` for one drawn from a picture taken at an angle, `aside` for one that straighten.py took out of a road. Each gets
        # corners of its own, so that a neighbour or a fence that had one with it stays as it is, and two that go the same way stay joined. They go from where the map draws them: what `move` says of a corner is about the road there, or an older
        # way of saying `aside`. A road has no outline, and its joints would come apart.
        both, own, self.by = [self.changes.get(k, {}) for k in ("shift", "aside")], {}, {}
        for name in {**both[0], **both[1]}:
            if name not in self.ways: raise SystemExit("The map has no " + name)
            if "highway" in self.tags.get(name, {}): raise SystemExit(name + " is a road. `shift` and `aside` are for outlines")
            by = tuple(round(sum(one.get(name, (0, 0))[k] for one in both), 3) for k in (0, 1))
            for n in self.ways[name]:
                if (n, by) in own: continue
                last += 1
                own[n, by], self.by[str(last)] = str(last), by
                if n in drawn: self.nodes[str(last)] = drawn[n]
            self.ways[name] = [own[n, by] for n in self.ways[name]]
        # The query brings whole ways, also where they leave the box. What counts is where streets are.
        self.box = None
        # What the extract has only in part.
        self.broken = set()

    def place(self, box):
        south, west, north, east = box
        self.plane = Plane((south + north) / 2, (west + east) / 2)
        self.at = {k: self.plane.metres(*v) for k, v in self.nodes.items()}
        for n in self.by.keys() & self.at.keys(): self.at[n] = (self.at[n][0] + self.by[n][0], self.at[n][1] + self.by[n][1])
        a, b = self.plane.metres(west, north), self.plane.metres(east, south)
        self.box = shapely.box(a[0], a[1], b[0], b[1])
        # Where the town draws the ground. In open country that is less than the whole map.
        self.own = self.box

    def line(self, way):
        if any(n not in self.at for n in self.ways[way]): self.broken.add(way)
        return [self.at[n] for n in self.ways[way] if n in self.at]

    def area(self, name):
        """The polygon of a closed way or of a relation with holes, or None."""
        if name in self.ways:
            p = self.line(name)
            # Walls between the corners that are left would be made up.
            if len(p) < len(self.ways[name]): return None
            if len(p) < 4 or self.ways[name][0] != self.ways[name][-1]:
                # A path of its own may be a line. A house may not.
                if "building" in self.tags.get(name, {}): self.broken.add(name)
                return None
            shape = Polygon(p)
        else:
            rings = {"outer": [], "inner": []}
            for member, role in self.relations[name]:
                if member.startswith("way/") and member not in self.ways: self.broken.add(name)
                if member in self.ways and len(self.line(member)) < len(self.ways[member]): self.broken.add(name)
                elif member in self.ways and len(self.line(member)) > 1: rings["inner" if role == "inner" else "outer"].append(LineString(self.line(member)))
            made = {}
            for k, v in rings.items():
                whole, *rest = polygonize_full(unary_union(v)) if v else [shapely.GeometryCollection()]
                # A yard whose outline has a gap would silently be built over.
                if any(not r.is_empty for r in rest): self.broken.add(name)
                made[k] = unary_union([p.buffer(0) for p in whole.geoms])
            shape = made["outer"].difference(made["inner"])
        shape = shape if shape.is_valid else shape.buffer(0)
        return shape if shape.area > 1 else None

    def areas(self, wanted):
        """Every area that has one of the tags, written key=value or key."""
        found = []
        for name, tags in self.tags.items():
            if name.startswith("node/") or not any((w.split("=") + [None])[1] in (tags.get(w.split("=")[0]), None) and w.split("=")[0] in tags for w in wanted): continue
            shape = self.area(name)
            if shape: found.append((name, tags, shape))
        return found

    def over(self, way, ways):
        """Does it meet another of these ways that lies on the ground anywhere but at a point of the map that both have? That may be cut in two just below. Of what gives way to it nobody asks: see yields."""
        line = [self.at[n] for n in self.ways[way] if n in self.at]
        if len(line) < 2: return False
        line = LineString(line)
        for w in ways:
            tags = self.tags[w]
            if w == way or tags.get("tunnel", "no") != "no" or tags.get("layer", "0") != "0": continue
            if yields(tags.get("highway", "").removesuffix("_link"), self.tags[way].get("highway", "").removesuffix("_link")): continue
            spots = [self.at[n] for n in self.ways[w] if n in self.at]
            if len(spots) < 2: continue
            both = [self.at[n] for n in set(self.ways[way]) & set(self.ways[w]) if n in self.at]
            meet = line.intersection(LineString(spots))
            if both: meet = meet.difference(shapely.MultiPoint(both).buffer(0.01))
            if not meet.is_empty: return True
        return False

    def doubled(self):
        """Two points of a street in one place are one: a function that says which. All streets have to agree on it, or a junction falls apart."""
        streets = [nodes for w, nodes in self.ways.items() if "highway" in self.tags.get(w, {}) and self.tags[w].get("area") != "yes"]
        same, joins = {}, Counter(n for nodes in streets for n in set(nodes))
        def root(n):
            while n in same: n = same[n]
            return n
        for nodes in streets:
            for one, two in zip(nodes, nodes[1:]):
                if one not in self.at or two not in self.at or math.dist(self.at[one], self.at[two]) >= 0.05: continue
                # The one that others join stays, or else the first, but for the last one of a street.
                stays, goes = root(one), root(two)
                if joins[goes] > joins[stays] or joins[goes] == joins[stays] and two == nodes[-1]: stays, goes = goes, stays
                if stays != goes: same[goes] = stays
        return root

    def moved(self, side, path, country=False):
        """The streets alone at the anchor, corrections included, as a file for lanes.mjs."""
        lat, lon = ANCHOR[side]
        turn = math.degrees(1 / SPHERE)
        osm = ET.Element("osm", version="0.6")
        # A way goes on for kilometres. It ends where the map does.
        self.edge = set()
        spots, kept, extra = dict(self.at), {}, max(map(int, self.at), default=0)
        inside = lambda n: self.box.covers(Point(self.at[n]))
        one_ = self.doubled()
        # What stood at the other point of a pair stands at the one that is left.
        signs = {}
        for n in sorted(self.at, key=lambda n: one_(n) != n): signs[one_(n)] = {**self.tags.get("node/" + n, {}), **signs.get(one_(n), {})}
        for w in self.ways:
            if "highway" not in self.tags.get(w, {}) or self.tags[w].get("area") == "yes": continue
            runs, run, nodes = [], [], [one_(n) for n in self.ways[w]]
            if self.tags[w].get("oneway") in ("-1", "reverse"):
                nodes, self.tags[w] = nodes[::-1], turned(self.tags[w])
            nodes = [n for k, n in enumerate(nodes) if k == 0 or n != nodes[k - 1]]
            for one, two in zip(nodes, nodes[1:]):
                if one not in self.at or two not in self.at:
                    # No street where nobody knows how it goes on.
                    self.broken.add(w)
                    if len(run) > 1: runs.append(run)
                    run = []
                    continue
                both = LineString([self.at[one], self.at[two]]).intersection(self.box)
                if both.is_empty or both.geom_type != "LineString" or both.length < 0.05:
                    if len(run) > 1: runs.append(run)
                    run = []
                    continue
                if not run or not inside(one):
                    if len(run) > 1: runs.append(run)
                    run = [one]
                    if not inside(one):
                        extra += 1
                        run = [str(extra)]
                        spots[str(extra)] = both.coords[0]
                        self.edge.add(both.coords[0])
                if inside(two): run.append(two)
                else:
                    extra += 1
                    spots[str(extra)] = both.coords[-1]
                    self.edge.add(both.coords[-1])
                    runs.append(run + [str(extra)])
                    run = []
            if len(run) > 1: runs.append(run)
            kept[w] = runs
        used = {n for runs in kept.values() for run in runs for n in run}
        for n in sorted(used, key=int):
            x, z = spots[n]
            one = ET.SubElement(osm, "node", id=n, version="1", lat=f"{lat - z * turn:.10f}", lon=f"{lon + x * turn / math.cos(math.radians(lat)):.10f}")
            for k, v in signs.get(n, {}).items(): ET.SubElement(one, "tag", k=k, v=v)
        self.part, self.drawn, last = {}, {}, max((int(w[4:]) for w in self.ways), default=0)
        for w, runs in kept.items():
            tags = self.tags[w]
            # Whoever drew a bridge and forgot its layer: lanes.mjs would make it one road with those before and after it, and the ground would come up to all of it. Not where another
            # one passes below, though: a bridge over a road is left out here, and a road on a dam is better than none.
            if country and tags.get("bridge", "no") not in ("no", "abandoned") and "layer" not in tags and not self.over(w, kept): tags = {**tags, "layer": "1"}
            for k, run in enumerate(runs):
                last += bool(k)
                name = str(last) if k else w[4:]
                self.part[name] = w
                self.drawn[name] = [spots[n] for n in run]
                one = ET.SubElement(osm, "way", id=name, version="1")
                for n in run: ET.SubElement(one, "nd", ref=n)
                for t, v in tags.items(): ET.SubElement(one, "tag", k=t, v=v)
        # osm2streets fails on a map without height or width, so two short paths stand in its corners.
        self.ghosts, (x0, z0, x1, z1) = set(), self.box.buffer(200).bounds
        for x, z in ((x0, z0), (x1, z1)):
            last += 1
            self.ghosts.add(str(last))
            way = ET.Element("way", id=str(last), version="1")
            for k in range(2):
                extra += 1
                ET.SubElement(osm, "node", id=str(extra), version="1", lat=f"{lat - z * turn:.10f}", lon=f"{lon + (x + 9 * k) * turn / math.cos(math.radians(lat)):.10f}")
                ET.SubElement(way, "nd", ref=str(extra))
            ET.SubElement(way, "tag", k="highway", v="footway")
            osm.append(way)
        for r, members in self.relations.items():
            if self.tags.get(r, {}).get("type") != "restriction": continue
            one = ET.SubElement(osm, "relation", id=r[9:], version="1")
            for m, role in members:
                kind, ref = m.split("/")
                ET.SubElement(one, "member", type=kind, ref=one_(ref) if kind == "node" else ref, role=role)
            for k, v in self.tags[r].items(): ET.SubElement(one, "tag", k=k, v=v)
        ET.ElementTree(osm).write(path, encoding="utf-8", xml_declaration=True)


def turned(tags):
    """The same street drawn the other way."""
    swap = {"left": "right", "right": "left", "forward": "backward", "backward": "forward"}
    return {**{":".join(swap.get(part, part) for part in k.split(":")): v for k, v in tags.items()}, "oneway": "yes"}


def allowed(tags, lane):
    """Who may drive there."""
    chains = {"car": ("motorcar",), "motorcycle": ("motorcycle",), "bus": ("bus", "psv")}
    said = {who: next((tags[k] for k in (*first, "motor_vehicle", "vehicle", "access") if k in tags), "yes") for who, first in chains.items()}
    return [who for who in chains if said[who] not in ("no", "private") and (lane != "Bus" or who == "bus")]


# What painted arrows mean here.
ARROWS = {"left": "left", "slight_left": "left", "sharp_left": "left", "right": "right", "slight_right": "right", "sharp_right": "right", "reverse": "round", "through": "straight"}


def arrows(tags, on, count):
    """For each lane that way, from left to right, the turns painted on it, or None."""
    text = tags.get("turn:lanes:" + ("forward" if on else "backward"), tags.get("turn:lanes") if tags.get("oneway") == "yes" and on else None)
    found = [{ARROWS.get(a, "straight") for a in one.split(";") if a and a != "none"} or None for one in text.split("|")] if text else []
    return found if len(found) == count else [None] * count


def number(text):
    try: return float(str(text).replace(",", ".").removesuffix("m").strip())
    except ValueError: return None


def roof(shape, above, most):
    """How high a house stands in a laser survey of what is on the ground, or None if it does not tell: a house without cells of its own, one that was not there yet, or one below a wood."""
    high, (x0, z0), step = above["height"], above["at"], float(above["step"])
    # Cells at the wall are half ground.
    inner = shape.buffer(-0.35 * step)
    a, b, c, d = (inner if inner.area > 3 * step * step else shape).bounds
    i, j = (np.arange(max(math.ceil((low - o) / step), 0), min(math.floor((top - o) / step) + 1, n)) for low, top, o, n in ((a, c, x0, high.shape[1]), (b, d, z0, high.shape[0])))
    if not len(i) or not len(j): return None
    x, z = np.meshgrid(x0 + i * step, z0 + j * step)
    seen = high[np.ix_(j, i)][shapely.intersects_xy(inner if inner.area > 3 * step * step else shape, x, z)]
    up = seen[seen >= 2.0]
    # What the survey does not cover tells nothing, and is no proof of what it does.
    if len(up) < max(3, 0.4 * max(len(seen), (inner if inner.area > 3 * step * step else shape).area / step ** 2)): return None
    low, middle, top = np.quantile(up, [0.25, 0.5, 0.75])
    # A crown hangs over a part of it.
    said = float(low if top - low > 3 else middle)
    return said if said <= most else None


def buildings(town, rules, above=None):
    """Outline, height and where the height came from: the map, or else a laser survey, `above`, or else a guess that stays the same."""
    found = []
    for name, tags, shape in town.areas(["building"]):
        if tags["building"] in ("no", "roof") or not shape.intersects(town.box): continue
        if (number(tags.get("min_height")) or 0) > 2 or (number(tags.get("building:min_level")) or 0) >= 1: continue
        high, levels = number(tags.get("height")), number(tags.get("building:levels"))
        said = tags.get("height:from") or ("height" if high else "levels" if levels else "guess")
        if above is not None and said == "guess":
            seen = roof(shape, above, rules["storeys"][1] * rules["storey"] + 2.5)
            if seen: high, said = seen, "laser"
        if not high:
            if not levels:
                low, top = rules["small_storeys" if shape.area < rules["small_area"] else "storeys"]
                levels = random.Random(name).randint(low, top)
            high = levels * rules["storey"]
        found.append(dict(id=name, name=tags.get("name", ""), use=tags["building"], shape=shape, height=round(high, 2), known=said))
    found.sort(key=lambda b: b["id"])
    return found


def one_sided(tags):
    """Whether one drives there one way only, whichever."""
    return tags.get("oneway") in ("yes", "true", "1", "-1", "reverse")


def chained(parts):
    """Lines that go on into each other as one, whichever way each is drawn, or None if they do not. The first says which way it runs."""
    whole, rest = list(parts[0]), [list(p) for p in parts[1:]]
    while rest:
        for one in rest:
            if whole[-1] in (one[0], one[-1]): whole += (one if one[0] == whole[-1] else one[::-1])[1:]
            elif whole[0] in (one[0], one[-1]): whole = (one if one[-1] == whole[0] else one[::-1])[:-1] + whole
            else: continue
            rest.remove(one)
            break
        else: return None
    return whole


def exact(line, drawn):
    """The part of a way that a street between two junctions is made of, as the map has it: osm2streets leaves out corners until a bend lies half a metre beside itself. Whatever it has
    put together or moved stays as it came."""
    # Round a ring twice, so that a street may pass the place where its drawing begins.
    if drawn[0] == drawn[-1]: drawn = [*drawn, *drawn[1:]]
    whole, corners = LineString(drawn), np.array(drawn)
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(corners, axis=0).T))]
    # A road that meets itself is twice at the same spot. What is as long as the street is the street.
    from_, to = (along[np.hypot(*(corners - line.coords[k]).T) < 0.05] for k in (0, -1))
    pairs = [(abs(abs(a - b) - line.length), a, b) for a in from_ for b in to if abs(a - b) > 0.05]
    if not pairs: return line
    # A ring has the same length either way round. What passes the same places in the same order is it.
    parts = [shapely.ops.substring(whole, a, b) for _, a, b in sorted(pairs)[:8]]
    part = min(parts, key=lambda p: abs(p.length - line.length) + sum(p.interpolate(k, True).distance(line.interpolate(k, True)) for k in (0.25, 0.75)))
    if part.hausdorff_distance(line) > 4 or abs(part.length - line.length) > 1 + 0.05 * line.length: return line
    # The ends stay to the last bit, where others meet them.
    return LineString([line.coords[0], *part.simplify(0.03).coords[1:-1], line.coords[-1]])


class Road:
    """A street between two junctions. `line` runs from one to the other along the middle of what is driven on."""

    def __init__(self, town, rules, row, at):
        self.id, self.ends, self.layer = row["id"], (row["src_i"], row["dst_i"]), row["layer"]
        self.name, self.kind = row["name"] or "", row["highway_type"].removesuffix("_link")
        self.ways = sorted({town.part[str(w)] for w in row["osm_ids"]})
        self.tags = tags = town.tags.get(town.part[str(row["osm_ids"][0])], {})
        # Neither asphalt nor paint. A town has them only if its rules say so, open country always.
        self.loose = bool(rules["dirt_roads"] or rules["country"]) and tags.get("surface") in ("unpaved", "gravel", "fine_gravel", "compacted", "dirt", "earth", "ground", "grass", "sand", "mud", "pebblestone")
        self.line = LineString([at(p) for p in row["reference_line"]["pts"]])
        drawn = chained([town.drawn[str(w)] for w in row["osm_ids"]])
        if drawn: self.line = exact(self.line, drawn)
        said, widths = [(l["lt"] if isinstance(l["lt"], str) else next(iter(l["lt"])), l["dir"] != "Back") for l in row["lane_specs_ltr"]], rules["widths"]
        usual = lambda t: widths.get(self.kind, widths["Driving"]) if t == "Driving" else widths.get(t, 1.0)
        self.foot = all(t in FOOT | {"Sidewalk"} for t, _ in said)
        self.lanes = [] if self.foot else [[t, on, usual(t)] for t, on in said if t != "Sidewalk"]
        # Where the map is silent about it, a kind of street may be taken to have a strip to park on, on the near side of its first lane.
        if self.lanes and self.kind in rules.get("lay_by", []) and not any(l[0] == "Parking" for l in self.lanes) and not any(k.startswith("parking") for k in tags) and not (tags.get("width:carriageway") or tags.get("width")):
            near = -1 if self.lanes[-1][0] == "Driving" and self.lanes[-1][1] == (rules["side"] == "right" or self.lanes[0][1] == self.lanes[-1][1]) else 0
            if self.lanes[near][0] == "Driving": self.lanes.insert(len(self.lanes) if near else 0, ["Parking", self.lanes[near][1], usual("Parking")])
        real = number(tags.get("width:carriageway") or tags.get("width"))
        self.known = bool(real)
        if self.foot:
            self.half = (real or max(usual(t) for t, _ in said)) / 2
            self.walk = [0.0, 0.0]
            return
        if real:
            # Whoever measured it measured all of it, so every lane gets its share.
            total = sum(l[2] for l in self.lanes)
            for l in self.lanes: l[2] *= real / total
        self.half = sum(l[2] for l in self.lanes) / 2
        self.walk = []
        for end, side in ((0, "left"), (-1, "right")):
            there = said[end][0] == "Sidewalk"
            measured = next((number(tags[k]) for k in (f"sidewalk:{side}:width", "sidewalk:both:width", "sidewalk:width") if number(tags.get(k))), None)
            self.walk.append((measured or widths["Sidewalk"]) if there else 0.0)

    def strip(self, half): return self.line.buffer(half, cap_style="flat", join_style="mitre", mitre_limit=2.0)

    def taper(self, k, half, extra=0.0):
        """From another width at one end to its own, over eight times the difference."""
        line = self.line if k == 0 else self.line.reverse()
        long = min(8 * abs(half - self.half), line.length)
        wide = lambda s: half + (self.half - half) * s / long + extra
        s = np.linspace(0, long, 9)
        edge = lambda q, by: line.interpolate(q).coords[0] + by * np.array(self.across(line, q))
        return Polygon([edge(q, wide(q)) for q in s] + [edge(q, -wide(q)) for q in s[::-1]]).buffer(0)

    @staticmethod
    def across(line, s):
        a, b = (np.array(line.interpolate(max(min(s + d, line.length), 0.0)).coords[0]) for d in (-0.05, 0.05))
        return np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))

    def side(self, k):
        """The pavement on the left or on the right. z points south, so the left of the line is its negative side."""
        wide = (self.half + self.walk[k]) * (-1 if k == 0 else 1)
        return self.line.buffer(wide, cap_style="flat", join_style="mitre", mitre_limit=2.0, single_sided=True)

    def within(self):
        """The part between the junctions."""
        a, b = self.trim
        return shapely.ops.substring(self.line, a, max(self.line.length - b, a + 0.05))


def yields(low, high):
    """In open country a road goes on over its bridge, and what leads below it ends there: a path below any road, a drive or a track below one that leads somewhere."""
    return high in RANK and (low in TRODDEN or low in DRIVES and high not in DRIVES)


def beneath(bridge, road):
    """Does a street pass below a bridge? One that touches its end does not: it joins there, or runs along the bank, however the map's lines happen to cross."""
    # Or it is one of several that meet right below the deck, and need not get to the other side.
    far = min(bridge.half + road.half, bridge.line.length / 3)
    if any(bridge.line.distance(p) < 0.05 and far < bridge.line.project(p) < bridge.line.length - far for p in (Point(road.line.coords[k]) for k in (0, -1))): return True
    if not bridge.line.crosses(road.line): return False
    met, end = bridge.line.intersection(road.line), bridge.half + road.half
    spots = [bridge.line.project(Point(p)) for part in getattr(met, "geoms", [met]) for p in part.coords]
    # One that goes on beyond both sides of the deck joins nothing there. It passes below as near to the end as it finds room.
    if all(bridge.line.distance(Point(road.line.coords[k])) > end for k in (0, -1)): end = road.half
    # Of a short bridge something has to be left between its ends.
    end = min(end, bridge.line.length / 3)
    return any(end < s < bridge.line.length - end for s in spots)


def stranded(roads):
    """Where a way was cut below a bridge, one-way roads may lead to its end and nowhere on. They go as well, until everybody who gets to a junction gets away again."""
    # Only lanes for cars, and only where they may drive: neither a cycle lane against the traffic nor a private drive leads anybody out.
    ways = lambda r: {on for kind, on, _ in r.lanes if kind in ("Driving", "Bus") and allowed(r.tags, kind)}
    # A road lets one leave a junction at its end `k` if a lane begins there, and brings one there if a lane ends there.
    leaves, comes = lambda r, k: (k == 0) in ways(r), lambda r, k: (k == 1) in ways(r)
    cut = {i for r in roads if r.layer < 0 and "bridge" not in r.tags for i in r.ends}
    while True:
        here = [r for r in roads if r.layer == 0 and not r.foot]
        lost = [r for r in here if "bridge" not in r.tags for k in (0, 1) if r.ends[k] in cut and comes(r, k) and not any(leaves(o, q) for o in here for q in (0, 1) if o.ends[q] == r.ends[k])]
        if not lost: return
        for r in lost:
            r.layer = -1
            cut |= set(r.ends)


def lanes(town, rules):
    """Streets and junctions: { roads, junctions }."""
    side = rules["side"]
    if side not in ANCHOR: raise SystemExit("Say on which side they drive: \"side\": \"right\" or \"left\" in the rules")
    with tempfile.TemporaryDirectory() as work:
        town.moved(side, Path(work) / "map.osm", bool(rules["country"]))
        done = subprocess.run(["node", HERE / "lanes.mjs", Path(work) / "map.osm", Path(work) / "out.json", *([] if rules["guess_pavements"] else ["tagged"])], capture_output=True, text=True)
        if done.returncode: raise SystemExit(done.stderr.strip() or "node failed")
        made = json.loads((Path(work) / "out.json").read_text())
    net = made["network"]
    if net["config"]["driving_side"].lower() != side: raise SystemExit("osm2streets took the other side of the road")
    lat, lon = ANCHOR[side]
    turn = math.degrees(1 / SPHERE)
    grow = math.cos(math.radians(lat)) / turn
    # The network counts tenths of a millimetre from a corner of its own. Junctions are in both.
    corner = {f["properties"]["id"]: f["geometry"]["coordinates"][0][0] for f in made["plain"]}
    here = {i: j["polygon"]["rings"][0]["pts"][0] for i, j in net["intersections"] if i in corner and j["polygon"]["rings"]}
    ids = sorted(here)
    own = np.array([(here[i]["x"], here[i]["y"]) for i in ids], float)
    ours = np.array([((corner[i][0] - lon) * grow, (lat - corner[i][1]) / turn) for i in ids])
    fit = [np.polyfit(own[:, k], ours[:, k], 1) for k in (0, 1)]
    off = max(np.abs(np.polyval(fit[k], own[:, k]) - ours[:, k]).max() for k in (0, 1))
    if off > 0.005: raise SystemExit(f"The lanes lie {off:.3f} m beside the map")
    at = lambda p: (float(np.polyval(fit[0], p["x"])), float(np.polyval(fit[1], p["y"])))
    roads = [Road(town, rules, row, at) for _, row in net["roads"] if str(row["osm_ids"][0]) not in town.ghosts]
    if not roads: raise SystemExit("There is no street on this map")
    # A bridge over water alone lies as high as the streets it joins. One over a street would need a second storey of ground.
    below = [r for r in roads if r.layer == 0]
    for r in roads:
        if r.layer <= 0 or "bridge" not in r.tags: continue
        under = [o for o in below if beneath(r, o)]
        # What gives way to it ends at the last place where it meets another one.
        if not under or rules["country"] and all(yields(o.kind, r.kind) for o in under):
            r.layer = 0
            for o in under: o.layer = -1
    if rules["country"]: stranded(roads)
    skipped = sorted({w for r in roads if r.layer != 0 for w in r.ways})
    roads = {r.id: r for r in roads if r.layer == 0 and r.line.length > 0.2}
    junctions = {i: dict(id=i, control=j["control"], movements=j["movements"], roads=[r for r in j["roads"] if r in roads]) for i, j in net["intersections"]}
    for road in roads.values(): road.trim = [0.0, 0.0]
    for i, j in junctions.items():
        ends = [(roads[r], k) for r in j["roads"] for k in (0, 1) if roads[r].ends[k] == i and not roads[r].foot]
        if not ends: continue
        points = shapely.MultiPoint([r.line.coords[-k] for r, k in ends])
        j["reach"] = max(r.half for r, _ in ends)
        # Where streets were drawn close together, one junction spans them.
        j["middle"] = only(points.convex_hull.buffer(min(r.half for r, _ in ends)))
        for road, k in ends:
            others = [r.strip(r.half) for r, q in ends if (r.id, q) != (road.id, k)]
            if not others: continue
            line = road.line if k == 0 else road.line.reverse()
            near = shapely.ops.substring(line, 0, min(line.length, 40.0))
            meets = near.buffer(road.half * 0.9, cap_style="flat").intersection(join(others + [j["middle"]]))
            far = max((near.project(Point(p)) for q in polygons(meets) for p in q.exterior.coords), default=0.0)
            if len(ends) > 2: far += rules["stand_back"]
            road.trim[k] = min(far, line.length * 0.45)
    # Two halves of a wide road cross another one in what is a single junction to whoever drives there.
    group = {i: i for i in junctions}
    def root(i):
        while group[i] != i: i = group[i]
        return i
    many = {i for i, j in junctions.items() if sum(not roads[r].foot for r in j["roads"]) > 2}
    for road in roads.values():
        road.inner = not road.foot and road.ends[0] != road.ends[1] and set(road.ends) <= many and road.line.length - sum(road.trim) < rules["between"]
        if road.inner: group[root(road.ends[0])] = root(road.ends[1])
    for i, j in junctions.items(): j["group"] = root(i)
    return dict(roads=roads, junctions=junctions, skipped=skipped)


# Half of a family car, its body and the distance of its axles, for the room that it needs round a corner.
BODY, AXLES = 2.375, 1.445
# What it wants from wall to wall, with a hand's breadth on either side.
CAR = 2.25


def swept(before, points, after, houses):
    """How wide a car may be that goes along there: its body cuts a corner that the line itself goes round."""
    if houses is None: return 9.0
    whole = np.concatenate([before, points, after])
    whole = whole[np.r_[True, np.hypot(*np.diff(whole, axis=0).T) > 1e-6]]
    line, inner = LineString(whole), LineString(points)
    start = LineString(np.concatenate([before, points[:1]])).length if len(before) else 0.0
    # Where the lanes beside it are longer than the car, it is measured from its first touch to its last.
    middle = np.arange(max(start - BODY, 0.0), min(start + inner.length + BODY, line.length) + 0.25, 0.25)
    def at(s):
        out = shapely.get_coordinates(shapely.line_interpolate_point(line, np.clip(s, 0, line.length)))
        first, last = heading(whole, 0), heading(whole, -1)
        return out + np.minimum(s, 0)[:, None] * first + np.maximum(s - line.length, 0)[:, None] * last
    front, back = at(middle + AXLES), at(middle - AXLES)
    way = (front - back) / np.maximum(np.hypot(*(front - back).T), 1e-6)[:, None]
    centre = (front + back) / 2
    bodies = shapely.linestrings(np.stack([centre - way * BODY, centre + way * BODY], axis=1))
    near = houses.query_nearest(bodies, max_distance=4.5, return_distance=True, all_matches=False)[1]
    return round(min(near.min() if len(near) else 4.5, 4.5) * 2, 2)


def curve(a, along, b, on, n=12, early=0.39, late=0.39):
    """From a in one direction to b in another."""
    far = np.hypot(*(b - a))
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * (a + along * early * far) + 3 * (1 - t) * t * t * (b - on * late * far) + t ** 3 * b


def network(town, made, rules, solid):
    """Lanes with a direction, and the ways from one to the next across a junction."""
    side = 1 if rules["side"] == "right" else -1
    rows, ends, starts = [], {}, {}
    houses = None if solid.is_empty else STRtree(list(polygons(solid)))
    for r, road in sorted(made["roads"].items()):
        if road.foot: continue
        road.drawn = []
        middle = road.within()
        limit = number(str(road.tags.get("maxspeed", "")).removesuffix("mph"))
        if limit and "mph" in road.tags["maxspeed"]: limit *= 1.609344
        left = 0.0
        # Lanes are listed from the left of the drawn line, arrows from the left of whoever drives.
        painted = {way: iter(arrows(road.tags, way, sum(k in ("Driving", "Bus") and o == way for k, o, _ in road.lanes))[::1 if way else -1]) for way in (True, False)}
        for kind, on, wide in road.lanes:
            shift, left = left + wide / 2 - road.half, left + wide
            # Positive to the right of the drawn line, as z points south.
            line = middle.offset_curve(shift) if abs(shift) > 0.01 else middle
            line = max(polygonless(line), key=lambda l: l.length)
            road.drawn.append((kind, on, wide, shift, line))
            if kind not in ("Driving", "Bus"): continue
            arrow, who = next(painted[on]), allowed(road.tags, kind)
            if line.length < 0.02 or not who: continue
            points = np.array(line.simplify(0.02).coords)
            if not on: points = points[::-1]
            i, o = (road.ends[1], road.ends[0]) if on else (road.ends[0], road.ends[1])
            row = dict(id=len(rows), points=points, width=round(wide, 2), speed=round((limit or rules["speeds"].get(road.kind, 30)) / 3.6, 2),
                       road=r, to=i, on=on, name=road.name, kind=road.kind, order=shift if on else -shift, rank=len(RANK) - RANK.index(road.kind) if road.kind in RANK else 0, who=who, arrow=arrow, next=[])
            path = LineString(points)
            row["clear"] = round(min((path.distance(houses.geometries[k]) for k in houses.query(path, "dwithin", 9.0)), default=9.0) * 2, 2) if houses else 9.0
            row["swept"] = swept(points[:0], points, points[:0], houses)
            rows.append(row)
            ends.setdefault(i, {}).setdefault(r, []).append(row)
            starts.setdefault(o, {}).setdefault(r, []).append(row)
    lanes_, groups, steps = len(rows), {}, {}
    # Where the map ends, traffic comes and goes.
    edge = shapely.MultiPoint(sorted(town.edge)) if town.edge else None
    for row in rows:
        road = made["roads"][row["road"]]
        row["enter"], row["leave"] = (edge is not None and edge.distance(Point(p)) < road.half + 1.0 for p in (row["points"][0], row["points"][-1]))
    for i, junction in sorted(made["junctions"].items()):
        come, go = ends.get(i, {}), starts.get(i, {})
        groups.setdefault(junction["group"], []).append(junction)
        pairs = [(a, b) for a, b in junction["movements"] if a in come and b in go]
        # Whoever cannot go on turns round.
        back = [(r, r) for r in sorted(come) if r in go and not any(a == r for a, _ in pairs) and not come[r][0]["leave"]]
        def lead(a, b, arrows_too):
            ins, outs = sorted(come[a], key=lambda l: l["order"]), sorted(go[b], key=lambda l: l["order"])
            turn = turning(ins[0], outs[0]) if (a, b) not in back else "round"
            # Of several lanes with arrows, those that point there. The next road takes them side by side.
            meant = [l for l in ins if l["arrow"] and turn in l["arrow"]] if arrows_too else []
            use, n, m = meant or ins, len(meant or ins), len(outs)
            if turn == "straight": return {(use[min(k * n // m, n - 1)]["id"], outs[k]["id"]) for k in range(m)} | {(use[k]["id"], outs[min(k, m - 1)]["id"]) for k in range(n)}
            if turn == "right": return {(l["id"], outs[max(k - n + m, 0)]["id"]) for k, l in enumerate(use) if meant or k == n - 1}
            return {(l["id"], outs[min(k, m - 1)]["id"]) for k, l in enumerate(use) if meant or k == 0}
        ways = [(one, two, (a, b) in back) for a, b in pairs + back for one, two in sorted(lead(a, b, True))]
        # A lane whose arrow leads nowhere on this map goes where it would without one.
        some = {one for one, _, _ in ways}
        ways += [(one, two, (a, b) in back) for a, b in pairs + back for one, two in sorted(lead(a, b, False)) if one not in some]
        for one, two, around in ways: steps.setdefault(one, []).append((two, around))
    inner = {row["id"] for row in rows if made["roads"][row["road"]].inner}
    def through(one):
        """Every lane outside that can be reached across the junction, over at most six pieces inside it."""
        found, seen, front = set(), {one}, [one]
        for _ in range(7):
            on = [step for here in front for step in steps.get(here, [])]
            found |= {(two, back) for two, back in on if two not in inner}
            front = sorted({two for two, _ in on if two in inner} - seen)
            seen |= set(front)
        return found
    bound = {}
    for row in rows[:lanes_]:
        if row["id"] not in inner: bound.setdefault(row["to"], []).append(row)
    for g, parts in sorted(groups.items()):
        ids = {j["id"] for j in parts}
        lit = any(j["control"] == "Signalled" for j in parts)
        ins = sorted((row for i in ids for row in bound.get(i, [])), key=lambda row: row["id"])
        axis = None
        for first in ins:
            ways = dict(sorted(through(first["id"]), reverse=True))
            # Back the way one came only if there is no other.
            back = {two for two in ways if ways[two] or (len(parts) > 1 and turning(first, rows[two]) == "round")}
            if len(back) < len(ways): ways = {two: False for two in sorted(ways) if two not in back}
            if first["arrow"]:
                meant = {two: v for two, v in ways.items() if ("round" if v else turning(first, rows[two])) in first["arrow"]}
                # Arrows that lead nowhere were painted for a street that is not on this map.
                ways = meant or ways
            d0 = heading(first["points"], -1)
            if axis is None: axis = math.atan2(d0[1], d0[0])
            # The two roads of a phase of the lights face each other.
            phase = int(abs(math.sin(math.atan2(d0[1], d0[0]) - axis)) > 0.7) if lit and len(ins) > 1 else -1
            for two, around in ways.items():
                second = rows[two]
                turn = "round" if around else turning(first, second)
                a, b = first["points"][-1], second["points"][0]
                points = around_end(a, d0, b, side) if around else curve(a, d0, b, heading(second["points"], 0))
                if np.hypot(*np.diff(points, axis=0).T).sum() < 0.05: points = np.array([a, a + d0 * 0.05])
                room = swept(first["points"], points, second["points"], houses)
                if room < CAR and not around:
                    # Tight, so wide out before the corner or late behind it, as drivers do.
                    for early, late in ((0.6, 0.39), (0.39, 0.6), (0.6, 0.6), (0.8, 0.3), (0.3, 0.8), (0.8, 0.8), (0.2, 0.2)):
                        other = curve(a, d0, b, heading(second["points"], 0), early=early, late=late)
                        more = swept(first["points"], other, second["points"], houses)
                        if more > room: room, points = more, other
                # Across the oncoming side one gives way to those who go on.
                yields = first["rank"] - (0.5 if turn in ("round", "left" if side > 0 else "right") else 0.25 if turn != "straight" else 0)
                # Nobody on an open road slows down for a farm track.
                past = rules.get("country") and not lit and first["rank"] == second["rank"] and first["kind"] == second["kind"] and all(row["rank"] < first["rank"] or heading(row["points"], -1) @ d0 < -0.8 for row in ins if row["road"] not in (first["road"], second["road"]))
                rows.append(dict(id=len(rows), points=points, width=min(first["width"], second["width"]), speed=min(first["speed"], second["speed"], (99.0 if past else 14.0) if turn == "straight" else 2.5 if around else 6.0),
                                 name="", kind=first["kind"], junction=g, turn=turn, rank=yields, phase=phase, next=[two], cross=[], clear=round(min(LineString(points).distance(solid), 4.5) * 2, 2) if houses is not None else 9.0, swept=room, who=[w for w in first["who"] if w in second["who"]], **{"from": first["id"]}))
                first["next"].append(rows[-1]["id"])
    across = {}
    for row in rows[lanes_:]: across.setdefault(row["junction"], []).append(row)
    for there in across.values():
        for k, a in enumerate(there):
            for b in there[k + 1:]:
                near = (a["width"] + b["width"]) * 0.42
                if LineString(a["points"]).distance(LineString(b["points"])) < near if a["from"] != b["from"] else meets_again(a["points"], b["points"], near):
                    a["cross"].append(b["id"])
                    b["cross"].append(a["id"])
    # Where somebody of the same rank goes straight across, nobody keeps the speed of the open road.
    for row in rows[lanes_:]:
        if row["turn"] == "straight" and any(rows[k]["turn"] == "straight" and rows[k]["rank"] >= row["rank"] for k in row["cross"]): row["speed"] = min(row["speed"], 14.0)
    for row in rows[:lanes_]: row.pop("order"), row.pop("to"), row.pop("arrow")
    # The pieces inside a junction are part of its turns now.
    kept = [row for row in rows if row["id"] not in inner]
    new = {row["id"]: k for k, row in enumerate(kept)}
    for row in kept:
        row["id"], row["next"] = new[row["id"]], [new[n] for n in row["next"]]
        if "from" in row: row["from"], row["cross"] = new[row["from"]], [new[c] for c in row["cross"]]
    return kept


def meets_again(a, b, near):
    """Whether two ways that begin as one part and come together again further on, as they can in a wide junction."""
    one, two = LineString(a), LineString(b)
    parted = False
    for s in np.arange(0.0, one.length + 0.5, 0.5):
        away = one.interpolate(s).distance(two)
        if parted and away < near: return True
        parted = parted or away > near * 1.3
    return False


def pull_back(made, rows):
    """Moves stop lines out of the way of those who turn across them. Says whether any had to move."""
    lanes_, turns, moved = [r for r in rows if "junction" not in r], {}, False
    for t in rows:
        if "junction" in t: turns.setdefault(t["junction"], []).append(t)
    far = {}
    for lane in lanes_:
        road, line = made["roads"][lane["road"]], LineString(lane["points"])
        for end in (0, 1):
            joint = made["junctions"][road.ends[1] if (end == 1) == lane["on"] else road.ends[0]]["group"]
            for t in turns.get(joint, []):
                if lane["id"] in (t["from"], t["next"][0]) or lane["road"] in (rows[t["from"]]["road"], rows[t["next"][0]]["road"]): continue
                over = LineString(t["points"]).buffer((t["width"] + lane["width"]) * 0.4).intersection(line)
                if over.is_empty: continue
                deep = max(line.project(Point(p)) if end == 0 else line.length - line.project(Point(p)) for q in polygonless(over) for p in q.coords)
                key = (road.id, 1 if (end == 1) == lane["on"] else 0)
                if deep > 0.3: far[key] = max(far.get(key, 0), deep)
    for (r, k), deep in sorted(far.items()):
        road = made["roads"][r]
        room = road.line.length - sum(road.trim) - 0.5
        if min(deep, room) > 0.3:
            road.trim[k] += min(deep, room)
            moved = True
    return moved


def narrow(rows):
    """Streets drawn closer together than their lanes are wide, as the two halves of an avenue often are: who drives there brushes the others."""
    drive = [r for r in rows if "junction" not in r and r["width"] > 2]
    lines = [LineString(r["points"]) for r in drive]
    found = {}
    for i, k in zip(*STRtree(lines).query(lines, predicate="dwithin", distance=3.5)) if lines else ():
        a, b = drive[i], drive[k]
        if i >= k or a["road"] == b["road"]: continue
        want = (a["width"] + b["width"]) / 2
        beside = lines[i].intersection(lines[k].buffer(want - 0.4, cap_style="flat")).length
        if beside > 5: found[tuple(sorted((a["road"], b["road"])))] = dict(names=sorted({a["name"], b["name"]}), metres=round(beside), apart=round(lines[i].distance(lines[k]), 1), want=round(want, 1))
    return list(found.values())


def turning(first, second):
    a, b = heading(first["points"], -1), heading(second["points"], 0)
    angle = math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b))
    return "straight" if abs(angle) < 35 else "round" if abs(angle) > 150 else "right" if angle > 0 else "left"


def polygonless(line): return list(line.geoms) if hasattr(line, "geoms") else [line]


def heading(points, end):
    d = points[1] - points[0] if end == 0 else points[-1] - points[-2]
    return d / np.hypot(*d)


def around_end(a, along, b, side):
    """Round the end of a street and back: a loop as wide as the lanes are apart, or a turn on the spot."""
    middle, across = (a + b) / 2, a - b
    r = max(np.hypot(*across) / 2, 0.3)
    out = across / (2 * r) if np.hypot(*across) > 0.1 else np.array([-along[1], along[0]]) * side
    t = np.linspace(0, math.pi, 13)[:, None]
    return middle + out * r * np.cos(t) + along * r * np.sin(t)
