"""Two invented roads, each cut into stretches: python3 tests/road.py FOLDER

One runs south along a coast, the other east over high dry ground in the other half of the earth, driven on the left. Hills, map, bridge, inventory and laser survey are made from the same
few formulas, so what the tools find can be told right from wrong, and two neighbours can be laid side by side. tests/anka_onward.gd drives over the same line. No real place is in here.
"""
import json
import math
import re
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from houses import STYLES  # noqa: E402
from tools.houses import scattered  # noqa: E402
from tools.landscape import far, growth, heights, onward, shore, swell  # noqa: E402
from tools.streets import bridge, build, crossings, profile, route  # noqa: E402
from tools.streets.town import Map, Plane  # noqa: E402

LONG, OVER = 512, 704
# Where the bridge is, seen along the road: its line on the map, and the deck that really spans something.
MAP, DECK = (640, 700), (652, 688)
# The first stretch ends at 256.
HOUSES = (186, 246, 330)
# One across the road lies on both sides of that.
LONE = 256


class Road:
    """`along` 1: it runs south with the sea to the west. 0: it runs east, and there is no sea."""

    def __init__(self, folder, along, lat, lon, high, side):
        self.at, self.along, self.plane, self.high, self.side = Path(folder), along, Plane(lat, lon), high, side
        shutil.rmtree(self.at, ignore_errors=True)
        self.at.mkdir(parents=True)

    def bend(self, t): return 40 * np.sin(np.asarray(t, float) / 150)

    def spot(self, t, off=0.0):
        """On the road's map, in metres from the middle of the first stretch."""
        side = float(self.bend(t)) + off
        return (side, float(t)) if self.along else (float(t), side)

    def degrees(self, p): return self.plane.lon + p[0] / self.plane.east, self.plane.lat - p[1] / self.plane.north

    def bank(self, t): return self.high + 8 * np.sin(np.asarray(t, float) / 300)

    def height(self, x, z):
        t, o = (z, x) if self.along else (x, z)
        beside = o - self.bend(t)
        y = self.bank(t) + np.sign(beside) * np.maximum(np.abs(beside) - 8, 0) * 0.15
        gully = np.clip(1 - np.maximum(np.abs(t - sum(DECK) / 2) - 12, 0) / 6, 0, 1)
        y = y - 10 * gully
        if self.along:
            wet = np.clip((-120 - beside) / 20, 0, 1)
            y = y * (1 - wet) - 9 * wet
        return y

    def above(self, x, z):
        """What a laser finds on it: the deck, and one tree every 40 metres."""
        t, o = (z, x) if self.along else (x, z)
        beside = o - self.bend(t)
        out = np.where((np.abs(beside) < 5) & (np.abs(t - sum(DECK) / 2) <= 18), np.maximum(self.bank(t) - self.height(x, z), 0), 0.0)
        dt, do = (t + 20) % 40 - 20, beside - 60
        return np.maximum(out, 9 * np.clip(1.3 - (np.hypot(dt, do) / 4.5) ** 2 * 1.3, 0, 1))


def ask(collection, box):
    """What the server would say: two summers of photographs, and one laser survey."""
    south, west, north, east = box
    whole = [west - 1, south - 1, east + 1, north + 1]
    if collection == "naip":
        return [{"id": i, "bbox": b, "properties": {"datetime": day + "T00:00:00Z"}, "assets": {"image": {"href": f"https://nowhere.example/{i}.tif?key"}}}
                for i, b, day in (("old", whole, "2012-05-01"), ("part", [west, south, (west + east) / 2, north], "2022-05-02"), ("new", whole, "2022-05-01"), ("left", [west, south, west + 0.6 * (east - west), north], "2016-05-01"), ("more", [west + 0.1 * (east - west), south, west + 0.7 * (east - west), north], "2016-05-02"),
                                  ("other", [0, 0, 1, 1], "2024-01-01"))]
    kind = collection.rsplit("-", 1)[1]
    return [{"id": f"SURVEY-{kind}-1", "bbox": [west - 1, south - 1, 0, east + 1, north + 1, 9], "properties": {"end_datetime": "2018"}, "assets": {"data": {"href": f"https://nowhere.example/{kind}.tif"}}}]


def cut(road):
    line = [road.degrees(road.spot(t)) for t in range(-1000, 2400, 10)]
    own = [-192, -512, 256, 256] if road.along else [-512, -192, 256, 256]
    # Its map knows 64 metres beside that and `over` beyond the end where the road goes on.
    half = (320, 960) if road.along else (960, 320)
    first = {"id": "one", "own": own, "box": [road.plane.lat - half[1] / road.plane.north, road.plane.lon - half[0] / road.plane.east, road.plane.lat + half[1] / road.plane.north, road.plane.lon + half[0] / road.plane.east]}
    style = {"rules": {"country": True, "side": road.side}, "colour": {"shade": 0.04}, "growing": {"trees": [{"kind": "round"}], "scrub": [{"kind": "ball"}], "green": 0.0, "free": {"primary": 6}}, **({"shore": {"way": [1, 0]}, "summers": 3, "houses": {"style": "../../styles.json"}} if road.side == "right" else {})}
    plan = {"line": line, "first": first, "names": ["two", "three"], "long": LONG, "over": OVER, "beside": [192, 256], "models": ["best.tif"], "style": {**style, "ground": {"moved": [{"line": [[*road.degrees(road.spot(t)), 9.0] for t in (at, at + 40)], "cut": 1.0, "reach": 300} for at in (-600, 2200)]}}, "each": {"two": {"growing": {"green": 0.1}}}, "water": 0.0}
    # The surface of an earlier run, of which nobody knows the year.
    (road.at / "sources/stretches/two").mkdir(parents=True, exist_ok=True)
    for name in ("tops", "far", "far_ground", "far_photo"): (road.at / f"sources/stretches/two/{name}.json").write_text("{}")
    onward.onward(plan, road.at / "sources/stretches", ask=lambda kind, box: [] if kind.endswith("dsm") else ask(kind, box))
    assert not (road.at / "sources/stretches/two/tops.json").exists(), "the surface of an earlier run is taken for that of the new survey"
    made = onward.onward(plan, road.at / "sources/stretches", ask=ask)
    assert [m["id"] for m in made] == ["one", "two", "three"]
    side = 3 if road.along else 2
    assert [m["ends"] for m in made] == [[side], [side - 2, side], [side - 2, side]], [m["ends"] for m in made]
    for a, b in zip(made, made[1:]):
        by = [q - p for p, q in zip(a["at"], b["at"])]
        assert all(v % onward.APART == 0 for v in by) and all(v % onward.GRID == 0 for m in (a, b) for v in m["own"]), "tiles of plants would be cut"
        ends = [a["at"][k % 2] + a["own"][k] for k in range(4)], [b["at"][k % 2] + b["own"][k] for k in range(4)]
        assert ends[0][side] == ends[1][side - 2], ("a gap between two stretches, or both draw the same", ends)
        assert b["own"][side] - b["own"][side - 2] == LONG
    # The road crosses at the same place on both flat maps, and is where it is.
    for m in made[1:]:
        s, w, n, e = m["box"]
        plane = Plane((s + n) / 2, (w + e) / 2)
        for t in range(-60, 61, 20):
            t += made[0]["own"][side] + (0 if m["id"] == "two" else LONG)
            p = plane.metres(*road.degrees(road.spot(t)))
            assert math.dist([p[0] + m["at"][0], p[1] + m["at"][1]], road.spot(t)) < 0.05, ("the road jumps from map to map", m["id"], t)
        # Whoever drives on by itself is sent to a point on the road that both know.
        for k, on in zip(m["ends"], m["on"]):
            t = on[side - 2] + m["at"][side - 2]
            assert math.dist([on[0] + m["at"][0], on[1] + m["at"][1]], road.spot(t)) < 0.6, "the way on leads beside the road"
            edge = m["own"][k]
            # Measured along a road that bends.
            assert 440 < (on[k % 2] - edge) * (1 if k > 1 else -1) <= onward.ON, ("the way on ends elsewhere", on, edge)
    # Plans of an earlier run that had hills are gone.
    assert not list((road.at / "sources/stretches/two").glob("far*.json")), "the hills of an earlier run stay planned"
    # Earth that was moved is known where it was, and nowhere else.
    moved = [json.loads((road.at / f"sources/stretches/{name}/ground.json").read_text()).get("moved", []) for name in ("two", "three")]
    assert [[round(road.plane.metres(*m["line"][0][:2])[road.along]) for m in some] for some in moved] == [[-600], [2200]], moved
    folder = road.at / "sources/stretches/two"
    read = lambda name: json.loads((folder / name).read_text())
    assert read("aerial.json")["photo"] == ["https://nowhere.example/new.tif", "https://nowhere.example/part.tif"] and "2012" not in read("aerial.json")["about"], "not the newest photographs, or not the widest first"
    assert read("growth.json")["model"] == ["sign:https://nowhere.example/hag.tif"] and "SURVEY" in read("growth.json")["about"]
    tops = read("tops.json")
    assert tops["model"] == ["sign:https://nowhere.example/dsm.tif"] and tops["grid"] == read("growth.json")["grid"] and tops["else"] > 9000 and "SURVEY" in tops["about"], "nobody can tell a crag from a tree"
    # An older summer serves for the yellow line alone, and only if asked for. The one that shows half of the ground is part of its year.
    older = read("roads.json")["paint"].get("older", [])
    assert [Path(p).stem for p in older] == (["aerial_fine_2012"] if road.side == "right" else []) == [p.stem for p in folder.glob("aerial_fine_*.json")], ("which summers", older)
    if older: assert read("aerial_fine_2012.json")["photo"] == ["https://nowhere.example/old.tif"] and read("aerial_fine_2012.json")["area"] == read("aerial_fine.json")["area"], "the older picture shows another piece"
    assert read("colour.json")["shade"] == 0.04 and read("colour.json")["high"] == read("growing.json")["high"], "nobody can tell a shadow from a wood"
    # One whose outline lies aslant in its bounds knows no more than that outline.
    whole = {"id": "aslant", "bbox": [0, 0, 1, 1], "geometry": {"type": "Polygon", "coordinates": [[[0, 0.2], [0.8, 0], [1, 0.8], [0.2, 1], [0, 0.2]]]}}
    assert abs(onward.covers([0, 0, 1, 1], whole) - 0.68) < 1e-9 and onward.covers([0, 0, 1, 1], {**whole, "geometry": None}) == 1, "the corners outside of a photograph count as known"
    # Two sheets of 60% each that lie over one another know 70%, not all.
    assert "2016" not in "".join(p.name for p in folder.iterdir()), "a summer that shows two thirds counts as whole"
    # Only the road along a coast has a sea.
    sea = read("aerial.json").get("sea")
    assert (sea is not None) == (road.side == "right") and (not sea or (folder / sea["heights"]).resolve() == (folder / "map/heights.npz").resolve() and sea["water"] == read("shore.json")["level"]), "the open sea has no colour"
    assert read("growing.json")["green"] == 0.1 and json.loads((folder.parent / "three/growing.json").read_text())["green"] == 0.0, "what is said of one stretch counts for another"
    assert (folder / "map" / read("map/rules.json")["above"]).resolve() == (folder / read("growing.json")["high"]).resolve(), "houses look for their heights where no survey lies"
    # Houses are measured if somebody says how they look, from the same survey as points.
    assert (folder / "houses.json").exists() == (road.side == "right") and (road.side == "left" or read("houses.json")["surveys"][0].endswith("/usgs-lidar-public/SURVEY")), "a plan for houses that nobody asked for, or none"
    grid, own = read("ground.json")["grid"], made[1]["own"]
    assert grid["at"][side - 2] <= own[side - 2] - OVER and grid["at"][side - 2] + (grid["size"][side - 2] - 1) * grid["step"] >= own[side] + OVER, "one drives off the edge of what is known"
    assert read("ground.json")["model"] == ["best.tif"], "a sheet of the USGS for somewhere else"
    return made


def maps(road, one, folder):
    """The map of one stretch: the road in three ways, a corner every ten metres."""
    (folder / "map").mkdir(parents=True, exist_ok=True)
    s, w, n, e = one["box"]
    nodes, ways, spot = [], [], {}
    for i, (a, b, more) in enumerate(((-1000, MAP[0], {}), (*MAP, {"bridge": "yes", "layer": "1"}), (MAP[1], 2400, {}))):
        for t in range(a, b + 1, 10):
            if t in spot: continue
            spot[t] = len(spot) + 1
            lon, lat = road.degrees(road.spot(t))
            nodes.append(f'<node id="{spot[t]}" lat="{lat:.10f}" lon="{lon:.10f}"/>')
        tags = {"highway": "primary", "name": "Long Road", "lanes": "2", **more}
        ways.append(f'<way id="{i + 1}">' + "".join(f'<nd ref="{spot[t]}"/>' for t in range(a, b + 1, 10)) + "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags.items()) + "</way>")
    # Three houses beside it, on both sides of the line between the first two stretches and hard by it.
    for i, t in enumerate(HOUSES):
        corners = [road.degrees(np.add(road.spot(t, -30), p)) for p in ((-5, -4), (5, -4), (5, 4), (-5, 4))]
        nodes += [f'<node id="{9001 + i * 4 + k}" lat="{lat:.10f}" lon="{lon:.10f}"/>' for k, (lon, lat) in enumerate(corners)]
        ways.append(f'<way id="{90 + i}">' + "".join(f'<nd ref="{9001 + i * 4 + k % 4}"/>' for k in range(5)) + '<tag k="building" v="yes"/></way>')
    # Its middle lies on this side of the line and the middle of its walls on the other.
    corners = [road.degrees(np.add(road.spot(LONE, 30), (q, p) if road.along else (p, q))) for p, q in ((-8, 0), (10, 0), (10, 4), (-2, 4), (-2, 16), (-8, 16))]
    nodes += [f'<node id="{9101 + k}" lat="{lat:.10f}" lon="{lon:.10f}"/>' for k, (lon, lat) in enumerate(corners)]
    ways.append('<way id="99">' + "".join(f'<nd ref="{9101 + k % 6}"/>' for k in range(7)) + '<tag k="building" v="yes"/></way>')
    (folder / "map/map.osm").write_text('<osm version="0.6">' + "".join(nodes + ways) + "</osm>")
    (folder / "map/map.json").write_text(json.dumps({"box": one["box"], "credit": "Nobody, it is invented"}))
    (folder / "map/changes.json").write_text("{}")


def stretch(road, one):
    """All of one stretch that the game reads. Returns the heights of its streets, and of its ground."""
    folder, game = road.at / "sources/stretches" / one["id"], road.at / "stretches" / one["id"]
    folder.mkdir(parents=True, exist_ok=True)
    game.mkdir(parents=True)
    maps(road, one, folder)
    s, w, n, e = one["box"]
    plane = Plane((s + n) / 2, (w + e) / 2)
    half = [round((e - w) / 2 * plane.east), round((n - s) / 2 * plane.north)]
    x, z = np.meshgrid(np.arange(-half[0], half[0] + 1, 2.0), np.arange(-half[1], half[1] + 1, 2.0))
    ax, az = x + one["at"][0], z + one["at"][1]
    at, step = np.array([-half[0], -half[1]], "f8"), np.float64(2)
    np.savez_compressed(folder / "map/heights.npz", height=road.height(ax, az).astype("f4"), at=at, step=step)
    np.savez_compressed(folder / "above.npz", height=road.above(ax, az).astype("f4"), at=at, step=step)
    tone = np.dstack([90 + 20 * np.sin(ax / 40), 100 + 10 * np.sin(az / 30), 60 + 0 * ax, np.full(ax.shape, 140)])[:-1, :-1]
    Image.fromarray(np.rint(tone).astype("u1")).save(game / "ground.webp", quality=80)
    # The number of the bridge as an inventory has it, beside one that carries nothing we know.
    lon, lat = road.degrees(road.spot(sum(DECK) / 2, 3))
    row = {"at": [lon, lat], "number": "7", "over": "INVENTED CREEK", "carries": "ROAD", "where": "", "year": 1935, "stuff": "1", "kind": "04", "spans": 3, "more": 0, "span": 14.0, "long": DECK[1] - DECK[0], "road": 8.0, "deck": 9.6}
    (folder / "map/bridges.json").write_text(json.dumps([row, {**row, "number": "8", "at": [lon + 0.1, lat]}]))
    given = {"map": "map", "changes": "map/changes.json", "heights": "map/heights.npz", "above": "above.npz"}
    told = crossings.crossings(given, folder, folder)
    knows = abs(sum(DECK) / 2 - one["at"][road.along]) < half[road.along] - 40
    assert len(told) == (1 if knows else 0) or not knows, told
    if knows: bridged(road, one, folder, given, told, plane)
    changes = json.loads((folder / "map/changes.json").read_text())
    report = build.build(folder / "map", game / "town", {"country": True, "side": road.side}, changes)
    assert not report["broken"], report
    for plan in folder.glob("*_bridge.json"): bridge.build(json.loads(plan.read_text()), folder / "map", game / "town", game / "bridges" / plan.name.split("_bridge")[0])
    plan = {"high": str(folder / "above.npz"), "colour": str(game / "ground.webp"), "area": {"at": [-half[0], -half[1]]}, "pixel": 2, "map": str(folder / "map"), "water": 0.0 if road.along else -100.0, "free": {"primary": 6}, "bridges": 16, "green": 0.0,
            "trees": [{"kind": "round"}], "scrub": [{"kind": "ball"}]}
    # One road through a wood with something below its trees, and one through a bare one.
    if road.along: plan["under"] = {"kinds": ["ball"], "share": 0.9}
    (folder / "growing.json").write_text(json.dumps(plan))
    growth.main(folder / "growing.json", game / "growth")
    # Nobody flew over this land: each house is a guess, but stands where the map has it. The plan of the first stretch is written by hand.
    if road.along:
        plan = json.loads((folder / "houses.json").read_text()) if (folder / "houses.json").exists() else {"map": "map", "surveys": ["none"], "points": "houses.npz", "style": "../../styles.json", "photo": {}}
        plan.pop("photo")
        (folder / plan["points"]).parent.mkdir(parents=True, exist_ok=True)
        np.savez(folder / plan["points"], names=np.array(plan["surveys"]))
        (folder / plan["style"]).write_text(json.dumps(STYLES))
        (folder / "houses.json").write_text(json.dumps({**plan, "town": str(game / "town")}))
        scattered.main(folder / "houses.json", game / "houses")
        # Whoever goes on beside it may have the plain town only. Each house is drawn once then if both have it in the same section.
        said = {h["id"]: h for h in json.loads((game / "houses/houses.json").read_text())["houses"]}
        there = {row["id"] for row in json.loads((game / "houses/index.json").read_text())["sections"]}
        for row in json.loads((game / "town/buildings.json").read_text()):
            assert said[row["id"]]["home"] == row["middle"] and "h_%d_%d" % tuple(math.floor(v / 64) for v in row["middle"]) in there, ("a house is in another section than in the town", row, there)
            if row["id"] == "way/99": assert math.floor(row["middle"][road.along] / 64) != math.floor(said["way/99"]["at"][road.along] / 64), ("it proves nothing", row, said["way/99"])
    if road.along:
        (folder / "shore.json").write_text(json.dumps({"town": str(game / "town"), "level": 0.0, "way": [1, 0]}))
        shore.main(folder / "shore.json", game / "shore.json")
        # One fall on either side of the line, and each stretch knows both, as a tool finds them that looks at the whole map. Two on the line itself: each map has them a
        # centimetre further, once so that both would claim it and once so that neither would.
        rows = [{"id": f"fall_{k}", "drop": 20.0, "flow": 0.1, "pool": 2.0, "run": [[p[0] - one["at"][0], 10, p[1] - one["at"][1]]],
                 "path": [[p[0] - one["at"][0], y, p[1] - one["at"][1], s, 1.0, 2.0] for y, s in ((30, 0.0), (20, 1.4), (10, 2.0))]} for k, p in enumerate((road.spot(LONE - 40, 40), road.spot(LONE + 40, 40), (road.spot(LONE, 40)[0], LONE + (0.006 if one["id"] == "one" else -0.006)), (road.spot(LONE, 60)[0], LONE - (0.006 if one["id"] == "one" else -0.006))))]
        (game / "falls.json").write_text(json.dumps({"falls": rows}))
    return bridge.grids(game / "town")


def bridged(road, one, folder, given, told, plane):
    """What was reckoned of the bridge, against what it is."""
    assert "number 7 " in told[0] and "INVENTED CREEK" in told[0], told
    made = json.loads((folder / "way_2_bridge.json").read_text())
    changes = json.loads((folder / "map/changes.json").read_text())
    long = made["ends"][1]
    assert abs(long - 36) <= 1.1 and made["deck"]["edge"] == 4.8 and made["kerb"] == 4.0 and len(made["bents"]) == 2, made
    ends = sorted(plane.metres(*p)[road.along] + one["at"][road.along] for p in changes["decks"]["way/2"])
    assert abs(ends[0] - DECK[0]) < 3 and abs(ends[1] - DECK[1]) < 3, ("the bridge is elsewhere", ends)
    assert abs(max(h[2] for h in changes["heights"]["way/2"]) - float(road.bank(DECK[0]))) < 0.4, "the deck is not as high as the survey says"
    # Twice is the same as once.
    crossings.crossings(given, folder, folder)
    assert json.loads((folder / "map/changes.json").read_text()) == changes, "a second run finds something else"
    # One that somebody measured stays, and so does whatever an arch is: named, not made up.
    text = (folder / "way_2_bridge.json").read_text()
    (folder / "way_2_bridge.json").write_text(json.dumps({k: v for k, v in made.items() if k != "made"}))
    assert crossings.crossings(given, folder, folder) == [] and "made" not in json.loads((folder / "way_2_bridge.json").read_text()), "a measured bridge was made again"
    (folder / "way_2_bridge.json").write_text(text)
    book = (folder / "map/bridges.json").read_text()
    (folder / "map/bridges.json").write_text(book.replace('"04"', '"11"'))
    assert "Measure it" in crossings.crossings(given, folder, folder)[0] and not (folder / "way_2_bridge.json").exists(), "an arch was made up"
    # With holes in the inventory's rows it still is that arch, and a plain one gets a plan.
    gone = {k: None for k in ("deck", "road", "span", "year", "more")}
    rows = json.loads(book)
    (folder / "map/bridges.json").write_text(json.dumps([{**rows[0], **gone, "kind": "11"}]))
    assert "Measure it" in crossings.crossings(given, folder, folder)[0], "an arch became a beam bridge, as nobody knows its width"
    (folder / "map/bridges.json").write_text(json.dumps([{k: v for k, v in rows[0].items() if k not in gone}]))
    assert "36 m long" in crossings.crossings(given, folder, folder)[0]
    (folder / "map/bridges.json").write_text("[]")
    assert "number ?" in crossings.crossings(given, folder, folder)[0] and "No bridge of" in (folder / "way_2_bridge.json").read_text()
    (folder / "map/bridges.json").write_text(book)
    # One of six metres.
    short = crossings.deck(crossings.LineString([(0, 0), (6.1, 0)]), lambda p: np.where(np.abs(p[:, 0] - 3) < 1.6, 0.0, 5.0), lambda p: np.where(np.abs(p[:, 0] - 3) < 1.6, 5.0, 0.0), 0)
    assert short and abs(short[3].max() - 5) < 0.2, short
    crossings.crossings(given, folder, folder)
    assert (folder / "way_2_bridge.json").read_text() == text


def rims(folder, back, side=False):
    """A bridge that the map begins and ends over the slope below its banks goes from bank to bank, and the road stays level. `back`: its ways run the other way. `side`: a drive joins before the bank."""
    folder.mkdir(parents=True)
    (folder / "map").mkdir()
    plane = Plane(-20.0, 30.0)
    lonlat = lambda x, z: (plane.lon + x / plane.east, plane.lat - z / plane.north)
    # Both rims lie 30 m from the middle, and the slopes run down from there. After the second one the map begins a new way 14 m on, where a track joins.
    ground = lambda x: 50 - 0.02 * x - np.clip((30 - np.abs(x)) * 0.6, 0, 12)
    spots = {1: -200, 8: -100, 9: -100, 2: -22, 3: 18, 4: 44, 5: 200, 6: 24}
    nodes = "".join('<node id="%d" lat="%.10f" lon="%.10f"/>' % (n, *lonlat(x, 0)[::-1]) for n, x in spots.items()) + '<node id="7" lat="%.10f" lon="%.10f"/>' % lonlat(24 if side else 44, 80)[::-1]
    def way(i, refs, kind="primary", more=""): return f'<way id="{i}">' + "".join(f'<nd ref="{n}"/>' for n in (refs[::-1] if back else refs)) + f'<tag k="highway" v="{kind}"/>{more}</way>'
    (folder / "map/map.osm").write_text('<osm version="0.6">' + nodes + way(1, [1, 8, 9, 2]) + way(6, [8, 7], "track") + way(2, [2, 3], more='<tag k="bridge" v="yes"/><tag k="layer" v="1"/>') + way(3, [3, 6, 4]) + way(4, [4, 5]) + way(5, [6 if side else 4, 7], "track") + "</osm>")
    (folder / "map/map.json").write_text(json.dumps({"box": [plane.lat - 100 / plane.north, plane.lon - 250 / plane.east, plane.lat + 100 / plane.north, plane.lon + 250 / plane.east], "credit": "Nobody, it is invented"}))
    (folder / "map/changes.json").write_text("{}")
    (folder / "map/bridges.json").write_text("[]")
    x, z = np.meshgrid(np.arange(-250, 251, 2.0), np.arange(-100, 101, 2.0))
    np.savez_compressed(folder / "map/heights.npz", height=ground(x).astype("f4"), at=np.array([-250.0, -100.0]), step=np.float64(2))
    given = {"map": "map", "changes": "map/changes.json", "heights": "map/heights.npz"}
    told = crossings.crossings(given, folder, folder)
    changes = json.loads((folder / "map/changes.json").read_text())
    town = Map(folder / "map/map.osm", changes)
    town.place(json.loads((folder / "map/map.json").read_text())["box"])
    ends = sorted(p[0] for p in (town.line("way/2")[0], town.line("way/2")[-1]))
    assert abs(ends[0] + 30) < 2.5 and (abs(ends[1] - 18) < 0.1 if side else abs(ends[1] - 30) < 2.5), ("the bridge does not reach its banks", back, side, ends)
    assert any("another road joins" in t for t in told) == side, told
    # A drive joins the road before it, where whoever drew the map set two points in one place. No road falls into pieces there.
    town.moved("right", folder / "moved.osm", True)
    assert sorted(town.part.values()) == sorted(town.ways), ("a road is cut in two", back, side, town.part)
    # Nor where a road begins or ends with two points a centimetre apart.
    double = json.loads(json.dumps(changes))
    for name, line in double["lines"].items():
        for k, way in ((0, 1), (-1, -1)):
            (lon, lat), (to, up) = line[k][:2], line[k + way][:2]
            long = math.hypot((to - lon) * plane.east, (up - lat) * plane.north)
            line.insert(1 if k == 0 else len(line) - 1, [lon + (to - lon) * 0.01 / long, lat + (up - lat) * 0.01 / long])
    if double["lines"]:
        pairs = Map(folder / "map/map.osm", double)
        pairs.place(json.loads((folder / "map/map.json").read_text())["box"])
        near = [sum(math.dist(a, b) < 0.03 for a, b in zip(line, line[1:])) for line in map(pairs.line, double["lines"])]
        assert min(near) >= 2, ("the test doubles nothing", near)
        pairs.moved("right", folder / "double.osm", True)
        assert sorted(pairs.part.values()) == sorted(pairs.ways), ("two points in one place end a road", back, side, pairs.part)
        def alone(file):
            roads = {re.search(r'<way id="(\d+)"', w)[1]: set(re.findall(r'<nd ref="(\d+)"', w)) for w in re.findall(r"<way .*?</way>", file.read_text(), re.S)}
            return sorted(k for k, one in roads.items() if not any(one & other for j, other in roads.items() if j != k))
        assert alone(folder / "double.osm") == alone(folder / "moved.osm"), ("a road has lost its neighbour", back, side, alone(folder / "double.osm"))
    # The others begin where it ends, and none turns back.
    for w in ("way/1", "way/3"):
        line = [p[0] for p in town.line(w)]
        assert min(abs(line[k] - e) for k in (0, -1) for e in ends) < 0.01 and (np.diff(line) * (-1 if back else 1) >= 0).all(), ("a road beside a bridge is torn", w, line, ends)
    if not side:
        high = np.array([[plane.metres(*h[:2])[0], h[2]] for h in changes["heights"]["way/2"]])
        assert np.abs(high[:, 1] - (50 - 0.02 * high[:, 0])).max() < 0.25, ("the road dives below its banks", high)
    crossings.crossings(given, folder, folder)
    assert json.loads((folder / "map/changes.json").read_text()) == changes, "a second run makes it longer still"


def judge(road):
    made = cut(road)
    known = {}
    grounds = [stretch(road, one) for one in made[:2]]
    side = road.along
    # Two neighbours, each made on its own, know one road and one ground.
    line = made[0]["own"][2 + side]
    t = np.arange(line - 150, line + 151, 5.0)
    spots = np.array([road.spot(v) for v in t])
    streets = [g[0](*(spots - m["at"]).T) for g, m in zip(grounds, made)]
    assert np.abs(streets[0] - streets[1]).max() < 0.03, ("a step in the road between two stretches", np.abs(streets[0] - streets[1]).max())
    assert np.abs(streets[0] - road.bank(t)).max() < 0.3, "the road is not as high as its ground"
    # The approaches of the bridge lie on the ground, though the map calls them bridge, and the creek is open.
    at = np.array(made[1]["at"])
    for a, b in ((MAP[0], DECK[0] - 2), (DECK[1] + 2, MAP[1])):
        p = np.array([road.spot(v) for v in np.linspace(a, b, 7)]) - at
        assert np.abs(grounds[1][1](*p.T) - grounds[1][0](*p.T)).max() < 0.05, ("the ground falls away from the road before the bridge begins", a)
    p = np.array(road.spot(sum(DECK) / 2)) - at
    street, land = (float(g(np.array([p[0]]), np.array([p[1]]))[0]) for g in grounds[1])
    assert street - land > 8, ("the creek is dammed", street, land)
    (road.at / "road.json").write_text(json.dumps(made))
    # A ruler down the road: all of it is there and even. A step in it is found, and a bridge that was left out.
    for one in made[:2]:
        source, town = road.at / "sources/stretches" / one["id"], road.at / "stretches" / one["id"] / "town"
        long, worst, wrong = profile.profile(one, source, town, ("name", "Long Road"))
        assert abs(long - (one["own"][2 + side] - one["own"][side])) < 40 and not wrong and worst[0] < 0.1, (long, worst, wrong)
    assert profile.profile(one, source, town, ("name", "Long Road"), worst[0] / 2)[2], "nothing is too steep for it"
    missed = []
    for one in made[:2]:
        lost = road.at / "lost" / one["id"]
        shutil.copytree(road.at / "stretches" / one["id"] / "town", lost)
        broken = json.loads((lost / "town.json").read_text())
        broken["report"]["other_levels"] = ["way/2"]
        (lost / "town.json").write_text(json.dumps(broken))
        missed += [w for w in profile.profile(one, road.at / "sources/stretches" / one["id"], lost, ("name", "Long Road"))[2] if "way/2 is missing" in w]
    assert missed, "nobody misses a bridge"
    # Lanes that end in the middle look like any others.
    net = json.loads((lost / "network.json").read_text())
    for lane in net["lanes"]: lane["next"] = []
    (lost / "network.json").write_text(json.dumps(net))
    assert sum("no lane leads" in w for w in profile.profile(one, road.at / "sources/stretches" / one["id"], lost, ("name", "Long Road"))[2]) == 2, "nobody notices that a road leads nowhere"
    # Nor does another road beside it that goes all the way lead there.
    a, b = (np.array(p, float) for p in one["on"])
    whole = net["lanes"]
    for wide in (-10, -6, 6, 10):
        aside = wide * np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
        # Both its ways, or a single lane where there is room for no more.
        right = 1.8 * np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
        rows = [[v for p in some for v in (float(p[0]), 0.0, float(p[1]))] for some in ((a + aside + right, b + aside + right), (b + aside - right, a + aside - right), (a + aside, b + aside))]
        for some in (rows[:2], rows[2:])[abs(wide) < 8:]:
            net["lanes"] = whole + [{**whole[0], "id": 9990 + k, "next": [], "points": points} for k, points in enumerate(some)]
            (lost / "network.json").write_text(json.dumps(net))
            assert sum("no lane leads" in w for w in profile.profile(one, road.at / "sources/stretches" / one["id"], lost, ("name", "Long Road"))[2]) == 2, ("another road beside it passes for the road", wide, len(some))
    if road.along:
        told = swell.road({"level": 0.0, "way": [1, 0], "length": 90.0, "swell": 1.0}, made, road.at / "stretches")
        assert len(told) == 2 and all((road.at / "stretches" / name / "swell.bin").exists() for name in ("one", "two")), told
    # The hills round both, on a grid of the road's own map, nothing open in them.
    v = np.arange(-1920, 1921, 64.0)
    x, z = np.meshgrid(v, v)
    np.savez_compressed(road.at / "wide.npz", height=road.height(x, z).astype("f4"), at=np.array([-1920.0, -1920.0]), step=np.float64(64))
    Image.fromarray(np.rint(np.dstack([90 + 20 * np.sin(x / 200), 100 + 0 * x, 70 + 0 * x])[:-1, :-1]).astype("u1")).save(road.at / "wide.png")
    own = made[0]["own"]
    sheet, data, picture = far.far({"heights": str(road.at / "wide.npz"), "photo": str(road.at / "wide.png"), "area": {"at": [-1920, -1920]}, "step": 64,
                                    "near": {"picture": str(road.at / "stretches/one/ground.webp"), "area": [-320, -960, 640, 1920] if side else [-960, -320, 1920, 640]}})
    assert heights.unpack(sheet, data)[1].sum() == 0 and own, "the hills have an opening"
    (road.at / "far.bin").write_bytes(data)
    (road.at / "far.json").write_text(json.dumps({"file": "far.bin", **sheet}))
    Image.fromarray(picture).save(road.at / "far.webp")
    # The same road with a second stretch that lacks its lanes.
    for name, less in (("one", None), ("two", "network.json")):
        shutil.copytree(road.at / "stretches" / name, road.at / "broken" / name, ignore=shutil.ignore_patterns(less or "none"))
    known = {"side": 2 + side, "line": line, "gate": list(road.spot(line)), "bridge": list(road.spot(sum(DECK) / 2)), "houses": [list(road.spot(t, -30)) for t in HOUSES] + [list(road.spot(LONE - 5, 32))], "deck": float(road.bank(sum(DECK) / 2)), "sea": side == 1}
    (road.at / "known.json").write_text(json.dumps(known))
    # The second of one road brings hills of its own.
    if side == 1:
        for name in ("far.bin", "far.json", "far.webp"): shutil.copy(road.at / name, road.at / "stretches/two" / name)
        (road.at / "broken_far.json").write_text("no hills")


def surveys():
    """Of two surveys of the same ground the newest comes first, whatever it is called."""
    box = [0.0, 0.0, 1.0, 1.0]
    sheet = lambda name, day: {"id": name + "-hag-2m-1-1", "geometry": {"type": "Polygon", "coordinates": [[[-1, -1], [2, -1], [2, 2], [-1, 2], [-1, -1]]]}, "bbox": [-1, -1, 2, 2], "properties": {"end_datetime": day}, "assets": {"data": {"href": f"https://it/{name}.tif?x"}}}
    laser, names, _ = onward.plants(box, lambda kind, box: [sheet("A_2010", "2010-05-01T00:00:00Z"), sheet("Z_2025", "2025-05-01T00:00:00Z"), sheet("Z_2025", "2025-04-01T00:00:00Z")])
    assert names == ["Z_2025", "A_2010"] and "Z_2025" in laser[0], names
    # The surface comes from the same sheets in the same order, or not at all: with one of another year a young tree would pass for rock.
    one = dict(id="one", at=[0.0, 0.0], own=[-100, -100, 100, 100], box=box, ends=[1])
    def made(*tops):
        def ask(kind, box):
            if kind == "3dep-lidar-hag": return [sheet("A_2010", "2010-05-01T00:00:00Z"), sheet("Z_2025", "2025-05-01T00:00:00Z")]
            if kind == "3dep-lidar-dsm": return [{**f, "id": f["id"].replace("-hag", "-dsm"), "assets": {"data": {"href": f["assets"]["data"]["href"].replace(".tif", "_top.tif")}}} for f in (sheet(n, "2020") for n in tops)]
            return [{"id": "photo", "bbox": [-1, -1, 2, 2], "properties": {"datetime": "2022-05-01T00:00:00Z"}, "assets": {"image": {"href": "https://it/photo.tif"}}}]
        return onward.plans(one, Plane(0.5, 0.5), [[0.5, 0.5 + t / 1e5] for t in range(-200, 201, 5)], {"style": {"growing": {}}, "water": 0.0}, ask).get("tops.json", {}).get("model")
    assert made("A_2010", "Z_2025") == ["sign:https://it/Z_2025_top.tif", "sign:https://it/A_2010_top.tif"] and made("A_2010") is None and made() is None, "rock is told by another survey than the plants"


def dug():
    """What was dug away is planned for every stretch that it reaches: also one that its line only crosses, and one as far off as its slope goes."""
    plane = Plane(0.5, 0.5)
    one = dict(id="one", at=[0, 0], own=[-192, -192, 192, 192], box=[0.0, 0.0, 1.0, 1.0], ends=[1])
    ask = lambda kind, box: [{"id": "photo", "bbox": [-1, -1, 2, 2], "properties": {"datetime": "2022-05-01T00:00:00Z"}, "assets": {"image": {"href": "https://it/photo.tif"}}}] if kind == "naip" else []
    spot = lambda x, z: [plane.lon + x / plane.east, plane.lat - z / plane.north, 5.0]
    def known(line, **more):
        out = onward.plans(one, plane, [[0.5, 0.5 + t / 1e5] for t in range(-200, 201, 5)], {"over": 64, "style": {"ground": {"moved": [{"line": [spot(*p) for p in line], "cut": 1.0, **more}]}}, "water": 0.0}, ask)
        return "moved" in out["ground.json"]
    assert known([(-600, 0), (600, 0)]) and known([(600, -600), (600, 600)], reach=400) and not known([(600, -600), (600, 600)], reach=300) and not known([(-600, 900), (600, 900)]), "a cut is forgotten, or known where it is not"


def pairs():
    """Two points in one place are one, whichever of them other roads join."""
    file = Path(sys.argv[1]) / "pairs.osm"
    plane = Plane(-20.0, 30.0)
    for joined in ([1], [2], [1, 2]):
        spots = {1: (-60, 0), 2: (-59.99, 0), 3: (60, 0), 4: (-60, 70), 5: (-60, -70)}
        ways = {1: [1, 2, 3], **{k: [k, n] for k, n in zip((4, 5), joined)}}
        file.write_text('<osm version="0.6">' + "".join('<node id="%d" lat="%.10f" lon="%.10f"/>' % (n, plane.lat - z / plane.north, plane.lon + x / plane.east) for n, (x, z) in spots.items())
                        + "".join(f'<way id="{k}">' + "".join(f'<nd ref="{n}"/>' for n in v) + '<tag k="highway" v="residential"/></way>' for k, v in ways.items()) + "</osm>")
        town = Map(file)
        town.place([plane.lat - 100 / plane.north, plane.lon - 100 / plane.east, plane.lat + 100 / plane.north, plane.lon + 100 / plane.east])
        town.moved("right", Path(sys.argv[1]) / "pairs_out.osm", True)
        out = [set(re.findall(r'<nd ref="(\d+)"', w)) for w in re.findall(r"<way .*?</way>", (Path(sys.argv[1]) / "pairs_out.osm").read_text(), re.S)]
        # Beside these the file has streets at its anchor.
        out = [one for one in out if one & {"3", "4", "5"}]
        assert len(out) == len(ways) and len(set.intersection(*out)) == 1, ("a junction fell apart", joined, out)
    # Three in a row: the one that most roads join stays, also when a pair of them was settled before. What stood at another stands there, and a ban on turning is about it.
    many = lambda n, ways, more="": ('<osm version="0.6">' + "".join('<node id="%d" lat="%.10f" lon="%.10f">%s</node>' % (k, plane.lat - z / plane.north, plane.lon + x / plane.east, t) for k, (x, z, t) in n.items())
                                     + "".join(f'<way id="{k}">' + "".join(f'<nd ref="{m}"/>' for m in v) + '<tag k="highway" v="residential"/></way>' for k, v in ways.items()) + more + "</osm>")
    ban = '<relation id="9"><member type="way" ref="1" role="from"/><member type="node" ref="%d" role="via"/><member type="way" ref="2" role="to"/><tag k="type" v="restriction"/><tag k="restriction" v="no_left_turn"/></relation>'
    light = '<tag k="highway" v="traffic_signals"/>'
    for via in (1, 2, 3):
        spots = {1: (0, 0, light if via != 1 else ""), 2: (0.01, 0, ""), 3: (0.02, 0, light if via == 1 else ""), 4: (60, 0, ""), 5: (0, 70, ""), 6: (0, -70, ""), 7: (-60, 0, ""), 8: (-50, -50, "")}
        # Three roads join the first point, one the second and two the third.
        ways = {1: [7, 1, 2, 3, 4], 2: [1, 5], 3: [1, 6], 4: [3, 8]}
        file.write_text(many(spots, ways, ban % via))
        town = Map(file)
        town.place([plane.lat - 100 / plane.north, plane.lon - 100 / plane.east, plane.lat + 100 / plane.north, plane.lon + 100 / plane.east])
        assert {town.doubled()(n) for n in "123"} == {"1"}, "one that fewer roads join stays"
        town.moved("right", Path(sys.argv[1]) / "pairs_out.osm", True)
        text = (Path(sys.argv[1]) / "pairs_out.osm").read_text()
        assert re.findall(r'type="node" ref="(\d+)" role="via"', text) == ["1"], ("a ban on turning is about a point that is gone", via)
        assert re.search(r'<node id="1"[^>]*><tag k="highway" v="traffic_signals"', text), ("a traffic light is gone", via)


def ranges(folder):
    """Hills that go on where the last ones end: which stretch brings a sheet of them, and its plans."""
    rows = [{"id": f"s{k}", "at": [3840 * k, 1920 * k], "own": [-1920, -1920, 1920, 1920]} for k in range(16)]
    assert onward.with_hills(rows) == ["s6", "s12"], onward.with_hills(rows)
    assert onward.with_hills([{**r, "at": r["at"][::-1]} for r in rows]) == ["s6", "s12"] and onward.with_hills(rows[:3]) == [], "a road southwards is cut otherwise"
    # Nobody looks over the edge: every stretch has some sheet that goes on well beyond it, also the last one, wherever the road ends for now.
    for long in range(1, 17):
        some = [r for r in rows[:long] if r["id"] in ["s0", *onward.with_hills(rows[:long])]]
        for r in rows[:long]:
            near = min(some, key=lambda o: math.dist(o["at"], r["at"]))
            assert 24000 - max(abs(r["at"][k] - near["at"][k]) + 1920 for k in (0, 1)) >= 8000, (long, r["id"], near["id"])
    plane, asked = Plane(36.15, -121.66), []
    one = {"id": "s3", "box": [plane.lat - 2600 / plane.north, plane.lon - 2944 / plane.east, plane.lat + 2600 / plane.north, plane.lon + 2944 / plane.east]}
    def ask(kind, box, day):
        asked.append((kind, day))
        south, west, north, east = box
        return [{"id": i, "bbox": b, "assets": {"visual": {"href": f"https://it/{i}.tif?key"}}} for i, b in
                (("less", [west, south, west + 0.3 * (east - west), north]), ("most", [west + 0.2 * (east - west), south, east, north]), ("none", [0, 0, 1, 1]))]
    out = onward.hills(one, plane, {"hills": {"day": "2024-05-03"}}, ask)
    assert asked == [("sentinel-2-l2a", "2024-05-03")] and out["far_photo.json"]["photo"] == ["https://it/most.tif", "https://it/less.tif"], (asked, out["far_photo.json"])
    assert [m[-8:-4] for m in out["far_ground.json"]["model"]] == ["w122"] * 2 and len(out["far_ground.json"]["model"]) == 2, out["far_ground.json"]["model"]
    grid, area, near = out["far_ground.json"]["grid"], out["far_photo.json"]["area"], out["far.json"]["near"]["area"]
    assert grid["at"][0] + (grid["size"][0] - 1) * grid["step"] == -grid["at"][0] and grid["at"][0] % onward.GRID == 0 and area["at"][0] == grid["at"][0] + 64 and near == [-2944, -2600, 5888, 5200], (grid, area, near)
    try: onward.hills(one, plane, {"hills": {"day": "2024-05-04"}}, lambda *_: [])
    except SystemExit as said: assert "no picture" in str(said)
    else: raise AssertionError("hills without a colour")


def bends():
    """A road that goes over the end of its first stretch, comes back and goes on, one that has nowhere to go on, and one that wanders off."""
    plane = Plane(41.0, -7.0)
    degrees = lambda p: (plane.lon + p[0] / plane.east, plane.lat - p[1] / plane.north)
    def cut(spots, names=["two"], east=256, **more):
        spots = np.array(spots, float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(spots, axis=0).T))]
        way = np.column_stack([np.interp(np.arange(0, s[-1], 10), s, spots[:, k]) for k in (0, 1)])
        box = [plane.lat - 960 / plane.north, plane.lon - 320 / plane.east, plane.lat + 960 / plane.north, plane.lon + 320 / plane.east]
        return onward.cut([degrees(p) for p in way], {"id": "one", "box": box, "own": [-192, -512, east, 256]}, LONG, [192, 256], names, more, OVER)[0]
    made = cut([(0, -900), (0, 420), (100, 420), (100, 100), (200, 100), (200, 2400)])
    assert [m["id"] for m in made] == ["one", "two"] and made[0]["on"][0][1] == 756 and abs(made[0]["on"][0][0] - 200) < 1, ("whoever goes on is sent back", made[0])
    x, z = (a + b for a, b in zip(made[1]["on"][0], made[1]["at"]))
    assert -512 < z < 256 and math.dist((x, z), (200, 256)) < 500, ("whoever goes back is sent on", x, z)
    assert cut([(0, -900), (0, 200)]) == [{**cut([(0, -900), (0, 200)])[0], "ends": [], "on": []}]
    try: cut([(0, -900), (0, 290), (-240, 290), (-240, 200), (0, 200), (0, 2400)])
    except SystemExit as said: assert "leaves the ground" in str(said) or "does not get into" in str(said), said
    else: raise AssertionError("a road without ground")
    # A rock off the road gets ground of its own, and nothing else moves on the round earth.
    south = [(0, -900), (0, 2400)]
    plain, wide = (cut(south, **more)[1] for more in ({}, {"two": {"west": 384}}))
    edges = lambda m: [v + m["at"][k % 2] for k, v in enumerate(m["own"])]
    assert np.subtract(edges(wide), edges(plain)).tolist() == [-384, 0, 0, 0], (edges(plain), edges(wide))
    assert np.allclose(np.add(wide["on"], wide["at"]), np.add(plain["on"], plain["at"]), atol=0.01)
    for wrong in ({"two": {"south": 64}}, {"two": {"north": 64}}, {"two": {"west": 100}}):
        try: cut(south, **wrong)
        except SystemExit: pass
        else: raise AssertionError(f"{wrong} is taken")
    # A name with a slip in it is told, also when fewer stretches are asked for. A stretch not asked for yet is none.
    line = {"line": [degrees((0, z)) for z in range(-900, 2400, 10)], "first": {"id": "one", "box": [plane.lat - 960 / plane.north, plane.lon - 320 / plane.east, plane.lat + 960 / plane.north, plane.lon + 320 / plane.east], "own": [-192, -512, 256, 256]},
            "names": ["two", "three"], "long": LONG, "beside": [192, 256]}
    assert len(onward.onward({**line, "more": {"three": {"west": 64}}}, None, 0)) == 1
    try: onward.onward({**line, "more": {"tow": {"west": 64}}}, None, 0)
    except SystemExit as said: assert "tow" in str(said)
    else: raise AssertionError("a slip of the pen goes unnoticed")
    # South, east and with ground added in the north once more over that of the first.
    turn = [(0, -900), (0, 700), (2400, 700)]
    made = cut(turn, ["two", "three"], 768)
    assert len(made) == 3 and made[1]["ends"] == [1, 2], made
    # Round a corner there is ground on the outer side of the bend as well, as far as a map knows it that is no larger for it.
    mine, known = made[1]["own"], (made[1]["own"][2] + OVER - onward.GRID) // onward.GRID * onward.GRID
    assert -known <= mine[0] < -known + onward.GRID and made[1]["at"][0] + mine[0] < -256, mine
    # Not over that of another.
    assert onward.outer([-512, -512, 512, 512], 3, 2, 600, []) == [-1024, -512, 512, 512] and onward.outer([-512, -512, 512, 512], 3, 2, 600, [[-900, -900, -700, 900]]) == [-640, -512, 512, 512]
    # Nor where the road comes back along itself later: nobody had been told of that ground yet.
    back = [(0, -900), (0, 600), (700, 600), (700, 1300), (-400, 1300), (-400, -1000)]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(back, float), axis=0).T))]
    way = [degrees(tuple(np.interp(t, s, [p[k] for p in back]) for k in (0, 1))) for t in np.arange(0, s[-1], 10)]
    box = [plane.lat - 960 / plane.north, plane.lon - 320 / plane.east, plane.lat + 960 / plane.north, plane.lon + 320 / plane.east]
    many = onward.cut(way, {"id": "one", "box": box, "own": [-192, -512, 256, 256]}, 512, [128, 128], [str(k) for k in range(8)], {}, OVER)[0]
    assert len(many) == 9, len(many)
    assert onward.outer([-512, -512, 512, 512], 0, 2, 600, []) == [-512, -512, 512, 512], "straight on there is no outer side"
    try: cut(turn, ["two", "three"], 768, three={"north": 448})
    except SystemExit as said: assert "same ground" in str(said)
    else: raise AssertionError("two stretches draw one ground")
    assert onward.coarse([-23.1, 132.9, -23.0, 133.1]) == [] and len(onward.coarse([36.9, -122.1, 37.1, -121.9])) == 4


def packed():
    dice = np.random.default_rng(2)
    own = dice.random((69, 39)) > 0.9
    for base in (0.0, 3200.0, -400.0):
        y = base + dice.normal(size=(70, 40)).cumsum(0).cumsum(1) * 0.1
        data, how = heights.pack(y, own)
        back, taken = heights.unpack({"rows": 70, "columns": 40, **how}, data)
        assert np.abs(back - y).max() <= heights.UNIT / 2 + 1e-9 and (taken == own).all(), "heights change on the way"
        assert (back == heights.even(y)).all() and (back.astype("f4") == back).all(), "two who round the same height do not meet"
    # A precipice on a coarse grid takes coarser numbers, and nonsense is refused.
    y[30:, 20:] += 300
    data, how = heights.pack(y, own)
    assert how["unit"] == 1 / 64 and np.abs(heights.unpack({"rows": 70, "columns": 40, **how}, data)[0] - y).max() <= 1 / 128, how
    y[0, 5] = 1e5
    try: heights.pack(y, own)
    except ValueError as said: assert "no ground is like that" in str(said)
    else: raise AssertionError("100 km high is taken for a hill")


def routes():
    """A road in pieces, some drawn the other way, with a gap at a junction, and a motorway beside it that is a little shorter."""
    def way(ref, *spots): return {"tags": {"ref": ref}, "geometry": [{"lon": a / 1000, "lat": b / 1000} for a, b in spots]}
    ways = [way("CA 1", (0, 0), (5, 3), (10, 0)), way("CA 1", (20, 0), (15, 3), (10, 0)), way("CA 1;US 101", (22, 0), (40, 0)), way("US 101", (0, 0), (0, -1), (22, -1), (22, 0)), way("CA 9", (0, 0), (40, 0))]
    plan = {"refs": {"CA 1": 1.0, "US 101": 1.4}, "from": [0, 0], "to": [0.04, 0]}
    made = route.route(plan, ways)
    assert [0.005, 0.003] in made["line"] and made["gaps"] == 1 and made["line"][0] == [0, 0] and made["line"][-1] == [0.04, 0], made
    assert abs(made["metres"] - (4 * math.hypot(556.6, 332.9) + 20 * 111.32)) < 5, made["metres"]
    assert [0.022, -0.001] in route.route({**plan, "refs": {"CA 1": 1.0, "US 101": 1.0}}, ways)["line"], "a shorter way is not taken"
    # A hairpin 100 metres wide is driven and not jumped across.
    bend = route.route({"refs": {"CA 1": 1.0}, "from": [0, 0], "to": [0, 0.0009]}, [way("CA 1", (0, 0), (9, 0), (9, 0.9), (0, 0.9))])
    assert bend["gaps"] == 0 and abs(bend["metres"] - (2 * 9 * 111.32 + 100)) < 5, bend
    try: route.route({**plan, "refs": {"CA 9": 1.0, "CA 1": 1.0}, "from": [3, 3], "to": [0.04, 0]}, ways[:1] + [way("CA 1", (3000, 3000), (3001, 3000))])
    except SystemExit as said: assert "No way" in str(said)
    else: raise AssertionError("a way where there is none")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    packed()
    routes()
    bends()
    surveys()
    dug()
    pairs()
    for back in (False, True):
        for side in (False, True): rims(folder / f"rims{back:d}{side:d}", back, side)
    judge(Road(folder / "road_south", 1, 41.0, -7.0, 40.0, "right"))
    judge(Road(folder / "road_east", 0, -23.0, 133.0, 1200.0, "left"))
    ranges(folder)
    print("PASS two invented roads in stretches, with their bridges out of an inventory")
