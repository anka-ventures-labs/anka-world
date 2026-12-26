"""Lines whose depth the photographs do not hold, because every camera looks along them: drawn again on an upright sheet that bends as the solved marks say. Each click's sight line meets the sheet, and a
smooth curve runs through what all views give. After lines.py; changes measured/lines.json."""
import json
import numpy as np
from scipy.interpolate import LSQUnivariateSpline, PchipInterpolator
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); f = HERE / "measured/lines.json"; L = json.loads(f.read_text()); A = np.array
def even(*p, fall=0.):
    """A curve through places; beyond its ends it stays level, or falls by `fall` a metre at its far end."""
    q = A(p, float); g = PchipInterpolator(q[:, 0], q[:, 1]); return lambda x: g(np.clip(x, q[0, 0], q[-1, 0])) - fall * np.maximum(x - q[-1, 0], 0)
def meet(o, d, gap, near, far):
    """Where rays cross the sheet gap(p) = 0 between two distances."""
    t = np.linspace(near, far, 400); g = gap(o + t[:, None, None] * d[None]); s = np.signbit(g[1:]) != np.signbit(g[:-1]); i = s.argmax(0); ok = s.any(0); k = np.arange(len(d)); a, b = g[i, k], g[i + 1, k]
    return o + d * (t[i] + (t[1] - t[0]) * a / (a - b + 1e-12))[:, None], ok
def run(name, along, across, plan, knots, span, half=False, views=None):
    """along: the coordinate that runs with the line, across: the one that plan(along) gives; the third comes out of the photographs. half: the line runs to the car's middle, and views that look over it help."""
    P, V = [], []
    for v, p in T[name].items():
        if views and v not in views: continue
        p = A(p); side = survey.side_of(K[v], p) if v != "b2" else 1.; m = A([side, 1, 1]); d = K[v].sight(p); d = d / np.linalg.norm(d, axis=1)[:, None]; r = np.linalg.norm(K[v].place)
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
        p = A(p); m = A([survey.side_of(K[v], p) if v != "b2" else 1., 1, 1]); d = K[v].sight(p); d = d / np.linalg.norm(d, axis=1)[:, None]; r = np.linalg.norm(K[v].place); x, ok = meet(K[v].place * m, d * m, gap, .25 * r, r + 2.); x = x[ok & True]; P.append(x); V += [v] * len(x)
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
    P, V = np.vstack(P), A(V); a = np.arctan2(P[:, 1] - .295, P[:, 2] - z0); r = np.hypot(P[:, 1] - .295, P[:, 2] - z0); a = np.where(a < -1.6, a + 2 * np.pi, a); ok = (r > .28) & (r < .46) & (a > -.25) & (a < 3.4); a, r, V = a[ok], r[ok], V[ok]; share = np.sqrt(A([(V == v).sum() for v in V])); w = 1 / share
    for _ in range(15):
        o = np.argsort(a + 1e-9 * np.arange(len(a))); x = a[o] + np.arange(len(a)) * 1e-9; g = LSQUnivariateSpline(x, r[o], np.linspace(x[0], x[-1], knots + 2)[1:-1], w[o], k=3); e = r - g(a); w = 1 / (1 + (e / .005) ** 2) / share
    t = np.linspace(x[0], x[-1], 240); c = np.c_[plan(z0 + g(t) * np.cos(t)), .295 + g(t) * np.sin(t), z0 + g(t) * np.cos(t)]; miss = {str(v): round(float(np.median(np.abs(e[V == v]))) * 1000, 1) for v in dict.fromkeys(V)}; print(name, miss, g(t)[::30].round(3).tolist())
    return c[::-1], miss      # from the front foot to the rear one
# the tail at the lamps' height, through the solved corners of the lamps, the boot lid and the maker's sign
LAMPS = [(.805, 1.30), (.790, 1.50), (.775, 1.62), (.764, 1.75), (.745, 1.87), (.695, 1.975), (.600, 2.072), (.45, 2.128), (.279, 2.166), (.12, 2.190), (0, 2.196)]
# the front at the lower edge of the headlamps, and the rear wing over the bumper's seam
HEAD = [(.830, -1.25), (.800, -1.41), (.792, -1.55), (.785, -1.67), (.735, -1.78), (.640, -1.885), (.530, -1.970), (.420, -2.030), (.318, -2.062), (.15, -2.100), (0, -2.115)]
WING = [(.842, 1.25), (.834, 1.42), (.820, 1.50), (.795, 1.65), (.775, 1.745), (.762, 1.85), (.710, 1.95), (.600, 2.06)]
if __name__ == "__main__":
    out = dict(
        arch_f=arch("arch_f", -1.275, even((-1.66, .826), (-1.48, .856), (-1.275, .862), (-1.05, .848), (-.93, .828)), 5), arch_r=arch("arch_r", 1.275, even((.93, .828), (1.05, .842), (1.20, .852), (1.35, .846), (1.47, .826), (1.64, .800)), 5, ("wf", "mr", "br", "xr")),
        hl_low=round_("hl_low", HEAD, .70, [.32] * 4 + [.38, .45, .52, .55, .55, .5, .5], 10), qs=round_("qs", WING, .70, .10, 6),
        tl_top=round_("tl_top", LAMPS, .90, .22, 11), tl_low=round_("tl_low", LAMPS, .90, .22, 9),
        belt=run("belt", 2, 0, even((-.75, .785), (-.55, .780), (-.2, .772), (.24, .756), (.70, .728), (1.0, .708), (1.19, .692), (1.346, .666)), 6, (-.60, 1.35)),
        ditch=run("ditch", 2, 0, even((-.215, .480), (0, .515), (.3, .540), (.65, .550), (.95, .549), (1.187, .541)), 3, (-.215, 1.187), views=("wf", "mf", "mr", "br")),
        rg_top=run("rg_top", 0, 2, lambda x: 1.222 - .125 * x * x, 2, (0, .541), views=("mr", "br")), ws_top=run("ws_top", 0, 2, lambda x: -.250 + .152 * x * x, 2, (0, .480)),
        deck=run("deck", 0, 2, even((0, 2.180), (.2, 2.157), (.4, 2.100), (.5, 2.058), (.605, 1.990)), 3, (0, .56)),
        lip=run("lip", 0, 2, lambda x: -2.165 + .45 * x * x, 2, (0, .53)), lip_low=run("lip_low", 0, 2, lambda x: -2.180 + .45 * x * x, 2, (0, .49)),      # the front end from the published length
        lid=run("lid", 0, 2, lambda x: 2.198 - .40 * x * x, 2, (0, .28)))
    # Over the rear door nobody saw the roof's gap from above: between the stretches that were seen it follows the edge of the windows.
    c, miss = out["ditch"]; keep = (c[:, 2] < -.10) | (c[:, 2] > .86); q = np.vstack([c[keep], [(0, 1.437, .10), (0, 1.445, .38), (0, 1.440, .66)]]); q = q[np.argsort(q[:, 2])]; c[:, 1] = PchipInterpolator(q[:, 2], q[:, 1])(c[:, 2])
    from scipy.ndimage import gaussian_filter1d as calm_; c[:, 1] = calm_(c[:, 1], 9, mode="nearest"); print("ditch", c[::30].round(3).tolist())
    # the boot lid's seam below the lamp turns a corner: laid on the tail's plan as it is, and evened along its length
    P = []
    for v, p in T["bs2"].items():
        p = A(p); m = A([survey.side_of(K[v], p) if v != "b2" else 1., 1, 1]); d = K[v].sight(p); d = d / np.linalg.norm(d, axis=1)[:, None]; q, ok = meet(K[v].place * m, d * m, lambda w: w[..., 2] - TAIL(np.abs(w[..., 0])) + .10 * np.clip(w[..., 1] - .62, 0, 1), 1.5, 9.); P.append((v, q[ok]))
    from vehicles.sheet import resample
    for v, q in P: print("bs2", v, q[0].round(3), q[len(q) // 2].round(3), q[-1].round(3))
    ref = dict(P)["br"]; ref = resample(ref[ref[:, 0] > .02], 240); from scipy.spatial import cKDTree
    near = [resample(q, 600)[cKDTree(resample(q, 600)).query(ref)[1]] for v, q in P]; w = [np.linalg.norm(q - ref, axis=1)[:, None] < .03 for q in near]; C = sum(q * k for q, k in zip(near, w)) / sum(w); from scipy.ndimage import gaussian_filter1d as calm; C = calm(C, 3, axis=0, mode="nearest")
    out["bs2"] = (C, {v: round(float(np.median(np.linalg.norm(q - C, axis=1)[k[:, 0]])) * 1000, 1) if k.any() else None for (v, _), q, k in zip(P, near, w)}); print("bs2", out["bs2"][1], C[::40].round(3).tolist())
    for n, (c, miss) in out.items(): L[n] = dict(at=np.round(c, 5).tolist(), miss=miss)
    f.write_text(json.dumps(L, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
