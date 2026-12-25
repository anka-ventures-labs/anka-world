# Houses out of a laser survey, in two places that have nothing in common, both invented and scanned here: python3 tests/houses.py WORK
#   beach   a level road with a row by the sea: a garage before a house of three storeys, a flat roof, tiles of two slopes, a tree, a wall and a hedge
#   village a street that climbs, turned by a quarter and some, with steep roofs, a hipped one, one on no map, and no `clear` to keep
# WORK/houses-a and WORK/houses-b, with .json beside each, are read by tests/anka_houses.gd.
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from shapely.geometry import LineString, Point, Polygon

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from tools.fronts.bake import FIELDS
from tools.houses import massing, tones
from tools.houses.dress import Walls, dress, exposed
from tools.houses.massing import top_at

STYLES = {
    "skins": {"plain": {"rough": 0.8}, "clay": {"rough": 0.9}},
    "palettes": {"white": {"wall": ["#eeeeee", "plain"], "roof": ["#888888", "plain"], "deck": ["#999999", "plain"], "glass": ["#ffffff", 0.2]}, "red": {"like": "white", "wall": ["#aa4433", "plain"]}},
    "kinds": {
        "wall": {"back": "blind"}, "garage": {"left": 0.3, "right": 0.3, "head": 0.5, "deep": 0.2, "back": "shutter", "slats": 0.5}, "door": {"left": 0.3, "right": 0.3, "head": 0.8, "deep": 0.2, "back": "shutter"},
        "low door": {"left": 0.2, "right": 0.2, "head": 0.25, "deep": 0.2, "back": "shutter"},
        "window": {"left": 0.5, "right": 0.5, "sill": 0.9, "head": 0.5, "deep": 0.1}, "piles": {"left": 0.1, "right": 0.1, "head": 0.2, "deep": 0.3, "back": "louvre"},
        "gable": {"body": "hip", "inset": 0.0}, "hipped": {"body": "hip", "inset": 0.3}, "lean": {"body": "lean"}, "cone": {"body": "cone"}, "fence": {"body": "box"}},
    "usual": "house", "lamps": ["door", "garage", "low door"], "room": {"door": [0.8, 1.95, "low door"], "low door": [0.8, 1.95], "garage": [2.2, 1.95]}, "yard": {"palette": "white", "high": 0.1},
    "roofs": {"roof": [{"warm": [1.7, 99], "skin": "clay"}, {"skin": "plain"}], "deck": [{"skin": "plain"}]},
    "choose": [{"warm": [1.7, 99], "style": {"tiled": 1}}],
    "named": {"flat": {"palette": "red"}},
    "styles": {
        "house": {"storey": 3.0, "parapet": 0.3, "plain": "wall", "most": {"door": 1, "garage": 1}, "palettes": ["white"], "under": {"kind": "piles", "deep": 2.0, "roles": ["back"]},
                  "zones": [{"floors": 1, "rows": {"street": {"repeat": [["garage", 5.0], ["door", 1.6]], "plain": "wall", "least": 0.7}, "front": {"repeat": [["window", 2.6]], "plain": "wall"}, "side": {"repeat": [["window", 2.6]], "plain": "wall"}, "party": "wall"}},
                            {"rows": {"front": {"repeat": [["window", 2.6]], "plain": "wall"}, "party": "wall"}}]},
        "tiled": {"like": "house", "over": 0.4}},
    "edges": {"wall": {"kinds": ["fence"], "palettes": ["white"]}, "hedge": {"kinds": ["fence"], "palettes": ["red"], "share": 0.8}}}


def scan(line, houses, dice, rise=0.0, trees=(), walls=(), dense=14):
    """Points a laser would have sent back from these things: x, z, y and which return."""
    line = LineString(line)
    x0, z0, x1, z1 = line.buffer(45).bounds
    p = np.column_stack([dice.uniform(x0, x1, int((x1 - x0) * (z1 - z0) * dense)), dice.uniform(z0, z1, int((x1 - x0) * (z1 - z0) * dense))])
    y = np.zeros(len(p))
    nth, of = np.ones(len(p), int), np.ones(len(p), int)
    for one in houses:
        own = (p - np.array(one["at"])) @ massing.basis(one["yaw"]).T
        for part in one["parts"]:
            a, b, c, d = part["box"]
            for i in np.flatnonzero((own[:, 0] > a) & (own[:, 0] < c) & (own[:, 1] > b) & (own[:, 1] < d)): y[i] = max(y[i], top_at(part, *own[i]))
    for x, z, high, thick, green in walls:
        for i in np.flatnonzero((abs(p[:, 0] - x[0]) < x[1]) & (abs(p[:, 1] - z) < thick)):
            y[i] = high + (dice.normal(0, 0.08) if green else 0)
            if green: of[i] = 2
    for x, z, r, high in trees:
        for i in np.flatnonzero(np.hypot(p[:, 0] - x, p[:, 1] - z) < r):
            y[i] = max(y[i], high - dice.uniform(0, 2.5))
            of[i] = 3
    # Leaves let a part of each pulse through, and it comes back from further down.
    deep = np.flatnonzero(of > 1)
    p, y, nth = np.vstack([p, p[deep]]), np.append(y, y[deep] * 0.4), np.append(nth, np.full(len(deep), 2))
    along = np.array([line.project(Point(q)) for q in p])
    return dict(x=p[:, 0], z=p[:, 1], y=y + along * rise + 40.0 + dice.normal(0, 0.02, len(p)), nth=nth)


def approx(v): return type("", (), {"__eq__": lambda _, o: abs(o - v) < 0.02, "__repr__": lambda _: str(v)})()


def outline(one):
    from shapely import union_all
    return [list(c) for c in union_all([Polygon(massing.corners(one, p)).buffer(0.01, join_style=2) for p in one["parts"]]).exterior.coords[:-1]]


def height(one, x, z):
    q = (np.array([x, z]) - one["at"]) @ massing.basis(one["yaw"]).T
    return max([top_at(p, *q) for p in one["parts"] if p["box"][0] <= q[0] <= p["box"][2] and p["box"][1] <= q[1] <= p["box"][3]], default=0.0)


def agree(true, found, dice):
    """How far the roofs that came out are from those that went in, the middle of all places inside."""
    shape, off = Polygon(outline(true)).buffer(-0.7), []
    while len(off) < 300:
        x, z = dice.uniform(shape.bounds[:2], shape.bounds[2:])
        if shape.contains(Point(x, z)): off.append(abs(height(true, x, z) - height(found, x, z)))
    return float(np.median(off)), float(np.mean(np.array(off) > 0.6))


def part(box, roof, eave, rise=0.0, way=0): return dict(box=list(map(float, box)), roof=roof, eave=eave, rise=rise, way=way)


def check_dress(out, said, styles):
    index, full = json.loads((out / "index.json").read_text()), json.loads((out / "styles.json").read_text())
    assert index["palettes"] == list(full["palettes"]) and index["kinds"] == list(full["kinds"]), "records and styles went apart"
    assert "white" in styles["palettes"] and len(styles["palettes"]) == 2, "the styles that were handed in were written to"
    records = np.fromfile(out / "records.bin", "<f4").reshape(-1, FIELDS)
    strips = np.concatenate([records[s["strips"][0]:s["strips"][0] + s["strips"][1]] for s in index["sections"]])
    names = [index["kinds"][int(r[12])] for r in strips]
    bodies = [(one, p, Polygon(massing.corners(one, p))) for one in said["houses"] for p in one["parts"]]
    for r, name in zip(strips, names):
        middle, out_ = r[[3, 11]] + r[[0, 8]] * r[16] / 2, r[[2, 10]]
        # Behind each piece of wall is a house as high as it, and before it nothing of a house that would hide all of it.
        behind = [p for _, p, shape in bodies if shape.contains(Point(middle - out_ * 0.1))]
        assert behind, "a wall in the open"
        if name in ("garage", "door", "window"):
            ahead = [(one, p) for one, p, shape in bodies if shape.contains(Point(middle + out_ * 0.15))]
            for one, p in ahead:
                q = (middle + out_ * 0.15 - one["at"]) @ massing.basis(one["yaw"]).T
                assert top_at(p, *q) < r[7] + 0.05, f"a {name} behind a roof"
        if name == "garage": assert abs(r[7]) < 1e-3 and r[17] < 3.3, "a garage door of a wrong height"
    return index, full, names


def whole(said, styles, out):
    """Each wall is made once from its lowest to its highest place, without a gap and without a second one in the same plane."""
    made, before = {}, Walls.wall
    def wall(self, section, palette, p, q, zones, *rest):
        made.setdefault((section, *np.round([*p, *q], 3)), []).extend((z[0], z[0] + z[1]) for z in zones)
        return before(self, section, palette, p, q, zones, *rest)
    Walls.wall = wall
    try: dress(said, styles, out)
    finally: Walls.wall = before
    assert made
    for where, runs in made.items():
        runs.sort()
        assert all(abs(a[1] - b[0]) < 0.021 for a, b in zip(runs, runs[1:])), f"a wall made twice, or with a gap: {where} {runs}"


def main(work):
    work, dice = Path(work), np.random.default_rng(3)
    # A hedge thinner than about a metre and a half is taken for a wall.
    # A level road along x with the sea at +z, so the fronts look to -z.
    line = [[0, 0], [60, 0], [120, 0]]
    turn = math.pi
    row = [
        dict(id="tall", at=[20.0, 24.0], yaw=turn, parts=[part([-6, -8, 6, 2], "flat", 9.0), part([-6, 2, 1, 8], "flat", 3.4)]),
        dict(id="flat", at=[38.0, 23.0], yaw=turn, parts=[part([-7, -8, 7, 8], "flat", 6.1)]),
        dict(id="tiled", at=[58.0, 24.0], yaw=turn, parts=[part([-7, -7, 7, 7], "gable", 5.0, 2.4, 0)]),
        dict(id="gone", at=[80.0, 24.0], yaw=turn, parts=[part([-5, -7, 5, 7], "flat", 5.0)]),
        dict(id="near", at=[100.0, 20.5], yaw=turn, parts=[part([-5, -7, 5, 7], "shed", 4.0, 1.2, 1)])]
    points = scan(line, row, dice, trees=[(50.0, 34.0, 2.0, 9.0)], walls=[((29.0, 1.8), 15.5, 2.0, 0.3, False), ((48.0, 2.2), 16.0, 2.6, 0.9, True)])
    plan = dict(outlines=[dict(id=h["id"], ring=outline(h)) for h in row], line=line, edges={"within": [14, 18]}, open=[[74, 88]], clear=14.5)
    (work / "houses").mkdir(parents=True, exist_ok=True)
    np.savez(work / "houses/a.npz", **points)
    said = massing.make({**plan, "points": "a.npz"}, work / "houses")
    found = {h["id"]: h for h in said["houses"]}
    assert set(found) == {"tall", "flat", "tiled", "near"}, set(found)
    for h in row:
        if h["id"] in ("gone", "near"): continue
        off, wrong = agree(h, found[h["id"]], dice)
        assert off < 0.15 and wrong < 0.12, (h["id"], off, wrong)
    assert found["near"]["moved"] and abs(min(massing.corners(found["near"], p)[:, 1].min() for p in found["near"]["parts"]) - 14.5) < 0.02, "a house stands in what is kept clear"
    low = [p for p in found["tall"]["parts"] if p["eave"] < 4]
    assert low and all(p["yard"][0] < 2.2 for p in low), "the garage has no yard"
    # Every front looks at the street, which lies at smaller z.
    for h in said["houses"]: assert (np.array([0, 1]) @ massing.basis(h["yaw"]))[1] < -0.99, h["id"]
    kinds = {(e["green"], round(e["high"])) for e in said["edges"]}
    assert (False, 2) in kinds and any(green for green, _ in kinds), kinds
    # The roof of clay in a photograph, with a chimney's shadow across it.
    photo = np.full((400, 1300, 3), 90, "u1")
    photo[:, 510:650] = (200, 120, 90)
    photo[200:215, 510:650] = (20, 14, 10)
    tones.read(said["houses"], photo, [0, 0], 0.1)
    clay = found["tiled"]["roof"]
    assert abs(clay[0] - tones.linear(200)) < 0.02 and clay[0] / clay[2] > 1.7, clay
    out = work / "houses-a"
    first = dress(said, STYLES, out)
    before = (out / "records.bin").read_bytes()
    assert dress(said, STYLES, out) == first and (out / "records.bin").read_bytes() == before, "not the same twice"
    (work / "houses-a.json").write_text(json.dumps(said))
    index, full, names = check_dress(out, said, STYLES)
    assert index["houses"]["tiled"] == 1 and any("clay" in str(v.get("roof")) for v in full["palettes"].values()), "nobody wears the roof that was seen"
    assert names.count("garage") >= 2 and names.count("door") <= 4, "too many doors"
    assert len(json.loads((out / "doors.json").read_text())) == sum(names.count(k) for k in STYLES["lamps"])

    # A narrow tower between low roofs is not a gable that begins under the ground.
    across, along_ = np.meshgrid(np.arange(-2.25, 2.5, 0.5), np.arange(-4.75, 5, 0.5))
    steep = np.where(np.abs(across) < 1.3, 10.0, 2.2)
    assert all(f[3] >= massing.EAVE for f in massing._fits(steep.ravel(), across.ravel(), along_.ravel())), "a roof below the ground"
    # What was seen in single places between leaves is a tree if only the laser knows it, and a house under a tree if the map has one.
    ring, spots = [[0, 0], [12, 0], [12, 12], [0, 12]], np.stack(np.meshgrid(np.arange(-5, 17, 0.4), np.arange(-5, 17, 0.4)), -1).reshape(-1, 2)
    for share, new, stands in ((1.0, True, True), (0.12, True, False), (0.12, False, True), (0.02, False, False)):
        over = ((spots > 0) & (spots < 12)).all(1)
        some = ~over | (np.random.default_rng(5).random(len(spots)) < share)
        one = massing.house(ring, massing.cKDTree(spots[some]), np.where(over, 6.0, 0.0)[some], rough=new)
        assert bool(one["parts"]) == stands, f"{share} of a roof seen, on {'no' if new else 'a'} map"
    massing.sheets(said, {**plan, "points": "a.npz"}, work / "houses", work / "houses-sheets")
    seen = np.asarray(Image.open(work / "houses-sheets/houses-00.jpg")).astype(float)
    card = [seen[20:160, k * 150 + 5:k * 150 + 145].mean((0, 1)) for k in range(2)]
    assert np.abs(card[0] - card[1]).max() < 30 and seen.std() > 20, "what was made looks unlike what was seen"

    # A palm before a house, cut in two. A stair tower of the same height with room for stairs stays.
    low, palm = part([0, 0, 12, 10], "flat", 5.0), [part([12, 0, 15, 4], "flat", 16.0), part([12, 4, 15, 6], "flat", 11.0)]
    assert [p["eave"] for p in massing.tidy([low, *palm])] == [5.0, 5.0, 5.0], "a palm of concrete"
    uneven = [part([4, 4, 7, 8], "flat", 19.0), part([7, 4, 10, 8], "flat", 9.0)]
    assert [p["eave"] for p in massing.tidy([low, *uneven])] == [5.0, 5.0, 5.0], "half a palm of concrete"
    assert [p["eave"] for p in massing.tidy([low, part([12, 0, 17, 6], "flat", 11.0)])] == [5.0, 11.0], "a tower was cut off"
    assert len(massing.tidy([low, part([20, 0, 23, 3], "flat", 6.0)])) == 1 and len(massing.tidy([part([0, 0, 3, 3], "flat", 3.0)])) == 1

    # Over a sloping roof a wall begins where that is lowest, and its windows where it is highest. No sky shows between them.
    both = [part([0, 0, 8, 6], "flat", 9.0), part([0, 6, 8, 12], "shed", 3.0, 3.0, 0)]
    assert [(low, above) for side, _, _, low, above in exposed(both, 0) if side == 0] == [(approx(3.0), approx(6.0))]
    dress({"houses": [dict(id="slope", at=[0.0, 0.0], yaw=0.0, parts=both)]}, STYLES, work / "houses-c")
    index = json.loads((work / "houses-c/index.json").read_text())
    rows = np.fromfile(work / "houses-c/records.bin", "<f4").reshape(-1, FIELDS)
    rows = [r for s in index["sections"] for r in rows[s["strips"][0]:s["strips"][0] + s["strips"][1]] if r[10] > 0.9 and abs(r[11] - 6) < 0.01]
    assert min(r[7] for r in rows) < 3.1 and all(r[7] >= 5.9 for r in rows if index["kinds"][int(r[12])] == "window"), "a hole over the low end, or a window behind the roof"

    # A roof that climbs away from the wall is lowest at the wall itself. And each wall is made once from its lowest to its highest place, without a gap.
    climbs = [both[0], part([0, 6, 8, 12], "shed", 3.0, 3.0, 1)]
    assert [(low, above) for side, _, _, low, above in exposed(climbs, 0) if side == 0] == [(approx(3.0), approx(3.0))]
    under = [part([0, 0, 8, 6], "flat", 5.0), part([0, 6, 8, 12], "shed", 2.0, 2.6, 0)]
    whole({"houses": [dict(id=str(i), at=[40.0 * i, 0.0], yaw=0.3 * i, parts=parts) for i, parts in enumerate((both, climbs, under))]}, STYLES, work / "houses-e")
    whole(said, STYLES, work / "houses-e")

    # The two sides of a street are two rows, each with its own wall. On a bend nothing of a house comes nearer than was asked for. And there may be nothing at all.
    way = np.arange(0, 40, 0.1)
    x, z = (np.concatenate(v) for v in zip(*[(way, np.full(len(way), far)) for far in (4.0, 4.1, -4.0, -4.1)]))
    none = (np.zeros(0), np.zeros(0), np.zeros(0))
    two = massing.edges({"line": [[0, 0], [40, 0]], "edges": {"within": [2, 6]}}, [], x, z, np.full(len(x), 1.8), none)
    assert sorted(round(np.sign(one["from"][1])) for one in two) == [-1, 1] and all(abs(one["from"][0] - one["to"][0]) > 30 for one in two), two
    bend, wide = LineString([(-10, 0), (0, 4), (10, 0)]), dict(id="wide", at=[0.0, 9.0], yaw=0.0, parts=[part([-8, -3, 8, 3], "flat", 5.0)])
    (moved,), _ = massing.fitted({"clear": 4.0}, bend, [wide], [])
    assert bend.distance(Polygon(massing.corners(moved, moved["parts"][0]))) > 3.98 and moved["moved"] > 1.0, moved
    # In a corner of two streets it is kept from both, and where there is no room it is not built.
    corner, near = LineString([(-40, 0), (0, 0), (0, 40)]), dict(id="corner", at=[-12.0, 5.0], yaw=0.0, parts=[part([-8.5, -2, 8.5, 2], "flat", 5.0)])
    (moved,), _ = massing.fitted({"clear": 4.0}, corner, [near], [])
    assert corner.distance(Polygon(massing.corners(moved, moved["parts"][0]))) > 3.98 and moved["moved"] < 2.0, moved
    assert massing.fitted({"clear": 4.0}, LineString([(-40, 0), (0, 0), (0, 10), (-40, 10)]), [near], []) == ([], []), "a house where there is no room"
    assert dress({"houses": [], "edges": []}, STYLES, work / "houses-none")["records"] == 0

    # A door behind a hedge that was seen is no door, and a wall beside falling ground goes down as far as asked.
    single = dict(id="hedged", at=[0.0, 0.0], yaw=0.0, parts=[part([-5, -5, 5, 5], "flat", 3.0)])
    count = lambda edges, styles=STYLES: (dress({"houses": [single], "edges": edges}, styles, work / "houses-d"), len(json.loads((work / "houses-d/doors.json").read_text())))[1]
    assert count([]) == 2 and count([{"from": [-6, 6.5], "to": [6, 6.5], "high": 1.8, "green": True}]) == 0, "a door behind a hedge"
    deep = {**STYLES, "styles": {**STYLES["styles"], "house": {**STYLES["styles"]["house"], "foot": 3.0}}}
    count([], deep)
    lowest = np.fromfile(work / "houses-d/records.bin", "<f4").reshape(-1, FIELDS)
    assert (lowest[:, 7] < -2.9).sum() >= 3, "a wall that ends in the air"

    # A wall too short for its row asks for another one, which counts once. Nobody stoops at a door.
    walls, luck = Walls(STYLES, STYLES["kinds"]), random.Random(1)
    row = {"repeat": [["garage", 5.0], ["door", 1.6]], "plain": "wall", "short": [{"from": 3.0, "repeat": [["garage", 3.4]], "plain": "wall"}, {"from": 1.2, "repeat": [["door", 1.4]], "plain": "wall"}]}
    for wide, high, kept in ((3.6, 2.9, "garage"), (3.6, 2.3, "wall"), (1.5, 2.9, "door"), (1.5, 2.3, "low door"), (1.5, 2.1, "wall")):
        walls.most, walls.spent, walls.high = {"garage": 1, "door": 1}, {}, high
        assert [k for k, _ in walls.layout(row, wide, luck)] == [kept], f"{wide} by {high} m is not a {kept}"
        if kept != "wall": assert [k for k, _ in walls.layout(row, wide, luck)] == ["wall"], "a second one"

    # A village: the street climbs one in twenty and lies askew, roofs are steep, and one house is on no map.
    way = np.array([math.cos(0.5), math.sin(0.5)])
    line = [[0, 0], (way * 100).tolist()]
    side = np.array([-way[1], way[0]])
    yaw = math.atan2(-way[1], way[0]) + math.pi
    place = lambda s, far: (way * s + side * far).round(3).tolist()
    row = [dict(id=1, at=place(20, 16), yaw=yaw, parts=[part([-5, -6, 5, 6], "gable", 4.5, 4.0, 1)]),
           dict(id=2, at=place(45, 18), yaw=yaw, parts=[part([-9, -6, 9, 6], "hip", 5.5, 3.5, 0)]),
           dict(id="new", at=place(75, 17), yaw=yaw, parts=[part([-6, -5, 6, 5], "flat", 7.0)])]
    np.savez(work / "houses/b.npz", **scan(line, row, dice, rise=0.05))
    said = massing.make({"points": "b.npz", "outlines": [dict(id=h["id"], ring=outline(h)) for h in row[:2]], "line": line, "new": {"within": [6, 40], "least": 30}}, work / "houses")
    assert len(said["houses"]) == 3 and sum(bool(h.get("new")) for h in said["houses"]) == 1 and "edges" not in said, [h["id"] for h in said["houses"]]
    for true, h in zip(row, said["houses"]):
        off, wrong = agree(true, h, dice)
        assert off < 0.3 and wrong < 0.2, (true["id"], off, wrong)
        assert all("yard" not in p for p in h["parts"])
    assert said["houses"][0]["parts"][0]["roof"] == "gable" and any(p["roof"] == "hip" for p in said["houses"][1]["parts"]), said["houses"][:2]
    dress(said, STYLES, work / "houses-b")
    whole(said, STYLES, work / "houses-e")
    (work / "houses-b.json").write_text(json.dumps(said))
    check_dress(work / "houses-b", said, STYLES)
    print("PASS houses from two surveys")


if __name__ == "__main__": main(sys.argv[1])
