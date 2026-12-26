"""The large surfaces of the right half, each a vehicles.relief.Relief drawn onto the measured lines and outlines: hull (all round from the bumper's paint to the roof's gap, with
pillars and window frames), bonnet, windscreen, roof, hatch (the tail's glass). `python shape.py` keeps them in WORK/shape.pkl."""
import json, os, pickle, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools"), str(HERE / "measure")]
from vehicles import skim, survey
from vehicles.relief import Relief
from vehicles.crease import Creased
from vehicles import panels
from vehicles.panels import Flat
from vehicles.outside import Skin
from vehicles.sheet import resample
WORK = Path(os.environ.get("WORK", ".")); A = np.array
measured = lambda n: json.loads((HERE / "measured" / (n + ".json")).read_text())
L = {k: A(r["at"]) for k, r in measured("lines").items()}; M = {k[:-2]: A(p) for k, p in measured("points").items() if k.endswith("_r")}; K = survey.load(HERE / "measured/cameras.json"); T = measured("traces")
def put(name, n=60, lo=0., hi=1., move=(0, 0, 0)): p = resample(L[name], 240); return p[np.linspace(lo * 239, hi * 239, n).astype(int)] + A(move)
def ring(p, a, b):
    """By its true length at the ends too. Where it ran slower, at nose and tail, the grid was closer and gave way sooner: a soft ridge down the middle of the car."""
    p = A(p, float); d = np.linalg.norm(np.diff(p, axis=0), axis=1); whole = d.sum(); way = lambda q: A(q, float) / np.linalg.norm(q) * whole; return CubicSpline(np.r_[0, np.cumsum(d)] / whole, p, bc_type=((1, way(a)), (1, way(b))))
# from the middle of the nose round the corner, along the side and round to the middle of the tail, below the windows and at the roof
LOW = ring([(0, -2.30), (.30, -2.27), (.55, -2.19), (.74, -2.05), (.85, -1.82), (.895, -1.45), (.90, -.9), (.89, 0), (.90, .9), (.90, 1.45), (.875, 1.85), (.80, 2.11), (.62, 2.29), (.32, 2.38), (0, 2.41)], (3, 0), (-3, 0))
HIGH = ring([(0, -2.16), (.22, -2.12), (.38, -2.02), (.49, -1.85), (.55, -1.6), (.57, -1.3), (.575, -.8), (.575, 0), (.575, .8), (.575, 1.35), (.57, 1.70), (.545, 1.93), (.44, 2.06), (.24, 2.12), (0, 2.14)], (3, 0), (-3, 0))
LONG, FORCE, STIFF = 6.0, 12., (.30, .006)
def round_(u, y):
    """The base of the hull: a ring that draws in above the shoulder, and the way out from it, level."""
    k = np.clip((np.asarray(y) - 1.02) / .62, 0, 1.2)[:, None]; k = np.where(k < .15, k * k / .3, k - .075); u = np.clip(u / LONG, 0, 1); p = LOW(u) * (1 - k) + HIGH(u) * k; t = LOW(u, 1) * (1 - k) + HIGH(u, 1) * k; t /= np.linalg.norm(t, axis=1)[:, None]
    return np.c_[p[:, 0], y, p[:, 1]], np.c_[t[:, 1], 0 * u, -t[:, 0]]
class Fit:
    def __init__(s): s.P, s.W = [], []
    def add(s, p, w=1.): p = np.atleast_2d(A(p, float)); p = p[p[:, 0] > -.004]; s.P.append(p); s.W.append(np.full(len(p), float(w)))
    def run(s, name, r, force=4., **k):
        P, W = np.concatenate(s.P), np.concatenate(s.W); miss = r.fit(P, W * force, **k); q = np.percentile(miss * 1000, [50, 80, 95, 100]).round(1)
        print(f"{name}: points {q} mm, left out {r.left_out}, outlines", [round(float(np.nanmean(np.abs(m)) * 1000), 1) for m in getattr(r, "miss", [])], "worst", [(P[i].round(2).tolist(), round(miss[i] * 1000)) for i in np.argsort(-miss)[:160:20]]); return r
def outline(name, within, where=None, views=None):
    """An outline lies on the side of the car that is turned away from the camera: seen from the right it is the left side's, so it is mirrored."""
    out = []
    for v, p in T[name].items():
        if views and v not in views: continue
        q = skim.planes(K[v], A(p)[3:-3], K[v].project([within])[0][0], 40, where); m = A([-1. if K[v].place[0] > 0 else 1., 1, 1]); out.append({**q, **{k: q[k] * m for k in ("at", "off", "ray", "along")}})
    return out
def press(s):
    """The lines pressed into the hull: two that cross on the doors, the hollow line under the light bar, and a brow over each wheel. Where they run is measured; how high they stand is
    read off the doors' shut line (18 mm of hollow between the two) and otherwise judged by eye."""
    on = lambda p: s.F0.to(*s.foot(p)[:2]); far = np.linspace(0, 1, 60); ease = lambda *k: np.interp(far, *k); smooth = lambda p, w: resample(np.c_[panels.smooth(p, w), np.zeros(len(panels.smooth(p, w)))], 60)[:, :2]; nose = put("nose_fold", 60); nose[:, 2] = -2.31 + .25 * nose[:, 0] ** 2
    def brow(n, z0):
        p = put(n, 60, .16, .84) - [0, .352, z0]; return p + p * [0, 1, 1] / np.linalg.norm(p[:, 1:], axis=1)[:, None] * .058 + [0, .352, z0]
    calm = lambda n, w: smooth(on(put(n, 60)), w); die = ease([0, .2, .8, 1], [0, 1, 1, 0])
    lay = lambda v, *p: smooth(Skin(s).lay(K[v], p), .05)
    return Creased(s, [dict(line=calm("fold_hi", .04), high=ease([0, .15, .5, .8, 1], [0, .009, .016, .009, 0]), wide=(.24, .11), sharp=.004), dict(line=calm("fold_lo", .04), high=ease([0, .2, .5, .85, 1], [0, .009, .019, .017, 0]), wide=(.13, .11), sharp=.005),
        dict(line=smooth(on(nose), .05), high=ease([0, .4, 1], [0, -.004, -.0045]), wide=(.10, .05), sharp=.007), dict(line=smooth(on(brow("arch_f", -1.42)), .05), high=.0050 * die, wide=(.08, .058), sharp=.007), dict(line=smooth(on(brow("arch_r", 1.42)), .05), high=.0050 * die, wide=(.08, .058), sharp=.007),
        # the shoulder that runs forward from the tail lamp's upper edge and dies in the front door
        dict(line=lay("s2", (440, 387), (560, 387.6), (700, 388.6), (839, 391), (1028, 399), (1250, 409), (1340, 413)), high=ease([0, .35, .7, 1], [.008, .008, .004, 0]), wide=(.16, .12), sharp=.005)])
def hull(fit=True):
    s = Relief(round_, np.linspace(0, LONG, 236), np.linspace(.22, 1.70, 142), (0, .8, 0)); s.quiet = (.50, .12); s.square = 2e4; f = Fit()
    if not fit: return s
    for n in ("dA", "dB", "dC", "qs", "fs", "gate_lo", "clad_r", "clad_f", "lb_top", "tl_top", "tl_low", "gate_foot", "sill_hi"): f.add(put(n), 2)
    L["lb_low"] = L["lb_low"][L["lb_low"][:, 0] > .24]      # nearer to the middle it dips round the badge, and the paint does not
    f.add(L["lb_low"][::4], 2)
    for n in ("arch_f", "arch_r"): f.add(put(n, 80), 2)
    f.add(put("belt", 90), 2); f.add(put("dlo_top", 100), 1.5); f.add(put("ditch", 60), 8); f.add(put("ws_side"), 8); f.add(put("gate_hi"), 8); f.add(put("bonnet", 80), 8); f.add(put("rg_low", 60), 6)      # another surface begins there: a gap that is off makes a step
    f.add(put("fold_lo", 50), .5); f.add(put("rg_low", 40), 2)
    for k in ("hl_t", "hl_b", "rv_hi", "rv_lo", "fh_f", "fh_r", "rh_f"): f.add(M[k] - ([.012, 0, 0] if k[1] == "h" else 0), .5)
    # Between the lines that cross nose and tail the paint runs nearly straight: left alone, the folds beside it would bulge it out by a hand's width.
    def web(a, b, n, out, w=1.):
        a, b = (lambda q: q[np.argsort(q[:, 0])])(L[a]), (lambda q: q[np.argsort(q[:, 0])])(L[b]); at = lambda q, x: A([np.interp(x, q[:, 0], q[:, k]) for k in range(3)])
        for x in np.linspace(.002, .54, 10):
            for t in np.linspace(0, 1, n + 2)[1:-1]: f.add(at(a, x) * (1 - t) + at(b, x) * t + [0, 0, out * 4 * t * (1 - t)], w)
    web("tl_low", "gate_foot", 5, .012); web("tl_top", "tl_low", 3, .004); web("rg_low", "tl_top", 2, .006); web("lb_low", "clad_f", 2, -.006); web("lb_top", "bonnet", 2, -.004)
    # the side windows are nearly flat from the moulding up to their upper edge: 9 mm of bow
    low_, up_ = L["belt"][np.argsort(L["belt"][:, 2])], L["dlo_top"][L["dlo_top"][:, 2].argmax():][::-1]
    for z in np.linspace(-.45, 1.50, 26):
        a, b = (A([np.interp(z, q[:, 2], q[:, k]) for k in range(3)]) for q in (low_, up_))
        for t in (.2, .4, .6, .8): f.add(a * (1 - t) + b * t + [.036 * t * (1 - t), 0, 0], 1)
    # bumpers: the plate's corners, the lower edge that three photographs show, and in front the published length
    for x, y, z in ((0, .46, 2.392), (.17, .54, 2.383), (.16, .38, 2.380), (.40, .45, 2.350), (0, .34, 2.366), (.40, .335, 2.309), (.40, .56, 2.360), (0, .60, -2.318), (0, .45, -2.312), (0, .30, -2.306), (.40, .30, -2.268), (.40, .45, -2.268), (.62, .30, -2.175), (.62, .42, -2.190), (.76, .30, -2.06)): f.add((x, y, z), 1)
    on = lambda p: np.stack(s.drop(p)[:2], 1)
    # The ends turn within a hand's width, the doors in a metre; the frames over the windows follow their lines more freely than the doors.
    # An end may bend some seven times as easily as a side, no more: at fifty times it went through every line exactly and mirrored each millimetre that those are off. The doors are ten times
    # stiffer yet. Their gaps, handles and mouldings disagree by some millimetres, and in the photographs the paint above the folds mirrors in even bands.
    def soft(u, y): z = LOW(np.clip(u.ravel() / LONG, 0, 1))[:, 1].reshape(u.shape); return (.15 + .85 * np.clip((np.where(z > 0, 2.05, 1.72) - np.abs(z)) / .30, 0, 1)) * np.where(y > 1.20, .3, 1) * np.where((y > .98) & (z < -.35), .15, 1) * (1 + 9 * np.clip((1.25 - np.abs(z)) / .35, 0, 1) * np.clip((1.02 - y) / .12, 0, 1))
    folds = [(on(put("lb_top")), .05, .014), (on(put("belt")), .15, .014)]; how = dict(folds=folds, centre=("u0", "u1"), stiff=STIFF, soft=soft)
    f.run("hull", s, FORCE, **how); s.F0 = Flat(s); c = press(s); P = np.concatenate(f.P); u, v = s.drop(P)[:2]; f.P = [P - s.frame(u, v)[2] * c.rise(s.F0.to(u, v))[:, None]]; f.W = [np.concatenate(f.W)]      # what was measured has the folds in it, the sheet under them has not
    return f.run("hull without its folds", s, FORCE, **how)
def flat(a, b, y, n=(150, 60), away=(0, 0, 0)):
    """Heights over a level field: u along the car from a to b, v across."""
    r = Relief(lambda u, v: (np.c_[v, np.full(len(u), y), u], np.tile([0., 1, 0], (len(u), 1))), np.linspace(a, b, n[0]), np.linspace(0, .80, n[1]), away); r.square = 2e3; return r
def bonnet(fit=True):
    s = flat(-2.32, -1.0, .95, (120, 72)); f = Fit()
    if not fit: return s
    f.add(put("bonnet", 100), 3); f.add(put("ws_low", 50, 0, 1), 1.5); f.add(put("lb_top", 40, .3, 1), .3)
    return f.run("bonnet", s, outlines=outline("over_nose", (.2, .85, -1.6), lambda q: (q[:, 2] > -2.12) & (q[:, 2] < -1.15) & (q[:, 0] < .70)), hold=3, stiff=(2e-2, 2e-2), centre=("v0",))
def roof(fit=True):
    s = flat(-.50, 2.36, 1.6, (150, 60)); f = Fit()
    if not fit: return s
    f.add(put("ditch", 80, 0, 1, (-.004, .003, 0)), 2); f.add(put("ws_top", 50), 2); f.add(put("spoil", 60), 1.5); f.add(put("gate_hi", 20, 0, .16), 1.5); f.add([(x, y - .17 * x * x, z) for z, y in ((.1, 1.688), (.54, 1.700), (1.2, 1.692), (1.6, 1.672), (1.9, 1.645), (2.1, 1.618)) for x in (0, .2)], .5)      # nobody saw the middle: a crown that keeps to the published height
    return f.run("roof", s, outlines=outline("over_roof", (.2, 1.3, .8), lambda q: (q[:, 2] > -.35) & (q[:, 2] < 1.9) & (q[:, 0] < .56), ("s1", "s2", "s3")), hold=3, stiff=(3e-2, 3e-2), centre=("v0",))
def screen(fit=True):
    d = A([0, .47, .94]); d /= np.linalg.norm(d); o = A([0, 1.13, -1.35]); n = A([0, d[2], -d[1]])
    s = Relief(lambda u, v: (np.c_[v, o[1] + d[1] * u, o[2] + d[2] * u], np.tile(n, (len(u), 1))), np.linspace(-.02, 1.16, 80), np.linspace(0, .80, 60), (0, .8, 0)); f = Fit()
    if not fit: return s
    f.add(put("ws_side"), 2); f.add(put("ws_top", 50), 2); f.add(put("ws_low", 50, 0, 1), 1.5)
    return f.run("screen", s, stiff=(5e-2, 2e-2), centre=("v0",))
def hatch(fit=True):
    s = Relief(lambda u, v: (np.c_[u, v, 2.31 - .55 * (v - 1.19)], np.tile([0., .48, .877], (len(u), 1))), np.linspace(0, .72, 60), np.linspace(1.14, 1.62, 50), (0, 1.3, 0)); f = Fit()
    if not fit: return s
    e = put("gate_hi", 60, .18, .75); low = resample(L["rg_low"][np.argsort(L["rg_low"][:, 0])], 60); f.add(e, 2); f.add(low, 2)
    e = e[np.argsort(e[:, 1])]; run = lambda y: np.interp(y, e[:, 1], e[:, 2]) - e[0, 2]
    # Its rows keep the bend of the lower edge, as one even bow: glass mirrors every wobble of a traced line.
    q = np.stack([low[:, 0] ** 0, low[:, 0] ** 2, low[:, 0] ** 4], 1); even_ = q @ np.linalg.lstsq(q, low[:, 1:], rcond=None)[0]
    for y in np.linspace(1.25, 1.55, 7): f.add(np.c_[low[:, 0] * np.interp(y, e[:, 1], e[:, 0]) / low[-1, 0], even_[:, 0] + (y - even_[-1, 0]), even_[:, 1] + run(y)], .3)
    return f.run("hatch", s, stiff=(.1, .1), centre=("u0",))
def load(only=None):
    """The surfaces as they were fitted last time."""
    z = np.load(WORK / "shape.npz"); out = {}
    for k, make in dict(hull=hull, bonnet=bonnet, roof=roof, screen=screen, hatch=hatch).items():
        if only and k not in only: continue
        s = make(False); s.h = z[k + "_h"]; s.grid()
        if k == "hull": s.F0 = Flat(s); s = press(s)
        out[k] = s
    return out
if __name__ == "__main__":
    S = dict(hull=hull(), bonnet=bonnet(), roof=roof(), screen=screen(), hatch=hatch())
    np.savez(WORK / "shape.npz", **{f"{k}_h": s.h for k, s in S.items()})
    r = S["roof"]; print("roof's highest place", r.P[r.P[:, 1].argmax()].round(3)); h = S["hull"]; print("widest", h.P[np.abs(h.P[:, 2]) < 1.9][:, 0].max().round(4), "ends", h.P[:, 2].min().round(3), h.P[:, 2].max().round(3))
