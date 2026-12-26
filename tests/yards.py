"""tools/streets/yards.py in two unlike places: shops on the left of a coast road's bend, dug into a hill, with trees; and a flat works yard on the right of a straight road, drawn without a ground."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.streets import lot, yards  # noqa: E402


def shapes(plan, finish=None, sheet="yard"):
    return [Polygon(a["outline"], a["holes"]) for a in plan["areas"] if a["sheet"] == sheet and finish in (None, a["finish"])]


def cars(plan, line, car=(4.9, 1.9)):
    """As they stand in the world, laid along and out again."""
    return [yards.outline(line, body.exterior.coords) for row in plan["rows"] for body in yards.bodies(row, line, car)]


def apart(plan, line, car=(4.9, 1.9)):
    all_ = [body for row in plan["rows"] for body in yards.bodies(row, line, car)]
    return all(one.intersection(other).area < 0.03 for i, one in enumerate(all_) for other in all_[:i])


# A bend of 260 m, its yards on the left. The hill begins 27 m out and comes nearer towards the end.
bend = [[float(260 * math.sin(a)), float(-260 * (1 - math.cos(a)))] for a in np.linspace(0, 0.8, 40)]
line = lot.Line(bend, 1)
step = 2.0
x, z = np.meshgrid(np.arange(-20, 260, step), np.arange(-140, 40, step))
s, d = line.back(x.ravel(), z.ravel())
foot = lambda s: 27 - 0.03 * s
height = np.where(np.isfinite(d), np.where(d > foot(s), 0.3 * (d - foot(s)), 0) - 0.1, -0.1).reshape(x.shape)
house = line.world(np.array([70.0, 90, 90, 70]), np.array([20.0, 20, 40, 40])).tolist()
trees = line.world(np.array([30.0, 104, 60]), np.array([14.0, 18, 60])).tolist()
plan = {
    "line": bend, "side": 1, "pavement": [6, 9], "rings": [house], "ground": {"height": height, "at": [-20, -140], "step": step},
    "trunks": [[*at, 0.3] for at in trees], "fronts": {"finish": "paving", "deep": 4, "of": [[*line.world(np.array([v]), np.array([11.0]))[0], *line.world(np.array([v + 8]), np.array([11.0]))[0]] for v in (150.0,)]},
    "yards": [
        {"name": "shop", "finish": "asphalt", "outline": [[20, 9], [110, 9], [110, 45], [20, 45]], "entrances": [[40, 47]], "tone": 0.8,
         "rows": [{"along": 24, "pitch": 2.7, "count": 30, "out": [19.4, 24.2], "nose": "out", "closed": [1]}, {"across": 11, "pitch": 2.7, "count": 5, "along": [92, 97], "nose": "on"}]},
        {"name": "beside it", "finish": "concrete", "outline": [[100, 9], [130, 9], [130, 30], [100, 30]], "entrances": [], "rows": [{"along": 112, "pitch": 2.7, "count": 5, "out": [10, 15], "nose": "in"}]},
    ],
}
laid, told = yards.lay(plan)
told = {name: row for name, *row in told}
asphalt, concrete, wall = unary_union(shapes(laid, "asphalt")), unary_union(shapes(laid, "concrete")), unary_union(shapes(laid, sheet="wall"))
inside = yards.outline(line, house)
every = unary_union([asphalt, concrete, wall, *shapes(laid, "paving")])
assert every.intersection(inside).area < 0.3, "a yard runs under the house"
assert asphalt.intersection(concrete).area < 0.01 and concrete.bounds[0] > 109.9, "the first keeps the place"
assert every.bounds[1] > 8.99, "it begins behind the pavement"
for p in np.random.default_rng(5).uniform((20, 9), (130, 45), (4000, 2)):
    here = every.contains(Point(p))
    if here: assert 0.3 * (p[1] - foot(p[0])) < 0.35, f"the hill stands over the yard at {p}"
    elif p[1] < foot(p[0]) - 1.5 and not inside.buffer(1.3).contains(Point(p)): assert min(Point(p).distance(Point(*at)) for at in ((30, 14), (104, 18))) < 0.9, f"no ground at {p}"
assert not every.contains(Point(30, 14)) and not every.contains(Point(104, 18)), "a tree stands in a pit"
assert wall.area > 10 and all(Point(p).distance(wall) < 0.6 for p in [(40, foot(40)), (120, foot(120))]), "a wall stands where the hill was cut"
drawn = cars(laid, line)
assert apart(laid, line)
assert drawn and all(not one.intersects(inside) and one.within(every.buffer(0.02)) for one in drawn)
assert not any(one.intersects(wall) or Point(30, 14).buffer(0.7).intersects(one) for one in drawn)
assert told["shop"][1] < told["shop"][2] == 35 and told["shop"][1] == len([1 for one in drawn if one.centroid.x < 110])
# The stall that nobody parks in is still that one, though its row lost stalls before it.
closed = [row["along"] + row["pitch"] * k for row in laid["rows"] for k in row.get("closed", [])]
assert closed == [24 + 2.7], closed
# Whoever comes from the road comes to the yard with an entrance, and only walks to the other.
assert {a["finish"]: a["drive"] for a in laid["areas"] if a["sheet"] == "yard"} == {"asphalt": True, "concrete": False, "paving": False}
assert {a.get("tone") for a in laid["areas"] if a["finish"] == "asphalt"} == {0.8}
made = lot.make(laid, {})
assert {(m["kind"], m["finish"]) for m in made["meshes"]} >= {("ground", "asphalt"), ("ground", "wall"), ("face", "wall"), ("ground", "paving"), ("paint", "white")}
tar = next(m for m in made["meshes"] if (m["kind"], m["finish"]) == ("ground", "asphalt"))
assert set(tar["tone"]) == {0.8} and all(abs(p[1] - 0.085) < 1e-6 for p in tar["at"])
way = np.array([p for m in made["meshes"] if m["kind"] == "ground" and m["finish"] == "concrete" for p in m["at"]])
assert way[:, 1].min() < 0.005 and way[:, 1].max() > 0.08, "the entrance comes down to the road"
# The faces of the wall look out of it: a step along the normal leaves it, but where the walls of two yards touch.
face = next(m for m in made["meshes"] if m["kind"] == "face")
at, out = np.array(face["at"]), np.array(face["normal"])
corners = np.array(face["index"]).reshape(-1, 3)
middle, normal = at[corners].mean(1), np.cross(at[corners[:, 1]] - at[corners[:, 0]], at[corners[:, 2]] - at[corners[:, 0]])
long = np.linalg.norm(normal, axis=1)
some = long > 0.05
aim = middle[some] + normal[some] / long[some, None] * 0.05
s, d = line.back(aim[:, 0], aim[:, 2])
assert np.mean([not wall.contains(Point(p)) for p in zip(s, d)]) > 0.96
json.dumps(made)

# On the right of a straight road to the north-east, flat, without a hill: a works yard whose stalls lie along the road and lean, and a kerb that runs through before its gate.
straight = [[0, 0], [70, -70]]
line = lot.Line(straight, -1)
hall = line.world(np.array([40.0, 70, 70, 40]), np.array([14.0, 14, 30, 30])).tolist()
laid, told = yards.lay({
    "line": straight, "side": -1, "pavement": [4, 5.5], "apron": [-0.4, 0], "high": {"yard": 0.12, "wall": 0}, "rings": [hall, [[900, 900], [910, 900], [910, 910]]],
    "yards": [{"name": "works", "finish": "gravel", "ramp": "asphalt", "outline": [[10, 5.5], [60, 5.5], [60, 40], [10, 40]], "entrances": [[20, 26]], "rows": [{"across": 8, "pitch": 3, "count": 9, "along": [12, 17], "lean": 0.4, "nose": "back"}]}],
})
assert [name for name, *_ in told] == ["works"] and told[0][2:] == (9, 9)
assert not shapes(laid, sheet="wall") and not laid["faces"]
gate = unary_union(shapes(laid, sheet="way")).bounds
assert np.allclose(gate, (20, 3.6, 26, 5.5)), gate
made = lot.make(laid, {})
assert len(made["stalls"]) == 9
line_way = np.array([1, -1]) / math.sqrt(2)
for one in made["stalls"]:
    s, d = line.back(np.array([one["at"][0]]), np.array([one["at"][2]]))
    assert 12 < s[0] < 17 and 8 < d[0] < 40 and np.dot(one["nose"], line_way) < -0.9, one
ramp = np.array([p for m in made["meshes"] if m["finish"] == "asphalt" for p in m["at"]])
s, d = line.back(ramp[:, 0], ramp[:, 2])
assert ramp[d < 3.7, 1].max() < 0.005 and np.allclose(ramp[d > 3.99, 1], 0.12, atol=0.004), "it is up before the kerb"

# On the inside of a sharp bend stalls as far apart as they should be along the road are on each other. Every second one stays, on either side.
for side in (1, -1):
    round_ = [[float(60 * math.sin(a)), float(-60 * (1 - math.cos(a)) * side)] for a in np.linspace(0, 1.4, 60)]
    line = lot.Line(round_, side)
    laid, told = yards.lay({"line": round_, "side": side, "pavement": [4, 6], "yards": [{"finish": "asphalt", "outline": [[5, 6], [75, 6], [75, 30], [5, 30]], "rows": [{"along": 20, "pitch": 2.7, "count": 10, "out": [20, 25], "nose": "out"}]}]})
    assert 3 <= told[0][2] <= 6 and apart(laid, line), told

# A tree and a corner of a house stand in an entrance: neither is paved over, and it says how far one comes. A stall that nobody parks in is in nobody's way.
from contextlib import redirect_stderr  # noqa: E402
from io import StringIO  # noqa: E402


def gate(**more):
    said = StringIO()
    with redirect_stderr(said):
        laid, _ = yards.lay({"line": straight, "side": 1, "pavement": [4, 6], "high": {"wall": 0}, **{k: v for k, v in more.items() if k != "rows"},
                             "yards": [{"name": "it", "finish": "asphalt", "outline": [[0, 6], [30, 6], [30, 30], [0, 30]], "entrances": [[3, 9]], "rows": more.get("rows", [])}]})
    return laid, said.getvalue()


line = lot.Line(straight, 1)
tree, shed = [*line.world(np.array([6.0]), np.array([5.0]))[0], 0.5], line.world(np.array([2.0, 10, 10, 2]), np.array([4.5, 4.5, 5.5, 5.5])).tolist()
assert gate()[1] == ""
laid, said = gate(trunks=[tree])
assert "comes" in said and not any(a["drive"] and Polygon(a["outline"], a["holes"]).contains(Point(6, 5)) for a in laid["areas"]), said
laid, said = gate(rings=[shed])
assert "comes" in said and not any(Polygon(a["outline"], a["holes"]).contains(Point(6, 5)) for a in laid["areas"]) and not any(a["drive"] for a in laid["areas"] if a["sheet"] == "yard"), said
before = [{"along": 3, "pitch": 3, "count": 2, "out": [6.5, 11.8], "nose": "in"}]
assert "comes" in gate(rows=before)[1] and gate(rows=[{**before[0], "closed": [0, 1]}])[1] == ""

try: yards.lay({"line": straight, "side": 1, "pavement": [4, 5.5], "rings": [line.world(np.array([-5.0, 40, 40, -5]), np.array([3.0, 3, 40, 40])).tolist()], "yards": [{"finish": "gravel", "outline": [[0, 6], [9, 6], [9, 20]]}]})
except SystemExit as error: assert "Nothing is left" in str(error), error
else: raise AssertionError("a street without a yard")

for wrong, said in (({"outline": [[0, 6], [9, 20], [9, 6], [0, 20]]}, "crosses itself"), ({"outline": [[0, 6], [9, 6], [9, 20]], "entrances": [[1, 4]]}, "needs 5")):
    try: yards.lay({"line": straight, "pavement": [4, 5.5], "yards": [{"finish": "gravel", **wrong}]})
    except SystemExit as error: assert said in str(error), error
    else: raise AssertionError("should have been refused: " + said)
print("yards ok")
