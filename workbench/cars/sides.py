"""sides.py [NAME ...]: from the root of the engine. How many millimetres the outline of each light copy differs from its body: left, right, top, front, rear. Around 100 at a side: a mirror is gone."""
import sys
from pathlib import Path

import numpy as np
from tools.vehicles import far


def reach(rows, sheet):
    v = np.concatenate([np.asarray(r[2])[np.unique(r[4])] for r in rows if sheet["finishes"].get(r[1], {}).get("kind") != "inside"])
    return v.min(0), v.max(0)


for p in sorted([*Path("assets/cars").iterdir(), *Path("assets/bikes").iterdir()]):
    if len(sys.argv) > 1 and p.name not in sys.argv[1:] or not (p / "sheet.json").exists():
        continue
    body, sheet, _ = far.folder(p)
    lo, hi = reach(body, sheet)
    said = []
    for level in ("mid", "far"):
        a, b = reach(list(far.rows(p / f"{level}.glb.bin")), sheet)
        d = 1000 * np.array([lo[0] - a[0], b[0] - hi[0], b[1] - hi[1], lo[2] - a[2], b[2] - hi[2]])
        said.append(level + " left {:+.0f} right {:+.0f} top {:+.0f} front {:+.0f} rear {:+.0f}".format(*d))
    print(p.name, "|", " | ".join(said))
