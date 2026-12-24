"""VinFast's own four line drawings of a Theon S as measuring cameras, and the cameras of photographs, from corners that both show.

    python3 marks.py            writes measured/cameras.json and measured/marks.json

The owner's manual (Theon S, 2022) draws the scooter from both sides and from the front, square to it and without perspective, and from the rider's place, tipped
towards the eye. Both side drawings lie 0.99 degrees off level and were turned back until both tyres stand on one line. With 1350 mm between the axles, as
published, the tyres are 279 and 296 mm in them; 100/80-16 and 120/80-16 say 283 and 299. The frame: y = 0 on the ground, z = 0 midway between the axles.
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

# Pages 17 to 20 of the manual at 16 pixels a point, cut at `lo` points from the page's corner. `k`: millimetres a point; `at`: the point that is z = 0 (x = 0)
# and the ground. The one from the front is scaled by heights that the side shows too. The rider's is good for widths only.
DRAWN = {"d_right": dict(lo=(36, 75), size=(4992, 3152), k=6.4798, at=(196.972, 268.596), way=(0, 0, -1)), "d_left": dict(lo=(36, 77), size=(5088, 3296), k=6.3629, at=(189.143, 275.003), way=(0, 0, 1)),
         "d_front": dict(lo=(52, 88), size=(3376, 2960), k=3.904, at=(52 + 1680 / 16, 88 + 420 / 16 + 1145.1 / 3.904), way=(-1, 0, 0)), "d_rider": dict(lo=(37, 79), size=(3984, 2352), k=3.291, at=(37 + 1972 / 16, 79 + 410 / 16 + 1145.1 / 3.291), way=(1, 0, 0))}
FAR = 400.0
SIZE = {**{v: (1920, 1437) for v in ("n006", "n007", "n009", "n010", "n011")}, "n005": (1920, 2566), "n012": (1920, 2566), "s_behind": (520, 436), "s_quarter": (457, 438), "side_black": (1875, 1069), "front_red": (1977, 3360)}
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
    "turn_a": ((3845, 1462), 0.234, dict(n006=(1363, 719), n007=(993, 706), front_red=(412, 1577)), dict(n010=(377, 660), side_black=(495, 491), front_red=(1561.5, 1577), s_quarter=(185, 204))),
    "turn_b": ((4108, 1492), 0.1642, dict(n006=(1438, 722), n007=(1121, 716), front_red=(569, 1649)), dict(n010=(317, 661), side_black=(419, 509.5), front_red=(1411, 1646), s_quarter=(139, 209))),
    "turn_c": ((4050, 1580), 0.1695, dict(n006=(1417, 752), n007=(1095, 748), front_red=(554, 1729)), dict(n010=(333, 691), side_black=(440, 533), front_red=(1412, 1726), s_quarter=(147, 221))),
    "turn_d": ((3893, 1560), 0.2172, dict(n006=(1367, 749), n007=(1014, 742), front_red=(458, 1700)), dict(n010=(375, 690), front_red=(1520, 1700), s_quarter=(176, 217))),
    "nose": ((4293, 1460), 0, dict(n006=(1455, 698), n007=(1281, 675), n005=(1041, 1629), s_quarter=(80, 200)), {}),
    "kink": ((3820, 1345), 0.244, dict(n006=(1355, 678), n005=(653, 1338), s_behind=(485, 182)), dict(n005=(1422, 1338), s_quarter=(189, 186))),
    "screw": ((3765, 1342), 0.2209, dict(n006=(1338, 675), n011=(1350.5, 467), s_behind=(466, 173)), dict(n009=(509, 413), n010=(406, 617), side_black=(521, 455))),
    "door": ((3438, 1540), 0.15, dict(n006=(1192, 712), n011=(1225, 512)), dict(n010=(560, 667), side_black=(636, 524), n009=(641, 458))),
    "seam": ((2205, 1965), 0.17, dict(n006=(777, 857), n007=(619, 788), s_behind=(315, 265)), dict(n010=(947, 829), side_black=(1027, 648), s_quarter=(328, 263))),
    "arm_top": ((1570, 2040), 0.2, dict(s_behind=(244, 280)), dict(n009=(915, 681), n010=(1159, 851), side_black=(1243, 669))),
    "arm_low": ((1423, 2400), 0.2, dict(s_behind=(225, 333)), dict(side_black=(1262, 790))),
    "bolt": ((590, 2322), 0.12, dict(n006=(245, 932), n011=(694, 971), s_behind=(116, 333)), dict(n009=(1247, 825), n010=(1464, 934), side_black=(1535, 757))),
    "flap": ((58, 1830), 0.03, dict(n006=(116.5, 736)), dict(n010=(1616.5, 747.6), side_black=(1671, 595))),
    "carrier": ((258, 750), 0.09, dict(n006=(139, 396), n009=(1492, 181), s_behind=(62, 98)), dict(n010=(1592, 413), side_black=(1609.5, 268.6), n011=(420, 263), n009=(1415, 179), s_behind=(31, 98))),
    "reflector": ((237, 1427), 0.045, dict(n011=(496, 600), n009=(1471, 467), ), dict(n009=(1431, 479), n011=(441, 581), )),
    "tail": ((290, 1243), 0.06, dict(n006=(174, 551), ), dict(n010=(1556, 567), )),
    "axle": ((4240, 2410), 0.09, dict(n006=(1444, 1010), n007=(1213.6, 1075), front_red=(660, 2640), n005=(858, 1940)), dict(n010=(315.5, 940), side_black=(381, 814), front_red=(1300, 2637), n005=(1213, 1930), s_quarter=(107, 349))),
    "key": ((3318, 1187), 0, dict(n011=(1172, 415.5), s_behind=(375, 151)), dict(n009=(691, 361))),
    "screen_a": ((3637, 475), 0.0683, dict(front_red=(815, 554), n005=(923, 768)), dict(front_red=(1154, 554), n005=(1183, 768), s_quarter=(165, 64))),
    "screen_b": ((3685, 545), 0.0647, dict(front_red=(826, 628), n005=(933, 832)), dict(front_red=(1145, 628), n005=(1173, 832), s_quarter=(160, 73))),
    "paint_top": ((3588, 790), 0.1562, dict(front_red=(600, 865), n005=(775, 947)), dict(front_red=(1362, 865), n005=(1307, 947), s_quarter=(195, 108))),
}
HELD = ("turn_a", "turn_b", "turn_c", "turn_d", "nose", "kink", "key", "screen_a", "screen_b", "paint_top")
ROUGH = {"n005": Camera.rough((0, 1.9, -2.4), (0, .7, 0), 2200, SIZE["n005"]), "s_behind": Camera.rough((3.0, 1.3, 3.0), (0, .55, 0), 1000, SIZE["s_behind"]),
         "s_quarter": Camera.rough((-2.2, 1.1, -3.6), (0, .55, 0), 1000, SIZE["s_quarter"]),
         "n006": Camera.rough((3.2, 1.1, .2), (0, .55, .2), 1690, SIZE["n006"]), "n007": Camera.rough((1.9, 1.4, -2.0), (0, .5, 0), 1690, SIZE["n007"]), "n009": Camera.rough((-2.3, 1.7, 2.3), (0, .4, 0), 1690, SIZE["n009"]),
         "n010": Camera.rough((-3.2, 1.0, .1), (0, .55, .2), 1690, SIZE["n010"]), "n011": Camera.rough((1.9, 1.7, 2.1), (0, .5, .1), 1690, SIZE["n011"]), "side_black": Camera.rough((-9, .8, .2), (0, .55, .2), 7500, SIZE["side_black"]), "front_red": Camera.rough((0, .7, -12), (0, .6, 0), 25000, SIZE["front_red"])}
LENS = {v: .05 for v in ROUGH if v[0] == "n"}
WHOLE = tuple(LENS)


# The picture straight from behind, solved after the others: corners at one height and depth right and left, so that the camera cannot slip aside.
BEHIND = {"n012": [("carrier", (973, 697), (800, 697)), ("reflector", (952, 1106), (831, 1105)), ("tail", (924, 997), (857, 997)), ("grip", (1186, 600), (630, 592))]}
KNOWN = {"grip": ((3130, 595), .344), "carrier": ((258, 750), .053), "tail": ((290, 1243), .0205), "reflector": ((237, 1427), .0366)}


def later(view, rough, points, side):
    """The camera of a picture from known places. Its lens axis lies in the middle, as in a picture that nobody cut, and its lens is that of the same maker's others."""
    X, P = [], []
    for n, a, b in BEHIND[view]:
        at = (lambda p, x: np.array([x, *(side.place + (lambda d: d * (-side.place[0] / d[0]))(side.sight([p])[0]))[1:]]))(*KNOWN[n])          # the grips' ends give the lens, the others only where it stood
        for s, q in ((1, a), (-1, b)):
            if q: X.append(at * [s, 1, 1]), P.append(q)
    X, P = np.array(X), np.array(P, float)
    cam = lambda p: Camera(np.r_[p, 0, 0], SIZE[view])
    p = least_squares(lambda p: np.r_[((cam(p).project(X)[0] - P) / 1.5).ravel(), (p[6] - rough.c[6]) / .03], rough.c[:7], x_scale="jac", max_nfev=500).x
    c = cam(p)
    mm = np.linalg.norm(c.project(X)[0] - P, axis=1) * np.linalg.norm(X - c.place, axis=1) / c.focal * 1000
    return c, dict(zip([n + e for n, a, b in BEHIND[view] for e, q in (("R", a), ("L", b)) if q], mm.round(1).tolist()))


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

    def residual(p):
        e = miss(p) / (page[V, 0] / 1500 * 1.5)[:, None]
        c = p[: 9 * n].reshape(-1, 9)
        return np.r_[_calm(e.ravel()), (c[:, 6] - f0) / [LENS.get(v, .5) for v in views], c[:, 7] / .02, c[:, 8] / .005, p[9 * n : 11 * n] / np.repeat([.004 if v in WHOLE else .3 for v in views], 2),
                     (p[11 * n : 11 * n + len(names)] - known)[held] / .002, p[11 * n + len(names) :] / .0015]

    for _ in range(rounds):
        p[: 9 * n] = least_squares(lambda c: residual(np.r_[c, p[9 * n :]]), p[: 9 * n], x_scale="jac", max_nfev=80).x
        p = least_squares(residual, p, x_scale="jac", max_nfev=80).x
    cams, X = unpack(p)
    e = np.linalg.norm(miss(p), axis=1)
    far = {v: {names[i] + ("R" if s > 0 else "L"): round(float(q * np.linalg.norm(X[i] * [s, 1, 1] - cams[v].place) / cams[v].focal * 1000), 1) for vv, i, s, q in zip(V, I, S, e) if views[vv] == v} for v in views}
    return cams, dict(zip(names, X)), far


if __name__ == "__main__":
    flat = {v: drawing(d) for v, d in DRAWN.items()}
    cameras, points, miss = solve(ROUGH, flat["d_right"])
    cameras["n012"], miss["n012"] = later("n012", Camera.rough((0, 1.3, 3.6), (0, .6, .5), 2230, SIZE["n012"]), points, flat["d_right"])
    for v, c in cameras.items():
        print(v, "at", c.place.round(2), "focal", round(c.focal), "bend", c.c[7:].round(3), "axis off", (np.array(c.size) / 2 - np.array(SIZE[v]) / 2).round(), "miss mm: middle", round(float(np.median(list(miss[v].values()))), 1), "worst", sorted(miss[v].items(), key=lambda q: -q[1])[:6])
    for n, p in points.items(): print(n, p.round(4))
    json.dump({v: dict(c.save(), page=SIZE[v]) for v, c in (flat | cameras).items()}, open(HERE / "measured/cameras.json", "w"), indent=1)
    json.dump(dict(points={n: p.round(5).tolist() for n, p in points.items()}, miss_mm=miss), open(HERE / "measured/marks.json", "w"), indent=1)
