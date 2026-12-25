#!/usr/bin/env python3
# An invented wood on two slopes, seen by an invented laser. Height, reach and where the crown begins must come out again.
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.measuring import crowns  # noqa: E402


def wood(seed, lat, tall, clear, reach, apart, slope):
    """Cones on bare stems, in rows. Points in degrees and metres above the sea, with classes, as lidar.py saves them."""
    dice = np.random.default_rng(seed)
    ground = lambda x, y: 100 + slope[0] * x + slope[1] * y
    x, y = dice.uniform(0, 120, (2, 30000))
    parts = [(x, y, ground(x, y) + dice.normal(0, 0.05, len(x)), np.full(len(x), 2))]
    for i in range(5):
        for j in range(5):
            px, py = 14 + i * apart + dice.uniform(-1, 1), 14 + j * apart + dice.uniform(-1, 1)
            h = tall * dice.uniform(0.95, 1.05)
            t = dice.uniform(clear, 1, 1500)
            r, turn = reach * (1 - 0.8 * (t - clear) / (1 - clear)) * np.sqrt(dice.uniform(0, 1, 1500)), dice.uniform(0, 2 * np.pi, 1500)
            parts.append((px + r * np.cos(turn), py + r * np.sin(turn), ground(px, py) + t * h, np.full(1500, 5)))
    # A bird, high above.
    parts.append(tuple(np.array([v]) for v in (50.0, 50.0, 400.0, 7)))
    x, y, z, kind = (np.concatenate(p) for p in zip(*parts))
    turn = np.pi / 180 * crowns.EARTH
    return {"lon": -121 + x / turn / np.cos(np.radians(lat)), "lat": lat + y / turn, "z": z, "kind": kind.astype(int)}


for seed, lat, tall, clear, reach, apart, slope in ((1, 36.2, 42, 0.35, 5.0, 14, (0.2, 0.1)), (2, -41.0, 24, 0.5, 3.0, 11, (0.0, -0.4))):
    points = wood(seed, lat, tall, clear, reach, apart, slope)
    found = crowns.trees(*crowns.heights(points), over=tall * 0.7)
    assert len(found) == 25, ("trees lost or invented", len(found))
    assert abs(np.median([t[0] for t in found]) - tall) < 0.06 * tall and abs(np.median([t[1] for t in found]) - apart) < 2, "not as high or not as far apart as they are"
    rows = crowns.told(found)
    for s, half, most, share, _ in rows:
        if not clear + 0.06 < s < 0.93: continue
        real = reach * (1 - 0.8 * (s - clear) / (1 - clear))
        assert abs(half - real * 0.71) < 0.2 * reach and abs(most - real * 0.92) < 0.2 * reach, ("the crown reaches elsewhere", s, half, most, real)
    bare = rows[(rows[:, 0] > 0.08) & (rows[:, 0] < clear - 0.05)]
    assert bare[:, 3].sum() < 0.03, ("leaves on a bare stem", bare)
    # Close together nobody stands alone.
    assert len(crowns.trees(*crowns.heights(points), over=tall * 0.7, apart=apart + 4)) == 0 and len(crowns.trees(*crowns.heights(points), over=tall * 1.5)) == 0
# Bushes of one height each, whose slices are empty but for one, and a survey with nothing in it.
assert crowns.told([]).shape == (0, 5)
flat = [(i * 20 + dx, j * 20 + dy, h) for i in range(3) for j in range(2) for h in (10.0,) for dx in (0, 0.1) for dy in (0, 0.1)]
x, y, up = (np.array(v) for v in zip(*flat))
assert crowns.trees(x, y, up, over=5) == [] and crowns.told(crowns.trees(x, y, up, over=5)).shape == (0, 5), "a crown without a profile"
print("PASS two invented woods: height, distance, reach and the foot of the crown")
