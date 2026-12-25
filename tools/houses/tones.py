"""The colour of every roof, read off an aerial photograph: python3 -m tools.houses.tones along.json houses.json [--lift 0.04 --gain 0.7]

along.json is the plan of `tools/measuring/along.py`: its line and its photograph. Each part of each house in houses.json gets `tone`, the linear albedo
of its roof, and each house `roof` and `deck`, those of all its sloping and all its flat parts. dress.py paints with them.

A photograph has no albedo in it, only light. `--lift` and `--gain` turn its linear values into one: 0 and 1 leave them alone. Measure them on things of
a known colour in the same picture, such as dry asphalt (0.09 to 0.12) and a white line (0.6 to 0.7). Shadow, plants and chairs lie on roofs too, so what counts is
the brighter part: the mean of all points between the 55th and the 85th percentile. A house that is younger than the photograph (`new`) gets none, and
neither does one that a tree covers.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from shapely.geometry import Point

from tools.houses.massing import basis, within
from tools.measuring import along

INSIDE = 0.5     # metres in from the edge: the photograph and the map never agree better


def linear(v):
    v = np.asarray(v, float) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def points(one, part, step=0.25):
    x0, z0, x1, z1 = part["box"]
    x, z = (np.arange(a + min(INSIDE, (b - a) / 4), b - min(INSIDE, (b - a) / 4) + 1e-6, step) for a, b in ((x0, x1), (z0, z1)))
    p = np.stack(np.meshgrid(x, z), -1).reshape(-1, 2)
    if part.get("round"): p = p[within(part, p[:, 0], p[:, 1], min(INSIDE, (x1 - x0) / 4))]
    return p @ basis(one["yaw"]) + np.array(one["at"])


def tone(seen, lift=0.0, gain=1.0):
    """The albedo of a roof from its pixels, or None where most of it is green or black."""
    if len(seen) < 6: return None
    c = linear(seen)
    y = c @ [0.2126, 0.7152, 0.0722]
    low, high = np.percentile(y, [55, 85])
    mean = c[(y >= low) & (y <= high)].mean(0)
    if y.max() < 0.02 or (mean[1] > 1.06 * mean[0] and mean[1] > 1.06 * mean[2]): return None
    return [round(float(v), 4) for v in np.clip(lift + gain * mean, 0.02, 0.85)]


def look(photo, corner, step, p):
    i = np.floor((p[:, 1] - corner[1]) / step).astype(int), np.floor((p[:, 0] - corner[0]) / step).astype(int)
    inside = (i[0] >= 0) & (i[1] >= 0) & (i[0] < photo.shape[0]) & (i[1] < photo.shape[1])
    return photo[i[0][inside], i[1][inside], :3]


def read(houses, photo, corner, step, lift=0.0, gain=1.0):
    for one in houses:
        if one.get("new"): continue
        by = {"roof": [], "deck": []}
        for part in one["parts"]:
            seen = look(photo, corner, step, points(one, part))
            by["deck" if part["roof"] == "flat" else "roof"].append(seen)
            said = tone(seen, lift, gain)
            if said: part["tone"] = said
        for key, seen in by.items():
            said = tone(np.concatenate(seen), lift, gain) if seen else None
            if said: one[key] = said
    return houses


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("along")
    ask.add_argument("houses")
    ask.add_argument("--lift", type=float, default=0.0)
    ask.add_argument("--gain", type=float, default=1.0)
    a = ask.parse_args()
    here, plan = Path(a.along).resolve().parent, json.loads(Path(a.along).read_text())
    said = json.loads(Path(a.houses).read_text())
    line = along.line_of(plan, here)
    if said["houses"]:
        far = max(line.distance(Point(h["at"])) for h in said["houses"]) + 30
        read(said["houses"], *along.taken(plan, here, line, far), a.lift, a.gain)
    Path(a.houses).write_text(json.dumps(said, separators=(",", ":")))
    print(sum("roof" in h or "deck" in h for h in said["houses"]), "of", len(said["houses"]), "houses have the colour of their roof")
