"""The cameras of Honda's turntable of a Vision (2025, sports version), from corners that several of its eight pictures show and from its round wheels.

    python3 marks.py            writes measured/cameras.json and measured/marks.json

t0 to t7 go round the scooter: t0 from the front, t2 from the left, t4 from behind, t6 from the right. 2363 x 1575 pixels. Each corner is one unknown place on the right and its
reflection. The bar stands a little turned, so what sits on it is weighed lightly. The frame: y = 0 on the ground, z = 0 midway between the axles, which are 1277 mm apart, as published.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles.photos import Camera, _calm

AXLES = 1.277
RF, RR = .2752, .2588
SIZE = {f"t{i}": (2363, 1575) for i in range(8)}
# name: (rough x, y, z), its pixels on the right, and on the left. The bike's right is the left of a picture from the front.
MARKS = {
    "notch": ((.17, .555, .20), dict(t6=(1137, 786), t7=(1062, 783), t5=(1233, 791)), dict(t2=(1229, 789), t1=(1309, 785), t3=(1127, 794))),
    "mat_low": ((.17, .270, -.27), dict(t6=(1584, 1086), t7=(1360, 1109), t5=(1592, 1058)), dict(t2=(784, 1081), t1=(1004.5, 1107), t3=(770, 1051))),
    "lens_top": ((.13, .870, -.35), dict(t7=(1433, 484), t0=(1010, 484), t6=(1646, 486)), dict(t1=(932, 481), t0=(1360, 484), t2=(719, 479))),
    "lens_low": ((.04, .665, -.50), dict(t7=(1671, 694), t0=(1130, 700)), dict(t1=(684, 686), t0=(1230, 700))),
    "guard_tip": ((0, .540, -.80), dict(t6=(2076, 826), t2=(284, 817), t1=(422, 856), t7=(1947, 866), t3=(532, 786), t5=(1831, 796)), {}),
    "skirt": ((.11, .500, -.46), dict(t7=(1551, 875), t0=(1057, 886), t6=(1751, 856), t5=(1660, 830)), dict(t1=(820, 873), t0=(1314, 886), t2=(614, 847), t3=(708, 816))),
    "axle_f": ((.10, RF, -AXLES / 2), dict(t6=(1904, 1100), t7=(1709, 1153), t5=(1766, 1051), t0=(1076, 1175)), dict(t2=(456, 1093), t1=(658, 1147), t3=(600, 1043), t0=(1290, 1175))),
    "grip": ((.33, 1.02, -.13), dict(t6=(1446, 356), t7=(1155, 344), t5=(1597, 352), t3=(1205, 370), t4=(1502, 360)), dict(t2=(925, 344), t1=(1218, 344), t3=(773, 346), t5=(1166, 372), t4=(870, 362))),
    "rail_tip": ((.06, .865, 1.0), dict(t7=(578, 491), t5=(428, 495)), dict(t1=(1793, 495), t3=(1937, 504))),
    "lamp_tip": ((.02, .80, .98), dict(t6=(345, 544), t5=(449, 554)), dict(t2=(2017, 552), t3=(1915, 560))),
    "signal": ((.17, .70, .82), dict(t4=(1377, 628), t5=(690, 618)), dict(t4=(1014, 628), t3=(1677, 632))),
    "flap": ((.05, .310, 1.05), dict(t4=(1236, 1132), t5=(403, 1081), t3=(1998, 1082), t6=(259, 1020)), dict(t4=(1136, 1132), t5=(361, 1075), t3=(1955, 1089), t2=(2104, 1027))),
    "plate_top": ((.12, .55, .93), dict(t4=(1308, 833), t5=(564, 813), t3=(1929, 808)), dict(t4=(1078, 833), t5=(442, 800), t3=(1802, 818))),
    "plate_low": ((.12, .43, .99), dict(t4=(1305, 992), t5=(501, 962), t3=(1994, 957)), dict(t4=(1077, 990), t5=(376, 944), t3=(1860, 973))),
    "seam_low": ((.13, .180, -.27), dict(t7=(1428, 1198), t6=(1585, 1165)), dict(t1=(938, 1198), t2=(782, 1167))),
    "badge_low": ((.04, .850, -.45), dict(t0=(1144, 526), t7=(1607, 515), t1=(722, 515)), dict(t0=(1224, 526), t7=(1645, 520), t1=(749, 517))),
    "bolt_a": ((.22, .34, .62), dict(t6=(591, 1027), t7=(641, 986), t5=(825, 1062)), {}),
    "bolt_b": ((.21, .27, .45), dict(t6=(761, 1095), t7=(748, 1059), t5=(973, 1120)), {}),
    "red_low": ((.18, .63, .62), dict(t6=(700, 715), t7=(742, 698), t5=(889, 727), t4=(1366, 732)), dict(t2=(1672, 720), t1=(1634, 705), t3=(1474, 732), t4=(1006, 730))),
    "grey_low": ((.19, .57, .52), dict(t6=(812, 770), t7=(795, 744), t5=(995, 780), t4=(1380, 784)), dict(t2=(1561, 773), t1=(1572, 761), t3=(1365, 781), t4=(990, 779))),
    "line_front": ((.16, .62, -.41), dict(t6=(1723, 736), t7=(1496, 748), t0=(1012, 752), t5=(1676, 720)), dict(t2=(641, 726), t1=(861, 744), t0=(1353, 750), t3=(691, 710))),
    "line_back": ((.20, .64, -.31), dict(t6=(1614, 709), t7=(1375, 715), t5=(1630, 697)), dict(t2=(748, 703), t1=(985, 715), t3=(736, 689))),
}
ROUGH = {f"t{i}": Camera.rough(at, (0, .6, 0), 6200, SIZE["t0"]) for i, at in enumerate([(0, .8, -6.2), (-4.4, .8, -4.4), (-6.2, .7, 0), (-4.4, 1.0, 4.4), (0, 1.0, 6.2), (4.4, 1.0, 4.4), (6.2, .7, 0), (4.4, .8, -4.4)])}
LOOSE = ()
ON_AXLE = {"axle_f": (RF, -AXLES / 2)}          # its nuts lie on it
# Circles: (z, y, x, radius) and where a picture has them leftmost, rightmost, highest and lowest: the tyres' outer circles from both sides.
F, B, RIM = -AXLES / 2, AXLES / 2, .2032
CIRCLES = {"t2": [((F, RF, 0, RF), (198, 736, 815, None)), ((B, RR, 0, RR), (None, 1986, 844, None))], "t6": [((F, RF, 0, RF), (1624, 2159.5, 822, None)), ((B, RR, 0, RR), (371, None, 840, None))]}
RING = np.linspace(0, 2 * np.pi, 90, endpoint=False)


def solve(rounds=3):
    views, names = list(ROUGH), list(MARKS)
    seen = [(views.index(v), i, s, p) for i, n in enumerate(names) for s, q in ((1, MARKS[n][1]), (-1, MARKS[n][2])) for v, p in q.items() if v in views]
    V, I, S_, P = (np.array(q) for q in zip(*seen))
    P, start = P.astype(float), np.array([MARKS[m][0] for m in names])
    n, one = len(views), start[:, 0] == 0
    page = np.array([SIZE[v] for v in views], float)
    # A corner is set to about a pixel and a half of a picture 1500 wide, but to no better than two thirds of a pixel in the small ones.
    sigma = np.maximum(page[:, 0] / 1500 * 1.5, .7)
    f0 = np.array([ROUGH[v].c[6] for v in views])
    p = np.r_[np.concatenate([ROUGH[v].c for v in views]), np.zeros(2 * n), start.ravel(), RIM]

    def unpack(p):
        off = p[9 * n : 11 * n].reshape(-1, 2)
        return {v: Camera(p[9 * i : 9 * i + 9], tuple(page[i] + 2 * off[i] * page[i][0])) for i, v in enumerate(views)}, p[11 * n : -1].reshape(-1, 3)

    def miss(p):
        cams, X = unpack(p)
        e = np.zeros((len(P), 2))
        for i, v in enumerate(views):
            k = V == i
            e[k] = cams[v].project(X[I[k]] * np.c_[S_[k], np.ones((k.sum(), 2))])[0] - P[k]
        return e

    def rings(cams, rim):
        out = []
        for v, rows in CIRCLES.items():
            for (z, y, x, r), want in rows:
                r = rim if r == RIM else r
                q = cams[v].project(np.c_[np.full(90, x), y + r * np.sin(RING), z + r * np.cos(RING)])[0]
                out += [(a - b) / sigma[views.index(v)] for a, b in zip((q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()), want) if b is not None]
        return np.array(out)

    def residual(p):
        cams, X = unpack(p)
        c = p[: 9 * n].reshape(-1, 9)
        turned = [i for i, v in enumerate(views) if v[0] == "t"]
        return np.r_[_calm((miss(p) / sigma[V][:, None]).ravel()), _calm(rings(cams, p[-1])), (c[:, 6] - f0) / .6, c[:, 7] / .02, c[:, 8] / .005, p[9 * n : 11 * n] / np.repeat([.3 if v in LOOSE else .02 for v in views], 2),
                     (c[turned, 6] - c[turned, 6].mean()) / .03,          # one lens for all of the turntable
                     X[one, 0] / .001, np.ravel([X[names.index(k), 1:] - at for k, at in ON_AXLE.items()]) / .001, ((X - start) / .15).ravel(), (p[-1] - RIM) / .003]

    for _ in range(rounds):
        p[: 9 * n] = least_squares(lambda c: residual(np.r_[c, p[9 * n :]]), p[: 9 * n], x_scale="jac", max_nfev=80).x
        p = least_squares(residual, p, x_scale="jac", max_nfev=60).x
    cams, X = unpack(p)
    e = np.linalg.norm(miss(p), axis=1)
    far = {v: {names[i] + ("" if one[i] else "R" if s > 0 else "L"): round(float(q * np.linalg.norm(X[i] * [s, 1, 1] - cams[v].place) / cams[v].focal * 1000), 1) for vv, i, s, q in zip(V, I, S_, e) if views[vv] == v} for v in views}
    return cams, dict(zip(names, X)), far, rings(cams, p[-1]), p[-1]


if __name__ == "__main__":
    cameras, points, miss, round_, rim = solve()
    for v, c in cameras.items():
        worst = sorted(miss[v].items(), key=lambda q: -q[1])
        print(v, "at", c.place.round(2), "focal", round(c.focal), "bend", c.c[7:].round(3), "axis off", (np.array(c.size) / 2 - np.array(SIZE[v]) / 2).round(), "miss mm: middle", round(float(np.median(list(miss[v].values()))), 1), "worst", worst[:6])
    print("circles", round_.round(1), "rim", round(rim, 4))
    for n, p in points.items(): print(n, p.round(4))
    json.dump({v: dict(c.save(), page=SIZE[v]) for v, c in cameras.items()}, open(HERE / "measured/cameras.json", "w"), indent=1)
    json.dump(dict(points={n: p.round(5).tolist() for n, p in points.items()}, miss_mm=miss, rim=round(float(rim), 4)), open(HERE / "measured/marks.json", "w"), indent=1)
