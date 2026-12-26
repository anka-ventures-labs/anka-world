"""Plain bridges of a road without measuring each: python3 -m tools.streets.crossings PLAN.json FOLDER

The map knows where a road goes over a bridge, the National Bridge Inventory of the USA (public domain, every bridge from 6 metres on) its year, kind, spans, length and widths, and the laser
survey how high the deck lies over the ground. Out of these comes a plan for bridge.py for each, FOLDER/WAY_bridge.json, and the heights of the deck go into the map's corrections, so
that build.py leaves the ground below as it is. Do this after straighten.py and before build.py.

  map        the folder that fetch.py filled
  changes    the map's corrections, map/changes.json: read, and written with `heights` and `decks`
  heights    the ground, map/heights.npz, in which a survey has left the bridges out
  above      how high things stand on it, made by measuring/ground.py out of a laser survey, as for landscape/growth.py. Without it a deck runs straight from bank to bank
  roads      which `highway` values, ["primary"]
  inventory  a file with the inventory's rows. It is fetched if it is not there

Where the map has a bridge end over the slope below its bank, as many a line drawn from the air does, it is made longer along the road, up to 25 m, and the road shorter: that goes into the corrections as well,
as `lines` and `move`. Otherwise the road would dive down that slope and come up again.

A bridge with a plan of its own that names its way stays with that one: *_bridge.json in FOLDER without "made". So do arches, trusses and hanging bridges, which are named for you to
measure: nobody would know Bixby Creek Bridge by its number of spans. What is reckoned and not known says every plan in `about`: the depth of beams from their span, which span is the
long one (over the lowest ground), columns and railings from the year.
"""
import json
import math
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import shapely.ops
from shapely.geometry import LineString, Point

from .town import Map

SERVICE = "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0/query"
FIELDS = {"number": "STRUCTURE_NUMBER_008", "over": "FEATURES_DESC_006A", "carries": "FACILITY_CARRIED_007", "where": "LOCATION_009", "year": "YEAR_BUILT_027", "stuff": "STRUCTURE_KIND_043A",
    "kind": "STRUCTURE_TYPE_043B", "spans": "MAIN_UNIT_SPANS_045", "more": "APPR_SPANS_046", "span": "MAX_SPAN_LEN_MT_048", "long": "STRUCTURE_LEN_MT_049", "road": "ROADWAY_WIDTH_MT_051",
    "deck": "DECK_WIDTH_MT_052"}
MADE = "atum-world tools/streets/crossings"
# The kinds of its item 43B that are a deck on beams, and how deep one is for its span. A slab has none.
KINDS = {"01": ("slab", 1 / 22), "02": ("beams", 1 / 20), "03": ("beams", 1 / 20), "04": ("tee beams", 1 / 15), "05": ("a box of beams", 1 / 22), "06": ("a box of beams", 1 / 22), "22": ("tee beams", 1 / 18)}
STEP = 1.0
# How far from the end that the map gives it a bridge may have its bank, and how steep no road is.
REACH, STEEP = 25, 0.2


def inventory(box):
    """Its rows in a box, west, south, east, north in degrees."""
    ask = {"where": "1=1", "geometry": ",".join(map(str, box)), "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326, "outFields": ",".join(FIELDS.values()), "f": "json"}
    with urllib.request.urlopen(urllib.request.Request(SERVICE + "?" + urllib.parse.urlencode(ask), headers={"User-Agent": "Atum World map tool"}), timeout=60) as got: said = json.load(got)
    if "features" not in said: raise SystemExit(f"The bridge inventory says {said}")
    return [{"at": [round(f["geometry"]["x"], 7), round(f["geometry"]["y"], 7)], **{k: f["attributes"][v] for k, v in FIELDS.items()}} for f in said["features"]]


class Grid:
    def __init__(self, path):
        with np.load(path) as d: self.y, self.at, self.step = d["height"].astype(float), d["at"], float(d["step"])

    def __call__(self, p):
        from scipy import ndimage
        return ndimage.map_coordinates(self.y, [(p[:, 1] - self.at[1]) / self.step, (p[:, 0] - self.at[0]) / self.step], order=1, mode="nearest")


def along(line):
    s = np.linspace(0, line.length, max(round(line.length / STEP), 2) + 1)
    return s, np.array([line.interpolate(v).coords[0][:2] for v in s])


def short(line, ground):
    """How many metres of a road, from the end of a bridge on, still hang over the slope below the bank. 0 if it ends on one, None if there is none as far as it is looked for."""
    long = min(int(line.length), REACH + 8)
    g = ground(np.array([line.interpolate(t).coords[0][:2] for t in range(long + 1)]))
    for t in range(long - 7):
        # Eight metres like a road, and the first of them as high as the others say. At the rim of a bank the ground of a survey is already rounded off.
        bend = np.polyfit(np.arange(2, 9), g[t + 2:t + 9], 1)
        if abs(bend[0]) < STEEP and np.abs(g[t + 2:t + 9] - g[t:t + 7]).max() / 2 < STEEP + 0.05 and bend[1] - g[t] < 0.12: return t
    return None


def reaching(town, ways, ground):
    """The lines of these bridges and of the roads that they join, from bank to bank: what goes into `lines` and `move` of the corrections, and what there is to say."""
    joined = {}
    for w, nodes in town.ways.items():
        if "highway" in town.tags.get(w, {}):
            for n in set(nodes): joined.setdefault(n, set()).add(w)
    lines, moved, told = {}, {}, []
    spots = lambda w: lines.get(w) or [tuple(town.at[n]) for n in town.ways[w]]
    def plain(w, node):
        """On the ground, and with this end."""
        nodes, tags = town.ways[w], town.tags[w]
        return nodes[0] != nodes[-1] and node in (nodes[0], nodes[-1]) and tags.get("bridge", "no") == "no" and tags.get("tunnel", "no") == "no" and all(n in town.at for n in nodes)
    for way in ways:
        for k in (0, -1):
            node = town.ways[way][k]
            others = joined[node] - {way}
            if len(others) != 1: continue
            other = others.pop()
            nodes = town.ways[other]
            if not plain(other, node) or any(n not in town.at for n in town.ways[way]): continue
            line = LineString(spots(other) if node == nodes[0] else spots(other)[::-1])
            # Maps cut roads into short pieces, and a bank is known by the road beyond it.
            ahead, last, far = list(line.coords), other, nodes[-1] if node == nodes[0] else nodes[0]
            while LineString(ahead).length < REACH + 8:
                # Past a side road as well.
                more = [w for w in joined[far] - {last, way} if town.tags[w]["highway"] == town.tags[other]["highway"] and plain(w, far)]
                if len(more) != 1: break
                more = more[0]
                on = town.ways[more]
                ahead += (spots(more) if on[0] == far else spots(more)[::-1])[1:]
                last, far = more, on[-1] if on[0] == far else on[0]
            by = short(LineString(ahead), ground)
            if by is None: told.append(f"{way}: no bank within {REACH} m of its {'first' if k == 0 else 'last'} end")
            if not by: continue
            # Another road that joins there would have to join the bridge.
            if by > line.length - 1 or any(len(joined[n]) > 1 and line.project(Point(town.at[n])) < by + 1 for n in nodes if n != node) or other in town.changes.get("heights", {}):
                told.append(f"{way}: its bank is {by} m further, but another road joins before that")
                continue
            part, rest = (list(shapely.ops.substring(line, *span).coords) for span in ((0, by), (by, line.length)))
            lines[other] = rest if node == nodes[0] else rest[::-1]
            lines[way] = part[::-1] + spots(way)[1:] if k == 0 else spots(way)[:-1] + part
            moved[node] = part[-1]
            told.append(f"{way}: {by} m longer, up to its bank")
    degrees = lambda q: [round(town.plane.lon + q[0] / town.plane.east, 8), round(town.plane.lat - q[1] / town.plane.north, 8)]
    return {w: [degrees(q) for q in line] for w, line in lines.items()}, {"node/" + n: degrees(q) for n, q in moved.items()}, told


def deck(line, ground, above, long):
    """Where a bridge begins and ends on its line, and the height of its road at every metre of it. None if nothing is below."""
    s, p = along(line)
    low = ground(p)
    # As high as whatever lies on the ground there, seen from the air: the road, if it is the same for a while.
    a, b = low[0], low[-1]
    high = np.interp(s, [0, line.length], [a, b])
    if above:
        side = np.column_stack([-np.gradient(p[:, 1]), np.gradient(p[:, 0])])
        side /= np.maximum(np.hypot(*side.T), 1e-9)[:, None]
        seen = np.median([ground(p + side * o) + above(p + side * o) for o in (-2.0, 0.0, 2.0)], axis=0)
        fit, off = np.ones(len(s), bool), np.full(len(s), np.inf)
        # A smooth line through it. Trees that lean over it and cars are left out again and again.
        for _ in range(6):
            # A bridge of six metres has seven places.
            if fit.sum() < 6: break
            bend = np.polyfit(s[fit] - s.mean(), seen[fit], 2)
            off = seen - np.polyval(bend, s - s.mean())
            fit = np.abs(off) < max(0.15, 1.5 * np.median(np.abs(off[fit])))
        if fit.sum() >= 0.5 * len(s) and np.abs(off[fit]).max() < 0.6: high = np.polyval(bend, s - s.mean())
    gap = np.maximum(high - low, 0)
    if gap.max() < 1.0: return None
    if long and long < line.length:
        n = round(long / STEP)
        k = int(np.convolve(gap, np.ones(n + 1), "valid").argmax()) if n < len(s) else 0
        ends = (s[k], s[min(k + n, len(s) - 1)])
    else:
        open_ = np.flatnonzero(gap > 0.6)
        ends = (s[max(open_[0] - 1, 0)], s[min(open_[-1] + 1, len(s) - 1)])
    # Where it begins at the end of its line the road before it lies on the ground, and they meet.
    for end, at, way in ((ends[0], 0, 1), (ends[1], -1, -1)):
        if abs(end - s[at]) < 3: high = high + (low[at] - high[at]) * np.clip(1 - (s - s[at]) * way / 12, 0, 1)
    # On the banks the road lies on the ground.
    out = np.where(((s >= ends[0]) & (s <= ends[1])) | (gap > 0.6), high, low)
    for end, way in ((ends[0], -1), (ends[1], 1)):
        d = (s - end) * way
        near = (d >= 0) & (d < 12) & (gap <= 0.6)
        out[near] = high[near] + (low[near] - high[near]) * d[near] / 12
    return ends, s, p, out, gap


def layout(row, ends, s, gap):
    """Where its columns stand: the longest span over the lowest ground, the others alike."""
    a, b = ends
    many, longest = max(int(row["spans"] or 1) + int(row["more"] or 0), 1), float(row["span"] or 0)
    if many == 1: return []
    if longest * many <= (b - a) * 1.04: return list(np.linspace(a, b, many + 1)[1:-1])
    middle = float(np.clip(s[gap.argmax()], a + longest / 2, b - longest / 2))
    left, right = middle - longest / 2 - a, b - middle - longest / 2
    before = int(np.clip(round((many - 1) * left / max(left + right, 1e-6)), 0, many - 1))
    if left < 2: before, middle = 0, a + longest / 2
    elif before == 0: before = 1
    after = many - 1 - before
    if after == 0: middle = b - longest / 2
    out = list(np.linspace(a, middle - longest / 2, before + 1)[1:]) if before else []
    return out + (list(np.linspace(middle + longest / 2, b, after + 1)[:-1]) if after else [])


def plan(way, row, ends, s, gap, line, half):
    kind, share = KINDS[row["kind"]]
    a, b = ends
    longest = float(row["span"] or 0) or (b - a)
    wide = float(row["deck"] or 0) or float(row["road"] or 0) + 1.2
    if wide < half * 2 + 0.6: wide = half * 2 + 1.2
    road = min(max(float(row["road"] or 0), half * 2), wide - 0.6)
    deep = round(max(longest * share, 0.35), 2)
    many = 0 if kind == "slab" else 1 if "box" in kind else max(round(wide / 2.2), 2)
    beam = round(wide * 0.62, 2) if many == 1 else 0.4
    old = (row["year"] or 0) < 1970
    at = [round(v, 2) for v in line.interpolate(a).coords[0][:2]]
    on = [round(v, 2) for v in line.interpolate(b).coords[0][:2]]
    edge, inner = round(wide / 2, 2), round(road / 2, 2)
    marks = [round(v - a, 2) for v in layout(row, ends, s, gap)]
    long = round(b - a, 2)
    post = max(round(long / 3.0), 1)
    return {
        "made": MADE,
        "about": "No bridge of the National Bridge Inventory lies there, so its kind and all sizes are reckoned from its length on the map" if not row["number"] else
            f"Over {str(row['over'] or '?').title()}, {row['year'] or 'of a year not given'}: number {row['number']} of the National Bridge Inventory, public domain, which gives {kind} in {int(row['spans'] or 1) + int(row['more'] or 0)} spans up to {row['span']} m, "
            f"{row['long']} m long, {row['road']} m between kerbs and {row['deck']} m to its edges. Place and height from the laser survey. Reckoned: beams as deep as their span asks for, the longest span over the lowest ground, columns, "
            + ("a pierced railing of its time" if old else "a solid barrier of its time"),
        "way": way, "zero": at, "towards": on, "ends": [0, long], "half": half, "kerb": inner,
        "deck": {"edge": edge, "slab": deep if kind == "slab" else 0.2, "beams": [0 if many == 1 else round(edge - 0.9, 2), beam, deep], "row": many},
        "rail": {"in": round(inner + (wide - road) / 2 - 0.34, 2), "out": round(edge - 0.04, 2), "high": 0.95 if old else 0.81, "foot": 0.25, "cap": 0.2, "pitch": 0.5, "open": 0.26 if old else 0,
            "posts": [round(v, 2) for v in np.linspace(0.2, long - 0.2, post + 1)] if old else []},
        "bents": marks,
        "column": {"at": round(wide * 0.27, 2), "along": 0.7, "across": 0.9, "tie": 99},
        "abutments": [[-3, 0.3], [round(long - 0.3, 2), round(long + 3, 2)]]}


def crossings(given, home, out):
    folder = home / given["map"]
    changes = json.loads((home / given["changes"]).read_text())
    town = Map(folder / "map.osm", changes)
    town.place(json.loads((folder / "map.json").read_text())["box"])
    ground, above = Grid(home / given["heights"]), Grid(home / given["above"]) if given.get("above") else None
    book = home / given.get("inventory", str(Path(given["map"]) / "bridges.json"))
    if not book.exists():
        s, w, n, e = json.loads((folder / "map.json").read_text())["box"]
        book.write_text(json.dumps(inventory((w, s, e, n)), indent=1) + "\n")
    # An inventory leaves out what nobody filled in.
    rows = [{**dict.fromkeys(FIELDS), **row} for row in json.loads(book.read_text())]
    own = {}
    for path in out.glob("*_bridge.json"):
        said = json.loads(path.read_text())
        if said.get("made") == MADE: path.unlink()
        else: own[said["way"]] = path.name
    # What an earlier run found goes first.
    heights, decks = ({w: v for w, v in changes.get(k, {}).items() if w not in changes.get("crossings", [])} for k in ("heights", "decks"))
    told, made = [], []
    kinds = given.get("roads", ["primary"])
    ways = [w for w, tags in sorted(town.tags.items()) if w.startswith("way/") and tags.get("highway") in kinds and tags.get("bridge", "no") != "no" and w not in own and len(town.line(w)) > 1 and LineString(town.line(w)).length >= 6]
    lines, moved, longer = reaching(town, ways, ground)
    if lines:
        changes["lines"], changes["move"] = changes.get("lines", {}) | lines, changes.get("move", {}) | moved
        town = Map(folder / "map.osm", changes)
        town.place(json.loads((folder / "map.json").read_text())["box"])
    halves = json.loads((folder / "rules.json").read_text()).get("widths", {}) if (folder / "rules.json").exists() else {}
    for way in ways:
        tags, line = town.tags[way], LineString(town.line(way))
        name = way.replace("/", "_")
        def off(row): return line.distance(Point(town.plane.metres(*row["at"])))
        # Less than 4 metres wide is for feet.
        near = sorted((off(r), str(r["number"]), k) for k, r in enumerate(rows) if off(r) < 60 and (r["deck"] is None or float(r["deck"]) == 0 or float(r["deck"]) > 4))
        row = rows[near[0][2]] if near else {**dict.fromkeys(FIELDS), "number": "", "over": "", "kind": "02"}
        if row["kind"] not in KINDS:
            told.append(f"{way}: number {row['number']} over {row['over'] or '?'}, {row['year'] or '?'}, is of kind {row['kind']}. Measure it: bridge.py")
            continue
        found = deck(line, ground, above, float(row["long"] or 0))
        if found is None:
            told.append(f"{way}: nothing below it")
            continue
        ends, s, p, high, gap = found
        half = halves[tags["highway"]] if isinstance(halves.get(tags["highway"]), (int, float)) else 3.66
        (out / f"{name}_bridge.json").write_text(json.dumps(plan(way, row, ends, s, gap, line, half), indent=1) + "\n")
        degrees = lambda q: [round(town.plane.lon + q[0] / town.plane.east, 8), round(town.plane.lat - q[1] / town.plane.north, 8)]
        decks[way] = [degrees(line.interpolate(v).coords[0]) for v in ends]
        some = np.unique(np.r_[0, np.arange(0, len(s), 3), len(s) - 1])
        heights[way] = [[*degrees(p[i]), round(float(high[i]), 2)] for i in some]
        made.append(way)
        told.append(f"{way}: number {row['number'] or '?'} over {row['over'] or '?'}, {row['year'] or '?'}, {ends[1] - ends[0]:.0f} m long, up to {gap.max():.1f} m over the ground")
    changes["heights"], changes["decks"], changes["crossings"] = heights, decks, made
    (home / given["changes"]).write_text(json.dumps(changes) + "\n")
    return told + longer


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    print("\n".join(crossings(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[1]).parent, Path(sys.argv[2]))) or "No bridges")
