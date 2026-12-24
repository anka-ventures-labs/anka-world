"""The bus's one large sheet, from the middle of its nose round one side to the middle of its tail and from the skirt up over the shoulder of the roof.
A bus is a prism with round corners: a few numbers read off the solved marks say all of it, and a sheet of few knots stays calm.
Ground is GROUND metres above the solver's zero: the tyres' contact in four photographs."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vinfast_vf5"), str(HERE.parent.parent.parent / "tools")]
from vehicles.sheet import Sheet

A = np.array
GROUND = 0.115
via = lambda pts: PchipInterpolator(*A(pts, float).T)
# all heights below are above the ground
NOSE = via([(.10, -4.90), (.25, -4.93), (.36, -4.955), (.50, -4.965), (.65, -4.955), (.78, -4.915), (.95, -4.875), (1.14, -4.825), (1.7, -4.755), (2.44, -4.665), (2.62, -4.64), (2.9, -4.60)])  # the middle of the front
BOW = via([(-.6, .035), (-.3, .008), (0, 0), (.3, .008), (.6, .035), (.8, .075), (.9, .105), (1.0, .148), (1.08, .20), (1.14, .265), (1.18, .34), (1.205, .43), (1.2151, .54)])  # and how far each place beside it lies back
STERN = via([(.10, 5.36), (.30, 5.40), (.50, 5.43), (.80, 5.455), (1.5, 5.455), (1.8, 5.45), (2.4, 5.42), (2.7, 5.40), (2.9, 5.38)])
TAIL = via([(-.6, .003), (0, 0), (.6, .003), (.9, .010), (1.0, .020), (1.08, .052), (1.14, .105), (1.18, .175), (1.205, .27), (1.2151, .38)])
ROOF = via([(-4.8, 2.72), (-4.58, 2.86), (-4.32, 2.955), (-3.98, 3.015), (-3.65, 3.058), (-3.16, 3.093), (-2.75, 3.111), (-2.35, 3.056), (-2.03, 3.002), (-.53, 2.996), (.74, 2.996), (1.15, 3.062), (1.45, 3.11), (2.03, 3.105), (3.65, 3.09), (4.9, 3.07), (5.45, 3.06)])  # upper outline of the side view
FRONT_X = A([0, .22, .45, .68, .85, .97, 1.06, 1.13, 1.18, 1.205, 1.2151])
REAR_X = A([1.2151, 1.205, 1.18, 1.14, 1.07, .97, .8, .5, .22, 0])
SIDE_Z = A([-4.15, -3.9, -3.5, -3.0, -2.4, -1.6, -.6, .4, 1.2, 1.8, 2.6, 3.4, 4.0, 4.5, 4.8])
LOW = [.12, .28, .45, .62, .80, 1.0, 1.25, 1.7, 2.2, 2.55]
SIDEWAYS = via([(.1, 1.218), (.6, 1.222), (1.1, 1.222), (1.5, 1.216), (2.0, 1.2151), (2.7, 1.213), (3.2, 1.213)])
# the shoulder: how far in, and how far below the outline; at the front it slopes back like the wing of a car
SHOULDER = [(.000, .26), (.006, .17), (.030, .085), (.090, .028), (.19, .004)]
BROW = [(.015, 2.665), (.045, 2.755), (.105, 2.845), (.20, 2.915), (.36, 2.972)]


def station(k, y):
    """Place k round the plan at height y, and the way in from there."""
    nf, ns = len(FRONT_X), len(SIDE_Z)
    s = float(SIDEWAYS(y)) / 1.2151
    if k < nf:
        return A([FRONT_X[k] * s, float(NOSE(y) + BOW(FRONT_X[k]))])
    if k < nf + ns:
        return A([1.2151 * s, SIDE_Z[k - nf]])
    x = REAR_X[k - nf - ns]
    return A([x * s, float(STERN(y) - TAIL(x))])


COUNT = len(FRONT_X) + len(SIDE_Z) + len(REAR_X)


def table():
    rows = [[A([p[0], y, p[1]]) for p in (station(k, y) for k in range(COUNT))] for y in LOW]
    for j, ((si, sd), (bi, by)) in enumerate(zip(SHOULDER, BROW)):
        row = []
        for k in range(COUNT):
            y0 = 2.75
            P = A([station(i, y0) for i in range(max(0, k - 1), min(COUNT, k + 2))])
            t = P[-1] - P[0]
            n = A([-t[1], t[0]]) / np.hypot(*t)  # inwards, seen from above going round
            here = station(k, y0)
            if k in (0, COUNT - 1):
                n = A([0, 1.0 if k == 0 else -1.0])
            w = np.clip((here[1] + 3.2) / -1.25, 0, 1)  # the side's shoulder turns into the front's over more than a metre
            w = w * w * (3 - 2 * w)
            h = float(ROOF(np.clip(here[1], -4.6, 5.4)))
            inn, y = si * (1 - w) + bi * w, max(h - sd, 2.62 + .012 * j) * (1 - w) + by * w
            q = here + n * inn
            row.append(A([max(q[0], 0), y, q[1]]))
        rows.append(row)
    return A(rows)


def wall():
    T = table()
    m, n = T.shape[:2]
    from sheets_common import lofted

    S = lofted(T, np.arange(n, dtype=float), np.arange(m, dtype=float), 620, 150)
    if ((S.P - A([0, 1.5, 0])) * S.N).sum(1).mean() < 0:
        S.sign = -S.sign
        S.grid()
    S.fit(S.P[::5], stiff=1e-7, centre=("u0", "u1"), rounds=1)  # square to the middle, or both halves meet in a crease
    return S


if __name__ == "__main__":
    S = wall()
    P = S.P
    print("box", P.min(0).round(3), P.max(0).round(3))
    X = json.loads((HERE / "measured/points.json").read_text())
    for name, p in X.items():
        p = A(p) - [0, GROUND, 0]
        p[0] = abs(p[0])
        u, v, d = S.foot(p[None])
        nrm_ = S.frame(u, v)[2][0]
        print(name, "stands out", round(float((p - S.eval(u, v)[0]) @ nrm_), 3), end="; ")
