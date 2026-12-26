"""The large surfaces of the right half, each a vehicles.relief.Relief drawn onto the measured lines and outlines: hull (all round from the bumper's lip to the roof's gap, with pillars
and window frames), bonnet, windscreen, roof, rear window, boot lid's top. `python shape.py` keeps them in WORK/shape.npz."""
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
def even_(q, *powers):
    """A line that crosses the car's middle, as an even curve."""
    x = np.linspace(q[:, 0].max(), 0, 240); M_ = lambda x: np.stack([np.abs(x) ** p for p in powers], 1); return np.c_[x, M_(x) @ np.linalg.lstsq(M_(q[:, 0]), q[:, 1:], rcond=None)[0]]
_c = L["bonnet"][:, 0] < .42; _e = even_(L["bonnet"][_c], 0, 2, 4); _k = np.clip((_e[:, :1] - .30) / .12, 0, 1)      # over the maker's sign its depth is badly known
_o = L["bonnet"][_c][np.argsort(L["bonnet"][_c][:, 0])]; _e[:, 1:] = _e[:, 1:] * (1 - _k) + np.stack([np.interp(_e[:, 0], _o[:, 0], _o[:, k]) for k in (1, 2)], 1) * _k; L["bonnet"] = np.vstack([L["bonnet"][~_c], _e])
L["rg_low"], L["lip"], L["lip_low"] = (even_(L[n], *p)[::-1 if n != "rg_low" else 1] for n, p in (("rg_low", (0, 2, 4)), ("lip", (0, 2)), ("lip_low", (0, 2)))); L["rb_low"] = calm(L["rb_low"], 14, axis=0, mode="nearest");
_i = np.abs(L["bs1"][:, 2] - 1.985).argmin(); L["deck"] = np.vstack([L["deck"], L["bs1"][_i:_i + 1]])        # the lip's end, where the boot lid's seam turns down
def put(name, n=60, lo=0., hi=1., move=(0, 0, 0)): p = resample(L[name], 240); return p[np.linspace(lo * 239, hi * 239, n).astype(int)] + A(move)
def ring(p, a, b): p = A(p, float); s = np.linalg.norm(np.diff(p, axis=0), axis=1); return CubicSpline(np.r_[0, np.cumsum(s)] / s.sum(), p, bc_type=((1, a), (1, b)))
# from the middle of the nose round the corner, along the side and round to the middle of the tail, below the windows and at the roof
LOW = ring([(0, -2.135), (.25, -2.11), (.47, -2.03), (.64, -1.90), (.76, -1.70), (.825, -1.45), (.845, -1.0), (.83, -.3), (.83, .5), (.835, 1.0), (.825, 1.4), (.785, 1.70), (.70, 1.94), (.55, 2.11), (.30, 2.21), (0, 2.245)], (3, 0), (-3, 0))
HIGH = ring([(0, -1.80), (.18, -1.77), (.32, -1.67), (.43, -1.50), (.49, -1.22), (.525, -.8), (.545, -.2), (.553, .4), (.550, .9), (.540, 1.25), (.51, 1.50), (.42, 1.68), (.23, 1.77), (0, 1.79)], (3, 0), (-3, 0))
LONG, FORCE, STIFF = 6.0, 12., (.55, .013)
def round_(u, y):
    """The base of the hull: a ring that draws in above the shoulder, and the way out from it, level."""
    k = np.clip((np.asarray(y) - .97) / .45, 0, 1.2)[:, None]; k = np.where(k < .15, k * k / .3, k - .075); u = np.clip(u / LONG, 0, 1); p = LOW(u) * (1 - k) + HIGH(u) * k; t = LOW(u, 1) * (1 - k) + HIGH(u, 1) * k; t /= np.linalg.norm(t, axis=1)[:, None]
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
    """The lines pressed into the hull: one that runs from the rear door's middle down into the front wing, one over the sill, and a brow over each wheel. Where they run is measured; how high they stand is judged by eye."""
    on = lambda p: s.F0.to(*s.foot(p)[:2]); calm = lambda n, w: smooth(Skin(s).lay(K["mr"], resample(np.c_[A(T[n]["mr"]), 0 * A(T[n]["mr"])[:, :1]], 40)[:, :2]), w); die = ease([0, .2, .8, 1], [0, 1, 1, 0])
    def brow(n, z0):
        p = put(n, 60, .10, .90) - [0, .295, z0]; return p + p * [0, 1, 1] / np.linalg.norm(p[:, 1:], axis=1)[:, None] * .050 + [0, .295, z0]
    return Creased(s, [dict(line=calm("fold_hi", .05), high=ease([0, .2, .6, .9, 1], [0, .007, .013, .009, 0]), wide=(.16, .12), sharp=.006), dict(line=calm("fold_lo", .05), high=ease([0, .2, .5, .85, 1], [0, .006, .011, .010, 0]), wide=(.12, .12), sharp=.008),
        dict(line=smooth(on(brow("arch_f", -1.275)), .05), high=.0045 * die, wide=(.09, .05), sharp=.007), dict(line=smooth(on(brow("arch_r", 1.275)), .05), high=.0045 * die, wide=(.09, .05), sharp=.007)])
def hull(fit=True):
    s = Relief(round_, np.linspace(0, LONG, 236), np.linspace(.19, 1.49, 134), (0, .75, 0)); s.quiet = (.50, .12); s.square = 2e4; f = Fit()
    if not fit: return s
    for n in ("dA", "dB", "dC", "qs", "fs", "bs2", "tl_top", "tl_low", "hl_low", "sill_hi", "lid", "sail"): f.add(put(n), 2)
    f.add(put("mouth", 60, .10, 1), 2.5)
    for n in ("arch_f", "arch_r"): f.add(put(n, 80), 2)
    f.add(put("belt", 90), 2); f.add(put("dlo_top", 100), 1.5); f.add(put("ditch", 60), 1.5); f.add(put("ws_side"), 1.5); f.add(put("rg_side"), 2); f.add(put("bonnet", 90), 1.5); f.add(put("bs1", 60), 1.5); f.add(put("rb_low", 40), 1.5); f.add(put("sill_lo", 30), 1)
    f.add(put("lip", 40), 1.5); f.add(put("lip_low", 30), 1); f.add(put("deck", 40), 1.5)
    for k in ("fh_f", "fh_r", "rh_f", "rh_r"): f.add(M[k] - [.018, 0, 0], .5)
    for k in ("rr_o", "rr_i"): f.add(M[k], 1)
    f.add([(0, .58, 2.238), (0, .48, 2.236), (0, .975, 2.165), (0, .694, -2.118), (.10, .66, -2.115)], 1)
    def web(a, b, n, out, w=1., x1=.54):
        """Between lines that cross nose and tail the paint runs nearly straight: left alone, the folds beside it would bulge it out by a hand's width."""
        a, b = ((lambda q: q[np.argsort(q[:, 0])])(L[k][L[k][:, 0] > -.01]) for k in (a, b)); at = lambda q, x: A([np.interp(x, q[:, 0], q[:, k]) for k in range(3)])
        for x in np.linspace(.002, x1, 10):
            for t in np.linspace(0, 1, n + 2)[1:-1]: f.add(at(a, x) * (1 - t) + at(b, x) * t + [0, 0, out * 4 * t * (1 - t)], w)
    web("bs2", "rb_low", 4, -.004, 1.2, .42); web("lid", "bs2", 3, -.012, .6, .27); web("deck", "lid", 2, -.006, .6, .27)
    # grille: from the bonnet's edge over the maker's sign down to the lip
    for x in np.linspace(.002, .40, 8): 
        for y, z in ((.60, -2.138), (.50, -2.150), (.40, -2.160)): f.add((x, y, z + .10 * x * x), .6)
    # the side windows are nearly flat from the moulding up to their upper edge: 9 mm of bow
    low_, up_ = L["belt"][np.argsort(L["belt"][:, 2])], L["dlo_top"][np.argsort(L["dlo_top"][:, 2])]
    for z in np.linspace(-.45, 1.15, 26):
        a, b = (A([np.interp(z, q[:, 2], q[:, k]) for k in range(3)]) for q in (low_, up_))
        for t in (.2, .4, .6, .8): f.add(a * (1 - t) + b * t + [.036 * t * (1 - t), 0, 0], 1)
    on = lambda p: np.stack(s.drop(p)[:2], 1)
    def soft(u, y): z = LOW(np.clip(u.ravel() / LONG, 0, 1))[:, 1].reshape(u.shape); return (.15 + .85 * np.clip((np.where(z > 0, 1.85, 1.65) - np.abs(z)) / .30, 0, 1)) * np.where(y > 1.12, .3, 1) * np.where((y > .93) & (z < -.35), .3, 1)
    folds = [(on(put("belt")), .15, .014), (on(put("deck", 60)), .10, .016), (on(A([(.72, .700, -1.93), (.60, .672, -2.04), (.50, .655, -2.10), (.42, .647, -2.133), (.30, .640, -2.14)])), .15, .014)]; how = dict(folds=folds, centre=("u0", "u1"), stiff=STIFF, soft=soft)
    f.run("hull", s, FORCE, **how); s.F0 = Flat(s); c = press(s); P = np.concatenate(f.P); u, v = s.drop(P)[:2]; f.P = [P - s.frame(u, v)[2] * c.rise(s.F0.to(u, v))[:, None]]; f.W = [np.concatenate(f.W)]      # what was measured has the folds in it, the sheet under them has not
    return f.run("hull without its folds", s, FORCE, **how)
def flat(a, b, y, n=(150, 60), away=(0, 0, 0)):
    """Heights over a level field: u along the car from a to b, v across."""
    r = Relief(lambda u, v: (np.c_[v, np.full(len(u), y), u], np.tile([0., 1, 0], (len(u), 1))), np.linspace(a, b, n[0]), np.linspace(0, .80, n[1]), away); r.square = 2e3; return r
def ridges(s):
    """Two soft ridges on each side of the bonnet, traced in one photograph."""
    lay = lambda n: smooth(Skin(s).lay(K["wf"], A(T[n]["wf"])[::6]), .05)
    return Creased(s, [dict(line=lay("hood_a"), high=ease([0, .3, .7, 1], [0, .005, .005, 0]), wide=(.09, .10), sharp=.016), dict(line=lay("hood_b"), high=ease([0, .15, .6, 1], [0, .006, .006, 0]), wide=(.10, .12), sharp=.016)])
def bonnet(fit=True):
    s = flat(-2.16, -.90, .90, (120, 72)); f = Fit()
    if not fit: return s
    f.add(put("bonnet", 100), 3); f.add([(0, 1.035, -1.24), (.2, 1.034, -1.225), (.4, 1.030, -1.19), (.55, 1.024, -1.15)], 1)
    return f.run("bonnet", s, outlines=outline("over_nose", (.2, .75, -1.5), lambda q: (q[:, 2] > -2.0) & (q[:, 2] < -1.0) & (q[:, 0] < .72)), hold=3, stiff=(6e-2, 6e-2), centre=("v0",))
def roof(fit=True):
    s = flat(-.42, 1.40, 1.4, (150, 60)); f = Fit()
    if not fit: return s
    f.add(put("ditch", 80, 0, 1, (-.004, .003, 0)), 2); f.add(put("ws_top", 50), 2); f.add(put("rg_top", 50), 2)
    # Between its edges an arch as high as the published 1.475 m. (The outlines against the sky each touch it at one place that is not known: with them it came out ridged.)
    d = L["ditch"][np.argsort(L["ditch"][:, 2])]
    for z in np.linspace(-.12, 1.10, 14):
        x0, y0 = (float(np.interp(z, d[:, 2], calm(d[:, k], 20, mode="nearest"))) for k in (0, 1)); top = np.interp(z, [-.25, .1, .45, .8, 1.22], [.019, .027, .030, .028, .019])
        for x in (0, .12, .24, .36, .46): f.add((x, y0 + top * (1 - (x / x0) ** 2.2), z), 1)
    return f.run("roof", s, stiff=(1e-1, 1e-1), centre=("v0",))
def pane(o, d, n, long, wide, *edges, name):
    """A sheet of glass as heights over a slanting plane."""
    d, n = A(d) / np.linalg.norm(d), A(n) / np.linalg.norm(n)
    s = Relief(lambda u, v: (np.c_[v, o[1] + d[1] * u, o[2] + d[2] * u], np.tile(n, (len(u), 1))), np.linspace(-.03, long, 80), np.linspace(0, wide, 60), (0, .7, 0)); f = Fit()
    if not edges: return s
    for p, w in edges: f.add(p, w)
    return f.run(name, s, stiff=(5e-2, 2e-2), centre=("v0",))
SCREEN = ((0, 1.02, -1.22), (0, .39, .97), (0, .97, -.39), 1.10, .75); GLASS = ((0, 1.385, 1.15), (0, -.28, .70), (0, .70, .28), .82, .70)
COWL = A([(x, 1.030 - .012 * (x / .65) ** 2, -1.215 + .20 * x * x) for x in np.linspace(0, .65, 30)])      # under the wipers nobody sees the glass end
def screen(fit=True): return pane(*SCREEN, *([(put("ws_side"), 2), (put("ws_top", 50), 2), (COWL, 1)] if fit else []), name="screen")
def glass(fit=True): return pane(*GLASS, *([(put("rg_side"), 2), (put("rg_top", 50), 2), (put("rg_low", 50), 2)] if fit else []), name="rear window")
def deck(fit=True):
    s = flat(1.68, 2.26, 1.08, (90, 60)); f = Fit()
    if not fit: return s
    f.add(put("deck", 50), 2); f.add(put("rg_low", 50), 2); f.add(put("bs1", 40, 0, .62), 2)
    return f.run("boot lid", s, stiff=(1e-2, 2e-2), centre=("v0",))
SURFACES = dict(hull=hull, bonnet=bonnet, roof=roof, screen=screen, glass=glass, deck=deck)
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
    r = S["roof"]; print("roof's highest place", r.P[r.P[:, 1].argmax()].round(3)); h = S["hull"]; q = h.P[(np.abs(h.P[:, 2]) < 1.6)]; print("widest", q[q[:, 0].argmax()].round(3), "ends", h.P[h.P[:, 1] < 1.0][:, 2].min().round(3), h.P[h.P[:, 1] < 1.09][:, 2].max().round(3))
