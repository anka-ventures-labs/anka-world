"""VinFast's own four line drawings of a Vento S as measuring cameras, and the cameras of photographs, from corners that both show.

    python3 marks.py            writes measured/cameras.json and measured/marks.json

The owner's manual (Vento S, 2022) draws the scooter from both sides and from the front, square to it and without perspective, and from the rider's place, tipped
towards the eye. The side drawings lie 0.67 and 0.95 degrees off level and were turned back until both tyres stand on one line. With 1329 mm between the axles, as
published, the tyres are 232.0 to 232.7 and 235.6 to 236.4 mm in them; 90/90-12 and 120/70-12 say 233.4 and 236.4. The frame: y = 0 on the ground, z = 0 midway between the axles.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles.photos import Camera, _calm

# Pages 16 to 19 of the manual at 16 pixels a point, cut at `lo` points from the page's corner. `k`: millimetres a point; `at`: the point that is z = 0 (x = 0)
# and the ground. The one from the front is scaled by heights that the side shows too. The rider's is good for widths only.
DRAWN = {"d_right": dict(lo=(36, 66), size=(5024, 3280), k=6.0765, at=(198.396, 261.887), way=(0, 0, -1)), "d_left": dict(lo=(37, 66), size=(5104, 3440), k=5.9644, at=(190.908, 271.621), way=(0, 0, 1)),
         "d_front": dict(lo=(41, 89), size=(3728, 2976), k=3.6177, at=(41 + 1845 / 16, 89 + 580 / 16 + 1101.0 / 3.6177), way=(-1, 0, 0)), "d_rider": dict(lo=(36, 78), size=(3936, 2384), k=3.40, at=(36 + 1968 / 16, 78 + 400 / 16 + 1101.0 / 3.40), way=(1, 0, 0))}
FAR = 400.0
SIZE = {"t03": (1920, 1080), "t05": (1920, 1080), "b_left": (1111, 791), "b_white": (460, 464)}
SIZE |= {v: d["size"] for v, d in DRAWN.items()}


def drawing(d):
    """A drawing has no lens: a camera 400 m away comes to the same, within a tenth of a millimetre."""
    way = np.array(d["way"], float)
    scale = d["k"] / 16 / 1000
    mid = np.array(d["size"]) / 2 / 16 + d["lo"]
    centre = way * (mid[0] - d["at"][0]) * d["k"] / 1000 + [0, (d["at"][1] - mid[1]) * d["k"] / 1000, 0]
    ahead = np.cross([0, 1, 0], way)
    turn = Rotation.from_matrix(np.stack([way, [0, -1, 0], ahead]))
    return Camera(np.r_[turn.as_rotvec(), centre - ahead * FAR, np.log(FAR / scale), 0, 0], d["size"])


# name: pixel in the right drawing, x of the right one (known from the front drawing, or 0 in the middle, if in HELD), then where photographs show the right one and the left one
MARKS = {
    "lamp_top": ((3843, 1360), .1926, dict(t03=(873, 460), b_white=(291, 203)), dict(b_left=(253, 344))),
    "lamp_low": ((4098, 1537), .1286, dict(t03=(975, 512), b_white=(331, 228)), dict(b_left=(198, 384))),
    "lamp_tip": ((4165, 1508), .0735, dict(t03=(1022, 494.5), b_white=(351, 222)), dict(b_left=(184, 376))),
    "nose": ((4260, 1570), 0, dict(t03=(1081, 499)), dict(b_left=(168, 393))),
    "kink": ((3815, 1535), .2275, dict(t03=(844, 529), b_white=(278.6, 228)), dict(t05=(278, 386), b_left=(262, 387))),
    "badge": ((3888, 969), 0, dict(t03=(967, 306), b_white=(340, 148)), {}),
    "flank_nose": ((2465, 1505), .15, dict(t03=(589, 447.6), b_white=(179, 212.5)), dict(b_left=(576, 376))),
    "flank_foot": ((2300, 2175), .19, dict(t03=(532, 636.5), b_white=(142, 297)), dict(t05=(631, 598.6), b_left=(616, 538))),
    "tail_tip": ((158, 1790), .05, {}, dict(t05=(1303, 527), b_left=(1091, 449))),
    "sill_corner": ((1430, 2125), .19, {}, dict(t05=(835, 620), b_left=(813.5, 525))),
    "fender_tip": ((4800, 1918), 0, dict(b_white=(442, 283)), dict(b_left=(44, 470.6))),
    "axle": ((4345, 2520), .10, dict(b_white=(365.5, 369)), dict(b_left=(135, 622))),
    "screw_a": ((3728, 1630), .17, {}, dict(t05=(308, 411))),
    "screw_b": ((3475, 897), .15, {}, dict(t05=(351, 203))),
    "lock": ((3425, 1350), 0, {}, dict(t05=(474, 320))),
    "handle_a": ((1285, 1135), .17, {}, dict(t05=(869, 296), b_left=(851, 305))),
    "handle_b": ((680, 985), .13, {}, dict(t05=(1110, 227), b_left=(981, 268))),
}
HELD = ("lamp_top", "lamp_low", "lamp_tip", "nose", "kink", "badge", "fender_tip", "lock")
ROUGH = {"t03": Camera.rough((2.0, 1.4, -1.9), (0, .5, 0), 1650, SIZE["t03"]), "t05": Camera.rough((-2.2, 1.4, 1.6), (0, .5, .1), 1650, SIZE["t05"]), "b_left": Camera.rough((-9, .7, 0), (0, .55, 0), 5000, SIZE["b_left"]),
         "b_white": Camera.rough((2.8, 1.0, -3.2), (0, .55, 0), 1000, SIZE["b_white"])}
# The flange of a rim as an ellipse: (z, y, x of its middle, radius), and where the picture has it leftmost, rightmost, highest and lowest. Its width follows from the tyre's.
RIMS = {"t03": [((-.6645, .2333, .033, .1655), (977, 1230, 674, 924))], "t05": [((-.6645, .2333, -.033, .1655), (258, None, None, 696)), ((.6645, .2364, -.042, .1655), (None, 1204, 608, 876))],
        "b_left": [((-.6645, .2333, -.033, .1655), (41, 238, 511, 711))]}
RING = np.linspace(0, 2 * np.pi, 72, endpoint=False)
LENS = {v: .06 for v in ROUGH if v[0] == "t"}
WHOLE = tuple(LENS)


def solve(rough, side, rounds=3):
    """Cameras, and x of every pair, with y and z from the drawing (free to 1.5 mm)."""
    views, names = list(rough), list(MARKS)
    base = np.array([side.place + (lambda d: d * (-side.place[0] / d[0]))(side.sight([MARKS[n][0]])[0]) for n in names])
    seen = [(views.index(v), i, s, p) for i, n in enumerate(names) for s, q in ((1, MARKS[n][2]), (-1, MARKS[n][3])) for v, p in q.items() if v in views]
    V, I, S, P = (np.array(q) for q in zip(*seen))
    P = P.astype(float)
    n = len(views)
    held = np.array([m in HELD for m in names])
    known = np.array([MARKS[m][1] for m in names])
    page = np.array([rough[v].size for v in views], float)
    p = np.r_[np.concatenate([rough[v].c for v in views]), np.zeros(2 * n), known, np.zeros(2 * len(names))]

    def unpack(p):
        off = p[9 * n : 11 * n].reshape(-1, 2)
        cams = {v: Camera(p[9 * i : 9 * i + 9], tuple(page[i] + 2 * off[i] * page[i][0])) for i, v in enumerate(views)}
        return cams, np.c_[p[11 * n : 11 * n + len(names)], base[:, 1:] + p[11 * n + len(names) :].reshape(-1, 2)]

    def miss(p):
        cams, X = unpack(p)
        e = np.zeros((len(P), 2))
        for i, v in enumerate(views):
            k = V == i
            e[k] = cams[v].project(X[I[k]] * np.c_[S[k], np.ones((k.sum(), 2))])[0] - P[k]
        return e

    f0 = np.array([rough[v].c[6] for v in views])

    def rims(cams):
        out = []
        for v, rows in RIMS.items():
            for (z, y, x, r), seen in rows:
                q = cams[v].project(np.c_[np.full(72, x), y + r * np.sin(RING), z + r * np.cos(RING)])[0]
                out += [(a - b) / (page[views.index(v), 0] / 1500 * 2.5) for a, b in zip((q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()), seen) if b is not None]
        return _calm(np.array(out))


    def residual(p):
        e = miss(p) / (page[V, 0] / 1500 * 1.5)[:, None]
        c = p[: 9 * n].reshape(-1, 9)
        return np.r_[_calm(e.ravel()), rims(unpack(p)[0]), (c[:, 6] - f0) / [LENS.get(v, .5) for v in views], c[:, 7] / .02, c[:, 8] / .005, p[9 * n : 11 * n] / np.repeat([.004 if v in WHOLE else .3 for v in views], 2),
                     (p[11 * n : 11 * n + len(names)] - known)[held] / .002, p[11 * n + len(names) :] / .0015]

    for _ in range(rounds):
        p[: 9 * n] = least_squares(lambda c: residual(np.r_[c, p[9 * n :]]), p[: 9 * n], x_scale="jac", max_nfev=80).x
        p = least_squares(residual, p, x_scale="jac", max_nfev=80).x
    cams, X = unpack(p)
    print("rims, px over 2.5:", rims(cams).round(1))
    e = np.linalg.norm(miss(p), axis=1)
    far = {v: {names[i] + ("R" if s > 0 else "L"): round(float(q * np.linalg.norm(X[i] * [s, 1, 1] - cams[v].place) / cams[v].focal * 1000), 1) for vv, i, s, q in zip(V, I, S, e) if views[vv] == v} for v in views}
    return cams, dict(zip(names, X)), far


if __name__ == "__main__":
    flat = {v: drawing(d) for v, d in DRAWN.items()}
    cameras, points, miss = solve(ROUGH, flat["d_right"])
    for v, c in cameras.items():
        print(v, "at", c.place.round(2), "focal", round(c.focal), "bend", c.c[7:].round(3), "axis off", (np.array(c.size) / 2 - np.array(SIZE[v]) / 2).round(), "miss mm: middle", round(float(np.median(list(miss[v].values()))), 1), "worst", sorted(miss[v].items(), key=lambda q: -q[1])[:6])
    for n, p in points.items(): print(n, p.round(4))
    json.dump({v: dict(c.save(), page=SIZE[v]) for v, c in (flat | cameras).items()}, open(HERE / "measured/cameras.json", "w"), indent=1)
    json.dump(dict(points={n: p.round(5).tolist() for n, p in points.items()}, miss_mm=miss), open(HERE / "measured/marks.json", "w"), indent=1)
