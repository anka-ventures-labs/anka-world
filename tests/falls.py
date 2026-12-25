"""Water that falls, on two invented cliffs: python3 tests/falls.py FOLDER

A thread that leaves its edge and lands on a sloping beach, its heights out of a survey, and a curtain that slides over a bulge of rock into a lake. Both against what Newton says of them.
tests/anka_falls.gd draws and hears the same two. No real place is in here.
"""
import contextlib
import io
import json
import math
import sys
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


def make(work, name, where, plan):
    here = work / name
    (here / "map").mkdir(parents=True)
    (here / "map/map.json").write_text(json.dumps({"box": BOX}))
    (here / "plan.json").write_text(json.dumps({"map": "map", "town": "town", **plan}))
    falls.Ground = lambda town: where
    said = io.StringIO()
    with contextlib.redirect_stdout(said): falls.main(here / "plan.json", here / "falls.json")
    return json.loads((here / "falls.json").read_text())["falls"], said.getvalue()


def refused(plan, points, word):
    try: falls.heights(plan, points, PLANE)
    except SystemExit as e: assert word in str(e), e
    else: raise AssertionError(f"nobody minds: {word}")


def judge(fall, flow, level=-math.inf):
    path = np.array(fall["path"])
    assert (np.diff(path[:, 1]) < 0.01).all() and (np.diff(path[:, 3]) > 0).all(), "water falls up, or back in time"
    assert np.linalg.norm(np.diff(path[:, :3], axis=0), axis=1).max() < 0.7, "the strip has long pieces"
    # As much water passes every height: thickness by breadth by speed. Density is three halves of the thickness of drops over their size.
    speed = np.linalg.norm(np.gradient(path[:, :3], axis=0), axis=1) / np.gradient(path[:, 3])
    passes = path[:, 5] * 0.005 / 1.5 * path[:, 4] * speed
    # Not where it turns over the edge, between two points of the strip.
    bent = np.r_[0, np.abs(np.diff(path[:, 1], 2)), 0] > 0.05
    whole = ~ndimage.binary_dilation(bent, iterations=2)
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

    broad = {"id": "curtain", "lip": [*away(3, 0.05), 120.0], "foot": [*away(3, 7), 95.0], "wide": [18, 22], "flow": 12.0, "pool": 6.0}
    rows, _ = make(work, "curtain", curtain, {"level": 95.0, "falls": [broad]})
    path, run = judge(rows[0], 12.0)
    assert not len(run) and abs(path[-1, 1] - 95) < 0.15 and rows[0]["pool"] == 6.0, "it goes on below the lake"
    # Rock carries it: never in it, some of the way close on it, and later down than a stone.
    over = path[:, 1] - np.maximum(curtain(path[:, 0], path[:, 2]), 95 - falls.FILM)
    assert over.min() > -0.3 and (over[5:-5] < 0.3).sum() >= 5, ("it falls through the rock or past it", over)
    assert path[-1, 3] > math.sqrt(2 * 25 / 9.81) + 0.1 and abs(path[:, 0] - 3).max() < 0.01, "rock does not hold it up"

    # What cannot be reckoned is said.
    points = survey(thread, [(6.0, 0.0)])
    refused(one, None, "how high is its lip")
    refused(one, points, "no survey of the ground at its foot")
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
