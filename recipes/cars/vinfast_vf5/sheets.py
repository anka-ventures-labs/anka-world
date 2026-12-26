"""The large smooth surfaces, each from a small table of rough places read off the measured lines, then drawn onto those lines."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent.parent / "tools")]
from vehicles import panels
from vehicles.sheet import Sheet, resample

A = np.array
L = {k: A(v, float) for k, v in json.loads((HERE / "measured/lines.json").read_text()).items()}
X = {k: A(v, float) for k, v in json.loads((HERE / "measured/points.json").read_text()).items()}
right = lambda n: np.mean([X[n + s] * [k, 1, 1] for s, k in (("R", 1), ("L", -1)) if n + s in X], 0)


def lofted(rows, bu, bv, nu=260, nv=90, soft=None, su=None, sv=None):
    """A sheet through a table of places [row][station]. u counts stations and v counts rows, so knots are named by them."""
    T = A(rows, float)
    m, n = T.shape[:2]
    along = PchipInterpolator(np.arange(n), T, axis=1)

    def init(u, v):
        P = along(u)
        out = np.empty((len(u), 3))
        for i in range(0, len(u), 2000):
            j = np.arange(i, min(i + 2000, len(u)))
            out[j] = PchipInterpolator(np.arange(m), P[:, j], axis=0)(v[j])[np.arange(len(j)), np.arange(len(j))]
        return out

    return Sheet(bu, bv, init, nu, nv, soft)


def outside(S, inner):
    """Normals away from a place inside the car."""
    if ((S.P - A(inner)) * S.N).sum(1).mean() < 0:
        S.sign = -S.sign
        S.grid()
    return S


def settle(S, pts, weight, edge=(), stiff=1e-3, own=1e-4, stay=1e-4, centre=(), rounds=4):
    """Push a sheet that is already about right onto measured points, square to itself only, so that its lines keep their places. The change is
    kept smooth (`stiff`) and so is the result (`own`); `stay` holds what nothing was measured about. edge: [(u, v, place, weight)] are held
    in all directions. Returns how far the sheet stays from each point."""
    import scipy.sparse as sp

    n = S.nu * S.nv
    C0 = S.C.copy()
    X_, w = A(pts, float), np.broadcast_to(A(weight, float), len(pts))
    net = np.arange(n).reshape(S.nu, S.nv)
    side = dict(u0=(net[0], net[1]), u1=(net[-1], net[-2]))
    fair = S.fair * (1.0 / len(S.U))
    for _ in range(rounds):
        u, v, _d = S.foot(X_)
        R, N = S.row(u, v), S.frame(u, v)[2]
        M = sp.hstack([sp.diags(N[:, k]) @ R for k in range(3)]).tocsr()
        W = sp.diags(w / len(X_))
        H = (M.T @ W @ M).toarray()
        b = M.T @ (w / len(X_) * ((X_ * N).sum(1)))
        for eu, ev, ex, ew in edge:
            r = S.row(np.atleast_1d(A(eu, float)), np.atleast_1d(A(ev, float)))
            g = (r.T @ r).toarray() * ew / r.shape[0]
            for k in range(3):
                i = slice(k * n, (k + 1) * n)
                H[i, i] += g
                b[i] += r.T @ np.atleast_2d(ex)[:, k] * ew / r.shape[0]
        F = (stiff + own) * fair.toarray() + stay / n * np.eye(n)
        for k in range(3):
            i = slice(k * n, (k + 1) * n)
            H[i, i] += F
            b[i] += stiff * (fair @ C0[:, k]) + stay / n * C0[:, k]
        for c in centre:  # x = 0 on the centre plane, and square to it
            a, q = side[c]
            H[a, a] += 1e3
            for k in (1, 2):
                for i, j in zip(a + k * n, q + k * n):
                    H[i, i] += 1e3
                    H[j, j] += 1e3
                    H[i, j] -= 1e3
                    H[j, i] -= 1e3
        S.C = np.linalg.solve(H, b).reshape(3, n).T
        S.grid()
    u, v, _d = S.foot(X_)
    return np.abs(((X_ - S.eval(u, v)) * S.frame(u, v)[2]).sum(1))


def rim(S, line, v=None, u=None, weight=2.0):
    """Hold an edge of a sheet on a line: each of its places at the station where the sheet's own edge comes nearest."""
    P = A(line, float)
    g = S.gu if u is None else S.gv
    E = S.eval(g, np.full(len(g), float(v))) if u is None else S.eval(np.full(len(g), float(u)), g)
    k = ((P[:, None] - E[None]) ** 2).sum(2).argmin(1)
    return (g[k], np.full(len(P), float(v)), P, weight) if u is None else (np.full(len(P), float(u)), g[k], P, weight)


class Skin:
    """A sheet with its flat map, and what is laid on it."""

    def __init__(s, sheet):
        s.S, s.F = sheet, panels.Flat(sheet)

    def lay(s, view, p, cams):
        c = cams[view]
        return panels.lay(c.place, list(c.sight(A(p, float))), s.S, s.F)

    def on(s, P, ext=0.0, n=200):
        return panels.on(s.S, s.F, P, n=n, ext=ext)

    def at(s, q, inset=0.0):
        u, v = s.F.back(np.atleast_2d(q))
        P = s.S.eval(u, v)
        return P - s.S.frame(u, v)[2] * np.reshape(inset, (-1, 1)) if np.any(inset) else P


# ---------------------------------------------------------------- side, nose and tail in one band
# station: the seven rows from the lower edge up. Row 5 is the shoulder, at the ends the upper edge of the lamp strips; row 6 the upper edge.
BAND = [
    [(0, .24, -1.99), (0, .33, -2.03), (0, .45, -2.035), (0, .55, -2.045), (0, .62, -2.05), (0, .68, -2.045), (0, .757, -2.023)],
    [(.2, .24, -1.985), (.2, .33, -2.02), (.2, .455, -2.022), (.2, .56, -2.03), (.2, .64, -2.03), (.2, .72, -2.02), (.2, .783, -2.0)],
    [(.42, .24, -1.93), (.425, .34, -1.97), (.427, .46, -1.985), (.43, .56, -1.97), (.43, .66, -1.95), (.42, .75, -1.945), (.41, .822, -1.94)],
    [(.59, .24, -1.83), (.60, .34, -1.88), (.60, .46, -1.90), (.60, .58, -1.885), (.59, .70, -1.875), (.57, .79, -1.86), (.55, .852, -1.84)],
    [(.72, .24, -1.72), (.73, .34, -1.78), (.734, .47, -1.795), (.715, .60, -1.785), (.685, .72, -1.765), (.665, .81, -1.75), (.65, .868, -1.735)],
    [(.79, .24, -1.60), (.79, .35, -1.63), (.79, .48, -1.655), (.795, .60, -1.60), (.785, .73, -1.57), (.745, .84, -1.56), (.697, .916, -1.538)],
    [(.80, .24, -1.42), (.805, .35, -1.42), (.81, .48, -1.42), (.815, .61, -1.42), (.822, .74, -1.40), (.795, .87, -1.40), (.727, .947, -1.40)],
    [(.805, .24, -1.22), (.81, .35, -1.22), (.815, .49, -1.22), (.82, .63, -1.22), (.828, .77, -1.22), (.81, .88, -1.22), (.747, .985, -1.22)],
    [(.81, .24, -1.02), (.815, .35, -1.02), (.82, .49, -1.02), (.83, .63, -1.02), (.83, .76, -1.02), (.81, .90, -1.02), (.70, 1.066, -1.02)],
    [(.80, .24, -.82), (.815, .35, -.82), (.819, .49, -.83), (.82, .65, -.84), (.82, .79, -.853), (.805, .95, -.86), (.765, 1.07, -.87)],
    [(.80, .24, -.32), (.83, .36, -.32), (.845, .50, -.32), (.836, .66, -.32), (.832, .82, -.32), (.828, .955, -.32), (.768, 1.052, -.32)],
    [(.80, .25, .17), (.832, .37, .17), (.845, .51, .17), (.834, .68, .17), (.832, .84, .17), (.824, .96, .17), (.767, 1.055, .17)],
    [(.80, .25, .66), (.833, .365, .66), (.845, .51, .66), (.84, .67, .66), (.830, .84, .66), (.815, .98, .66), (.748, 1.082, .66)],
    [(.80, .25, .92), (.833, .365, .92), (.85, .52, .92), (.858, .68, .92), (.843, .86, .93), (.80, 1.0, .94), (.70, 1.19, .94)],
    [(.80, .25, 1.10), (.833, .365, 1.10), (.855, .54, 1.10), (.863, .72, 1.10), (.843, .87, 1.13), (.788, 1.03, 1.16), (.62, 1.352, 1.134)],
    [(.79, .24, 1.30), (.825, .365, 1.30), (.85, .55, 1.30), (.860, .74, 1.30), (.835, .89, 1.31), (.775, 1.05, 1.34), (.609, 1.352, 1.30)],
    [(.77, .22, 1.50), (.80, .355, 1.50), (.82, .52, 1.50), (.815, .70, 1.49), (.79, .93, 1.46), (.750, 1.055, 1.50), (.613, 1.232, 1.482)],
    [(.775, .21, 1.68), (.803, .35, 1.71), (.808, .51, 1.725), (.783, .68, 1.70), (.715, .86, 1.665), (.70, 1.075, 1.65), (.605, 1.222, 1.52)],
    [(.62, .22, 1.80), (.64, .35, 1.84), (.64, .51, 1.86), (.60, .70, 1.843), (.607, .85, 1.757), (.628, 1.084, 1.732), (.57, 1.212, 1.565)],
    [(.36, .26, 1.85), (.36, .36, 1.89), (.36, .52, 1.905), (.35, .70, 1.895), (.35, .85, 1.81), (.35, 1.09, 1.80), (.34, 1.192, 1.645)],
    [(0, .28, 1.87), (0, .37, 1.905), (0, .52, 1.92), (0, .70, 1.91), (0, .85, 1.83), (0, 1.09, 1.838), (0, 1.189, 1.667)],
]


STIFF, OWN, STAY = 5.0, 15.0, 1e-4  # stiff: a knot that follows every trace makes reflections swim. This leaves the lines 2 mm off in the middle


def narrow(P):
    """Sideways places are the softest thing that photographs give: solved, the rear arches stood 11 mm too far out. The published 1.723 m settles it."""
    P = np.array(P, float)
    x = np.abs(P[..., 0])
    k = np.clip((x - .60) / .22, 0, 1)
    P[..., 0] *= 1 - .0135 * k * k * (3 - 2 * k)
    return P


def thin(P, step=0.02):
    n = max(2, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / step))
    return resample(P, n)


def band():
    n = len(BAND) - 1
    S = lofted(np.swapaxes(narrow(BAND), 0, 1), np.r_[0:4, 4, 4.5, 5:n + 1].astype(float), [0, .5, 1, 1.6, 2.3, 3, 3.5, 4, 4.4, 4.75, 5, 5.25, 5.6, 6], 300, 110)
    outside(S, (0, .7, 0))
    # lines whose depth the photographs settle, and those that only say where on the surface they are (weight 0.05)
    pts, w = [], []

    def add(P, k):
        P = np.atleast_2d(P)
        pts.append(P)
        w.append(np.full(len(P), k))

    for k, a, b in (("bseam", 0, None), ("archF", 2, None), ("doorA", 3, None), ("doorB", 1, None), ("doorC", 0, None), ("qseam", 0, None), ("archR", 0, 34), ("gate", 1, None), ("lampcut", 1, None), ("hood", 5, 36)):
        add(thin(L[k][a:b]), 1.0)
    for k, a, b in (("beltR", 12, 36), ("drllo", 0, 30)):
        add(thin(L[k][a:b]), .5)
    for n_ in ("bl", "bp", "tg", "tu", "ba", "dA", "dB", "ar"):
        add(right(n_), 3.0)
    add((X["s1"] * [-1, 1, 1] + X["s4"]) / 2, 5)
    add((X["s2"] * [-1, 1, 1] + X["s3"]) / 2, 5)
    pts, w = narrow(np.vstack(pts)), np.concatenate(w)
    row = lambda r, a, b: thin(A([BAND[i][r] for i in range(a, b)], float))
    edge = [rim(S, thin(L["drlup"][::-1]), 6, weight=1.0), rim(S, thin(L["hood"][4:36]), 6), rim(S, row(6, 8, 16), 6), rim(S, thin(L["rslo"][:21]), 6), rim(S, row(0, 0, len(BAND)), 0, weight=.5)]
    d = settle(S, pts, w, edge=edge, stiff=STIFF, own=OWN, stay=STAY, centre=("u0", "u1"))
    return S, pts, w, d


# ---------------------------------------------------------------- the top
HOOD = [  # from its front edge back to the scuttle; from the middle out to the shut line
    [(0, .700, -2.034), (.17, .722, -2.022), (.40, .775, -1.958), (.55, .812, -1.858), (.662, .845, -1.755)],
    [(0, .812, -2.000), (.17, .820, -1.986), (.39, .848, -1.908), (.54, .868, -1.81), (.664, .878, -1.68)],
    [(0, .885, -1.905), (.19, .892, -1.885), (.40, .908, -1.80), (.555, .912, -1.70), (.683, .903, -1.589)],
    [(0, .945, -1.77), (.2, .950, -1.75), (.42, .960, -1.67), (.58, .955, -1.58), (.709, .928, -1.49)],
    [(0, .990, -1.61), (.22, .995, -1.60), (.44, .998, -1.53), (.61, .986, -1.45), (.737, .959, -1.347)],
    [(0, 1.022, -1.45), (.22, 1.026, -1.44), (.45, 1.026, -1.38), (.63, 1.012, -1.30), (.748, .990, -1.204)],
    [(0, 1.046, -1.32), (.22, 1.049, -1.30), (.43, 1.049, -1.24), (.61, 1.040, -1.16), (.73, 1.031, -1.10)],
    [(0, 1.063, -1.22), (.2, 1.064, -1.205), (.40, 1.063, -1.14), (.56, 1.062, -1.055), (.665, 1.070, -.97)],
]
SCREEN = [
    [(0, 1.040, -1.245), (.2, 1.040, -1.235), (.4, 1.043, -1.18), (.57, 1.050, -1.085), (.695, 1.060, -.985)],
    [(0, 1.17, -1.005), (.2, 1.17, -.997), (.37, 1.17, -.955), (.53, 1.17, -.89), (.655, 1.168, -.843)],
    [(0, 1.30, -.758), (.18, 1.30, -.752), (.34, 1.298, -.72), (.48, 1.292, -.68), (.608, 1.290, -.650)],
    [(0, 1.435, -.485), (.17, 1.435, -.478), (.32, 1.434, -.455), (.44, 1.433, -.43), (.537, 1.432, -.412)],
]
ROOF = [  # from the windscreen back to the spoiler's edge
    [(0, 1.430, -.492), (.2, 1.430, -.480), (.38, 1.430, -.45), (.47, 1.431, -.432), (.51, 1.432, -.425), (.545, 1.433, -.41)],
    [(0, 1.507, -.25), (.2, 1.504, -.245), (.38, 1.491, -.235), (.48, 1.476, -.225), (.54, 1.462, -.22), (.575, 1.447, -.215)],
    [(0, 1.540, .1), (.2, 1.536, .1), (.38, 1.520, .1), (.48, 1.500, .1), (.545, 1.480, .1), (.585, 1.457, .1)],
    [(0, 1.550, .5), (.2, 1.546, .5), (.38, 1.530, .5), (.48, 1.510, .5), (.545, 1.490, .5), (.583, 1.465, .5)],
    [(0, 1.550, .86), (.2, 1.546, .86), (.38, 1.530, .86), (.48, 1.508, .86), (.54, 1.488, .86), (.580, 1.462, .86)],
    [(0, 1.547, 1.0), (.2, 1.543, 1.0), (.38, 1.526, 1.0), (.485, 1.500, 1.0), (.55, 1.465, 1.0), (.592, 1.410, 1.0)],
    [(0, 1.542, 1.13), (.2, 1.538, 1.13), (.38, 1.520, 1.13), (.49, 1.490, 1.13), (.56, 1.443, 1.13), (.619, 1.352, 1.134)],
    [(0, 1.529, 1.30), (.2, 1.524, 1.30), (.38, 1.504, 1.30), (.49, 1.470, 1.29), (.565, 1.420, 1.29), (.614, 1.352, 1.305)],
    [(0, 1.504, 1.41), (.2, 1.500, 1.405), (.37, 1.486, 1.385), (.47, 1.465, 1.365), (.55, 1.410, 1.345), (.592, 1.352, 1.340)],
    [(0, 1.479, 1.50), (.2, 1.477, 1.485), (.36, 1.470, 1.452), (.46, 1.462, 1.425), (.54, 1.420, 1.405), (.583, 1.352, 1.388)],
]
BACK = [
    [(0, 1.183, 1.676), (.25, 1.185, 1.666), (.42, 1.193, 1.632), (.53, 1.206, 1.567), (.617, 1.222, 1.492)],
    [(0, 1.265, 1.59), (.25, 1.265, 1.575), (.42, 1.270, 1.535), (.53, 1.280, 1.475), (.614, 1.288, 1.398)],
    [(0, 1.350, 1.495), (.25, 1.350, 1.48), (.42, 1.350, 1.435), (.53, 1.350, 1.37), (.611, 1.352, 1.305)],
    [(0, 1.430, 1.40), (.25, 1.430, 1.38), (.42, 1.420, 1.33), (.52, 1.410, 1.27), (.59, 1.400, 1.21)],
]
SIDE = [  # from the belt up to the roof's edge; from the windscreen's foot back to the rear corner. The middle row bows out
    [(.712, 1.066, -.94), (.765, 1.068, -.86), (.777, 1.058, -.66), (.773, 1.054, -.42), (.770, 1.052, -.2), (.768, 1.054, .17), (.757, 1.068, .5), (.732, 1.108, .8), (.690, 1.200, .96), (.655, 1.282, 1.06)],
    [(.695, 1.098, -.918), (.712, 1.137, -.82), (.703, 1.18, -.645), (.690, 1.225, -.445), (.682, 1.247, -.225), (.692, 1.257, .17), (.686, 1.268, .5), (.668, 1.288, .8), (.643, 1.317, .96), (.631, 1.327, 1.065)],
    [(.675, 1.128, -.895), (.640, 1.206, -.785), (.608, 1.300, -.635), (.572, 1.392, -.47), (.566, 1.440, -.25), (.585, 1.457, .17), (.583, 1.465, .5), (.580, 1.463, .80), (.586, 1.430, .96), (.605, 1.372, 1.07)],
]


def _sheet(T, inner, nu=90, nv=60, pts=None, **k):
    """A sheet from a table given row by row, v down the list; knots at its rows and stations."""
    m, n = len(T), len(T[0])
    S = lofted(T, np.arange(n, dtype=float), np.arange(m, dtype=float), nu, nv)
    outside(S, inner)
    if pts is not None:
        if "edge" in k:
            k["edge"] = k["edge"](S)
        settle(S, pts, 1.0, **(dict(stiff=.1, own=.01, stay=1e-4) | k))
    return S


def tops():
    o = {}
    o["hood"] = _sheet(HOOD, (0, .6, -1.2), pts=np.vstack([thin(L["hood"][3:37]), thin(L["drlup"])]), centre=("u0",), own=.02, edge=lambda S: [rim(S, thin(L["hood"][4:36]), u=4), rim(S, thin(A(HOOD[0], float)), 0)])
    o["screen"] = _sheet(SCREEN, (0, .8, 0), pts=thin(L["pillin"]), centre=("u0",), edge=lambda S: [rim(S, thin(L["pillin"]), u=4)])
    side = A([q[-1] for q in ROOF], float)
    o["roof"] = _sheet(ROOF, (0, 1.0, .4), 120, 120, pts=thin(L["spoil"]), centre=("u0",), edge=lambda S: [rim(S, thin(side), u=5)])
    o["back"] = _sheet(BACK, (0, .8, .3), pts=thin(L["rslo"][:21]), centre=("u0",), edge=lambda S: [rim(S, thin(L["rslo"][:21]), 0)])
    o["side"] = _sheet(SIDE, (0, 1.2, .1), 160, 60)
    return o


def zebra(S, out, bands=26):
    """The sheet laid out flat with stripes that a waving surface would bend."""
    import cv2

    n = S.N.reshape(*S.shape, 3)
    a = np.degrees(np.arctan2(n[..., 1], np.hypot(n[..., 0], n[..., 2])))
    b = np.degrees(np.unwrap(np.arctan2(n[..., 0], -n[..., 2]), axis=0))
    im = np.concatenate([(np.sin(np.radians(q) * bands) * 120 + 128) for q in (a, b)], 1)
    cv2.imwrite(out, cv2.resize(np.uint8(im.T[::-1]), (1500, 1000), interpolation=cv2.INTER_CUBIC))


if __name__ == "__main__":
    S, pts, w, d = band()
    for lo in (.3, .5, 1, 3):
        k = w >= lo
        print(lo, "median", np.median(d[k]).round(4), "95%", np.quantile(d[k], .95).round(4), "max", d[k].max().round(4), pts[k][d[k].argmax()])
    zebra(S, sys.argv[1]) if len(sys.argv) > 1 else None
