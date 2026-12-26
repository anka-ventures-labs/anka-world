"""The large surfaces of the right half, each a vehicles.relief.Relief drawn onto the measured lines and outlines: hull (all round, with nose, window frames and the black tail), bonnet, windscreen, roof.
`python shape.py` keeps them in WORK/shape.npz."""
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
WORK = Path(os.environ.get("WORK", ".")); A = np.array; AXLE = 2.065 / 2
measured = lambda n: json.loads((HERE / "measured" / (n + ".json")).read_text())
L = {k: A(r["at"]) for k, r in measured("lines").items()}; _X = measured("points"); M = {**{k[:-2]: A(p) * [-1, 1, 1] for k, p in _X.items() if k.endswith("_l")}, **{k[:-2]: A(p) for k, p in _X.items() if k.endswith("_r")}}; K = survey.load(HERE / "measured/cameras.json"); T = measured("traces")
def put(name, n=60, lo=0., hi=1., move=(0, 0, 0)): p = resample(L[name], 240); return p[np.linspace(lo * 239, hi * 239, n).astype(int)] + A(move)
def ring(p, a, b):
    """By its true length at the ends too. Where it ran slower, at nose and tail, the grid was closer and gave way sooner: a soft ridge down the middle of the car."""
    p = A(p, float); d = np.linalg.norm(np.diff(p, axis=0), axis=1); whole = d.sum(); way = lambda q: A(q, float) / np.linalg.norm(q) * whole; return CubicSpline(np.r_[0, np.cumsum(d)] / whole, p, bc_type=((1, way(a)), (1, way(b))))
LOW = ring([(0, -1.54), (.20, -1.52), (.38, -1.49), (.58, -1.42), (.71, -1.31), (.742, -1.12), (.742, -.6), (.735, 0), (.738, .6), (.738, 1.0), (.71, 1.25), (.63, 1.43), (.48, 1.52), (.24, 1.555), (0, 1.565)], (2, 0), (-2, 0))
HIGH = ring([(0, -1.35), (.18, -1.30), (.34, -1.17), (.44, -.95), (.48, -.6), (.49, 0), (.49, .6), (.48, 1.0), (.46, 1.20), (.40, 1.35), (.27, 1.42), (.13, 1.445), (0, 1.45)], (2, 0), (-2, 0))
LONG, FORCE, STIFF = 4.3, 12., (.12, .006)
def round_(u, y):
    """The base of the hull: a ring that draws in above the shoulder, and the way out from it, level."""
    k = np.clip((np.asarray(y) - .98) / .54, 0, 1.2)[:, None]; k = np.where(k < .15, k * k / .3, k - .075); u = np.clip(u / LONG, 0, 1); p = LOW(u) * (1 - k) + HIGH(u) * k; t = LOW(u, 1) * (1 - k) + HIGH(u, 1) * k; t /= np.linalg.norm(t, axis=1)[:, None]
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
        print(f"{name}: points {q} mm, left out {r.left_out}, outlines", [round(float(np.nanmean(np.abs(m)) * 1000), 1) for m in getattr(r, "miss", [])], "worst", [(P[i].round(2).tolist(), round(miss[i] * 1000)) for i in np.argsort(-miss)[:160:20]]); return r
def outline(name, within, where=None, views=None, near=()):
    """An outline over the car lies on the side that is turned away from the camera, at nose and tail on the near one if that end is ahead of the camera (`near`). What is the left is mirrored."""
    out = []
    for v, p in T[name].items():
        if views and v not in views: continue
        q = skim.planes(K[v], A(p)[3:-3], K[v].project([within])[0][0], 40, where); m = A([-1. if (K[v].place[0] > 0) != (v in near) else 1., 1, 1]); out.append({**q, **{k: q[k] * m for k in ("at", "off", "ray", "along")}})
    return out
def press(s):
    """The lines pressed into the hull: a shoulder from the bonnet to the tail, and a long hollow low in the door. Where they run is read in one photograph, how high they stand is judged by eye."""
    far = np.linspace(0, 1, 60); ease = lambda *k: np.interp(far, *k); smooth = lambda p, w: resample(np.c_[panels.smooth(p, w), np.zeros(len(panels.smooth(p, w)))], 60)[:, :2]
    G = lambda *p: (A(p, float) / 1.9 + [850, 130]) @ A([[.7934, .02], [-.02, .7934]]) + [145.9547, 791.4526]; lay = lambda *p: smooth(Skin(s).lay(K["g3"], G(*p)), .05)
    return Creased(s, [dict(line=lay((1330, 712), (1180, 706), (800, 703), (400, 703), (0, 705), (-270, 715), (-520, 718), (-700, 722)), high=ease([0, .2, .75, 1], [0, .005, .005, 0]), wide=(.12, .12), sharp=.006),
        dict(line=lay((1110, 1130), (1000, 1147), (700, 1168), (400, 1195), (170, 1222), (80, 1240)), high=ease([0, .15, .85, 1], [0, .008, .008, 0]), wide=(.065, .12), sharp=.007), dict(line=lay((1080, 1222), (900, 1242), (600, 1262), (300, 1277), (160, 1284)), high=ease([0, .15, .85, 1], [0, -.006, -.006, 0]), wide=(.07, .055), sharp=.010)])
def hull(fit=True):
    s = Relief(round_, np.linspace(0, LONG, 200), np.linspace(.20, 1.58, 136), (0, .8, 0)); s.quiet, s.square = (.40, .12), 2e4; f = Fit()
    if not fit: return s
    for n in ("dA", "dB", "qs", "gate_hi", "tail", "bump_r", "sill_hi"): f.add(put(n), 2)
    for n in ("arch_f", "arch_r"): f.add(put(n, 70), 1.5)
    f.add(put("belt", 90), 2); f.add(put("dlo_top", 100), 1.5);
    for x in .745 * np.sin(np.linspace(.003, np.pi / 2, 20)): f.add([(x, y, firm.nose(A([[x, y, 0.]]))[0]) for y in np.linspace(.26, .86 if x < .5 else .76, 14)], .7)      # the nose is the same bow that its lines were laid on
    side = L["tail"][L["tail"][:, 1] > .93]; ends = [np.interp(np.linspace(.94, 1.375, 10), side[::-1, 1], side[::-1, k]) for k in range(3)]; mid_ = np.interp(ends[1], [.88, .96, 1.46], [1.520, 1.509, 1.425])      # the tail's glass, bowed from edge to edge
    for t in np.linspace(.004, .94, 8): f.add(np.c_[ends[0] * t, ends[1], mid_ - (mid_ - ends[2]) * t ** 2.6], 1)
    for k in ("rr_o", "rr_i"): f.add(M[k], .5)
    f.add(put("bon_side", 40, 0, .9), 8); f.add(put("ws_side", 40), 6); f.add(DITCH[::6], 6)
    f.web(L["tail"][L["tail"][:, 1] < .93], L["bump_r"], np.linspace(.002, .50, 9), 3, .012)
    # the rear bumper's lower half: plate and reflectors
    for x, y, z in ((0, .50, 1.553), (0, .36, 1.560), (.17, .36, 1.550), (.40, .34, 1.515), (.58, .33, 1.440), (0, .26, 1.545), (.40, .26, 1.500)): f.add((x, y, z), 1)
    low, up = L["belt"][np.argsort(L["belt"][:, 2])], L["dlo_top"][L["dlo_top"][:, 2].argmax():][::-1]      # the side windows are nearly flat: 9 mm of bow
    for z in np.linspace(-.45, 1.0, 22):
        a, b = (A([np.interp(z, q[:, 2], q[:, k]) for k in range(3)]) for q in (low, up))
        for t in (.2, .4, .6, .8): f.add(a * (1 - t) + b * t + [.036 * t * (1 - t), 0, 0], 1)
    on = lambda p: np.stack(s.drop(p)[:2], 1)
    # The ends may bend some seven times as easily as a side, no more, or they go through every line and mirror each millimetre that those are off. The doors are ten times stiffer yet: their gaps,
    # handles and mouldings disagree by some millimetres, and in the photographs their paint mirrors in even bands.
    def soft(u, y): z = LOW(np.clip(u.ravel() / LONG, 0, 1))[:, 1].reshape(u.shape); return (.15 + .85 * np.clip((np.where(z > 0, 1.36, 1.15) - np.abs(z)) / .25, 0, 1)) * np.where(y > 1.12, .3, 1) * np.where((y > .80) & (z < -.60), .15, 1) * (1 + 9 * np.clip((1.25 - np.abs(z)) / .35, 0, 1) * np.clip((1.02 - y) / .12, 0, 1))
    edge = outline("over_tail", (0, 1., .8), lambda q: q[:, 2] > 1.30, near=("k5",)) + outline("over_bump", (0, .5, .8), lambda q: q[:, 2] > 1.35, near=("k5",))
    how = dict(outlines=edge, hold=12, reach=.10, folds=[(on(put("belt")), .15, .014)], centre=("u0", "u1"), stiff=STIFF, soft=soft)
    f.run("hull", s, FORCE, **how); s.F0 = Flat(s); c = press(s); P = np.concatenate(f.P); u, v = s.drop(P)[:2]; f.P = [P - s.frame(u, v)[2] * c.rise(s.F0.to(u, v))[:, None]]; f.W = [np.concatenate(f.W)]      # what was measured has the folds in it, the sheet under them has not
    return f.run("hull without its folds", s, FORCE, **how)
def flat(a, b, y, n=(150, 60), away=(0, 0, 0)):
    """Heights over a level field: u along the car from a to b, v across."""
    r = Relief(lambda u, v: (np.c_[v, np.full(len(u), y), u], np.tile([0., 1, 0], (len(u), 1))), np.linspace(a, b, n[0]), np.linspace(0, .72, n[1]), away); r.square = 2e3; return r
def bonnet(fit=True):
    s = flat(-1.56, -.78, .95, (100, 72)); f = Fit()
    if not fit: return s
    f.add(put("bon_side", 60), 9); f.add(put("bon_front", 60), 6); f.add(put("ws_low", 50), 1.5); f.add([(x, y - .12 * x * x, z) for y, z in ((.932, -1.38), (.955, -1.30), (.980, -1.22), (1.004, -1.14)) for x in (0, .2)], 2); f.add([(x, y, z) for y, z in ((.920, -1.40), (.942, -1.30), (.970, -1.20), (.998, -1.12)) for x in (.36, .43)], 2)      # its crown, off the show car's outline; its sides fuller, for the taxi's photograph asks for more
    return f.run("bonnet", s, outlines=outline("over_nose", (.15, .8, -1.2), lambda q: (q[:, 2] > -1.50) & (q[:, 2] < -.88) & (q[:, 0] < .56), ("k5", "k6")), hold=3, stiff=(2e-2, 2e-2), centre=("v0",))
def roof(fit=True):
    s = flat(-.40, 1.52, 1.5, (130, 60)); f = Fit()
    if not fit: return s
    f.add(put("ws_top", 50), 2); f.add(put("spoil", 60), 1.5); f.add(put("gate_hi", 30), 1.5); f.add(DITCH[::4], 1.5); f.add([(0, 1.574, 1.15), (0, 1.560, 1.27), (0, 1.532, 1.40), (.2, 1.566, 1.15), (.2, 1.553, 1.27)], .7)      # under the aerial, whose tip and height are measured
    return f.run("roof", s, outlines=outline("over", (.15, 1.2, .5), lambda q: (q[:, 2] > -.15) & (q[:, 2] < 1.15) & (q[:, 0] < .50)), hold=3, stiff=(2e-2, 2e-2), centre=("v0",))
def screen(fit=True):
    d = A([0, .55, .83]); d /= np.linalg.norm(d); o = A([0, .985, -1.05]); n = A([0, d[2], -d[1]])
    s = Relief(lambda u, v: (np.c_[v, o[1] + d[1] * u, o[2] + d[2] * u], np.tile(n, (len(u), 1))), np.linspace(-.04, 1.02, 70), np.linspace(0, .70, 60), (0, .8, 0)); s.square = 2e3; f = Fit()
    if not fit: return s
    f.add(put("ws_side"), 2); f.add(put("ws_top", 50), 2); f.add(put("ws_low", 50), 1.5)
    return f.run("screen", s, stiff=(5e-2, 2e-2), centre=("v0",))
_z = np.linspace(-.205, 1.268, 200); _t = (_z + .205) / 1.473
DITCH = np.c_[np.interp(_t, [0, .15, .5, .85, 1], [.516, .505, .490, .455, .424]), np.interp(_t, [0, .12, .3, .5, .75, .9, 1], [1.515, 1.535, 1.553, 1.556, 1.552, 1.544, 1.536]), _z]      # the roof's gap: its ends are measured, what lies between is hidden in every photograph
DITCH = np.c_[[np.convolve(np.pad(DITCH[:, k], 20, mode="reflect", reflect_type="odd"), np.ones(41) / 41, "valid") for k in range(3)]].T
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
    S = dict(hull=hull(), bonnet=bonnet(), roof=roof(), screen=screen())
    np.savez(WORK / "shape.npz", **{f"{k}_h": s.h for k, s in S.items()})
    r = S["roof"]; print("roof's highest place", r.P[r.P[:, 1].argmax()].round(3)); h = S["hull"]; print("widest", h.P[np.abs(h.P[:, 2]) < 1.3][:, 0].max().round(4), "ends", h.P[:, 2].min().round(3), h.P[:, 2].max().round(3))
