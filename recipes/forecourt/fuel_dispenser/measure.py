"""The dispenser's measures from two photographs: python3 measure.py [FOLDER_OF_PHOTOGRAPHS]

Writes measures.json, before build.py's SCALE. With the photographs of photographs.json as <name>.jpg in a folder, writes flat.png beside
them too, which is what picture.py and build.py read their places from: 1 mm a pixel, u from -0.62 and y from 2.72 down.
Depths are held to the reference model's. The bezel's height is, too, and sets the size of everything until SCALE.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from solids.measured import flat, solve

START = dict(co=0.525, cf=0.49, dw=0.46, h1=0.05, h2=0.70, h3=1.59, bz=0.242, b0=0.69, b1=1.61, k6=2.25, k6m=2.2, k7=2.5, k7m=2.55, cw=0.60, ctz=0.44, cz=0.25)


def points(m):
    """Column (col, colf), lower panel (p), door (d), bezel (b) and crown (c); t top, b bottom, l left and r right in the picture."""
    q = {}
    for s, n in ((1, "l"), (-1, "r")):
        q["col" + n], q["colf" + n] = (s * m["co"], 0, -0.168), (s * m["cf"], 0, -0.316)
        q["pt" + n], q["pb" + n], q["dt" + n] = (s * m["dw"], m["h2"], -0.33), (s * m["dw"], m["h1"], -0.33), (s * m["dw"], m["h3"], -0.348)
        q["bt" + n], q["bb" + n] = (s * m["bz"], m["b1"] - 0.09, -0.412), (s * m["bz"], m["b0"] + 0.05, -0.428)
        q["ct" + n], q["cb" + n] = (s * m["cw"], m["k7"], -m["cz"]), (s * (m["cw"] - 0.02), m["k6"], -m["cz"])
    q["btop"], q["bbot"] = (0, m["b1"], -0.411), (0, m["b0"], -0.429)
    q["ctop"], q["cbot"] = (0, m["k7m"], -m["ctz"]), (0, m["k6m"], -m["ctz"] + 0.03)
    return q


PHOTOGRAPHS = {
    "loves": {
        "size": [3024, 4032], "focal": 2944, "from": [0, 1.5, -2.3], "at": [0, 1.2, 0], "slack": 3,
        "marks": {
            "colfl": [837.2, 3511.9], "coll": [791.7, 3448], "colr": [2146.1, 3448], "ptl": [904.8, 2714.3], "pbl": [910.9, 3448], "pbr": [2060, 3448],
            "dtl": [883.9, 1595.9], "dtr": [2130.1, 1610.6], "btl": [1193.6, 1647.5], "btr": [1830.2, 1647.5], "bbl": [1201, 2679.8], "bbr": [1811.8, 2686],
            "btop": [1500.8, 1546.7], "bbot": [1492.2, 2745], "ctop": [1473.6, 220.4], "cbot": [1506.1, 658.9], "ctl": [569.5, 312.4], "ctr": [2469.8, 344.9],
            "cbl": [593.3, 574.5], "cbr": [2429.7, 599.4],
        },
    },
    "sunoco": {
        "size": [1280, 2039], "focal": 1490, "from": [0.3, 1.5, -3], "at": [0, 1.2, 0], "slack": 1.5,
        "marks": {
            "ptl": [364.2, 1392.3], "ptr": [928.5, 1401.9], "pbl": [356.1, 1769.2], "pbr": [917.4, 1776.6], "dtl": [378.2, 859.7], "dtr": [946.9, 872.3],
            "btl": [525.7, 896.6], "btr": [809.7, 900.3], "bbl": [514.7, 1365], "bbr": [800.9, 1368.7], "btop": [665.9, 839.8], "bbot": [658.5, 1396],
        },
    },
}


if __name__ == "__main__":
    got = solve(PHOTOGRAPHS, points, START, held=dict(b1=(1.619, 0.002), b0=(0.698, 0.05), ctz=(0.443, 0.015), cz=(0.27, 0.05), cf=(0.50, 0.01)), free=0.03)
    print(got.report())
    got.save(HERE / "measures.json")
    if len(sys.argv) > 1:
        import numpy as np
        from PIL import Image

        folder = Path(sys.argv[1])
        two = [flat(Image.open(folder / (n + ".jpg")), got.cameras[n], [-1, 0, 0], [0, 1, 0], [0, 0, -0.40], [-0.62, -0.02, 0.62, 2.72], 1000) for n in PHOTOGRAPHS]
        Image.fromarray(np.hstack(two)).save(folder / "flat.png")
