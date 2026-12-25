"""The picture that planting/lawn.gd sets on its blades: strips of turf seen from the side, out of scanned tufts.

    python3 -m tools.planting.turf TURF.json SCANS OUT

TURF.json  {"wide": 0.26, "high": 0.06, "rows": [{"scan": "grass_bermuda_01", "kinds": {"small_a": 3, "dead_a": 0.5}, "tufts": 13, "size": [0.4, 0.75]}, ...]}
           Few tufts, so that single blades show: the ground's own picture is the closed lawn below them.
           `wide` and `high` are the metres of one strip, `kinds` the ends of the names of the scan's nodes and how often each comes.
OUT        turf.bin: four strips across, one row for each of `rows`, WebP. turf.json: how many, their metres and the mean colour of each row, by which
           lawn.gd gives them the tone of the place.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from . import draw, scan

ACROSS, WIDE = 4, 256


def strip(nodes, row, wide, high, dice):
    """Tufts strewn over a strip as deep as it is high, and looked at from the side."""
    names = {n: v for end, v in row["kinds"].items() for n in nodes if n.endswith(end) or n.endswith(end + "_LOD0")}
    if len(names) < len(row["kinds"]): raise SystemExit(f"{row['scan']} has no {', '.join(e for e in row['kinds'] if not any(n.endswith(e) or n.endswith(e + '_LOD0') for n in nodes))}. It has {', '.join(nodes)}")
    parts, share = [], np.array(list(names.values()), float)
    for name in dice.choice(list(names), row["tufts"], p=share / share.sum()):
        size, turn = dice.uniform(*row["size"]), dice.uniform(0, 2 * math.pi)
        c, s = math.cos(turn), math.sin(turn)
        way = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        for p in nodes[name]:
            foot = p.p.min(0) * [0, 1, 0] + (p.p.min(0) + p.p.max(0)) / 2 * [1, 0, 1]
            q = (p.p - foot) @ way.T * size
            # Nothing is cut off at the sides.
            room = max(wide / 2 - np.abs(q[:, 0]).max(), 0)
            q = q + [dice.uniform(-room, room), 0, dice.uniform(-high, high)]
            one = scan.Part(p.name, q.astype(np.float32), (p.n @ way.T).astype(np.float32), p.uv, p.t, p.skin)
            one.leaf = True
            parts.append(one)
    return scan.look(parts, [1, 0, 0], [0, 1, 0], [0, high / 2, 0], wide, high, (WIDE, WIDE // 2), 3, 1, lambda p: 0.72 + 0.28 * np.clip(p[:, 1] / (0.6 * high), 0, 1))[0]


def main(sheet, folder, out):
    sheet, folder, out = json.loads(Path(sheet).read_text()), Path(folder), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    dice, rows, means, scans = np.random.default_rng(8), [], [], {}
    for row in sheet["rows"]:
        if row["scan"] not in scans: scans[row["scan"]] = scan.read(folder / row["scan"] / f"{row['scan']}.gltf")
        cells = [strip(scans[row["scan"]], row, sheet["wide"], sheet["high"], dice) for _ in range(ACROSS)]
        rows.append(np.hstack([draw.spread(c, 12) for c in cells]))
        a = rows[-1][:, :, 3:]
        means.append([round(float(v), 4) for v in (rows[-1][:, :, :3] * a).sum((0, 1)) / max(a.sum(), 1)])
    draw.write(out / "turf.bin", np.vstack(rows))
    (out / "turf.json").write_text(json.dumps({"version": 1, "across": ACROSS, "down": len(rows), "wide": sheet["wide"], "high": sheet["high"], "means": means}) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    main(*sys.argv[1:])
