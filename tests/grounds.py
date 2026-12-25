"""tools/grounds/plan.py on invented plots: with a bend, a hole and a street through one of them, a pond at its corner and a temple in it. No town is needed.

python3 tests/grounds.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from tools.grounds import plan as g

KINDS = json.loads((HERE / "addons/anka_world/finish/packs/base.json").read_text())["grounds"]["kinds"]
# A main street in the south, one in the west, and one that cuts the plot in two, 7 m wide with pavements of 2 m.
south, west, middle = LineString([(-80, 70), (140, 70)]), LineString([(-70, -90), (-70, 70)]), LineString([(30, -90), (30, 70)])
streets = [(south, 5.0, "secondary", "Main Street"), (west, 3.5, "residential", "West Street"), (middle, 3.5, "residential", "Middle Street")]
roads = unary_union([line.buffer(half + 2) for line, half, _, _ in streets])
pond = Point(-60, -50).buffer(12)
houses = [(box(-40, 0, 0, 14), "main", 12.0), (box(-40, -40, -26, -20), "wing", 8.0), (box(55, 10, 75, 30), "east", 8.0), (box(-50, 78, -20, 90), "across", 9.0), (box(8, -44, 16, -36), "shrine", 6.0)]
school = {"kind": "school", "name": "Invented School", "ring": [(-68, -60), (100, -60), (100, 66), (-68, 66)], "holes": [[(-20, -10), (-8, -10), (-8, -22), (-20, -22)]]}
# With a bend: a corner of 40 by 50 m is not its own.
school["ring"] = [(-68, -60), (60, -60), (60, -10), (100, -10), (100, 66), (-68, 66)]
temple = {"kind": "temple", "name": "", "ring": [(0, -56), (22, -56), (22, -30), (0, -30)]}
around = lambda posts=(): g.Around(houses, streets, unary_union([roads, pond]), posts, asphalt=unary_union([line.buffer(half) for line, half, _, _ in streets]))
one = lambda rows, **more: {p.kind: p for p in g.plan(rows, around(**more), KINDS)}


def shut(plot):
    """Every way over the outline is a wall, a gate or a house."""
    edge = unary_union([LineString(c) for c in plot.rows]).buffer(0.2)
    gates = unary_union([Point(q["at"]).buffer(q["wide"] / 2 + q["post"] + 0.05) for q in plot.gates] + [LineString([np.array(q["panel"]["at"]) + s * q["panel"]["long"] / 2 * np.array([math.cos(q["turn"]), -math.sin(q["turn"])]) for s in (-1, 1)]).buffer(0.25) for q in plot.gates if "panel" in q])
    left = plot.outline.difference(unary_union([edge, gates, plot.solid.buffer(0.4)]))
    return left.length


both = one([school, temple])
a, t = both["school"], both["temple"]
assert len(a.parts) == 2 and a.said["cut"]["street_or_water"] > 1000 and a.said["cut"]["other_plots"] > 500, a.said
assert a.shape.intersection(roads).area < 0.01 and a.shape.intersection(pond).area < 0.01 and a.shape.intersection(t.shape).area < 0.01 and any(p.interiors for p in a.parts), "It lies on what is not its own"
for p in (a, t): assert shut(p) < 0.6 * len(p.parts), (p.kind, "is open over", shut(p))
assert not any(LineString(c).intersects(p.solid.buffer(0.2)) for p in (a, t) for c in p.rows), "A wall through a house"
for p in (a, t):
    assert sum(q["main"] for q in p.gates) == 1, p.gates
    for q in p.gates:
        at, out = np.array(q["at"]), q["out"]
        assert not p.shape.contains(Point(at + out)) and p.shape.contains(Point(at - out)), "A gate looks the wrong way"
        assert not LineString([at - out * 5, at + out * 2]).buffer(q["wide"] / 2 - 0.3, cap_style="flat").intersects(p.around.solid), "A gate opens into a house"
main = next(q for q in a.gates if q["main"])
assert south.distance(Point(main["at"])) < 9 and "panel" in main, main
assert a.court.area > 500 and a.court.intersection(a.solid).area < 0.01 and a.court.within(a.shape.buffer(0.01)) and a.trees and a.benches and a.beds
kinds = [k for k, *_ in a.things]
assert kinds.count("flagpole") == 1 and kinds.count("rack") + a.said.get("not", {}).get("racks", 0) == 6 and not any(k == "flagpole" for k, *_ in t.things), kinds
spots = np.array([(x, z) for x, z, *_ in a.trees])
assert all(a.solid.distance(Point(p)) > 2 and a.shape.contains(Point(p)) for p in spots) and min(np.hypot(*(p - q)) for i, p in enumerate(spots) for q in spots[:i]) > 3
# The same again, whatever order they come in.
again = one([temple, school])["school"]
assert again.said == a.said and again.trees == a.trees and [q["at"] for q in again.gates] == [q["at"] for q in a.gates]
# A pole before the gate moves it, and who has no name gets no wall for one.
moved = next(q for q in one([{**school, "name": ""}, temple], posts=[np.array(main["at"]) + main["out"] * 1.0])["school"].gates if q["main"])
assert np.hypot(*(np.array(moved["at"]) - main["at"])) > 3 and "panel" not in moved, moved
# What the place knows of one: its name on the roof, over a front that it points at, and a court of two stones with trees in rounds of grass.
known = one([{**school, "own": {"name": {"on": "roof"}, "front": [-20, 16], "court": {"bands": {"row": "slabs", "every": 9, "across": 12, "wide": 2}}, "trees": {"edge": None, "court": {"round": 0.9}}}}])["school"]
assert known.named["top"] == 12.0 and np.hypot(*(np.array(known.named["at"]) - [-20, 14.1])) < 0.2 and not any("panel" in q for q in known.gates), known.named
assert 0.1 < known.fields.area / known.court.area < 0.6 and known.rounds.area > 2 and known.said["trees"] > 10
# A lane that sets children down along the edge stays outside, and one that leads in goes through a gate.
beside, into = (LineString([(-60, 62), (20, 62)]), 2.5, "service", ""), (LineString([(-30, 60), (-30, 20)]), 2.0, "service", "")
one_way = g.Around(houses, streets + [beside, into], unary_union([roads, pond, *[s[0].buffer(s[1]) for s in (beside, into)]]), asphalt=unary_union([s[0].buffer(s[1]) for s in streets + [beside, into]]))
drop, = g.plan([school], one_way, KINDS)
assert not drop.shape.buffer(-0.1).intersects(beside[0].buffer(2.0)) and any(q["main"] and q["drive"] and abs(q["at"][0] + 30) < 1.5 for q in drop.gates), [(q["at"], q["drive"]) for q in drop.gates]
# Nobody walks along a drive. Round it where there is room, over it by the short way, and where it fills the gap between two houses not at all.
def yard(drive, half, houses, top=0):
    lane, street = LineString(drive), LineString([(-20, 70), (130, 70)])
    return g.plan([{"kind": "school", "name": "", "ring": [(0, top), (110, top), (110, 60), (0, 60)]}], g.Around([(box(*h), str(k), 9.0) for k, h in enumerate(houses)], [(street, 5.0, "residential", ""), (lane, half, "service", "")],
        street.buffer(7), asphalt=lane.buffer(half)), KINDS)[0]
def square(p):
    """No walk lies on a carriageway for longer than that is wide, by the angle at which it goes over: 50 degrees at the least."""
    lanes = [s for s in p.around.streets if s[2] == "service"]
    for w in p.ways:
        for a, b in zip(w.coords, w.coords[1:]):
            for line, half, *_ in lanes:
                on = LineString([a, b]).intersection(line.buffer(half - 0.05)).length
                if on > 2 * half / math.sin(math.radians(50)): return False
    return True
through = yard([(5, 30), (105, 30)], 2.5, [(10, 10, 40, 24), (70, 38, 100, 52)])
assert len(through.ways) >= 2 and square(through) and any(w.crosses(through.drive) for w in through.ways), through.said
narrow = yard([(0, 28), (110, 28)], 4.5, [(20, 32, 90, 59), (20, 10, 90, 24), (2, 12, 12, 23), (98, 12, 108, 23)], 9)
assert square(narrow) and narrow.said["not"]["walks that would run along a drive"] >= 1, narrow.said
# A lane into it, and one along it: cars have the wide gate, those on foot a small one beside it, and from the pavement to the door nobody walks on either.
lead = [LineString([(55, 70), (55, 30)]), LineString([(55, 32), (105, 32)])]
served = g.plan([{"kind": "school", "name": "Lane School", "ring": [(0, 0), (110, 0), (110, 60), (0, 60)]}], g.Around([(box(20, 8, 100, 22), "one", 9.0), (box(70, 40, 100, 54), "two", 9.0)], [(LineString([(-20, 70), (130, 70)]), 5.0, "residential", ""), *[(l, 2.5, "service", "") for l in lead]],
    LineString([(-20, 70), (130, 70)]).buffer(8), asphalt=unary_union([LineString([(-20, 70), (130, 70)]).buffer(5), *[l.buffer(2.5) for l in lead]])), KINDS)[0]
wide, foot = next(q for q in served.gates if q["drive"]), next(q for q in served.gates if q.get("foot"))
assert wide["main"] and foot["wide"] < 2 and np.hypot(*(np.array(foot["at"]) - wide["at"])) < 12 and square(served) and served.ways and shut(served) < 0.6, (served.gates, served.said)
pavement = [("sidewalk", [(x, 63.5) for x in range(-18, 131, 3)])]
lines = g.mended(pavement, [served])
assert any(np.hypot(*(np.array(c[k]) - served.ways[0].coords[-1])) < 0.1 for _, c in lines for k in (0, -1)) and not any(g.lengthwise(LineString(c), served.road) for _, c in lines), lines
look = g.astray([served])
assert look((55, 58), (55, 34)) and not look((50, 40), (60, 40))
# Between towers no wall and no gate, walks and what stands along them.
estate = one([{**school, "kind": "estate", "name": "Towers"}])["estate"]
assert not estate.edge and not estate.gates and estate.trees and estate.benches and estate.paths.area > 50, estate.said
# Whoever walks comes in through the gates only, though a footway of the map runs right across.
walks = [("sidewalk", [(x, 65.0) for x in range(-60, 141, 4)]), ("path", [(x, 40.0) for x in range(-76, 141, 4)])]
named = np.array(main["panel"]["at"])
walks.append(("path", [named + main["out"] * d for d in (6, 3, 1, -1, -4)]))
lines = g.mended(walks, [a, t])
stops = g.closed([a, t])
assert not any(stops(p, q) for _, c in lines for p, q in zip(c, c[1:])), "A walk through a wall"
assert not any(LineString(c).distance(Point(named)) < 0.5 for _, c in lines), "A walk through the name"
key = lambda p: (round(p[0] * 2), round(p[1] * 2))
def reach(from_, without=()):
    seen, todo = set(), [from_]
    while todo:
        at = todo.pop()
        if at in seen: continue
        seen.add(at)
        todo += [key(c[-1 - k]) for i, (_, c) in enumerate(lines) if i not in without for k in (0, -1) if key(c[k]) == at]
    return seen
door = key(a.ways[0].coords[-1])
gated = [i for i, (_, c) in enumerate(lines) if any(key(c[-1]) == key(w.coords[-1]) for w in a.ways)]
assert door in reach(key(lines[0][1][0])) and door not in reach(key(lines[0][1][0]), gated), "The door is not reached through the gate"
print(f"PASS grounds: {a.said['edge_metres']} m of edge, {a.said['gates']} gates, {a.said['trees']} trees, cut {a.said['cut']}, no room for {a.said.get('not')}")
