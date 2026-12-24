"""The cameras of Honda's own pictures of a Wave Alpha 110, from corners that several of them show and from its round wheels.

    python3 marks.py            writes measured/cameras.json and measured/marks.json

`side` is a large studio picture from the right (2023, silver fork legs), t0 to t7 a turntable of eight (2024, black legs), `cat` the black one on the catalogue's cover. Pixels are of the sizes in
SIZE. A bike is the same on both sides but for its engine, so each corner is one unknown place on the right and its reflection. The frame: y = 0 on the ground, z = 0 midway between the
axles, which are 1224 mm apart, as published. The tyres' outer circles follow from their sizes, 70/90-17 and 80/90-17, and from the side picture.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles.photos import Camera, _calm

AXLES = 1.224
RF, RR = .2790, .2880
SIZE = {"side": (3543, 2362), "cat": (3508, 2481), **{f"t{i}": (860, 574) for i in range(8)}}
# name: (rough x, y, z), its pixels on the right, and on the left. The bike's right is the left of a picture from the front.
MARKS = {
    "lamp_tip": ((.05, .807, .905), dict(side=(238, 825), t5=(187.5, 171)), dict(t2=(749.6, 206), t3=(677, 169))),
    "lamp_front": ((.10, .710, .770), dict(side=(478, 988), t5=(273, 210)), dict(t2=(701.5, 237), t3=(594, 211))),
    "panel_tip": ((.12, .512, .108), dict(side=(1623, 1345), t5=(463, 297.5), cat=(671, 1602)), dict(t2=(455, 310), t3=(409, 293), t1=(494, 313))),
    "seat_nose": ((.10, .669, .062), dict(side=(1713, 1070), cat=(817, 1455)), dict(t1=(452, 260))),
    "screw": ((.14, .673, -.266), dict(side=(2286, 1062), t5=(566, 236.5)), dict(t2=(313.5, 246), t3=(308.5, 230))),
    "honda_a": ((.16, .600, -.313), dict(side=(2366, 1195), t5=(590, 269)), dict(t2=(297, 279), t3=(284, 261))),
    "honda_b": ((.16, .585, -.202), dict(side=(2174, 1217), t5=(554, 268.5)), dict(t2=(334, 279), t3=(318, 261))),
    "wedge": ((.13, .478, .013), dict(side=(1798, 1403), t5=(489, 310), cat=(734, 1637)), dict(t2=(418.8, 321.5), t3=(384, 301.5), t1=(467, 325))),
    "leg_tip": ((.10, .160, -.203), dict(side=(2176, 1957), t5=(550, 427.5), cat=(843, 1994), t0=(371.5, 429)), dict(t2=(335.5, 438.5), t3=(320.5, 417.5), t1=(414, 441.5), t0=(442, 430))),
    "nose": ((0, .711, -.524), dict(side=(2735, 998), t2=(216, 233)), {}),
    "guard_tip": ((0, .558, -.786), dict(side=(3191, 1262), t2=(114, 288), t1=(212, 294.5), cat=(1486, 1592), t3=(207, 271), t5=(670, 279.5)), {}),
    "grip": ((.33, 1.008, -.160), dict(side=(2103, 479), t0=(284, 134.5), t5=(612, 112), t4=(526, 124)), dict(t2=(362, 123.5), t0=(530, 134.5), t1=(493, 137), t3=(270, 111), t4=(294, 124), t5=(422, 125.5))),
    "stalk": ((.21, 1.03, -.252), dict(side=(2263, 435), t0=(337, 120)), dict(t2=(322.7, 113), t1=(427.5, 125), t0=(476, 120))),
    "mirror_top": ((.33, 1.21, -.20), dict(t0=(296, 44.5), t4=(508, 43), t5=(621, 20.5), t3=(425, 37), t1=(318, 57)), dict(t0=(520, 45.5), t4=(309, 43), t3=(265, 18), t5=(448, 37), t1=(469, 42))),
    "rail_tip": ((0, .865, .855), dict(t4=(409, 178.5), side=(323, 728)), {}),
    "shield_top": ((.11, .885, -.29), dict(t0=(353, 178)), dict(t0=(460, 178))),
    "axle_f": ((.10, .279, -.612), dict(side=(2908, 1772), t0=(367, 404), cat=(1213, 1907), t5=(649, 387)), dict(t2=(175.4, 402), t1=(290, 412), t3=(223, 377), t0=(446, 404))),
    "axle_r": ((.11, RR, AXLES / 2), dict(side=(728, 1761)), dict(t2=(646.5, 403))),
    "flap": ((0, .355, .985), dict(side=(46, 1508), t2=(791, 351.5), t1=(697, 349), t3=(716, 341)), {}),
    "knee": ((.13, .330, -.170), dict(side=(2168, 1632), cat=(789, 1768)), dict(t1=(440, 372))),
    "plate_top": ((.095, .640, .855), dict(t4=(446, 264.5), t5=(240, 245)), dict(t2=(731, 271.5), t4=(366, 264.5), t3=(622, 245.5))),
    "plate_low": ((.095, .520, .930), dict(t4=(446, 316), t5=(214, 304)), dict(t2=(762, 309), t4=(366, 316), t3=(646, 299))),
    "peg_r": ((.29, .270, -.03), dict(t0=(307, 386), t5=(535, 394)), {}),
    "peg_l": ((-.29, .270, -.03), dict(t0=(503.5, 387), t3=(333, 383)), {}),
}
ROUGH = {"side": Camera.rough((5, .7, 0), (0, .7, 0), 8700, SIZE["side"]), "cat": Camera.rough((3.0, .9, -3.6), (.0, .6, 0), 5200, SIZE["cat"]),
         "t0": Camera.rough((0, .75, -6), (0, .6, 0), 2050, SIZE["t0"]), "t1": Camera.rough((-4, .8, -4.2), (0, .55, 0), 2050, SIZE["t1"]), "t2": Camera.rough((-6, .6, 0), (0, .6, 0), 2250, SIZE["t2"]), "t3": Camera.rough((-4, 1.3, 4.2), (0, .6, 0), 2050, SIZE["t3"]),
         "t4": Camera.rough((0, 1.2, 6), (0, .6, 0), 2050, SIZE["t4"]), "t5": Camera.rough((4, 1.3, 4.2), (0, .6, 0), 2050, SIZE["t5"])}
ON_AXLE = {"axle_f": (RF, -AXLES / 2), "axle_r": (RR, AXLES / 2)}          # their nuts lie on them
LOOSE = ("cat",)          # cut out of a larger picture, whose middle may be anywhere
# Circles: (z, y, x, radius) and where a picture has them leftmost, rightmost, highest and lowest. The tyres' outer circles in the side picture, else the edge of the near rim.
F, B, RIM = -AXLES / 2, AXLES / 2, .2205
CIRCLES = {"side": [((F, RF, 0, RF), (2403, 3372, 1275, None)), ((B, RR, 0, RR), (255, None, 1249, None))],
           "t1": [((F, RF, -.021, RIM), (202.5, None, 321.5, 499)), ((B, RR, -.023, RIM), (None, 653.5, None, 473.5))],
           "t2": [((F, RF, 0, RF), (68.5, 282, 294.6, None)), ((B, RR, 0, RR), (None, 745.8, 294.6, None))],
           "t3": [((F, RF, -.021, RIM), (188.5, None, None, 456)), ((B, RR, -.023, RIM), (None, 641.5, 299.5, 485.5))],
           "t5": [((F, RF, .021, RIM), (None, 682, None, 467)), ((B, RR, .023, RIM), (218.5, None, None, 487.5))],
           "cat": [((F, RF, .021, RIM), (1074, 1482, 1649, 2190))]}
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
