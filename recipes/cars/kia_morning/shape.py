"""The large surfaces of the right half, each a vehicles.relief.Relief drawn onto the measured lines and outlines: hull (all round, with nose, window frames and tailgate), bonnet, windscreen, roof with its spoiler.
`python shape.py` keeps them in WORK/shape.npz."""
import json, os, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools"), str(HERE / "measure")]
from marks import cameras
from vehicles import panels, skim
from vehicles.crease import Creased
from vehicles.outside import Skin
from vehicles.panels import Flat
from vehicles.relief import Relief
from vehicles.sheet import resample
WORK = Path(os.environ.get("WORK", ".")); A = np.array; AXLE = 2.400 / 2
measured = lambda n: json.loads((HERE / "measured" / (n + ".json")).read_text())
L = {k: A(r["at"]) for k, r in measured("lines").items()}; _X = measured("points"); M = {**{k[:-2]: A(p) * [-1, 1, 1] for k, p in _X.items() if k.endswith("_l")}, **{k[:-2]: A(p) for k, p in _X.items() if k.endswith("_r")}}; K = cameras(); T = measured("traces")
def put(name, n=60, lo=0., hi=1., move=(0, 0, 0)): p = resample(L[name], 240); return p[np.linspace(lo * 239, hi * 239, n).astype(int)] + A(move)
def ring(p, a, b):
    """By its true length at the ends too. Where it ran slower, at nose and tail, the grid was closer and gave way sooner: a soft ridge down the middle of the car."""
    p = A(p, float); d = np.linalg.norm(np.diff(p, axis=0), axis=1); whole = d.sum(); way = lambda q: A(q, float) / np.linalg.norm(q) * whole; return CubicSpline(np.r_[0, np.cumsum(d)] / whole, p, bc_type=((1, way(a)), (1, way(b))))
LOW = ring([(0, -1.855), (.24, -1.845), (.45, -1.80), (.62, -1.69), (.73, -1.55), (.785, -1.40), (.80, -1.2), (.79, -.6), (.79, 0), (.79, .6), (.805, 1.2), (.785, 1.42), (.71, 1.56), (.58, 1.625), (.30, 1.67), (0, 1.685)], (2, 0), (-2, 0))
HIGH = ring([(0, -1.36), (.2, -1.32), (.38, -1.16), (.46, -.85), (.51, -.5), (.535, 0), (.535, .6), (.52, .95), (.48, 1.14), (.37, 1.25), (.20, 1.30), (0, 1.315)], (2, 0), (-2, 0))
LONG, FORCE, STIFF = 4.8, 12., (.12, .006)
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
    """The one line pressed into the hull that a photograph shows clearly: the lower edge of the hollow low in the doors. Where it runs is read there, how high it stands is judged by eye."""
    far = np.linspace(0, 1, 60); ease = lambda *k: np.interp(far, *k); smooth = lambda p, w: resample(np.c_[panels.smooth(p, w), np.zeros(len(panels.smooth(p, w)))], 60)[:, :2]; S = Skin(s)
    return Creased(s, [dict(line=smooth(S.lay(K["k6"], A([(300, 995), (450, 975), (650, 951), (800, 932), (900, 917), (985, 895), (1040, 860), (1080, 810)]) / 1.55 + [860, 320]), .05), high=ease([0, .2, .8, 1], [0, .009, .009, 0]), wide=(.10, .05), sharp=.014)])
def hull(fit=True):
    s = Relief(round_, np.linspace(0, LONG, 220), np.linspace(.17, 1.47, 132), (0, .8, 0)); s.quiet, s.square = (.40, .12), 2e4; f = Fit()
    if not fit: return s
    for n in ("dA", "dB", "dC", "qs", "fs", "pillar", "glass_side"): f.add(put(n), 2)
    for n in ("arch_f", "arch_r", "gr_u", "gr_l", "low_f", "low_r", "sill_hi", "slim_u", "slim_l"): f.add(put(n, 70), 1.2)
    f.add(put("sill_lo", 40), .4); f.add(put("belt", 90), 2); f.add(put("dlo_top", 100), 1.5); f.add(put("lamp_fl", 70), 2); f.add(put("lamp_fu", 60), 1.5); f.add(put("lamp_ri", 60), 2); f.add(put("lamp_ro", 30, 0, .36), 2); f.add(put("gate_lo", 80), 2); f.add(put("glass_lo", 60), 6); f.add(put("bon_front", 40), 6); f.add(put("bon_side", 40), 8); f.add(put("ws_side", 40), 3); f.add(put("glass_up", 40), 4);
    f.web(L["bon_front"], L["slim_u"], np.linspace(.004, .38, 7), 2, -.004); f.web(L["slim_u"], L["slim_l"], np.linspace(.004, .36, 7), 2, 0); f.web(L["slim_l"], L["gr_u"], np.linspace(.004, .36, 7), 2, -.004); f.web(L["gr_u"], L["gr_l"], np.linspace(.004, .48, 9), 6, -.012)
    f.web(L["glass_up"], L["glass_lo"], np.linspace(.004, .53, 9), 5, .012); f.web(L["glass_lo"], L["gate_lo"], np.linspace(.004, .50, 8), 5, .020)
    f.add([(x, y, z - .10 * x * x) for y, z in ((.60, 1.688), (.55, 1.690), (.50, 1.688), (.44, 1.685)) for x in (0, .2, .38)], .7); f.add(M["ro"], .7); f.add(M["ri"], .7)
    low, up = L["belt"][np.argsort(L["belt"][:, 2])], L["dlo_top"][L["dlo_top"][:, 2].argsort()]      # the side windows are nearly flat: 9 mm of bow
    for z in np.linspace(-.78, 1.08, 26):
        a, b = (A([np.interp(z, q[:, 2], q[:, k]) for k in range(3)]) for q in (low, up))
        for t in (.2, .4, .6, .8): f.add(a * (1 - t) + b * t + [.036 * t * (1 - t), 0, 0], 1)
    for y in np.linspace(1.08, 1.28, 9):      # the rear pillar and the bumper's corner: how far they stand out is read off the outline from in front (k6)
        q, d = L["glass_side"], L["dlo_top"][160:]; a, b = A([np.interp(y, q[::-1, 1], q[::-1, k]) for k in range(3)]), A([np.interp(y, d[::-1, 1], d[::-1, k]) for k in range(3)])
        for t, o in ((.14, .036), (.32, .038), (.55, .028), (.80, .012)): f.add(a * (1 - t) + b * t + [o, 0, 0], 1.5)
    f.add([(.752, .85, 1.47), (.744, .92, 1.47), (.738, .99, 1.46)], 2)      # the tail lamp's widest place, off its outline from behind (k14)
    f.add([(.772, .64, 1.560), (.782, .57, 1.582), (.786, .50, 1.590), (.792, .44, 1.582)], 2)
    on = lambda p: np.stack(s.drop(p)[:2], 1)
    # The ends may bend some seven times as easily as a side, no more, or they go through every line and mirror each millimetre that those are off. The doors are ten times stiffer yet: their gaps,
    # handles and mouldings disagree by some millimetres, and in the photographs their paint mirrors in even bands.
    def soft(u, y): z = LOW(np.clip(u.ravel() / LONG, 0, 1))[:, 1].reshape(u.shape); return (.15 + .85 * np.clip((np.where(z > 0, 1.36, 1.45) - np.abs(z)) / .25, 0, 1)) * np.where(y > 1.05, .3, 1) * np.where((y > .78) & (z < -1.0), .3, 1) * (1 + 9 * np.clip((1.25 - np.abs(z)) / .35, 0, 1) * np.clip((1.02 - y) / .12, 0, 1))
    edge = outline("over_tail", (0, .6, 1.2), lambda q: (q[:, 2] > 1.35) & (q[:, 1] < .90), near=("k6", "k14s")) + outline("over_lamp", (0, .9, 1.4), lambda q: (q[:, 2] > 1.2) & (q[:, 1] > .75) & (q[:, 1] < 1.12), near=("k14s",)) + [dict(q, weight=2.) for q in outline("over_corner", (0, .8, 1.0), lambda q: (q[:, 2] > 1.25) & (q[:, 1] > .60) & (q[:, 1] < 1.12), near=("k6", "k3"))] + outline("over_low", (0, .5, -1.2), lambda q: (q[:, 2] < -1.35) & (q[:, 1] < .76)) + outline("over_glass", (0, 1.1, 1.0), lambda q: (q[:, 2] > 1.1) & (q[:, 1] > .95), near=("k6",))
    how = dict(outlines=edge, hold=22, reach=.08, folds=[(on(put("belt")), .15, .014), (on(put("gate_lo", 80)), .10, .030), (on(put("glass_lo", 60)), .2, .015)], centre=("u0", "u1"), stiff=STIFF, soft=soft)
    f.run("hull", s, FORCE, **how); s.F0 = Flat(s); c = press(s); P = np.concatenate(f.P); u, v = s.drop(P)[:2]; f.P = [P - s.frame(u, v)[2] * c.rise(s.F0.to(u, v))[:, None]]; f.W = [np.concatenate(f.W)]      # what was measured has the folds in it, the sheet under them has not
    return f.run("hull without its folds", s, FORCE, **how)
def flat(a, b, y, wide, n=(150, 60), away=(0, 0, 0)):
    """Heights over a level field: u along the car from a to b, v across."""
    r = Relief(lambda u, v: (np.c_[v, np.full(len(u), y), u], np.tile([0., 1, 0], (len(u), 1))), np.linspace(a, b, n[0]), np.linspace(0, wide, n[1]), away); r.square = 2e3; return r
def bonnet(fit=True):
    s = flat(-1.80, -1.06, .9, .72, (96, 74)); f = Fit()
    if not fit: return s
    f.add(put("bon_side", 40), 5); f.add(put("bon_front", 60), 6); f.add(put("lamp_fu", 70, .02, .75), 4); f.add(put("cowl", 60), 2)
    return f.run("bonnet", s, outlines=outline("over_nose", (0, .5, -1.0), lambda q: (q[:, 2] > -1.70) & (q[:, 2] < -1.12) & (q[:, 0] < .62)), hold=6, stiff=(2e-2, 2e-2), centre=("v0",))
def roof(fit=True):
    s = flat(-.46, 1.62, 1.5, .66, (156, 64)); f = Fit()
    if not fit: return s
    f.add(put("ws_top", 50), 2); f.add(put("lip", 60), 1.5); f.add(DITCH[::4], 1.5)
    return f.run("roof", s, outlines=outline("over", (0, 1.0, .5), lambda q: (q[:, 2] > -.30) & (q[:, 2] < 1.25) & (q[:, 0] < .52), near=("k6", "k8s")), hold=3, stiff=(2e-2, 2e-2), centre=("v0",))
def screen(fit=True):
    d = A([0, .40, .87]); d /= np.linalg.norm(d); o = A([0, .985, -1.24]); n = A([0, d[2], -d[1]])
    s = Relief(lambda u, v: (np.c_[v, o[1] + d[1] * u, o[2] + d[2] * u], np.tile(n, (len(u), 1))), np.linspace(-.06, 1.05, 76), np.linspace(0, .72, 62), (0, .8, 0)); s.square = 2e3; f = Fit()
    if not fit: return s
    f.add(put("ws_side"), 2); f.add(put("ws_top", 50), 2); f.add(put("cowl", 50), 1.5)
    return f.run("screen", s, stiff=(5e-2, 2e-2), centre=("v0",))
_z = np.linspace(0, 1, 160); _a, _b = L["ws_top"][0], L["lip"][0]      # the gap between roof and side: its ends are measured, between them it follows the window's upper edge 5 cm further in
DITCH = np.c_[np.interp(_z, [0, .12, .35, .7, .9, 1], [_a[0], .505, .488, .490, .515, _b[0] - .012]), np.interp(_z, [0, .12, .35, .7, .9, 1], [_a[1] + .003, 1.435, 1.465, 1.452, 1.405, _b[1] + .010]), _a[2] + (_b[2] - .03 - _a[2]) * _z]
DITCH = np.c_[[np.convolve(np.pad(DITCH[:, k], 16, mode="reflect", reflect_type="odd"), np.ones(33) / 33, "valid") for k in range(3)]].T
def load(only=None):
    """The surfaces as they were fitted last time."""
    z = np.load(WORK / "shape.npz"); out = {}
    for k, make in dict(hull=hull, bonnet=bonnet, roof=roof, screen=screen).items():
        if only and k not in only: continue
        s = make(False); s.h = z[k + "_h"]; s.grid()
        if k == "hull": s.F0 = Flat(s); s = press(s)
        out[k] = s
    return out
if __name__ == "__main__":
    S = dict(bonnet=bonnet(), roof=roof(), screen=screen(), hull=hull())
    np.savez(WORK / "shape.npz", **{f"{k}_h": s.h for k, s in S.items()})
    r = S["roof"]; print("roof's highest place", r.P[r.P[:, 1].argmax()].round(3)); h = S["hull"]; print("widest", h.P[np.abs(h.P[:, 2]) < 1.5][:, 0].max().round(4), "ends", h.P[:, 2].min().round(3), h.P[:, 2].max().round(3))
