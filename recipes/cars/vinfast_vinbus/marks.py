"""The same corners in six photographs of two buses of one kind, and where the cameras stood. Writes measured/cameras.json and measured/points.json.

The scale comes from the number plates, 330 x 165 mm by Vietnamese rule, for no published size of this bus of 2021 was found. Tyres and width check it.
The telephone is one, so its lens is one. Two pictures are cropped by their author: there the lens axis is free."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent.parent.parent / "tools")]
from vehicles.photos import Camera

FULL = 1920, 1440
# crop: photograph, corner, pixels of the photograph for one of the crop
C = dict(s1=("14", 0, 500, 860 / 1500), s2=("14", 780, 500, 860 / 1500), f=("09", 0, 0, 1.28), a=("10", 780, 120, 1060 / 1500), t=("10", 0, 0, 1.28), r=("02", 540, 80, 1160 / 1500), n=("15", 180, 450, 920 / 1500), m=("15", 1000, 380, 860 / 1500), q=("11", 250, 200, 1670 / 1500))
# name: rough place (x right, y up, z back from the middle between the axles), places in the crops. R is the car's right
M = {
    "wfR": ((1.2, .48, -2.9), dict(s2=(972, 778), a=(75, 1335))), "wrR": ((1.2, .48, 2.9), dict(s1=(880, 765), q=(970, 830))), "wfL": ((-1.2, .48, -2.9), dict(n=(322, 857))), "wrL": ((-1.2, .48, 2.9), dict(n=(1290, 935))),
    "pfRt": ((.165, .72, -5), dict(f=(757, 879), a=(1253, 1363))), "pfLt": ((-.165, .72, -5), dict(f=(886, 877), a=(1338, 1348))), "pfRb": ((.165, .56, -5), dict(f=(757, 944), a=(1264, 1460))), "pfLb": ((-.165, .56, -5), dict(f=(886, 942), a=(1349, 1447))),
    "prLt": ((-.165, .72, 5), dict(r=(860, 1352), q=(275, 851), m=(935, 1100))), "prRt": ((.165, .72, 5), dict(r=(1020, 1345), q=(349, 857), m=(1040, 1095))), "prLb": ((-.165, .56, 5), dict(r=(880, 1443), q=(260, 900), m=(950, 1160))), "prRb": ((.165, .56, 5), dict(r=(1030, 1437), q=(332, 913), m=(1052, 1158))),
    "bf": ((0, 1.0, -5.1), dict(f=(817, 815), a=(1268, 1270))), "bfR": ((.12, 1.2, -5), dict(f=(769, 727), a=(1224, 1152))), "bfL": ((-.12, 1.2, -5), dict(f=(861, 727), a=(1291, 1147))),
    "br": ((0, 1.6, 5.1), dict(r=(953, 866), q=(303, 563), m=(1007, 706))), "brL": ((-.1, 1.75, 5), dict(r=(915, 783), q=(285, 517), m=(981, 640))), "brR": ((.1, 1.75, 5), dict(r=(990, 783), q=(322, 517), m=(1034, 641))),
    "roofs": ((1.2, 2.7, -1.6), dict(s2=(793, 216), t=(543, 320))), "hingeR": ((1.2, 1.7, -2.9), dict(s2=(998, 505), t=(651, 568))), "hingeL": ((-1.2, 1.7, -2.9), dict(n=(306, 540))),
    "dt": ((1.23, 1.7, -4.0), dict(s2=(1190, 500), a=(312, 848))), "db": ((1.23, .4, -4.0), dict(s2=(1190, 822), a=(296, 1490))), "dg": ((1.23, .3, -4.0), dict(s2=(1190, 848), a=(294, 1545))),
    "eb": ((1.23, .4, -4.8), dict(s2=(1408, 822), a=(655, 1605))), "eg": ((1.23, .33, -4.8), dict(s2=(1408, 838), a=(657, 1650))), "et": ((1.23, 1.15, -4.8), dict(s2=(1408, 655), a=(663, 1197))),
    "gR": ((1.23, .35, 4), dict(s1=(596, 841), q=(880, 930))), "gL": ((-1.23, .35, 4), dict(m=(163, 1243), r=(105, 1445))), "hR": ((1.23, 1.6, 4.9), dict(s1=(190, 492), q=(679, 595))), "hL": ((-1.23, 1.6, 4.9), dict(m=(515, 745), r=(275, 912))),
    "iR": ((1.23, .45, 4.9), dict(s1=(176, 806), q=(681, 985))), "iL": ((-1.23, .45, 4.9), dict(m=(518, 1222), r=(277, 1510))),
    "j1": ((1.2, .4, 1.0), dict(s2=(87, 825), t=(305, 768), q=(1118, 812))), "j2": ((1.2, .4, -.4), dict(s2=(437, 825), t=(403, 805))),
    "vR": ((1.2, 2.55, -3.6), dict(s2=(1113, 247), a=(200, 370))), "vL": ((-1.2, 2.55, -3.6), dict(n=(235, 238))), "uR": ((1.2, 2.8, -3.75), dict(s2=(1150, 185), a=(250, 235))), "uL": ((-1.2, 2.8, -3.75), dict(n=(256, 166))),
    "mR": ((1.23, 1.5, 4.3), dict(s1=(320, 522), q=(759, 625))), "mL": ((-1.23, 1.5, 4.3), dict(m=(392, 787), r=(200, 963))), "nR": ((1.23, 1.1, -3.7), dict(s2=(1164, 645), a=(256, 1127))), "nL": ((-1.23, 1.1, -3.7), dict(n=(207, 698))),
    "oR": ((1.23, 1.25, -3.7), dict(s2=(1150, 615), a=(242, 1072))), "oL": ((-1.23, 1.25, -3.7), dict(n=(212, 664))), "cR": ((1.2, 1.3, -2.2), dict(s2=(873, 598))), "cL": ((-1.2, 1.3, -2.2), dict(n=(376, 653))), "eR": ((1.2, 1.1, 1.7), dict(s1=(1118, 650))), "eL": ((-1.2, 1.1, 1.7), dict(n=(1104, 765))),
    "sLt": ((-.95, 1.6, 5.1), dict(r=(452, 890), q=(107, 577), m=(684, 733))), "sRt": ((.95, 1.6, 5.1), dict(r=(1388, 885), q=(550, 583), m=(1305, 722))), "sLb": ((-.95, .4, 5.1), dict(r=(452, 1512), q=(103, 887), m=(687, 1195))), "sRb": ((.95, .4, 5.1), dict(r=(1388, 1440), q=(553, 970), m=(1305, 1168))),
    "wLb": ((-.95, 1.8, 5.1), dict(r=(452, 765), q=(110, 513), m=(682, 632))), "wRb": ((.95, 1.8, 5.1), dict(r=(1385, 782), q=(553, 503), m=(1302, 632))),
    "tL": ((-.85, 3.0, 5), dict(r=(462, 118), q=(148, 202), m=(681, 137))), "tR": ((.85, 3.0, 5), dict(r=(1335, 210), q=(558, 121), m=(1267, 162))), "cam": ((0, 3.0, 5), dict(r=(929, 153), q=(329, 154), m=(989, 137))),
    "kR": ((.85, 3.15, -4.2), dict(f=(480, 33), a=(707, 62))), "kL": ((-.85, 3.15, -4.2), dict(f=(1092, 46))),
    "l1R": ((1.1, 1.05, -4.95), dict(f=(381, 771), a=(818, 1250))), "l2R": ((1.0, 1.05, -5), dict(f=(426, 781), a=(877, 1262))), "l3R": ((.85, 1.05, -5.05), dict(f=(472, 788), a=(934, 1265))), "l1L": ((-1.1, 1.05, -4.95), dict(f=(1216, 754))), "l2L": ((-1.0, 1.05, -5), dict(f=(1177, 766))), "l3L": ((-.85, 1.05, -5.05), dict(f=(1138, 775))),
    "zRt": ((.7, .95, -5.1), dict(f=(535, 825), a=(1017, 1315))), "zRb": ((.7, .6, -5.1), dict(f=(534, 958), a=(1058, 1518))), "zLt": ((-.7, .95, -5.1), dict(f=(1087, 813))), "zLb": ((-.7, .6, -5.1), dict(f=(1092, 945))),
}
other = lambda n: n.replace("R", "L") if "R" in n else None
PAIRS = [(n, other(n)) for n in M if other(n) in M and other(n) != n]
MID = ["bf", "br", "cam"]
PLATES = [(e + "R" + h, e + "L" + h, .330) for e in ("pf", "pr") for h in "tb"] + [(e + s + "t", e + s + "b", .165) for e in ("pf", "pr") for s in "RL"]
START = {"14": ((9.5, 1.5, -.3), (1.2, 1.5, -.3)), "10": ((5, 1.6, -7.5), (.6, 1.5, -3)), "09": ((0, 1.6, -9), (0, 1.6, -5)), "02": ((-2.2, 1.6, 9.5), (-.3, 1.6, 4)), "15": ((-9, 1.6, 14), (-.5, 1.6, 1)), "11": ((3.0, 1.6, 9.8), (0, 1.6, 4))}
LENS = 1570.0  # of an iPhone 6s at 1920 pixels, corrected below
FOCAL = {"14": 1, "10": 1, "11": 1, "02": 4032 / 3306, "09": 4032 / 2981, "15": 79 / 29}
CROPPED = ("02", "09")


class Cam(Camera):
    """photos.Camera with a lens axis that need not be the picture's middle."""

    def __init__(s, c, size, mid=(0, 0)):
        super().__init__(c, size)
        s.mid = np.array(mid, float)

    def project(s, p):
        q, z = super().project(p)
        return q + s.mid, z

    def sight(s, p):
        return super().sight(np.atleast_2d(p) - s.mid)

    def save(s):
        return dict(c=s.c.tolist(), size=s.size, mid=s.mid.tolist())


def px(c, p):
    v, x, y, k = C[c]
    return v, (x + p[0] * k, y + p[1] * k)


def solve(drop=()):
    seen = {n: dict(px(c, p) for c, p in d.items()) for n, (_, d) in M.items()}
    for n, v in drop:
        seen[n].pop(v, None)
    names, order = list(M), list(START)
    at = {n: i for i, n in enumerate(names)}
    X0 = np.array([M[n][0] for n in names], float)
    c0 = []
    for v in order:
        c = Camera.rough(*START[v], LENS * FOCAL[v], FULL).c
        c0.append(np.r_[c[:7], 0, 0])
    p = np.r_[np.ravel(c0), 0, 0, X0.ravel()]
    nc = 9 * len(order)
    I, J, Q = zip(*[(order.index(v), at[n], q) for n, d in seen.items() for v, q in d.items()])
    I, J, Q = np.array(I), np.array(J), np.array(Q)

    def cams(p):
        return {v: Cam(np.r_[p[9 * i:9 * i + 7], p[nc:nc + 2]], FULL, p[9 * i + 7:9 * i + 9] * 100) for i, v in enumerate(order)}

    def res(p, raw=False):
        K, X = cams(p), p[nc + 2:].reshape(-1, 3)
        e = np.empty((len(I), 2))
        for i, v in enumerate(order):
            k = I == i
            e[k] = K[v].project(X[J[k]])[0] - Q[k]
        if raw:
            return e
        r = [np.clip(e, -500, 500).ravel() / 2.0]
        logs = np.array([p[9 * i + 6] - np.log(LENS * FOCAL[v]) for i, v in enumerate(order)])
        r += [(logs - logs.mean()) / .008, [logs.mean() / .04, p[nc] / .05, p[nc + 1] / .05]]
        r += [p[9 * i + 7:9 * i + 9] / (3.0 if v in CROPPED else .1) for i, v in enumerate(order)]
        r += [(X[at[a]] * [-1, 1, 1] - X[at[b]]) / .008 for a, b in PAIRS]
        r.append(X[[at[n] for n in MID], 0] / .005)
        r += [[(np.linalg.norm(X[at[a]] - X[at[b]]) - d) / .002] for a, b, d in PLATES]
        r += [[(X[at["wfR"], 2] + X[at["wrR"], 2]) / .001, (X[at["wfR"], 1] - X[at["wrR"], 1]) / .003]]
        r.append((p[nc + 2:] - X0.ravel()) / 2.0)
        return np.concatenate([np.ravel(q) for q in r])

    kw = dict(x_scale="jac", loss="soft_l1", f_scale=2.0)
    far = p[nc + 2:].copy()
    p[:nc] = least_squares(lambda c: res(np.r_[c, p[nc:]]), p[:nc], max_nfev=80, **kw).x
    p = least_squares(res, p, max_nfev=200, **kw).x
    K, X = cams(p), p[nc + 2:].reshape(-1, 3)
    e = np.linalg.norm(res(p, True), axis=1)
    miss = {}
    for i, j, d in zip(I, J, e):
        miss.setdefault(order[i], {})[names[j]] = round(float(d), 1)
    return K, dict(zip(names, X)), miss


DROP = []
if __name__ == "__main__":
    K, X, miss = solve(DROP)
    ground = X["wfR"][1]
    for v, m in miss.items():
        print(v, "at", K[v].place.round(2), "f", round(K[v].focal), "mid", K[v].mid.round(), "median", np.median(list(m.values())).round(1), "worst", sorted(m.items(), key=lambda q: -q[1])[:7])
    print("lens", K["14"].c[7:].round(3), "wheelbase", (X["wrR"][2] - X["wfR"][2]).round(3), "width at tail box", (X["iR"][0] - X["iL"][0]).round(3))
    print({n: q.round(3).tolist() for n, q in X.items()})
    pic = "Newone_-_VinBus_%s.jpg"
    json.dump({v: dict(k.save(), photo=pic % v) for v, k in K.items()}, open(HERE / "measured/cameras.json", "w"), indent=0)
    json.dump({n: q.round(4).tolist() for n, q in X.items()}, open(HERE / "measured/points.json", "w"), indent=0)
