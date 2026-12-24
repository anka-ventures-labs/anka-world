"""tools/streets/lot.py: a yard on a slope beside a bend, under cars, out of invented survey points, on either side of its line."""
import copy
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from shapely.geometry import Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.streets import lot  # noqa: E402

luck = np.random.default_rng(3)

# Along, out and back again, on a bend, on both sides.
turn = np.linspace(0, 1.2, 60)
bend = [[float(80 * np.sin(a)), float(-80 * (1 - np.cos(a)))] for a in turn]
for side in (1, -1):
    line = lot.Line(bend, side)
    s, d = luck.uniform(2, 90, 300), luck.uniform(3, 30, 300)
    s1, d1 = line.back(*line.world(s, d).T)
    # Between two points of a bend the way out turns with it, and a point lies where its own way out leads.
    assert np.abs(s1 - s).max() < 0.02 and np.abs(d1 - d).max() < 0.02, (np.abs(s1 - s).max(), np.abs(d1 - d).max())
    # Two points that lie far apart are a line as well, and go on past their ends.
    s = np.array([-90.0, 5, 82, 120, 150, 151, 200, 299, 420])
    s1, d1 = lot.Line([[0, 0], [300, 0]], side).back(s, np.full(len(s), -7.0))
    assert np.abs(s1 - s).max() < 1e-3 and np.abs(np.abs(d1) - 7).max() < 1e-3, s1
    # A corner between two long stretches, seen from its outside.
    corner = lot.Line([[0, 0], [20, 0], [20, 20]], side)
    s, d = np.linspace(-9, 49, 401), np.full(401, 30.0 if side > 0 else 6.0)
    s1, d1 = corner.back(*corner.world(s, d).T)
    if side > 0:
        assert np.abs(s1 - s).max() < 1e-3 and np.abs(d1 - d).max() < 1e-3, (np.nanmax(np.abs(s1 - s)), np.isnan(s1).sum())
    north = lot.Line([[0, 0], [0, -10]], side)
    assert np.allclose(north.world(np.array([5.0]), np.array([2.0])), [[-2 * side, -5]])


# A yard that falls away and sags, and what stands on it.
def ground(s, d):
    return -0.2 - 0.01 * d + 0.08 * np.sin(s / 14)


s, d = luck.uniform(0, 60, 30000), luck.uniform(12, 34, 30000)
h = ground(s, d) + luck.normal(0, 0.015, len(s))
parked = (np.abs(d - 18) < 2.4) & (s % 2.7 > 0.5) & (s < 40)
h[parked] += np.where(luck.random(parked.sum()) < 0.9, 1.4, 0)
h[luck.random(len(s)) < 0.002] -= 3
spec = {"along": [0, 60], "out": [12, 34], "step": [4, 2]}
sheet = lot.fit(s, d, h, spec)
sheets = lot.Sheets({"sheets": {"yard": spec, "walk": {"copies": "yard", "by": 0.12, "meets": [{"sheet": "yard", "along": [20, 24], "out": [12, 14], "taper": 1}]}}}, {"yard": sheet})
see = luck.uniform((2, 13), (58, 33), (400, 2)).T
off = np.abs(sheets.at("yard", *see) - ground(*see))
assert off.max() < 0.05 and off.mean() < 0.012, (off.max(), off.mean())
# A dropped kerb: down at the edge, up behind it and beside it, and no step on the way.
rise = lambda s, d: float(sheets.at("walk", s, d) - sheets.at("yard", s, d))
assert abs(rise(22, 12)) < 1e-9 and abs(rise(22, 14) - 0.12) < 0.02 and abs(rise(18, 12) - 0.12) < 1e-9
assert abs(rise(19.5, 12) - 0.06) < 1e-9

# Up to the level of the road, over ten metres.
flush = lot.Sheets({"sheets": {"road": {"level": 0.02}, "yard": {**spec, "meets": [{"sheet": "road", "along": [50, 99], "out": [98, 99], "taper": 10}]}}}, {"yard": sheet})
assert abs(flush.at("yard", 55, 20) - 0.02) < 1e-9 and abs(flush.at("yard", 40, 20) - sheets.at("yard", 40, 20)) < 1e-9 and sheets.at("yard", 45, 20) < flush.at("yard", 45, 20) < 0

plan = {
    "line": bend, "side": 1, "sheets": {"yard": spec, "walk": {"copies": "yard", "by": 0.12}},
    "areas": [
        {"finish": "asphalt", "sheet": "yard", "outline": [[2, 16], [58, 16], [58, 33], [2, 33]]},
        {"finish": "paving", "sheet": "walk", "outline": [[2, 13], [58, 13], [58, 16], [2, 16]], "drive": False},
    ],
    "faces": [{"finish": "kerb", "line": [[58, 13], [2, 13]], "top": "walk", "bottom": 0.2}],
    "rows": [{"along": 6, "pitch": 2.7, "count": 10, "out": [16.5, 21], "lean": 0.5, "nose": "in", "sheet": "yard", "paint": "white", "closed": [3]}],
    "things": [{"kind": "lamp", "at": [10, 15], "sheet": "walk", "turn": -90, "height": 9}, {"kind": "wall", "at": [2, 16], "to": [2, 30], "sheet": "yard"}],
    "marks": [
        {"paint": "white", "sheet": "yard", "line": [[4, 24], [50, 24]], "dash": [2, 1]},
        {"paint": "white", "sheet": "yard", "arrow": [30, 26], "turn": 180},
        {"paint": "blue", "sheet": "yard", "wheelchair": [40, 27], "size": 1.2},
        {"paint": "white", "sheet": "yard", "hatch": [[44, 26], [48, 26], [48, 31], [44, 31]], "width": 0.15, "every": 1.0, "turn": 45},
    ],
}
for side in (1, -1):
    made = lot.make({**copy.deepcopy(plan), "side": side}, {"yard": sheet})
    line = lot.Line(bend, side)
    by = {(m["kind"], m["finish"]): m for m in made["meshes"]}
    assert set(by) == {("ground", "asphalt"), ("ground", "paving"), ("face", "kerb"), ("paint", "white"), ("paint", "blue")}
    for (kind, finish), mesh in by.items():
        at, index = np.array(mesh["at"]), np.array(mesh["index"]).reshape(-1, 3)
        faces = np.cross(at[index[:, 1]] - at[index[:, 0]], at[index[:, 2]] - at[index[:, 0]])
        assert index.max() < len(at) == len(mesh["normal"]) == len(mesh["lay"])
        if kind == "face":
            # It looks at the road.
            middle = at[index].mean(1)[:, [0, 2]]
            here = line.world(line.back(*middle.T)[0], np.zeros(len(middle)))
            assert (((here - middle) * faces[:, [0, 2]]).sum(1) > 0).all(), (side, finish)
            continue
        assert (faces[:, 1] > 0).all(), (side, finish)
        s, d = line.back(at[:, 0], at[:, 2])
        assert np.abs(at[:, 1] - sheets.at("yard", s, d) - (0.12 if finish == "paving" else 0)).max() < 2e-3
        if kind == "ground":
            real = 0.5 * np.abs(faces[:, 1]).sum()
            # A bend makes its outside longer and its inside shorter.
            assert abs(real / (56 * (17 if finish == "asphalt" else 3)) - 1) < 0.4
    assert len(made["stalls"]) == 10 and [i for i, stall in enumerate(made["stalls"]) if stall.get("closed")] == [3]
    for stall in made["stalls"]:
        (s,), (d,) = line.back([stall["at"][0]], [stall["at"][2]])
        assert abs(d - 18.75) < 0.02 and abs(stall["at"][1] - sheets.at("yard", s, d)) < 0.02
        here, way, away = line.frame(s)
        nose = np.array([stall["nose"][0], stall["nose"][1]])
        assert nose @ away < -0.85 and nose @ way < 0 and stall["up"][1] > 0.99
    lamp, wall = made["things"]
    here, way, away = line.frame(10)
    assert lamp["height"] == 9 and np.allclose(lamp["nose"], -away, atol=1e-3) and np.allclose([lamp["at"][0], lamp["at"][2]], here + away * 15, atol=2e-3)
    assert abs(lamp["at"][1] - sheets.at("yard", 10, 15) - 0.12) < 2e-3 and np.allclose([wall["end"][0], wall["end"][2]], line.world(2, 30), atol=2e-3)
    walk, drive = (Polygon(made[k][0]) for k in ("walk", "drive"))
    assert walk.contains(Point(line.world(np.array(30.0), np.array(14.0)))) and not drive.contains(Point(line.world(np.array(30.0), np.array(14.0))))
    assert drive.contains(Point(line.world(np.array(30.0), np.array(20.0))))

# The dashes, the arrow's point and a sign of access that is one shape.
assert abs(lot.painted(plan["marks"][0]).area - (46 * 2 / 3 + 0.67) * 0.1) < 0.05
assert lot.painted(plan["marks"][1]).bounds[0] < 28.6 and lot.painted({"arrow": [0, 0], "long": 3}).bounds[2] == 1.5
chair = lot.wheelchair(1.2)
assert len(lot.polygons(chair)) <= 2 and 1.0 < chair.bounds[3] - chair.bounds[1] < 1.3

# Four years of one yard, each lit another way: what stood there once falls out, a stain and a car that is always there do not.
finishes = np.ones((80, 200), int)
finishes[:20] = 2
years = np.where(finishes[None, ..., None] == 1, 0.2, 0.3) * np.array([1, 1.3, 0.8, 1.1])[:, None, None, None] * np.ones((4, 80, 200, 3))
years[:, 40:60, 30:50] *= 0.9
years[1, 50:70, 100:110] = 0.9
years[:, 50:62, 150:160] = 0.02
share = lot.middle_of(years, finishes, 0.8, 1.2, 0.25)
assert abs(share[50, 40] - 0.9) < 0.01 and abs(share[5] - 1).max() < 0.01
assert abs(share[45:75, 90:180] - 1).max() < 0.02, "a car stayed on the ground"

with tempfile.TemporaryDirectory() as folder:
    # Stains come from a picture laid out along the line, a grey of its own left as it is.
    picture = np.full((20, 60, 3), 128, "u1")
    picture[:, 30:] = 64
    Image.fromarray(picture).save(Path(folder, "tone.png"))
    toned = {**plan, "tone": {"picture": "tone.png", "along": [0, 60], "out": [12, 34], "grey": 128 / 255}}
    mesh = next(m for m in lot.make(toned, {"yard": sheet}, Path(folder))["meshes"] if m["finish"] == "asphalt")
    s = np.array(mesh["lay"])[:, 0]
    shade = np.array(mesh["tone"])
    assert np.allclose(shade[s < 29], 1, atol=0.01) and np.allclose(shade[s > 31], 0.5, atol=0.01)
    # As a command, with its line in a file of its own, twice the same.
    Path(folder, "line.json").write_text(json.dumps(bend))
    Path(folder, "plan.json").write_text(json.dumps({**plan, "line": "line.json"}))
    Path(folder, "sheets.json").write_text(json.dumps({"sheets": {"yard": sheet}}))
    texts = []
    for _ in range(2):
        sys.argv = ["lot", "make", f"{folder}/plan.json", f"{folder}/sheets.json", f"{folder}/lot.json"]
        lot.main()
        texts.append(Path(folder, "lot.json").read_text())
    assert texts[0] == texts[1]

for wrong in ({"areas": [{**plan["areas"][0], "outline": [[0, 16], [20, 30], [20, 16], [0, 30]]}]}, {"areas": plan["areas"] + [plan["areas"][1]]}, {"areas": [{**plan["areas"][0], "sheet": "none"}]},
              {"sheets": {**plan["sheets"], "yard": {"copies": "walk"}}}, {"marks": [{"paint": "white", "sheet": "yard"}]}, {"side": 0},
              {"line": [[0, 0], [10, 0], [0, 0]]}, {"line": [[float(10 * np.sin(a)), float(10 - 10 * np.cos(a))] for a in np.linspace(0, 6, 60)], "side": -1}):
    try:
        lot.make({**plan, **wrong}, {"yard": sheet})
    except SystemExit:
        continue
    raise AssertionError(f"took {list(wrong)}")
print("lot ok")
