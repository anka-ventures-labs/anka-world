"""The van's large surfaces, right half: hull all round up to the roof's groove, bonnet, windscreen, roof. `python shape.py` keeps them in WORK/shape.npz.
The hull is no sculpture: measure/firm.py holds it as one cross-section along the side, a bow for the nose and one for the tail, and here they are only joined round the corners."""
import json, os, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools"), str(HERE / "measure")]
import firm
from vehicles import panels, skim, survey
from vehicles.crease import Creased
from vehicles.outside import Skin
from vehicles.panels import Flat
from vehicles.relief import Relief
from vehicles.sheet import resample
WORK = Path(os.environ.get("WORK", ".")); A = np.array; AXLE = 2.520 / 2
measured = lambda n: json.loads((HERE / "measured" / (n + ".json")).read_text())
L = {k: A(p) for k, p in measured("laid").items()}; K = survey.load(HERE / "measured/cameras.json"); T = measured("traces"); X = {k: A(p) for k, p in measured("points").items()}
half = lambda n, lo=.002: L[n][L[n][:, 0] > lo]      # seen past the middle, but only the van's own right half is wanted
def ring(p, a, b): p = A(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return CubicSpline(s / s[-1], p, bc_type=((1, a), (1, b)))
LOW = ring([(0, -1.80), (.30, -1.79), (.55, -1.765), (.71, -1.70), (.80, -1.58), (.838, -1.38), (.842, -.9), (.842, 0), (.842, .9), (.842, 1.35), (.825, 1.62), (.755, 1.79), (.62, 1.875), (.32, 1.92), (0, 1.928)], (3, 0), (-3, 0))
HIGH = ring([(0, -.62), (.22, -.61), (.45, -.59), (.62, -.54), (.71, -.44), (.755, -.25), (.765, 0), (.765, .4), (.765, .8), (.765, 1.2), (.755, 1.50), (.70, 1.70), (.55, 1.80), (.28, 1.848), (0, 1.855)], (2, 0), (-2, 0))
LONG = 4.7
def round_(u, y):
    k = np.clip((np.asarray(y) - 1.04) / .62, 0, 1.15)[:, None]; k = np.where(k < .1, k * k / .2, k - .05); u = np.clip(u / LONG, 0, 1); p = LOW(u) * (1 - k) + HIGH(u) * k; t = LOW(u, 1) * (1 - k) + HIGH(u, 1) * k; t /= np.linalg.norm(t, axis=1)[:, None]
    return np.c_[p[:, 0], y, p[:, 1]], np.c_[t[:, 1], 0 * u, -t[:, 0]]
class Fit:
    def __init__(s): s.P, s.W = [], []
    def add(s, p, w=1.): p = np.atleast_2d(A(p, float)); s.P.append(p); s.W.append(np.full(len(p), float(w)))
    def run(s, name, r, force=4., **k): P, W = np.concatenate(s.P), np.concatenate(s.W); miss = r.fit(P, W * force, **k); print(f"{name}: points {np.percentile(miss * 1000, [50, 80, 95, 100]).round(1)} mm, left out {r.left_out}, outlines", [round(float(np.nanmean(np.abs(m)) * 1000), 1) for m in getattr(r, "miss", [])], "worst", [(P[i].round(2).tolist(), round(miss[i] * 1000)) for i in np.argsort(-miss)[:60:12]]); return r
def press(s):
    """Pressed lines: a flare over each wheel, and the fold over the sill, whose places are read in photographs and whose height is judged by eye."""
    far = np.linspace(0, 1, 60); ease = lambda *k: np.interp(far, *k); smooth = lambda p, w: resample(np.c_[panels.smooth(p, w), np.zeros(len(panels.smooth(p, w)))], 60)[:, :2]; sk = Skin(s); on = lambda p: s.F0.to(*s.foot(p)[:2])
    def flare(n, z0): p = resample(L[n], 60) - [0, .316, z0]; return on(p * (1 + .075 / np.linalg.norm(p[:, 1:], axis=1)[:, None] * [0, 1, 1]) + [0, .316, z0])
    from marks import q2, q1
    sill = sk.lay(K["v0"], [q2(*p) for p in ((0, 1455), (200, 1420), (450, 1382), (700, 1348), (900, 1322), (1000, 1350))])
    return Creased(s, [dict(line=smooth(flare("arch_f", -AXLE), .06), high=.006 * ease([0, .15, .85, 1], [0, 1, 1, 0]), wide=(.11, .07), sharp=.006), dict(line=smooth(flare("arch_r", AXLE), .06), high=.006 * ease([0, .15, .85, 1], [0, 1, 1, 0]), wide=(.11, .07), sharp=.006), dict(line=smooth(sill, .05), high=ease([0, .15, .9, 1], [0, .008, .008, 0]), wide=(.03, .10), sharp=.005)])
def hull(fit=True):
    s = Relief(round_, np.linspace(0, LONG, 236), np.linspace(.20, 1.72, 140), (0, .8, 0)); s.quiet, s.square = (.40, .12), 2e4; f = Fit()
    if not fit: return s
    for y in np.linspace(.21, 1.71, 26):
        z = np.linspace(-1.38 if y < 1.03 else np.interp(y, [1.03, 1.12, 1.66], [-1.35, -.80, -.36]), 1.60, 34); f.add(np.c_[firm.side(np.full(34, y), z), np.full(34, y), z], .6); x = np.linspace(.001, .665, 16); f.add(np.c_[x, np.full(16, y), firm.tail(x, np.full(16, y))], .6)
        if y < 1.03: x = np.r_[np.linspace(.001, .70, 16), .75, .79]; f.add(np.c_[x, np.full(18, y), firm.nose(x, np.full(18, y))], .6)
    f.add(half("ws_side")[::3], 6)
    def soft(u, y): z = LOW(np.clip(u.ravel() / LONG, 0, 1))[:, 1].reshape(u.shape); return (.02 + .98 * np.clip((np.where(z > 0, 1.62, 1.42) - np.abs(z)) / .2, 0, 1)) * np.where((y > 1.03) & (z < -.3), .03, 1)
    return f.run("hull", s, 6., centre=("u0", "u1"), stiff=(.05, .004), soft=soft)
def flat(a, b, y, n): r = Relief(lambda u, v: (np.c_[v, np.full(len(u), y), u], np.tile([0., 1, 0], (len(u), 1))), np.linspace(a, b, n[0]), np.linspace(0, .86, n[1]), (0, 0, 0)); r.square = 2e3; return r
def outline(name, within, where, views, near=False):
    """Outlines touch the van on the side turned away from the camera, but `near` it where the camera stands lower than what it looks at, as with the roof."""
    out = []
    for v in views: q = skim.planes(K[v], A(T[name][v])[3:-3], K[v].project([within])[0][0], 40, where); m = A([-1. if (K[v].place[0] > 0) != near else 1., 1, 1]); out.append({**q, **{k: q[k] * m for k in ("at", "off", "ray", "along")}})
    return out
def bonnet(fit=True):
    s = flat(-1.80, -.80, 1.1, (100, 80)); f = Fit()
    if not fit: return s
    f.add(BON[::4], 3); f.add(half("bon_front")[::4], 2); f.add(half("ws_low")[::4] - [0, .012, .02], 2)
    return f.run("bonnet", s, outlines=outline("over_nose", (.1, 1.0, -1.4), lambda q: (q[:, 2] > -1.70) & (q[:, 2] < -1.05) & (q[:, 0] < .66), ("v0",)), hold=1, stiff=(6e-2, 4e-2), centre=("v0",))
RIM = np.array([(0, 1.668, -.602), (.22, 1.666, -.598), (.45, 1.660, -.588), (.62, 1.653, -.570), (.690, 1.664, -.515), (.725, 1.686, -.410), (.744, 1.700, -.250)])      # the windscreen's upper edge, seen, and round its corner to the side
def roof(fit=True):
    """No fit: a loft from a rim all round, where it leaves the hull in the hull's own direction, up to the middle of the roof, which nobody photographed. The published height sets that."""
    z = np.linspace(-.12, 1.58, 30); y = np.full(30, 1.702); x = np.linspace(.60, .001, 14); back = np.c_[x, np.full(14, 1.716), firm.tail(x, np.full(14, 1.716))]; side_ = np.c_[firm.side(y, z), y, z]
    corner = CubicSpline([0, 1], [side_[-1], back[0]], bc_type=((1, [-.01, .001, .20]), (1, [-.20, 0, .055])))(np.linspace(0, 1, 9))[1:-1]; rim = np.vstack([RIM, side_, corner, back]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rim, axis=0), axis=1))]; C = CubicSpline(s / s[-1], rim); long = s[-1]
    e = np.gradient(rim, axis=0); e /= np.linalg.norm(e, axis=1)[:, None]; steep = np.interp(s, [0, s[3], s[6], s[8], s[36], s[-1]], [.75, .8, 1.4, 1.9, .9, .35]); lean = np.c_[e[:, 2], 0 * s, -e[:, 0]] * -1; lean[0] = (0, 0, 1); lean[-1] = (0, 0, -1); lean /= np.linalg.norm(lean, axis=1)[:, None]; D = CubicSpline(s / s[-1], (lean + np.c_[0 * s, steep, 0 * s]) / np.hypot(1, steep)[:, None])
    top = lambda z: 1.790 - .10 * np.clip(-.05 - z, 0, 1) ** 1.6 - .09 * np.clip(z - 1.2, 0, 1) ** 1.6
    def base(u, v):
        u = np.clip(u / long, 0, 1); p, d = C(u), D(u); zc = np.clip(p[:, 2], -.46, 1.70); zc = .5 * (zc + np.interp(u, [0, s[6] / long, s[36] / long, 1], [-.30, -.10, 1.40, 1.55])); q = np.c_[0 * u, top(zc), zc]; r = np.linalg.norm(q - p, axis=1)[:, None]; w = np.clip(v / .75, 0, 1)[:, None]; end = q - p; end[:, 1] = 0; end /= np.linalg.norm(end, axis=1)[:, None]
        h = (2 * w ** 3 - 3 * w ** 2 + 1) * p + (w ** 3 - 2 * w ** 2 + w) * d * r * .62 + (3 * w ** 2 - 2 * w ** 3) * q + (w ** 3 - w ** 2) * end * r * 1.05; return h, np.tile([0., 1, 0], (len(u), 1))
    r = Relief(base, np.linspace(0, long, 200), np.linspace(0, .75, 70), (0, .5, .5)); return r
def windscreen(fit=True):
    d = A([0, .755, .656]); d /= np.linalg.norm(d); o = A([0, 1.15, -1.08]); n = A([0, d[2], -d[1]])
    s = Relief(lambda u, v: (np.c_[v, o[1] + d[1] * u, o[2] + d[2] * u], np.tile(n, (len(u), 1))), np.linspace(-.05, .78, 60), np.linspace(0, .80, 60), (0, .8, 0)); s.square = 2e3; f = Fit()
    if not fit: return s
    for y in np.linspace(1.13, 1.68, 12): x = np.linspace(.001, .78, 14); f.add(np.c_[x, np.full(14, y), firm.screen(x, np.full(14, y))])
    return f.run("screen", s, stiff=(1e-2, 1e-2), centre=("v0",))
BON = GROOVE = None
def lines(h):
    """Lines that need the finished hull: the bonnet's side seam, and the roof's groove from the windscreen's corner to the tailgate."""
    global BON, GROOVE
    sk = Skin(h); q = panels.smooth(sk.lay(K["v0"], T["bon_side"]["v0"]), .04); BON = sk.at(q); z = np.linspace(-.40, 1.60, 80); y = np.interp(z, [-.40, .2, 1.0, 1.6], [1.668, 1.662, 1.648, 1.632]); GROOVE = np.vstack([half("ws_side")[-1:], np.c_[firm.side(y, z), y, z], [(.752, 1.628, 1.70), (.690, 1.624, 1.79), (.635, 1.620, 1.822)]]); GROOVE = resample(GROOVE, 160)
def load(only=None):
    z = np.load(WORK / "shape.npz"); out = {}; h = hull(False); h.h = z["hull_h"]; h.grid(); h.F0 = Flat(h); lines(h); out["hull"] = press(h)
    for k, make in dict(bonnet=bonnet, roof=roof, screen=windscreen).items(): s = make(False); s.h = z[k + "_h"]; s.grid(); out[k] = s
    return out
if __name__ == "__main__":
    h = hull(); lines(h); S = dict(hull=h, bonnet=bonnet(), roof=roof(), screen=windscreen()); np.savez(WORK / "shape.npz", **{f"{k}_h": s.h for k, s in S.items()}); print("widest", h.P[:, 0].max().round(3), "ends", h.P[:, 2].min().round(3), h.P[:, 2].max().round(3), "roof", S["roof"].P[:, 1].max().round(3))
