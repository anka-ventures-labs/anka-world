"""Water that falls, on two invented cliffs: python3 tests/falls.py FOLDER

A thread that leaves its edge and lands on a sloping beach, its heights out of a survey, and a curtain that slides over a bulge of rock into a lake. Both against what Newton says of them.
tests/anka_falls.gd draws and hears the same two. No real place is in here.
"""
import contextlib
import io
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.landscape import falls  # noqa: E402
from tools.landscape import growth  # noqa: E402
from tools.streets.town import Plane  # noqa: E402

BOX = [10.0, 20.0, 10.01, 20.01]
PLANE = Plane(10.005, 20.005)
away = lambda x, z: [PLANE.lat - z / PLANE.north, PLANE.lon + x / PLANE.east]


def thread(x, z):
    """A wall 26 metres high that overhangs nothing, and a beach that falls away from it to the west by one in ten."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return np.where(x > 0, 30.0, 4.0 + np.minimum(x, 0) * 0.1)


def curtain(x, z):
    """A cliff that leans back by 60 degrees half way down for eight metres, and a lake whose floor lies at 90."""
    z = np.asarray(z, float) + 0 * np.asarray(x, float)
    return np.interp(z, [0, 0.3, 5.0, 5.3], [120.0, 108.0, 100.0, 90.0])


def survey(where, spots):
    """Points on the ground and on a bush over it."""
    dice, rows = np.random.default_rng(3), []
    for cx, cz in spots:
        x, z = cx + dice.uniform(-6, 6, 900), cz + dice.uniform(-6, 6, 900)
        rows.append(np.c_[x, z, where(x, z), np.full(900, 2)])
        rows.append(np.c_[x[:300], z[:300], where(x[:300], z[:300]) + 3, np.full(300, 5)])
    x, z, y, kind = np.concatenate(rows).T
    lat, lon = away(x, z)
    return {"lat": lat, "lon": lon, "z": y, "kind": kind.astype(int)}


REAL = falls.Ground


def grid(cell, y):
    """A ground as the game has it."""
    out = REAL.__new__(REAL)
    out.what, out.y = {"x": 0.0, "z": 0.0, "cell": cell}, np.array(y, float)
    return out


def make(work, name, where, plan):
    here = work / name
    (here / "map").mkdir(parents=True)
    (here / "map/map.json").write_text(json.dumps({"box": BOX}))
    (here / "plan.json").write_text(json.dumps({"map": "map", "town": "town", **plan}))
    falls.Ground = lambda town: where
    said = io.StringIO()
    with contextlib.redirect_stdout(said): falls.main(here / "plan.json", here / "falls.json")
    return json.loads((here / "falls.json").read_text())["falls"], said.getvalue()


def refused(plan, points, word): refuse(lambda: falls.heights(plan, points, PLANE), word)


def refuse(what, word):
    try: what()
    except SystemExit as e: assert word in str(e), e
    else: raise AssertionError(f"nobody minds: {word}")


def judge(fall, flow, level=-math.inf):
    path = np.array(fall["path"])
    assert (np.diff(path[:, 1]) < 0.01).all() and (np.diff(path[:, 3]) > 0).all(), "water falls up, or back in time"
    assert np.linalg.norm(np.diff(path[:, :3], axis=0), axis=1).max() < 0.7, "the strip has long pieces"
    # As much water passes every height: thickness by breadth by speed. Density is three halves of the thickness of drops over their size.
    speed = np.linalg.norm(np.gradient(path[:, :3], path[:, 3], axis=0), axis=1)
    passes = path[:, 5] * 0.005 / 1.5 * path[:, 4] * speed
    # Not where it turns over the edge or hits a rock, between two points of the strip.
    steep = np.diff(path[:, 1]) / np.linalg.norm(np.diff(path[:, :3], axis=0), axis=1)
    whole = ~ndimage.binary_dilation(np.r_[0, np.abs(np.diff(steep)) > 0.03, 0], iterations=2)
    whole[:3] = whole[-3:] = False
    assert whole.sum() > 25 and np.abs(passes[whole] / flow - 1).max() < 0.06, ("water is lost on the way", passes / flow)
    run = np.array(fall["run"])
    if len(run): assert np.hypot(*(run[0] - path[-1, :3])[[0, 2]]) < 0.01 and (np.diff(run[:, 1]) < 0.02).all(), "what runs off begins elsewhere or climbs"
    return path, run


def main(work):
    work = Path(work) / "falls"
    spots = [(1.0, 0.0), (-2.5, 0.0)]
    np.savez(work.parent / "falls_points.npz", **survey(thread, spots))
    one = {"id": "thread", "lip": away(1.0, 0), "foot": away(-2.5, 0), "wide": [0.6, 0.6, 1.0], "flow": 0.05}
    rows, said = make(work, "thread", thread, {"points": "../../falls_points.npz", "falls": [{**one}]})
    path, run = judge(rows[0], 0.05)
    drop = rows[0]["drop"]
    assert abs(path[0, 1] - 30) < 0.2 and abs(path[-1, 1] - 3.8) < 0.3 and abs(drop - 26.2) < 0.5 and "26." in said, (rows[0]["drop"], said)
    # Nothing holds it: it lands where it was seen to land, after the time that a stone needs.
    assert abs(path[-1, 3] - math.sqrt(2 * drop / 9.81)) < 0.12 and path[0, 3] < 0 and np.hypot(path[-1, 0] + 2.5, path[-1, 2]) < 0.15, ("it falls otherwise than a stone", path[-1])
    half = path[np.abs(path[:, 1] - (30 - drop / 2)).argmin()]
    assert abs(half[3] / path[-1, 3] - math.sqrt(0.5)) < 0.04, "as fast above as below"
    assert path[0, 5] > 5 * path[-1, 5] and abs(path[-1, 4] - 1.0) < 0.01, "it does not thin out"
    assert abs(rows[0]["pool"] - (0.75 + 0.06 * drop)) < 0.1 and len(run) > 50 and run[-1, 0] < -30 and abs(run[-1, 2]) < 0.5, "it does not run down the beach"

    broad = {"id": "curtain", "lip": [*away(3, 0.05), 120.0], "foot": [*away(3, 7.8), 95.0], "wide": [18, 22], "flow": 12.0, "pool": 6.0}
    rows, _ = make(work, "curtain", curtain, {"level": 95.0, "falls": [broad]})
    path, run = judge(rows[0], 12.0)
    assert not len(run) and abs(path[-1, 1] - 95) < 0.15 and rows[0]["pool"] == 6.0, "it goes on below the lake"
    # Rock carries it: never in it, some of the way close on it, and later down than a stone.
    over = path[:, 1] - np.maximum(curtain(path[:, 0], path[:, 2]), 95 - falls.FILM)
    assert abs(path[-1, 2] - 7.8) < 0.1, ("it misses the foot that was measured", path[-1])
    assert over.min() > -0.3 and (over[5:-5] < 0.3).sum() >= 5, ("it falls through the rock or past it", over)
    assert path[-1, 3] > math.sqrt(2 * 25 / 9.81) + 0.1 and abs(path[:, 0] - 3).max() < 0.01, "rock does not hold it up"

    # A little nearer to the rock no slow water comes down, since the bulge throws it over that. Faster water flies there.
    path = falls.fallen(np.array([3.0, 120, 0.05]), np.array([3.0, 95, 7]), curtain, 95.0)
    assert abs(path[-1, 2] - 7) < 0.02 and 3 < path[0, 4] < 3.2, ("a foot that can be reached is missed", path[0], path[-1])

    # What cannot be reckoned is said.
    points = survey(thread, [(6.0, 0.0)])
    refused(one, None, "how high is its lip")
    refused(one, points, "no survey of the ground at its foot")
    lost = lambda lip, foot, where: refuse(lambda: falls.fallen(np.array(lip, float), np.array(foot, float), where), "no water gets from its lip")
    # Ground as high as the lip all over, a lip that hides below the ground that is drawn, a ledge that nothing leaves in time.
    lost((0, 25, 0), (0, 0, 0), lambda x, z: 25.0 + 0 * np.asarray(x, float))
    lost((0, 25, 0), (6, 0, 0), lambda x, z: 25.0 + 0 * np.asarray(x, float))
    lost((0, 25, 0), (18, 0, 0), lambda x, z: np.where(np.asarray(x, float) < 16, 7.0, 0.0))
    # The foot is six metres over all ground that there is.
    lost((0, 10, 0), (3, 6, 0), lambda x, z: 0 * np.asarray(x, float))
    # Fast enough for no fall here: nobody goes beyond the fastest.
    lost((0, 10, 0), (13.0, 0, 0), lambda x, z: 0 * np.asarray(x, float))
    near_ = falls.fallen(np.array([0.0, 10, 0]), np.array([11.6, 0, 0]), lambda x, z: 0 * np.asarray(x, float))
    assert near_[0, 4] <= falls.FASTEST and abs(near_[-1, 0] - 11.6) < 0.5, near_[-1]
    # Ledge after ledge: only a narrow band of speeds comes to the foot, between two that were tried.
    steps = grid(1.0, [[20, 20, 19.8, 17.5, 17.5, 12.4, 12.4, 10.3, 10.1, 8, 8, 8] + [0] * 20] * 3)
    path = falls.fallen(np.array([0.0, 20, 1]), np.array([24.85, 0, 1]), steps)
    assert abs(path[-1, 0] - 24.85) < 0.1, ("a foot that a narrow band of speeds comes to is missed", path[-1])
    # A long level bed before the edge takes slow water longer than anybody waits. It does not land by itself then.
    bed = lambda x, z: np.interp(np.asarray(x, float), [10, 10.5], [25.0, 0.0])
    ends = falls.flown(np.array([0.0, 25, 0]), np.array([10.5, 0, 0]), np.array([1.0, 0]), np.array([0.35, 1.0]), bed, -math.inf)[0]
    assert np.isnan(ends[0]) and ends[1] > 10.5, ("what never lands has a place where it does", ends)
    path = falls.fallen(np.array([0.0, 25, 0]), np.array([10.5, 0, 0]), bed)
    assert (np.diff(path[:, 1]) > -0.4).all() and path[-1, 3] < 2.6, ("it is moved to the ground", path[-3:])
    # A slope of four in five is no edge, and water gets faster on it. Time begins there.
    path = falls.fallen(np.array([0.0, 8, 0]), np.array([13.1, 0, 0]), lambda x, z: np.interp(np.asarray(x, float), [3, 13], [8.0, 0.0]))
    assert abs(path[np.abs(path[:, 3]).argmin(), 0] - 3) < 0.3 and path[0, 3] < -0.3, ("the way to the slope counts as falling", path[0])
    # Straight down is straight down.
    down = falls.fallen(np.array([0.0, 25, 0]), np.array([0.0, 0, 0]), lambda x, z: 0 * np.asarray(x, float))
    assert np.abs(down[:, [0, 2]]).max() < 0.01 and abs(down[-1, 3] - math.sqrt(50 / 9.81)) < 0.05, ("it does not fall straight down", down[-1])

    # Rock is where it is drawn: on planes between the points of a survey, and not on the bent sheet between them.
    rock = grid(2.0, [[10, 10], [10, 0]])
    assert float(rock([1.0], [1.0])[0]) == 10 and abs(float(rock([1.5], [1.5])[0]) - 5) < 1e-9 and abs(float(rock([0.5], [1.0])[0]) - 10) < 1e-9
    path = falls.fallen(np.array([0.0, 10, 0]), np.array([2.0, 0, 2]), rock)
    assert (path[:, 1] - rock(path[:, 0], path[:, 2])).min() > 0, "water in the rock"
    # Down a steep face it never leaves the rock, and time begins at the edge of that all the same. All of the water passes, slow or fast.
    face = grid(2.0, [[10, 10, 10, 0, 0]] * 5)
    path = falls.fallen(np.array([0.0, 9, 4]), np.array([6.1, 0, 4]), face)
    edge = path[np.abs(path[:, 3]).argmin()]
    assert abs(edge[0] - 4) < 0.6 and path[-1, 3] < 3, ("the time begins elsewhere than at the edge", edge, path[-1])
    (work / "face/map").mkdir(parents=True)
    (work / "face/map/map.json").write_text(json.dumps({"box": BOX}))
    falls.Ground = lambda town: lambda x, z: face(x, np.asarray(z, float) + 4)
    plan = {"map": "map", "town": "town", "falls": [{"id": "face", "lip": [*away(0, 0), 9.0], "foot": [*away(6.1, 0), 0.0], "wide": [1, 2, 3], "flow": 0.4}]}
    with contextlib.redirect_stdout(io.StringIO()): path = np.array(falls.falls(plan, work / "face")["falls"][0]["path"])
    middle = np.abs(path[:, 1] - (path[0, 1] + path[-1, 1]) / 2).argmin()
    assert abs(path[middle, 4] - 2 + 2 * ((path[0, 1] - path[middle, 1]) / (path[0, 1] - path[-1, 1]) - 0.5) * -1) < 0.01, ("breadth goes by the way and not by the height", path[middle])
    slow = (path[:, 0] > 0.8) & (path[:, 0] < 3)
    speed = np.hypot(np.gradient(path[:, 0]), np.gradient(path[:, 1])) / np.gradient(path[:, 3])
    assert slow.sum() > 2 and np.abs((path[:, 5] * 0.005 / 1.5 * path[:, 4] * speed)[slow] / 0.4 - 1).max() < 0.05, "slow water has lost some"

    # So does the strip, which has fewer points: it bends where the rock does.
    fine = np.concatenate([np.linspace(a, b, 20) for a, b in zip(path[:-1, :2], path[1:, :2])])
    assert (fine[:, 1] - face(fine[:, 0], np.full(len(fine), 4.0))).min() > 0, "the strip cuts the edge"
    # A hand's breadth of water is water.
    falls.Ground = lambda town: lambda x, z: np.where(np.asarray(x, float) < 1, 9.0, -0.1)
    with contextlib.redirect_stdout(io.StringIO()): row = falls.falls({**plan, "level": 0.0, "falls": [{**plan["falls"][0], "foot": [*away(4, 0), 0.0]}]}, work / "face")["falls"][0]
    assert row["in_water"] and row["path"][-1][1] == 0 and row["run"] == [], ("it lands below the water", row["path"][-1])

    # It runs into a hollow and stays there.
    hollow = grid(2.0, [[2, 0, 2, 4]] * 4)
    run = np.array(falls.running(np.array([0.1, 2, 2]), hollow, -math.inf))
    assert abs(run[-1, 0] - 2) < 0.5 and len(run) < 8 and (np.diff(run[:, 1]) < 0).all(), ("it climbs out of a hollow", run)

    # A second fall asks the survey again, and what is known is not asked for twice.
    from tools.measuring import lidar
    asked, honest = [], lidar.fetch
    lidar.fetch = lambda survey_, boxes: asked.append(len(boxes)) or survey(thread, [plane_(b) for b in boxes])
    plane_ = lambda b: (((b[0] + b[2]) / 2 - PLANE.lon) * PLANE.east, (PLANE.lat - (b[1] + b[3]) / 2) * PLANE.north)
    here = {"points": "later.npz", "survey": "nowhere", "falls": [one]}
    two = {**here, "falls": [one, {**one, "id": "second", "lip": away(1.0, 100), "foot": away(-2.5, 100)}]}
    falls.survey(here, work, PLANE), falls.survey(here, work, PLANE), falls.heights(two["falls"][1], falls.survey(two, work, PLANE), PLANE), falls.survey(two, work, PLANE)
    # One that is moved a little is still known, and one at the edge of what was asked for is not, whatever points lie there.
    aside = lambda d: {**here, "falls": [{**one, "foot": away(-2.5 - d, 0)}]}
    falls.survey(aside(5.0), work, PLANE), falls.survey(aside(7.0), work, PLANE)
    lidar.fetch = honest
    assert asked == [2, 4, 2], ("the survey is asked at the wrong times", asked)

    began = time.monotonic()
    growth.around([[*p, 6.0] for p in np.random.default_rng(1).uniform(0, 6000, (400, 2))], (0, 0), 2.0, (3000, 3000))
    assert time.monotonic() - began < 3, "each round place looks at the whole map"
    # Round places are the same whether one looks at the whole map or only near them.
    dice = np.random.default_rng(4)
    circles = [[*dice.uniform(-30, 130, 2), dice.uniform(0.5, 25)] for _ in range(40)]
    x, z = np.meshgrid(np.arange(50) * 2.0 + 3, np.arange(60) * 2.0 - 7)
    for more in (0.0, 2.3):
        whole = np.any([np.hypot(x - a, z - b) < far + more for a, b, far in circles], 0)
        assert (growth.around(circles, (3, -7), 2.0, x.shape, more) == whole).all() and 0 < whole.sum() < whole.size, "a part of a round place is missing"

    (work / "bad").mkdir()
    try: make(work / "bad", "up", thread, {"falls": [{**broad, "lip": [*away(1, 0), 3.0], "foot": [*away(-3, 0), 9.0]}]})
    except SystemExit as e: assert "no higher than its foot" in str(e)
    else: raise AssertionError("water falls up")

    # Plants keep out of all of it.
    spots = growth.wet(json.loads((work / "thread/falls.json").read_text())["falls"])
    keep = lambda x, z: any(math.hypot(x - a, z - b) < far for a, b, far in spots)
    assert keep(0, 0) and keep(-2.5, 2.5) and keep(-20, 1.0) and not keep(-2.5, 5.5) and not keep(-20, 5.0) and not keep(4, 0), "bushes stand in the water, or nowhere near it"
    print("PASS a thread onto a beach and a curtain into a lake")


if __name__ == "__main__": main(sys.argv[1])
