"""The large surfaces of the right half, each a vehicles.relief.Relief drawn onto the measured lines and outlines: hull (all round, with nose, window frames and tailgate), bonnet, windscreen, roof with its spoiler.
`python shape.py` keeps them in WORK/shape.npz."""
import json, os, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools"), str(HERE / "measure")]
from vehicles import panels, skim, survey
from vehicles.crease import Creased
from vehicles.outside import Skin
from vehicles.panels import Flat
from vehicles.relief import Relief
from vehicles.sheet import resample
WORK = Path(os.environ.get("WORK", ".")); A = np.array; AXLE = 2.425 / 2
measured = lambda n: json.loads((HERE / "measured" / (n + ".json")).read_text())
L = {k: A(r["at"]) for k, r in measured("lines").items()}; _X = measured("points"); M = {**{k[:-2]: A(p) * [-1, 1, 1] for k, p in _X.items() if k.endswith("_l")}, **{k[:-2]: A(p) for k, p in _X.items() if k.endswith("_r")}}; K = survey.load(HERE / "measured/cameras.json"); T = measured("traces")
_c = L["cowl"][L["cowl"][:, 0] > .16]; _x = np.linspace(_c[-1][0], 0, 30); L["cowl"] = np.vstack([_c, np.c_[_x, np.full(30, _c[-1][1]), _c[-1][2] - .16 * (_c[-1][0] ** 2 - _x ** 2)][1:]])      # wipers hide its middle
def put(name, n=60, lo=0., hi=1., move=(0, 0, 0)): p = resample(L[name], 240); return p[np.linspace(lo * 239, hi * 239, n).astype(int)] + A(move)
def ring(p, a, b):
    """By its true length at the ends too. Where it ran slower, at nose and tail, the grid was closer and gave way sooner: a soft ridge down the middle of the car."""
    p = A(p, float); d = np.linalg.norm(np.diff(p, axis=0), axis=1); whole = d.sum(); way = lambda q: A(q, float) / np.linalg.norm(q) * whole; return CubicSpline(np.r_[0, np.cumsum(d)] / whole, p, bc_type=((1, way(a)), (1, way(b))))
LOW = ring([(0, -1.875), (.24, -1.862), (.45, -1.81), (.62, -1.71), (.74, -1.56), (.80, -1.40), (.818, -1.2), (.82, -.6), (.82, 0), (.82, .6), (.825, 1.2), (.80, 1.45), (.72, 1.63), (.58, 1.73), (.30, 1.80), (0, 1.82)], (2, 0), (-2, 0))
HIGH = ring([(0, -1.36), (.2, -1.32), (.38, -1.16), (.47, -.85), (.52, -.5), (.545, 0), (.545, .6), (.53, 1.0), (.49, 1.20), (.38, 1.31), (.20, 1.36), (0, 1.375)], (2, 0), (-2, 0))
LONG, FORCE, STIFF = 5.0, 12., (.12, .006)
def round_(u, y):
    """The base of the hull: a ring that draws in above the shoulder, and the way out from it, level."""
    k = np.clip((np.asarray(y) - .90) / .54, 0, 1.2)[:, None]; k = np.where(k < .15, k * k / .3, k - .075); u = np.clip(u / LONG, 0, 1); p = LOW(u) * (1 - k) + HIGH(u) * k; t = LOW(u, 1) * (1 - k) + HIGH(u, 1) * k; t /= np.linalg.norm(t, axis=1)[:, None]
    return np.c_[p[:, 0], y, p[:, 1]], np.c_[t[:, 1], 0 * u, -t[:, 0]]
class Fit:
    def __init__(s): s.P, s.W = [], []
    def add(s, p, w=1.): p = np.atleast_2d(A(p, float)); p = p[p[:, 0] > -.004]; s.P.append(p); s.W.append(np.full(len(p), float(w)))
    def web(s, a, b, xs, n, out, w=1.):
        """Between two lines that cross nose or tail the skin runs nearly straight, `out` metres bowed. Each line is taken as one even bow about the car's middle:
        its own wobble of some millimetres belongs to whoever traced it, and helpers that repeat it five times over press it into the paint."""
        def bow(q):
            q = q[(np.abs(q[:, 0]) < max(xs) + .03)]; f = lambda x: np.stack([np.ones_like(x), x ** 2, x ** 4], 1); c = np.linalg.lstsq(f(q[:, 0]), q[:, 1:], rcond=None)[0]; return lambda x: A([x, *(f(A([x]))[0] @ c)])
        a, b, at = bow(a), bow(b), lambda q, x: q(x)
        for x in xs:
            for t in np.linspace(0, 1, n + 2)[1:-1]: s.add(at(a, x) * (1 - t) + at(b, x) * t + [0, 0, out * 4 * t * (1 - t)], w)
    def run(s, name, r, force=4., **k):
        P, W = np.concatenate(s.P), np.concatenate(s.W); miss = r.fit(P, W * force, **k); q = np.percentile(miss * 1000, [50, 80, 95, 100]).round(1)
        print(f"{name}: points {q} mm, left out {r.left_out}, outlines", [round(float(np.nanmean(np.abs(m)) * 1000), 1) for m in getattr(r, "miss", [])], "worst", [(P[i].round(2).tolist(), round(miss[i] * 1000)) for i in np.argsort(-miss)[:160:20]], flush=True); return r
def outline(name, within, where=None, views=None, near=()):
    """An outline over the car lies on the side that is turned away from the camera, or on the near one for views in `near`. What is the left is mirrored."""
    out = []
    for v, p in T[name].items():
        if views and v not in views: continue
        q = skim.planes(K[v], A(p)[3:-3], K[v].project([within])[0][0], 40, where); m = A([-1. if (K[v].place[0] > 0) != (v in near) else 1., 1, 1]); out.append({**q, **{k: q[k] * m for k in ("at", "off", "ray", "along")}})
    return out
def press(s):
    """The lines pressed into the hull: the crease through the door handles, whose place is measured, and the ridge that rises over the hollow low in the doors, read in one photograph. How high they stand is judged by eye."""
    far = np.linspace(0, 1, 60); ease = lambda *k: np.interp(far, *k); smooth = lambda p, w: resample(np.c_[panels.smooth(p, w), np.zeros(len(panels.smooth(p, w)))], 60)[:, :2]; S = Skin(s)
    low = A([(400, 1150), (520, 1095), (700, 1040), (850, 1000), (960, 980), (1060, 955), (1150, 948), (1250, 955), (1330, 985)]) / 1.8 + [860, 60]
    return Creased(s, [dict(line=smooth(S.on(L["crease"], .0), .05), high=ease([0, .06, .94, 1], [0, .007, .007, 0]), wide=(.05, .14), sharp=.005),
        dict(line=smooth(S.lay(K["s0"], low), .06), high=ease([0, .25, .85, 1], [0, .012, .012, 0]), wide=(.10, .10), sharp=.022),
        dict(line=np.vstack([smooth(S.lay(K["w0"], A([(300, 1200), (330, 1216), (400, 1232), (520, 1243), (700, 1255), (850, 1256), (980, 1235), (1100, 1200), (1300, 1140), (1425, 1101)]) / 1.6 + [720, 540]), .05), [(-.01, S.lay(K["w0"], A([(1425, 1101)]) / 1.6 + [720, 540])[0][1])]]), high=np.interp(np.linspace(0, 1, 61), [0, .08, .55, .8, 1], [0, .012, .012, .007, .007]), wide=(.045, .045), sharp=.006)])
def hull(fit=True):
    s = Relief(round_, np.linspace(0, LONG, 220), np.linspace(.17, 1.47, 132), (0, .8, 0)); s.quiet, s.square = (.40, .12), 2e4; f = Fit()
    if not fit: return s
    for n in ("dA", "dB", "dC", "qs", "fs", "gate", "pillar"): f.add(put(n), 2)
    for n in ("arch_f", "arch_r", "gr_u", "gr_l", "low_f", "low_r", "sill_hi"): f.add(put(n, 70), 1.5)
    f.add(put("sill_lo", 40), .4); f.add(put("belt", 90), 2); f.add(put("dlo_top", 100), 1.5); f.add(put("lamp_fl", 70), 2); f.add(put("lamp_fu", 60), 1.5); f.add(put("lamp_r", 100), 2); f.add(put("gate_lo", 80), 2); f.add(put("glass_lo", 60), 6); f.add(put("bon_front", 40), 6); f.add(put("bon_side", 40), 8); f.add(put("ws_side", 40), 3); f.add(put("groove", 60, 0, .97), 6); f.add(put("glass_up", 40), 4)
    f.add(put("crease", 60), 1)
    # nose: the strip under the bonnet's edge, and the grille's opening
    nose = np.vstack([M["li"], (.30, .708, -1.800), (.18, .708, -1.812), (0, .708, -1.816)]); f.web(L["bon_front"], nose, np.linspace(.004, .38, 7), 2, -.004); f.web(L["gr_u"], nose, np.linspace(.004, .36, 7), 2, -.006); f.add(nose, 1); f.web(L["gr_u"], L["gr_l"], np.linspace(.004, .45, 9), 5, -.012)
    f.web(L["glass_up"], L["glass_lo"], np.linspace(.004, .56, 9), 5, .012); f.web(L["glass_lo"], L["gate_lo"], np.linspace(.004, .45, 8), 4, .022)
    for k in ("ro", "ri"): f.add(M[k], .7)
    low, up = L["belt"][np.argsort(L["belt"][:, 2])], L["dlo_top"][L["dlo_top"][:, 2].argsort()]      # the side windows are nearly flat: 9 mm of bow
    for z in np.linspace(-.80, 1.10, 26):
        a, b = (A([np.interp(z, q[:, 2], q[:, k]) for k in range(3)]) for q in (low, up))
        for t in (.2, .4, .6, .8): f.add(a * (1 - t) + b * t + [.036 * t * (1 - t), 0, 0], 1)
    on = lambda p: np.stack(s.drop(p)[:2], 1)
    # The ends may bend some seven times as easily as a side, no more, or they go through every line and mirror each millimetre that those are off. The doors are ten times stiffer yet: their gaps,
    # handles and mouldings disagree by some millimetres, and in the photographs their paint mirrors in even bands.
    def soft(u, y): z = LOW(np.clip(u.ravel() / LONG, 0, 1))[:, 1].reshape(u.shape); return (.15 + .85 * np.clip((np.where(z > 0, 1.40, 1.45) - np.abs(z)) / .25, 0, 1)) * np.where(y > 1.05, .3, 1) * np.where((y > .78) & (z < -1.0), .3, 1) * (1 + 9 * np.clip((1.25 - np.abs(z)) / .35, 0, 1) * np.clip((1.02 - y) / .12, 0, 1))
    edge = outline("over_tail", (0, .6, 1.2), lambda q: (q[:, 2] > 1.40) & (q[:, 1] < .80), near=("o6",)) + outline("over_front", (0, .5, -1.2), lambda q: (q[:, 2] < -1.35) & (q[:, 1] < .72)) + outline("over_nose", (0, .5, -1.0), lambda q: (q[:, 2] < -1.35) & (q[:, 1] < .80), views=("o6",), near=("o6",)) + outline("over_glass", (0, 1.1, 1.0), lambda q: (q[:, 2] > 1.2) & (q[:, 1] > 1.0), near=("o6",))
    how = dict(outlines=edge, hold=12, reach=.08, folds=[(on(put("belt")), .15, .014), (on(put("gate_lo", 80)), .30, .030), (on(put("glass_lo", 60)), .2, .015)], centre=("u0", "u1"), stiff=STIFF, soft=soft)
    f.run("hull", s, FORCE, **how); s.F0 = Flat(s); c = press(s); P = np.concatenate(f.P); u, v = s.drop(P)[:2]; f.P = [P - s.frame(u, v)[2] * c.rise(s.F0.to(u, v))[:, None]]; f.W = [np.concatenate(f.W)]      # what was measured has the folds in it, the sheet under them has not
    return f.run("hull without its folds", s, FORCE, **how)
def bumper(fit=True):
    """The rear bumper as one skin of its own on the hull's base, held by few lines: its upper edge along tailgate and lamp, the seam, the arch, its lower edge, and the outline for its widest line. What lies in it, the plate's recess and the reflectors, is laid on in body.py."""
    p = resample(np.c_[LOW(np.linspace(.70, 1, 400)), np.zeros(400)], 60)[:, :2]; t = np.linspace(0, np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), 60); way = CubicSpline(t, p, bc_type=((2, (0, 0)), (1, (-1, 0))))      # by its true length, or the middle would come out as a ridge
    def base(u, y): u = np.clip(u, 0, t[-1]); q, d = way(u), way(u, 1); d = d / np.linalg.norm(d, axis=1)[:, None]; return np.c_[q[:, 0], y, q[:, 1]], np.c_[d[:, 1], 0 * u, -d[:, 0]]
    s = Relief(base, np.linspace(0, t[-1], 120), np.linspace(.17, 1.02, 92), (0, .6, 0)); s.square = 2e4; f = Fit()
    if not fit: return s
    f.add(put("gate_lo", 60), 2); f.add(put("qs", 30), 3); f.add(put("low_r", 60), 1.2); lamp, arch = L["lamp_r"], L["arch_r"]; f.add(lamp[(lamp[:, 1] < .87) & (lamp[:, 2] > 1.50)][::3], 1.5); f.add(arch[(arch[:, 2] > 1.40)][::3], 2)
    f.add([(x, y, z) for x, z in ((0, 1.866), (.13, 1.856), (.27, 1.834), (.40, 1.800), (.52, 1.760), (.62, 1.710)) for y, z in ((.575, z), (.41, z - .022))], 1.5)      # its widest line, to the published length, and the lip below the plate
    return f.run("bumper", s, FORCE, outlines=outline("over_tail", (0, .6, 1.2), lambda q: (q[:, 2] > 1.40) & (q[:, 1] < .80), near=("o6",)), hold=4, reach=.08, centre=("u1",), stiff=(.12, .012))
def flat(a, b, y, wide, n=(150, 60), away=(0, 0, 0)):
    """Heights over a level field: u along the car from a to b, v across."""
    r = Relief(lambda u, v: (np.c_[v, np.full(len(u), y), u], np.tile([0., 1, 0], (len(u), 1))), np.linspace(a, b, n[0]), np.linspace(0, wide, n[1]), away); r.square = 2e3; return r
def bonnet(fit=True):
    s = flat(-1.80, -1.00, .9, .78, (100, 80)); f = Fit()
    if not fit: return s
    f.add(put("bon_side", 40, 0, .60), 9); f.add(put("bon_front", 60), 6); f.add(put("lamp_fu", 70, .08, .93), 2); f.add(put("pillar", 30, .15), 2); f.add(put("cowl", 60), 2);      # the ridge from the pillar to the lamp is known in place, not in height: two photographs show it by its shine alone
    return f.run("bonnet", s, folds=[(np.stack(s.drop(put("ridge", 60))[:2], 1), ([.8, .35, .35, .8]), .016)], outlines=outline("over_nose", (0, .5, -1.0), lambda q: (q[:, 2] > -1.72) & (q[:, 2] < -1.05) & (q[:, 0] < .70), views=("w0",)), hold=10, stiff=(9e-2, 9e-2), centre=("v0",))
def roof(fit=True):
    s = flat(-.52, 1.62, 1.5, .66, (160, 64)); f = Fit()
    if not fit: return s
    f.add(put("ws_top", 50), 2); f.add(put("lip", 60), 1); f.add(put("gate", 60, 0, .28), 6); f.add(put("groove", 60), 2); m = L["lip"][-1]; f.add([(x, 1.484 - (1.484 - m[1]) * t ** 1.6 - .11 * x * x, 1.0 + (m[2] - 1.0) * t) for t in (.15, .35, .55, .75, .9) for x in (0, .12, .25)], 1.5)      # behind the aerial no outline shows the roof: an even fall to the spoiler's edge
    return f.run("roof", s, outlines=outline("over", (0, 1.0, .5), lambda q: (q[:, 2] > -.35) & (q[:, 2] < .98) & (q[:, 0] < .52), near=("s0", "s1", "o6")), hold=3, stiff=(2e-2, 2e-2), centre=("v0",), soft=lambda z, x: 1 - .92 * np.clip((z - 1.10) / .10, 0, 1) * np.clip((x - .42) / .08, 0, 1))      # the spoiler's ends bend down to the tailgate's seam
def screen(fit=True):
    d = A([0, .40, .82]); d /= np.linalg.norm(d); o = A([0, 1.00, -1.20]); n = A([0, d[2], -d[1]])
    s = Relief(lambda u, v: (np.c_[v, o[1] + d[1] * u, o[2] + d[2] * u], np.tile(n, (len(u), 1))), np.linspace(-.08, .98, 74), np.linspace(0, .74, 64), (0, .8, 0)); s.square = 2e3; f = Fit()
    if not fit: return s
    f.add(put("ws_side"), 2); f.add(put("ws_top", 50), 2); f.add(put("cowl", 50), 1.5)
    return f.run("screen", s, stiff=(5e-2, 2e-2), centre=("v0",))
def load(only=None):
    """The surfaces as they were fitted last time."""
    z = np.load(WORK / "shape.npz"); out = {}
    for k, make in dict(hull=hull, bumper=bumper, bonnet=bonnet, roof=roof, screen=screen).items():
        if only and k not in only: continue
        s = make(False); s.h = z[k + "_h"]; s.grid()
        if k == "hull": s.F0 = Flat(s); s = press(s)
        out[k] = s
    return out
if __name__ == "__main__":
    S = dict(bonnet=bonnet(), roof=roof(), screen=screen(), hull=hull(), bumper=bumper())
    np.savez(WORK / "shape.npz", **{f"{k}_h": s.h for k, s in S.items()})
    r = S["roof"]; print("roof's highest place", r.P[r.P[:, 1].argmax()].round(3)); h = S["hull"]; print("widest", h.P[np.abs(h.P[:, 2]) < 1.5][:, 0].max().round(4), "ends", h.P[:, 2].min().round(3), h.P[:, 2].max().round(3))
