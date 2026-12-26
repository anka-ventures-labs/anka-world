"""How high plants stand, out of the points of a laser survey: python3 -m tools.measuring.canopy PLAN.json OUT.npz

Ready-made sheets of it ("3dep-lidar-hag") are quick, and ground.py reads them. They have a point every two metres, are often the older survey, and count from a ground of their own that is smoothed, so that
the foot of a bluff bears trees of twenty metres that are its own earth. Here every echo is measured from the ground right below it, on a grid as fine as you ask.

PLAN.json, all in the place's own metres, z to the south:
  survey   an address as lidar.py takes it
  frame    {"at": [lon, lat], "is": [x, z], "metres": [per degree east, per degree north]}, as in ground.py
  grid     {"at": [x, z], "step": 1, "size": [across, down]}, as in ground.py
  near     [[x, z], ...] and `reach` metres: only ground that near to this line is asked for. The rest knows nothing. Leave both out for the whole grid

Saves `height` in metres over the ground, 0 where nothing stands and where nobody looked; `ground`, what the survey calls ground, in its own datum, NaN where it was not asked; `echoes`, how many came back
from more than 1.5 m up; and `at` and `step`. tools/landscape/growth.py takes it as `high`. A house stands as high as a tree here. Nothing is said of what stands on the water: a survey knows no ground there.
It reads the survey in squares of 200 m and forgets the points of each, so a coast of four kilometres fits into a small computer. Needs numpy, scipy, laspy and lazrs.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage

if not __package__: sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.measuring import lidar  # noqa: E402

SQUARE = 200.0
HOLE = 25.0     # metres. Ground is carried on below a wood or a house this far from where some was seen
SOFT = 4        # times that carried-on ground is smoothed, over two cells to each side
LOW = 1.5       # metres from which on an echo is counted as a plant's
MOST = 90.0     # metres. What is higher is a bird, a cloud or a cable


def cell(v): return np.floor(v + 0.5).astype(int)     # not rint: a tie would go to the even one, and squares count from different ends


def surface(x, z, y, at, step, size, first=(0, 0)):
    """The lowest-lying half of the ground's echoes in each cell, and the cells between filled from around. NaN where none is near."""
    i, j = cell((x - at[0]) / step) - first[0], cell((z - at[1]) / step) - first[1]
    keep = (i >= 0) & (j >= 0) & (i < size[1]) & (j < size[0])
    nth, y = j[keep] * size[1] + i[keep], y[keep]
    many = np.bincount(nth, minlength=size[0] * size[1])
    out = np.full(size[0] * size[1], np.nan)
    if not len(y): return out.reshape(size)
    order = np.lexsort((y, nth))
    first = np.concatenate([[0], np.cumsum(many)[:-1]])
    has = many > 0
    out[has] = y[order][first[has] + (many[has] - 1) // 2]
    out = out.reshape(size)
    hole = ~np.isfinite(out)
    if not hole.any(): return out
    # Between far neighbours the ground runs straight from one to the other, not in steps.
    far, near = ndimage.distance_transform_edt(hole, return_indices=True)
    whole = out[tuple(near)]
    soft = whole
    for _ in range(SOFT):
        soft = np.where(hole, ndimage.uniform_filter(soft, 5), whole)
    out = np.where(hole, soft, out)
    out[far * step > HOLE] = np.nan
    return out


def above(x, z, y, kind, at, step, size, first=(0, 0)):
    """height, ground and echoes of a grid, or of the piece of it that begins at the column and row `first`, out of points. All pieces count from the same `at`, or an echo between two cells would be in both or in none."""
    fine = ~np.isin(kind, (7, 18))
    x, z, y, kind = x[fine], z[fine], y[fine], kind[fine]
    earth = kind == 2
    ground = surface(x[earth], z[earth], y[earth], at, step, size, first)
    known = np.isfinite(ground)
    flat = np.where(known, ground, 0.0)
    row, column = (z - at[1]) / step, (x - at[0]) / step
    where = [row - first[1], column - first[0]]
    inside = (where[0] >= 0) & (where[1] >= 0) & (where[0] <= size[0] - 1) & (where[1] <= size[1] - 1) & ~earth
    where = [w[inside] for w in where]
    # From the ground below the echo itself: on a bluff a cell is metres lower on one side than on the other.
    sure = ndimage.map_coordinates(known.astype("f4"), where, order=1) > 0.999
    up = y[inside] - ndimage.map_coordinates(flat, where, order=1)
    j, i = cell(row[inside]) - first[1], cell(column[inside]) - first[0]
    good = sure & (up < MOST)
    height, echoes = np.zeros(size), np.zeros(size, int)
    np.maximum.at(height, (j[good], i[good]), up[good])
    np.add.at(echoes, (j[good & (up > LOW)], i[good & (up > LOW)]), 1)
    return height, ground, echoes


def squares(plan):
    """[first column, first row, columns, rows] of every square that is asked for."""
    (x0, z0), step, (across, down) = plan["grid"]["at"], plan["grid"]["step"], plan["grid"]["size"]
    n = max(round(SQUARE / step), 1)
    line = np.array(plan["near"], float) if plan.get("near") else None
    if line is not None:
        # Points every few metres, so that a long straight piece is not missed.
        line = np.concatenate([np.linspace(a, b, max(int(np.hypot(*(b - a)) / 5), 1) + 1) for a, b in zip(line, line[1:])]) if len(line) > 1 else line
    out = []
    for j in range(0, down, n):
        for i in range(0, across, n):
            wide, deep = min(n, across - i), min(n, down - j)
            low = np.array([x0 + i * step, z0 + j * step])
            high = low + [(wide - 1) * step, (deep - 1) * step]
            if line is None or np.hypot(*(line - line.clip(low, high)).T).min() <= plan["reach"]: out.append((i, j, wide, deep))
    return out


def measure(plan, fetch=lidar.fetch, say=None):
    (lon, lat), (x1, z1), (east, north) = (plan["frame"][k] for k in ("at", "is", "metres"))
    (x0, z0), step, (across, down) = plan["grid"]["at"], plan["grid"]["step"], plan["grid"]["size"]
    height, ground, echoes = np.zeros((down, across), "f4"), np.full((down, across), np.nan, "f4"), np.zeros((down, across), "u2")
    todo = squares(plan)
    # A square looks as far beyond its edge as its ground may come from: twice what the smoothing reaches, since what is smoothed was carried on as well. Then it knows there what its neighbour knows.
    seam = int(np.ceil(HOLE / step)) + 4 * SOFT + 1

    def one(square):
        i, j, wide, deep = square
        at, size = (x0 + (i - seam) * step, z0 + (j - seam) * step), (deep + 2 * seam, wide + 2 * seam)
        a, b, c, d = at[0] - step, at[1] - step, at[0] + size[1] * step, at[1] + size[0] * step
        try: got = fetch(plan["survey"], [(lon + (a - x1) / east, lat - (d - z1) / north, lon + (c - x1) / east, lat - (b - z1) / north)])
        except SystemExit as no:
            # Out at sea.
            if "nothing in these boxes" not in str(no): raise
            return square, None
        if not (got["kind"] == 2).any(): return square, None
        x, z = x1 + (got["lon"] - lon) * east, z1 - (got["lat"] - lat) * north
        return square, [v[seam:seam + deep, seam:seam + wide] for v in above(x, z, np.asarray(got["z"], float), got["kind"], (x0, z0), step, size, (i - seam, j - seam))]

    with ThreadPoolExecutor(plan.get("workers", 2)) as pool:
        for n, ((i, j, wide, deep), made) in enumerate(pool.map(one, todo)):
            if made:
                here = np.s_[j:j + deep, i:i + wide]
                height[here], ground[here], echoes[here] = made[0], made[1], np.minimum(made[2], 65535)
            if say: say(n + 1, len(todo))
    return height, ground, echoes


def main(file, out):
    plan = json.loads(Path(file).read_text())
    say = lambda n, all_: print(f"\r{n} of {all_} squares", end="", file=sys.stderr, flush=True)
    height, ground, echoes = measure(plan, say=say)
    print(file=sys.stderr)
    seen = np.isfinite(ground)
    if not seen.any(): raise SystemExit("The survey knows no ground there")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, height=height, ground=ground, echoes=echoes, at=np.array(plan["grid"]["at"], float), step=np.float64(plan["grid"]["step"]))
    print(f"{out}: ground known on {seen.mean():.0%} of the grid, something over 3 m on {(height[seen] > 3).mean():.1%} of that, {height.max():.1f} m at most")


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    main(*sys.argv[1:])
