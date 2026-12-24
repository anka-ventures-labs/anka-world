"""The same corners in many photographs, and where the cameras stood. Writes measured/cameras.json and measured/points.json.

All seven Times City pictures are one car and one telephone at one setting, so they share focal length and lens errors."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent.parent / "tools")]
from traces import T
from vehicles.photos import Camera

AXLE = 2.514 / 2
C = dict(s1=("side", 40, 380, 640), s2=("side", 600, 370, 640), s3=("side", 1240, 370, 640), s4=("side", 40, 780, 640), s5=("side", 1300, 780, 580), f1=("front", 260, 440, 740), f2=("front", 980, 440, 740),
         f3=("front", 360, 100, 1360), f4=("front", 260, 860, 1460), a1=("fr", 980, 520, 860), a2=("fr", 520, 340, 720), a3=("fr", 120, 90, 1280), a4=("fr", 0, 240, 560), r1=("rear", 100, 380, 860), r2=("rear", 880, 380, 780),
         r3=("rear", 330, 90, 1170), r4=("rear", 100, 820, 1560), q1=("rr", 20, 330, 960), q2=("rr", 180, 60, 1020), q3=("rr", 840, 100, 1000), q4=("rr", 480, 680, 840), l1=("rl", 160, 90, 1140), l2=("rl", 1080, 80, 760),
         l3=("rl", 1040, 640, 800), m1=("fl", 0, 540, 800), m2=("fl", 480, 200, 1020), m3=("fl", 1080, 200, 820))
# name: rough place, then places in the crops. L is the car's left.
M = {
    "wfL": ((-.78, .32, -1.257), dict(s4=(543, 521))), "wrL": ((-.80, .32, 1.257), dict(s5=(780, 595), m3=(1350, 1123))), "wrR": ((.80, .32, 1.257), dict(q4=(1147, 766))),
    "btL": ((-.82, 1.03, .22), dict(s2=(1055, 590), l1=(500, 418), m3=(815, 540))), "btR": ((.82, 1.03, .22), dict(q3=(1015, 538), a4=(680, 352))),
    "badF": ((0, .71, -2.0), dict(f2=(54, 685), a1=(1255, 398))), "badFl": ((-.045, .80, -1.98), dict(f2=(160, 498), a1=(1277, 262))), "badFr": ((.045, .80, -1.98), dict(f1=(1425, 497), a1=(1210, 270))),
    "badR": ((0, .93, 1.88), dict(r1=(1370, 365), q1=(395, 285), l2=(1215, 808))), "badRl": ((-.045, 1.02, 1.87), dict(r1=(1288, 198), q1=(365, 165), l2=(1178, 688))), "badRr": ((.045, 1.02, 1.87), dict(r1=(1450, 205), q1=(436, 170), l2=(1230, 688))),
    "drlR": ((.64, .9, -1.68), dict(f1=(230, 115), a1=(188, 90))), "drlL": ((-.64, .9, -1.68), dict(f2=(1366, 203), m1=(945, 280))),
    "bpR": ((.41, .52, -1.95), dict(f1=(572, 1041), a1=(748, 786))), "bpL": ((-.41, .52, -1.95), dict(f2=(960, 1120), m1=(465, 832))),
    "blR": ((.73, .55, -1.72), dict(a1=(148, 795), f1=(42, 898))), "blL": ((-.73, .55, -1.72), dict(m1=(920, 907), f2=(1497, 1030))),
    "kdR": ((.36, .32, -1.98), dict(a1=(895, 1055), f4=(330, 303))), "kdL": ((-.36, .32, -1.98), dict(f4=(1220, 328))),
    "bhR": ((.74, .85, -1.57), dict(a2=(1050, 452), )), "bhL": ((-.74, .85, -1.57), dict(m1=(1055, 258))),
    "baR": ((.82, .64, -1.62), dict(a2=(670, 840))), "baL": ((-.82, .64, -1.62), dict(m1=(1335, 572), s1=(175, 1005))),
    "hbR": ((.62, 1.0, -.95), dict(a2=(330, 85), f3=(200, 268))), "hbL": ((-.62, 1.0, -.95), dict(m2=(705, 470), s1=(830, 520))),
    "acR": ((.75, 1.02, -.8), dict(a2=(105, 55), f3=(130, 262))), "acL": ((-.75, 1.02, -.8), dict(m2=(890, 450), s1=(1105, 508), f3=(1300, 308))),
    "wuR": ((.5, 1.48, -.25), dict(a3=(495, 52), f3=(355, 42))), "wuL": ((-.5, 1.48, -.25), dict(m2=(1075, 88), f3=(1070, 68))),
    "waR": ((.52, 1.5, -.2), dict(a3=(480, 36), f3=(380, 25))), "waL": ((-.52, 1.5, -.2), dict(m2=(1112, 62), f3=(1088, 60))),
    "tgR": ((.63, .65, 1.9), dict(r2=(1138, 968), q1=(925, 800))), "tgL": ((-.63, .65, 1.9), dict(r1=(294, 818))),
    "tuR": ((.66, 1.02, 1.8), dict(r2=(1187, 233), q1=(1088, 208))), "tuL": ((-.66, 1.02, 1.8), dict(r1=(294, 149), l2=(603, 675))),
    "tpR": ((.8, 1.0, 1.59), dict(q1=(1462, 288))), "tpL": ((-.8, 1.0, 1.59), dict(l1=(1330, 490), s3=(1148, 637))),
    "gsR": ((.6, 1.2, 1.6), dict(r3=(1415, 365), q2=(1020, 388))), "gsL": ((-.6, 1.2, 1.6), dict(r3=(35, 318), l2=(300, 448))),
    "spR": ((.55, 1.4, 1.5), dict(q2=(1185, 228), r3=(1368, 237))), "spL": ((-.55, 1.4, 1.5), dict(l2=(90, 258), r3=(92, 192), s3=(855, 252))),
    "s1": ((-.75, .46, 1.88), dict(r4=(66, 188), l3=(655, 487))), "s2": ((-.44, .46, 1.95), dict(r4=(332, 214), l3=(994, 428))), "s3": ((.44, .46, 1.95), dict(r4=(1143, 237), q1=(677, 1022))), "s4": ((.75, .46, 1.88), dict(r4=(1407, 224), q4=(395, 632))),
    "cbR": ((.71, 1.28, 1.22), dict(q2=(1331, 287), q3=(371, 235))), "cbL": ((-.71, 1.28, 1.22), dict(s3=(690, 294), l1=(1124, 199))),
    "ctR": ((.67, 1.36, 1.18), dict(q2=(1325, 240), q3=(362, 185))), "ctL": ((-.67, 1.36, 1.18), dict(s3=(665, 249), l1=(1135, 162), m3=(1240, 232))),
    "caR": ((.82, .72, 1.1), dict(q3=(585, 950))), "caL": ((-.82, .72, 1.1), dict(s3=(705, 972), l1=(955, 740), m3=(1365, 755))),
    "qaR": ((.82, .72, 1.45), dict(q3=(400, 975))), "qaL": ((-.82, .72, 1.45), dict(s3=(1010, 955), l1=(1135, 752))),
    "h0L": ((-.86, .9, -.12), dict(s2=(640, 765), l1=(312, 537), m3=(633, 712))), "h1L": ((-.86, .9, .13), dict(s2=(968, 765), l1=(422, 540), m3=(800, 695))),
    "h2L": ((-.86, .9, .91), dict(s3=(388, 730), l1=(832, 547), m3=(1222, 600))), "h3L": ((-.86, .9, 1.16), dict(s3=(712, 730), l1=(1000, 552), m3=(1340, 590))),
    "dBL": ((-.85, .33, .19), dict(l1=(466, 973), m3=(790, 1240))), "dBR": ((.85, .33, .19), dict(a4=(652, 1470))),
    "dcL": ((-.85, .4, .19), dict(l1=(467, 925), m3=(790, 1180))), "dcR": ((.85, .4, .19), dict(a4=(660, 1360))),
    "dAL": ((-.8, .33, -.78), dict(s4=(1128, 510), l1=(108, 880))), "dAR": ((.8, .33, -.78), dict(a4=(1397, 1808))),
    "arL": ((-.84, .33, .75), dict(s5=(215, 537), l1=(800, 1060))), "tlR": ((.42, .55, 1.97), dict(q1=(735, 865), r4=(1152, 130))), "tlL": ((-.42, .55, 1.97), dict(r1=(600, 965), l3=(940, 270))),
    "brR": ((.73, 1.44, .22), dict(q3=(868, 135))), "brL": ((-.73, 1.44, .22), dict(s2=(1080, 100), l1=(618, 111), m3=(722, 105))),
    "p1": ((.24, .64, -2.02), dict(f1=(958, 836), a1=(1055, 565))), "p2": ((-.25, .64, -2.02), dict(f2=(643, 900), a1=(1463, 470), m1=(255, 632))), "p3": ((-.25, .52, -2.02), dict(f2=(630, 1160), a1=(1450, 640), m1=(262, 785))), "p4": ((.24, .52, -2.02), dict(f1=(948, 1096), a1=(1050, 755), m1=(75, 600))),
}
M["p1"][1]["m1"] = (73, 462)
PAIRS = [(a, a[:-1] + "R") for a in M if a.endswith("L") and a[:-1] + "R" in M] + [("badFl", "badFr"), ("badRl", "badRr"), ("s1", "s4"), ("s2", "s3")]
FULL = 1920, 1440
START = dict(side=((-4.5, 1.0, -.2), (-.8, .75, .1)), front=((0, 1.2, -4.0), (0, .8, -1.9)), fr=((2.0, 1.2, -3.2), (.4, .75, -.9)), fl=((-2.8, 1.4, -2.9), (-.5, .75, -.7)), rear=((0, 1.1, 3.9), (0, .8, 1.9)), rr=((2.4, 1.2, 3.5), (.5, .75, 1)), rl=((-3.0, 1.2, 3.2), (-.5, .75, .7)))


def px(c, p):
    v, x, y, w = C[c]
    return v, (x + p[0] * w / 1500, y + p[1] * w / 1500)


def solve(M=M, pairs=PAIRS, even=.004, old=None, loosef=.02, lens=.01, drop=()):
    seen = {n: dict(px(c, p) for c, p in d.items()) for n, (_, d) in M.items()}
    seen["wfL"]["fl"], seen["wfL"]["rl"], seen["wfR"] = (873, 1060), (155, 739), dict(fr=(712, 1002), rr=(1788, 772))
    seen["wrL"]["rl"], seen["wrR"]["fr"] = (973, 984), (56, 721)
    X0 = {n: np.array(p, float) for n, (p, _) in M.items()} | {"wfR": np.array([.78, .32, -1.257])}
    seen["dBL"]["side"] = (1041, 989)
    names, order = list(seen), list(START)
    at = {n: i for i, n in enumerate(names)}
    for n, v in drop:
        del seen[n][v]
    K0 = [np.r_[Camera.rough(*START[v], 1850, FULL).c[:6]] for v in order]
    if old:
        K0 = [old[v].c[:6] for v in order]
    f0 = np.array([np.log(1886), 0, 0]) if not old else old["side"].c[6:9]
    p = np.r_[np.concatenate(K0), f0, np.array([X0[n] for n in names]).ravel()]
    nc = 6 * len(order)
    obs = [(i, at[n], q) for n, d in seen.items() for v, q in d.items() for i in [order.index(v)]]
    pr = [(at[a], at[b]) for a, b in pairs + [("wfL", "wfR")] if a in at and b in at]
    mid = [at[n] for n in ("badF", "badR")]
    I, J, Q = np.array([o[0] for o in obs]), np.array([o[1] for o in obs]), np.array([o[2] for o in obs])
    start = p[nc + 3:].copy()

    def cams(p):
        return {v: Camera(np.r_[p[6 * i:6 * i + 6], p[nc:nc + 3]], FULL) for i, v in enumerate(order)}

    def res(p, raw=False):
        K, X = cams(p), p[nc + 3:].reshape(-1, 3)
        e = np.empty((len(I), 2))
        for i, v in enumerate(order):
            k = I == i
            e[k] = K[v].project(X[J[k]])[0] - Q[k]
        if raw:
            return e
        r = [np.clip(e, -400, 400).ravel() / 1.5]
        r.append(np.array([(p[nc] - np.log(1886)) / loosef, p[nc + 1] / lens, p[nc + 2] / lens]))
        r += [(X[a] * [-1, 1, 1] - X[b]) / even for a, b in pr]
        r.append(X[mid, 0] / .003)
        for a in "LR":
            f, b = X[at["wf" + a]], X[at["wr" + a]]
            r.append(np.array([(f[2] + AXLE) / .002, (b[2] - AXLE) / .002, (f[1] - .322) / .004, (b[1] - .322) / .004]))
        r.append((p[nc + 3:] - start) / .4)
        return np.concatenate([np.ravel(q) for q in r])

    base = res(p)
    S = lil_matrix((len(base), len(p)), dtype=int)
    rng = np.random.default_rng(0)
    q0 = p + rng.normal(0, 1e-3, len(p))
    b0 = res(q0)
    for j in range(len(p)):
        q = q0.copy()
        q[j] += 1e-4
        S[np.nonzero(res(q) != b0)[0], j] = 1
    kw = dict(x_scale="jac", jac_sparsity=S.tocsr(), loss="soft_l1", f_scale=2.0)
    p = least_squares(res, p, max_nfev=400, **kw).x
    K, X = cams(p), p[nc + 3:].reshape(-1, 3)
    e = np.linalg.norm(res(p, True), axis=1)
    miss = {}
    for i, j, d in zip(I, J, e):
        miss.setdefault(order[i], {})[names[j]] = round(float(d), 1)
    return K, dict(zip(names, X)), miss


if __name__ == "__main__":
    K, X, miss = solve(drop=[("acL", "side"), ("hbL", "side"), ("btL", "rl")])  # corners that are rounded away, seen as different places
    for v, m in miss.items():
        a = np.array(list(m.values()))
        print(v, "at", K[v].place.round(2), "median", np.median(a).round(1), "worst", sorted(m.items(), key=lambda q: -q[1])[:7])
    print("focal", K["side"].focal, "lens", K["side"].c[7:].round(4))
    for n, q in X.items():
        print(n, q.round(3), end="; ")
    out = HERE / "measured"
    import names as _n
    json.dump({v: dict(k.save(), photo=_n.N[v]) for v, k in K.items()}, open(out / "cameras.json", "w"), indent=0)
    json.dump({n: q.round(4).tolist() for n, q in X.items()}, open(out / "points.json", "w"), indent=0)
