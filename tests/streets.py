"""An invented quarter, built twice: on the level where they drive on the right, and moved, turned and on a slope where they
drive on the left. No real place is in here."""
import contextlib
import hashlib
import io
import json
import math
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from shapely import LineString, Polygon, STRtree, box

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.streets import build as builder
from tools.streets.fetch import query
from tools.streets.ground import FLUSH, HOUSE, RAISED, WET, Slope
from tools.streets.town import Plane, beneath, meets_again, swept


def quarter(folder, lat, lon, turn, yard=0, close=False, school=""):
    """A main road crossed by a street with lights, an alley, a one-way street, houses, a yard, a park and a pond. `close`: houses wall to wall, one like a wedge, one that is turned, and one in the yard of another."""
    plane, c, s = Plane(lat, lon), math.cos(math.radians(turn)), math.sin(math.radians(turn))
    nodes, ways, relations, spot = [], [], [], {}

    def node(x, z, **tags):
        key = (x, z)
        if key not in spot:
            spot[key] = len(nodes) + 1
            u, v = x * c - z * s, x * s + z * c
            nodes.append([lat - v / plane.north, lon + u / plane.east, {}])
        nodes[spot[key] - 1][2].update({k.replace("__", ":"): v for k, v in tags.items()})
        return spot[key]

    def way(points, **tags):
        ways.append(([node(*p) for p in points], {k.replace("__", ":"): v for k, v in tags.items()}))
        return len(ways)

    def house(x, z, w, d, **tags): return way([(x, z), (x + w, z), (x + w, z + d), (x, z + d), (x, z)], **{"building": "yes", **tags})
    node(0, 0, highway="traffic_signals")
    node(-40, 0, highway="crossing", crossing="marked")
    way([(-400, 0), (-100, 0), *([(-52.6, 0)] if school else []), (-40, 0), (0, 0), (60, 0), (400, 0)], highway="secondary", name="Long Road", lanes="2", width="9", sidewalk="both", sidewalk__both__width="3")      # 1: runs past the map
    way([(0, -90), (0, 0), (0, 60), (0, 90)], highway="residential", name="Cross Street", sidewalk="both")   # 2
    way([(0, 60), (60, 60), (60, 0)], highway="residential", name="One Way", oneway="yes", sidewalk="no")    # 3
    way([(-100, 0), (-100, 60), (0, 60)], highway="service", name="Alley")                                   # 4
    way([(60, 60), (60, 85)], highway="footway")                                                             # 5
    house(-90, 10, 30, 12, height="11")                                                                      # 6
    house(-50, 10, 20, 12, building__levels="3")                                                             # 7
    house(12, 14, 20, 20)                                                                                    # 8
    house(-60, 51.7, 16, 6)                                                                                  # 9: its corner narrows the alley
    e, n = 50 + yard, -60 - yard / 2
    way([(10, n), (e, n), (e, -20), (10, -20), (10, n)])                                                     # 10, outer
    way([(20, n + 10), (e - 10, n + 10), (e - 10, -30), (20, -30), (20, n + 10)])                            # 11, inner
    if close:
        house(26, -44, 8, 8, building__levels="2")
        house(-30, 10, 18, 12, building__levels="2")
        way([(-90, -14), (-60, -14), (-75, -24), (-90, -14)], building="yes", building__levels="3")
        way([(-52, -45), (-32, -65), (-12, -45), (-32, -25), (-52, -45)], building="yes", building__levels="3")
    else:
        way([(-90, -80), (-20, -80), (-20, -12), (-90, -12), (-90, -80)], leisure="park")                    # 12
        way([(-70, -60), (-50, -60), (-50, -40), (-70, -40), (-70, -60)], natural="water")                   # 13
    node(-30, -30, natural="tree")
    # Round two of the houses and a part of a third, with a bend, over the pavements of two streets.
    if school: way([(-97, 5), (-5, 5), (-5, 57), (-64, 57), (-64, 40), (-97, 40), (-97, 5)], amenity="school", name=school)
    # And a drive into its yard, close to a wall, so that there is no room beside it.
    if school: way([(-52.6, 0), (-52.6, 42)], highway="service")
    relations.append(([("way", 10, "outer"), ("way", 11, "inner")], {"type": "multipolygon", "building": "yes", "height": "15"}))
    text = ['<osm version="0.6">']
    say = lambda tags: "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags.items())
    for i, (a, b, tags) in enumerate(nodes): text.append(f'<node id="{i + 1}" version="1" lat="{a:.9f}" lon="{b:.9f}">{say(tags)}</node>')
    for i, (refs, tags) in enumerate(ways): text.append(f'<way id="{i + 1}" version="1">' + "".join(f'<nd ref="{r}"/>' for r in refs) + say(tags) + "</way>")
    for i, (members, tags) in enumerate(relations): text.append(f'<relation id="{i + 1}" version="1">' + "".join(f'<member type="{t}" ref="{r}" role="{o}"/>' for t, r, o in members) + say(tags) + "</relation>")
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    (folder / "map.osm").write_text("\n".join(text) + "</osm>")
    half = 92 if turn == 0 else 118
    (folder / "map.json").write_text(json.dumps(dict(box=[lat - half / plane.north, lon - 1.25 * half / plane.east, lat + half / plane.north, lon + 1.25 * half / plane.east], credit="Nobody, it is invented")))
    return lambda x, z: (x * c - z * s, x * s + z * c)


def surfaces(out):
    """Every triangle by finish, from the files that a game reads."""
    found = {}
    for path in sorted(out.glob("*.glb.bin")):
        data = zlib.decompress(path.read_bytes())
        size = struct.unpack_from("<I", data, 12)[0]
        head, body = json.loads(data[20:20 + size]), data[28 + size:]

        def read(i):
            a = head["accessors"][i]
            wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
            return np.frombuffer(body, {5126: "<f4", 5125: "<u4"}[a["componentType"]], a["count"] * wide, head["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(-1, wide)
        for p in head["meshes"][0]["primitives"]:
            at, normal, index = read(p["attributes"]["POSITION"]), read(p["attributes"]["NORMAL"]), read(p["indices"]).reshape(-1, 3)
            found.setdefault(head["materials"][p["material"]]["name"], []).append((at[index], normal[index]))
    return {k: tuple(np.concatenate([r[i] for r in v]) for i in (0, 1)) for k, v in found.items()}


def refuses(call, why):
    try: call()
    except SystemExit as error: assert why in str(error), error
    else: raise AssertionError("allowed: " + why)


def judge(folder, out, rules, at, sloping):
    report = builder.build(folder, out, rules)
    first = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}
    builder.build(folder, out, rules)
    assert first == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}, "a second build differs"
    town, net = (json.loads((out / n).read_text()) for n in ("town.json", "network.json"))
    faces = surfaces(out)

    # Every spot belongs to one thing: from above, all pieces together cover the map once.
    def seen(at, normal): return np.abs(np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0])[:, 1])[normal[:, 0, 1] > 0.5].sum() / 2
    area = {k: seen(*v) for k, v in faces.items() if k != "wall"}
    x0, z0, x1, z1 = town["box"]
    whole = (x1 - x0) * (z1 - z0)
    assert abs(sum(area.values()) / whole - 1) < 0.004, (sum(area.values()), whole)
    for finish in ("road", "pavement", "kerb", "path", "ground", "grass", "water", "roof", "zebra", "line_centre", "line_stop"): assert area.get(finish, 0) > 0.5, finish
    assert abs(area["water"] - 400) < 1
    # What is seen is wound like its normal says, or it is drawn from the wrong side.
    for finish, (p, n) in faces.items():
        turn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        turn = turn[np.linalg.norm(turn, axis=1) > 1e-3], n[np.linalg.norm(turn, axis=1) > 1e-3, 0]
        assert ((turn[0] * turn[1]).sum(1) > 0).all(), finish

    raw, cell, size = (out / "levels.bin").read_bytes(), town["cell"], town["section"]
    rows = {tuple(r["at"]): r for r in town["sections"]}

    def kind(x, z):
        key = (math.floor(x / size) * size, math.floor(z / size) * size)
        a, n = rows[key]["levels"]
        wide = round(size / cell)
        return zlib.decompress(raw[a:a + n])[int((z - key[1]) / cell) * wide + int((x - key[0]) / cell)]
    # A house is seen from the street and from its yard, a kerb from the road. Winding and normal may agree and both be wrong.
    p, n = faces["wall"]
    middle, out_ = p.mean(1), n[:, 0]
    assert all(kind(*(m + o * 0.3)[[0, 2]]) != HOUSE and kind(*(m - o * 0.3)[[0, 2]]) == HOUSE for m, o in zip(middle, out_)), "walls face inwards"
    p, n = faces["kerb"]
    up = np.abs(n[:, 0, 1]) < 0.1
    sides = [(kind(*(m + o * 0.2)[[0, 2]]), kind(*(m - o * 0.2)[[0, 2]])) for m, o in zip(p[up].mean(1), n[up, 0])]
    assert sum(s == (FLUSH, RAISED) for s in sides) > 0.95 * len(sides), "kerbs face away from the road"
    # Nine metres were measured, so nine it is, and three on either side of it.
    across = [kind(*at(-70, z / 10)) for z in range(-90, 91)]
    assert abs(across.count(FLUSH) / 10 - 9) < 0.25, across.count(FLUSH)
    assert all(kind(*at(-70, z)) == RAISED for z in (-7, -5, 5, 7)) and kind(*at(-70, 14)) == HOUSE and kind(*at(-60, -50)) == WET
    assert kind(*at(30, -40)) != HOUSE and kind(*at(15, -40)) == HOUSE, "the yard of a house is open"

    houses = {h["id"]: h for h in json.loads((out / "buildings.json").read_text())}
    assert len(houses) == 5 and [houses[k]["known"] for k in ("way/6", "way/7", "way/8")] == ["height", "levels", "guess"]
    assert houses["way/6"]["height"] == 11 and abs(houses["way/7"]["height"] - 3 * town["rules"]["storey"]) < 1e-6
    faced = houses["way/6"]["fronts"]
    assert [f[4] for f in faced] == ["Long Road", "Alley"] and abs(math.dist(faced[0][:2], faced[0][2:4]) - 30) < 0.05
    # From left to right for somebody in the street.
    a, b, eye = np.array(faced[0][:2]), np.array(faced[0][2:4]), np.array(at(-75, 0))
    assert np.cross([*(a - eye), 0], [*(b - eye), 0])[2] > 0

    lanes, side = net["lanes"], 1 if rules["side"] == "right" else -1
    path = [np.array(l["points"]).reshape(-1, 3) for l in lanes]
    for l, p in zip(lanes, path):
        assert np.isfinite(p).all() and p[:, 0].min() > x0 - 5 and p[:, 0].max() < x1 + 5, "a lane leaves the map"
        for n in l["next"]: assert np.linalg.norm(p[-1] - path[n][0]) < 0.06, (l["id"], n)
        for n in l.get("cross", []): assert l["id"] in lanes[n]["cross"]
        if l["name"] == "Long Road":
            d, m = (p[-1] - p[0])[[0, 2]], p[len(p) // 2][[0, 2]]
            on = np.array(at(1, 0)) - at(0, 0)
            left = m @ [-on[1], on[0]]
            assert left * side * np.sign(d @ on) > 1, "somebody drives on the wrong side"
            assert abs(l["width"] - 4.5) < 0.01
    one = [l for l in lanes if l["name"] == "One Way"]
    assert one and all(sum(a["road"] == b["road"] for b in one) == 1 for a in one)
    lit = {l["phase"] for l in lanes if "junction" in l}
    assert lit == {-1, 0, 1}
    assert any(l["enter"] for l in lanes if "enter" in l) and any(l["leave"] for l in lanes if "leave" in l)
    assert report["widths_known"] >= 3 and report["buildings"] == 5 and report["heights_known"] == 3 and town["trees"], report
    assert any(t["name"] == "Alley" for t in report["tight"]), report["tight"]
    if sloping:
        ground = Slope(json.loads((folder / "heights.json").read_text()), 8)
        for q in path:
            for a, b in zip(q, q[1:]):
                for t in (0.25, 0.5, 0.75):
                    m = a + t * (b - a)
                    assert abs(m[1] - ground(m[0], m[2])) < 0.02, "a lane leaves the ground"
        heights = [p[:, 1] for p in path]
        assert max(h.max() for h in heights) - min(h.min() for h in heights) > 5
        # No cracks: along the seams of the ground, both sides have the same height.
        spots = {}
        for finish in ("road", "line_centre", "zebra"):
            for q in faces[finish][0].reshape(-1, 3): spots.setdefault((round(float(q[0]), 2), round(float(q[2]), 2)), []).append(float(q[1]))
        assert max(max(v) - min(v) for v in spots.values()) < 0.02
    return report


def surveyed_roofs(folder, out, rules, at):
    """Houses take their height from a laser where the map says none: past a crown over a corner, and not from a wood above, nor from bare ground where a house is to come."""
    x, z = np.meshgrid(np.arange(-240.0, 241, 2), np.arange(-240.0, 241, 2))
    a, b = at(1, 0), at(0, 1)
    u, v = x * a[0] + z * a[1], x * b[0] + z * b[1]
    of = lambda x0, z0, w, d, by=0: (u > x0 - by) & (u < x0 + w + by) & (v > z0 - by) & (v < z0 + d + by)
    roof = np.where(of(12, 14, 20, 20), 5.2, 0.1) + np.where(of(12, 14, 7, 7, 1), 9.0, 0) + np.where(of(-90, 10, 30, 12), 20.0, 0)
    tell = lambda more: {h["id"]: (h["height"], h["known"]) for h in (builder.build(folder, out, {**rules, "above": "../above.npz"}, more), json.loads((out / "buildings.json").read_text()))[1]}
    np.savez(folder.parent / "above.npz", height=roof, at=[-240, -240], step=2.0)
    got = tell(None)
    assert got["way/8"] == (5.2, "laser") and got["way/6"] == (11, "height") and got["way/7"][1] == "levels" and got["way/9"][1] == "guess", got
    np.savez(folder.parent / "above.npz", height=np.where(of(12, 14, 20, 20, 9), 26.0, 0) + np.where(of(-60, 51.7, 16, 6, 3), 3.4, 0), at=[-240, -240], step=2.0)
    got = tell(None)
    assert got["way/8"][1] == "guess" and got["way/9"] == (3.4, "laser"), got
    # A survey that ends at the first metres of a house does not know how high it is.
    np.savez(folder.parent / "above.npz", height=np.where(of(12, 14, 20, 20), np.where(of(12, 14, 20, 4), 5.2, np.nan), 0.1), at=[-240, -240], step=2.0)
    assert tell(None)["way/8"][1] == "guess", "a corner tells for the whole house"
    (folder.parent / "above.npz").unlink()
    refuses(lambda: tell(None), "above.npz")


def lanes_of(out): return json.loads((out / "network.json").read_text())["lanes"]


def messy(work):
    """Maps as people draw them."""
    right, made = dict(side="right"), work / "none"
    text = (work / "level/map.osm").read_text()

    def with_(name, *swaps):
        folder = work / name
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(work / "level", folder)
        new = text
        for a, b in swaps:
            assert a in new, a
            new = new.replace(a, b, 1)
        (folder / "map.osm").write_text(new)
        return builder.build(folder, made, right)

    def on(name): return [l for l in lanes_of(made) if l["name"] == name]
    long = '<tag k="name" v="Long Road"/>'
    # Drawn against its direction, with its pavement on one side only.
    with_("against", (long, long + '<tag k="oneway" v="-1"/>'), ('<tag k="sidewalk" v="both"/>', '<tag k="sidewalk" v="left"/>'))
    assert on("Long Road") and all(l["points"][-3] < l["points"][0] for l in on("Long Road")), "one way, and that way is west"
    # Arrows on the road: the left lane only turns left, the right one only right.
    with_("arrows", (long, long + '<tag k="oneway" v="yes"/><tag k="turn:lanes" v="left|right"/>'))
    all_ = lanes_of(made)
    turns = {all_[n]["turn"] for l in on("Long Road") for n in l["next"] if len(l["next"]) == 1 and all_[n]["phase"] >= 0}
    assert "straight" not in turns and {"left", "right"} <= turns, turns
    with_("arrows", (long, long + '<tag k="oneway" v="yes"/><tag k="turn:lanes" v="left|left"/>'))
    all_ = lanes_of(made)
    ways = [sorted(all_[n]["turn"] for n in l["next"]) for l in on("Long Road") if any(all_[n]["phase"] >= 0 for n in l["next"])]
    assert ways == [["left"], ["left"]], ways
    # Nobody turns left from the main road into the cross street.
    free = [l for l in builder_turns(builder.build(work / "level", made, right) and lanes_of(made), "Long Road", "Cross Street") if l["turn"] == "left"]
    with_("no left", ("</osm>", '<relation id="9" version="1"><member type="way" ref="1" role="from"/><member type="node" ref="1" role="via"/><member type="way" ref="2" role="to"/>'
                      '<tag k="type" v="restriction"/><tag k="restriction" v="no_left_turn"/></relation></osm>'))
    barred = [l for l in builder_turns(lanes_of(made), "Long Road", "Cross Street") if l["turn"] == "left"]
    assert len(barred) < len(free), (len(barred), len(free))
    with_("riders", ('<tag k="name" v="Cross Street"/>', '<tag k="name" v="Cross Street"/><tag k="motorcar" v="no"/>'))
    assert on("Cross Street") and all(l["who"] == ["motorcycle", "bus"] for l in on("Cross Street"))
    # A crossing drawn as a line and a tree drawn as a ring.
    with_("odd", ('<tag k="leisure" v="park"/>', '<tag k="natural" v="tree"/>'), ('<tag k="highway" v="footway"/>', '<tag k="highway" v="crossing"/><tag k="crossing" v="marked"/>'))
    # The middle of the town is missing: nobody drives across the gap, and the report says what lacks a part.
    node = text[text.index('<node id="1" '):text.index("</node>") + 7]
    report = with_("hole", (node, ""))
    assert {"way/1", "way/2"} <= set(report["broken"]), report["broken"]
    assert not any(l["points"][0] * l["points"][-3] < 0 for l in on("Long Road")), "a street was made up"
    # The corner of a house is missing: no wall is made up across it.
    ring = text[text.index('<way id="6"'):]
    lost = ring[ring.index('ref="', ring.index("<nd", ring.index("<nd") + 3)) + 5:]
    node = text[text.index(f'<node id="{lost[:lost.index(chr(34))]}" '):]
    assert "way/6" in with_("hole", (node[:node.index("</node>") + 7], ""))["broken"]
    assert "way/6" not in [h["id"] for h in json.loads((made / "buildings.json").read_text())]
    # A yard whose outline is not closed.
    ring = text[text.index('<way id="11"'):]
    ring = ring[:ring.index("</way>")]
    assert "relation/1" in with_("yard", (ring, ring[:ring.rindex("<nd")] + ring[ring.index("/>", ring.rindex("<nd")) + 2:]))["broken"]
    # Two halves of an avenue have an island between them, behind a kerb. A bay drawn as an outline is asphalt.
    box_ = json.loads((work / "level/map.json").read_text())["box"]
    plane = Plane((box_[0] + box_[2]) / 2, (box_[1] + box_[3]) / 2)
    spots = {901: (-90, -78), 902: (-10, -78), 903: (-90, -70), 904: (-10, -70), 905: (-82, 4), 906: (-76, 4), 907: (-76, 6.5), 908: (-82, 6.5)}
    street = lambda k, a, b: f'<way id="{k}" version="1"><nd ref="{a}"/><nd ref="{b}"/><tag k="highway" v="secondary"/><tag k="oneway" v="yes"/><tag k="lanes" v="2"/><tag k="width" v="7"/><tag k="sidewalk" v="no"/></way>'
    bay = '<way id="90" version="1">' + "".join(f'<nd ref="{r}"/>' for r in (905, 906, 907, 908, 905)) + '<tag k="area:highway" v="tertiary"/></way>'
    more = "".join(f'<node id="{k}" version="1" lat="{plane.lat - z / plane.north:.9f}" lon="{plane.lon + x / plane.east:.9f}"/>' for k, (x, z) in spots.items())
    with_("halves", ("</osm>", more + street(91, 901, 902) + street(92, 902, 904) + street(93, 904, 903) + street(94, 903, 901) + bay + "</osm>"))
    town = json.loads((made / "town.json").read_text())
    raw, size, wide = (made / "levels.bin").read_bytes(), town["section"], round(town["section"] / town["cell"])

    def level(x, z):
        row = next(r for r in town["sections"] if r["at"] == [math.floor(x / size) * size, math.floor(z / size) * size])
        a, n = row["levels"]
        return zlib.decompress(raw[a:a + n])[int((z - row["at"][1]) / town["cell"]) * wide + int((x - row["at"][0]) / town["cell"])]
    assert (level(-50, -74), level(-50, -71)) == (RAISED, FLUSH), "no kerb round an island"
    assert (level(-79, 5.5), level(-70, 5.5)) == (FLUSH, RAISED), "a bay drawn as an outline"
    # Gravel is drawn as such only where the rules want it.
    layers = lambda: {f for s in json.loads((made / "town.json").read_text())["sections"] for f in s["finishes"]}
    gravel = (long, long + '<tag k="surface" v="gravel"/>')
    with_("plain", (long, long))
    before = layers(), (made / "levels.bin").read_bytes()
    with_("gravel", gravel)
    assert "dirt" not in before[0] and (layers(), (made / "levels.bin").read_bytes()) == before, "a town changed its looks unasked"
    builder.build(work / "gravel", made, {**right, "dirt_roads": True})
    assert "dirt" in layers()
    # So is concrete, as long and as broad as its way, and the paint lies on it as on asphalt.
    with_("slab", (long, long + '<tag k="surface" v="concrete"/>'))
    assert layers() == before[0] and "concrete" not in (made / "town.json").read_text(), "a town changed its looks unasked"
    builder.build(work / "slab", made, {**right, "concrete_roads": True})
    assert layers() - before[0] == {"concrete_road"}, layers()
    # Beside asphalt, round a corner, and beside a square of concrete that is no road.
    spot = lambda n, x, z: f'<node id="{n}" version="1" lat="{12 - z / 110628:.8f}" lon="{30 + x / 108902:.8f}"/>'
    way = lambda n, nodes, *tags: f'<way id="{n}" version="1">' + "".join(f'<nd ref="{k}"/>' for k in nodes) + "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags) + "</way>"
    slabs = (("highway", "residential"), ("surface", "concrete"))
    (work / "odd/map.osm").write_text('<osm version="0.6">' + "".join(spot(*s) for s in ((1, -40, 0), (2, 40, 0), (3, -40, 6.2), (4, 40, 6.2), (5, -30, -60), (6, 0, -60), (7, 0, -30), (8, 20, -50), (9, 25, -50), (10, 25, -45), (11, 20, -45)))
        + way(1, (1, 2), *slabs) + way(2, (3, 4), ("highway", "residential"), ("surface", "asphalt")) + way(3, (5, 6, 7), *slabs) + way(4, (8, 9, 10, 11, 8), ("leisure", "pitch"), ("surface", "concrete")) + "</osm>")
    sizes = {}
    for asked in (False, True):
        builder.build(work / "odd", made, {**right, "corner": 0.0, "ground": {"concrete": ["leisure=pitch"]}, "widths": {"residential": 3.0}, "concrete_roads": asked})
        sizes[asked] = {k: float(np.abs(np.linalg.det(at[:, 1:, ::2] - at[:, :1, ::2])).sum() / 2) for k, (at, _) in surfaces(made).items()}
    was, now = sizes[False], sizes[True]
    assert abs(was["concrete"] - now["concrete"]) < 0.5 and now["concrete"] > 20, ("the square is gone", was, now)
    assert abs(now["road"] + now["concrete_road"] - was["road"]) < 0.5, ("ground is lost", was, now)
    # The asphalt from x = -38 to 38, and the corner of the other road.
    inside = lambda name, where: sum(Polygon(t[:, ::2]).intersection(box(*where)).area for t in surfaces(made)[name][0])
    assert inside("concrete_road", (-38, 3.2, 38, 9.2)) < 0.5 and inside("road", (-38, 3.2, 38, 9.2)) > 455, "concrete lies on asphalt"
    assert abs(inside("concrete_road", (-3, -63, 3, -57)) - 36) < 0.2, "a corner of the concrete is asphalt"
    # Of two files with heights heights.json counts, and neither may have holes.
    folder = work / "gravel"
    np.savez(folder / "heights.npz", height=np.full((3, 3), 50.0), at=np.array([-240.0, -240.0]), step=240.0)
    assert builder.surveyed(folder)["y"].min() == 50
    (folder / "heights.json").write_text(json.dumps(dict(cell=240, x=-240, z=-240, columns=3, rows=3, y=[7.0] * 9)))
    assert builder.surveyed(folder)["y"].max() == 7
    (folder / "heights.json").write_text(json.dumps(dict(cell=240, x=-240, z=-240, columns=3, rows=3, y=[7.0] * 8 + [math.nan])))
    refuses(lambda: builder.build(folder, made, right), "holes")
    # One straight street from west to east, and no street at all.
    plain = lambda ways: '<osm version="0.6"><node id="1" version="1" lat="12.0" lon="29.9995"/><node id="2" version="1" lat="12.0" lon="30.0005"/>' + ways + "</osm>"
    (work / "odd/map.osm").write_text(plain('<way id="1" version="1"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/></way>'))
    assert builder.build(work / "odd", made, right)["lanes"] == 2
    (work / "odd/map.osm").write_text(plain(""))
    refuses(lambda: builder.build(work / "odd", made, right), "no street")
    # A line round a corner may be clear of the house in it, and the car on that line not. A rider is.
    walls = STRtree([box(-9, 1.3, -1.3, 9)])
    a, b, c = np.array([[-9.0, 0], [-1, 0]]), np.array([[-1.0, 0], [0, 0], [0, 1]]), np.array([[0, 1.0], [0, 9]])
    # Two ways out of one lane that part and cross later, and two that only part.
    wide, plain = [(0, 0), (10, 6), (30, 6), (40, -6)], [(0, 0), (40, 0)]
    assert meets_again(wide, plain, 2.5) and meets_again(plain, wide, 2.5) and not meets_again([(0, 0), (10, 6), (30, 8)], plain, 2.5)
    assert swept(a, b, c, walls) < 1.8 and abs(swept(a[:0], a, a[:0], walls) - 2.6) < 0.01, (swept(a, b, c, walls), swept(a[:0], a, a[:0], walls))
    # A bridge of 77 m over a canyon, and one of 30 m in a town, each whichever way it was drawn. A drive joins at its end, and the map has the two cross there by a foot. Another street passes below.
    for long, half, other in ((77, 3.66, 2.6), (30, 4.5, 3.0)):
        for turned in (False, True):
            road = lambda half, *points: SimpleNamespace(half=half, line=LineString(points[::-1] if turned else points))
            over = road(half, (0, 0), (long, 0))
            assert not beneath(over, road(other, (0.3, -20), (0.3, 1))) and not beneath(over, road(other, (long - 0.3, -1), (long - 0.3, 20))), "a drive at the end of a bridge takes the bridge away"
            assert beneath(over, road(other, (long / 2, -20), (long / 2, 20))) and not beneath(over, road(other, (0, 30), (long, 30))), "a street below a bridge is not seen"
            assert beneath(over, road(other, (0.3, 20), (0.3, -5), (long / 2, -5), (long / 2, 20))), "of two crossings only the first counts"
    # A short one over a street, whose ends would leave nothing between them.
    road = lambda half, *points: SimpleNamespace(half=half, line=LineString(points))
    assert beneath(road(3.66, (0, 0), (12, 0)), road(3.0, (6, -20), (6, 20))) and not beneath(road(3.66, (0, 0), (12, 0)), road(3.0, (0.3, -20), (0.3, 1))), "a short bridge has no street below it"
    for turned in (1, -1):
        through, drive = [(3.75, -20), (3.75, 20)][::turned], [(3.75, -20), (3.75, 1)][::turned]
        for long in (12, 40):
            assert beneath(road(3.66, (0, 0), (long, 0)), road(3.0, *through)) and not beneath(road(3.66, (0, 0), (long, 0)), road(3.0, *([(2.0, -20), (2.0, 20)][::turned]))), "a street that fits below the end of a bridge is lost, or one is seen in its bank"
        assert not beneath(road(3.66, (0, 0), (40, 0)), road(3.0, *drive)), "a drive that ends on a bridge passes below it"
    # A town says which tools built it, and the checks of a place say when those are not the ones beside them.
    from tools.streets import stamp
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools/play"))
    import check as checks
    def quietly():
        """What it says of the towns below, without its words: they would read like a failure of this test."""
        with contextlib.redirect_stdout(io.StringIO()): return checks.towns(place)
    place = work / "stamped"
    shutil.rmtree(place, ignore_errors=True)
    shutil.copytree(made, place / "data/town")
    plan = json.loads((made / "town.json").read_text())
    assert stamp.older(made) is None and quietly() == [], "a town just built passes for older than its tools"
    (place / "data/town/town.json").write_text(json.dumps({**plan, "tools": "0123456789abcdef"}))
    assert "other tools" in stamp.older(place / "data/town") and quietly() == ["data/town"], "a town of other tools is not noticed"
    (place / "data/town/town.json").write_text(json.dumps({k: v for k, v in plan.items() if k != "tools"}))
    assert "does not say" in stamp.older(place / "data/town") and quietly() == [], "one from before the mark fails, or nothing is said of it"
    # What is not an earlier town stays.
    kept = work / "kept"
    shutil.rmtree(kept, ignore_errors=True)
    kept.mkdir()
    (kept / "notes.txt").write_text("mine")
    refuses(lambda: builder.build(work / "level", kept, right), "something else")
    for name in ("town.json", "network.json", "buildings.json"): (kept / name).write_text('{"mine": 1}')
    refuses(lambda: builder.build(work / "level", kept, right), "something else")
    assert all((kept / n).read_text() == '{"mine": 1}' for n in ("town.json", "network.json", "buildings.json"))
    refuses(lambda: builder.build(work / "level", work / "level", right), "folder of its own")
    (made / "notes.txt").write_text("mine")
    # Neither does a file that only bears the name of one that open country has.
    (made / "land.bin").write_text("mine")
    builder.build(work / "level", made, right)
    assert (made / "land.bin").read_text() == "mine"
    (made / "land.bin").unlink()
    assert (kept / "notes.txt").exists() and (made / "notes.txt").exists() and not list(work.glob("town*x*"))


def builder_turns(lanes, one, two): return [l for l in lanes if "junction" in l and lanes[l["from"]]["name"] == one and lanes[l["next"][0]]["name"] == two]


if __name__ == "__main__":
    work = Path(sys.argv[1])
    at = quarter(work / "level", 12.0, 30.0, 0)
    judge(work / "level", work / "town_right", dict(side="right"), at, False)
    at = quarter(work / "hill", -41.0, -70.0, 27)
    grid = dict(cell=8, x=-240, z=-240, columns=61, rows=61, y=[])
    for j in range(61):
        for i in range(61): grid["y"].append(round(0.05 * (i * 8 - 240) + 0.8 * math.sin(j / 6), 3))
    (work / "hill/heights.json").write_text(json.dumps(grid))
    judge(work / "hill", work / "town_left", dict(side="left"), at, True)

    surveyed_roofs(work / "level", work / "town_roofs", dict(side="right"), lambda x, z: (x, z))
    surveyed_roofs(work / "hill", work / "town_roofs", dict(side="left"), at)
    refuses(lambda: builder.build(work / "level", work / "none"), "which side")
    refuses(lambda: builder.build(work / "level", work / "none", dict(side="right"), dict(remove=["way/77"])), "way/77")
    refuses(lambda: query([10, 10, 11, 11]), "less")
    refuses(lambda: query([10, 10, 9, 11]), "SOUTH")
    changed = builder.build(work / "level", work / "none", dict(side="right"), dict(remove=["way/9"], tags={"way/8": {"height": "7"}}))
    assert changed["buildings"] == 4 and changed["heights_known"] == 4 and not changed["tight"], changed
    messy(work)
    # A town needs no scipy. Only open country does.
    subprocess.run([sys.executable, "-c", "import sys; sys.modules['scipy'] = None; import tools.streets.build as b; b.build(*sys.argv[1:3], dict(side='right'))", work / "level", work / "none"], cwd=Path(__file__).resolve().parent.parent, check=True)
    # The same quarter a hundred metres up, and one with a yard so large that one can walk about in it for long.
    high = work / "high"
    quarter(high, 12.0, 30.0, 0, school="Invented School")
    (high / "heights.json").write_text(json.dumps(dict(cell=8, x=-240, z=-240, columns=61, rows=61, y=[100.0] * 3721)))
    made = builder.build(high, work / "town_high", dict(side="right"))
    plots = json.loads((work / "town_high/town.json").read_text())["plots"]
    assert made["grounds"] == 1 and [(p["kind"], p["name"], len(p["ring"])) for p in plots] == [("school", "Invented School", 6)], plots
    assert "plots" not in json.loads((work / "town_right/town.json").read_text())
    quarter(work / "large", 12.0, 30.0, 0, yard=45)
    builder.build(work / "large", work / "town_yard", dict(side="right"))
    # A strip to park on where the map is silent, as wide as it is said to be, for the kinds of street that are named.
    laid = builder.build(work / "level", work / "town_laid", dict(side="right", lay_by=["residential"]))
    from tools.finish.land import CODE, Land
    paved = [float((Land(work / t).what == CODE["road"]).sum()) / 16 for t in ("town_right", "town_laid")]
    assert laid["lanes"] and paved[1] - paved[0] > 300, paved
    quarter(work / "close", 12.0, 30.0, 0, close=True)
    builder.build(work / "close", work / "town_close", dict(side="right"))
    print("PASS streets: one owner for every spot, measured widths, both sides of the road, slopes, corrections, messy maps")
