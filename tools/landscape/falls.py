"""Water that falls over an edge, for water/fall.gd and audio/fall_sound.gd: python3 -m tools.landscape.falls PLAN.json OUT.json

Where it leaves the rock and where it lands comes from a survey or from whoever looked it up. The way between is reckoned: free water falls as everything does, and what meets the drawn
ground on its way slides down that. How dense it looks follows from how much of it there is.

  map      the folder with map.json, whose `box` says where zero lies
  town     the folder of the streets, with the ground as it is drawn
  points   a file of tools/measuring/lidar.py around the falls, for those that do not say how high they are
  survey   its address there. If there is no such file yet it is fetched from here
  level    height of the sea, or none
  falls    [{
    id     its name
    lip    [lat, lon] in the bed of the water a step before it falls, or [lat, lon, height]
    foot   the same where it lands. It leaves its bed as fast as takes it there
    wide   metres across: [at the lip, at the foot], or as many as were measured at equal parts of its height
    flow   cubic metres a second
    grain  metres that its drops measure, 0.005. Big rain has that, and falling water breaks up until it has it
    pool   metres from the foot to the edge of the white ring, or none: beyond the fall by a sixteenth of its height, as at McWay Falls
    about  what is measured, what is guessed}]

OUT.json has "falls": [{id, drop, flow, pool, path: [[x, y, z, seconds, metres across, density], ...], run: [[x, y, z], ...]}]. The seconds begin at the edge, so in its bed they are below 0. `density` is the optical depth of its drops: light that goes
straight through is e to the minus that. `run` is where the water goes from the foot, down the drawn ground, until that is level or below the sea. Needs numpy.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from ..houses.scattered import Ground
from ..streets.town import Plane

G = 9.81
STEP = 0.01          # seconds
FILM = 0.12          # metres over the drawn ground, for water that slides on it
RUB = 0.35           # of the weight on a slope is lost on wet rock
SLOWEST, FASTEST = 0.3, 8.0
APART = 0.6          # metres between two points of the path


def heights(fall, points, plane):
    """[x, y, z] of its lip and its foot."""
    out = []
    for name, near, share in (("lip", 1.2, 20), ("foot", 2.0, 50)):
        lat, lon, *y = fall[name]
        x, z = (lon - plane.lon) * plane.east, (plane.lat - lat) * plane.north
        if not y:
            if points is None: raise SystemExit(f"{fall['id']}: how high is its {name}? Say so, or give points")
            at = np.c_[(points["lon"] - plane.lon) * plane.east, (plane.lat - points["lat"]) * plane.north]
            # Beside the edge lie its cheeks and below it the wall. The bed is the lowest within a step, and the ground at the foot is what most of it is.
            here = (points["kind"] == 2) & (np.hypot(*(at - [x, z]).T) < near)
            if here.sum() < 4: raise SystemExit(f"{fall['id']}: no survey of the ground at its {name}")
            y = [float(np.percentile(points["z"][here], share))]
        out.append([x, y[0], z])
    return np.array(out)


def fallen(lip, foot, ground, level=-math.inf):
    """The way from the lip to the ground: [[x, y, z, seconds, metres a second], ...], a point every STEP. It leaves the lip as fast as takes it to its foot."""
    way = foot[[0, 2]] - lip[[0, 2]]
    far = float(np.hypot(*way))
    way = way / far if far > 0.05 else np.array([1.0, 0.0])
    lands = lambda path: float((path[-1, [0, 2]] - lip[[0, 2]]) @ way) - far
    slow, fast = SLOWEST, FASTEST
    best = leaves(lip, foot, way, slow, ground, level)
    if lands(best) >= 0: return best
    for _ in range(9):
        middle = (slow + fast) / 2
        path = leaves(lip, foot, way, middle, ground, level)
        if abs(lands(path)) < abs(lands(best)): best = path
        if lands(path) < 0: slow = middle
        else: fast = middle
    return best


def leaves(lip, foot, way, begins, ground, level):
    """The same, if it `begins` with so many metres a second."""
    high = max(lip[1] - foot[1], 0.1)
    floor = lambda x, z: max(float(ground([x], [z])[0]) + FILM, level)
    speed = np.array([begins, 0.0])
    # A drawn edge may stand a little beside or over the real one. The water begins on what is drawn.
    at = np.array([0.0, max(lip[1], floor(lip[0], lip[2]))])
    out, t, over = [], 0.0, None
    while t < 60:
        x, z = lip[[0, 2]] + way * at[0]
        out.append([x, at[1], z, t, float(np.hypot(*speed))])
        speed[1] -= G * STEP
        at = at + speed * STEP
        x, z = lip[[0, 2]] + way * at[0]
        low = floor(x, z)
        if at[1] <= low:
            # What it has come over, close by: a step ahead may be the edge, and it is not over that yet.
            slope = (low - floor(*(np.array([x, z]) - way * 0.05))) / 0.05
            # Where it is flatter than one in two it has landed.
            if low <= level or (slope > -0.5 and at[1] - foot[1] < 0.35 * high): break
            along = np.array([1.0, slope]) / math.hypot(1.0, slope)
            # A bed that is nearly level keeps it as fast as it comes.
            speed = along * max(float(speed @ along) - (RUB * G * along[0] * STEP if slope < -RUB else 0.0), SLOWEST)
            at[1] = low
        elif over is None and at[1] > low + FILM: over = t
        t += STEP
    out.append([x, low, z, t + STEP, float(np.hypot(*speed))])
    out = np.array(out)
    # It is over the edge at 0.
    out[:, 3] -= over or 0.0
    return out


def spaced(way):
    """The same with a point every APART metres, the last one kept."""
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way[:, :3], axis=0), axis=1))]
    many = max(int(gone[-1] / APART), 2)
    at = np.linspace(0, gone[-1], many + 1)
    return np.column_stack([np.interp(at, gone, way[:, k]) for k in range(way.shape[1])]), at / gone[-1]


def running(foot, ground, level, most=80.0, step=0.5):
    """Down the drawn ground from here."""
    at, way, out = np.array(foot[[0, 2]], float), np.zeros(2), []
    for _ in range(int(most / step)):
        y = float(ground([at[0]], [at[1]])[0])
        out.append([float(at[0]), y, float(at[1])])
        if y < level - 0.3: break
        d = 1.0
        down = -np.array([float(ground([at[0] + d], [at[1]])[0] - ground([at[0] - d], [at[1]])[0]), float(ground([at[0]], [at[1] + d])[0] - ground([at[0]], [at[1] - d])[0])]) / (2 * d)
        if np.hypot(*down) < 0.004: break
        # Water has a will of its own, and a grid has steps.
        way = way * 0.7 + down / np.hypot(*down) * 0.3
        at = at + way / max(np.hypot(*way), 1e-6) * step
    return out if len(out) > 3 else []


def falls(plan, here):
    box = json.loads((here / plan["map"] / "map.json").read_text())["box"]
    plane = Plane((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    ground, level = Ground(here / plan["town"]), plan.get("level", -math.inf)
    points = None
    if any(len(f[k]) < 3 for f in plan["falls"] for k in ("lip", "foot")):
        file = here / plan["points"]
        if not file.is_file():
            from ..measuring import lidar
            lat, lon = (np.array([f[k][i] for f in plan["falls"] for k in ("lip", "foot")]) for i in (0, 1))
            boxes = [(o - 8 / plane.east, a - 8 / plane.north, o + 8 / plane.east, a + 8 / plane.north) for a, o in zip(lat, lon)]
            found = lidar.fetch(plan["survey"], boxes)
            file.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(file, **found)
        points = np.load(file)
    out = []
    for fall in plan["falls"]:
        lip, foot = heights(fall, points, plane)
        if not lip[1] > foot[1] + 0.5: raise SystemExit(f"{fall['id']}: its lip at {lip[1]:.1f} m is no higher than its foot at {foot[1]:.1f}")
        way, part = spaced(fallen(lip, foot, ground, level))
        wide = np.interp(part, np.linspace(0, 1, len(fall["wide"])), fall["wide"])
        # All of the water passes every height: the faster it is and the broader, the thinner.
        thick = fall["flow"] / (wide * np.maximum(way[:, 4], 0.5))
        dense = 1.5 * thick / fall.get("grain", 0.005)
        drop = float(way[0, 1] - way[-1, 1])
        pool = fall.get("pool", 0.75 * float(wide[-1]) + 0.06 * drop)
        out.append({"id": fall["id"], "drop": round(drop, 2), "flow": fall["flow"], "pool": round(pool, 2),
                    "path": np.round(np.column_stack([way[:, :4], wide, dense]), 3).tolist(),
                    "run": np.round(running(way[-1, :3], ground, level), 2).tolist()})
        print(f"{fall['id']}: {drop:.1f} m in {way[-1, 3]:.1f} s, {lip[1]:.1f} to {foot[1]:.1f} m in the survey; density {dense[0]:.1f} at the lip and {dense[-1]:.1f} at the foot; runs on for {len(out[-1]['run']) / 2:.0f} m")
    return {"falls": out}


def main(plan, out):
    plan = Path(plan)
    said = falls(json.loads(plan.read_text()), plan.parent)
    Path(out).write_text(json.dumps(said, separators=(",", ":")) + "\n")


if __name__ == "__main__": main(*sys.argv[1:3])
