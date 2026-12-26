"""The large surfaces of the right half, each a Relief drawn onto the measured lines and outlines: side (all round from bumper to bumper), canopy
(windows and rear pillar), bonnet, windscreen, roof, rear glass.  python shape.py keeps them in WORK/shape.pkl."""
import json, os, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "measure"), str(HERE.parents[2] / "tools")]
from scipy.interpolate import PchipInterpolator, CubicSpline
from vehicles import skim
from vehicles.sheet import resample
from relief import Relief
from space import VIEW, side_of, traces, Mirrored

WORK = Path(os.environ.get("WORK", "."))
A = np.array
L = {k: A(v) for k, v in json.loads((HERE / "measured/lines.json").read_text()).items()}
M = {k: A(v) for k, v in json.loads((HERE / "measured/points.json").read_text()).items()}


def put(name, n=60, lo=0.0, hi=1.0, move=(0, 0, 0)):
    p = resample(L[name], 200)
    return p[np.linspace(lo * 199, hi * 199, n).astype(int)] + move


def rays(view, p):
    """Sight lines through places in a picture, on the right side of the car whichever side the picture shows."""
    c = Mirrored(VIEW[view]) if side_of(view) < 0 else VIEW[view]
    d = c.sight(VIEW[view].pix(p))
    return np.repeat(c.place[None], len(d), 0), d


def plane_at(view, p, k, value):
    """Where sight lines cross the plane on which coordinate k has a value."""
    o, d = rays(view, A(p, float))
    return o + d * ((value - o[:, k]) / d[:, k])[:, None]


def edge(view, p, within, where, inward=0.0, weight=1.0, n=60):
    c = VIEW[view]
    q = skim.planes(c, c.pix(A(p, float)), c.pix(A([within], float))[0], n, where)
    q["back"] = inward                              # how far inside this outline the surface lies, as paint under a cladding
    q["weight"] = weight
    return q


# ------------------------------------------------------------------ side
RING = CubicSpline(*(lambda p: (np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))], p))(A([
    (0, -2.06), (0.25, -2.045), (0.48, -1.975), (0.655, -1.835), (0.745, -1.64), (0.785, -1.35), (0.80, -0.9), (0.80, 0), (0.80, 0.9), (0.785, 1.35), (0.745, 1.62), (0.66, 1.81), (0.49, 1.94), (0.25, 2.005), (0, 2.02)])), bc_type=((1, (1, 0)), (1, (-1, 0))))
LONG = RING.x[-1]


def ring(u, y):
    p, t = RING(np.clip(u, 0, LONG)), RING(np.clip(u, 0, LONG), 1)
    t /= np.linalg.norm(t, axis=1)[:, None]
    z = np.zeros(len(p))
    return np.c_[p[:, 0], y, p[:, 1]], np.c_[-t[:, 1], z, t[:, 0]] * -1


# Chosen on stripes, not on misses: at (0.08, 0.008) every seam was met within 4 mm and a level line wavered by 20 mm along the doors, now by 2.
STIFF, QUIET = (2.0, 0.04), (0.50, 0.12)


def SOFT(u, y):
    """The ends turn within a hand's width, the doors in a metre."""
    z = RING(np.clip(u.ravel(), 0, LONG))[:, 1].reshape(u.shape)
    return 0.012 + 0.988 * np.clip((1.50 - np.abs(z - .05)) / .25, 0, 1)


def side():
    b, d = ring(A([LONG / 2]), A([.7]))
    assert d[0, 0] > 0
    s = Relief(ring, np.linspace(0, LONG, 230), np.linspace(0.18, 1.20, 128), (0, .7, 0))
    s.quiet = QUIET
    P, W = [], []
    def add(p, w=1.0):
        p = np.atleast_2d(p); P.append(p); W.append(np.full(len(p), w))
    for n in ("seam_a", "seam_b", "seam_c", "seam_fb", "seam_rb"): add(put(n), 2)
    add(put("gate", 50, 0.1), 2)
    add(put("tail_low", 40), 2)
    # The rear pillar above the shoulder's fold: the canopy takes over from there and is held to this surface where they overlap.
    add(put("tail_front", 60, .38, 1), 2); add(put("glass_r", 20, .62, .9), 1); add(M["tlC"], 2); add(M["tlD"], 2)
    add(put("belt", 80, 0, 1, (0, -.006, 0)), 2)
    add(put("hood", 40, .12), 1.5); add(put("hood", 24, 0, .14), 8)
    add(put("drl_b", 50, 0, .97), 2); add(put("lamp", 60), .6); add(put("blade_t", 40), 1); add(put("grille", 60), 1)
    add(put("bump_t", 40, 0, .8), .6)
    add(put("sill_t", 40, 0, 1), .7)
    for k in ("fsen", "pl_t", "pl_b"): pass
    add(M["fsen"], 2); add(M["clad_f"], 1); add(M["siltip"], 1)
    for k, w in (("ptip1", 1), ("ptip2", 1), ("refl_i", 1), ("refl_o", 1), ("sen1", 1), ("sen2", 1), ("fuel_f", .5), ("fuel_r", .5)): add(M[k], w)
    # The middle of nose and tail from the side drawing's outline; the plate's bracket and the badge hide some of it.
    nose = A([(-2.066, .700), (-2.100, .690), (-2.126, .672), (-2.136, .655), (-2.138, .612), (-2.136, .575), (-2.128, .54), (-2.118, .50), (-2.114, .477), (-2.105, .40), (-2.10, .30), (-2.10, .2)])
    # Only where the drawing's outline really turns: copied pixel by pixel, its 2 mm steps ripple the tailgate.
    tail = A([(2.001, 1.173), (2.040, 1.145), (2.066, 1.105), (2.077, 1.055), (2.081, 1.0), (2.085, .955), (2.077, .89), (2.064, .83), (2.058, .785), (2.066, .748), (2.084, .715), (2.088, .69), (2.076, .665), (2.060, .648), (2.075, .620), (2.100, .57), (2.133, .503), (2.140, .475), (2.127, .43), (2.118, .38), (2.10, .32), (2.10, .20)])
    q_ = np.linspace(.20, 1.173, 80)[::-1]; tail = np.c_[PchipInterpolator(tail[::-1, 1], tail[::-1, 0])(q_), q_]
    for x, dz in ((0, 0), (.12, .004), (.24, .017)):
        add(np.c_[np.full(len(nose), x), nose[:, 1], nose[:, 0] + dz], 1.5 if x < .2 else .7)
    add(put("chin", 40, .3, 1), 1.5)
    # The tail is one section drawn sideways: at the middle it is the side drawing's outline, at the gate's seam what the photographs give,
    # and its folds sink a centimetre on the way out, as the rear drawing shows.
    g_ = put("gate", 100); g_ = g_[np.argsort(g_[:, 1])]
    ty = np.interp(np.linspace(0, 1, 46), np.linspace(0, 1, len(tail)), tail[:, 1]); ty = np.linspace(.62, 1.13, 46)
    tz = np.interp(ty, tail[::-1, 1], tail[::-1, 0])
    sm = np.interp(ty, ty, np.convolve(np.pad(tz, 9, "edge"), np.ones(19) / 19, "valid"))
    gone = np.clip(sm - np.interp(ty, g_[:, 1], g_[:, 2]), .02, .2)
    for x in np.linspace(0, .56, 10):
        k = (x / .58) ** 2.2
        add(np.c_[np.full(46, x), ty - .011 * (x / .7) ** 2, tz - gone * k], 1.0 if x < .5 else .5)
    # The corner under the lamp turns as the lamp's own lower edge does, between the bumper's seam and the gate's.
    tl, sr_ = put("tail_low", 24), put("seam_rb", 100); sr_ = sr_[np.argsort(sr_[:, 1])]
    way = np.linspace(0, 1, 24)[:, None]
    bulge = tl - (tl[:1] * (1 - way) + tl[-1:] * way)
    for y in np.linspace(.97, .70, 9):
        a, b = (A([np.interp(y, q[:, 1], q[:, k]) for k in range(3)]) for q in (sr_, g_))
        p_ = a * (1 - way) + b * way + bulge; p_[:, 1] = y
        add(p_, .8)
    lowt = tail[tail[:, 1] < .62]
    for x, dz in ((0, 0), (.12, .003), (.24, .013), (.36, .034)):
        add(np.c_[np.full(len(lowt), x), lowt[:, 1], lowt[:, 0] - dz], 1.0)
    P, W = np.concatenate(P), np.concatenate(W)
    s.fit(P, W * 4, centre=("u0", "u1"), stiff=STIFF, soft=SOFT)
    U = lambda q: np.c_[s.foot(q)[:2]] if False else np.stack(s.drop(q)[:2], 1)

    def on(view, p, off=0.0):
        """Traces of one picture laid on the surface as it is now, in (u, y)."""
        o, d = rays(view, A(p, float))
        X = o + d * np.clip(((A([.8, .7, 0]) - o) * d).sum(1), 0, None)[:, None]
        t = np.zeros(len(o))
        see = s.N
        out = []
        for a, b in zip(o, d):
            w = s.P - a
            q = w @ b
            e = np.linalg.norm(w - q[:, None] * b, axis=1) + np.where((see @ b) < 0, 0, 9)
            k = np.nonzero(e < e.min() + .015)[0]
            i = k[np.argmin(q[k] + e[k] * 10)]
            out.append((s.U[i], s.V[i]))
        return A(out)

    cut = lambda k, x, y, p: A(p, float) / k + [x, y]
    folds = [
        (on("S", [(800, 315), (989, 334), (1155, 351), (1368, 364), (1700, 391), (1868, 399), (2043, 420), (2144, 436)]), [.02, .02, .02, .02, .04, .1, .3], .012),
        (on("R", cut(4.722, 50, 280, [(290, 243), (400, 238), (700, 226), (1000, 220), (1610, 218)])), .02, .012),
        (on("S", cut(2.235, 0, 0, [(360, 725), (737, 727), (1040, 732), (1265, 742), (1450, 760), (1560, 785), (1660, 810), (1760, 845)])), [.01, .01, .01, .02, .05, .2, .5, 1], .012),
        (on("R", cut(4.722, 50, 280, [(330, 740), (600, 738), (1610, 734)])), .05, .012),
        (on("F", cut(4.25, 60, 370, [(110, 405), (340, 445), (600, 482), (850, 500), (1160, 508), (1626, 512)])), [.3, .05, .02, .02, .02], .010),
        (on("F", cut(4.25, 60, 370, [(1000, 378), (1080, 358), (1300, 353), (1626, 352)])), [.3, .05, .03, .03], .010),
        (U(put("drl_b", 60)), .03, .014),
        (U(put("bump_t", 60)), .1, .010),
        (U(put("grille", 60)), .1, .010),
        (np.c_[np.linspace(0, LONG, 5), np.full(5, .355)], .3, .010),
    ]
    F = lambda p: cut(4.13, 0, 30, p)
    y_in = lambda a, b: (lambda q: (q[:, 1] > a) & (q[:, 1] < b))
    outlines = [
        edge("F", [(96.3, 290), (93, 300), (90, 310)], (300, 420), y_in(.95, 1.06), n=12),
        edge("F", [(85, 333), (84, 341)], (300, 420), y_in(.9, .95), n=6),
        edge("F", [(79.5, 366), (79, 380), (79, 395), (78.5, 404)], (300, 420), y_in(.75, .88), n=14),
        edge("F", [(78, 408), (77, 420), (77.5, 440), (78, 480), (78, 520), (80, 550), (83, 580)], (300, 420), y_in(.33, .76), inward=.009, n=30),
        edge("R", [(783 - 90, 296), (783 - 86, 303)], (390, 380), y_in(.98, 1.04), n=6),
        edge("R", [(783 - 78, 326), (783 - 75, 334)], (390, 380), y_in(.92, .96), n=6),
        edge("R", [(783 - 72, 358), (783 - 71.5, 372), (783 - 71, 384)], (390, 380), y_in(.78, .88), n=10),
        edge("R", [(783 - 70.5, 400), (783 - 70, 440), (783 - 71, 480), (783 - 72.5, 520)], (390, 380), y_in(.44, .75), inward=.009, n=24),
        edge("T", [(648, 69), (712, 67), (791, 66), (840, 66)], (700, 400), lambda q: (q[:, 2] > -.7) & (q[:, 2] < 0), n=20),
        edge("T", [(950, 66), (1027, 67), (1106, 69), (1185, 71), (1260, 70)], (700, 400), lambda q: (q[:, 2] > 0) & (q[:, 2] < .9), n=24),
        edge("T", [(240, 68), (318, 66), (397, 65), (476, 66), (530, 69)], (700, 400), lambda q: (q[:, 2] > -1.7) & (q[:, 2] < -.9), inward=.009, n=24),
        edge("T", [(1645, 74), (1660, 79), (1675, 84), (1690, 89), (1705, 93), (1720, 98), (1735, 105), (1750, 114)], (1500, 400), lambda q: (q[:, 2] > 1.6) & (q[:, 1] > .35) & (q[:, 1] < 1.0), inward=.002, n=30),
        edge("T", [(1765, 126), (1780, 147), (1795, 198), (1804, 240), (1810, 291), (1814, 350)], (1400, 420), lambda q: (q[:, 2] > 1.85) & (q[:, 1] > .30) & (q[:, 1] < .62), n=24),
        edge("T", [(80, 149), (95, 135), (110, 122), (125, 111), (140, 100), (155, 89), (170, 80), (185, 74), (200, 71)], (500, 420), lambda q: (q[:, 2] < -1.5) & (q[:, 1] > .2) & (q[:, 1] < .6), n=30),
        edge("T", [(1400, 65.5), (1500, 65), (1578, 66), (1620, 71)], (700, 400), lambda q: (q[:, 2] > 1.1) & (q[:, 2] < 1.7), inward=.009, n=20),
    ]
    miss = s.fit(P, W * 4, folds=folds, outlines=outlines, hold=9, centre=("u0", "u1"), stiff=STIFF, soft=SOFT)
    print("side: points mm", np.percentile(miss * 1000, [50, 80, 95, 100]).round(1), "left out", s.left_out, "outlines mm", [round(float(np.nanmean(np.abs(m)) * 1000), 1) for m in s.miss])
    s.worst = [(P[i].round(2).tolist(), round(miss[i] * 1000)) for i in np.argsort(-miss)[:200:20]]
    print(s.worst)
    s.on = None
    return s


# ------------------------------------------------------------------ canopy: windows, door frames, rear pillar
def wall(u, y):
    return np.c_[.80 - .42 * (y - .9), y, u], np.tile(A([.92, .39, 0]) / np.hypot(.92, .39), (len(u), 1))


def canopy(side_):
    s = Relief(wall, np.linspace(-1.20, 2.02, 150), np.linspace(.90, 1.62, 78), (0, 1.0, .3))
    P, W = [], []
    def add(p, w=1.0): P.append(np.atleast_2d(p)); W.append(np.full(len(np.atleast_2d(p)), w))
    add(put("belt", 80), 2); add(put("canopy", 100), 2); add(put("rail_o", 60, .04, .97), 1.5); add(put("tail_front", 50, 0, .6), 2)
    add(put("glass_r", 60, 0, .97), 2); add(put("screen_side", 40, .12), 2)
    # Where the side goes on under the canopy, both are one skin: the canopy lies on the side's own places there.
    P_, N_ = side_.P, side_.N
    k = ((P_[:, 1] > 1.10) & (P_[:, 1] < 1.195) & (P_[:, 2] > 1.17) & (P_[:, 2] < 1.95)) | ((P_[:, 1] > 1.04) & (P_[:, 1] < 1.115) & (P_[:, 2] > -1.19) & (P_[:, 2] < -1.03))
    k &= P_[:, 0] > .5
    add(P_[k][::3], 3)
    for k in ("seamBtop", "spC", "tlA", "tlB", "qtip"): add(M[k], 2)
    P, W = np.concatenate(P), np.concatenate(W)
    row = lambda k, x0, y0, p: A(p, float) / k + [x0, y0]
    out = [edge("F", row(4.13, 0, 30, [(840, 230), (790, 330), (740, 420), (690, 520), (640, 640), (600, 740), (570, 830), (545, 895)]), (400, 200), lambda q: (q[:, 1] > 1.14) & (q[:, 1] < 1.5), weight=1.0),
           edge("R", [(783 - 177, 105), (783 - 160, 138), (783 - 145, 170), (783 - 130, 203), (783 - 120, 235)], (390, 200), lambda q: (q[:, 1] > 1.14) & (q[:, 1] < 1.5), weight=1.0)]
    miss = s.fit(P, W * 4, outlines=out, hold=2, stiff=(2e-2, 2e-2))
    print("canopy: points mm", np.percentile(miss * 1000, [50, 80, 95, 100]).round(1), "left out", s.left_out, [round(float(np.nanmean(np.abs(m)) * 1000), 1) for m in s.miss])
    return s


# ------------------------------------------------------------------ surfaces seen from above
def flat(u, v): return np.c_[u, np.ones(len(u)), v], np.tile(A([0., 1, 0]), (len(u), 1))


def mid(p): return np.c_[np.zeros(len(p)), A(p)[:, 1], A(p)[:, 0]]


def bonnet(side_):
    s = Relief(flat, np.linspace(0, .80, 66), np.linspace(-2.12, -1.10, 82), (0, .5, -1.5))
    top = mid([(-1.343, 1.086), (-1.414, 1.085), (-1.502, 1.069), (-1.590, 1.051), (-1.678, 1.031), (-1.766, 1.006), (-1.854, .975), (-1.925, .943), (-1.977, .913), (-2.021, .881), (-2.051, .854)])
    # The wing's own finished edge, so that the seam has no step; the traced line only where the wing's surface has left it, by the windscreen.
    h = put("hood", 60)
    w_ = side_.eval(*side_.foot(h)[:2])
    k = np.clip((np.linalg.norm(w_ - h, axis=1) - .014) / .010, 0, 1)[:, None]
    P = np.concatenate([w_ * (1 - k) + h * k, put("drl_t", 80, 0, .95), top, top[:1] + [.3, -.004, 0]])
    W = np.concatenate([np.full(60, 6.), np.full(80, 2.), np.full(len(top), 4.), [.5]])
    T = lambda p: plane_at("T", A(p, float) / 2.969, 1, 1.0)[:, [0, 2]]
    back = plane_at("T", A([(1000, 1277), (1010, 1100), (1030, 950), (1090, 700), (1170, 520), (1230, 460)]) / 2.969, 1, 1.09)
    yb = plane_at("F", A([(1890, 995), (1700, 996), (1500, 1000), (1000, 1010), (700, 995), (650, 985)]) / 4.13 + [0, 30], 2, -1.2)
    P = np.concatenate([P, np.c_[back[:, 0], np.interp(back[:, 0], yb[:, 0], yb[:, 1]), back[:, 2]]]); W = np.r_[W, np.full(6, 1.)]
    # The pressed folds die away a hand's width before the light bar.
    folds = [(T([(330, 1080), (460, 1052), (700, 1000), (1020, 960)]), [1, .3, .08, .05], .018), (T([(620, 474), (740, 440), (1010, 400), (1240, 378)]), [1, .3, .1, .08], .018)]
    s.quiet = (.08, .08)
    miss = s.fit(P, W * 4, folds=folds, centre=("u0",), stiff=(.03, .03))
    print("bonnet: points mm", np.percentile(miss * 1000, [50, 80, 95, 100]).round(1), "left out", s.left_out)
    return s


def screen():
    s = Relief(flat, np.linspace(0, .74, 50), np.linspace(-1.30, -.36, 60), (0, .5, -.5))
    top = plane_at("S", [(1900, 290), (1800, 233), (1650, 152), (1500, 88)], 0, 0.0)
    P = np.concatenate([put("screen_side", 60), put("screen_top", 40), top])
    miss = s.fit(P, np.r_[np.full(100, 8.), np.full(len(top), 8.)], centre=("u0",), stiff=(1e-1, 1e-1))
    print("screen: points mm", np.percentile(miss * 1000, [50, 80, 95, 100]).round(1))
    return s


def roof():
    s = Relief(flat, np.linspace(0, .62, 50), np.linspace(-.52, 1.72, 130), (0, .5, .5))
    top = plane_at("S", [(1475, 80), (1400, 58), (1300, 40), (1150, 28), (1000, 30), (800, 37), (600, 50), (430, 67), (350, 81), (290, 92)], 0, 0.0)
    P = np.concatenate([put("rail_o", 80), put("screen_top", 40), put("spoil_edge", 50, 0, .96), top, [M["roofgate"]]])
    W = np.concatenate([np.full(80, 4.), np.full(40, 8.), np.full(50, 4.), np.full(len(top), 8.), [4.]])
    row = A([(1030, 145), (1200, 130), (1500, 112), (1700, 106), (1890, 103)]) / 4.13 + [0, 30]
    out = [edge("F", row, (440, 200), lambda q: q[:, 1] > 1.5, weight=.5)]
    miss = s.fit(P, W, outlines=out, centre=("u0",), stiff=(3e-2, 3e-2), soft=lambda u, v: np.where((u > .38) & (v > 1.2), .003, 1.))
    print("roof: points mm", np.percentile(miss * 1000, [50, 80, 95, 100]).round(1), [round(float(np.nanmean(np.abs(m)) * 1000), 1) for m in s.miss])
    return s


def rearglass():
    s = Relief(flat, np.linspace(0, .62, 50), np.linspace(1.40, 2.06, 50), (0, .5, 1.5))
    top = plane_at("S", [(315, 125), (260, 160), (200, 200), (150, 237), (105, 272)], 0, 0.0)
    low = plane_at("R", [(408, 244.6), (300, 245), (170.5, 245.3)], 1, 1.177)
    P = np.concatenate([put("glass_r", 60, 0, .85), top])
    miss = s.fit(P, np.full(len(P), 8.), centre=("u0",), stiff=(1e-1, 1e-1))
    print("rear glass: points mm", np.percentile(miss * 1000, [50, 80, 95, 100]).round(1))
    return s


def load():
    """The surfaces as they were last kept."""
    out, away = {}, dict(side=(0, .7, 0), canopy=(0, 1, .3))
    for k, q in pickle.load(open(WORK / "shape.pkl", "rb")).items():
        s = Relief(dict(side=ring, canopy=wall).get(k, flat), q["gu"], q["gv"], away.get(k, (0, .5, -.5)))
        s.h = q["h"]; s.grid(); out[k] = s
    return out


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    out = dict(side=side())
    out.update(canopy=canopy(out["side"]), bonnet=bonnet(out["side"]), screen=screen(), roof=roof(), rearglass=rearglass())
    pickle.dump({k: dict(gu=s.gu, gv=s.gv, h=s.h) for k, s in out.items()}, open(WORK / "shape.pkl", "wb"))
