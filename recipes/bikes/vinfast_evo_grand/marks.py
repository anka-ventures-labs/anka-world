"""VinFast's own four line drawings of an Evo Grand as measuring cameras, and the cameras of photographs, from corners that both show.

    python3 marks.py            writes measured/cameras.json and measured/marks.json

The owner's manual (ESPCNE2BOL004-01) draws the scooter from the left, the right and the front, square to it and without perspective, and from the rider's place, tipped
towards the eye. Both side drawings lie 1.18 degrees off level and were turned back about the front axle. With 1295 mm between the axles, as published, the tyres
are 233.3 and 233.7 mm in them; 90/90-12 says 233.4. The frame: y = 0 on the ground, z = 0 midway between the axles.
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

# Pages 18, 17 and 16 of the manual at 16 pixels a point, cut at `lo` points from the page's corner. `k`: millimetres a point; `at`: the point that is z = 0 (x = 0)
# and the ground. The one from the front is scaled by heights that the side shows too. The rider's is good for widths only.
MID = (301.07 + 90.505) / 2
DRAWN = {"d_right": dict(lo=(37, 72), size=(4896, 3520), k=6.150, at=(MID, 244.86 + 233.4 / 6.150), way=(0, 0, -1)), "d_left": dict(lo=(36, 53), size=(5056, 3648), k=5.950, at=((79.02 + 296.656) / 2, 232.14 + 233.4 / 5.950), way=(0, 0, 1)),
         "d_front": dict(lo=(92, 75), size=(2016, 1792), k=6.470, at=(154.88, 78.35 + 1276 / 6.470), way=(-1, 0, 0)), "d_rider": dict(lo=(94, 217), size=(1968, 1488), k=6.72, at=(155.3, 220.01 + 1276 / 6.72), way=(1, 0, 0))}
FAR = 400.0
SIZE = {"behind": (1024, 578), "cream": (1540, 1300), "street1": (1920, 1440), "street2": (1920, 1440), "quarter": (1269, 717)}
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
    "lamp_top": ((3533, 1223), .1645, {}, dict(cream=(569.6, 480), quarter=(647, 264.7))),
    "lamp_low": ((3760, 1606), .1780, {}, dict(cream=(500, 621.6), quarter=(629.3, 330))),
    "badge_tip": ((3950, 1572), .0465, {}, dict(cream=(380.8, 609.6), quarter=(561.5, 325.5))),
    "badge_low": ((4058, 1745), .0, {}, dict(cream=(329.6, 676.8), quarter=(533.7, 359))),
    "rim_kink": ((3699, 1765), .22, dict(street1=(1520, 623.6), street2=(1454.5, 687.3)), dict(behind=(280.5, 277), cream=(537.6, 681.6))),
    "mat_tip": ((2160, 2392), .20, dict(street1=(901.8, 921.8), street2=(870, 980)), dict(behind=(418.5, 370), cream=(1009.6, 884), quarter=(778.3, 440))),
    "seam_mat": ((2443, 2408), .19, dict(street1=(1000, 880.9), street2=(959, 932.7)), dict(cream=(896, 890.4))),
    "seam_top": ((2352, 1757), .13, dict(street1=(952.7, 638.2), street2=(909, 705.5)), dict(cream=(918.4, 664.8))),
    "paint_corner": ((1940, 2650), .20, dict(street1=(823.6, 1020), street2=(798, 1074.5)), dict(behind=(441.5, 406), cream=(1073.6, 969.6))),
    "rest_tip": ((1628, 2258), .24, dict(street1=(669, 901.8), street2=(642.7, 971.8)), dict(behind=(463, 358), cream=(1185.6, 833.6), quarter=(832.7, 414.3))),
    "signal_front": ((808, 1703), .15, dict(street1=(282.7, 670), street2=(263.6, 761.8)), dict(behind=(579, 278.5), cream=(1352, 629.6), quarter=(855, 324.3))),
    "signal_back": ((405, 1785), .09, dict(street1=(120, 697.3), street2=(104.5, 787.3)), dict(behind=(639, 290), cream=(1425.6, 658.4))),
    "flap_tip": ((90, 2620), .05, dict(street1=(90, 1003.6), street2=(88.2, 1069)), dict(cream=(1470.4, 904))),
    "tray_bolt": ((2200, 2876), .18, dict(street1=(921.8, 1080.9), street2=(890.9, 1125.5)), {}),
    "arm_bolt": ((1440, 2573), .19, dict(street1=(608, 1003.6), street2=(588, 1062.7)), dict(behind=(500, 399.5), cream=(1192.8, 926.4))),
    "rail_foot": ((1218, 1512), .17, dict(street1=(458.2, 570.9), street2=(434.5, 667.3)), dict(cream=(1254.4, 569.6), quarter=(830, 302.7))),
    "inner_a": ((3600, 1962), .19, dict(street1=(1462.7, 703.6), street2=(1400.9, 760)), dict(behind=(292.5, 301))),
    "hook": ((3258, 1470), .0, dict(street1=(1267, 483.6), street2=(1216, 541.8)), {}),
    "joint": ((3175, 1135), .0, dict(street1=(1232.7, 356), street2=(1181.8, 420.9)), {}),
}
HELD = ("lamp_top", "lamp_low", "badge_tip", "badge_low", "hook", "joint")
ROUGH = {"cream": Camera.rough((-3.6, 1.6, -2.4), (0, .55, 0), 3500, SIZE["cream"]), "street1": Camera.rough((2.0, 1.4, .3), (0, .55, 0), 1500, SIZE["street1"]), "street2": Camera.rough((2.0, 1.5, .4), (0, .55, 0), 1500, SIZE["street2"]),
         "quarter": Camera.rough((-2.4, 1.4, -4.0), (0, .6, 0), 1600, SIZE["quarter"])}
TYRES = {"behind": (683.5, 240.5)}
LENS = dict(street1=.10, street2=.10)          # the others were cut out of advertisements
WHOLE = ("street1", "street2")


def later(view, rough, points):
    """The camera of a picture that the others need not wait for, from their places: the only one from behind. Its lens axis lies in the middle, as in a studio picture that nobody cut.
    The rear tyre's hindmost edge and the front one's foremost help, for wheels tell how far away it stood."""
    seen = [(points[n] * [s, 1, 1], q[view]) for n, (_, _, a, b) in MARKS.items() for s, q in ((1, a), (-1, b)) if view in q]
    X, P = np.array([x for x, _ in seen]), np.array([p for _, p in seen], float)
    ends, at = np.array([[.045, .2334, .8809], [-.030, .2334, -.8809]]), np.array(TYRES[view])
    cam = lambda p: Camera(np.r_[p, 0, 0], SIZE[view])
    p = least_squares(lambda p: np.r_[_calm(((cam(p).project(X)[0] - P) / .7).ravel()), (cam(p).project(ends)[0][:, 0] - at) / 1.5], rough.c[:7], x_scale="jac", max_nfev=500).x
    c = cam(p)
    mm = np.linalg.norm(c.project(X)[0] - P, axis=1) * np.linalg.norm(X - c.place, axis=1) / c.focal * 1000
    return c, dict(zip([n for n, (_, _, a, b) in MARKS.items() for q in (a, b) if view in q], mm.round(1).tolist()))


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
    cameras["behind"], miss["behind"] = later("behind", Camera.rough((-3.5, 1.2, 4), (0, .55, .1), 2000, SIZE["behind"]), points)
    for v, c in cameras.items():
        print(v, "at", c.place.round(2), "focal", round(c.focal), "bend", c.c[7:].round(3), "axis off", (np.array(c.size) / 2 - np.array(SIZE[v]) / 2).round(), "miss mm: middle", round(float(np.median(list(miss[v].values()))), 1), "worst", sorted(miss[v].items(), key=lambda q: -q[1])[:6])
    for n, p in points.items(): print(n, p.round(4))
    json.dump({v: dict(c.save(), page=SIZE[v]) for v, c in (flat | cameras).items()}, open(HERE / "measured/cameras.json", "w"), indent=1)
    json.dump(dict(points={n: p.round(5).tolist() for n, p in points.items()}, miss_mm=miss), open(HERE / "measured/marks.json", "w"), indent=1)
