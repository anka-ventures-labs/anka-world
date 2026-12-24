"""Where the sea breaks, for audio/coast_sound.gd: python3 -m tools.landscape.shore PLAN.json OUT.json

The line between land and sea, out of the heights that are drawn, as a list of short pieces. Each says how long it is and how much of the swell reaches it.

  town     the folder of the streets, with town.json and land.bin
  level    height of the sea
  way      where the swell runs to, [x, z]
  reach    metres out to sea that have to be open for the swell to come in, 400
  step     metres to a side of the squares in which the line is drawn, 8. Finer, a shore has more bays than a wave can follow
  piece    metres to a side of the squares that make one piece, 24

OUT.json has "shore": [[x, z, metres, open], ...]. `open` is the share of the swell's energy that has a way in, from 0 to 1: a swell comes from all around its
direction, by the square of the cosine. Water that has no way to the edge of the map is a pond and does not break. Needs numpy and scipy.
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np
from scipy import ndimage

RAYS = np.radians(np.arange(-80, 81, 20))


def contour(share, side):
    """The line at a half through a field given in the middle of squares, as [x, z, length] of its pieces, straight within each four middles."""
    a, b, c, d = share[:-1, :-1], share[:-1, 1:], share[1:, 1:], share[1:, :-1]
    j, i = np.mgrid[:a.shape[0], :a.shape[1]] + 0.5
    ends, there = [], []
    # Where it crosses the four sides, north, east, south, west.
    for p, q, x, z, dx, dz in ((a, b, 0, 0, 1, 0), (b, c, 1, 0, 0, 1), (d, c, 0, 1, 1, 0), (a, d, 0, 0, 0, 1)):
        over = (p > 0.5) != (q > 0.5)
        t = np.where(over, (0.5 - p) / np.where(over, q - p, 1), 0)
        ends.append(np.stack([i + x + dx * t, j + z + dz * t], -1))
        there.append(over)
    there = np.array(there)
    out = []
    for m in range(4):
        for n in range(m + 1, 4):
            only = there[m] & there[n] & (there.sum(0) == 2)
            # Four crossings are two lines past two corners.
            if (m, n) in ((0, 1), (2, 3)): only |= there.sum(0) == 4
            p, q = ends[m][only], ends[n][only]
            out.append(np.column_stack([(p + q) / 2, np.hypot(*(p - q).T)]))
    return np.concatenate(out) * side


def shore(high, at, cell, plan):
    """`high` is a grid of heights whose first corner lies at `at`, one every `cell` metres."""
    step = max(1, round(plan.get("step", 8) / cell))
    # What the sea is, the ground itself decides: water that comes to the edge of the map, over whatever narrows.
    marks, _ = ndimage.label(high < plan["level"])
    edge = np.unique(np.concatenate([marks[0], marks[-1], marks[:, 0], marks[:, -1]]))
    wet = np.isin(marks, edge[edge > 0])
    # The last squares are filled up with what the map ends with, and one more lies all around, so that the shore goes on to the edge.
    n, m = (-(-s // step) for s in wet.shape)
    full = np.pad(wet, ((step, (n + 1) * step - wet.shape[0]), (step, (m + 1) * step - wet.shape[1])), "edge")
    n, m = n + 2, m + 2
    share = full.reshape(n, step, m, step).mean((1, 3))
    # A square is sea where most of it is. A rock smaller than that breaks too few waves to be heard by itself.
    sea = share > 0.5
    side = step * cell
    line = contour(share, side)
    line = line[line[:, 2] > 0]
    if not len(line): return []
    # Heights lie on the points of their grid, squares half a cell before them.
    at = np.array(at) - side - cell / 2
    piece = plan.get("piece", 24)
    keys, which = np.unique(np.floor(line[:, :2] / piece).astype(int), axis=0, return_inverse=True)
    many = np.bincount(which.ravel(), line[:, 2])
    middle = np.column_stack([np.bincount(which.ravel(), line[:, k] * line[:, 2]) / many for k in (0, 1)])

    # Back along the ways a swell may have come. What lies on the way has to be sea, or off the map.
    way = np.arctan2(-plan["way"][1], -plan["way"][0])
    far = np.arange(2 * side, plan.get("reach", 400) + side, side)
    open_ = np.zeros(len(middle))
    for ray in RAYS:
        p = middle[:, None] + far[None, :, None] * [np.cos(way + ray), np.sin(way + ray)]
        i, j = np.floor(p[..., 0] / side).astype(int), np.floor(p[..., 1] / side).astype(int)
        on = (i >= 0) & (j >= 0) & (i < m) & (j < n)
        free = np.where(on, sea[np.clip(j, 0, n - 1), np.clip(i, 0, m - 1)], True)
        open_ += np.cos(ray) ** 2 * free.all(1)
    open_ /= (np.cos(RAYS) ** 2).sum()
    return [[round(float(x + at[0]), 1), round(float(z + at[1]), 1), round(float(k), 1), round(float(o), 2)] for (x, z), k, o in zip(middle, many, open_)]


def main(plan, out):
    plan = json.loads(Path(plan).read_text())
    town = Path(plan["town"])
    land = json.loads((town / "town.json").read_text())["land"]
    n, m = int(land["rows"]), int(land["columns"])
    high = np.frombuffer(zlib.decompress((town / land["file"]).read_bytes()), "<f4", n * m).reshape(n, m)
    found = shore(high, (land["x"], land["z"]), land["cell"], plan)
    Path(out).write_text(json.dumps({"level": plan["level"], "shore": found}, separators=(",", ":")))
    print(f"{len(found)} pieces, {sum(p[2] for p in found) / 1000:.1f} km of shore")


if __name__ == "__main__": main(*sys.argv[1:])
