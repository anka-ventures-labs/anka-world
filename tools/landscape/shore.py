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


def shore(high, at, cell, plan):
    """`high` is a grid of heights whose first corner lies at `at`, one every `cell` metres."""
    step = max(1, round(plan.get("step", 8) / cell))
    n, m = (s // step for s in high.shape)
    wet = high[:n * step, :m * step] < plan["level"]
    # A square is sea where most of it is. A rock smaller than that breaks too few waves to be heard by itself.
    coarse = wet.reshape(n, step, m, step).mean((1, 3)) > 0.5
    marks, _ = ndimage.label(coarse)
    edge = np.unique(np.concatenate([marks[0], marks[-1], marks[:, 0], marks[:, -1]]))
    sea = np.isin(marks, edge[edge > 0])
    side = step * cell
    # Every side of a square between sea and land. Crossings of a grid count a line pi/4 of the way that they add up to.
    spots = []
    for a, b, dx, dz in ((sea[:, :-1], sea[:, 1:], 1, 0), (sea[:-1], sea[1:], 0, 1)):
        j, i = np.nonzero(a != b)
        spots.append(np.column_stack([(i + 0.5 + 0.5 * dx) * side, (j + 0.5 + 0.5 * dz) * side]))
    spots = np.concatenate(spots)
    if not len(spots): return []
    piece = plan.get("piece", 24)
    keys, which, many = np.unique(np.floor(spots / piece).astype(int), axis=0, return_inverse=True, return_counts=True)
    middle = np.column_stack([np.bincount(which.ravel(), spots[:, k]) / many for k in (0, 1)])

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
    return [[round(float(x + at[0]), 1), round(float(z + at[1]), 1), round(float(k * side * np.pi / 4), 1), round(float(o), 2)] for (x, z), k, o in zip(middle, many, open_)]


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
