# Houses on ground of their own, in two places that have nothing in common, both invented and scanned here: python3 tests/lone_houses.py WORK
#   hill    one in four, half of it wood: a house above the road and one below, one whose half is hidden by a tree, one under the trees, one with a street door in a bank
#   plain   level ground under a survey of another datum, outlines that lie beside their houses, a tower that somebody measured by hand and a lantern on it
#   round   on another slope: three tanks drawn as one outline, a tower with a pointed roof, one that is all leaves, a house that is square
# WORK/houses-hill, WORK/houses-plain and WORK/houses-round, with .json beside each, are read by tests/anka_houses.gd.
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "tests")]
from houses import STYLES, agree, outline, part, whole
from tools.houses import massing, scattered
from tools.fronts.bake import FIELDS
from tools.houses.dress import dress
from tools.houses.massing import top_at
from tools.landscape.heights import pack
from tools.streets.town import Plane

AT = (36.2, -121.7)


def survey(rows, high, trees, dice, datum=0.0, half=70, dense=9):
    """What a laser would have sent back: the ground, the roofs, and of a tree its leaves and something of the ground below."""
    n = int((2 * half) ** 2 * dense)
    p = dice.uniform(-half, half, (n, 2))
    y, kind, nth = high(p[:, 0], p[:, 1]), np.full(n, 2), np.ones(n, int)
    for one in rows:
        own = (p - np.array(one["at"])) @ massing.basis(one["yaw"]).T
        for q in one["parts"]:
            on = massing.within(q, *own.T)
            y[on] = np.where(kind[on] == 2, one["floor"] + top_at(q, own[on, 0], own[on, 1]), np.maximum(y[on], one["floor"] + top_at(q, own[on, 0], own[on, 1])))
            kind[on] = 1
    under = y.copy()
    more = []
    for x, z, r, top in trees:
        on = np.hypot(p[:, 0] - x, p[:, 1] - z) < r
        y[on] = high(p[on, 0], p[on, 1]) + top - dice.uniform(0, 6, on.sum())
        kind[on] = 1
        # Three of four pulses go on through the leaves and come back from between them, few from the bottom.
        some = np.flatnonzero(on & (dice.random(n) < 0.75))
        more.append(np.c_[p[some], y[some] - dice.uniform(1, 5, len(some)), np.ones(len(some)), np.full(len(some), 2)])
        few = np.flatnonzero(on & (dice.random(n) < 0.08))
        more.append(np.c_[p[few], under[few], np.where(under[few] - high(p[few, 0], p[few, 1]) < 0.1, 2, 1), np.full(len(few), 3)])
    all_ = np.vstack([np.c_[p, y, kind, nth], *more])
    return dict(x0=all_[:, 0], z0=all_[:, 1], y0=(all_[:, 2] + datum + dice.normal(0, 0.02, len(all_))).astype("f4"), kind0=all_[:, 3].astype("u1"), nth0=all_[:, 4].astype("u1"))


def place(folder, rows, high, points, line, changes, plan):
    """The files that tools/streets leaves of a town, as far as houses need them."""
    plane = Plane(*AT)
    (folder / "map").mkdir(parents=True, exist_ok=True)
    (folder / "town").mkdir(exist_ok=True)
    osm, n = ['<osm version="0.6">'], 0
    for one in rows:
        ring, refs = one.get("ring") or outline(one), []
        for x, z in ring:
            n += 1
            refs.append(n)
            osm.append(f'<node id="{n}" lon="{plane.lon + x / plane.east:.9f}" lat="{plane.lat - z / plane.north:.9f}"/>')
        osm.append(f'<way id="{one["id"]}">' + "".join(f'<nd ref="{r}"/>' for r in [*refs, refs[0]]) + '<tag k="building" v="yes"/></way>')
    (folder / "map/map.osm").write_text("\n".join([*osm, "</osm>"]))
    far = 0.002
    (folder / "map/map.json").write_text(json.dumps({"box": [AT[0] - far, AT[1] - far, AT[0] + far, AT[1] + far]}))
    (folder / "map/changes.json").write_text(json.dumps(changes))
    g = np.arange(-80, 81, 2.0)
    data, how = pack(high(*np.meshgrid(g, g)), np.zeros((80, 80)))
    (folder / "town/land.bin").write_bytes(data)
    (folder / "town/town.json").write_text(json.dumps({"land": {"x": -80, "z": -80, "cell": 2, "rows": 81, "columns": 81, "file": "land.bin", **how}}))
    (folder / "town/buildings.json").write_text(json.dumps([{"id": f"way/{one['id']}", "use": "yes", "name": "", "height": 3.2, "known": one.get("known", "guess"), "middle": one.get("middle", one["at"])} for one in rows]))
    (folder / "town/network.json").write_text(json.dumps({"lanes": [{"points": [v for x, z in line for v in (x, 0.0, z)]}]}))
    np.savez(folder / "points.npz", **{"names": np.array(["none"]), **points})
    (folder / "styles.json").write_text(json.dumps(STYLES))
    (folder / "plan.json").write_text(json.dumps({"map": "map", "town": "town", "surveys": ["none"], "points": "points.npz", "style": "styles.json", **plan}))
    return json.loads((folder / "plan.json").read_text())


def close(true, found, dice, most=0.3):
    """The roof that came out over the sea is the one that went in."""
    lift = lambda one, floor: {**one, "parts": [{**p, "eave": p["eave"] + floor} for p in one["parts"]]}
    off, wrong = agree(lift(true, true["floor"]), lift(found, found["base"]), dice)
    assert off < most and wrong < 0.25, (true["id"], off, wrong, true, found)


def grounded(one, high):
    """No window below the soil, no wall that ends in the air."""
    turn = massing.basis(one["yaw"])
    for p in one["parts"]:
        c = massing.corners(one, p)
        assert (one["base"] - one["deep"] <= high(c[:, 0], c[:, 1]) + 0.35).all(), ("a wall ends over its ground", one)
        for side, (a, b) in enumerate(((3, 2), (2, 1), (1, 0), (0, 3))):
            along = np.linspace(c[a], c[b], 9)
            assert one["base"] + p["soil"][side] >= high(*along.T).max() - 0.5, ("soil before a window", one, side)


def circle(x, z, r, many, from_=0.0, to=math.tau):
    """Points on it, the last left out where it goes round."""
    return [[x + r * math.cos(a), z + r * math.sin(a)] for a in (from_ + (to - from_) * np.arange(many) / (many if to - from_ > 6.2 else many - 1))]


def closed(tower):
    """The outline of all parts together is walled, as long as it is and nowhere else, wherever a round part meets another or a box."""
    from shapely import union_all
    from tools.houses.dress import clear, footprint
    boxed = lambda *b: part(b, "flat", 4.0)
    for parts in ([tower(0, 0, 4, "flat", 4.0), tower(7.9, 0, 4, "flat", 4.0)], [tower(0, 0, 4, "flat", 4.0), boxed(4, -6, 10, 6)], [tower(0, 0, 4, "flat", 4.0), boxed(3, -1, 10, 1.5)],
                  [tower(0, 0, 4, "flat", 4.0), tower(6, 0, 4, "flat", 4.0), tower(3, 5, 4, "flat", 4.0)], [tower(0, 0, 4, "flat", 4.0), boxed(-1, 2, 8, 9), boxed(8, 2, 12, 9)],
                  # A finger's breadth apart, side by side and one in the other's place.
                  [tower(0, 0, 6, "flat", 4.0), tower(11.8, 1.53, 6, "flat", 4.0)], [tower(0, 0, 6, "flat", 4.0), boxed(6, -4, 10, 4)], [tower(0, 0, 4, "flat", 4.0), tower(0, 0, 4, "flat", 4.0)]):
        whole = union_all([Polygon(footprint(p)) for p in parts])
        rows = [w for k in range(len(parts)) for w in clear(parts, k)]
        long = sum(math.dist(a, b) for _, a, b, *_ in rows)
        assert abs(long - whole.length) < 0.1 and all(whole.boundary.distance(LineString([a, b]).centroid) < 0.01 for _, a, b, *_ in rows), (long, whole.length, parts)
    # A low one before a high one leaves what stands over its roof.
    rows = [w for w in clear([tower(0, 0, 4, "flat", 7.0), tower(6, 0, 4, "flat", 3.0)], 0)]
    assert {round(low, 1) for *_, low, _ in rows} == {0.0, 3.0} and abs(sum(math.dist(a, b) for _, a, b, *_ in rows) - Polygon(footprint(tower(0, 0, 4, "flat", 7.0))).length) < 0.01, rows
    # What stands beside the corner of its square is no party wall.
    out = Path(tempfile.mkdtemp())
    dress({"houses": [{"id": "a", "at": [0, 0], "yaw": 0.0, "parts": [tower(0, 0, 5, "flat", 3.0)]}, {"id": "b", "at": [0, 0], "yaw": 0.0, "parts": [part([3.6, -8, 5, -5.15], "flat", 3.0)]}]}, {**STYLES, "styles": {"house": {**STYLES["styles"]["house"], "zones": [{"rows": {"street": "gable", "front": "wall", "party": "wall"}}]}}}, out)
    kinds = json.loads((out / "index.json").read_text())["kinds"]
    r = np.fromfile(out / "records.bin", "<f4").reshape(-1, FIELDS)
    assert any(kinds[int(v[12])] == "gable" and abs(v[11] + 5.15) < 0.01 for v in r), "a tower's square makes a party wall"
    shutil.rmtree(out)


def towers(work, dice):
    high = lambda x, z: 30 + np.asarray(x, float) * 0.2 + 0 * np.asarray(z, float)
    tower = lambda x, z, r, roof, eave, rise=0.0: {**part([x - r, z - r, x + r, z + r], roof, eave, rise), "round": True}
    # Two that touch, and a third at the end of a passage of two metres.
    tanks = [*circle(-9, 0, 5, 14, 0.3, 5.4), *circle(-3, -7.5, 4.6, 12, 2.6, 6.75), *circle(8, -4, 4.4, 16, -math.pi + 0.22, math.pi - 0.22)]
    row = [dict(id=1, at=[-20, 24], yaw=0.0, floor=float(high(-25, 0)), ring=(np.array(tanks) + [-20, 24]).tolist(), parts=[tower(-9, 0, 5, "flat", 7.0), tower(-3, -7.5, 4.6, "flat", 5.0), tower(8, -4, 4.4, "flat", 3.4)]),
           dict(id=2, at=[18, 18], yaw=0.0, floor=float(high(18, 0)), ring=circle(18, 18, 4, 12, 0.2, 0.2 + math.tau), parts=[tower(0, 0, 4, "cone", 4.0, 1.8)]),
           dict(id=3, at=[45, 22], yaw=0.0, floor=float(high(45, 0)), ring=circle(45, 22, 3.8, 8, 0.1, 0.1 + math.tau), parts=[tower(0, 0, 3.8, "flat", 3.0)]),
           dict(id=4, at=[18, -18], yaw=0.3, floor=float(high(18, 0)), parts=[part([-5, -4, 5, 4], "gable", 3.4, 1.6, 0)])]
    plan = place(work / "round", row, high, survey(row, high, [(45, 22, 8, 25)], dice), [[-70, 0], [70, 0]], {}, {})
    said = scattered.make(plan, work / "round")
    by = {h["id"]: h for h in said["houses"]}
    assert [len(by[f"way/{i}"]["parts"]) for i in (1, 2, 3)] == [3, 1, 1] and all(p["round"] for i in (1, 2, 3) for p in by[f"way/{i}"]["parts"]) and not any("round" in p for p in by["way/4"]["parts"]), by
    assert [by[f"way/{i}"]["seen"] for i in (1, 2, 3, 4)] == [True, True, False, True], [(h["id"], h["seen"], h["off"]) for h in said["houses"]]
    for one in row[:2]:
        got = by[f"way/{one['id']}"]
        for p in one["parts"]:
            middle = np.array(one["at"]) + [(p["box"][0] + p["box"][2]) / 2, (p["box"][1] + p["box"][3]) / 2]
            q = min(got["parts"], key=lambda q: math.dist(middle, massing.corners(got, q).mean(0)))
            assert math.dist(middle, massing.corners(got, q).mean(0)) < 0.2 and abs((q["box"][2] - q["box"][0]) - (p["box"][2] - p["box"][0])) < 0.3, (p, q)
            assert q["roof"] == p["roof"] and abs(got["base"] + q["eave"] - one["floor"] - p["eave"]) < 0.25 and abs(q["rise"] - p["rise"]) < 0.3, (p, q, got["base"])
    # A corner, a bay window and an ell are no towers, though four points of any rectangle lie on a circle.
    bay = [[-6, -4], [6, -4], [6, 4], *[[x, 4 + z] for x, z in circle(0, 0, 2.5, 8, 0, math.pi)], [-6, 4]]
    for ring in (outline(row[3]), [[0, 0], [9, 0], [9, 4], [4, 4], [4, 9], [0, 9]], bay): assert scattered.rounds(ring) == [], ring
    # Nor is a square whose corners are cut off, and a circle is one with a point drawn twice.
    assert scattered.rounds([[-3, -5], [3, -5], [5, -3], [5, 3], [3, 5], [-3, 5], [-5, 3], [-5, -3]]) == []
    twice = circle(0, 0, 4, 8)
    assert len(scattered.rounds([*twice[:1], *twice[:5], *twice[4:]])) == 1
    for turns in ([0, 52, 103, 155, 206, 258, 309], [0, 52, 90, 142, 180, 232, 270, 322]): assert len(scattered.rounds([[4 * math.cos(math.radians(t)), 4 * math.sin(math.radians(t))] for t in turns])) == 1, turns
    closed(tower)
    # Of two towers the laser saw the roof of one and bare ground in the other. One roof seen at a single spot has no slope.
    x, z = (v.ravel() for v in np.meshgrid(np.arange(-12, 12, 0.5), np.arange(-6, 6, 0.5)))
    west, east = [-4.0, 0.0, 4.3], [4.0, 0.0, 4.0]
    roof = np.hypot(x + 4, z) < 4.3
    pair = scattered.cylinders([west, east], x, z, roof * 3.0, roof)
    assert [p["eave"] for p in pair["parts"]] == [3, 3] and pair["blind"] == [1], pair
    assert scattered.cylinders([west, east], x, z, 0 * x, roof & False) is None
    at_once = scattered.cylinders([[0, 0, 5]], np.zeros(8), np.zeros(8), np.full(8, 4.0), np.ones(8, bool))
    assert at_once["parts"][0]["eave"] == 4 and at_once["parts"][0]["roof"] == "flat", at_once
    # A bough over bare ground is no steep cone with its eaves in the soil, and a tower half seen is judged by what stands in it.
    rows = [(r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n), h) for r, h, n in ((0.2, 3.5, 8), (2.2, 1.6, 24), (3.4, 0.0, 12)) for k in range(n)]
    x, z, y = np.array(rows).T
    bough = scattered.cylinders([[0, 0, 4]], x, z, y, y > 0.5)["parts"][0]
    assert bough["roof"] == "flat" and abs(bough["eave"] - 1.6) < 0.1, bough
    bed = np.array([(x, z) for x in np.arange(-20, 28, 1.0) for z in np.arange(-14, 14, 1.0)])
    in_, there = np.hypot(bed[:, 0], bed[:, 1]) < 6, np.hypot(bed[:, 0] - 11, bed[:, 1]) < 5
    for share in (0.3, 0.6):
        y = np.where(in_, 4.0, np.where(there & (dice.random(len(bed)) < share), 5.0, 0.0))
        cloud = {"x": bed[:, 0], "z": bed[:, 1], "y": y, "kind": np.where(y > 0, 1, 2), "nth": np.ones(len(bed), int), "tree": cKDTree(bed)}
        both = scattered.seen([*circle(0, 0, 6, 16, 0.12, math.tau - 0.12), *circle(11, 0, 5.02, 14, -math.pi + 0.14, math.pi - 0.14)], cloud, lambda x, z: 0 * np.asarray(x, float), (0, 0), 9)
        assert both and sorted(p["eave"] for p in both["parts"]) == [4, 4 if share < 0.5 else 5], (share, both)
    # Walls all round, but none inside its neighbour, and each looks out.
    for name in ("houses-round",):
        dress(said, STYLES, work / name)
        (work / f"{name}.json").write_text(json.dumps(said))
        index = json.loads((work / name / "index.json").read_text())
        r = np.fromfile(work / name / "records.bin", "<f4").reshape(-1, FIELDS)
        r = np.concatenate([r[s["strips"][0]:s["strips"][0] + s["strips"][1]] for s in index["sections"]])
        middle = np.c_[r[:, 3] + r[:, 0] * r[:, 16] / 2, r[:, 11] + r[:, 8] * r[:, 16] / 2]
        for one in said["houses"][:3]:
            around = 0.0
            for k, p in enumerate(one["parts"]):
                c, far = massing.corners(one, p).mean(0), (p["box"][2] - p["box"][0]) / 2
                off = middle - c
                here = (np.abs(np.hypot(*off.T) - far) < 0.15) & (np.abs(off @ np.array([1, 0]) * r[:, 0] + off @ np.array([0, 1]) * r[:, 8]) < 0.9)
                assert here.any() and (r[here, 2] * off[here, 0] + r[here, 10] * off[here, 1] > 0).all(), ("a wall of a tower looks inwards", one["id"])
                for j, other in enumerate(one["parts"]):
                    if j == k: continue
                    low = here & (np.hypot(*(middle - massing.corners(one, other).mean(0)).T) < (other["box"][2] - other["box"][0]) / 2 - 0.4)
                    assert (r[low, 7] >= one["base"] + other["eave"] - 0.1).all(), ("a wall inside the next tower", one["id"])
                foot = here & (r[:, 7] < one["base"] - 0.1)
                around += r[foot, 16].sum() / (math.tau * far)
            assert around > 0.85 * len(one["parts"]), ("a tower is open", one["id"], around)
        assert any(index["kinds"][int(n)] == "cone" for s in index["sections"] for n in np.fromfile(work / name / "records.bin", "<f4").reshape(-1, FIELDS)[s["blocks"][0]:s["blocks"][0] + s["blocks"][1], 12]), "no pointed roof"


def bent(work, dice):
    """An inn with two wings around its yard, and what is not one. Then a place without steep roofs, and a wall too short for its pattern."""
    level = lambda x, z: 5.0 + 0 * np.asarray(x, float) + 0 * np.asarray(z, float)
    # One wing along the road, the other at 35 degrees to it. They share a corner.
    wings = [dict(at=[-14, -10], yaw=0.0, floor=5.0, parts=[part([-14, -4, 14, 4], "flat", 6.0)]), dict(at=[11.2, -2.5], yaw=-math.radians(35), floor=5.0, parts=[part([-15, -4, 15, 4], "flat", 6.0)])]
    both = unary_union([Polygon(outline(w)) for w in wings])
    assert both.geom_type == "Polygon"
    ring = np.array(both.exterior.coords[:-1])
    pieces = massing.wings(ring)
    assert len(pieces) == 2 and abs(sum(Polygon(p).area for p in pieces) - both.area) < 0.01 and Polygon(pieces[0]).area >= Polygon(pieces[1]).area, pieces
    # Walls look four ways, so that a heading is one within a quarter turn.
    lies = [math.degrees(massing.heading(p)) for p in pieces]
    assert all(min(abs((a - v + 45) % 90 - 45) for a in lies) < 3 for v in (0, -35)), lies
    # Turned, moved and drawn the other way round, or from another corner, it is cut in the same place.
    for turned in ((ring @ massing.basis(0.7).T + [300, -90])[::-1], np.roll(ring, 3, 0)):
        assert np.allclose(sorted(Polygon(p).area for p in massing.wings(turned)), sorted(Polygon(p).area for p in pieces), atol=0.5), turned
    square = lambda x0, z0, x1, z1: Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    for name, one in (("a box", square(0, 0, 20, 9)), ("an ell", square(0, 0, 20, 9).union(square(0, 0, 9, 24))), ("a cut corner", Polygon([(0, 0), (20, 0), (20, 6), (17, 9), (0, 9)])),
                      ("too small", Polygon(massing.wings(ring)[0]).intersection(square(-28, -14, -20, -6)))):
        assert len(massing.wings(one.exterior.coords[:-1])) == 1, name
    (work / "bent").mkdir()
    np.savez(work / "bent/points.npz", names=np.array(["none"]), **survey(wings, level, [], dice))
    np.savez(work / "bent/ground.npz", height=np.full((81, 81), 5.0), at=np.array([-80.0, -80.0]), step=2.0)
    plane = Plane(*AT)
    plan = {"outlines": [{"id": "inn", "ring": ring.tolist()}], "ground": "ground.npz", "frame": {"at": [plane.lon, plane.lat], "is": [0, 0], "metres": [plane.east, plane.north]}, "streets": [[[-70, 20], [70, 20]]],
            "surveys": ["none"], "points": "points.npz", "wings": True}
    said = scattered.make(plan, work / "bent")["houses"]
    whole = scattered.make({**plan, "wings": False}, work / "bent")["houses"]
    assert [h["id"] for h in said] == ["inn", "inna"] and all(h["seen"] and h["off"] < 0.4 for h in said) and len(whole) == 1, said
    built = lambda houses: unary_union([Polygon(massing.corners(h, p)) for h in houses for p in h["parts"]])
    wrong = [built(h).symmetric_difference(both).area / both.area for h in (said, whole)]
    assert wrong[0] < 0.12 and wrong[0] < 0.7 * wrong[1] and sum(len(h["parts"]) for h in said) < len(whole[0]["parts"]), (wrong, [len(h["parts"]) for h in said + whole])

    # A wing never takes the name of another house, of the map or by hand.
    other = {"id": "inna", "ring": [[40, 40], [50, 40], [50, 48], [40, 48]]}
    hand = {"at": [45, 44], "yaw": 0.0, "parts": [part([-5, -4, 5, 4], "flat", 3.0)], "use": "yes"}
    # Nor is half of an outline lost that is no simple ring: two squares that touch in a corner, and one around a yard.
    for wrong, word in (({"outlines": [*plan["outlines"], other]}, "inna"), ({"given": {"inna": hand}}, "inna"),
                        ({"outlines": [{"id": "eight", "ring": [[0, 0], [10, 0], [10, 10], [20, 10], [20, 20], [10, 20], [10, 10], [0, 10]]}]}, "eight"),
                        ({"outlines": [{"id": "bow", "ring": [[0, 0], [10, 10], [10, 0], [0, 10]]}]}, "bow"),
                        ({"outlines": [{"id": "line", "ring": [[0, 0], [10, 10]]}]}, "line")):
        try: scattered.make({**plan, **wrong}, work / "bent")
        except SystemExit as no: assert word in str(no), no
        else: raise AssertionError(("taken without a word", word))
    # A house that nobody saw has no steeper roof than the place allows.
    pitch = lambda steep: max(p["rise"] / (min(p["box"][2] - p["box"][0], p["box"][3] - p["box"][1]) / 2) for p in scattered.guessed(other["ring"], 2.7, 9.0, steep)["parts"])
    assert abs(pitch(0.4) - 0.4) < 0.01 and abs(pitch(1.2) - 0.7) < 0.01, (pitch(0.4), pitch(1.2))
    cone = lambda steep: scattered.guessed(circle(0, 0, 4, 16), 2.7, 9.0, steep)["parts"][0]["rise"] / 4
    assert abs(cone(0.1) - 0.1) < 0.02 and abs(cone(1.2) - 0.35) < 0.02, (cone(0.1), cone(1.2))

    # What rises a metre in a metre is a roof in the Alps and a bough in a town of flat ones.
    x, z = (v.ravel() for v in np.meshgrid(np.arange(-3.75, 4, 0.5), np.arange(-3.75, 4, 0.5)))
    steep = 3.0 + (4 - np.abs(z))
    assert massing._best(steep, x, z, 1.9)[1] == "gable" and massing._best(steep, x, z, 1.9, massing.usual({"roofs": {"steep": 0.6}}))[1] == "flat"
    assert massing.usual({}) == massing.USUAL
    try: massing.usual({"roofs": {"steeep": 1}})
    except SystemExit as no: assert "steeep" in str(no)
    else: raise AssertionError("a word that nobody knows is taken")

    # A window, a window and a door are nine metres. On six there is a window, if the styles say so, and on one there is none.
    row = {"repeat": [["window", 3.0], ["window", 3.0], ["door", 3.0]], "least": 0.95, "plain": "wall"}
    house = lambda long: {"houses": [{"id": "s", "at": [0, 0], "yaw": 0.0, "parts": [part([-long / 2, -4, long / 2, 4], "flat", 2.9)]}]}
    for fewer, long, windows in ((False, 6, 0), (True, 6, 2), (True, 3, 1), (True, 1, 0), (True, 9, 2)):
        dress(house(long), {**STYLES, **({"fewer": True} if fewer else {}), "styles": {"house": {**STYLES["styles"]["house"], "zones": [{"rows": {"street": row, "front": "wall", "side": "wall", "back": "wall", "party": "wall"}}]}}, "choose": [], "named": {}}, work / "houses-short")
        kinds = json.loads((work / "houses-short/index.json").read_text())["kinds"]
        found = sum(kinds[int(r[12])] == "window" for r in np.fromfile(work / "houses-short/records.bin", "<f4").reshape(-1, FIELDS))
        assert found == windows, (fewer, long, found)


def main(work):
    dice = np.random.default_rng(11)
    # The ground climbs to the north, where z is negative. The road runs along z = 0.
    high = lambda x, z: 60 - np.asarray(z, float) * 0.25 + 0 * np.asarray(x, float)
    row = [dict(id=1, at=[-45, -16], yaw=0.0, floor=float(high(0, -11)) + 0.4, parts=[part([-6, -4, 6, 4], "gable", 3.0, 2.0, 0)]),
           dict(id=2, at=[-20, 15], yaw=math.pi, floor=float(high(0, 10)), parts=[part([-5, -4, 5, 4], "gable", 2.8, 1.8, 0)]),
           dict(id=3, at=[8, -18], yaw=0.0, floor=float(high(0, -13)), parts=[part([-8, -4, 8, 4], "flat", 3.4)]),
           dict(id=4, at=[35, -15], yaw=0.0, floor=float(high(0, -11)), parts=[part([-4, -3, 4, 3], "flat", 2.9)]),
           dict(id=5, at=[55, 14], yaw=math.pi, floor=float(high(0, 10)), parts=[part([-4, -3, 4, 3], "flat", 2.9)], known="map")]
    trees = [(15, -18, 5, 24), (35, -15, 9, 30), (55, 14, 9, 28)]
    plan = place(work / "hill", row, high, survey(row, high, trees, dice), [[-70, 0], [70, 0]], {}, {})
    said = scattered.make(plan, work / "hill")
    by = {h["id"]: h for h in said["houses"]}
    assert [by[f"way/{i}"]["seen"] for i in range(1, 6)] == [True, True, True, False, False], [(h["id"], h["seen"], h["off"]) for h in said["houses"]]
    for one in row[:2]: close(one, by[f"way/{one['id']}"], dice)
    for h in said["houses"]:
        grounded(h, high)
        assert max(p["eave"] + p["rise"] for p in h["parts"]) < 8, ("a tree became a house", h)
        # It looks at the road, on whichever side of that it stands.
        look = np.array([0.0, 1.0]) @ massing.basis(h["yaw"])
        assert look[1] * h["at"][1] < 0, ("it turns its back on the road", h)
    # Above the road the hill lies against the back, below it against nothing, and there the wall goes down.
    assert by["way/1"]["parts"][0]["soil"][2] > 1.0 and by["way/1"]["parts"][0]["soil"][0] < 0.2 and by["way/2"]["deep"] > 1.0, (by["way/1"], by["way/2"])
    # Twelve metres high, with a mast and a shaft that the laser looked down: a few points are far off, and it is a house all the same. Boughs over a roof are none.
    tower = dict(id=9, at=[0, 0], yaw=0.0, floor=0.0, parts=[part([-7, -6, 7, 6], "flat", 12.0)])
    level = lambda x, z: 0 * np.asarray(x, float) + 0 * np.asarray(z, float)
    for what in ("whole", "shaft", "boughs"):
        cloud = survey([tower], level, [], np.random.default_rng(5))
        cloud = {k[:-1]: v.copy() for k, v in cloud.items() if k.endswith("0")}
        x, z, on = cloud["x"], cloud["z"], np.maximum(np.abs(cloud["x"]) / 7, np.abs(cloud["z"]) / 6) < 0.9
        thin = np.random.default_rng(6).random(len(x))
        if what == "shaft": cloud["y"][on & (thin < 0.05)] -= 9
        if what == "boughs": cloud["y"][on] += (6 * thin[on] - 3)
        cloud["tree"] = scattered.cKDTree(np.c_[x, z])
        one = scattered.seen(outline(tower), cloud, level, (0, 0), 20)
        if what == "boughs": assert one is None, ("a tangle of boughs is a roof", one)
        else: assert one and one["off"] < 0.5 and abs(max(p["eave"] for p in one["parts"]) - 12) < 0.5, (what, one)
    # A shed at the back of an inn, dug into the hill, leaves its floor where it was. A house that is all low goes down.
    slope = lambda x, z: np.where(np.asarray(z) > 4, 0.0, 1.0)
    inn, shed, low = part([-10, -5, 10, 5], "flat", 5.0), part([-2, -8, 2, -5], "flat", 2.8), part([-10, -5, 10, 5], "flat", 2.8)
    bases = [scattered.settled({"at": [0, 0], "yaw": 0.0, "from": 0.0, "parts": parts}, slope)["base"] for parts in ([inn], [inn, shed], [low])]
    assert np.allclose(bases, [1.0, 1.0, 0.7], atol=0.01), bases
    # A wall of a storey and a half is one storey if somebody says how low one may be.
    tall = {"houses": [{"id": "t", "at": [0, 0], "yaw": 0.0, "parts": [part([-5, -4, 5, 4], "flat", 4.6)]}]}
    counts = []
    for low in ({}, {"low": 2.4}):
        dress(tall, {**STYLES, "styles": {**STYLES["styles"], "house": {**STYLES["styles"]["house"], **low}}}, work / "houses-tall")
        rows = np.fromfile(work / "houses-tall/records.bin", "<f4").reshape(-1, FIELDS)
        window = json.loads((work / "houses-tall/index.json").read_text())["kinds"].index("window")
        counts.append(sorted({round(float(r[7]), 2) for r in rows if int(r[12]) == window}))
    assert counts == [[0.0, 2.3], [0.0]], counts
    # Nobody knows the one under the tree. It is as high as was asked for, and where the map knows better as high as that, whatever its ground does.
    assert abs(max(p["eave"] for p in by["way/4"]["parts"]) - 2.7) < 0.01 and abs(max(p["eave"] for p in by["way/5"]["parts"]) - (3.2 - 0.65)) < 0.01, (by["way/4"], by["way/5"])
    # A survey that came before the houses saw a bare slope, which has the shape of a roof. The next one is asked. One reading without a height spoils nothing.
    bare, real = survey([], high, [], dice), survey(row, high, trees, dice)
    real["y0"][np.hypot(real["x0"] - 8, real["z0"] + 18).argmin()] = np.nan
    both = {**bare, **{k[:-1] + "1": v for k, v in real.items()}, "names": np.array(["before", "after"])}
    for names in (["before", "after"], ["after", "before"]):
        again = scattered.make(place(work / "bare", row, high, both, [[-70, 0], [70, 0]], {}, {"surveys": names}), work / "bare")
        assert [h["seen"] for h in again["houses"]] == [True, True, True, False, False], (names, again)
        for one, h in zip(row[:2], again["houses"]):
            close(one, h, dice)
            assert math.isfinite(h["off"]), h
    # No door below the soil, and every window that lies over it.
    bank = {"id": "b", "at": [0, 0], "yaw": 0.0, "base": 100.0, "parts": [part([-6, -4, 6, 4], "flat", 3.0)]}
    for soil, some in ((0.0, {"door", "garage", "window"}), (0.8, {"window"}), (1.4, set())):
        bank["parts"][0]["soil"] = [soil] * 4
        dress({"houses": [bank]}, STYLES, work / "houses-bank")
        names = json.loads((work / "houses-bank/index.json").read_text())["kinds"]
        found = {names[int(r[12])] for r in np.fromfile(work / "houses-bank/records.bin", "<f4").reshape(-1, FIELDS)} & {"door", "low door", "garage", "window"}
        assert found == some, (soil, found)
        assert any(names[int(r[12])] == "piles" for r in np.fromfile(work / "houses-bank/records.bin", "<f4").reshape(-1, FIELDS)), ("the piles below the floor are walled up", soil)
    # Nor where a style has a door for all of its wall.
    doors = {**STYLES, "styles": {"house": {**STYLES["styles"]["house"], "zones": [{"floors": 1, "rows": {"street": "door", "front": "wall", "party": "wall"}}]}}, "choose": [], "named": {}}
    for soil, some in ((0.0, True), (0.8, False)):
        bank["parts"][0]["soil"] = [soil] * 4
        dress({"houses": [bank]}, doors, work / "houses-bank")
        names = json.loads((work / "houses-bank/index.json").read_text())["kinds"]
        assert any("door" in names[int(r[12])] for r in np.fromfile(work / "houses-bank/records.bin", "<f4").reshape(-1, FIELDS)) == some, ("a wall that is a door", soil)
    scattered.main(work / "hill/plan.json", work / "houses-hill")
    (work / "houses-hill.json").write_text(json.dumps(said))
    whole(said, STYLES, work / "houses-hill-whole")
    assert not scattered.shifts(plan, work / "hill"), "outlines that lie right are said to lie wrong"
    # The same hill for a place that no map was made of: outlines, a grid of heights and the line of its road.
    g, plane = np.arange(-80, 81, 2.0), Plane(*AT)
    np.savez(work / "hill/ground.npz", height=high(*np.meshgrid(g, g)), at=np.array([-80.0, -80.0]), step=2.0)
    rows = [{"id": f"way/{one['id']}", "ring": outline(one), **({"height": 3.2} if "known" in one else {})} for one in row]
    # Counted from another place than the map's own.
    frame = {"at": [plane.lon + 30 / plane.east, plane.lat - 50 / plane.north], "is": [30, 50], "metres": [plane.east, plane.north]}
    bare = {**{k: v for k, v in plan.items() if k not in ("map", "town")}, "outlines": rows, "ground": "ground.npz", "frame": frame, "streets": [[[-70, 0], [70, 0]]]}
    again = scattered.make(bare, work / "hill")
    assert np.allclose(scattered.Frame(frame).metres(plane.lon, plane.lat), 0, atol=1e-6)
    for one, two in zip(said["houses"], again["houses"], strict=True):
        assert (one["id"], one["seen"], len(one["parts"])) == (two["id"], two["seen"], len(two["parts"])) and np.allclose([*one["at"], one["yaw"], one["base"], one["deep"]], [*two["at"], two["yaw"], two["base"], two["deep"]], atol=0.03), (one, two)
        assert all(np.allclose([*p["box"], p["eave"], p["rise"], *p["soil"]], [*q["box"], q["eave"], q["rise"], *q["soil"]], atol=0.05) for p, q in zip(one["parts"], two["parts"])), (one, two)
    assert not scattered.shifts(bare, work / "hill")

    # A plain by the sea. The survey counts from somewhere else, and whoever drew the map saw one house five metres east of itself.
    flat = lambda x, z: 12.0 + 0 * np.asarray(x, float) + 0 * np.asarray(z, float)
    yaw = 0.6
    row = [dict(id=1, at=[-30, 20], yaw=yaw, floor=12.0, parts=[part([-6, -4, 6, 4], "gable", 3.0, 2.0, 0)]),
           dict(id=2, at=[25, -10], yaw=yaw, floor=12.0, parts=[part([-4, -4, 4, 4], "flat", 8.0), part([4, -4, 14, 4], "gable", 3.5, 2.0, 0)])]
    points = survey(row, flat, [], dice, datum=33.0)
    beside = {**row[0], "ring": (np.array(outline(row[0])) + [5.0, -2.0]).tolist()}
    line = [[-70, 60], [70, 60]]
    plan = place(work / "plain", [beside, row[1]], flat, points, line, {}, {})
    found = scattered.shifts(plan, work / "plain")
    assert list(found) == ["way/1"] and np.hypot(*(np.array(found["way/1"][0]) - [-5.0, 2.0])) < 0.8, found
    said = subprocess.run([sys.executable, "-m", "tools.houses.scattered", str(work / "plain/plan.json"), "--shifts"], cwd=HERE, capture_output=True, text=True, check=True).stdout
    assert said.startswith('"way/1" [') and len(said.splitlines()) == 1, said
    # What it says goes into the corrections of the map, and then the house is where it stands.
    plane = Plane(*AT)
    lantern = {"at": row[1]["at"], "yaw": yaw, "parts": [part([-1.5, -1.5, 1.5, 1.5], "flat", 3.0)], "use": "lantern", "over": 8.0}
    hand = {"at": row[1]["at"], "yaw": yaw, "parts": row[1]["parts"]}
    ring = [[plane.lon + x / plane.east, plane.lat - z / plane.north] for x, z in outline(row[1])]
    changes = {"shift": {"way/1": found["way/1"][0]}, "outlines": {"way/2": ring}}
    plan = place(work / "plain", [beside, {**row[1], "ring": [[24, -11], [26, -11], [26, -9]]}], flat, points, line, changes, {"given": {"way/2": hand, "way/2 lantern": lantern}})
    said = scattered.make(plan, work / "plain")
    by = {h["id"]: h for h in said["houses"]}
    assert all(h["seen"] for h in said["houses"]) and len(said["houses"]) == 3, said
    close(row[0], by["way/1"], dice)
    close(row[1], by["way/2"], dice, 0.05)
    assert by["way/1"]["deep"] < 0.02 and abs(by["way/1"]["base"] - 12) < 0.02 and not any(sum(p["soil"]) for p in by["way/1"]["parts"]), ("level ground is a hill", by["way/1"])
    assert abs(by["way/2 lantern"]["base"] - 20) < 0.02 and by["way/2 lantern"]["deep"] == 0, by["way/2 lantern"]
    # One that went out of a road has the colour of its roof still, which the picture shows where it stood.
    picture = np.full((400, 400, 3), 128, "u1")
    x, z = np.meshgrid(np.arange(400) / 2 - 99.75, np.arange(400) / 2 - 99.75)
    picture[np.hypot(x + 30, z - 20) < 8] = (200, 60, 40)
    Image.fromarray(picture).save(work / "plain/photo.png")
    aside = {**changes, "aside": {"way/1": [0, 30]}}
    plan = place(work / "plain", [beside, row[1]], flat, points, line, aside, {"photo": {"file": "photo.png", "area": {"at": [-100, -100]}, "step": 0.5}})
    red = scattered.make(plan, work / "plain")["houses"][0]
    assert red["roof"][0] > 3 * red["roof"][2] and np.allclose(red["at"], np.add(by["way/1"]["at"], [0, 30]), atol=0.02), red
    # One that somebody measured stands where they say, and its colour is there.
    hand_red = {"at": [-30, 20], "yaw": yaw, "parts": row[0]["parts"]}
    plan = place(work / "plain", [beside, row[1]], flat, points, line, aside, {"given": {"way/1": hand_red}, "photo": {"file": "photo.png", "area": {"at": [-100, -100]}, "step": 0.5}})
    red = scattered.make(plan, work / "plain")["houses"][0]
    assert red["roof"][0] > 3 * red["roof"][2] and red["at"] == [-30, 20], red
    plan = place(work / "plain", [beside, {**row[1], "ring": [[24, -11], [26, -11], [26, -9]]}], flat, points, line, changes, {"given": {"way/2": hand, "way/2 lantern": lantern}})
    town = scattered.Map(work / "plain/map/map.osm", changes)
    town.place(json.loads((work / "plain/map/map.json").read_text())["box"])
    assert abs(town.area("way/2").area - 144) < 2, "a house drawn anew has its old outline"
    scattered.main(work / "plain/plan.json", work / "houses-plain")
    (work / "houses-plain.json").write_text(json.dumps(said))
    for wrong, words in (({"shift": {"way/9": [1, 1]}}, "way/9"), ({"outlines": {"way/9": ring}}, "way/9")):
        try: scattered.Map(work / "plain/map/map.osm", wrong).place([AT[0] - 0.002, AT[1] - 0.002, AT[0] + 0.002, AT[1] + 0.002])
        except SystemExit as no: assert words in str(no)
        else: raise AssertionError("a correction that hits nothing is taken")
    try: scattered.make({**plan, "given": {"way/7": hand}}, work / "plain")
    except SystemExit as no: assert "way/7" in str(no)
    else: raise AssertionError("a house that is on no map is taken")
    try: scattered.make({**plan, "given": {"way/2": {"yaw": 0.0, "parts": []}}}, work / "plain")
    except SystemExit as no: assert "way/2 is given without at" in str(no)
    else: raise AssertionError("a house without a place is taken")
    towers(work, dice)
    bent(work, dice)
    print("PASS houses that stand alone, round ones too, on a hill and on a plain")


if __name__ == "__main__": main(Path(sys.argv[1]))
