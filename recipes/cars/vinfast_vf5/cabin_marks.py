"""The same corners in three photographs of cabins, and where the cameras stood. Writes measured/cabin_cameras.json and measured/cabin_points.json.

B shows a car for driving on the left, whose dash is the mirror image of ours: the picture is turned over first, and it then fits to some millimetres. What keeps its hand
there (hand brake, order of the keys) is not marked. A is by Elmschrat, B by Andra Febrian, C by Ethan Llamas, see photographs.json. The body gives the frame and the scale: the lower corners of the windscreen's opening, its upper edge, x = 0 in the middle."""
import json

import numpy as np
from scipy.optimize import least_squares

from kit import HERE
from vehicles.photos import Camera

OUT = HERE / "measured"
SIZE = dict(A=(1920, 1446), B=(1920, 1440), C=(1920, 1440))
LENS = dict(A=1333, B=1276, C=1220)
START = dict(A=((.0, 1.18, .30), (0, .95, -.9)), B=((-.45, 1.22, .15), (.0, .9, -.7)), C=((.0, 1.25, .6), (0, 1.0, -.7)))
M = dict(
    pbR=((.62, 1.075, -.955), dict(A=(1765, 808), B=(1376.6, 264), C=(1623, 547))), pbL=((-.62, 1.075, -.955), dict(C=(363, 527))),
    top=((0, 1.41, -.52), dict(C=(1000, 141.6))),
    scL=((-.13, .95, -.65), dict(A=(754, 1025), C=(814.6, 744.5))), scR=((.13, .95, -.65), dict(B=(1286, 538), C=(1163, 762))),
    sbL=((-.10, .92, -.64), dict(A=(806.7, 1090), B=(979, 638), C=(858, 790))), sbR=((.10, .92, -.64), dict(B=(1253, 602), C=(1127.5, 811))),
    stL=((-.10, 1.02, -.68), dict(A=(841.7, 866.7), B=(943, 447), C=(869.7, 623))), stR=((.10, 1.02, -.68), dict(B=(1226, 412), C=(1113, 632))),
    kc=((0, .87, -.64), dict(A=(965, 1185), B=(1143.7, 675), C=(975.6, 854))), vcL=((-.1, .87, -.64), dict(A=(812.5, 1162.5), B=(988, 702), C=(859, 842.5))), vcR=((.1, .87, -.64), dict(B=(1235, 651), C=(1103, 864))),
    ppL=((-.08, .82, -.62), dict(A=(823, 1267), C=(870, 910))), ppR=((.08, .82, -.62), dict(A=(1091.7, 1296), B=(1239.6, 729.7), C=(1066.6, 935.6))),
    k1=((.28, .92, -.65), dict(A=(1440, 1085.6), B=(1374.7, 515), C=(1327.5, 776))), k2=((.58, .93, -.62), dict(A=(1876, 1085.6), B=(1552.8, 443), C=(1653, 763.4))),
    st=((.13, .89, -.64), dict(A=(1235, 1158), B=(1294, 602), C=(1166.5, 833))), vo=((.66, .93, -.60), dict(B=(1596, 428), C=(1751, 755))),
    ctL=((-.46, 1.02, -.62), dict(A=(387.5, 831), C=(501, 595))), ctR=((-.24, 1.02, -.62), dict(A=(637.5, 837.5), B=(746, 448))),
    dial=((0, .62, -.35), dict(B=(1303.5, 990), C=(984, 1164.5))), out=((.03, .58, -.15), dict(B=(1408.5, 1182), C=(1022.5, 1350))),
    gRi=((.56, 1.03, -.75), dict(A=(1747, 870.5), C=(1589, 610))), gLi=((-.56, 1.03, -.75), dict(A=(279, 831.7), C=(397, 590))), gRo=((.64, 1.02, -.72), dict(A=(1877, 906), C=(1680, 636))),
    se=((.68, .99, -.62), dict(B=(1541, 350.7), C=(1753.7, 666))), s1=((.25, 1.05, -.95), dict(A=(1395.7, 795.6), B=(1134.5, 289.5), C=(1320.7, 541.6))), s2=((-.25, 1.05, -.95), dict(A=(610, 773), C=(656.6, 531.5))),
    mL=((-.11, 1.30, -.42), dict(C=(860.6, 269.7))), mR=((.11, 1.30, -.42), dict(C=(1141.7, 269.7))), mb=((0, 1.26, -.42), dict(C=(1000, 319.5))),
    hub=((-.36, .90, -.42), dict(A=(262.5, 1116.7))), hubC=((-.36, .90, -.42), dict(C=(497.5, 774))), rA=((-.13, .90, -.42), dict(A=(681, 1100))), rC=((-.13, .92, -.42), dict(C=(773, 755))), lC=((-.5, .92, -.42), dict(C=(235.5, 790))), hubB=((-.36, .90, -.42), dict(B=(816.7, 748))),
)
other = {"pbR": "pbL", "scR": "scL", "sbR": "sbL", "stR": "stL", "vcR": "vcL", "ppR": "ppL", "gRi": "gLi", "s1": "s2", "mR": "mL"}
MID = ["top", "kc", "mb"]
SURE = dict(pbR=.03, pbL=.03, top=.06)
# common sizes that keep the depth: the dash ends at the doors, whose inside the body gives, the wheel stands before the driver, inside mirrors are 24 cm wide
RIM = .372  # estimated, as wheels of small cars are
WIDE = [("vo", .665, .015), ("se", .69, .02), ("gRo", .64, .04)]


def solve(loose=()):
    """loose: (mark, photograph) pairs to leave out."""
    names, order = list(M), list(START)
    at = {n: i for i, n in enumerate(names)}
    X0 = np.array([M[n][0] for n in names], float)
    p = np.r_[np.ravel([np.r_[Camera.rough(*START[v], LENS[v], SIZE[v]).c[:7], 0] for v in order]), X0.ravel()]
    nc = 8 * len(order)
    I, J, Q = map(np.array, zip(*[(order.index(v), at[n], q) for n, (_, d) in M.items() for v, q in d.items() if (n, v) not in loose]))
    cams = lambda p: {v: Camera(np.r_[p[8 * i:8 * i + 8], 0], SIZE[v]) for i, v in enumerate(order)}

    def res(p, raw=False):
        K, X = cams(p), p[nc:].reshape(-1, 3)
        e = np.empty((len(I), 2))
        for i, v in enumerate(order):
            k = I == i
            e[k] = K[v].project(X[J[k]])[0] - Q[k]
        if raw:
            return e
        r = [np.clip(e, -800, 800).ravel() / 2.0]
        for i, v in enumerate(order):
            r.append([(p[8 * i + 6] - np.log(LENS[v])) / (.2 if v == "C" else .03), p[8 * i + 7] / .03])
        r += [(X[at[a]] * [-1, 1, 1] - X[at[b]]) / .006 for a, b in other.items()]
        r.append(X[[at[n] for n in MID], 0] / .006)
        r += [(X[at[n]] - X0[at[n]]) / w for n, w in SURE.items()]
        r.append([(X[at[n], 0] - x) / w for n, x, w in WIDE])
        d = lambda a, b: np.linalg.norm(X[at[a]] - X[at[b]])
        r.append([(d("lC", "rC") - RIM) / .004, (d("hub", "rA") - RIM / 2) / .004, *((X[at["lC"]] + X[at["rC"]]) / 2 - X[at["hubC"]]) / [.01, .02, .02], (X[at["hub"]][0] - X[at["hubC"]][0]) / .008, (X[at["hub"]][2] - X[at["hubC"]][2]) / .02, (X[at["hubB"]][0] - X[at["hubC"]][0]) / .01, (X[at["hubB"]][2] - X[at["hubC"]][2]) / .05, (X[at["rA"]][2] - X[at["hub"]][2]) / .015, (X[at["rC"]][2] - X[at["lC"]][2]) / .01])
        r.append(((p[nc:] - X0.ravel()) / .15))
        return np.concatenate([np.ravel(q) for q in r])

    kw = dict(x_scale="jac", loss="soft_l1", f_scale=4.0)
    p[:nc] = least_squares(lambda c: res(np.r_[c, p[nc:]]), p[:nc], max_nfev=100, **kw).x
    p = least_squares(res, p, max_nfev=300, **kw).x
    K, X = cams(p), p[nc:].reshape(-1, 3)
    e = np.linalg.norm(res(p, True), axis=1)
    miss = {}
    for i, j, d in zip(I, J, e):
        miss.setdefault(order[i], {})[names[j]] = round(float(d), 1)
    return K, dict(zip(names, X)), miss


if __name__ == "__main__":
    K, X, miss = solve()
    for v, m in miss.items():
        print(v, "at", K[v].place.round(3), "f", round(K[v].focal), LENS[v], "k", K[v].c[7].round(3), "median", np.median(list(m.values())).round(1), sorted(m.items(), key=lambda q: -q[1])[:9])
    for n, q in X.items():
        print(n, q.round(3).tolist(), end="  ")
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump({v: k.save() for v, k in K.items()}, open(OUT / "cabin_cameras.json", "w"), indent=0)
    json.dump({n: q.round(4).tolist() for n, q in X.items()}, open(OUT / "cabin_points.json", "w"), indent=0)
