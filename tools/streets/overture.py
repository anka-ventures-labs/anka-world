"""The same map from another door: python3 -m tools.streets.overture FOLDER SOUTH WEST NORTH EAST [RELEASE]

Writes FOLDER/map.osm and FOLDER/map.json as fetch.py does, from the Overture Maps files on Amazon's open
bucket: OpenStreetMap's streets, water, land and trees, and buildings from OpenStreetMap, Google and Microsoft,
each only where the one before it has none. Use it where whole quarters are missing from OpenStreetMap, or where
Overpass cannot be reached. Needs pyarrow and shapely.

It knows less than Overpass about streets: no lane counts, no pavements in tags, no signs of who may turn where
beyond one-way streets. Give those as corrections.
"""
import datetime
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import shapely

from .fetch import LARGEST

# About 200 m, in degrees.
MARGIN = 0.002
BUCKET = "overturemaps-us-west-2/release"
KINDS = {"building": "buildings", "segment": "transportation", "water": "base", "land": "base", "land_use": "base"}
MAKERS = {"OpenStreetMap": "© OpenStreetMap contributors", "Google Open Buildings": "Google Open Buildings", "Microsoft ML Buildings": "Microsoft"}


def newest():
    from pyarrow import fs
    found = fs.S3FileSystem(anonymous=True, region="us-west-2").get_file_info(fs.FileSelector(BUCKET))
    return max(f.base_name for f in found)


def read(kind, box, release):
    """Rows of one kind that touch the box, as plain dictionaries."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    from pyarrow import fs
    south, west, north, east = box
    there = fs.S3FileSystem(anonymous=True, region="us-west-2", connect_timeout=20, request_timeout=60)
    data = ds.dataset(f"{BUCKET}/{release}/theme={KINDS[kind]}/type={kind}/", filesystem=there, format="parquet")
    at = lambda side: pc.field("bbox", side)
    return data.to_table(filter=(at("xmin") < east) & (at("xmax") > west) & (at("ymin") < north) & (at("ymax") > south)).to_pylist()


def stable(text):
    """A number for something OpenStreetMap has no number for. The same thing gets the same one next time."""
    return 10 ** 15 + int(hashlib.sha256(text.encode()).hexdigest()[:12], 16)


def origin(row):
    """('way', '123') for what came from OpenStreetMap, else None."""
    first = (row.get("sources") or [{}])[0]
    if first.get("dataset") != "OpenStreetMap": return None
    name = first["record_id"].split("@")[0]
    return {"w": "way", "r": "relation", "n": "node"}[name[0]], name[1:]


def street(row):
    if row["subtype"] != "road" or row.get("class") in (None, "unknown"): return None
    kind, sub = row["class"], row.get("subclass")
    tags = {"highway": kind + "_link" if sub == "link" else kind}
    if kind == "footway" and sub in ("sidewalk", "crosswalk"): tags["footway"] = "crossing" if sub == "crosswalk" else "sidewalk"
    if sub in ("parking_aisle", "driveway", "alley"): tags["service"] = sub
    if row.get("names") and row["names"].get("primary"): tags["name"] = row["names"]["primary"]
    whole = lambda rules: [r for r in rules or [] if not r.get("between")]
    for rule in whole(row.get("speed_limits")):
        if rule.get("max_speed"):
            unit = rule["max_speed"]["unit"]
            tags["maxspeed"] = str(rule["max_speed"]["value"]) + (" mph" if unit in ("mph", "mi/h") else "")
    for rule in whole(row.get("width_rules")): tags["width"] = str(rule["value"])
    for rule in whole(row.get("access_restrictions")):
        when = rule.get("when") or {}
        if rule["access_type"] != "denied" or when.get("during"): continue
        if when.get("heading") and not when.get("mode"): tags["oneway"] = "yes" if when["heading"] == "backward" else "-1"
        elif not when.get("heading") and not when.get("mode") and not when.get("using") and not when.get("recognized"): tags["access"] = "no"
        elif not when.get("heading"):
            for mode in when.get("mode") or []: tags[{"car": "motorcar", "motorcycle": "motorcycle", "bus": "bus", "motor_vehicle": "motor_vehicle", "foot": "foot", "bicycle": "bicycle"}.get(mode, "x:" + mode)] = "no"
    flags = {f for rule in whole(row.get("road_flags")) for f in rule.get("values") or []}
    if "is_bridge" in flags: tags["bridge"] = "yes"
    if "is_tunnel" in flags: tags["tunnel"] = "yes"
    for rule in whole(row.get("level_rules")): tags["layer"] = str(rule["value"])
    return tags


def house(row):
    if row.get("is_underground"): return None
    tags = {"building": row.get("class") or "yes"}
    if row.get("names") and row["names"].get("primary"): tags["name"] = row["names"]["primary"]
    for ours, theirs in {"height": "height", "min_height": "min_height", "num_floors": "building:levels", "min_floor": "building:min_level",
                         "facade_color": "building:colour", "facade_material": "building:material", "roof_shape": "roof:shape", "roof_color": "roof:colour"}.items():
        if row.get(ours) is not None: tags[theirs] = str(row[ours])
    return tags


def land(row):
    tags = dict(row.get("source_tags") or {})
    if row.get("names") and row["names"].get("primary"): tags.setdefault("name", row["names"]["primary"])
    return tags or None


def osm(rows, box):
    """The rows of every kind as one OpenStreetMap file, and how many buildings each maker gave."""
    south, west, north, east = box
    # A river is as long as a country. Streets are cut by build.py, which has to know where they leave.
    near = shapely.box(west - MARGIN, south - MARGIN, east + MARGIN, north + MARGIN)
    root, nodes, taken, makers = ET.Element("osm", version="0.6"), set(), set(), {}
    ways, relations, points = [], [], []

    def node(p):
        # Streets meet where they share a point, so equal points must be one.
        key = (round(p[0], 7), round(p[1], 7))
        nodes.add(key)
        return key

    def name(row, kind, split=()):
        told = origin(row)
        own = told and told[0] == kind and (kind, told[1]) not in taken and told[1] not in split
        number = told[1] if own else str(stable(kind + str(row["id"])))
        taken.add((kind, number))
        return number

    # A street that Overture cut in pieces has one name in OpenStreetMap, which no piece may claim.
    seen, split = set(), set()
    for row in rows.get("segment", []):
        told = origin(row)
        if told: (split if told[1] in seen else seen).add(told[1])
    for kind, tagged in (("segment", street), ("building", house), ("water", land), ("land", land), ("land_use", land)):
        for row in sorted(rows.get(kind, []), key=lambda r: str(r["id"])):
            tags, shape = tagged(row), shapely.from_wkb(row["geometry"])
            if not tags: continue
            if KINDS[kind] == "base":
                shape = shapely.make_valid(shape).intersection(near)
                if shape.geom_type == "GeometryCollection": shape = shapely.union_all([g for g in shape.geoms if g.area > 0])
                if shape.is_empty: continue
            told = origin(row)
            if told: tags["osm"] = "/".join(told)
            if kind == "building":
                maker = row["sources"][0]["dataset"]
                makers[maker] = makers.get(maker, 0) + 1
                tags["source"] = maker
            if shape.geom_type == "Point": points.append((node(shape.coords[0]), tags, name(row, "node")))
            elif shape.geom_type == "LineString": ways.append((name(row, "way", split), [node(p) for p in shape.coords], tags))
            elif shape.geom_type in ("Polygon", "MultiPolygon"):
                parts = [shape] if shape.geom_type == "Polygon" else list(shape.geoms)
                if len(parts) == 1 and not parts[0].interiors:
                    ways.append((name(row, "way"), [node(p) for p in parts[0].exterior.coords], tags))
                    continue
                members, number = [], name(row, "relation")
                for k, (ring, role) in enumerate((r, role) for part in parts for r, role in [(part.exterior, "outer"), *((i, "inner") for i in part.interiors)]):
                    way = str(stable(f"ring{row['id']}/{k}"))
                    ways.append((way, [node(p) for p in ring.coords], {}))
                    members.append((way, role))
                relations.append((number, members, {**tags, "type": "multipolygon"}))
    ids = {key: str(k + 1) for k, key in enumerate(sorted(nodes))}
    said = {ids[key]: tags for key, tags, _ in points}
    for key, number in sorted(ids.items(), key=lambda i: int(i[1])):
        one = ET.SubElement(root, "node", id=number, version="1", lat=f"{key[1]:.7f}", lon=f"{key[0]:.7f}")
        for k, v in sorted(said.get(number, {}).items()): ET.SubElement(one, "tag", k=k, v=v)
    for number, refs, tags in sorted(ways, key=lambda w: int(w[0])):
        one = ET.SubElement(root, "way", id=number, version="1")
        refs = [r for k, r in enumerate(refs) if k == 0 or r != refs[k - 1]]
        for r in refs: ET.SubElement(one, "nd", ref=ids[r])
        for k, v in sorted(tags.items()): ET.SubElement(one, "tag", k=k, v=v)
    for number, members, tags in sorted(relations, key=lambda r: int(r[0])):
        one = ET.SubElement(root, "relation", id=number, version="1")
        for way, role in members: ET.SubElement(one, "member", type="way", ref=way, role=role)
        for k, v in sorted(tags.items()): ET.SubElement(one, "tag", k=k, v=v)
    ET.indent(root, " ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), makers


def fetch(folder, box, release=None):
    south, west, north, east = box
    if not (-90 <= south < north <= 90 and -180 <= west < east <= 180): raise SystemExit("Give SOUTH WEST NORTH EAST in degrees")
    if (north - south) * (east - west) > LARGEST: raise SystemExit("That is more than one piece of a town. Ask for less")
    release = release or newest()
    with ThreadPoolExecutor() as at_once: rows = dict(zip(KINDS, at_once.map(lambda kind: read(kind, box, release), KINDS)))
    data, makers = osm(rows, box)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "map.osm").write_bytes(data)
    credit = ", ".join(v for k, v in MAKERS.items() if k in makers or k == "OpenStreetMap") + ", Overture Maps Foundation"
    (folder / "map.json").write_text(json.dumps({
        "source": f"s3://{BUCKET}/{release}", "box": list(box), "taken": datetime.date.today().isoformat(), "buildings": makers,
        "sha256": hashlib.sha256(data).hexdigest(), "credit": credit,
        "licence": "Open Database License 1.0, https://docs.overturemaps.org/attribution/"}, indent=2, ensure_ascii=False) + "\n")
    return len(data), makers


if __name__ == "__main__":
    if len(sys.argv) not in (6, 7): raise SystemExit(__doc__)
    print(*fetch(sys.argv[1], [float(v) for v in sys.argv[2:6]], *sys.argv[6:]))
