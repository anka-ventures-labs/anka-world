"""Two invented coasts, one of them mirrored, elsewhere on the earth and driven on the left: python3 tests/country.py FOLDER

Each has hills, a sea, a gorge with a bridge, and a road that its map draws some metres beside itself, with a photograph and two laser surveys to match.
What went in is known, so what comes out can be told right from wrong. tests/anka_country.gd reads the same folders. No real place is in here.
"""
import json
import math
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import shapely
from PIL import Image
from scipy import ndimage
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.landscape import colour, crags, far, growth, heights, shore, ways  # noqa: E402
from tools.landscape.colour import linear, lit, shown, towards  # noqa: E402
from tools.streets import bridge, build, gallery, straighten  # noqa: E402
from tools.streets.grade import grade, seams  # noqa: E402,F401
from tools.streets.ground import RAISED, Slope  # noqa: E402
from tools.streets.town import Map, Plane  # noqa: E402

HALF, WIDE = 480, 7.0
DECK = 62.0


class Coast:
    def __init__(self, folder, lat, lon, flip, side, gorge):
        self.at, self.plane, self.flip, self.side, self.gorge = Path(folder), Plane(lat, lon), flip, side, gorge
        shutil.rmtree(self.at, ignore_errors=True)
        (self.at / "map").mkdir(parents=True)

    def road(self, z): return self.flip * (30 * np.sin(np.asarray(z, float) / 90))

    def height(self, x, z):
        u = np.asarray(x) * self.flip
        beside = u - 30 * np.sin(np.asarray(z) / 90)
        # A road is cut level into its hill.
        land = np.clip(DECK + np.sign(beside) * np.maximum(np.abs(beside) - 6, 0) * 0.35, 40, 200) + 9 * np.sin(x / 37) * np.sin(z / 51) * np.clip(np.abs(beside) / 60 - 0.3, 0, 1)
        shore = np.clip((u + 230) / 60, 0, 1)
        land = land * shore - 12 * (1 - shore)
        deep = np.clip(1 - np.abs(z) / self.gorge, 0, 1)
        return np.minimum(land, land * (1 - deep) + 6 * deep)

    def grid(self, name, step, half=HALF, of=None):
        n = round(2 * half / step) + 1
        v = np.arange(n) * step - half
        x, z = np.meshgrid(v, v)
        y = (of or self.height)(x, z)
        np.savez_compressed(self.at / name, height=y.astype("f4"), at=np.array([-half, -half], "f8"), step=np.float64(step))
        return y

    def maps(self):
        """The map: three ways, traced four metres beside the road and with corners."""
        ends, nodes, ways = [-420, -self.gorge - 8, self.gorge + 8, 420], [], []
        for a, b in zip(ends, ends[1:]):
            z = np.linspace(a, b, max(3, round((b - a) / 45)))
            off = np.where(np.isin(z, ends[1:3]), 0, 4.0)
            ways.append([(self.road(q) + o, q) for q, o in zip(z, off)])
        # Fifty metres of pavement beside a view point.
        ways.append([(self.road(z) + 14, z) for z in np.linspace(-280, -230, 6)])
        spot, text = {}, []
        for way in ways:
            for p in way: spot.setdefault((round(p[0], 3), round(p[1], 3)), len(spot) + 1)
        for (x, z), i in spot.items(): nodes.append(f'<node id="{i}" lat="{self.plane.lat - z / self.plane.north:.9f}" lon="{self.plane.lon + x / self.plane.east:.9f}"/>')
        for i, way in enumerate(ways):
            tags = {"highway": "footway", "footway": "sidewalk"} if i == 3 else {"highway": "primary", "name": "Coast Road", "lanes": "2", **({"bridge": "yes", "layer": "1"} if i == 1 else {})}
            text.append(f'<way id="{i + 1}">' + "".join(f'<nd ref="{spot[(round(x, 3), round(z, 3))]}"/>' for x, z in way) + "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags.items()) + "</way>")
        (self.at / "map/map.osm").write_text('<osm version="0.6">' + "".join(nodes + text) + "</osm>")
        box = [self.plane.lat - 300 / self.plane.north, self.plane.lon - 200 / self.plane.east, self.plane.lat + 300 / self.plane.north, self.plane.lon + 200 / self.plane.east]
        (self.at / "map/map.json").write_text(json.dumps({"box": box, "credit": "Nobody, it is invented"}))

    def photo(self):
        """Grass in the light of a low sun, darker green on one half, with the road on it."""
        v = np.arange(-HALF, HALF) + 0.5
        x, z = np.meshgrid(v, v)
        y = self.height(x, z)
        up = np.dstack([-np.gradient(y, axis=1), np.ones_like(y), -np.gradient(y, axis=0)])
        up /= np.linalg.norm(up, axis=-1, keepdims=True)
        self.tone = np.where((z > 0)[..., None], [0.16, 0.19, 0.07], [0.24, 0.21, 0.12]) * (1 + 0.1 * np.random.default_rng(3).normal(size=x.shape))[..., None]
        ground = np.where((np.abs(x - self.road(z)) * np.cos(np.arctan(np.gradient(self.road(v)))[:, None]) < WIDE / 2)[..., None], 0.11, self.tone)
        self.sun = (40, 130)
        light = lit(up, self.sun, 0.35) / (towards(self.sun)[1] + 0.35)
        # A bank in deep shadow beside the road, and as much of a dark wood.
        self.deep = np.hypot(x - self.road(z) - 16, z + 200) < 9
        self.wood = np.hypot(x - self.road(z) - 16, z - 200) < 9
        light = np.where(self.deep, 0.06, light)
        ground = np.where(self.wood[..., None], [0.012, 0.02, 0.008], ground)
        out = shown(np.clip(ground * light[..., None], 0, 1))
        # In deep shadow bare ground is green to the infrared.
        infra = shown(np.clip(np.where(self.wood, 0.1, np.where(self.deep, 6, np.where(z > 0, 0.5, 0.3))) * light, 0, 1))
        plants = np.zeros((HALF + 1, HALF + 1), "f4")
        plants[self.wood[::2, ::2].nonzero()] = 8
        np.savez_compressed(self.at / "above.npz", height=plants, at=np.array([-HALF, -HALF], "f8"), step=np.float64(2))
        Image.fromarray(np.rint(np.dstack([out, infra]) * 255).astype("u1")).save(self.at / "photo.png")


def near(value, wanted, by, what): assert abs(value - wanted) <= by, (what, value, wanted)


def walls(folder):
    """A road in the open with a pavement of its own width on both sides: there is a wall wherever a pavement ends, also where the town does."""
    plane = Plane(41.0, 9.0)
    (folder / "map").mkdir(parents=True)
    spots = [(0.0, -40.0), (0.0, 40.0)]
    degrees = lambda x, z: (plane.lat - z / plane.north, plane.lon + x / plane.east)
    tags = {"highway": "residential", "width": "7", "sidewalk": "both", "sidewalk:both:width": "4.5"}
    (folder / "map/map.osm").write_text('<osm version="0.6">' + "".join(f'<node id="{k + 1}" lat="{a:.9f}" lon="{o:.9f}"/>' for k, (a, o) in enumerate(degrees(*p) for p in spots))
        + '<way id="1"><nd ref="1"/><nd ref="2"/>' + "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags.items()) + "</way></osm>")
    south, west, north, east = *degrees(-100, 100), *degrees(100, -100)
    (folder / "map/map.json").write_text(json.dumps({"box": [south, west, north, east], "credit": "Nobody, it is invented"}))
    v = np.arange(-120, 121, 2.0)
    x, z = np.meshgrid(v, v)
    np.savez_compressed(folder / "map/heights.npz", height=(20 + x * 0.05).astype("f4"), at=np.array([-120.0, -120.0]), step=np.float64(2))
    build.build(folder / "map", folder / "town", {"country": True, "side": "right", "guess_pavements": False})
    book, levels = json.loads((folder / "town/town.json").read_text()), (folder / "town/levels.bin").read_bytes()
    high = sum(zlib.decompress(levels[a:a + n]).count(RAISED) for a, n in (s["levels"] for s in book["sections"])) * book["cell"] ** 2
    long = 0.0
    for section in book["sections"]:
        data = zlib.decompress((folder / "town" / (section["id"] + ".glb.bin")).read_bytes())
        size = int.from_bytes(data[12:16], "little")
        head, body = json.loads(data[20:20 + size]), data[28 + size:]
        for p in head["meshes"][0]["primitives"]:
            if head["materials"][p["material"]]["name"] != "kerb": continue
            read = lambda n, kind, wide: np.frombuffer(body, kind, head["accessors"][n]["count"] * wide, head["bufferViews"][head["accessors"][n]["bufferView"]]["byteOffset"]).reshape(-1, wide)
            at, up = read(p["attributes"]["POSITION"], "<f4", 3), read(p["attributes"]["NORMAL"], "<f4", 3)
            tri = read(p["indices"], {5123: "<u2", 5125: "<u4"}[head["accessors"][p["indices"]]["componentType"]], 1).reshape(-1, 3)
            tri = tri[np.abs(up[tri[:, 0], 1]) < 0.5]
            a, b, c = (at[tri[:, k]] for k in range(3))
            long += np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2 / book["kerb"]
    assert high > 650, ("a pavement is narrower than it was measured", high)
    assert long > 330, ("a pavement ends without a wall", long)


def torn(folder):
    """A map cut off somewhere has bridges of which only one point is left."""
    folder.mkdir()
    (folder / "map.osm").write_text('<osm version="0.6"><node id="1" lat="-33.0" lon="18.0"/><node id="2" lat="-33.0" lon="18.001"/><way id="1"><nd ref="1"/><nd ref="2"/><tag k="highway" v="primary"/></way>'
        '<way id="2"><nd ref="2"/><nd ref="3"/><tag k="highway" v="primary"/><tag k="bridge" v="yes"/></way></osm>')
    map_ = Map(folder / "map.osm")
    map_.place([-33.001, 17.999, -32.999, 18.002])
    assert not map_.over("way/2", ["way/1"])
    map_.moved("right", folder / "moved.osm", True)


def aslant(folder, turn, cell, layer='<tag k="layer" v="1"/>', below=None):
    """A bridge that runs aslant to the grid of the ground: nowhere does the landscape come through the road."""
    plane = Plane(-33.0, 18.0)
    (folder / "map").mkdir(parents=True)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    degrees = lambda t: (plane.lat - t * s / plane.north, plane.lon + t * c / plane.east)
    def crossing(kind):
        # Along the road and across it. In two parts it ends below the middle of the bridge, and "again" also begins at an end of that.
        kind, _, how = kind.partition(" ")
        more = how.partition("-")[2]
        spots = {"": [(0, -80), (0, 80)], "split": [(0, -80), (0, 0), (0, 80)], "again": [(-31, 20), (10, 20), (10, -80)],
                 "fork": [(0, -80), (0, 0), (0, 80), (50, 60)], "oneway": [(0, 80), (0, 35), (0, -80), (-80, 35), (80, 35)], "loop": [(0, -80), (0, 0.02), (0, 80), (20, 10), (36, -10)]}[how.split("-")[0]]
        spots = [(plane.lat - (t * c + u * s) / plane.north, plane.lon + (u * c - t * s) / plane.east) for u, t in spots]
        ways = {"": ["11 12"], "split": ["11 12", "12 13"], "again": ["2 11 12 13"], "fork": ["11 12", "12 13", "12 14"], "oneway": ["11 12 13", "14 12"] + ["12 15"] * (more == "private"), "loop": ["11 12", "12 13", "12 14 15"]}[how.split("-")[0]]
        return "".join(f'<node id="{k + 11}" lat="{a:.9f}" lon="{o:.9f}"/>' for k, (a, o) in enumerate(spots)) + "".join(
            f'<way id="{k + 11}">' + "".join(f'<nd ref="{n}"/>' for n in w.split()) + f'<tag k="highway" v="{"residential" if more == "street" and k == 1 else kind}"/>'
            + ('<tag k="access" v="private"/>' if k == 2 else '<tag k="oneway" v="yes"/>' + '<tag k="cycleway" v="opposite_lane"/>' * (more == "cycle")) * how.startswith("oneway") + "</way>" for k, w in enumerate(ways))
    way = lambda i, more="": f'<way id="{i}"><nd ref="{i}"/><nd ref="{i + 1}"/><tag k="highway" v="primary"/><tag k="lanes" v="2"/>{more}</way>'
    (folder / "map/map.osm").write_text('<osm version="0.6">' + "".join(f'<node id="{k + 1}" lat="{a:.9f}" lon="{o:.9f}"/>' for k, (a, o) in enumerate(map(degrees, (-120, -31, 31, 120))))
        + way(1) + way(2, '<tag k="bridge" v="yes"/>' + layer) + way(3) + ("" if below is None else crossing(below)) + "</osm>")
    south, west, north, east = plane.lat - 90 / plane.north, plane.lon - 90 / plane.east, plane.lat + 90 / plane.north, plane.lon + 90 / plane.east
    (folder / "map/map.json").write_text(json.dumps({"box": [south, west, north, east], "credit": "Nobody, it is invented"}))
    v = np.arange(-104, 105, cell)
    x, z = np.meshgrid(v, v)
    # A gorge across the road, 14 metres deep, whose banks are as high as the road.
    np.savez_compressed(folder / "map/heights.npz", height=(50 - 14 * np.clip(1.4 - np.abs(x * c + z * s) / 24, 0, 1)).astype("f4"), at=np.array([-104.0, -104.0]), step=np.float64(cell))
    build.build(folder / "map", folder / "town", {"country": True, "side": "right"}, {"heights": {"way/2": [[*degrees(t)[::-1], 50.0] for t in range(-31, 32, 2)]}})
    book = json.loads((folder / "town/town.json").read_text())
    land, own = heights.unpack(book["land"], (folder / "town/land.bin").read_bytes())
    if below is not None:
        assert "way/2" not in book["report"]["other_levels"], ("the road ends where another one passes below", below)
        # A road below keeps the bridge on the ground. A path or a track does not: it ends before the bridge.
        if below.split()[0] not in ("footway", "path", "track", "service"): return
        # Whoever drives there gets on, and nobody climbs a deck from below.
        rows = json.loads((folder / "town/network.json").read_text())["lanes"]
        assert not [r["id"] for r in rows if not r["next"] and not r["leave"]], ("a drive leads to where a way was cut and nowhere on", below)
        for r in rows:
            p = np.reshape(r["points"], (-1, 3))
            run = np.hypot(np.diff(p[:, 0]), np.diff(p[:, 2]))
            # The gorge itself is steep.
            assert not r.get("road") or (np.abs(np.diff(p[:, 1]))[run > 0.5] / run[run > 0.5]).max(initial=0) < 1.2, ("a drive falls off the deck", below)
        if below.endswith(("fork", "loop")): assert {"way/11", "way/12", "way/13"} <= set(book["report"]["other_levels"]), "what forks right below a bridge climbs over it"
        assert "way/11" in book["report"]["other_levels"], ("a path climbs over the bridge that it goes below", below)
    middle = land[round(-book["land"]["z"] / cell), round(-book["land"]["x"] / cell)]
    assert middle < 38, ("the gorge below a bridge is filled up", turn, layer, middle)
    worst = -math.inf
    for t in np.arange(-60, 60, 0.25):
        for o in np.linspace(-3.0, 3.0, 13):
            u, w = ((p - book["land"][k]) / cell for p, k in ((t * c - o * s, "x"), (t * s + o * c, "z")))
            i, j = int(u), int(w)
            if own[j, i]: continue
            u, w, q = u - i, w - j, land[j:j + 2, i:i + 2]
            # A cell is two triangles, cut one way or the other.
            one = q[0, 0] + u * (q[0, 1] - q[0, 0]) + w * (q[1, 0] - q[0, 0]) if u + w < 1 else q[1, 1] + (1 - u) * (q[1, 0] - q[1, 1]) + (1 - w) * (q[0, 1] - q[1, 1])
            two = q[0, 0] + (u * (q[0, 1] - q[0, 0]) + w * (q[1, 1] - q[0, 1]) if u > w else w * (q[1, 0] - q[0, 0]) + u * (q[1, 1] - q[1, 0]))
            worst = max(worst, one - 50, two - 50)
    assert -20 < worst < -0.03, ("the landscape comes through the road of a bridge", turn, worst)
    # Where the ground of the town ends higher than the landscape, a wall of soil closes it: no slit beside the asphalt.
    street, _ = bridge.grids(folder / "town")
    walls = set()
    for section in book["sections"]:
        data = zlib.decompress((folder / "town" / (section["id"] + ".glb.bin")).read_bytes())
        n = int.from_bytes(data[12:16], "little")
        doc, more = json.loads(data[20:20 + n]), data[28 + n:]
        for mesh in doc["meshes"]:
            for part in mesh["primitives"]:
                at = doc["accessors"][part["attributes"]["POSITION"]]
                view = doc["bufferViews"][at["bufferView"]]
                p = np.frombuffer(more, "<f4", at["count"] * 3, view.get("byteOffset", 0) + at.get("byteOffset", 0)).reshape(-1, 3)
                walls |= {(round(a, 2), round(b, 2), round(y, 1)) for a, y, b in p.tolist()}
    x, z = (book["land"][k] + np.arange(book["land"][n]) * cell for k, n in (("x", "columns"), ("z", "rows")))
    slits = 0
    for j, i in np.argwhere(own[:, :-1] != own[:, 1:]).tolist():
        for n in (j, j + 1):
            high, low = float(street(x[i + 1], z[n])), float(land[n, i + 1])
            assert high - low < 0.21, ("the ground beside a road ends in a step", turn, high - low)
            if high - low < 0.02: continue
            slits += 1
            assert all((round(float(x[i + 1]), 2), round(float(z[n]), 2), round(y, 1)) in walls for y in (high, low)), ("one looks into the ground beside the asphalt", turn, (x[i + 1], z[n]))
    print(f"{turn} degrees: {slits} ends of slits, closed")


def facing():
    """The walls that close those slits are seen from the landscape: a field of four squares, higher than what is around it."""
    own = np.zeros((4, 4), bool)
    own[1:3, 1:3] = True
    v, all_ = np.arange(5) * 2.0, np.ones((5, 5), bool)
    found = seams(own, all_, v, v, all_ * 0.0, all_ * 1.0)
    assert len(found) == 8, found
    for a, b, low, high in found:
        half = (np.array(b) - a) / 2
        x, z = (np.array(a) + b) / 2 + np.array([-half[1], half[0]]) / 2
        assert not own[int(z // 2), int(x // 2)] and low == (0, 0) and high == (1, 1), ("a wall shows its back", a, b)


def several(at, one, street, length):
    """Arches in a row out of one plan: a whole one between two halves, on piers with walls, below beams that are arched themselves."""
    a, b, low, high = 0.3 * length, 0.7 * length, 22.0, DECK - 4
    whole = [[s, high - (high - low) * (2 * (s - a) / (b - a) - 1) ** 2] for s in np.linspace(a + 2, b - 2, 15)]
    left = [[s, high - (high - low) * ((s - 8) / (a - 10)) ** 2] for s in np.linspace(8, a - 2, 9)]
    right = [[length - s, y] for s, y in reversed(left)]
    rib = {k: v for k, v in one["arch"].items() if k != "top"}
    bents = sorted({9.0, length - 9, *np.linspace(a + 5, b - 5, 7).tolist(), *(v for s in (0.4, 0.8) for v in (s * a + 4, length - s * a - 4))})
    piers = [{"s": [m - 1.5, m + 1.5], "out": 3.2, "in": 0.7, "panel": [0.6, 0.4], "ties": 3.0, "plinth": {"s": [m - 3, m + 3], "out": 3.7, "top": low - 1}} for m in (a, b)]
    plan = {**one, "deck": {**one["deck"], "arched": 0.5}, "bents": bents, "piers": piers, "arch": [{**rib, "top": left, "half": True, "struts": []}, {**rib, "top": whole, "struts": [length / 2], "strut": [0.9, 0.7]}, {**rib, "top": right, "half": True, "struts": []}]}
    streets = Map(at / "map/map.osm", json.loads((at / "map/changes.json").read_text()) if (at / "map/changes.json").exists() else None)
    streets.place(json.loads((at / "map/map.json").read_text())["box"])
    grids = bridge.grids(at / "town")
    kept = json.dumps(plan)
    def part(*names):
        made = bridge.Bridge(plan, LineString(streets.line(plan["way"])), *grids)
        for name in names:
            if name == "arch": [made.arch(r) for r in made.arches]
            else: getattr(made, name)()
        faces = [(f[0][f[3]], f[1][f[3]].mean(1)) for v in made.faces.values() for f in v]
        return made, np.concatenate([t for t, _ in faces]), np.concatenate([n for _, n in faces])
    made, ribs, normal = part("arch")
    assert json.dumps(plan) == kept, "the plan is not the same after a bridge was made from it"
    assert [len(r["free"]) for r in made.arches] == [1, 0, 1], "half an arch is not known as one"
    along = lambda p: np.array([made.turn * (made.line.project(Point(q[0], q[2])) - made.zero) for q in p])
    mid = ribs.mean(1)
    s = along(mid)
    axis = made.spot(np.array([10.0]))[0] - made.spot(np.array([9.0]))[0]
    face = normal[:, 0] * axis[0] + normal[:, 2] * axis[1]
    # Each half is closed where it ends in the air, on both ribs, and one sees that from there.
    for end, way in ((8, -1), (length - 8, 1)): assert ((np.abs(s - end) < 0.1) & (face * way > 0.9)).sum() == 4, ("half an arch is hollow at its end", end)
    assert not ((np.abs(s - a - 2) < 0.1) & (np.abs(face) > 0.95)).any()
    # Its ribs are tied where the plan says so, and nowhere else.
    q = along(ribs.reshape(-1, 3))
    across = ((ribs.reshape(-1, 3)[:, ::2] - made.spot(q)) * (made.spot(q, 1.0) - made.spot(q))).sum(1).reshape(-1, 3)
    ties = across.min(1) * across.max(1) < 0
    # The end of a half one and its ribs lie on one side of the middle each.
    assert ties.sum() and np.abs(s[ties] - length / 2).max() < 0.6, ("ribs are tied elsewhere", np.unique(s[ties].round(1)))
    assert abs(np.ptp(ribs[ties][:, :, 1]) - 0.7) < 0.01 and abs(np.ptp(q.reshape(-1, 3)[ties]) - 0.9) < 0.02, "a tie is not as deep or as long as the plan says"
    # As deep at the free end as at the crown of a whole one.
    for q in (8.0, length / 2, length - 8):
        y = ribs[np.abs(s - q) < 1.2][:, :, 1]
        assert abs(np.ptp(y) - rib["deep"][0]) < 0.35, ("the crown is not as deep as measured", q, np.ptp(y))
    # Between two columns one can look higher up than beside them.
    _, slab, _ = part("slab")
    corner = slab.reshape(-1, 3)
    u = along(corner)
    road = street(corner[:, 0], corner[:, 2])
    gap = lambda q: (road - corner[:, 1])[np.abs(u - q) < 0.45].max()
    m = len(bents) // 2
    deep = one["deck"]["beams"][2]
    assert abs(gap(bents[m]) - deep) < 0.08 and abs(gap((bents[m] + bents[m + 1]) / 2) - deep + 0.5) < 0.08 and abs(gap(3.0) - deep + 0.5) < 0.08, ("the beams are not arched", gap(bents[m]), gap(3.0))
    # A pier goes from the ground into the beams, open in its middle but for the ties. No column stands beside its arch.
    _, wall, _ = part("piers")
    corner = wall.reshape(-1, 3)
    for q in (a, b):
        c = corner[np.abs(along(corner) - q) < 1.6]
        x, z = made.spot(np.array([q]))[0]
        assert c[:, 1].min() < grids[1](x, z) and deep - 0.55 < street(x, z) - c[:, 1].max() < deep, "a pier does not carry the deck"
        beside = np.hypot(*(c[:, ::2] - made.spot(along(c))).T)
        assert abs(beside[c[:, 1] > low].min() - 0.7) < 0.05 and abs(beside[c[:, 1] > low].max() - 3.2) < 0.05
    _, posts, _ = part("bents")
    corner = posts.reshape(-1, 3)
    u = along(corner)
    for q in bents:
        r = made.arch_below(q)
        assert r and abs(corner[np.abs(u - q) < 0.5][:, 1].min() - np.interp(q, r["s"], r["y"]) + 0.3) < 0.7, ("a column does not stand on its arch", q)
    # Odd ones: a single pair of columns, one in the same place as a wall, one where two halves meet in the air, and a whole arch whose highest place is not in its middle.
    half = [[s, 24 - 0.05 * (length / 2 - s) ** 2] for s in np.linspace(length / 2 - 15, length / 2, 9)]
    odd = {"bents": [length / 2], "piers": []}
    single = bridge.Bridge({**plan, **odd, "arch": []}, made.line, *grids)
    assert abs(float(single.beams(length / 2)) - deep) < 1e-9, "a single pair of columns does not reach its beams"
    same = bridge.Bridge({**plan, "bents": [6.0, a - 1.5, length - 6]}, made.line, *grids)
    assert np.isfinite(same.beams(np.linspace(0, length, 999))).all() and abs(float(same.beams(6.0)) - deep) < 1e-9, "two supports in one place break the beams"
    meet = bridge.Bridge({**plan, **odd, "arch": [{**rib, "half": True, "top": half}, {**rib, "half": True, "top": [[length - s, y] for s, y in reversed(half)]}]}, made.line, *grids)
    assert [r["free"] for r in meet.arches] == [[-1], [0]] and meet.arch_below(length / 2), "a column between two halves misses both"
    skew = bridge.Bridge({**plan, "arch": {**rib, "top": [[s, 24 - 0.015 * (s - 0.5) ** 2] for s in np.linspace(0, 30, 16)]}}, made.line, *grids)
    assert skew.arches[0]["free"] == [], "a whole arch passes for half of one"


def seen(made, eyes, street, land, rays=1500):
    """Look all around from some places. Whatever one sees there has to turn its face to who looks: a hole, or a wall that is inside out, shows the back of something."""
    tri = np.concatenate([at[k] for rows in made.faces.values() for at, _, _, k in rows])
    a, e, f = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    normal = np.cross(e, f)      # The way round its corners says whether it is drawn, not the normals that shade it.
    i = np.arange(rays) + 0.5
    y, turn = 1 - 2 * i / rays, math.pi * (1 + 5 ** 0.5) * i
    ways = np.column_stack([np.sqrt(1 - y * y) * np.cos(turn), y, np.sqrt(1 - y * y) * np.sin(turn)])
    out = {}
    for name, (s, o, up) in eyes.items():
        x, z = made.spot(np.array([float(s)]), float(o))[0]
        eye = np.array([x, float(street(x, z)) + up, z])
        q, hits, back = np.cross(eye - a, e), 0, []
        for d in ways:
            p = np.cross(d, f)
            det = (e * p).sum(1)
            det = np.where(np.abs(det) < 1e-9, np.inf, det)
            u, w, t = ((eye - a) * p).sum(1) / det, (q @ d) / det, (f * q).sum(1) / det
            ok = np.flatnonzero((u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-3))
            if not len(ok): continue
            k = ok[t[ok].argmin()]
            at = eye + d * t[k]
            # What the ground hides is not seen, nor what the asphalt does.
            on = eye + d * np.linspace(0, t[k], 1200)[:, None]
            road = (np.diff(np.sign(on[:, 1] - street(on[:, 0], on[:, 2]))) != 0) & (shapely.distance(shapely.points(on[1:, 0], on[1:, 2]), made.line) < 3.7)
            if (on[:, 1] < land(on[:, 0], on[:, 2]) - 0.02).any() or road.any(): continue
            hits += 1
            if normal[k] @ d > 1e-9: back.append(at.round(2).tolist())
        assert not back, ("one sees the back of a face", name, len(back), back[:3])
        out[name] = hits / rays
    return out


def roofed():
    """Two galleries that have nothing in common but their maker, and a box girder with a railing one looks through. What a car needs is free, and nothing is inside out."""
    share = []
    for side, half, long, bays, bend, climb in ((-1, 3.66, 74.0, 5, 30, 0.05), (1, 3.0, 46.0, 7, -18, -0.03)):
        line = LineString([(bend * math.sin(z / 90), z) for z in range(-60, 141, 4)])
        level = lambda x, z: 54.0 + climb * line.project(shapely.points(x, z))
        def land(x, z):
            # Up the hill on one side and down to the water on the other. More of o is less of x here.
            o = -(np.asarray(x, float) - bend * np.sin(np.asarray(z, float) / 90)) * side
            return level(x, z) - 0.05 - np.where(o > 6, (o - 6) * 0.6, 0) + np.where(o < -6, (-o - 6) * 0.8, 0)
        wide = half + 5
        top = [[0, 54 + climb * 60 + 12], [long, 54 + climb * (60 + long) + 12]]
        steps = lambda y: ([[-wide, y], [-wide + 4, y + 1.5], [2, y + 3], [wide + 6, 0]] if side < 0 else [[-wide - 6, y + 3], [-2, y + 1.5], [wide - 4, y], [wide, 0]])
        plan = {"way": "way/1", "zero": line.interpolate(60).coords[0], "towards": line.interpolate(120).coords[0], "ends": [1, long - 1], "half": half, "open": side, "walls": {"open": wide, "hill": wide - 0.8, "thick": 1.6},
                "bays": bays, "pillar": 2.0, "arcade": [4.2, 5.8], "ceiling": {"side": 6.4, "middle": 7.4, "rib": [0.9, 0.5]}, "roof": {"edge": top, "slope": 0.05, "to": wide + 8, "band": 2.0},
                **({"stones": {"kinds": {"slate": 0.6, "slate_red": 0.4}, "high": 0.9, "long": [0.8, 1.8], "ring": 1.4, "band": "sandstone"}} if side < 0 else {}),
                "heads": [{"s": [0, 1.1], "gate": [half + 1.2, 4.3, 5.9], "steps": steps(top[0][1]), "band": [8.4, 10.8]}, {"s": [long - 1.1, long], "gate": [half + 1.2, 4.3, 5.9], "steps": steps(top[1][1])}],
                "rail": {"in": half + 1.2, "out": half + 1.5, "high": 1.0, "pitch": 2.4, "bars": [[0, 0.2], [0.4, 0.75]], "pipe": 1.0, "posts": []}}
        kept = json.dumps(plan)
        made = gallery.Gallery(plan, line, level, land).make()
        assert json.dumps(plan) == kept
        got = seen(made, {"drives in": (-14, 0, 1.5), "inside": (long * 0.4, 1, 1.5), "looks out": (long * 0.7, side * 3, 1.7), "leaves": (long + 16, 1, 1.5), "from the water": (long / 2, side * 40, -6), "from the air": (long / 2, side * 12, 45)}, level, land)
        # Inside there is a roof over the whole road, on both sides of it a wall, and light comes in on the open one only.
        points = np.concatenate([row[0] for rows in made.faces.values() for row in rows])
        s = np.array([made.turn * (line.project(Point(x, z)) - made.zero) for x, _, z in points])
        o = ((points[:, ::2] - made.spot(s)) * (made.spot(s, 1.0) - made.spot(s))).sum(1)
        over = points[:, 1] - level(points[:, 0], points[:, 2])
        assert s.min() > -0.3 and s.max() < long + 0.3, ("a gallery is longer than its plan", s.min(), s.max())
        assert not ((np.abs(o) < half + 0.9) & (over > 0.3) & (over < 4.2)).any(), "something stands on the road"
        assert abs(o.min() + (wide if side < 0 else wide + 8)) < 0.4 and abs(o.max() - (wide if side > 0 else wide + 8)) < 0.4, ("it is open on the wrong side", o.min(), o.max())
        if side < 0:
            # Its end walls are laid of single stones: they cover the wall but for the joints, none lies over another, and the shares are about as asked.
            found, alone = {}, gallery.Gallery(plan, line, level, land)
            for h, way in zip(plan["heads"], (-1, 1)): alone.lay(h, h["s"][0 if way < 0 else 1], way, np.random.default_rng(1))
            for (finish, _), rows in alone.faces.items():
                if finish in ("slate", "slate_red", "sandstone"):
                    for at, n, _, k in rows:
                        if abs(n[0, ::2] @ (made.spot(np.array([5.0])) - made.spot(np.array([4.0])))[0]) < 0.7: continue        # the side of one
                        q = at[k]
                        found[finish] = found.get(finish, 0) + np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum() / 2
            walls = 0
            for h in plan["heads"]:
                m = sum(h["s"]) / 2
                foot = min(made.bottom(*h["s"], o, o) for o in np.linspace(h["steps"][0][0], h["steps"][-1][0], 12))
                walls += sum((o1 - o0) * (top - foot) for (o0, top), (o1, _) in zip(h["steps"], h["steps"][1:])) - 2 * h["gate"][0] * (float(made.deck(m)) + 5.55 - foot)
            assert set(found) == {"slate", "slate_red", "sandstone"} and 0.45 < found["slate"] / (found["slate"] + found["slate_red"]) < 0.75, found
            assert 0.8 * walls < sum(found.values()) < 1.05 * walls, ("the stones do not cover the wall, or cover it twice", sum(found.values()), walls)
        # A ray from a driver's eye to that side leaves between two pillars, and does not on the other.
        middle = (made.pillars[1] + made.pillars[2]) / 2
        tri = np.concatenate([row[0][row[3]] for rows in made.faces.values() for row in rows])
        def free(at, to, rise=0.0):
            a, b = (np.array([*made.spot(np.array([at]), v)[0], 0])[[0, 2, 1]] for v in (0.0, to))
            if rise: a[[0, 2]] = b[[0, 2]]
            a[1], b[1] = (float(level(a[0], a[2])) + v for v in (2.0, 2.0 + rise))
            p = np.cross(b - a, tri[:, 2] - tri[:, 0]); det = ((tri[:, 1] - tri[:, 0]) * p).sum(1); det = np.where(np.abs(det) < 1e-9, np.inf, det)
            u = ((a - tri[:, 0]) * p).sum(1) / det; q = np.cross(a - tri[:, 0], tri[:, 1] - tri[:, 0]); w = q @ (b - a) / det; t = ((tri[:, 2] - tri[:, 0]) * q).sum(1) / det
            return not ((u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0) & (t < 1)).any()
        assert free(middle, side * (wide + 7)) and not free(middle, -side * (wide + 7)), "it is not open to the valley alone"
        assert not any(free(at, to, 30.0) for at in np.linspace(1.7, long - 1.7, 25) for to in np.linspace(-half, half, 5)), "one sees the sky through its roof"
        share.append(got["inside"])
    # In a tight bend no plant finds a hole in its roof either, on the outer side or the inner.
    for side in (-1, 1):
        for wide in (60, 90):
            line = LineString([(wide * (1 - math.cos(a / wide)), wide * math.sin(a / wide)) for a in np.arange(0, 121, 2.0)])
            made = gallery.Gallery({**plan, "zero": line.interpolate(20).coords[0], "towards": line.interpolate(70).coords[0], "ends": [0, 60], "heads": [{"s": [0, 1]}, {"s": [59, 60]}], "open": side, "roof": {"to": 21}}, line, None, None)
            spots = np.array(gallery.roof(made))
            s, o = np.meshgrid(np.arange(0.5, 60, 0.5), np.arange(-20.5, made.plan["walls"]["open"] - 0.4, 0.5) * side)
            points = np.concatenate([made.spot(s[k], o[k, 0]) for k in range(len(s))])
            away = np.hypot(points[:, None, 0] - spots[:, 0], points[:, None, 1] - spots[:, 1]).min(1)
            assert away.max() <= 2.2, ("a hole in the roof for a bush", side, wide, away.max())
    line = LineString([(40 * math.sin(z / 150), z) for z in range(-60, 301, 4)])
    level = lambda x, z: 60 + 0.05 * line.project(shapely.points(x, z))
    land = lambda x, z: level(x, z) - 0.1 - 30 * np.clip(1 - np.abs((np.asarray(z, float) - 85) / 85), 0, 1)
    plan = {"way": "way/1", "zero": line.interpolate(60).coords[0], "towards": line.interpolate(200).coords[0], "ends": [0, 180.0], "kerb": 4.8, "finishes": {"concrete": "pale"}, "deck": {"edge": 5.4, "slab": 0.3, "box": {"half": [3.2, 2.6], "deep": [2.2, 5.6], "on": [45, 135]}},
            "rail": {"in": 4.9, "out": 5.2, "high": 1.05, "pitch": 2.4, "bars": [[0, 0.2], [0.42, 0.78]], "pipe": 1.05, "posts": []}, "piers": [{"s": [m - 2, m + 2], "out": 2.7, "in": 0} for m in (45, 135)], "abutments": [[-3, 0.3], [179.7, 183]]}
    made = bridge.Bridge(plan, line, level, land).make()
    seen(made, {"drives": (60, -2, 1.5), "leans on the railing": (60, 4.5, 1.3), "beside": (90, 7, 0.4), "beside, left": (90, -7, 0.4), "below": (45, 12, -12), "under its middle": (90, 1, -6), "from an end": (-15, -8, -0.5)}, level, land, 900)
    assert {f for f, _ in made.faces} == {"pale", "masonry", "steel"}, "a finish keeps its old name"
    # Its walls go up into the slab, and its columns up into its underside.
    level_ = lambda x, z: np.full(np.shape(z), 60.0)
    straight = LineString([(0, z) for z in range(-60, 301, 4)])
    flat = {**plan, "zero": [0, 0], "towards": [0, 60], "piers": [], "bents": [45, 135], "column": {"at": 1.8, "across": 1.0, "along": 1.2, "tie": 6.0}}
    alone = bridge.Bridge(flat, straight, level_, lambda x, z: level_(x, z) - 25)
    alone.bents()
    tops = np.concatenate([row[0] for rows in alone.faces.values() for row in rows])
    assert 0.03 < tops[:, 1].max() - (60 - 5.6) < 0.3 and set(np.round(np.sign(tops[:, 0]))) == {-1, 1}, "columns end beside the girder that they carry"
    girder = bridge.Bridge(flat, straight, level_, lambda x, z: level_(x, z) - 25).make()
    # Wherever its columns stand along it, the girder as it is drawn comes down into them.
    for on in ([45, 135], [45.75, 135.75], [44.3, 134.9], [46.45, 135.05]):
        odd = {**flat, "bents": on, "deck": {**flat["deck"], "box": {**flat["deck"]["box"], "on": on}}}
        drawn, stands = (bridge.Bridge(odd, straight, level_, lambda x, z: level_(x, z) - 25) for _ in range(2))
        drawn.slab(); stands.bents()
        under = np.concatenate([row[0] for rows in drawn.faces.values() for row in rows if np.abs(np.abs(row[0][:, 0]) - flat["deck"]["box"]["half"][1]).max() < 0.01])
        z, k = np.unique(under[:, 2].round(4), return_index=True)
        for m in on:
            top = np.concatenate([row[0] for rows in stands.faces.values() for row in rows])
            top = top[np.abs(top[:, 2] - m) < 1]
            v = np.linspace(m - 0.6, m + 0.6, 25)
            gap = np.interp(v, z, under[k, 1]) - top[:, 1].max()
            assert gap.max() < -0.02 and abs(np.interp(m, z, under[k, 1]) - 54.4) < 0.01, ("a column ends below the girder", on, gap.max())
    walls = np.concatenate([row[0] for rows in girder.faces.values() for row in rows])
    assert walls[(np.abs(np.abs(walls[:, 0]) - 3.2) < 0.01) & (walls[:, 1] > 59)][:, 1].min() > 59.67, "one sees through between slab and girder"
    try: bridge.Bridge({**flat, "column": {**flat["column"], "at": 4.0}}, straight, level_, level_).bents()
    except ValueError as said: assert "beside its girder" in str(said)
    else: raise AssertionError("columns stand beside the girder")
    assert np.allclose(made.beams([45, 90, 135, 0, 180]), [5.6, 2.2, 5.6, 2.2, 2.2]) and np.diff(made.beams(np.linspace(45, 90, 20))).max() < 0, "the girder is not deepest at its piers"
    return share


def needle(coast, plants):
    """A needle of bare rock on the coast, which the survey's own ground cuts off: a wood on it for its sheet of plants. Beside it stands a real tree. Beyond the survey nothing is known."""
    at, spot = coast.at / "needle", (-150.0 * coast.flip, 40.0)
    (at / "map").mkdir(parents=True)
    # Another one stands where nobody flew.
    rock = lambda x, z: 16 * sum(np.clip(1 - np.hypot(x - a, z - b) / 14, 0, 1) for a, b in (spot, (340.0 * coast.flip, -40.0)))
    coast.grid("needle/map/heights.npz", 4, 440, lambda x, z: coast.height(x, z) + rock(x, z))
    with np.load(at / "map/heights.npz") as got: ground = Slope(dict(cell=4, x=got["at"][0], z=got["at"][1], rows=got["height"].shape[0], columns=got["height"].shape[1], y=got["height"].astype(float)))
    coast.grid("needle/high.npz", 2, 400, lambda x, z: np.maximum(plants(x, z), rock(x, z)))
    unknown = lambda x: x * coast.flip > 300
    # Two surveys never lie in quite the same place, and over one wooded half of the land the surface runs three metres too low.
    coast.grid("needle/tops.npz", 2, 400, lambda x, z: np.where(unknown(x), 9999.0, ground(x + 1.0, z - 1.0) + plants(x, z) - 3.0 * ((z > 0) & (plants(x, z) > 1))))
    for name in ("high", "tops"):
        with np.load(at / f"{name}.npz") as got: one = {k: got[k] for k in got.files}
        np.savez_compressed(at / f"{name}.npz", **one, source=np.zeros(one["height"].shape, "i2"))
    before = np.load(at / "high.npz")["height"].astype(float)
    crags.main(at / "high.npz", at / "tops.npz", at / "map")
    after = np.load(at / "high.npz")["height"].astype(float)
    v = np.arange(-400, 401, 2.0)
    x, z = np.meshgrid(v, v)
    on = np.hypot(x - spot[0], z - spot[1])
    assert before[on < 5].min() > 10 and after[on < 5].max() < 4, ("a crag bears trees", after[on < 5].max())
    away = (on > 16) & (before > 1) & ~unknown(x)
    assert away.sum() > 100 and np.abs(after - before)[away].max() == 0, "a real tree went with the rock"
    assert ((before > 3) & unknown(x)).sum() > 10 and (after == before)[unknown(x)].all(), "where no survey lies something was put right"
    # One tree on a slope of two in one, and the surface a whole cell further down.
    v = np.arange(41) * 2.0
    ground, high = np.broadcast_to(v * 2, (41, 41)), np.zeros((41, 41))
    high[20, 20] = 5
    for shift in (-4.0, 4.0): assert (crags.crags(high, ground + shift + high, ground, 2.0)[0] == high).all(), "a tree on a steep slope is gone"
    # A rock, a new tree on another one, and an old survey that saw neither the tree nor more than half of any. Each point is judged by who saw it, and where the sheets are of two years by nobody.
    x, z = np.meshgrid(v, v)
    cone = lambda a, b: 12 * np.clip(1 - np.hypot(x - a, z - b) / 12, 0, 1)
    ground, trees = cone(26, 26) + cone(66, 66), 8.0 * ((x % 10 < 3) & (z % 10 < 3))
    high = np.maximum(trees, np.where(cone(26, 26) + cone(66, 66) > 3, 14.0, 0))
    year = np.where(x + z < 80, 0, 1)
    tops = ground + trees * np.where(year == 0, 1.0, 0.45)
    got, rock = crags.crags(high, tops, ground, 2.0, year)
    assert rock[13, 13] and rock[33, 33] and (got[(trees > 0) & (ground == 0)] == 8).all(), "a tree that an old survey shows at half its height is gone"
    assert not crags.crags(high, tops, ground, 2.0, np.where(year == 1, -1, 0))[1][year == 1].any(), "a new tree is judged by the survey before it"
    crags.main(at / "high.npz", at / "tops.npz", at / "map")
    assert np.abs(np.load(at / "high.npz")["height"] - after).max() < 1e-6, "a second time changes more"


def judge(coast):
    at, plane = coast.at, coast.plane
    coast.maps()
    coast.grid("map/heights.npz", 4)
    coast.photo()
    true = LineString([(coast.road(z), z) for z in np.arange(-420, 421, 2.0)])
    # The deck is measured, as a photograph shows it somewhere else.
    deck = [[float(coast.road(z)), float(z), DECK] for z in np.arange(-coast.gorge - 8, coast.gorge + 9, 4.0)]

    plan = {"map": str(at / "map"), "photo": str(at / "photo.png"), "area": {"at": [-HALF, -HALF]}, "step": 1, "roads": {"primary": WIDE}, "known": {"way/2": deck}}
    town, found, _, _ = straighten.straighten(plan)
    off = [true.distance(Point(plane.metres(*p))) for w in ("way/1", "way/3") for p in found["lines"][w] if abs(plane.metres(*p)[1]) < 380]
    assert np.median(off) < 0.5 and max(off) < 1.3, ("the road is not where the photograph has it", np.median(off), max(off))
    (at / "map/changes.json").write_text(json.dumps(found))

    plan = {"photo": str(at / "photo.png"), "map": str(at / "map"), "area": {"at": [-HALF, -HALF]}, "step": 1, "erase": {"primary": 6}, "bridges": 8, "water": 0.0, "sun": coast.sun}
    v = np.arange(-HALF, HALF) + 0.5
    x, z = np.meshgrid(v, v)
    # Of ground in deep shadow the photograph tells nothing. A dark wood is dark.
    left, seen = colour.colour(plan), colour.colour({**plan, "shade": 0.04, "high": str(at / "above.npz")})
    of = lambda picture, where: linear(picture[..., :3] / 255.0)[where].mean() / coast.tone[where].mean()
    assert of(left, coast.deep) < 0.2, ("the test has no shadow", of(left, coast.deep))
    lit_there = of(seen, ndimage.binary_dilation(coast.deep, iterations=12) & ~ndimage.binary_dilation(coast.deep, iterations=4))
    near(of(seen, coast.deep) / lit_there, 1, 0.15, "ground in deep shadow is black")
    # Colour and green out of the same ground: with one tone all around it, the shadow has that green, whatever stood on the road beside it.
    around = ndimage.binary_dilation(coast.deep, iterations=12) & ~ndimage.binary_dilation(coast.deep, iterations=4) & (np.abs(x - coast.road(z)) > 7)
    near(seen[..., 3][coast.deep].mean() / 255, seen[..., 3][around].mean() / 255, 0.04, "a shadow has another green than the ground around it")
    alone = np.ones((4, 4, 1))
    assert (colour.nearest(alone * 0.3, np.ones((4, 4), bool)) == 0.3).all(), "without any ground in the light a colour is made up"
    assert left[..., 3][coast.deep].mean() > 200 and seen[..., 3][coast.deep].mean() < 100, ("a shadow is green", left[..., 3][coast.deep].mean(), seen[..., 3][coast.deep].mean())
    # The survey has cells of two metres.
    inside = ndimage.binary_erosion(coast.wood, iterations=3)
    near(of(seen, inside) / of(left, inside), 1, 0.05, "a dark wood is taken for a shadow")
    # As a place asks for it, with names from the folder of the plan.
    (at / "colour.json").write_text(json.dumps({**plan, "photo": "photo.png", "map": "map", "shade": 0.04, "high": "above.npz"}))
    subprocess.run([sys.executable, "-m", "tools.landscape.colour", str(at / "colour.json"), str(at / "ground.webp")], check=True, cwd=Path(__file__).parents[1], stdout=subprocess.DEVNULL)
    assert np.abs(np.asarray(Image.open(at / "ground.webp").convert("RGB"), int) - seen[..., :3]).mean() < 4, "the tool makes another picture when it is called by name"
    bare = linear(seen[..., :3] / 255.0)
    dry = (coast.height(x, z) > 8) & (np.abs(z) > coast.gorge + 30) & (np.abs(z) < 400)
    on, beside = (np.abs(x - coast.road(z)) < 3) & dry, (np.abs(np.abs(x - coast.road(z)) - 14) < 3) & dry
    near(bare[on].mean() / bare[beside].mean(), 1, 0.12, "a road is left in the colour of the ground")
    # The light is off: slopes to the sun and away from it have one colour again.
    share = bare.mean(-1) / coast.tone.mean(-1)
    lean = np.gradient(coast.height(x, z), axis=1) * coast.flip
    before = linear(np.asarray(Image.open(at / "photo.png"), "f4")[..., :3] / 255).mean(-1) / coast.tone.mean(-1)
    spread = lambda s: np.std(ndimage.uniform_filter(s, 9)[dry & ~on & (np.abs(lean) < 1)]) / np.mean(s[dry & ~on])
    assert spread(share) < 0.6 * spread(before), ("the light is still in the picture", spread(share), spread(before))
    assert seen[..., 3][dry & (z > 0)].mean() > seen[..., 3][dry & (z < 0)].mean() + 20, "green is not told from dry"

    report = build.build(at / "map", at / "town", {"country": True, "side": coast.side, "guess_pavements": False}, found)
    assert not report["broken"] and not report["tight"], report
    # In a town a whole block lies as high as its pavement. Here the coast would.
    levels, book = (at / "town/levels.bin").read_bytes(), json.loads((at / "town/town.json").read_text())
    high = sum(zlib.decompress(levels[a:a + n]).count(RAISED) for a, n in (s["levels"] for s in book["sections"])) * book["cell"] ** 2
    assert 60 < high < 300, ("a pavement of fifty metres lifts the country beside it", high)
    street, land = bridge.grids(at / "town")
    lanes = [np.array(r["points"]).reshape(-1, 3) for r in json.loads((at / "town/network.json").read_text())["lanes"]]
    for p in lanes:
        run = np.hypot(np.diff(p[:, 0]), np.diff(p[:, 2]))
        rise = np.abs(np.diff(p[:, 1]))[run > 0.5] / run[run > 0.5]
        assert rise.max(initial=0) < 0.14, ("a road goes over every bump", rise.max())
    # Where the town ends and the landscape begins there is no step, also at the ends of the bridge.
    made = json.loads((at / "town/town.json").read_text())["land"]
    own = heights.unpack(made, (at / "town/land.bin").read_bytes())[1] == 1
    corners = np.zeros((made["rows"], made["columns"]), bool)
    for a in (slice(None, -1), slice(1, None)):
        for b in (slice(None, -1), slice(1, None)): corners[a, b] |= own
    j, i = np.nonzero(corners)
    gx, gz = made["x"] + i * made["cell"], made["z"] + j * made["cell"]
    # Only where the bridge begins and the asphalt lies on top may the ground stay below it.
    step = street(gx, gz) - land(gx, gz)
    hidden = (np.abs(gx - np.array([coast.road(z) for z in gz])) < 3.5) & (np.abs(np.abs(gz) - coast.gorge) < 16) & (step > 0)
    assert np.abs(step[~hidden]).max() < 0.002, ("a step between road and ground", np.abs(step[~hidden]).max())
    assert step.max() < 0.4 and (step > 0.002).sum() < 12, ("the ground lies far below the road", step.max(), (step > 0.002).sum())
    middle = np.array([[coast.road(z), z] for z in np.linspace(-coast.gorge * 0.8, coast.gorge * 0.8, 9)])
    assert np.abs(street(*middle.T) - DECK).max() < 0.4, ("the deck is not as measured", street(*middle.T))
    near(float(land(coast.road(0), 0)), 6, 4, "the gorge is filled under the bridge")

    length = 2 * coast.gorge + 16
    span = coast.gorge * 0.9
    arch = [[length / 2 + s, 20 + (DECK - 26) * (1 - (s / span) ** 2)] for s in np.linspace(-span, span, 21)]
    plan = {"way": "way/2", "zero": deck[0][:2], "towards": deck[-1][:2], "ends": [0, length], "deck": {"edge": 4.4, "slab": 0.35, "beams": [2.6, 0.5, 1.2]},
            "rail": {"in": 3.9, "out": 4.3, "high": 1.1, "foot": 0.3, "cap": 0.2, "pitch": 0.8, "open": 0.4, "posts": [0.5, length - 0.5]}, "bents": list(np.linspace(12, length - 12, 9)),
            "column": {"at": 2.6, "along": 0.6, "across": 1.0, "tie": 9.0}, "arch": {"top": arch, "deep": [1.5, 2.7], "at": 2.6, "across": 1.3}, "abutments": [[0, 6], [length - 6, length]]}
    # Twice: the second takes the place of the first, and of nothing else.
    (at / "bridge").mkdir()
    (at / "bridge/piece_mine.glb.bin").write_text("mine")
    # A book of somebody else's that lists a file which no bridge makes.
    (at / "bridge/notes.txt").write_text("mine")
    (at / "bridge/bridge.json").write_text('{"way": "way/1", "walls": [], "pieces": ["notes.txt", "piece_1.glb.bin"]}')
    (at / "bridge/piece_1.glb.bin").write_text("of an earlier one")
    for _ in range(2): many = bridge.build(plan, at / "map", at / "town", at / "bridge")
    assert (at / "bridge/piece_mine.glb.bin").read_text() == (at / "bridge/notes.txt").read_text() == "mine" and not (at / "bridge/piece_1.glb.bin").exists() and not list(at.glob("bridge?*")), "the bridge took somebody's file"
    book, points = json.loads((at / "bridge/bridge.json").read_text()), []
    for name in book["pieces"]:
        data = (at / "bridge" / name).read_bytes()
        size = int.from_bytes(data[12:16], "little")
        head, body = json.loads(data[20:20 + size]), data[28 + size:]
        for p in head["meshes"][0]["primitives"]:
            a = head["accessors"][p["attributes"]["POSITION"]]
            points.append(np.frombuffer(body, "<f4", a["count"] * 3, head["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(-1, 3))
    points = np.concatenate(points)
    assert many < 60000 and points[:, 1].max() < DECK + 1.6, ("something stands up through the road", points[:, 1].max())
    assert np.abs(points[:, 0] - coast.road(points[:, 2])).max() < 9, "a part of the bridge lies beside its road"
    # What stands under it is founded: at the gorge's floor there is no gap below the lowest point.
    feet = points[np.abs(points[:, 1] - land(points[:, 0], points[:, 2])) < 3]
    assert len(feet) > 20 and points[:, 1].min() < 40, "the bridge hangs in the air"
    assert len(book["walls"]) > 10 and all(abs(w[4] - DECK - 1.1) < 0.4 for w in book["walls"]), "railings are not walls"

    several(at, plan, street, length)

    # Trees and scrub of known height on known spots, none on the cliffs, one of them on the road and one under the bridge.
    dice = np.random.default_rng(5)
    spots = [(x, z) for x, z in dice.uniform(-300, 300, (400, 2)) if x * coast.flip > -160 and abs(x - coast.road(z)) > 14 and abs(z) > coast.gorge + 20]
    kept = []
    for p in spots:
        if all(math.dist(p, q) > 13 for q in kept): kept.append(p)
    high = {p: 5 + 14 * dice.random() for p in kept} | {(float(coast.road(150)), 150.0): 9.0, (float(coast.road(0)) + 5, 0.0): 9.0}

    echo = next((x, z) for z in range(-300, 300, 4) for x in range(-60, 60, 4) if abs(z) > coast.gorge + 30 and abs(x - coast.road(z)) > 20 and all(math.dist((x, z), p) > 14 for p in high))

    def plants(x, z):
        out = np.where((z > coast.gorge + 20) & (coast.height(x, z) > 20), 1.2, 0.0)
        # An echo of a bird, 70 metres up.
        out[(np.abs(x - echo[0]) < 3) & (np.abs(z - echo[1]) < 3)] = 70
        for (px, pz), h in high.items(): out = np.maximum(out, h * np.clip(1.3 - (np.hypot(x - px, z - pz) / 5.5) ** 2 * 1.3, 0, 1))
        return out
    coast.grid("plants.npz", 2, 400, plants)
    needle(coast, plants)
    plan = {"high": str(at / "plants.npz"), "colour": str(at / "ground.webp"), "area": {"at": [-HALF, -HALF]}, "pixel": 1, "map": str(at / "map"), "water": 0.0, "free": {"primary": 6}, "bridges": 16, "green": 0.0,
            "trees": [{"kind": "round", "over": 12}, {"kind": "storeys"}], "scrub": [{"kind": "ball"}, {"kind": "round"}],
            "under": {"kinds": ["ball", "storeys"], "share": 0.8 if coast.flip > 0 else 0.5, "high": [0.3, 0.8], "south": coast.flip < 0}}
    (at / "growing.json").write_text(json.dumps(plan))
    growth.main(at / "growing.json", at / "growth")
    trees, low = growth.growth(plan)[2:4]
    assert abs(len(trees) - len(kept)) <= 0.05 * len(kept), ("trees were lost or invented", len(trees), len(kept))
    for p in kept[:40]:
        d = np.hypot(trees[:, 0] - p[0], trees[:, 1] - p[1])
        assert d.min() < 3 and abs(trees[d.argmin(), 2] - high[p]) < 0.25 * high[p] and trees[d.argmin(), 4] == (0 if trees[d.argmin(), 2] >= 12 else 1), (p, high[p], trees[d.argmin()])
    assert np.hypot(trees[:, 0] - echo[0], trees[:, 1] - echo[1]).min() > 5 and trees[:, 2].max() < 25, "a bird became a tree"
    assert np.abs(trees[:, 0] - coast.road(trees[:, 1])).min() > 5, "a tree on the road"
    tall = growth.growth({**plan, "from": 12})[2]
    assert 0 < len(tall) < len(trees) and tall[:, 2].min() > 10.5, ("a bush counts as a tree", tall[:, 2].min())
    # Crowns beside the road stay out of the lanes, unless their boughs begin above whoever drives there.
    side = lambda rows: rows[:, 3] / 2 - (np.abs(rows[:, 0] - coast.road(rows[:, 1])) - 6)
    coast.grid("beside.npz", 2, 400, lambda x, z: 11 * np.clip(1.3 - (np.hypot(z % 24 - 12, np.abs(x - coast.road(z)) - 7) / 11) ** 2 * 1.3, 0, 1) * (np.abs(z) > coast.gorge + 40))
    by_road = growth.growth({**plan, "high": str(at / "beside.npz")})[2]
    assert (by_road[:, 3] >= 0.22 * by_road[:, 2] - 0.01).any(), "every tree is a pole"
    assert len(by_road) > 10 and side(by_road).max() < 1.2 + 2.0, ("a crown hangs over the lanes", side(by_road).max())
    lifted = growth.growth({**plan, "high": str(at / "beside.npz"), "trees": [{"kind": "storeys", "lifted": True}]})[2]
    cut = lifted[:, 3] - by_road[:, 3]
    assert len(lifted) == len(by_road) and cut.min() > -0.01 and (cut > 1.5).sum() >= 10, ("a tall tree is cut as well, or none is", np.sort(cut))
    # So do bushes, at their broadest and wherever in their cell they stand.
    coast.grid("hedge.npz", 2, 400, lambda x, z: np.where(np.abs(z) > coast.gorge + 40, 2.8, 0.0))
    # From the ways as they are drawn, which is up to half a metre beside where the road was invented.
    town = Map(at / "map/map.osm", json.loads((at / "map/changes.json").read_text()))
    town.place(json.loads((at / "map/map.json").read_text())["box"])
    drawn = shapely.union_all([LineString(town.line(w)) for w in town.ways if town.tags[w].get("highway") == "primary"])
    # A road so narrow that it passes between the middles of all cells keeps them off as well.
    for free in (6, 0.001):
        hedge = growth.growth({**plan, "high": str(at / "hedge.npz"), "free": {"primary": free}})[3]
        j, i = np.nonzero(hedge)
        gap = shapely.distance(drawn, shapely.points(i * 2.0 - 400, j * 2.0 - 400)) - free
        over = np.maximum(hedge[j, i] * growth.BUSH, growth.LEAST) + growth.JITTER * 2.0 - gap
        assert over.max() < 1.2 + 0.05 and np.median(hedge[j, i][gap > 8]) > 2.7 and (gap < 3).sum() > 50, ("bushes hang over the lanes, or none is left beside them", free, over.max())
    # A roof over the road, with earth on it: a laser takes that for a hedge. Out to where it lies in the ground nothing grows, and everything does beside it.
    shed = {"way": "way/1", "zero": [coast.road(-300), -300], "towards": [coast.road(-250), -250], "ends": [1, 39], "open": -1, "walls": {"open": 9, "hill": 8, "thick": 1.5}, "pillar": 2, "bays": 4, "roof": {"to": 20}, "heads": [{"s": [0, 1]}, {"s": [39, 40]}]}
    (at / "a_gallery.json").write_text(json.dumps(shed))
    hedges = {**plan, "high": str(at / "hedge.npz"), "free": {"primary": 0.001}}
    open_, below = (growth.growth({**hedges, **more})[3] for more in ({}, {"galleries": [str(at / "a_gallery.json")]}))
    gone = np.argwhere((open_ > 0) & (below == 0)) * 2.0 - 400
    # More of o is less of x for who goes towards more z, and its roof lies on that side.
    o = np.array([(coast.road(z) - x) for z, x in gone]) * math.cos(math.atan(float(coast.road(-279) - coast.road(-281)) / 2))
    assert len(gone) > 120 and o.min() > -9 - 3 and o.max() < 20 + 3 and o.max() > 15 and o.min() < -5 and all(-311 < z < -252 for z, _ in gone), ("plants keep off the wrong ground", len(gone), o.min(), o.max(), gone[:, 0].min(), gone[:, 0].max())
    inside = [(z, x) for z in np.arange(-296, -266, 4.0) for x in coast.road(z) - np.arange(-6, 18, 3.0)]
    assert all(below[round((z + 400) / 2), round((x + 400) / 2)] == 0 for z, x in inside), "a bush on the roof"
    # A spot kept bare in the middle of a crown, where the crown's own middle would come to lie.
    some = kept[:12]
    left = growth.growth({**plan, "bare": [[*p, 1.5] for p in some]})[2]
    assert min(np.hypot(left[:, 0] - x, left[:, 1] - z).min() for x, z in some) >= 1.5, "a tree where none may stand"
    u = np.arange(low.shape[0]) * 2 - 400
    gx, gz = np.meshgrid(u, u)
    # A beach below a wood: the crowns that hang over it stay, and neither scrub nor what they drop lies on it. Water that falls there has nothing in its way.
    shutil.copytree(at / "map", at / "beach")
    x0, z0 = (float(v) for v in kept[int(np.argmax([z for _, z in kept]))])
    corners = [plane.degrees(x0 + a, z0 + b) if hasattr(plane, "degrees") else (plane.lat - (z0 + b) / plane.north, plane.lon + (x0 + a) / plane.east) for a, b in ((-20, -20), (20, -20), (20, 20), (-20, 20))]
    text = "".join(f'<node id="{7001 + k}" lat="{a:.9f}" lon="{o:.9f}"/>' for k, (a, o) in enumerate(corners))
    # On one coast the beach is a way, on the other a relation whose way has no tag.
    tag = '<tag k="natural" v="beach"/>'
    text += '<way id="700">' + "".join(f'<nd ref="{7001 + k % 4}"/>' for k in range(5)) + (tag if coast.flip > 0 else "") + "</way>"
    if coast.flip < 0: text += f'<relation id="701"><member type="way" ref="700" role="outer"/>{tag}<tag k="type" v="multipolygon"/></relation>'
    # A beach round a rock, whose outline has the tag as well.
    ring = [(plane.lat - (z0 - 260 + b * r) / plane.north, plane.lon + (x0 + a * r) / plane.east) for r in (12, 5) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    text += "".join(f'<node id="{7101 + k}" lat="{a:.9f}" lon="{o:.9f}"/>' for k, (a, o) in enumerate(ring))
    for w, first, t in ((710, 7101, tag), (711, 7105, "")): text += f'<way id="{w}">' + "".join(f'<nd ref="{first + k % 4}"/>' for k in range(5)) + t + "</way>"
    text += f'<relation id="712"><member type="way" ref="710" role="outer"/><member type="way" ref="711" role="inner"/>{tag}<tag k="type" v="multipolygon"/></relation>'
    (at / "beach/map.osm").write_text((at / "map/map.osm").read_text().replace("</osm>", text + "</osm>"))
    litter = [{**kind, "litter": [0.6, 0.3, 0.2]} for kind in plan["trees"]]
    before, after = (growth.growth({**plan, "trees": litter, "map": str(at / "beach"), "beaches": yes}) for yes in (False, True))
    rock = ways.under(at / "beach", low.shape, (-400, -400), 2.0, lambda tags: 0, also=lambda tags: 0.0 if tags.get("natural") == "beach" else None)
    square = lambda r: (np.abs(gx - x0) < r) & (np.abs(gz - z0 + 260) < r)
    assert rock[square(11) & ~square(6)].all() and not rock[square(4)].any() and square(4).any(), "the rock in a beach is sand"
    sand = (np.abs(gx - x0) < 19) & (np.abs(gz - z0) < 19)
    beyond_ = ((np.abs(gx - x0) > 24) | (np.abs(gz - z0) > 24)) & ((np.abs(gx - x0) > 16) | (np.abs(gz - z0 + 260) > 16))
    assert before[3][sand].max() > 1 and before[4][sand][:, 3].max() > 0.9, "nothing grows there that a beach could be free of"
    # A bush stands anywhere in its cell.
    beside_ = np.hypot(np.maximum(np.abs(gx - x0) - 20, 0), np.maximum(np.abs(gz - z0) - 20, 0)) < growth.JITTER * 2 * math.sqrt(2) - 0.02
    assert (beside_ & ~sand).any() and after[3][beside_].max() == 0 and after[3][~sand & (np.abs(gx - x0) < 26) & (np.abs(gz - z0) < 26)].max() > 0, "a bush may stand on the sand, or none beside it"
    assert after[3][sand].max() == 0 and after[4][sand][:, 3].max() == 0, "scrub or the floor of a wood on the sand"
    ferns_ = [np.frombuffer(g[1][-(low.shape[0] // 2) * (low.shape[1] // 2):], "u1").reshape(low.shape[0] // 2, -1) for g in (before, after)]
    inner = sand[: low.shape[0] // 2 * 2: 2, : low.shape[1] // 2 * 2: 2] & sand[1::2, 1::2][: low.shape[0] // 2, : low.shape[1] // 2]
    assert ferns_[0][inner].max() > 0 and ferns_[1][inner].max() == 0, "ferns on the sand, or none that could have been"
    assert len(after[2]) == len(before[2]) and (after[3] == before[3])[beyond_].all() and (after[4] == before[4])[beyond_].all() and (after[2] == before[2]).all(), "a beach fells trees, or changes what lies beyond it"
    (at / "falls.json").write_text(json.dumps({"falls": [{"path": [[x0 + 3, 40, z0, 0, 1.0, 9], [x0, 5, z0, 2, 2.0, 1]], "pool": 3.0, "run": [[x0 - 0.5 * k, 4, z0] for k in range(40)]}]}))
    wet = growth.growth({**plan, "falls": str(at / "falls.json")})
    assert np.hypot(wet[2][:, 0] - x0, wet[2][:, 1] - z0).min() >= 3 and np.hypot(trees[:, 0] - x0, trees[:, 1] - z0).min() < 3, "a tree stands in the fall"
    assert wet[3][np.hypot(gx - x0, gz - z0) < 3.5].max() == 0 and wet[3][(np.abs(gx - x0 + 9) < 8) & (np.abs(gz - z0) < 2)].max() == 0 and wet[3][beyond_].max() > 1, "bushes stand in the water, or nowhere"
    assert low[np.abs(gx - coast.road(gz)) < 4].max() == 0 and 1.0 < np.median(low[low > 0]) < 1.4, "scrub on the road, or not as high as it is"

    # Ferns below the trees that are drawn: none where no rule takes a tree, and no byte for them where the plan names no kind.
    half = (low.shape[0] // 2) * (low.shape[1] // 2)
    ferns = lambda plan: growth.growth(plan)[1][-half:]
    assert max(ferns(plan)) == 255 and max(ferns({**plan, "trees": [{"kind": "round", "over": 60}]})) == 0, "ferns below trees that nobody draws"
    empty = growth.growth({**plan, "under": {"kinds": []}})
    assert len(empty[1]) == len(growth.growth({k: v for k, v in plan.items() if k != "under"})[1]) == empty[0]["bytes"] and "under" not in empty[0], "room for ferns of no kind"

    # A photograph with crowns and their shadows on it, of ground that is not green, which has no alpha: what lies below is the ground beside them.
    with Image.open(at / "ground.webp") as whole: clean = np.asarray(whole.convert("RGB"), "f4") / 255
    v = np.arange(clean.shape[0]) - HALF + 0.5
    px, pz = np.meshgrid(v, v)
    seen, shaded = clean.copy(), np.zeros(clean.shape[:2], bool)
    open_ = [p for p in kept if p[1] < -coast.gorge - 30 and max(map(abs, p)) < 280]
    for x, z in open_:
        shaded |= np.hypot(px - x - 6, pz - z) < 4
        seen[np.hypot(px - x - 6, pz - z) < 4] *= 0.4
    for x, z in open_: seen[np.hypot(px - x, pz - z) < 5] = [0.1, 0.2, 0.08]
    Image.fromarray(np.rint(np.dstack([seen, np.zeros(shaded.shape)]) * 255).astype("u1")).save(at / "seen.png")
    below = growth.growth({**plan, "colour": str(at / "seen.png")})[4]
    cell = lambda x, z: below[round((z + 400) / 2), round((x + 400) / 2)]
    real = lambda x, z: clean[round(z + HALF) - 6:round(z + HALF) + 6, round(x + HALF) - 6:round(x + HALF) + 6].mean((0, 1))
    assert len(open_) > 20, "too few trees to judge by"
    for x, z in open_:
        assert cell(x, z)[3] > 0.95 and cell(x + 8, z)[3] > 0.6, ("a crown or its shadow stays on the ground", (x, z), cell(x, z), cell(x + 8, z))
        assert np.abs(cell(x, z)[:3] - real(x, z)).max() < 0.08, ("the ground below a tree has another colour than beside it", (x, z), cell(x, z), real(x, z))
    lone = [below[j, i, 3] for j in range(60, 160, 5) for i in range(60, 340, 5) if min(math.dist((i * 2 - 400, j * 2 - 400), p) for p in high) > 20 and abs(i * 2 - 400 - coast.road(j * 2 - 400)) > 14]
    # What a tree has dropped lies below it in its own colour. Another kind that says nothing of it stands on the ground around, and the open ground stays as it is.
    red = [0.6, 0.3, 0.2]
    strewn = growth.growth({**plan, "colour": str(at / "seen.png"), "trees": [{**plan["trees"][0], "litter": red}, plan["trees"][1]]})[4]
    alone = [(x, z) for x, z in open_ if min(math.dist((x, z), q) for q in kept if q != (x, z)) > 18]
    ask = {k: [strewn[round((z + 400) / 2), round((x + 400) / 2)] for x, z in alone if (high[x, z] > 12.6) == k and abs(high[x, z] - 12) > 0.6] for k in (True, False)}
    assert min(map(len, ask.values())) > 1, ("too few trees alone", {k: len(v) for k, v in ask.items()})
    assert np.abs(np.array(ask[True])[:, :3] - red).max() < 0.09, ("not the colour of what fell", np.array(ask[True]).round(2))
    assert np.abs(strewn - below)[..., 3].max() == 0 and np.abs(np.array(ask[False])[:, :3] - red).max() > 0.12 and np.abs(strewn - below)[..., :3][below[..., 3] == 0].mean() < 0.01, "litter in the open, or below the wrong tree"
    # Where nothing is a tree nothing is hidden, neither by scrub as high as a man can reach nor by a dark spot.
    flat = np.full((60, 60, 3), 0.5)
    flat[20:24, 20:24] = 0.1
    none = np.zeros((0, 2), int), np.zeros(0)
    for tall_ in (0.0, 2.5):
        assert growth.floor(flat, np.full((60, 60), tall_), np.ones((60, 60), bool), 2, 3.0, *none)[..., 3].max() == 0, ("a crown without a tree", tall_)
    one = growth.floor(flat, np.full((60, 60), 2.5), np.ones((60, 60), bool), 2, 3.0, np.array([[30, 30]]), np.array([6.0]))[..., 3]
    assert one[30, 30] > 0.95 and one[5, 5] == 0 and (one > 0.5).mean() < 0.05, ("scrub counts as the crown of the one tree in it", (one > 0.5).mean())
    # Each cell has the colour of the point that was surveyed, and not of a metre beside it.
    ramp = np.repeat(np.clip(128 + 3 * v, 0, 255)[None], len(v), 0)
    Image.fromarray(np.rint(np.dstack([ramp, ramp.T, ramp, np.full(ramp.shape, 255)])).astype("u1")).save(at / "ramp.png")
    got = growth.growth({**plan, "colour": str(at / "ramp.png"), "trees": []})[4][200, 200] * 255
    assert np.abs(got[:2] - 128).max() < 1.5 and got[3] == 0, ("the photograph lies beside the survey", got)
    assert len(lone) > 20 and np.median(lone) == 0 and np.mean(lone) < 0.05, ("open ground counts as hidden", len(lone), np.mean(lone))
    assert json.loads((at / "growth.json").read_text())["floor"] == "floor.webp" and Image.open(at / "floor.webp").size == low.shape[::-1], "the ground below trees is not beside the plants"

    # Hills beyond, of which the middle is drawn already.
    coast.grid("wide.npz", 60, 2400)
    w = np.arange(-2400, 2400, 20) + 10.0
    x, z = np.meshgrid(w, w)
    Image.fromarray(np.rint(np.clip(np.dstack([90 + 20 * np.sin(x / 200), 100 + 0 * x, 70 + 0 * x]), 0, 255)).astype("u1")).save(at / "wide.png")
    plan = {"heights": str(at / "wide.npz"), "photo": str(at / "wide.png"), "area": {"at": [-2400, -2400]}, "step": 20, "near": {"frame": [-480, -480, 960, 960], "picture": str(at / "ground.webp"), "area": [-480, -480, 960, 960]}}
    sheet, data, picture = far.far(plan)
    n = sheet["rows"]
    y, own = heights.unpack(sheet, data)
    assert own.sum() == 14 * 14 and own[33:47, 33:47].all(), ("the opening is not where the nearer ground lies", own.sum())
    k = np.arange(n) * 60 - 2400
    gx, gz = np.meshgrid(k, k)
    out = (np.maximum(np.abs(gx), np.abs(gz)) >= 480) & (coast.height(gx, gz) > 2)
    assert np.abs(y[out] - coast.height(gx, gz)[out]).max() < 0.02, "hills are not as high as measured"
    land_ = picture[..., :3][(coast.height(x, z) > 20) & (np.maximum(np.abs(x), np.abs(z)) < 480)]
    near(linear(land_ / 255).mean() / bare[dry].mean(), 1, 0.35, "near and far differ in brightness")
    (at / "far.bin").write_bytes(data)
    (at / "far.json").write_text(json.dumps({"file": "far.bin", **sheet}))
    # Where the sea breaks: one line down the coast, open to a swell that comes straight in and half open to one from the side. The gorge's floor is dry.
    way = [coast.flip, 0.0]
    (at / "shore_plan.json").write_text(json.dumps({"town": str(at / "town"), "level": 0.0, "way": way}))
    shore.main(at / "shore_plan.json", at / "shore.json")
    line = np.array(json.loads((at / "shore.json").read_text())["shore"])
    near(line[:, 2].sum(), made["cell"] * (made["rows"] - 1) + 16, 10, "the shore is longer or shorter than it is")
    near(np.median(line[:, 0]) * coast.flip, -218, 8, "the shore is elsewhere")
    assert line[:, 3].min() > 0.95, "nothing lies before this shore"
    (at / "known.json").write_text(json.dumps({"deck": DECK, "road": [[float(coast.road(z)), z] for z in range(-240, 241, 20)], "gorge": coast.gorge, "sea": [-coast.flip * 300.0, 200.0], "trees": len(trees), "broad": float(trees[:, 3].sum()), "scrub": int((low > 0).sum())}))
    return len(trees)


def undergrowth():
    """A wood over a ridge from west to east, with a clearing and a road through it."""
    for step in (1.0, 2.0):
        n = 201
        x, z = np.meshgrid(np.arange(n) * step, np.arange(n) * step)
        wood = (x < 150 * step) & (np.abs(x - 60 * step) >= 5)
        lean = np.where(z < 100 * step, -0.35, 0.35)
        up = np.dstack([np.zeros_like(x), np.sqrt(1 - lean ** 2), lean])
        for share in (0.2, 0.6):
            got = growth.below_trees(wood, up, step, {"share": share})
            assert got.shape == (n // 2, n // 2) and (got == growth.below_trees(wood, up, step, {"share": share})).all(), "other drifts every time"
            i = np.arange(n // 2) * 2
            among = (i < 146) & (np.abs(i * step - 60 * step) > 5 + 2 * step)
            near((got[:, among] / 255).mean(), share, 0.08, "ferns on another share of the wood than asked")
            assert got[:, (np.abs(i * step - 60 * step) < 4) | (i > 154)].max() == 0, "ferns on the road or in the open"
            north, south = got[:45, among].mean(), got[55:, among].mean()
            assert north > 1.5 * south, ("as many on the sunny side", north, south)
            other = growth.below_trees(wood, up, step, {"share": share, "south": True})
            assert other[55:, among].mean() > 1.5 * other[:45, among].mean(), "south of the equator the shade lies on the other side"
    assert growth.below_trees(np.zeros((40, 40), bool), np.ones((40, 40, 3)), 2.0, {}).max() == 0, "ferns without a tree"


def bays():
    """A round island and a pond on a shore that a swell reaches from one side."""
    v = np.arange(-600, 601, 4.0)
    x, z = np.meshgrid(v, v)
    high = np.where((x > 200) | (np.hypot(x + 200, z) < 100), 5.0, -5.0)
    high[np.hypot(x - 400, z) < 60] = -1
    line = np.array(shore.shore(high, (-600, -600), 4.0, {"level": 0.0, "way": [1, 0]}))
    island, coast = np.hypot(line[:, 0] + 200, line[:, 1]) < 130, np.abs(line[:, 0] - 200) < 15
    assert (island | coast).all(), "a pond breaks like the sea"
    near(line[island, 2].sum(), 2 * np.pi * 100, 20, "an island has another shore than it has")
    behind, before = line[island & (line[:, 0] > -140), 3], line[island & (line[:, 0] < -260), 3]
    lee, free = line[coast & (np.abs(line[:, 1]) < 40), 3], line[coast & (np.abs(line[:, 1]) > 450), 3]
    assert before.min() > 0.8 and behind.max() < 0.2 and lee.max() < 0.85 * free.min(), ("a lee is no lee", before.min(), behind.max(), lee.max(), free.min())
    near(line[coast, 2].sum(), 1200, 20, "a straight shore has another length than it has")
    near(np.median(line[coast, 0]), 202, 1, "a straight shore lies elsewhere")
    # A square goes on at either end. Whatever the size of the map: a pond near its edge stays a pond, and a shore at a slant is as long as it is.
    for size in range(20, 28):
        pond = np.full((size, size), 5.0)
        pond[14:19, 14:19] = -1
        assert shore.shore(pond, (0, 0), 4.0, {"level": 0.0, "way": [1, 0]}) == [], "a pond became the sea"
    assert len(shore.shore(np.tile([-1.0] * 10 + [1.0] * 10, (7, 1)), (0, 0), 2.0, {"level": 0.0, "way": [1, 0]})) > 0, "a narrow map has no shore"
    slant = np.array(shore.shore(np.where(x + 2 * z > 100, 5.0, -5.0), (-600, -600), 4.0, {"level": 0.0, "way": [1, 0]}))
    near(slant[:, 2].sum(), 1200 * math.hypot(1, 0.5), 20, "a slanting shore is longer or shorter than it is")


def small(folder):
    """A roundabout, and a road that somebody drew the other way."""
    folder.mkdir(parents=True, exist_ok=True)
    plane = Plane(10.0, 20.0)
    ring = [(30 * math.cos(t), 30 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
    spots = ring + [(30.0 + 12 * k, 1.5 * (k > 0)) for k in range(1, 12)] + [(-150.0, 90.2), (0.0, 90.2), (150.0, 90.2)]
    def drawn(turned):
        lists = [[*range(1, 13), 1], [1, *range(13, 24)], [24, 25, 26][::-1 if turned else 1]]
        nodes = "".join(f'<node id="{i + 1}" lat="{plane.lat - z / plane.north:.10f}" lon="{plane.lon + x / plane.east:.10f}"/>' for i, (x, z) in enumerate(spots))
        (folder / "map.osm").write_text('<osm version="0.6">' + nodes + "".join(f'<way id="{i + 1}">' + "".join(f'<nd ref="{n}"/>' for n in l) + '<tag k="highway" v="primary"/></way>' for i, l in enumerate(lists)) + "</osm>")
    (folder / "map.json").write_text(json.dumps({"box": [plane.lat - 200 / plane.north, plane.lon - 200 / plane.east, plane.lat + 200 / plane.north, plane.lon + 200 / plane.east]}))
    masks = []
    for turned in (False, True):
        drawn(turned)
        masks.append(ways.under(folder, (201, 201), (-200, -200), 2, lambda tags: 6))
    assert (masks[0] == masks[1]).all(), "a road is wider on one side when it is drawn the other way"
    assert (np.nonzero(masks[0][:, 30])[0] * 2 - 200).tolist() == [86, 88, 90, 92, 94, 96], np.nonzero(masks[0][:, 30])[0] * 2 - 200
    v = np.arange(-250, 250) + 0.5
    x, z = np.meshgrid(v, v)
    near_ring = np.abs(np.hypot(x, z) - 30) < 3.5
    Image.fromarray(np.where((near_ring | ((np.abs(z - 4) < 3.5) & (x > 30)))[..., None], 90, 160).repeat(3, -1).astype("u1")).save(folder / "photo.png")
    _, found, _, _ = straighten.straighten({"map": str(folder), "photo": str(folder / "photo.png"), "area": {"at": [-250, -250]}, "step": 1, "roads": {"primary": 7}})
    assert "way/1" not in found["lines"] and "way/2" in found["lines"] and "node/1" not in found["move"], "a roundabout does not keep its shape"
    a = plane.metres(*found["lines"]["way/2"][0])
    # One that runs into the ring along it, and a road that somebody wants to stay where it crosses another.
    kept = '<way id="4"><nd ref="101"/><nd ref="25"/><nd ref="102"/><tag k="highway" v="primary"/></way>'
    more = "".join(f'<node id="{i}" lat="{plane.lat - z / plane.north:.10f}" lon="{plane.lon + x / plane.east:.10f}"/>' for i, x, z in ((101, 0.0, 60.0), (102, 0.0, 130.0), (103, 30.0, -80.0), (104, 30.0, -150.0)))
    text = (folder / "map.osm").read_text()
    (folder / "map.osm").write_text(text.replace("<way", more + "<way", 1).replace("</osm>", kept + '<way id="5"><nd ref="104"/><nd ref="103"/><nd ref="1"/><tag k="highway" v="primary"/></way></osm>'))
    plan = {"map": str(folder), "photo": str(folder / "photo.png"), "area": {"at": [-250, -250]}, "step": 1, "roads": {"primary": 7}, "leave": ["way/4"]}
    town, again, _, _ = straighten.straighten(plan)
    assert not {"way/1", "way/4"} & set(again["lines"]) and "way/5" in again["lines"], sorted(again["lines"])
    for w, line in again["lines"].items():
        there = [plane.metres(*p) for p in line]
        assert LineString(there).length > 0.9 * LineString(town.line(w)).length, ("a road fell in on itself", w)
    after = Map(folder / "map.osm", again)
    after.place(json.loads((folder / "map.json").read_text())["box"])
    assert math.dist(after.at["25"], (0.0, 90.2)) < 0.02 and math.dist(after.at["1"], ring[0]) < 0.02, ("what stays was moved", after.at["25"])
    # Houses that somebody has put right already, and that then stand in the road: two with one wall, one drawn anew, and a fence at a corner of theirs.
    boxes = {"way/6": (100, -3), "way/7": (110, -3), "way/8": (60, 40), "way/9": (90, -3)}
    corner = lambda x, z: f'<node id="{int(1000 + x * 100 + z)}" lat="{plane.lat - z / plane.north:.10f}" lon="{plane.lon + x / plane.east:.10f}"/>'
    around = lambda x, z, w=10, d=8: [(x, z), (x + w, z), (x + w, z + d), (x, z + d)]
    refs = lambda points: "".join(f'<nd ref="{int(1000 + x * 100 + z)}"/>' for x, z in points)
    nodes = "".join(corner(*p) for p in {p for b in boxes.values() for p in around(*b)} | {(120, -30)})
    houses = "".join(f'<way id="{w[4:]}">{refs([*around(*b), b])}<tag k="building" v="yes"/></way>' for w, b in boxes.items())
    (folder / "map.osm").write_text((folder / "map.osm").read_text().replace("<way", nodes + "<way", 1).replace("</osm>", houses + f'<way id="10">{refs([(120, -3), (120, -30)])}<tag k="barrier" v="fence"/></way></osm>'))
    lonlat = lambda x, z: [plane.lon + x / plane.east, plane.lat - z / plane.north]
    box_ = json.loads((folder / "map.json").read_text())["box"]
    plan |= {"changes": {"shift": {"way/6": [0, 6], "way/7": [0, 6]}, "outlines": {"way/8": [lonlat(*p) for p in around(60, 2)]}}, "houses": {"clear": 1.0, "most": 8}}
    def stands(changes):
        one = Map(folder / "map.osm", changes)
        one.place(box_)
        return one, {w: one.area(w) for w in boxes}
    asked, first = stands(plan["changes"])
    assert first["way/9"].bounds == (90, -3, 100, 5) or np.allclose(first["way/9"].bounds, (90, -3, 100, 5), atol=0.01), "a house that shares a corner is pulled along"
    assert abs(asked.at[asked.ways["way/10"][0]][1] + 3) < 0.01, "so is a fence"
    assert np.allclose(first["way/6"].bounds, (100, 3, 110, 11), atol=0.01) and np.allclose(first["way/7"].bounds, (110, 3, 120, 11), atol=0.01), ("two houses with one wall go twice as far", first)
    _, clear, _, _ = straighten.straighten(plan)
    after, then = stands(clear)
    road = LineString(after.line("way/2")).buffer(3.5, cap_style="flat")
    assert {"way/6", "way/7", "way/8"} <= set(clear["aside"]) and clear["shift"] == plan["changes"]["shift"], clear.get("aside")
    for w in ("way/6", "way/7", "way/8"):
        by = np.array(then[w].centroid.coords[0]) - first[w].centroid.coords[0]
        assert then[w].distance(road) > 0.9 and np.allclose(by, clear["aside"][w], atol=0.02) and np.hypot(*by) < 7 and abs(then[w].area - first[w].area) < 0.05, ("a house does not stand where it was put", w, by, clear["aside"])
    assert then["way/6"].distance(then["way/7"]) < 0.01 and then["way/6"].intersection(then["way/7"]).area < 0.1, "two houses with one wall come apart"
    # The road under a corner of theirs goes its own way, a map that lacks a corner still lacks it, and corners in an older file have gone out of the road by themselves already.
    end = str(int(1000 + 120 * 100 - 3))
    text = (folder / "map.osm").read_text()
    (folder / "map.osm").write_text(text.replace("</osm>", f'<way id="11"><nd ref="{end}"/><nd ref="13001"/><tag k="highway" v="service"/></way><way id="12">{refs(around(60, 40)[:3])}<nd ref="13001"/>{refs([(60, 40)])}<tag k="building" v="yes"/></way></osm>'))
    pulled, there = stands({"shift": {"way/7": [0, 6], "way/12": [1, 0]}, "move": {"node/" + end: lonlat(120, -1)}})
    assert abs(there["way/7"].area - 80) < 0.01 and np.allclose(there["way/7"].bounds, (110, 3, 120, 11), atol=0.01), ("a road pulls a house out of shape", there["way/7"].bounds)
    assert abs(pulled.at[end][1] + 1) < 0.01 and len(pulled.line("way/11")) == 1 and "way/11" in pulled.broken and pulled.area("way/12") is None, "a corner that nobody knows was made up"
    try: Map(folder / "map.osm", {"shift": {"way/2": [1, 0]}})
    except SystemExit as no: assert "way/2 is a road" in str(no)
    else: raise AssertionError("a road is shifted off its joints")
    (folder / "map.osm").write_text(text)
    # Once more, from what came out: nothing is left to do, and nothing goes any further.
    _, twice, _, _ = straighten.straighten({**plan, "changes": clear})
    assert twice["aside"] == clear["aside"], (twice["aside"], clear["aside"])
    assert math.dist(a, ring[0]) < 0.05 and abs(plane.metres(*found["lines"]["way/2"][-2])[1] - 4) < 1.5, "what meets the roundabout does not come to it"


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    small(folder / "small")
    walls(folder / "walls")
    for turn, cell in ((35, 2.0), (128, 4.0), (0, 2.0), (57, 2.0)): aslant(folder / f"aslant{turn}", turn, cell)
    # One whose layer the map forgot.
    aslant(folder / "aslant_bare", 35, 2.0, "")
    # And one more, with a road or a path below, that has always gone on.
    for kind in ("secondary", "footway", "path", "secondary split", "secondary again", "service"): aslant(folder / f"aslant_{kind}", 35, 2.0, "", kind)
    # On the map as high as it is. The whole bridge went, and the highway with it.
    aslant(folder / "aslant_track", 125, 2.0, below="track")
    # One that forks right below the deck, and two that lead one way only into what is cut.
    for how in ("fork", "loop", "oneway", "oneway-private", "oneway-cycle", "oneway-street"):
        for layer in ("", '<tag k="layer" v="1"/>') if how != "oneway-cycle" else ("",): aslant(folder / f"aslant_{how}{len(layer)}", 35, 2.0, layer, f"service {how}")
    torn(folder / "torn")
    facing()
    roofed()
    bays()
    undergrowth()
    trees = [judge(Coast(folder / "coast_right", 41.0, -7.0, 1, "right", 60)), judge(Coast(folder / "coast_left", -38.5, 145.0, -1, "left", 90))]
    print(f"PASS two invented coasts with roads, bridges and {sum(trees)} trees")
