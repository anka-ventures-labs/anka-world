"""The large surfaces of the right half, each a vehicles.relief.Relief drawn onto the measured lines and outlines: hull (all round from the bumper's lip to the roof's gap, with pillars
and window frames), bonnet, windscreen, roof, rear window. `python shape.py` keeps them in WORK/shape.npz."""
import json, os, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d as calm
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools"), str(HERE / "measure")]
from vehicles import panels, skim, survey
from vehicles.crease import Creased
from vehicles.outside import Skin
from vehicles.panels import Flat
from vehicles.relief import Relief
from vehicles.sheet import resample
WORK = Path(os.environ.get("WORK", ".")); A = np.array
measured = lambda n: json.loads((HERE / "measured" / (n + ".json")).read_text())
L = {k: A(r["at"]) for k, r in measured("lines").items()}; M_ = {k: A(p) for k, p in measured("points").items()}; M = {k[:-2]: A(p) for k, p in measured("points").items() if k.endswith("_r")}; K = survey.load(HERE / "measured/cameras.json"); T = measured("traces")
def put(name, n=60, lo=0., hi=1., move=(0, 0, 0)): p = resample(L[name], 240); return p[np.linspace(lo * 239, hi * 239, n).astype(int)] + A(move)
def ring(p, a, b): p = A(p, float); s = np.linalg.norm(np.diff(p, axis=0), axis=1); return CubicSpline(np.r_[0, np.cumsum(s)] / s.sum(), p, bc_type=((1, a), (1, b)))
# from the middle of the nose round the corner, along the side and round to the middle of the tail, below the windows and at the roof
LOW = ring([(0, -2.325), (.25, -2.318), (.45, -2.272), (.62, -2.158), (.76, -2.005), (.86, -1.80), (.905, -1.50), (.902, -1.0), (.888, -.3), (.888, .4), (.905, 1.0), (.905, 1.48), (.872, 1.80), (.775, 2.01), (.62, 2.14), (.35, 2.225), (0, 2.258)], (3, 0), (-3, 0))
HIGH = ring([(0, -1.90), (.20, -1.85), (.36, -1.70), (.48, -1.38), (.545, -.9), (.580, -.3), (.603, .4), (.612, 1.0), (.600, 1.45), (.545, 1.68), (.40, 1.81), (.20, 1.86), (0, 1.87)], (3, 0), (-3, 0))
LONG, FORCE, STIFF = 6.0, 12., (.55, .013)
def round_(u, y):
    """The base of the hull: a ring that draws in above the shoulder, and the way out from it, level."""
    k = np.clip((np.asarray(y) - 1.08) / .54, 0, 1.2)[:, None]; k = np.where(k < .15, k * k / .3, k - .075); u = np.clip(u / LONG, 0, 1); p = LOW(u) * (1 - k) + HIGH(u) * k; t = LOW(u, 1) * (1 - k) + HIGH(u, 1) * k; t /= np.linalg.norm(t, axis=1)[:, None]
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
smooth = lambda p, w: resample(np.c_[panels.smooth(p, w), np.zeros(len(panels.smooth(p, w)))], 60)[:, :2]
far = np.linspace(0, 1, 60); ease = lambda *k: np.interp(far, *k)
def press(s):
    """A brow over each wheel; the rest of this car's side is one calm swell. How high it stands is judged by eye."""
    on = lambda p: s.F0.to(*s.foot(p)[:2]); die = ease([0, .2, .8, 1], [0, 1, 1, 0])
    def brow(n, z0):
        p = put(n, 60, .10, .90) - [0, .355, z0]; return p + p * [0, 1, 1] / np.linalg.norm(p[:, 1:], axis=1)[:, None] * .055 + [0, .355, z0]
    return Creased(s, [dict(line=smooth(on(brow("arch_f", -1.35)), .05), high=.0040 * die, wide=(.10, .055), sharp=.008), dict(line=smooth(on(brow("arch_r", 1.35)), .05), high=.0040 * die, wide=(.10, .055), sharp=.008)])
def hull(fit=True):
    s = Relief(round_, np.linspace(0, LONG, 240), np.linspace(.24, 1.67, 140), (0, .85, 0)); s.quiet = (.50, .12); s.square = 2e4; f = Fit()
    if not fit: return s
    for n in ("dA", "dB", "dC", "qs", "fs", "gate_lo", "tl_top", "tl_low", "hl_low", "lid", "clad_f", "clad_r", "gate_c"): f.add(put(n), 2)
    for n in ("arch_f", "arch_r", "vee"): f.add(put(n, 80), 2)
    f.add(put("belt", 90), 2); f.add(put("dlo_top", 100), 1.5); f.add(put("ditch", 60), 1.5); f.add(put("ws_side"), 1.5); f.add(put("gate_a"), 1); f.add(put("gate_b"), 2); f.add(put("bonnet", 90, .0, .56), 5); f.add(put("sill_hi", 40, 0, 1) * [0, 1, 1] + [.886, 0, 0], 1); f.add(put("brow", 30), 1.5)
    f.add([(.515, .795, -2.240), (.744, .784, -2.014), (.76, .30, -1.99), (.55, .28, -2.15), (.25, .27, -2.24), (0, .27, -2.25), (.86, .30, -1.80), (.86, .30, 1.85), (.70, .30, 2.04), (.35, .30, 2.17), (0, .30, 2.20), (.87, .30, 0), (.87, .30, -.7), (.87, .30, .7)], 1)
    for k in ("fh_f", "fh_r", "rh_f", "rh_r"): f.add(M[k] - [.020, 0, 0], .5)
    for x in np.linspace(.002, .46, 8):                              # the grille's field, and the bumper under it
        for y in (.60, .68, .76): f.add((x, y, -2.330 + .10 * x * x), .7)
        for y in (.46, .38): f.add((x, y, -2.305 + .30 * x * x), .6)
    def web(a, b, n, out, w=1., x1=.44):
        """Between lines that cross the tail the paint runs nearly straight."""
        a, b = ((lambda q: q[np.argsort(q[:, 0])])(L[k][L[k][:, 0] > -.01]) for k in (a, b)); at = lambda q, x: A([np.interp(x, q[:, 0], q[:, k]) for k in range(3)])
        for x in np.linspace(.002, x1, 10):
            for t in np.linspace(0, 1, n + 2)[1:-1]: f.add(at(a, x) * (1 - t) + at(b, x) * t + [0, 0, out * 4 * t * (1 - t)], w)
    web("lid", "gate_lo", 5, .004); web("gate_lo", "clad_r", 2, .004); web("rg_low", "lid", 2, .004)
    low_, up_ = L["belt"][:200][np.argsort(L["belt"][:200, 2])], L["dlo_top"][np.argsort(L["dlo_top"][:, 2])]      # the side windows are nearly flat: 9 mm of bow
    for z in np.linspace(-.50, 1.15, 26):
        a, b = (A([np.interp(z, q[:, 2], q[:, k]) for k in range(3)]) for q in (low_, up_))
        for t in (.2, .4, .6, .8): f.add(a * (1 - t) + b * t + [.036 * t * (1 - t), 0, 0], 1)
    on = lambda p: np.stack(s.drop(p)[:2], 1)
    def soft(u, y): z = LOW(np.clip(u.ravel() / LONG, 0, 1))[:, 1].reshape(u.shape); return (.15 + .85 * np.clip((np.where(z > 0, 1.90, 1.78) - np.abs(z)) / .30, 0, 1)) * np.where(y > 1.25, .3, 1) * np.where((y > .93) & (z < -.70), .06, 1)
    folds = [(on(put("belt", 60, 0, .8)), .15, .014), (on(put("lid", 40)), .10, .012), (on(put("vee", 50, 0, 1)), .3, .012)]; how = dict(folds=folds, centre=("u0", "u1"), stiff=STIFF, soft=soft)
    f.run("hull", s, FORCE, **how); s.F0 = Flat(s); c = press(s); P = np.concatenate(f.P); u, v = s.drop(P)[:2]; f.P = [P - s.frame(u, v)[2] * c.rise(s.F0.to(u, v))[:, None]]; f.W = [np.concatenate(f.W)]      # what was measured has the folds in it, the sheet under them has not
    return f.run("hull without its folds", s, FORCE, **how)
def flat(a, b, y, n=(150, 60), away=(0, 0, 0)):
    """Heights over a level field: u along the car from a to b, v across."""
    r = Relief(lambda u, v: (np.c_[v, np.full(len(u), y), u], np.tile([0., 1, 0], (len(u), 1))), np.linspace(a, b, n[0]), np.linspace(0, .80, n[1]), away); r.square = 2e3; return r
COWL = A([(x, 1.128 + .012 * x, -1.010 + .342 * x * x) for x in np.linspace(0, .732, 40)])      # under the wipers nobody sees the glass end
def ridges(s):
    """One soft ridge on each side of the bonnet, from the pillar to the corner of the panel in front of it."""
    q = smooth(Skin(s).on(A([(.50, 1.13, -.95), (.52, 1.09, -1.25), (.52, 1.03, -1.60), (.51, .97, -1.92), (.50, .92, -2.18)])), .08)
    return Creased(s, [dict(line=q, high=ease([0, .2, .8, 1], [0, .008, .009, .006]), wide=(.14, .10), sharp=.016)])
def bonnet(fit=True):
    s = flat(-2.36, -.70, .98, (130, 72)); f = Fit()
    if not fit: return s
    f.add(put("bonnet", 110), 3); f.add(put("brow", 40), 2); f.add(COWL[::3][:10], 1); f.add([(x, .897 - .03 * x * x, -2.300 + .32 * x * x) for x in np.linspace(0, .46, 7)], 1)
    return f.run("bonnet", s, outlines=outline("over_nose", (.2, .85, -1.6), lambda q: (q[:, 2] > -2.0) & (q[:, 2] < -1.0) & (q[:, 0] < .72)), hold=1, stiff=(4e-2, 3e-2), centre=("v0",))
def roof(fit=True):
    s = flat(-.40, 1.92, 1.6, (150, 60)); f = Fit()
    if not fit: return s
    f.add(put("ditch", 80, 0, 1, (-.004, .003, 0)), 2); f.add(put("ws_top", 50), 2); q = put("spoil", 60); f.add(q[q[:, 0] < .54], 2)
    d = L["ditch"][np.argsort(L["ditch"][:, 2])]                    # between its edges an arch as high as the published 1.680 m
    for z in np.linspace(-.12, 1.55, 16):
        x0, y0 = (float(np.interp(z, d[:, 2], calm(d[:, k], 12, mode="nearest"))) for k in (0, 1)); top = np.interp(z, [-.29, .0, .45, .9, 1.55], [.020, .036, .046, .045, .022])
        for x in (0, .13, .26, .39, .50): f.add((x, y0 + top * (1 - (x / x0) ** 2.2), z), 1)
    return f.run("roof", s, stiff=(1e-1, 1e-1), centre=("v0",))
def pane(o, d, n, long, wide, *edges, name):
    """A sheet of glass as heights over a slanting plane."""
    d, n = A(d) / np.linalg.norm(d), A(n) / np.linalg.norm(n)
    s = Relief(lambda u, v: (np.c_[v, o[1] + d[1] * u, o[2] + d[2] * u], np.tile(n, (len(u), 1))), np.linspace(-.03, long, 80), np.linspace(0, wide, 60), (0, .7, 0)); f = Fit()
    if not edges: return s
    for p, w in edges: f.add(p, w)
    return f.run(name, s, stiff=(5e-2, 2e-2), centre=("v0",))
EDGE = A([(.664, 1.285, 1.848), (.640, 1.345, 1.812), (.608, 1.415, 1.755), (.572, 1.481, 1.695), (.545, 1.520, 1.660)])      # where the rear window meets the black piece beside it
SCREEN = ((0, 1.12, -1.03), (0, .43, .74), (0, .74, -.43), .96, .80); GLASS = ((0, 1.53, 1.77), (0, -.30, .285), (0, .285, .30), .50, .74)
def screen(fit=True): return pane(*SCREEN, *([(put("ws_side"), 2), (put("ws_top", 50), 2), (COWL, 1)] if fit else []), name="screen")
def glass(fit=True): return pane(*GLASS, *([(put("rg_low", 50), 2), (resample(EDGE, 40), 1.5), ([(x, 1.52, 1.785 - .30 * x * x) for x in np.linspace(0, .5, 8)], 1)] if fit else []), name="rear window")
SURFACES = dict(hull=hull, bonnet=bonnet, roof=roof, screen=screen, glass=glass)
def load(only=None):
    """The surfaces as they were fitted last time."""
    z = np.load(WORK / "shape.npz"); out = {}
    for k, make in SURFACES.items():
        if only and k not in only: continue
        s = make(False); s.h = z[k + "_h"]; s.grid()
        if k == "hull": s.F0 = Flat(s); s = press(s)
        if k == "bonnet": s = ridges(s)
        out[k] = s
    return out
if __name__ == "__main__":
    old = dict(np.load(WORK / "shape.npz")) if (WORK / "shape.npz").exists() else {}
    for k in sys.argv[1:] or SURFACES: old[k + "_h"] = SURFACES[k]().h
    np.savez(WORK / "shape.npz", **old); S = load()
    r = S["roof"]; print("roof's highest place", r.P[r.P[:, 1].argmax()].round(3)); h = S["hull"]; q = h.P[(np.abs(h.P[:, 2]) < 1.7)]; print("widest", q[q[:, 0].argmax()].round(3), "ends", h.P[h.P[:, 1] < 1.0][:, 2].min().round(3), h.P[h.P[:, 1] < 1.2][:, 2].max().round(3))
