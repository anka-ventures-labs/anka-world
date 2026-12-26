"""An invented road, twice: its yellow line leads tools/streets/straighten.py, a car beside it is read off with tools/measuring/along.py, and a lane joins it."""
import json
import math
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.measuring import along  # noqa: E402
from tools.streets import build, straighten  # noqa: E402
from tools.streets.town import chained, exact, Plane  # noqa: E402

HALF = 200


def judge(at, lat, lon, flip, side, dash):
    (at / "map").mkdir(parents=True, exist_ok=True)
    plane = Plane(lat, lon)
    road = lambda z: flip * 25 * np.sin(np.asarray(z, float) / 70)
    true = LineString([(road(z), z) for z in np.arange(-240, 241, 1.0)])
    # Traced beside the road. A lane joins where z is 20, and a path where it is -40.
    line = [(float(road(z)) + 3.0, float(z)) for z in np.r_[np.arange(-240, 20, 40.0), 20, np.arange(60, 241, 45.0)]]
    k = line.index((float(road(20)) + 3.0, 20.0))
    spots = line + [(line[k][0] + 60 * flip, 22.0), (line[k][0] + 160 * flip, 25.0), (line[5][0] - 50 * flip, -41.0)]
    n = len(line)
    nodes = "".join(f'<node id="{i + 1}" lat="{plane.lat - z / plane.north:.9f}" lon="{plane.lon + x / plane.east:.9f}"/>' for i, (x, z) in enumerate(spots))
    way = lambda i, on, **tags: f'<way id="{i}">' + "".join(f'<nd ref="{r}"/>' for r in on) + "".join(f'<tag k="{a}" v="{b}"/>' for a, b in tags.items()) + "</way>"
    (at / "map/map.osm").write_text('<osm version="0.6">' + nodes + way(1, range(1, k + 2), highway="primary", ref="X 1", lanes="2") + way(2, range(k + 1, n + 1), highway="primary", ref="X 1", lanes="2")
                                    + way(3, [k + 1, n + 1, n + 2], highway="unclassified", surface="gravel") + way(5, [6, n + 3], highway="path") + way(4, [1, n + 2], highway="service") + "</osm>")
    (at / "map/map.json").write_text(json.dumps({"box": [plane.lat - 180 / plane.north, plane.lon - 180 / plane.east, plane.lat + 180 / plane.north, plane.lon + 180 / plane.east], "credit": "Nobody, it is invented"}))

    v = np.arange(-240, 241, 4.0)
    np.savez_compressed(at / "map/heights.npz", height=np.add.outer(v * 0.02, v * 0.01).astype("f4") + 30, at=np.array([-240.0, -240.0]), step=np.float64(4))

    # Asphalt as wide as the road, and three metres more of it on one side only. The line is worn off for 30 metres.
    def drawn(step, lure=False):
        v = np.arange(-HALF, HALF, step) + step / 2
        x, z = np.meshgrid(v, v)
        off = (x - road(z)) * np.cos(np.arctan(np.gradient(road(v), step)))[:, None]
        out = np.where(((off > -3.6) & (off < 6.6))[..., None], [104, 106, 108], [150, 128, 96]).astype(float)
        if lure:
            # Trees throw their shade on the road, and a bare yard beside it looks more like a road than the road does.
            there = np.abs(z - 100) < 45
            out[there & (np.abs(off) < 3.6)] = np.array([52, 60, 50]) + 45.0 * (ndimage.gaussian_filter(np.random.default_rng(6).normal(size=x.shape), 1.5 / step) > 0.1 * step)[there & (np.abs(off) < 3.6)][:, None]
            out[there & (np.abs(off + 9) < 3.6)] = [104, 106, 108]
        out[((np.abs(off) < 0.25) & ((z % 12 < dash)) & (np.abs(z + 60) > 15))] = [196, 160, 70]
        out += np.random.default_rng(4).normal(0, 5, x.shape)[..., None]
        # The car: white, four and a half metres long, beside the road and along it.
        way = math.atan((road(-99.5) - road(-100.5)))
        u, w = x - (road(-100) + 5.4 * math.cos(way)), z + (100 + 5.4 * math.sin(way))
        out[(np.abs(u * math.sin(way) + w * math.cos(way)) < 2.25) & (np.abs(u * math.cos(way) - w * math.sin(way)) < 0.95)] = 245
        return ndimage.gaussian_filter(out, (0.25 / step, 0.25 / step, 0)).clip(0, 255).astype("u1"), (float(road(-100) + 5.4 * math.cos(way)), -100 - 5.4 * math.sin(way))
    coarse, _ = drawn(1.0)
    fine, car = drawn(0.25)
    Image.fromarray(coarse).save(at / "coarse.png")
    Image.fromarray(fine).save(at / "fine.png")
    area = {"at": [-HALF, -HALF]}
    plan = {"map": str(at / "map"), "photo": str(at / "coarse.png"), "area": area, "step": 1, "roads": {"primary": 7.2}, "changes": {"remove": ["way/4"]}}

    def beside(plan):
        found = straighten.straighten(plan)
        off = [true.distance(Point(p)) for w in ("way/1", "way/2") for p in LineString([plane.metres(*p) for p in found[1]["lines"][w]]).segmentize(4).coords if abs(p[1]) < 170]
        return np.median(off), max(off), found
    before = beside(plan)
    after = beside(plan | {"paint": {"photo": str(at / "fine.png"), "area": area, "step": 0.25, "roads": ["primary"]}})
    assert before[0] > 0.7, ("the road is found without its line: this proves nothing", before[0])
    assert after[0] < 0.2 and after[1] < 0.6, ("the road is not under its yellow line", after[:2])
    assert after[2][2][0][-1] > 0.6, ("the line was not seen", after[2][2])
    # Where the search for asphalt goes astray, the line that is seen beside it brings it back.
    for name, step in (("coarse", 1.0), ("fine", 0.25)): Image.fromarray(drawn(step, True)[0]).save(at / f"lure_{name}.png")
    lured = plan | {"photo": str(at / "lure_coarse.png")}
    astray = beside(lured)
    back = beside(lured | {"paint": {"photo": str(at / "lure_fine.png"), "area": area, "step": 0.25, "roads": ["primary"]}})
    assert astray[1] > 4.0, ("nothing lures the road away: this proves nothing", astray[1])
    assert back[0] < 0.2 and back[1] < 0.8, ("the road went after a yard beside it", back[:2])
    # A wood hides the road for ninety metres, where it bends. Another summer shows it there, hides it elsewhere, and lies two metres beside the first.
    def wood(step, over, shift=(0.0, 0.0), sort=1):
        k = [round(s / step) for s in shift]
        out = np.roll(drawn(step)[0], k[::-1], (0, 1)).astype(float)
        z = np.arange(-HALF, HALF, step) + step / 2
        green = ndimage.gaussian_filter(np.random.default_rng(sort).normal(size=out.shape[:2]), 1.5 / step) * step * 60
        for a, b in over: out[(z > a) & (z < b)] = np.array([62, 78, 50]) + green[(z > a) & (z < b)][..., None]
        return Image.fromarray(out.clip(0, 255).astype("u1"))
    for name, step in (("coarse", 1.0), ("fine", 0.25)): wood(step, [(65, 155)]).save(at / f"wood_{name}.png")
    wood(0.25, [(-150, -90)], (1.5, -1.25), 2).save(at / "wood_older.png")
    # Whoever drew the map saw no more, and guessed.
    guess = [i for i, p in enumerate(line) if 90 < p[1] < 140]
    guess = {"move": {f"node/{i + 1}": [plane.lon + (line[i][0] + 4) / plane.east, plane.lat - line[i][1] / plane.north] for i in guess}}
    woods = plan | {"changes": plan["changes"] | guess, "photo": str(at / "wood_coarse.png"), "paint": {"photo": str(at / "wood_fine.png"), "area": area, "step": 0.25, "roads": ["primary"]}}
    hidden = beside(woods)
    shown = beside(woods | {"paint": woods["paint"] | {"older": [str(at / "wood_older.png")]}})
    assert hidden[1] > 1.5, ("the wood hides nothing: this proves nothing", hidden[1])
    assert shown[0] < 0.2 and shown[1] < 0.7, ("what an older summer shows is not used, or used where it lies", shown[:2])
    assert shown[2][2][0][-1] > hidden[2][2][0][-1] + 0.15, ("the line was not seen in the older picture", shown[2][2])
    # A newest summer that shows nothing of it at all: the older one is all there is, and counts as it lies.
    wood(0.25, [(-HALF, HALF)]).save(at / "wood_whole.png")
    blind = woods | {"paint": woods["paint"] | {"photo": str(at / "wood_whole.png")}}
    alone = beside(blind | {"paint": blind["paint"] | {"older": [str(at / "fine.png")]}})
    assert beside(blind)[2][2][0][-1] == 0 and alone[0] < 0.2 and alone[2][2][0][-1] > 0.6, ("an older summer is not asked where the newest shows nothing", alone[:2], alone[2][2])
    # A photograph that ends before the road does, and one without any line, move nothing far.
    Image.fromarray(fine[: 900]).save(at / "part.png")
    part = beside(plan | {"paint": {"photo": str(at / "part.png"), "area": area, "step": 0.25, "roads": ["primary"]}})
    assert part[1] < before[1] + 1.0, ("beyond the photograph the road strays", part[1], before[1])
    # Beyond the 80 metres over which it goes back, and what smoothing adds to them, the road lies as it does without.
    lie = lambda found: LineString([plane.metres(*p) for w in ("way/1", "way/2") for p in found["lines"][w]])
    away = [lie(before[2][1]).distance(Point(p)) for p in lie(part[2][1]).segmentize(4).coords if 122 < p[1] < 170]
    # The finished line is thinned to within 6 cm.
    assert max(away) < 0.07, ("what is seen on the photograph moves what is not on it", max(away))
    found = after[2][1]
    assert found["remove"] == ["way/4"], "corrections of one's own are lost"
    (at / "map/changes.json").write_text(json.dumps(found))

    # The car, as somebody would mark it on the picture.
    plan = {"map": {"folder": "map", "changes": "map/changes.json", "road": "X 1"}, "from": [float(road(-180)), -180], "wide": 10, "row": 100}
    line = along.line_of(plan, at)
    assert abs(line.coords[0][1] + 180) < 2 and along.line_of(plan | {"from": [0, 180]}, at).coords[0][1] > 170, "it begins at the wrong end"
    first = line.project(Point(car)) - 50
    strip = along.straight(fine, (-HALF, -HALF), 0.25, line, first, 100, 10).astype(int)
    r, c = np.nonzero(strip.min(-1) > 215)
    s, off = first + (np.median(c) + 0.5) / along.FINE, 10 - (np.median(r) + 0.5) / along.FINE
    one, other = along.places(line, [{"s": s, "off": off, "car": "white"}, {"s": s, "off": off, "turn": 180}])
    assert math.dist(one["at"], car) < 0.4 and one["car"] == "white" and "s" not in one, (one, car)
    assert off > 4, "a car to the left of whoever goes south stands in the east"
    # Yaw 0 looks to -Z, and this road goes to +Z.
    ahead = np.array([-math.sin(one["yaw"]), -math.cos(one["yaw"])])
    way = np.array([road(-99) - road(-101), 2.0])
    assert ahead @ way / np.hypot(*way) > 0.995 and abs(abs(one["yaw"] - other["yaw"]) - math.pi) < 0.001, (one, other)
    try: along.places(line, [{"s": 1e4, "off": 0}])
    except SystemExit: pass
    else: raise AssertionError("a mark beyond the end of the road")

    # A lane joins: the line in the middle goes on past it, that at the edge is open there and only there.
    paint = {"line_centre": {"width": 0.15, "apart": 0.08, "dash": 0, "gap": 0}, "line_edge": {"width": 0.15, "in": 0.2}}
    build.build(at / "map", at / "town", {"country": True, "side": side, "widths": {"primary": 3.6, "unclassified": 2.5}, "speeds": {"primary": 72, "unclassified": 25}, "paint": paint}, found)
    tree = painted(at / "town")
    seen = lambda finish, s, off: len(tree[finish].query(Point(along.places(line, [{"s": s, "off": off}])[0]["at"]).buffer(0.5), "intersects")) > 0
    mouth, path = (line.project(Point(plane.metres(*found["move"][f"node/{i}"]))) for i in (k + 1, 6))
    east = 1 if flip > 0 else -1
    for d in range(-40, 41, 2):
        assert seen("line_centre", mouth + d, 0.0), ("the middle line is broken where a lane joins", d)
        assert seen("line_edge", mouth + d, -3.4 * east), ("the line at the far edge is broken", d)
        if abs(d) > 9 or abs(d) < 1: assert seen("line_edge", mouth + d, 3.4 * east) == (abs(d) > 9), ("the edge line at the mouth", d)
    assert all(seen(f, path + d, off) for d in range(-8, 9) for f, off in (("line_centre", 0.0), ("line_edge", 3.4), ("line_edge", -3.4))), "a path breaks the lines"
    # A lane keeps its place beside the line of the map all along. osm2streets cuts bends by half a metre, and two maps of the same road by another half.
    whole = LineString([plane.metres(*p) for w in ("way/1", "way/2") for p in found["lines"][w]])
    strays = [whole.distance(Point(p[0], p[2])) for lane in net_of(at) if lane["kind"] == "primary" and "junction" not in lane for p in np.array(lane["points"]).reshape(-1, 3) if abs(p[2]) < 170 and abs(p[2] - 20) > 25]
    assert len(strays) > 100 and max(abs(d - 1.8) for d in strays) < 0.12, ("a lane strays from its road", min(strays), max(strays))
    # Whoever stays on the big road does not slow down for it.
    net = net_of(at)
    on = [lane["speed"] for lane in net if "junction" in lane and lane["turn"] == "straight" and lane["kind"] == "primary"]
    off = [lane["speed"] for lane in net if "junction" in lane and lane["turn"] in ("left", "right")]
    assert len(on) >= 2 and min(on) == 20.0 and len(off) >= 4 and max(off) <= 6.0, (on, off)
    return before[0], after[0]


def side_by_side(at):
    """Two roads eight metres apart, of which one, the other, both or none has a yellow line. Each stays where it is, two-way or not."""
    (at / "map").mkdir(parents=True, exist_ok=True)
    plane = Plane(52.0, 13.0)
    size = 90
    bend = lambda z: 6 * np.sin(np.asarray(z, float) / 50)
    v = np.arange(-size, size, 0.25) + 0.125
    x, z = np.meshgrid(v, v)
    x = x - bend(z)
    apart, area = (0.0, 8.0), {"at": [-size, -size]}
    zs = list(range(-72, 73, 12))
    (at / "map/map.json").write_text(json.dumps({"box": [plane.lat - 80 / plane.north, plane.lon - 80 / plane.east, plane.lat + 80 / plane.north, plane.lon + 80 / plane.east], "credit": "Nobody, it is invented"}))
    # What is painted, which has one way, how patchy the first road's asphalt is, how much wider the asphalt than the road, what stays.
    for lines, one_way, patchy, shoulder, leave in (((8.0,), {}, 0, 0, []), ((8.0,), {1: "yes"}, 0, 0, []), ((0.0,), {}, 0, 0, []), ((0.0, 8.0), {}, 0, 0, []), ((2.6, 8.0), {1: "yes"}, 0, 0, []), ((), {}, 0, 0, []),
                                                    ((8.0,), {}, 0, 0, ["way/2"]), ((8.0,), {}, 40, 0, []), ((), {}, 40, 0, ["way/2"]), ((-3.4, 8.0), {1: "reverse"}, 0, 1.5, []), ((-3.4, 8.0), {1: "-1"}, 0, 1.5, [])):
        nodes = "".join(f'<node id="{k * 100 + i}" lat="{plane.lat - b / plane.north:.9f}" lon="{plane.lon + (a + bend(b)) / plane.east:.9f}"/>' for k, a in enumerate(apart, 1) for i, b in enumerate(zs))
        ways = "".join(f'<way id="{k}">' + "".join(f'<nd ref="{k * 100 + i}"/>' for i in range(len(zs))) + f'<tag k="highway" v="primary"/><tag k="oneway" v="{one_way.get(k, "no")}"/></way>' for k in (1, 2))
        (at / "map/map.osm").write_text(f'<osm version="0.6">{nodes}{ways}</osm>')
        first = (x > -3 - 2 * shoulder) & (x < 3)
        out = np.where((first | (np.abs(x - 8) < 3))[..., None], [104, 106, 108], [150, 128, 96]).astype(float)
        out[first] += patchy * np.where((z[first] // 4 + x[first] // 2) % 2, 1, -1)[:, None]
        for a in lines: out[np.abs(x - a) < 0.25] = [196, 160, 70]
        out += np.random.default_rng(3).normal(0, 4, x.shape)[..., None]
        fine = ndimage.gaussian_filter(out, (1, 1, 0)).clip(0, 255).astype("u1")
        Image.fromarray(fine).save(at / "fine.png")
        Image.fromarray(fine.reshape(size * 2, 4, size * 2, 4, 3).mean((1, 3)).astype("u1")).save(at / "coarse.png")
        for reach in (2, 6):
            found = straighten.straighten({"map": str(at / "map"), "photo": str(at / "coarse.png"), "area": area, "step": 1, "roads": {"primary": 6}, "leave": leave,
                                           "paint": {"photo": str(at / "fine.png"), "area": area, "step": 0.25, "roads": ["primary"], "reach": reach}})[1]["lines"]
            for k, a in enumerate(apart, 1):
                if f"way/{k}" in leave: continue
                off = [p[0] - bend(p[1]) - a for p in (plane.metres(*q) for q in found[f"way/{k}"])]
                assert np.abs(off).max() < 1.2 + shoulder, ("a road went over to the one beside it", lines, one_way, patchy, leave, reach, k, off)


def net_of(at): return json.loads((at / "town/network.json").read_text())["lanes"]


def oddities(at):
    """Two big roads that cross, a lane that turns back beside one of them, a street of the same name far away, and lines that double back."""
    # Lines that go on into each other, whichever way each is drawn.
    a, b, c = [(0.0, 0.0), (1.0, 0.0)], [(3.0, 1.0), (2.0, 0.0), (1.0, 0.0)], [(-2.0, 1.0), (0.0, 0.0)]
    whole = [(-2.0, 1.0), (0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 1.0)]
    assert chained([a, b, c]) == whole and chained([a, c, b]) == whole and chained([a[::-1], b, c]) == whole[::-1], "a road of three lines"
    assert chained([a, [(5.0, 5.0), (6.0, 6.0)]]) is None, "lines that do not meet are no road"
    # A road that comes back to where it began, and only a part of a way.
    ring = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0), (0.0, 0.0), (0.0, -20.0)]
    assert exact(LineString(ring[:5]), ring).length == 40 and exact(LineString([ring[5], ring[4]]), ring).length == 20, "the wrong part of a way"
    # Round a ring there are two ways, and a street keeps its own.
    for one in (ring[:5], ring[:5][::-1]):
        for drawn in (ring, ring[::-1]): assert list(exact(LineString(one), drawn).coords) == one, ("a ring turned round", one, drawn)
    # A street that passes the place where the drawing of its ring begins.
    circle = [(20 * math.cos(a), 20 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
    for piece in (circle[48:] + circle[:17], (circle[48:] + circle[:17])[::-1]):
        got = exact(LineString(piece).simplify(0.5), circle + circle[:1])
        assert LineString(piece).simplify(0.5).hausdorff_distance(LineString(piece)) > 0.3 and got.hausdorff_distance(LineString(piece)) < 0.031, "a ring is cut where its drawing begins"
    # A bend that lost its corners gets them back, either way.
    bend = LineString([(30 * math.cos(a), 30 * math.sin(a)) for a in np.linspace(0, 1.5, 40)])
    thin = bend.simplify(0.5)
    assert thin.hausdorff_distance(bend) > 0.3, "nothing was lost: this proves nothing"
    for one in (thin, thin.reverse()):
        got = exact(one, list(bend.coords))
        assert got.hausdorff_distance(bend) < 0.031 and got.coords[0] == one.coords[0] and got.coords[-1] == one.coords[-1], "a bend without its corners"
    (at / "map").mkdir(parents=True, exist_ok=True)
    plane = Plane(41.0, -7.0)
    ways = {1: ([(-300, 0), (-150, 0), (0, 0), (100, 0), (300, 0)], dict(highway="primary", ref="X 1")), 2: ([(-150, -300), (-150, 0), (-150, 300)], dict(highway="primary", ref="X 2")),
            3: ([(100, 0), (108, 6.4), (120, 6.4), (200, 6.4)], dict(highway="unclassified")), 4: ([(2000, 0), (2900, 0)], dict(highway="primary", ref="X 1"))}
    spots = {p: i + 1 for i, p in enumerate(dict.fromkeys(p for line, _ in ways.values() for p in line))}
    text = "".join(f'<node id="{i}" lat="{plane.lat - z / plane.north:.9f}" lon="{plane.lon + x / plane.east:.9f}"/>' for (x, z), i in spots.items())
    text += "".join(f'<way id="{w}">' + "".join(f'<nd ref="{spots[p]}"/>' for p in line) + "".join(f'<tag k="{a}" v="{b}"/>' for a, b in (tags | {"lanes": "2"}).items()) + "</way>" for w, (line, tags) in ways.items())
    (at / "map/map.osm").write_text(f'<osm version="0.6">{text}</osm>')
    (at / "map/map.json").write_text(json.dumps({"box": [plane.lat - 250 / plane.north, plane.lon - 250 / plane.east, plane.lat + 250 / plane.north, plane.lon + 250 / plane.east], "credit": "Nobody, it is invented"}))
    np.savez_compressed(at / "map/heights.npz", height=np.full((151, 151), 30, "f4"), at=np.array([-300.0, -300.0]), step=np.float64(4))
    line = along.line_of({"map": {"folder": "map", "road": "X 1"}}, at)
    assert abs(line.length - 500) < 1, ("a longer street of that name elsewhere", line.length)
    try: along.line_of({"map": {"folder": "map", "road": "X 9"}}, at)
    except SystemExit: pass
    else: raise AssertionError("a street that is not there")
    for points, s, way in (([[0, 0], [10, 0], [0, 0]], 10, (-1, 0)), ([[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]], 2, (1, 0)), ([[0, 0], [0, 0], [9, 0]], 0, (1, 0))):
        (one,) = along.places(LineString(points), [{"s": s, "off": 0}])
        assert -math.sin(one["yaw"]) * way[0] - math.cos(one["yaw"]) * way[1] > 0.95, (points, one)
    try: along.places(LineString([[3, 3], [3, 3]]), [{"s": 0, "off": 0}])
    except SystemExit: pass
    else: raise AssertionError("a line that leads nowhere")
    edge = {"line_edge": {"width": 0.15, "in": 0.2}, "line_centre": {"width": 0.15, "apart": 0.08, "dash": 0, "gap": 0}}
    build.build(at / "map", at / "town", {"country": True, "side": "right", "widths": {"primary": 3.6, "unclassified": 2.5}, "speeds": {"primary": 72, "unclassified": 25}, "paint": edge})
    net = json.loads((at / "town/network.json").read_text())["lanes"]
    straight = [lane for lane in net if "junction" in lane and lane["turn"] == "straight" and lane["kind"] == "primary"]
    cross = [lane["speed"] for lane in straight if lane["points"][0] < -100]
    past = [lane["speed"] for lane in straight if lane["points"][0] > 50]
    assert len(cross) == 4 and max(cross) <= 14.0, ("two big roads cross at full speed", cross)
    assert len(past) == 2 and min(past) == 20.0, ("one slows down for a lane", past)
    paint = painted(at / "town")["line_edge"]
    # Two one-way roads that cross at a narrow angle, each coming towards the other.
    narrow = at / "narrow"
    (narrow / "map").mkdir(parents=True, exist_ok=True)
    ways = {1: [(-200, 0), (0, 0), (200, 0)], 2: [(162, 118), (0, 0), (-162, -118)]}
    spots = {p: i + 1 for i, p in enumerate(dict.fromkeys(p for line in ways.values() for p in line))}
    text = "".join(f'<node id="{i}" lat="{plane.lat - z / plane.north:.9f}" lon="{plane.lon + x / plane.east:.9f}"/>' for (x, z), i in spots.items())
    text += "".join(f'<way id="{w}">' + "".join(f'<nd ref="{spots[p]}"/>' for p in line) + f'<tag k="highway" v="primary"/><tag k="ref" v="X {w}"/><tag k="oneway" v="yes"/><tag k="lanes" v="2"/></way>' for w, line in ways.items())
    (narrow / "map/map.osm").write_text(f'<osm version="0.6">{text}</osm>')
    for name in ("map.json", "heights.npz"): (narrow / "map" / name).write_bytes((at / "map" / name).read_bytes())
    build.build(narrow / "map", narrow / "town", {"country": True, "side": "right", "widths": {"primary": 3.6}, "speeds": {"primary": 72}})
    cross = [lane["speed"] for lane in json.loads((narrow / "town/network.json").read_text())["lanes"] if lane.get("turn") == "straight"]
    assert len(cross) == 4 and max(cross) <= 14.0, ("two one-way roads cross at full speed", cross)
    missing = [x for x in range(114, 199) if not len(paint.query(Point(x, 3.4).buffer(0.4), "intersects"))]
    assert not missing, ("a lane beside the road takes its edge line away", missing)


def painted(town):
    """The painted triangles of each finish, seen from above."""
    from shapely import STRtree, polygons
    points = {"line_centre": [], "line_edge": []}
    for piece in town.glob("s_*.glb.bin"):
        data = zlib.decompress(piece.read_bytes())
        size = int.from_bytes(data[12:16], "little")
        head, body = json.loads(data[20:20 + size]), data[28 + size:]
        for p in head["meshes"][0]["primitives"]:
            finish = head["materials"][p["material"]]["name"]
            if finish not in points: continue
            a, i = head["accessors"][p["attributes"]["POSITION"]], head["accessors"][p["indices"]]
            v = np.frombuffer(body, "<f4", a["count"] * 3, head["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(-1, 3)
            kind = {5123: "<u2", 5125: "<u4"}[i["componentType"]]
            points[finish].append(v[np.frombuffer(body, kind, i["count"], head["bufferViews"][i["bufferView"]]["byteOffset"]).reshape(-1, 3)][..., [0, 2]])
    return {k: STRtree(polygons(np.concatenate(v))) for k, v in points.items()}


def as_wide():
    """What a house keeps out of is as wide as the town draws it."""
    from tools.streets.town import HERE
    widths = json.loads((HERE / "rules.json").read_text())["widths"]
    of = lambda kind, **tags: straighten.width({"highway": kind, **tags}, {"primary": 7.3}, widths)
    assert (of("primary"), of("service", width="7 m"), of("service"), of("service", oneway="yes"), of("tertiary", lanes="3"), of("path")) == (7.3, 7, 5.2, 2.6, 9, 2)


def in_the_way(turn, wide):
    """Houses traced onto a road: one moves out, two that share a wall go together, one with another house right behind it stays, and one far off is left alone."""
    from types import SimpleNamespace
    from shapely.affinity import translate
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    at, ways, tags = {}, {}, {}

    def house(name, x, z, w, d):
        nodes = []
        for p in ((x, z), (x + w, z), (x + w, z + d), (x, z + d)):
            n = str(p)
            at[n] = (p[0] * c - p[1] * s, p[0] * s + p[1] * c)
            nodes.append(n)
        ways[name], tags[name] = nodes + nodes[:1], {"building": "yes"}
    house("cabin", 0, wide - 2, 8, 6)
    house("left", 40, wide - 1, 5, 7)
    house("right", 45, wide - 1, 6, 7)
    house("stuck", 80, wide - 2, 9, 5)
    house("shed", 78, wide + 3.2, 13, 9)
    house("far", 0, wide + 30, 8, 6)
    town = SimpleNamespace(at=at, ways=ways, tags=tags)
    road = LineString([(-50 * c, -50 * s), (150 * c, 150 * s)]).buffer(wide, cap_style="flat")
    before = {w: Polygon([at[n] for n in ways[w]]) for w in ways}
    moved, told = straighten.aside(town, [road], 1.0, 8.0)
    after = {w: translate(before[w], *moved.get(w, (0, 0))) for w in ways}
    told = dict(told)
    assert after["cabin"].distance(road) >= 0.99 and 2.9 <= told["cabin"] <= 3.3, ("a house stays in the road, or goes too far", told)
    assert told["left"] == told["right"] and after["left"].distance(road) >= 0.99 and after["left"].touches(after["right"]), "two houses with one wall come apart"
    assert told["stuck"] is None and after["stuck"].equals(before["stuck"]), "a house moves into another one"
    assert after["shed"].equals(before["shed"]) and after["far"].equals(before["far"]) and not {"shed", "far"} & told.keys(), "a house moves that was not in the way"
    assert abs(after["cabin"].area - before["cabin"].area) < 1e-6, "a house has another size"
    # A drive that nobody straightened runs right behind the cabin, and one ends in it.
    turned = lambda *points: LineString([(x * c - z * s, x * s + z * c) for x, z in points])
    behind, own = turned((-30, wide + 6), (30, wide + 6)).buffer(1.5, cap_style="flat"), turned((4, wide + 30), (4, wide + 2)).buffer(1.5, cap_style="flat")
    for drives in ([behind], [behind, own], [own]):
        moved, told = straighten.aside(town, [road], 1.0, 8.0, drives)
        there = translate(before["cabin"], *moved.get("cabin", (0, 0)))
        stood, stands = (sum(p.intersection(d).area for d in drives) for p in (before["cabin"], there))
        assert stands <= stood + 0.06, ("a house moves into a drive", turn, stood, stands)
        for drive in drives: assert there.intersection(drive).area <= before["cabin"].intersection(drive).area + 0.06, ("out of one drive a house moves into another", turn)
        assert (dict(told)["cabin"] is None) == (there.distance(road) < 0.99), "it says that a house moved, and it did not"


if __name__ == "__main__":
    as_wide()
    in_the_way(0, 3.6)
    in_the_way(127, 2.5)
    folder = Path(sys.argv[1])
    oddities(folder / "odd")
    side_by_side(folder / "beside")
    for case in ((folder / "right", 41.0, -7.0, 1, "right", 12), (folder / "left", -38.5, 145.0, -1, "left", 4)):
        print("PASS a yellow line, a car and a lane: %.2f m beside the road without the line, %.2f m with it" % judge(*case))
