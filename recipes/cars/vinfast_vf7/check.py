"""Compare the build or a packed body with the traced outlines, in millimetres.

From the build directory run check.py [path/to/body.glb.bin]. Positive is
outside the photograph. The aggregate excludes roofFar because the top of
that wide-angle frame is poorly constrained. Print every trace regardless.
"""
import pickle
import sys

import numpy as np
from band import K, O, skim
from vehicles import far


def vertices():
    if len(sys.argv) > 1:
        for part, finish, v, _, f, _ in far.rows(sys.argv[1]):
            if not part.startswith(("wheel", "hub")) and finish != "mirror":
                yield v[np.unique(f)]
    else:
        with open("body.pkl", "rb") as src:
            heap = pickle.load(src)
        for (part, finish), pieces in heap.items():
            if not part.startswith(("wheel", "hub")) and finish != "mirror":
                for v, _, f in pieces:
                    yield v[np.unique(f)]


views = {
    "g7": ((1900, 1700), "roofS roofR roofH bladeO tailO bumpO hoodS noseS chinS wsO"),
    "g4": ((1950, 1700), "sideF roofF pillO sideL"),
    "g9": ((1950, 1700), "roofB roofC hipO sideB sideBb"),
    "g5": ((1700, 1500), "roof5 hip5"),
    "far": ((2180, 1900), "sideFar2 roofFar"),
}
v = np.vstack(list(vertices())).astype(float)
# Leave the mirrors out of the side contour.
p = v[~((np.abs(v[:, 0]) > .80) & (v[:, 1] > 1.02) & (v[:, 2] > -.72) & (v[:, 2] < -.42))]
total = []
for camera, (inside, outlines) in views.items():
    for name in outlines.split():
        trace = np.asarray(O[name]["tr"][camera])
        q = skim.planes(K[camera], trace, inside, n=30)
        w = p - q["at"]
        depth = q["ray"] @ w.T
        side = np.abs(q["along"] @ w.T)
        offset = q["off"] @ w.T
        offset[(depth < 0) | (side > .03)] = -np.inf
        index = offset.argmax(1)
        top = offset[np.arange(len(index)), index]
        if not np.isfinite(top).all():
            raise ValueError(f"No surface for {name} in {camera}")
        if name != "roofFar":
            total.extend(top)
        worst = np.abs(top).argmax()
        print(name, camera, "median", round(float(np.median(top)) * 1000, 1),
              "worst", round(float(top[worst]) * 1000), "at", p[index[worst]].round(2))
mm = np.abs(total) * 1000
print(f"{len(mm)} samples: median {np.median(mm):.1f} mm, 90 % {np.percentile(mm, 90):.1f} mm")
