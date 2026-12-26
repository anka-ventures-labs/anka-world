"""spikes.py BODY.glb.bin ...: paint triangles over 5 mm high of which one corner looks more than 20 degrees away from the triangle, their number and area in cm2.
A rim's direction dragged into a face draws a light tick there. Most of what a car says is in its own folds: compare two builds."""
import sys
from pathlib import Path

import numpy as np
from tools.vehicles import far

np.seterr(all="ignore")
for path in sys.argv[1:]:
    count = area = 0
    for r in far.rows(Path(path)):
        if r[1] not in ("paint", "roof"):
            continue
        v, n, f = (np.asarray(x) for x in r[2:5])
        t = v[f].astype(float)
        g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        a = np.linalg.norm(g, axis=1)
        high = a / np.maximum(np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1), 1e-9)
        g = g / np.maximum(a, 1e-12)[:, None]
        m = n[f] / np.maximum(np.linalg.norm(n[f], axis=2), 1e-9)[:, :, None]
        off = np.degrees(np.arccos(np.clip((m * g[:, None]).sum(2), -1, 1)))
        k = (high > 0.005) & (off.max(1) > 20) & (off.min(1) < 12)
        count, area = count + int(k.sum()), area + a[k].sum() / 2 * 1e4
    print(path, count, "triangles", round(float(area), 1), "cm2")
