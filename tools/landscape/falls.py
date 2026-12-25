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
    wide   metres across: [at the lip, at the foot], or as many as were measured at equal steps down
    flow   cubic metres a second
    grain  metres that its drops measure, 0.005. Big rain has that, and falling water breaks up until it has it
    pool   metres from the foot to the edge of the white ring, or none: beyond the fall by a sixteenth of its height, as at McWay Falls
    about  what is measured, what is guessed}]

OUT.json has "falls": [{id, drop, flow, pool, in_water, path: [[x, y, z, seconds, metres across, density], ...], run: [[x, y, z], ...]}]. The seconds begin at the edge, so in its bed they are below 0. `density` is the optical depth of its drops: light that goes
straight through is e to the minus that. `run` is where the water goes from the foot, down the drawn ground, until that is level or below the sea. Needs numpy.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from ..houses.scattered import Ground as Surveyed
from ..streets.town import Plane

G = 9.81
STEP = 0.01          # seconds
FILM = 0.12          # metres over the drawn ground, for water that slides on it
RUB = 0.35           # of the weight on a slope is lost on wet rock
SLOWEST, FASTEST = 0.3, 8.0
TRIES = 41
LONGEST = 30.0       # seconds
APART = 0.6          # metres between two points of the path


class Ground(Surveyed):
    """The planes that the game draws between the heights, as height_at() in landscape/heights.gd has them."""

    def __call__(self, x, z):
        w, y = self.what, self.y
        u, v = (np.asarray(x, float) - w["x"]) / w["cell"], (np.asarray(z, float) - w["z"]) / w["cell"]
        i, j = np.clip(np.floor(u).astype(int), 0, y.shape[1] - 2), np.clip(np.floor(v).astype(int), 0, y.shape[0] - 2)
        u, v = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        a, b, c, d = y[j, i], y[j, i + 1], y[j + 1, i], y[j + 1, i + 1]
        return np.where(u + v <= 1, a + (b - a) * u + (c - a) * v, d + (c - d) * (1 - u) + (b - d) * (1 - v))


NEAR = {"lip": (1.2, 20), "foot": (2.0, 50)}


def spot(fall, name, plane): return (fall[name][1] - plane.lon) * plane.east, (plane.lat - fall[name][0]) * plane.north


def soil(points, at, near, plane):
    """Which points are ground within `near` metres."""
    x, z = (points["lon"] - plane.lon) * plane.east, (plane.lat - points["lat"]) * plane.north
    return (points["kind"] == 2) & (np.hypot(x - at[0], z - at[1]) < near)


def heights(fall, points, plane):
    """[x, y, z] of its lip and its foot."""
    out = []
    for name, (near, share) in NEAR.items():
        (x, z), y = spot(fall, name, plane), fall[name][2:]
        if not y:
            if points is None: raise SystemExit(f"{fall['id']}: how high is its {name}? Say so, or give points")
            # Beside the edge lie its cheeks and below it the wall. The bed is the lowest within a step, and the ground at the foot is what most of it is.
            here = soil(points, (x, z), near, plane)
            if here.sum() < 4: raise SystemExit(f"{fall['id']}: no survey of the ground at its {name}")
            y = [float(np.percentile(points["z"][here], share))]
        out.append([x, y[0], z])
    return np.array(out)


def fallen(lip, foot, ground, level=-math.inf, name="it"):
    """The way from the lip to the ground: [[x, y, z, seconds, metres a second], ...], a point every STEP. It leaves the lip as fast as takes it to its foot."""
    way = foot[[0, 2]] - lip[[0, 2]]
    far = float(np.hypot(*way))
    if far > 0.05: way = way / far
    else:
        # Straight down. If anything is in the way it goes where the ground does.
        d = np.array([float(ground([lip[0] + a], [lip[2] + b])[0]) for a, b in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))])
        way = np.array([d[1] - d[0], d[3] - d[2]])
        way = way / np.hypot(*way) if np.hypot(*way) > 1e-6 else np.array([1.0, 0.0])
    def miss(begins):
        path = leaves(lip, foot, way, begins, ground, level)
        return abs(float((path[-1, [0, 2]] - lip[[0, 2]]) @ way) - far), path
    # A ledge or a bulge may throw slower water farther, so all speeds are tried. Of several that hit, a creek has the slowest.
    speeds = np.linspace(0, FASTEST, TRIES)
    tried = [(*miss(v), v) for v in speeds]
    best, path = math.inf, None
    for k, (off, way_there, at) in enumerate(tried):
        if any(tried[n][0] < off for n in (k - 1, k + 1) if 0 <= n < TRIES): continue
        step = speeds[1]
        while step > 0.004 and off > 0.01:
            step /= 2
            for v in (at - step, at + step):
                now, other = miss(v) if v >= 0 else (math.inf, None)
                if now < off: off, way_there, at = now, other, v
        if off < best: best, path = off, way_there
        if best < 0.1: break
    high = lip[1] - foot[1]
    if best > 0.5 + 0.03 * high or path[-1, 1] - foot[1] > 0.35 * high or path[0, 1] - path[-1, 1] < 0.5 * high:
        raise SystemExit(f"{name}: no water gets from its lip to its foot over the ground that is drawn. It lands {best:.1f} m beside it, {path[-1, 1] - foot[1]:.1f} m over it. Look at the ground between them, or move one of them")
    return path


def leaves(lip, foot, way, begins, ground, level):
    """The same, if it `begins` with so many metres a second."""
    high = max(lip[1] - foot[1], 0.1)
    floor = lambda x, z: max(float(ground([x], [z])[0]) + FILM, level)
    speed = np.array([begins, 0.0])
    # A drawn edge may stand a little beside or over the real one. The water begins on what is drawn.
    at = np.array([0.0, max(lip[1], floor(lip[0], lip[2]))])
    out, t, over = [], 0.0, None
    while t < LONGEST:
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
            if slope < -1 and over is None: over = t
        elif over is None and at[1] > low + FILM: over = t
        t += STEP
    out.append([x, low, z, t + STEP, float(np.hypot(*speed))])
    out = np.array(out)
    # It is over the edge at 0: in the air, or on rock steeper than one in one.
    out[:, 3] -= over or 0.0
    return out


def spaced(way):
    """The same with a point every APART metres, the last one kept."""
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way[:, :3], axis=0), axis=1))]
    at = np.linspace(0, gone[-1], max(int(gone[-1] / APART), 2) + 1)
    return np.column_stack([np.interp(at, gone, way[:, k]) for k in range(way.shape[1])])


def running(foot, ground, level, most=80.0, step=0.5):
    """Down the drawn ground from here, as far as that goes down."""
    at, way, out, lowest = np.array(foot[[0, 2]], float), np.zeros(2), [], 0
    for _ in range(int(most / step)):
        y = float(ground([at[0]], [at[1]])[0])
        out.append([float(at[0]), y, float(at[1])])
        if y < out[lowest][1] - 0.001: lowest = len(out) - 1
        # It has come into a hollow and would climb out of it.
        elif y > out[lowest][1] + 0.05 or len(out) - lowest > 4: break
        if y < level - 0.3: break
        d = 1.0
        down = -np.array([float(ground([at[0] + d], [at[1]])[0] - ground([at[0] - d], [at[1]])[0]), float(ground([at[0]], [at[1] + d])[0] - ground([at[0]], [at[1] - d])[0])]) / (2 * d)
        if np.hypot(*down) < 0.004: break
        # Water has a will of its own, and a grid has steps.
        way = way * 0.7 + down / np.hypot(*down) * 0.3
        at = at + way / max(np.hypot(*way), 1e-6) * step
    out = out[:lowest + 1]
    return out if len(out) > 3 else []


def survey(plan, here, plane):
    """The points around those that do not say how high they are. They are fetched once, and again when one of them has none."""
    asked = [(f, name) for f in plan["falls"] for name in NEAR if len(f[name]) < 3]
    if not asked: return None
    file = here / plan["points"]
    if file.is_file():
        with np.load(file) as d: points = {k: d[k] for k in d.files}
        if all(soil(points, spot(f, name, plane), NEAR[name][0], plane).sum() >= 4 for f, name in asked): return points
    if "survey" not in plan: raise SystemExit(f"{plan['points']} has no points around all falls. Say which survey has them")
    from ..measuring import lidar
    boxes = [(f[name][1] - 8 / plane.east, f[name][0] - 8 / plane.north, f[name][1] + 8 / plane.east, f[name][0] + 8 / plane.north) for f, name in asked]
    points = lidar.fetch(plan["survey"], boxes)
    file.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(file, **points)
    return points


def falls(plan, here):
    box = json.loads((here / plan["map"] / "map.json").read_text())["box"]
    plane = Plane((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    ground, level = Ground(here / plan["town"]), plan.get("level")
    level = -math.inf if level is None else level
    points = survey(plan, here, plane)
    out = []
    for fall in plan["falls"]:
        lip, foot = heights(fall, points, plane)
        if not lip[1] > foot[1] + 0.5: raise SystemExit(f"{fall['id']}: its lip at {lip[1]:.1f} m is no higher than its foot at {foot[1]:.1f}")
        way = spaced(fallen(lip, foot, ground, level, fall["id"]))
        drop = float(way[0, 1] - way[-1, 1])
        wide = np.interp((way[0, 1] - way[:, 1]) / drop, np.linspace(0, 1, len(fall["wide"])), fall["wide"])
        # All of the water passes every height: the faster it is and the broader, the thinner.
        thick = fall["flow"] / (wide * np.maximum(way[:, 4], SLOWEST))
        dense = 1.5 * thick / fall.get("grain", 0.005)
        pool = fall.get("pool", 0.75 * float(wide[-1]) + 0.06 * drop)
        wet = float(ground([way[-1, 0]], [way[-1, 2]])[0]) + FILM <= level
        run = [] if wet else running(way[-1, :3], ground, level)
        out.append({"id": fall["id"], "drop": round(drop, 2), "flow": fall["flow"], "pool": round(pool, 2), "in_water": wet,
                    "path": np.round(np.column_stack([way[:, :4], wide, dense]), 3).tolist(), "run": np.round(run, 2).tolist()})
        print(f"{fall['id']}: {drop:.1f} m in {way[-1, 3]:.1f} s, {lip[1]:.1f} to {foot[1]:.1f} m in the survey; density {dense[0]:.1f} at the lip and {dense[-1]:.1f} at the foot; "
              + ("lands in water" if wet else f"runs on for {len(run) / 2:.0f} m"))
    return {"falls": out}


def main(plan, out):
    plan = Path(plan)
    said = falls(json.loads(plan.read_text()), plan.parent)
    Path(out).write_text(json.dumps(said, separators=(",", ":")) + "\n")


if __name__ == "__main__": main(*sys.argv[1:3])
