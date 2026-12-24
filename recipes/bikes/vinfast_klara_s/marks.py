"""VinFast's own four drawings of a Klara S as measuring cameras, and the cameras of the photographs, from corners that both show.

    python3 marks.py            writes measured/cameras.json and measured/marks.json

The owner's manual of 2022 draws the scooter straight from the left, right, front and from the rider's place, in lines. Their scale: both tyres, the
published length, height, width and clearance agree with it to a few millimetres (see DRAWN). So a corner's height and its place along the scooter come from
the side drawing, and only how far out it lies is left for the photographs. Pixels are of the sizes in SIZE. The frame: y = 0 on the ground, z = 0
midway between the axles.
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

# Pages 18, 19, 16 and 17 of the manual at 16 pixels a point, cut at `lo` points from the page's corner. `k`: millimetres a point; `at`: the point that is
# z = 0 (x = 0) and the ground. The side drawings are scaled by the wheels: 1321 mm between the axles, tyres of 258.5 and 235.8 mm. Those from the front by
# the heights that the side shows too and by the width over the grips.
DRAWN = {"d_right": dict(lo=(34, 41), size=(5056, 3888), k=6.165, at=(196.74, 273.28), way=(0, 0, -1)), "d_left": dict(lo=(38, 41), size=(5120, 3920), k=6.1025, at=(193.54, 274.81), way=(0, 0, 1)),
         "d_front": dict(lo=(47, 40), size=(3632, 3440), k=3.970, at=(166.35, 398.8), way=(-1, 0, 0)), "d_rider": dict(lo=(46, 41), size=(3856, 3232), k=3.520, at=(166.15, 431.6), way=(1, 0, 0))}
FAR = 400.0
SIZE = {"display": (1920, 1440), "autocar": (1200, 795), "grey_right": (1920, 1440), "blue_front": (512, 700), "black_front": (1920, 3413), "grey_front": (1920, 2560), "grey_quarter": (1920, 1440), "red_right": (1920, 1440), "grey_rear": (1280, 1707), "black_rear": (1920, 3413)}
SIZE |= {v: d["size"] for v, d in DRAWN.items()}


def drawing(d):
    """A drawing has no lens: a camera 400 m away comes to the same, within a tenth of a millimetre."""
    way = np.array(d["way"], float)
    # A pixel (i, j) is at way * (lo + i / 16 - at) * k across, and (at - lo - j / 16) * k up.
    scale = d["k"] / 16 / 1000
    mid = np.array(d["size"]) / 2 / 16 + d["lo"]
    centre = way * (mid[0] - d["at"][0]) * d["k"] / 1000 + [0, (d["at"][1] - mid[1]) * d["k"] / 1000, 0]
    ahead = np.cross([0, 1, 0], way)
    turn = Rotation.from_matrix(np.stack([way, [0, -1, 0], ahead]))
    return Camera(np.r_[turn.as_rotvec(), centre - ahead * FAR, np.log(FAR / scale), 0, 0], d["size"])


# name: pixel in the right drawing (or None), rough x of the right one, then where photographs show the right one and the left one
MARKS = {
    "ind_tip": ((3680, 1716), .176, dict(grey_front=(637, 962), red_right=(1404.5, 621.8), grey_right=(1472.5, 436.7), blue_front=(148.2, 254.5), black_front=(685, 1708.8)), dict(grey_front=(1214, 1153), grey_quarter=(580, 614.5), display=(565.3, 557.4), autocar=(801.8, 259.3), blue_front=(363.6, 256.8), black_front=(1218.8, 1718.8))),
    "ind_low": ((4163, 2078), .054, dict(grey_front=(701, 1274), red_right=(1548.2, 761.8), grey_right=(1660, 610), blue_front=(218.2, 345.5), black_front=(878.8, 1902.5)), dict(grey_front=(898, 1341), grey_quarter=(427.3, 718.2), display=(395.3, 692), autocar=(672, 337), blue_front=(289.1, 345.5), black_front=(1057.5, 1906.3))),
    "ind_corner": ((3980, 1898), .108, dict(grey_front=(670, 1118), red_right=(1496.4, 692.7), grey_right=(1593.3, 528.3), blue_front=(187.3, 300.9), black_front=(795, 1800)), dict(grey_front=(1048, 1247), grey_quarter=(484.5, 668.2), display=(452, 630), autocar=(725.5, 297.1), blue_front=(325.5, 300.9), black_front=(1135, 1803.8))),
    "screw_low": ((3555, 3030), .15, dict(grey_front=(546, 1577), red_right=(1309, 1131.8), grey_right=(1415, 1071.7), blue_front=(167.7, 488.6), black_front=(710, 2338.8)), dict(grey_quarter=(650.9, 1077.3), display=(690, 1027.4), autocar=(813.8, 540.4), blue_front=(341.4, 490.9), black_front=(1153.8, 2338.8))),
    "seam_low": ((3448, 3002), .17, dict(grey_right=(1375, 1062.5)), dict(display=(730, 1024.7))),
    "mat_screw0": ((3455, 1512), .13, dict(black_rear=(1180, 895), grey_rear=(846, 331.5)), dict(black_rear=(645, 891.7))),
    "mat_screw1": ((3652, 2125), .17, dict(red_right=(1376.4, 784.5), grey_right=(1460, 626.7), black_rear=(1195, 1180), grey_rear=(929.6, 496.7)), dict(grey_quarter=(602.7, 767.3), display=(603.7, 720.5))),
    "mat_screw2": ((3452, 2870), .14, dict(red_right=(1274.5, 1070.9), grey_right=(1366.7, 986.7)), dict(grey_quarter=(684.5, 1026.4), display=(720.5, 971))),
    "shield_tip": ((3562, 1345), .10, dict(grey_right=(1391.7, 295.8)), dict(display=(580, 368))),
    "flank_mat": ((2212, 2795), .18, dict(red_right=(798.2, 1007.3), grey_right=(785.8, 925.8)), dict(grey_quarter=(1123.6, 987.3), display=(1154.4, 866.1), autocar=(975.6, 484.7))),
    "trim_tip": ((2612, 3155), .17, dict(red_right=(938.2, 1166.4), grey_right=(960, 1121.7)), dict(grey_quarter=(989, 1120.9), display=(1037.2, 1016.7), autocar=(946.5, 555.6))),
    "pocket": ((2050, 2838), .20, dict(red_right=(718.2, 1033.6), grey_right=(698.7, 955.5)), dict(grey_quarter=(1190.9, 1014.5), display=(1225, 885.6), autocar=(1012.7, 489))),
    "rail_foot": ((1095, 2025), .15, dict(grey_rear=(815.8, 709.5), red_right=(389, 688), grey_right=(331.6, 548.4)), dict(grey_quarter=(1520, 721.8), display=(1514.4, 547.8), autocar=(1063.6, 357.5))),
    # The middle of the rail across the back: the view from behind and above would swing about the line from the screws to the tail without it.
    "rail_low": ((440, 1740), .0, dict(black_rear=(1008, 2444)), {}),
    "rail_top": ((552, 1698), .0, dict(black_rear=(1005, 2281)), {}),
    "key": ((3405, 1590), .09, dict(grey_right=(1330, 403), red_right=(1269, 567), black_rear=(1057, 957), grey_rear=(781.5, 377.8)), {}),
    "tail_seam_low": ((206, 2478), .06, dict(grey_rear=(681, 1218.4), black_rear=(1250, 3233)), dict(black_rear=(817.4, 3249))),
    "tail_seam_crease": ((204, 2419), .08, dict(grey_rear=(673, 1186.8), black_rear=(1267.4, 3210.5)), dict(black_rear=(804, 3226))),
    "reflector_top": ((284, 2555), .05, dict(grey_rear=(663, 1248.4)), dict(grey_rear=(527.4, 1266))),
    "reflector_low": ((284, 2637), .05, dict(grey_rear=(666.8, 1285.8)), dict(grey_rear=(537.9, 1306.8))),
}
WIDTH = {"ind_tip": (1060, 2632), "ind_low": (1654, 3199), "ind_corner": (1387, 2922), "mat_screw0": (2709, 2388), "key": (2332, 2519), "rail_low": (1922, 2700), "rail_top": (1922, 2700)}       # pixels in the drawing from the front, and the last four in the rider's
ROUGH = {"display": Camera.rough((-2.2, 1.3, -.9), (0, .55, .05), 1450, SIZE["display"]), "autocar": Camera.rough((-2.5, 1.2, -3.8), (0, .55, 0), 2200, SIZE["autocar"]),
         "grey_right": Camera.rough((2.3, 1.0, .0), (0, .55, 0), 1720, SIZE["grey_right"]), "blue_front": Camera.rough((0, 1.3, -3.2), (0, .65, 0), 800, SIZE["blue_front"]),
         "black_front": Camera.rough((0, 1.2, -3.0), (0, .65, 0), 2939, SIZE["black_front"]), "grey_rear": Camera.rough((.7, 1.6, 2.2), (0, .6, .2), 1327, SIZE["grey_rear"]),
         "grey_front": Camera.rough((-.8, 1.35, -2.0), (0, .5, -.3), 1991, SIZE["grey_front"]), "grey_quarter": Camera.rough((-2.2, 1.0, -.6), (0, .55, 0), 1518, SIZE["grey_quarter"]),
         "red_right": Camera.rough((2.2, 1.1, .1), (0, .55, 0), 1493, SIZE["red_right"]),
         "black_rear": Camera.rough((.0, 2.0, 2.2), (0, .7, .2), 2939, SIZE["black_rear"])}
LENS = {v: .06 for v in ("grey_right", "grey_front", "grey_quarter", "red_right", "black_front", "grey_rear", "black_rear")}      # these say in their files what lens took them
WHOLE = ("display", "black_front", "grey_rear", "grey_front", "black_rear")       # as large as the sensor: the lens axis is in the middle. Others were straightened and cut


def solve(rough, side, front, rider, rounds=3):
    """Cameras, and x of every pair, with y and z from the drawing (free to 1.5 mm, for the thickness of its lines and of a bent bracket)."""
    views, names = list(rough), list(MARKS)
    base = np.array([side.place + (lambda d: d * (-side.place[0] / d[0]))(side.sight([MARKS[n][0]])[0]) for n in names])
    seen = [(views.index(v), i, s, p) for i, n in enumerate(names) for s, q in ((1, MARKS[n][2]), (-1, MARKS[n][3])) for v, p in q.items()]
    V, I, S, P = (np.array(q) for q in zip(*seen))
    P = P.astype(float)
    n = len(views)
    # Those that the drawing from the front shows have their distance from the middle from there.
    known = np.array([np.nan if m not in WIDTH else (lambda c: c.place[0] + c.sight([WIDTH[m]])[0][0] * FAR)(front if m[:3] == "ind" else rider) for m in names])
    held = ~np.isnan(known)
    page = np.array([rough[v].size for v in views], float)
    start = np.r_[np.concatenate([rough[v].c for v in views]), np.zeros(2 * n), [MARKS[m][1] for m in names], np.zeros(2 * len(names))]

    def unpack(p):
        off = p[9 * n : 11 * n].reshape(-1, 2)
        cams = {v: Camera(p[9 * i : 9 * i + 9], tuple(page[i] + 2 * off[i] * page[i][0])) for i, v in enumerate(views)}
        x, d = p[11 * n : 11 * n + len(names)], p[11 * n + len(names) :].reshape(-1, 2)
        return cams, np.c_[x, base[:, 1:] + d]

    def miss(p):
        cams, X = unpack(p)
        e = np.zeros((len(P), 2))
        for i, v in enumerate(views):
            k = V == i
            e[k] = cams[v].project(X[I[k]] * np.c_[S[k], np.ones((k.sum(), 2))])[0] - P[k]
        return e

    def residual(p):
        e = miss(p) / (page[V, 0] / 1500 * 1.5)[:, None]
        c = p[: 9 * n].reshape(-1, 9)
        f0 = np.array([rough[v].c[6] for v in views])
        return np.r_[_calm(e.ravel()), (c[:, 6] - f0) / [LENS.get(v, .3) for v in views], c[:, 7] / .02, c[:, 8] / .005, p[9 * n : 11 * n] / np.repeat([.004 if v in WHOLE else .06 for v in views], 2), (p[11 * n : 11 * n + len(names)] - known)[held] / .002, p[11 * n + len(names) :] / .0015]

    p = start
    cam_only = np.r_[: 9 * n]
    for _ in range(rounds):
        p[cam_only] = least_squares(lambda c: residual(np.r_[c, p[9 * n :]]), p[cam_only], x_scale="jac", max_nfev=60).x
        p = least_squares(residual, p, x_scale="jac", max_nfev=80).x
    cams, X = unpack(p)
    e = np.linalg.norm(miss(p), axis=1)
    far = {v: {names[i] + ("R" if s > 0 else "L"): round(float(q * np.linalg.norm(X[i] * [s, 1, 1] - cams[v].place) / cams[v].focal * 1000), 1) for vv, i, s, q in zip(V, I, S, e) if views[vv] == v} for v in views}
    return cams, dict(zip(names, X)), far


if __name__ == "__main__":
    flat = {v: drawing(d) for v, d in DRAWN.items()}
    cameras, points, miss = solve(ROUGH, flat["d_right"], flat["d_front"], flat["d_rider"])
    for v, c in cameras.items():
        print(v, "at", c.place.round(2), "focal", round(c.focal), "bend", c.c[7:].round(3), "axis off", (np.array(c.size) / 2 - np.array(SIZE[v]) / 2).round(), "miss mm: middle", round(float(np.median(list(miss[v].values()))), 1), "worst", sorted(miss[v].items(), key=lambda q: -q[1])[:5])
    for n, p in points.items(): print(n, p.round(4))
    json.dump({v: dict(c.save(), page=SIZE[v]) for v, c in (flat | cameras).items()}, open(HERE / "measured/cameras.json", "w"), indent=1)
    json.dump(dict(points={n: p.round(5).tolist() for n, p in points.items()}, miss_mm=miss), open(HERE / "measured/marks.json", "w"), indent=1)
