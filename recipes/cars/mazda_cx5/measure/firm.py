"""Lines whose depth the photographs do not hold, because every camera looks along them: drawn again on an upright sheet that bends as the solved marks say. Each click's sight line meets the sheet, and a
smooth curve runs through what all views give. After lines.py; changes measured/lines.json."""
import json
from scipy.ndimage import gaussian_filter1d
import numpy as np
from scipy.interpolate import LSQUnivariateSpline, PchipInterpolator
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); f = HERE / "measured/lines.json"; L = json.loads(f.read_text()); A = np.array
def even(*p, fall=0.):
    """A curve through places; beyond its ends it stays level, or falls by `fall` a metre at its far end."""
    q = A(p, float); g = PchipInterpolator(q[:, 0], q[:, 1]); return lambda x: g(np.clip(x, q[0, 0], q[-1, 0])) - fall * np.maximum(x - q[-1, 0], 0)
calm_ = lambda c, w: gaussian_filter1d(c, w, axis=0, mode="nearest")
def meet(o, d, gap, near, far):
    """Where rays cross the sheet gap(p) = 0 between two distances."""
    t = np.linspace(near, far, 400); g = gap(o + t[:, None, None] * d[None]); s = np.signbit(g[1:]) != np.signbit(g[:-1]); i = s.argmax(0); ok = s.any(0); k = np.arange(len(d)); a, b = g[i, k], g[i + 1, k]
    return o + d * (t[i] + (t[1] - t[0]) * a / (a - b + 1e-12))[:, None], ok
def run(name, along, across, plan, knots, span, half=False, views=None):
    """along: the coordinate that runs with the line, across: the one that plan(along) gives; the third comes out of the photographs. half: the line runs to the car's middle, and views that look over it help."""
    P, V = [], []
    for v, p in T[name].items():
        if views and v not in views: continue
        p = A(p); side = survey.side_of(K[v], p) if v != "rv" else -1.; m = A([side, 1, 1]); d = K[v].sight(p); d = d / np.linalg.norm(d, axis=1)[:, None]; r = np.linalg.norm(K[v].place)
        q, ok = meet(K[v].place * m, d * m, lambda w: w[..., across] - plan(np.abs(w[..., along]) if along == 0 else w[..., along]), .3 * r, r + 3.); q = q[ok]
        if along == 0: q[:, 0] = np.abs(q[:, 0])
        P.append(q); V += [v] * len(q)
    P, V = np.vstack(P), A(V); up = ({0, 1, 2} - {along, across}).pop(); ok = (P[:, along] > span[0]) & (P[:, along] < span[1]); P, V = P[ok], V[ok]
    w = np.ones(len(P)); w /= np.sqrt(np.array([(V == v).sum() for v in V]))
    for _ in range(12):
        o = np.argsort(P[:, along] + 1e-9 * np.arange(len(P))); x = P[o, along]; x = x + np.arange(len(x)) * 1e-9
        s = LSQUnivariateSpline(x, P[o, up], np.linspace(x[0], x[-1], knots + 2)[1:-1], w[o], k=3); e = P[:, up] - s(P[:, along]); w = 1 / (1 + (e / .006) ** 2) / np.sqrt(np.array([(V == v).sum() for v in V]))
    t = np.linspace(*(max(span[0], x[0]), min(span[1], x[-1])), 240); C = np.zeros((240, 3)); C[:, along] = t; C[:, across] = plan(t); C[:, up] = s(t)
    miss = {str(v): round(float(np.median(np.abs(e[V == v]))) * 1000, 1) for v in dict.fromkeys(V)}; print(f"{name:8}", miss, C[0].round(3), C[80].round(3), C[160].round(3), C[-1].round(3)); return C, miss
TAIL = even((0, 2.250), (.20, 2.238), (.40, 2.190), (.55, 2.125), (.65, 2.060), (.75, 1.940), (.80, 1.80), fall=6.)      # the tail's plan at the height of the plate
def round_(name, ring, y0, tilt, knots, views=None):
    """The same on a wall round the car's corner: ring, its plan at height y0; it draws in by `tilt` a metre of height, one number or one for each place of the ring. The line's height comes out of the photographs."""
    from scipy.interpolate import CubicSpline
    from scipy.spatial import cKDTree
    q = A(ring, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, s[-1], 900); g = CubicSpline(s, q); C, D = g(t), g(t, 1); N = np.c_[D[:, 1], -D[:, 0]] / np.linalg.norm(D, axis=1)[:, None]; N *= np.sign((N * (C - [0, 0])).sum(1).mean()); tree = cKDTree(C); tilt = np.interp(t, s, np.broadcast_to(tilt, s.shape))
    def gap(p):
        w = p.reshape(-1, 3) * [1, 1, 1]; i = tree.query(np.abs(w[:, [0]]) * [1, 0] + w[:, [2]] * [0, 1])[1]; e = ((np.c_[np.abs(w[:, 0]), w[:, 2]] - C[i]) * N[i]).sum(1) + tilt[i] * (w[:, 1] - y0); return e.reshape(p.shape[:-1])
    P, V = [], []
    for v, p in T[name].items():
        if views and v not in views: continue
        p = A(p); m = A([survey.side_of(K[v], p) if v != "rv" else -1., 1, 1]); d = K[v].sight(p); d = d / np.linalg.norm(d, axis=1)[:, None]; r = np.linalg.norm(K[v].place); x, ok = meet(K[v].place * m, d * m, gap, .25 * r, r + 2.); x = x[ok & True]; P.append(x); V += [v] * len(x)
    P, V = np.vstack(P), A(V); a = t[tree.query(np.c_[np.abs(P[:, 0]), P[:, 2]])[1]]; share = np.sqrt(A([(V == v).sum() for v in V])); w = 1 / share
    for _ in range(12):
        o = np.argsort(a + 1e-9 * np.arange(len(a))); x = a[o] + np.arange(len(a)) * 1e-9; f_ = LSQUnivariateSpline(x, P[o, 1], np.linspace(x[0], x[-1], knots + 2)[1:-1], w[o], k=3); e = P[:, 1] - f_(a); w = 1 / (1 + (e / .006) ** 2) / share
    u = np.linspace(x[0], x[-1], 240); y = f_(u); c = g(u); n = np.stack([np.interp(u, t, N[:, k]) for k in (0, 1)], 1); c = c - n * (np.interp(u, t, tilt) * (y - y0))[:, None]; out = np.c_[c[:, 0], y, c[:, 1]]
    miss = {str(v): round(float(np.median(np.abs(e[V == v]))) * 1000, 1) for v in dict.fromkeys(V)}; print(f"{name:8}", miss, out[::60].round(3).tolist(), out[-1].round(3)); return out, miss
def arch(name, z0, plan, knots, views=None):
    """A wheel arch as a distance from the wheel's middle, on the upright sheet x = plan(z)."""
    P, V = [], []
    for v, p in T[name].items():
        if views and v not in views: continue
        p = A(p); m = A([survey.side_of(K[v], p), 1, 1]); d = K[v].sight(p); d = d / np.linalg.norm(d, axis=1)[:, None]; r = np.linalg.norm(K[v].place); q, ok = meet(K[v].place * m, d * m, lambda w: w[..., 0] - plan(w[..., 2]), .25 * r, r + 1.); P.append(q[ok]); V += [v] * int(ok.sum())
    P, V = np.vstack(P), A(V); a = np.arctan2(P[:, 1] - .355, P[:, 2] - z0); r = np.hypot(P[:, 1] - .355, P[:, 2] - z0); a = np.where(a < -1.6, a + 2 * np.pi, a); ok = (r > .40) & (r < .60) & (a > -.10) & (a < 3.4); a, r, V = a[ok], r[ok], V[ok]; share = np.sqrt(A([(V == v).sum() for v in V])); w = 1 / share
    for _ in range(15):
        o = np.argsort(a + 1e-9 * np.arange(len(a))); x = a[o] + np.arange(len(a)) * 1e-9; g = LSQUnivariateSpline(x, r[o], np.linspace(x[0], x[-1], knots + 2)[1:-1], w[o], k=3); e = r - g(a); w = 1 / (1 + (e / .005) ** 2) / share
    t = np.linspace(x[0], x[-1], 240); c = np.c_[plan(z0 + g(t) * np.cos(t)), .355 + g(t) * np.sin(t), z0 + g(t) * np.cos(t)]; miss = {str(v): round(float(np.median(np.abs(e[V == v]))) * 1000, 1) for v in dict.fromkeys(V)}; print(name, miss, g(t)[::30].round(3).tolist())
    return c[::-1], miss      # from the front foot to the rear one
def wall(name, ring, y0, tilt, views):
    """A line that also climbs, laid on the same wall from each view and averaged along its length."""
    from scipy.interpolate import CubicSpline
    from scipy.ndimage import gaussian_filter1d as calm
    from scipy.spatial import cKDTree
    from vehicles.sheet import resample
    q = A(ring, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, s[-1], 900); g = CubicSpline(s, q); C, D = g(t), g(t, 1); N = np.c_[D[:, 1], -D[:, 0]] / np.linalg.norm(D, axis=1)[:, None]; N *= np.sign((N * C).sum(1).mean()); tree = cKDTree(C); tilt = np.interp(t, s, np.broadcast_to(tilt, s.shape)); G = []
    def gap(p): w = p.reshape(-1, 3); i = tree.query(np.c_[np.abs(w[:, 0]), w[:, 2]])[1]; return (((np.c_[np.abs(w[:, 0]), w[:, 2]] - C[i]) * N[i]).sum(1) + tilt[i] * (w[:, 1] - y0)).reshape(p.shape[:-1])
    for v in views:
        p = A(T[name][v]); m = A([survey.side_of(K[v], p) if v != "rv" else -1., 1, 1]); d = K[v].sight(p); d = d / np.linalg.norm(d, axis=1)[:, None]; r = np.linalg.norm(K[v].place); x, ok = meet(K[v].place * m, d * m, gap, .25 * r, r + 2.); G.append(resample(x[ok], 900))
    ref = resample(G[0][G[0][:, 0] > .02], 240); near = [q[cKDTree(q).query(ref)[1]] for q in G]; ok = [np.linalg.norm(q - ref, axis=1)[:, None] < .03 for q in near]; c = calm(sum(q * k for q, k in zip(near, ok)) / sum(ok), 3, axis=0, mode="nearest")
    miss = {v: round(float(np.median(np.linalg.norm(q - c, axis=1)[k[:, 0]])) * 1000, 1) if k.any() else None for v, q, k in zip(views, near, ok)}; print(f"{name:8}", miss, c[::60].round(3).tolist(), c[-1].round(3)); return c, miss
FRONT = [(.912, -1.50), (.900, -1.63), (.872, -1.745), (.820, -1.870), (.744, -2.012), (.640, -2.140), (.515, -2.240), (.400, -2.288), (.200, -2.312), (0, -2.322)]      # at the strip under the headlamp
CLAD = [(.905, -1.62), (.893, -1.75), (.868, -1.868), (.800, -1.985), (.700, -2.085), (.600, -2.165), (.515, -2.225), (.400, -2.272), (.200, -2.298), (0, -2.308)]       # at the foot of the paint
LAMPS = [(.862, 1.45), (.848, 1.60), (.826, 1.71), (.800, 1.84), (.760, 1.955), (.705, 2.045), (.640, 2.095), (.540, 2.132), (.443, 2.157), (.200, 2.200), (0, 2.217)]
TAIL = [(.900, 1.60), (.882, 1.75), (.850, 1.87), (.790, 1.98), (.720, 2.060), (.655, 2.112), (.550, 2.165), (.335, 2.228), (.150, 2.256), (0, 2.262)]                    # at the tailgate's foot
BUMP = [(.905, 1.62), (.890, 1.78), (.849, 1.917), (.760, 2.030), (.636, 2.120), (.444, 2.195), (.200, 2.236), (0, 2.246)]                                                # at the reflectors
if __name__ == "__main__":
    out = dict(
        arch_f=arch("arch_f", -1.35, even((-1.84, .880), (-1.65, .902), (-1.35, .914), (-1.05, .908), (-.85, .890)), 6), arch_r=arch("arch_r", 1.35, even((.85, .893), (1.05, .908), (1.35, .912), (1.65, .895), (1.84, .866)), 6),
        hl_low=round_("hl_low", FRONT, .78, [.10, .12, .18, .30, .40, .5, .5, .5, .5, .5], 9), gate_lo=wall("gate_lo", TAIL, .78, [.05, .05, .08, .10, .12, .12, .06, 0, 0, 0], ("uk2", "jp2", "ge2", "rv")), vee=round_("vee", FRONT, .78, [-.1] * 6 + [.04] * 4, 7), clad_f=round_("clad_f", CLAD, .42, -.10, 9), clad_r=round_("clad_r", BUMP, .48, 0., 7),
        tl_top=round_("tl_top", LAMPS, 1.12, .25, 6), tl_low=round_("tl_low", LAMPS, 1.12, .25, 9), qs=round_("qs", TAIL, .85, .15, 5),
        ditch=run("ditch", 2, 0, even((-.19, .552), (.1, .583), (.5, .603), (1.0, .610), (1.553, .599)), 4, (-.19, 1.553)),
        ws_top=run("ws_top", 0, 2, lambda x: -.292 + .345 * x * x, 2, (0, .55)), lid=run("lid", 0, 2, lambda x: 2.222 - .32 * x * x, 2, (0, .443)),
        brow=run("brow", 0, 2, lambda x: -2.335 + .30 * x * x, 5, (0, .56)), spoil=run("spoil", 0, 2, lambda x: 1.842 - .55 * np.abs(x) ** 2.6 - 6 * np.maximum(np.abs(x) - .5, 0) ** 1.8, 5, (0, .605)))
    # Every camera looks along the bonnet's seam: the plan is the one with which three cars agree best, and the two stretches meet at the lamp.
    a = run("bonnet", 2, 0, even((-1.90, .755), (-1.70, .690), (-1.45, .630), (-1.10, .612), (-.80, .600)), 6, (-1.89, -.795)); b = run("bonnet", 0, 2, lambda x: -2.250 + .35 * x * x + 1.9 * np.maximum(np.abs(x) - .45, 0) ** 2, 6, (0, .745))
    from vehicles.sheet import resample
    out["bonnet"] = (calm_(resample(np.vstack([a[0][::-1], b[0][::-1]]), 240), 2), {v: [a[1].get(v), b[1].get(v)] for v in {**a[1], **b[1]}}); p0, p1 = out["ditch"][0][-1], np.array([.613, 1.492, 1.513])
    out["gate_a"] = (resample(np.array([p0, [.616, 1.560, 1.546], [.620, 1.530, 1.531], p1]), 240), {"by": "its solved ends"})
    for n, (c, miss) in out.items(): L[n] = dict(at=np.round(c, 5).tolist(), miss=miss)
    f.write_text(json.dumps(L, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
