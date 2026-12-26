"""What tools/finish makes of the two invented quarters of tests/streets.py, one level, one turned on a slope: python3 tests/finish.py WORK"""
import json
import math
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tools/play"))
import cv2
import bar
from tools.finish import dress, views
from tools.finish.land import CODE, FINISH, Land

work = Path(sys.argv[1])


def refused(what, *words, **more):
    try: dress.dress(*words, **more)
    except SystemExit as error: assert what in str(error), error
    else: raise AssertionError("Not refused: " + what)


for town, name in (("town_left", "tropical_city"), ("town_high", "temperate_brick"), ("town_right", "dry_coast")):
    out = work / f"finish_{town}"
    report, d = dress.dress(work / town, out, name)
    L = d.land
    report_at = json.loads((out / "finish.json").read_text())
    litter = np.frombuffer((out / "plants.bin").read_bytes(), "<f4").reshape(-1, 5)[report_at["litter_at"][0]:]
    assert len(litter) == report_at["litter_at"][1] > 50 and not np.isin(L.at(litter[:, 0], litter[:, 2]), [CODE["house"], CODE["water"]]).any()
    # Nothing stands in a house or on the road, and everything stands on the ground that is drawn.
    for kind, rows in d.things.items():
        if kind == "wires": continue
        # What hangs on a wall has its own size and colour, and a spot on that wall.
        if kind in ("downpipe", "spout", "gutter", "meters", "step", "creeper", "climber", "spill"):
            for x, y, z, _, _, wide, high, _, *_ in rows:
                assert float(L.off(L.off_house, x, z)) < (0.8 if kind == "spill" else 0.4) and 0 < high < 60 and wide < 90 and y > float(L.base(x, z)) - 0.4, (town, kind, x, y, z, float(L.off(L.off_house, x, z)), wide, high)
            continue
        # A way in stands with its back at a wall.
        if kind == "porch":
            assert all(float(L.off(L.off_house, r[0], r[2])) < 0.4 for r in rows)
            continue
        for x, y, z, _, size, *_ in rows:
            here = FINISH[int(L.at(x, z))]
            assert here not in ("house", "water", ""), (town, kind, here)
            assert (here == "road") == (kind in ("drain", "manhole")), (town, kind, here)
            assert abs(y - float(L.height(x, z))) < 0.02, (town, kind, y)
    # In a large town the squares are a metre wide, and what stands beside a kerb still stands as high as the ground there.
    coarse, dice = type(L)(work / town, 1.0), np.random.default_rng(3)
    x, z = dice.uniform(L.box[0], L.box[2], 4000), dice.uniform(L.box[1], L.box[3], 4000)
    i, j, _ = L.index(x, z)
    alike = np.array([min(a, b) > 1 and (lambda s: s.size == 25 and s.min() == s.max())(L.raised[b - 2:b + 3, a - 2:a + 3]) for a, b in zip(i, j)]) & np.isin(L.what[j, i], [CODE["pavement"], CODE["path"], CODE["ground"], CODE["road"]])
    wrong = sum(abs(float(coarse.height(a, b)) - float(L.base(a, b)) - L.raised[d, c] * L.plan["kerb"]) > 0.02 for a, b, c, d in zip(x[alike], z[alike], i[alike], j[alike]))
    assert alike.sum() > 500 and wrong == 0, (town, "spots at another height than the ground", wrong, int(alike.sum()))
    trees = np.frombuffer((out / "plants.bin").read_bytes(), "<f4").reshape(-1, 5)[:report_at["litter_at"][0]]
    assert len(trees) and set(L.at(trees[:, 0], trees[:, 2])) <= {CODE[k] for k in ("pavement", "path", "ground", "grass", "wood", "sand", "kerb")}, town
    for x, _, z, _, reach in d.trunks: assert float(L.off(L.off_house, x, z)) > reach - 0.15, "A crown grows into a house"
    assert report["things"]["lamp"] and report["things"]["litter"] and report["things"]["drain"], report
    # No body on a roof hangs over the street, and somewhere a corner house looks round its corner.
    index = json.loads((out / "fronts/index.json").read_text())
    records = np.frombuffer((out / "fronts/records.bin").read_bytes(), "<f4").reshape(-1, index["fields"])
    for section in index["sections"]:
        for r in records[section["blocks"][0]:sum(section["blocks"])]:
            u, v = (g.ravel() for g in np.meshgrid(np.linspace(0.1, 0.9, 5), np.linspace(0.1, 0.9, 5)))
            x, z = r[3] + r[0] * u * r[16] + r[2] * v * r[18], r[11] + r[8] * u * r[16] + r[10] * v * r[18]
            assert (L.off(L.off_house, x, z) < 0.6).mean() > 0.7, (town, index["kinds"][int(r[12])], r.tolist())
    hips = sum(index["kinds"][int(r[12])].startswith("hip") for s in index["sections"] for r in records[s["blocks"][0]:sum(s["blocks"])])
    assert name != "dry_coast" or hips >= 0.8 * sum(report["houses"]["styles"].get(k, 0) for k in ("house", "palazzo")), ("Roofs went missing", hips, report["houses"]["styles"])
    # Whoever sits does so on something, off the road, clear of walls, and with a group round him.
    company = json.loads((out / "company.json").read_text())
    assert len(company["groups"]) == sum(report["company"].values()) and (company["people"] or name != "tropical_city"), report["company"]
    seats = np.array([r[:3:2] for k in ("stool", "chair") for r in d.things.get(k, [])]).reshape(-1, 2)
    for clip, x, y, z, turn in company["people"]:
        assert L.at(x, z) in [CODE[k] for k in ("pavement", "path", "kerb", "ground")] and L.off(L.off_house, x, z) > 0.12, (town, clip)
        assert min(math.hypot(g[0] - x, g[2] - z) for g in company["groups"]) < 2.6
        if clip.startswith(("low", "sit")):
            assert np.hypot(*(seats - [x, z]).T).min() < 0.3, (town, clip, "sits on air")
            tables = np.array([r[:3:2] for k in ("table", "low_table", "coffee_table") for r in d.things.get(k, [])]).reshape(-1, 2) - [x, z]
            to = tables[np.hypot(*tables.T).argmin()]
            assert to @ [-math.sin(turn), -math.cos(turn)] > 0.2 * np.hypot(*to), (town, clip, "looks away from the table")
    # Where the pavement is too narrow for a row, a scooter stands lengthwise by the wall, on the pavement with both wheels. These quarters have wide ones only, so here six metres count as narrow.
    if name == "tropical_city":
        bare, slim = (dress.dress(work / town, work / f"finish_{k}", name, over={"things": {"scooter": None, "lane": row}})[1].things for k, row in (("no_lane", None), ("lane", {"walk": [0.85, 6.2], "scooter": 0.6, "tub": 0.4})))
        assert "scooter" not in bare and len(slim["scooter"]) >= 3 and len(slim["tub"]) > len(bare.get("tub", [])), {k: len(v) for k, v in slim.items()}
        for x, _, z, turn, _ in slim["scooter"]:
            for u in (-0.65, 0.65): assert L.at(x + math.sin(turn) * u, z + math.cos(turn) * u) != CODE["road"] and L.off(L.off_house, x + math.sin(turn) * u, z + math.cos(turn) * u) < 0.8, (x, z, "not along the wall")
        assert all(L.off(L.off_house, r[0], r[2]) > 0 for kind in ("scooter", "tub") for r in slim[kind]), "one stands in a house"
        assert not d.things.get("tub") or all(L.at(r[0], r[2]) != CODE["road"] for r in d.things["tub"])
    # Whoever drinks coffee outside does so before a shop that sells it, and no pipe or meter hangs across a window.
    wants = {k: v["trades"] for k, v in d.how["things"]["company"]["kinds"].items() if "trades" in v}
    for kind in ("table", "low_table"):
        for x, _, z, *_ in d.things.get(kind, []):
            near = [c[5] for c in d.cells if c[5] is not None and np.hypot(*((c[0] + c[1]) / 2 - [x, z])) < 5]
            assert any(t in {"cafe", "bakery"} for t in near), (town, kind, near)
    for kind in ("downpipe", "meters"):
        for x, _, z, *_ in d.things.get(kind, []):
            for p, q, left, right, *_ in d.cells:
                way = (q - p) / np.hypot(*(q - p))
                s = (np.array([x, z]) - p) @ way
                assert not (abs((np.array([x, z]) - p) @ [-way[1], way[0]]) < 0.3 and left + 0.03 < s < np.hypot(*(q - p)) - right - 0.03), (town, kind, x, z)
    # Cracks lie on the road and nowhere else, are as wide as a finger or a hand, and none is a single point.
    cracks = np.frombuffer((out / "seams.bin").read_bytes(), "<f4").reshape(-1, 5)
    assert len(cracks) > 40 and (L.at(cracks[:, 0], cracks[:, 2]) == CODE["road"]).all() and cracks[:, 3].min() > 0.005 and cracks[:, 3].max() < 0.12, (town, len(cracks))
    assert abs(cracks[:, 1] - L.base(cracks[:, 0], cracks[:, 2])).max() < 0.001 and report["cracks"] == (cracks[:, 4] > 1.5).sum() > 3
    # Whoever walks has a way that is no house, and it leads on at its ends.
    paths = json.loads((out / "paths.json").read_text())["lines"]
    ends = {}
    for p in paths:
        q = np.array(p["points"]).reshape(-1, 2)
        assert not (L.at(q[:, 0], q[:, 1]) == CODE["house"]).any(), "A footway leads into a house"
        for e in (tuple(q[0]), tuple(q[-1])): ends[e] = ends.get(e, 0) + 1
    assert len(paths) > 6 and sum(v > 1 for v in ends.values()) > len(ends) * 0.4, (town, len(paths), "Footways that lead nowhere")
    # The sky: open in the middle of the road, less beside a wall, and the house over the street by its own height.
    n, frame = d_sky = json.loads((out / "finish.json").read_text())["sky_map"].values()
    sky = np.frombuffer(zlib.decompress((out / "sky.bin").read_bytes()), "<f2").reshape(n, n, 4)
    def at(x, z): return sky[int((z - frame[1]) * frame[2] * n + n / 2), int((x - frame[0]) * frame[2] * n + n / 2)]
    free = [(i, j) for j, i in np.argwhere(L.road)[::7] if L.off_house[j, i] > 9]
    tight = [(i, j) for j, i in np.argwhere(~L.house & (L.off_house < 1.2))[::5]]
    mean = lambda some: float(np.mean([at(L.box[0] + (i + 0.5) * L.cell, L.box[1] + (j + 0.5) * L.cell)[0] for i, j in some]))
    # Walls and trees one after the other: between rows of trees the road sees less than a bare yard beside a wall.
    leafy, trunks, d.trunks = sky, d.trunks, []
    kept = (out / "sky.bin").read_bytes()
    d.sky()
    sky = np.frombuffer(zlib.decompress((out / "sky.bin").read_bytes()), "<f2").reshape(n, n, 4)
    assert min(len(free), len(tight)) > 100 and 1.0 >= mean(free) > 0.6 and mean(tight) < mean(free) - 0.1, (town, mean(free), mean(tight), "Walls take no sky")
    assert (leafy[..., 0] <= sky[..., 0] + 1e-3).all() and leafy[..., 0].mean() < sky[..., 0].mean() - 0.01, (town, "Trees take no sky")
    (out / "sky.bin").write_bytes(kept)
    sky, d.trunks = leafy, trunks
    house = max(L.houses, key=lambda h: h["height"])
    i, j, _ = L.index(*house["middle"])
    if L.house[j, i]: assert abs(at(*house["middle"])[2] + at(*house["middle"])[3] - house["top"]) < 0.6, "The sky map does not know how high a house is"
    # Every view stands on a street and looks at something.
    for row in views.rows(views.choose(L)):
        assert not L.house[tuple(np.array(L.index(row["at"][0], row["at"][2])[:2])[::-1])], row
    print("PASS a finish for", town, report["pack"])

# The same words, the same bytes.
again = work / "finish_again"
# Python walks through a set in another order each time it starts, so two starts of its own tell more than twice in one.
ends = []
for seed in ("1", "2"):
    made = again if seed == "2" else work / "finish_seed"
    ends.append((made, subprocess.Popen([sys.executable, "-m", "tools.finish.dress", work / "town_left", made, "tropical_city"], cwd=HERE, env={**os.environ, "PYTHONHASHSEED": seed}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)))
for made, run in ends:
    said = run.communicate()[0].decode()
    assert run.returncode == 0, said
    for one in sorted((work / "finish_town_left").rglob("*")):
        if one.is_file(): assert one.read_bytes() == (made / one.relative_to(work / "finish_town_left")).read_bytes(), one.name
# A place's own value lies over the pack, beside what it does not touch, and the kinds of a list are one choice.
_, d = dress.dress(work / "town_left", again, "tropical_city", {"from": "photograph 3", "ground": {"rows": {"road": {"low": [0.1, 0.1, 0.1]}}}, "plants": {"street": {"kinds": {"avenue": 1}, "size": [3, 3]}, "yard": {"kinds": {"avenue": 1}}}})
said = json.loads((again / "finish.json").read_text())
assert said["how"]["ground"]["rows"]["road"]["low"] == [0.1] * 3 and said["how"]["ground"]["rows"]["road"]["street"] and said["how"]["plants"]["street"]["kinds"] == {"avenue": 1}
# Trees that are asked for three times as large still grow into nobody's rooms.
assert d.trunks and all(float(d.land.off(d.land.off_house, x, z)) > reach - 0.15 for x, _, z, _, reach in d.trunks), "A crown grows into a house"
assert said["over"]["from"] == "photograph 3" and "stand-in" in said["stand_in"]
# A row of shops that is one house on the map: one group before all of it, or one before each shop that has the trade. Parasols come along, and nobody stands in anybody's way.
rows = {}
for each in ("front", "shop"):
    report, d = dress.dress(work / "town_left", work / "row", "tropical_city", {
        "things": {"scooter": {"share": 0.0}, "company": {"share": 1.0, "each": each, "wall": [0.3, 0.6, 0.9], "quiet": 0.0,
                   "kinds": {**{k: {"share": 0.0} for k in ("greengrocer", "talk", "noodles", "coffee", "bread")}, "cafe": {"share": 1.0, "things": [["table", 0.0, 0.95], ["chair", 0.0, 0.3, 180], ["sunshade", 0.1, 0.95]], "people": [["sit_eat", 0.0, 0.3, 0]]}}}},
        "walls": {"signs": [{"say": "CAFE", "trade": "cafe"}]}})
    fronts = [(np.array(f[:2]), np.array(f[2:4])) for h in d.land.houses for f in h["fronts"]]
    shops = [len(d.shops(a, b)) for a, b in fronts]
    rows[each] = [sum(np.hypot(*(a + (b - a) * np.clip((g[:1] + g[2:3] - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) - (g[:1] + g[2:3]))) < 2.6 for g in d.groups) for a, b in fronts]
    assert len(d.things.get("sunshade", [])) == report["company"].get("cafe", 0) > 0, report["company"]
    g = np.array(d.groups)[:, [0, 2]]
    assert min(np.hypot(*(p - q)) for i, p in enumerate(g) for q in g[:i]) > 1.0, "Two groups in one place"
    for a, b in fronts:
        for p, q in d.shops(a, b): assert (q - p) @ (b - a) > 0 and abs((p - a)[0] * (b - a)[1] - (p - a)[1] * (b - a)[0]) / np.hypot(*(b - a)) < 0.51, "A shop off its wall"
assert max(shops) > 2 and sum(rows["shop"]) > sum(rows["front"]) and max(rows["front"]) <= 2, (max(shops), sum(rows["front"]), sum(rows["shop"]))
print("PASS groups before each shop:", sum(rows["shop"]), "in place of", sum(rows["front"]))

# A place that knows its streets: trees by name and by kind, a row down the middle, flowers along a kerb, ground by area, and what people add to one style of house.
class Known(dress.Dress):
    def mended(self):
        # The fixtures have no street with two carriageways, so another road runs five metres behind each kerb of this one.
        L = self.land
        self.was = L.what.copy()
        L.what[(L.off_road > 5.0) & (L.off_road < 8.0)] = CODE["road"]
        return 0
    def scooters(self): pass
    def cars(self):
        self.land.what[:] = self.was
        super().cars()
        self.mended()
    def company(self): self.guests, self.groups = [], []; return {}
    def litter(self): self.land.what[:] = self.was
plain, dress.Dress = dress.Dress, Known
try:
    report, d = dress.dress(work / "town_left", work / "known", "tropical_city", {
        "ground": {"areas": [{"row": "sand", "ring": [[-60, -60], [60, -60], [60, 60], [-60, 60]]}, {"row": "split", "ring": [[-20, -20], [20, -20], [20, 20], [-20, 20]]}], "split": {"paved": "yard", "lawn": "grass", "edge": "kerb", "metres": [2.0, 3.0]}},
        "plants": {"street": {"kinds": {"street": 1}, "share": 0.0, "named": {"Long Road": {"tree": ["tiered"], "median": "avenue", "rows": 2, "apart": 1.2, "every": 7.0, "share": 0.0}}, "by_kind": {"residential": {"tree": "tiered", "share": 1.0, "every": 6.0}}},
                   "yard": {"kinds": {"shrub": 1}, "share": 0.0}, "tubs": {"share": 0.0}, "beds": [{"street": "Long Road", "rows": [{"off": 0.6, "plants": ["shrub"], "every": 0.5}]}]},
        "things": {"car": {"off": [2.6], "share": 1.0, "least": 7.0}},
        "walls": {"dress": {"tube": {"washing": 1.0, "plants": 0.7}}, "sign_share": {"tube": 0.2}}})
finally: dress.Dress = plain
land = cv2.imdecode(np.fromfile(work / "known/land.bin", np.uint8), cv2.IMREAD_COLOR)[:, :, 2]
assert (land == dress.SPLIT).any() and (land == d.rows.index("sand")).any()
# What lies where has a map of its own, and shaders and scripts count as the tools do.
lies = cv2.imdecode(np.fromfile(work / "known/lies.bin", np.uint8), cv2.IMREAD_COLOR)[:, :, 2]
step = round(1 / d.land.cell)
assert (lies == d.land.what[step // 2::step, step // 2::step]).all() and len(np.unique(lies)) > 4, np.unique(lies)
# The school of one of them: its edge is shut but for the gates, its walks lead out of them and onto a footway, and nobody parks or sells inside.
report, there = dress.dress(work / "town_high", again, "temperate_brick")
book = json.loads((again / "grounds.json").read_text())
said, = report["grounds"]
assert said["name"] == "Invented School" and said["houses"] == 3 and said["gates"] >= 1 and said["edge_metres"] > 150 and said["trees"] > 4 and said["benches"] and not (work / "finish_town_left/grounds.json").exists(), said
assert [(g["drive"], g["wide"] < 2) for g in book["gates"]] == [(True, False), (False, True)], book["gates"]
assert [g["name"] for g in [*book["gates"], *book["boards"]] if g["name"]] == ["Invented School"], (book["gates"], book["boards"])
# A place with streets and yards planted by itself calls green_grounds() alone, and its school has the trees and shrubs that the engine's own green() gives it.
class Own(dress.Dress):
    def green(self, sheet): self.green_grounds(sheet)


theirs = dress.Dress
dress.Dress = Own
try: alone = dress.dress(work / "town_high", work / "finish_own_green", "temperate_brick")[1]
finally: dress.Dress = theirs
spots = lambda d: {k: [r[:3] + r[4:] for r in rows if there.plots[0].shape.buffer(0.5).contains(Point(r[0], r[2]))] for k, rows in d.plants.items()}
mine = {k: v for k, v in spots(alone).items() if v}
assert sum(map(len, alone.plants.values())) == sum(map(len, mine.values())) >= len(there.plots[0].trees) + len(there.plots[0].beds) > 10, {k: len(v) for k, v in alone.plants.items()}
assert {(round(x, 2), round(z, 2)) for x, z, _ in there.plots[0].trees} <= {(round(r[0], 2), round(r[2], 2)) for rows in mine.values() for r in rows}, "a tree of the school is missing"
# Whoever plants before the town is dressed gets the same plots.
before, = dress.plots(work / "town_high", "temperate_brick")
assert before.said == there.plots[0].said and before.trees == there.plots[0].trees and before.shape.equals(there.plots[0].shape)
walls = [np.array(w[:4]).reshape(2, 2) for w in book["walls"]]
paths = [np.array(p["points"]).reshape(-1, 2) for p in json.loads((again / "paths.json").read_text())["lines"]]
cross = lambda a, b, p, q: np.linalg.det([b - a, p - a]) * np.linalg.det([b - a, q - a]) < 0 and np.linalg.det([q - p, a - p]) * np.linalg.det([q - p, b - p]) < 0
assert not any(cross(a, b, p, q) for c in paths for p, q in zip(c, c[1:]) for a, b in walls), "A footway through a wall"
for g in book["gates"]:
    if g["drive"]: continue
    at, out = np.array(g["at"])[::2], np.array([math.sin(g["turn"]), math.cos(g["turn"])])
    way = next(c for c in paths if any(cross(p, q, at - out[::-1] * [1, -1] * g["wide"] / 2, at + out[::-1] * [1, -1] * g["wide"] / 2) for p, q in zip(c, c[1:])))
    assert sum(min(np.hypot(*(way[0] - c[k])) for k in (0, -1)) < 0.5 for c in paths if c is not way) >= 1, "The walk through a gate ends on no footway"
# Nor does anybody walk along the drive in it: whatever lies in the ground is off the road, but for the few steps over it.
road = lambda p, q: int((there.land.at(*np.linspace(p, q, 9).T) == CODE["road"]).sum())
grounds = there.plots[0].shape
for c in paths:
    run = 0.0
    for p, q in zip(c, c[1:]):
        within = grounds.contains(Point(*p)) and grounds.contains(Point(*q))
        run = run + np.hypot(*(q - p)) if within and road(p, q) == 9 else 0.0
        assert run < 9, ("Somebody walks along a drive", c[0], c[-1])
assert not any(there.shut[tuple(np.array(there.land.index(r[0], r[2])[:2])[::-1])] for k in ("scooter", "stool", "cart") for r in there.things.get(k, []))
print("PASS a school with", said["edge_metres"], "m of edge and", said["gates"], "gates")
for town in ("town_left", "town_high", "town_right"):
    wet = cv2.imdecode(np.fromfile(work / f"finish_{town}/lies.bin", np.uint8), cv2.IMREAD_COLOR)[:, :, 2] == CODE["water"]
    assert abs(int(wet.sum()) - 400) < 45, f"The pond of {town} has {wet.sum()} square metres"
paving = Path(__file__).resolve().parent.parent / "addons/anka_world/paving"
assert json.loads(re.search(r"const LIES := (\[.*?\])", (paving / "paving.gd").read_text())[1]) == FINISH
assert re.findall(r"const int ANKA_(\w+) = (\d+);", (paving / "lies.gdshaderinc").read_text()) == [((n or "nothing").upper(), str(i)) for i, n in enumerate(FINISH)]
assert len(d.plants["avenue"]) > 6 and len(d.plants["tiered"]) > 6 and len(d.plants["shrub"]) > 100 and len(d.plants.get("street", [])) < 3, {k: len(v) for k, v in d.plants.items()}
kinds = d.how["walls"]["kinds"]
# Shops side by side sell different things.
signs, index_ = d.how["walls"].get("signs", []), json.loads((d.out / "fronts/index.json").read_text())
shops = np.fromfile(d.out / "fronts/records.bin", "<f4").reshape(-1, index_["fields"])
shops = shops[np.isin(shops[:, 12], [k for k, n in enumerate(index_["kinds"]) if n.split(" of ")[0] == "shop"])]
at = shops[:, [3, 11]] + shops[:, [0, 8]] * shops[:, 16:17] / 2
trade = np.array([zlib.crc32(signs[min(int(x * 3 % 1 * len(signs) * 0.9999), len(signs) - 1)]["trade"].encode()) for x in shops[:, 19]])
near_ = np.hypot(*(at[:, None] - at[None]).transpose(2, 0, 1)) + np.eye(len(at)) * 99
assert len(at) > 10 and (near_.min(1) < 8).sum() > 4 and ((near_ < 8) & (trade[:, None] == trade[None])).sum() == 0, "two of a trade side by side"
assert d.things.get("car") and all(d.land.at(r[0], r[2]) in (CODE["pavement"], CODE["path"], CODE["ground"]) for r in d.things["car"]), "Cars before houses"
assert kinds["tube balcony of tube"]["washing"] == 1.0 and kinds["shop of tube"]["signs"] == 0.2 and "washing" not in kinds["shop of tube"] and "washing" not in kinds["tube balcony"]
refused("No ground called", work / "town_left", work / "other", "tropical_city", {"ground": {"areas": [{"row": "cheese", "ring": [[0, 0], [1, 0], [1, 1]]}]}})
refused("wants the tree palm", work / "town_left", work / "other", "tropical_city", {"plants": {"street": {"named": {"Long Road": {"tree": "palm"}}}}})
assert [dress.pack("by latitude", a)[0] for a in (10, -35, 52)] == ["tropical_city", "dry_coast", "temperate_brick"]
(work / "mine").mkdir()
(work / "mine/letter.txt").write_text("keep")
assert dress.laid({"a": {"b": 1, "c": 2}}, {"a": {"b": None}}) == {"a": {"c": 2}}
refused("holds something else", work / "town_left", work / "mine")
refused("No finish called", work / "town_left", work / "other", "moon")
# No two neighbours bought the same tin.
walls = dress.varied(dress.pack("tropical_city")[1]["walls"])
assert len({walls["palettes"][k]["wall"][0] for k in walls["palettes"] if k.startswith("white")}) == 3
# A trench is as wide as it was dug, to two centimetres, though the squares are 25 cm.
mend = cv2.imread(str(work / "finish_town_left/mend.bin"), cv2.IMREAD_UNCHANGED)
assert mend.shape[2] == 3 and (mend[:, :, 2] > 128).any() and (mend[:, :, 2] == 0).any()
# Whoever picks a view steps aside from a post that he would look at from half a metre.
L = Land(work / "town_left")
plain_ = views.choose(L)
for kind, (eye, look) in plain_.items():
    way = np.array([look[0] - eye[0], look[2] - eye[2]]) / math.hypot(look[0] - eye[0], look[2] - eye[2])
    post = [[eye[0] + way[0] * 0.8, eye[2] + way[1] * 0.8, 0.12]]
    moved = views.choose(L, post)[kind]
    assert views.hidden(np.array([eye[0], eye[2]]), way, np.array(post)) > 0.1 and views.hidden(np.array([moved[0][0], moved[0][2]]), way, np.array(post)) < 0.05, (kind, eye, moved)
    assert math.hypot(moved[0][0] - eye[0], moved[0][2] - eye[2]) < 6 and L.at(moved[0][0], moved[0][2]) == L.at(eye[0], eye[2])
print("PASS finishes: the same twice, a place's own values, refusals, neighbours, trenches")

# The bar tells a plain street from a grained one, in the pictures and in the words.
rng = np.random.default_rng(1)
flat, grain = np.full((720, 1280, 3), 120, np.uint8), np.clip(120 + rng.normal(0, 14, (720, 1280, 1)) + 14 * np.sin(np.arange(1280) / 9)[None, :, None], 0, 255).astype(np.uint8).repeat(3, 2)
book = json.loads((HERE / "tools/play/bar/bar.json").read_text())
rect = {"tiles": [["road", 5, 0, 0.6, 1, 1], ["wall", 5, 0, 0.1, 1, 0.5]]}
short = [bar.judge(bar.measure(p, *bar.by_hand(rect, (36, 64))), "day", book["least"]) for p in (flat, grain)]
assert len(short[0]) >= 4 and not short[1], short
# What a picture looks at comes out of the plan: straight down is the road, and a house stands where it stands.
L = Land(work / "town_left", 0.5)
L.names, L.top = FINISH, L.tops()
row = views.rows(views.choose(L))[0]
eye, look = np.array(row["at"]), np.array(row["look"])
ahead = (look - eye) / np.linalg.norm(look - eye)
right = np.cross(ahead, [0, 1, 0]); right /= np.linalg.norm(right)
what, far = bar.seen(L, dict(eye_m=eye, forward=ahead, up=np.cross(right, ahead), fov_degrees=62, pixels=[1280, 720]), (36, 64))
assert what[-1, 32] == "road" and far[-1, 32] < 4 and (what == "sky").any() and (what == "wall").any(), what[-1]
print("PASS the bar: a plain colour falls short, grain does not, and it knows what it looks at")
