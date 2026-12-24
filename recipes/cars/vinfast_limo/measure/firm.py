"""Three lines whose depth the photographs do not hold, drawn again with a stiff plan: the roof's ditch, the spoiler's edge, and the tail lamp's upper edge along the plan of its lower one. After lines.py; changes measured/lines.json."""
import json
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as Smooth
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); A = np.array
def run(name, curve, x0, prior, half=False):
    """curve(x) -> places on the right side. half: the traces run over the car's middle. The miss is square to the line, in metres at its distance."""
    def res(x, apart=False):
        out, c = [], curve(x)
        for v, t in T[name].items():
            side = -1. if K[v].place[0] < 0 else 1.; full = np.vstack([c[::-1] * [-side, 1, 1], c * [side, 1, 1]]) if half else c * [side, 1, 1]
            p = K[v].project(full)[0]; t = A(t, float)[np.linspace(0, len(t) - 1, 90).astype(int)]; i = np.clip(cKDTree(p).query(t)[1], 1, len(p) - 2); w = p[i + 1] - p[i - 1]; w /= np.linalg.norm(w, axis=1)[:, None] + 1e-9
            out.append((w[:, 0] * (t - p[i])[:, 1] - w[:, 1] * (t - p[i])[:, 0]) * np.linalg.norm(K[v].place - full[i], axis=1) / K[v].focal)
        return out if apart else np.r_[np.concatenate(out), (x - x0) * prior]
    x = least_squares(res, x0, loss="soft_l1", f_scale=.004).x; miss = {v: round(float(np.median(np.abs(e))) * 1000, 1) for v, e in zip(T[name], res(x, True))}; print(name, miss, {v: round(float(np.percentile(np.abs(e), 90)) * 1000, 1) for v, e in zip(T[name], res(x, True))}, x.round(3)); return curve(x), miss
s = np.linspace(0, 1, 240); z = -.281 + 2.27 * s; kz = np.linspace(0, 1, 9)
# Its rear end is where the tailgate's own line starts, and that is solved well.
ditch = lambda x: np.c_[x[0] * (1 - s) + .545 * s + s * (1 - s) * (x[1] + x[2] * s), Smooth(kz, x[3:])(s), z]
X = .585 * (1 - (1 - s) ** 1.5); kx = [0, .10, .19, .24, .30, .38, .46, .53, .585]; corner = A([.585, 1.523, 2.035])
def spoil(x):
    y = Smooth(kx, [x[3], x[3], x[4], x[5], x[6], x[7], x[8], x[9], corner[1]])(X); r = X / .585; zz = lambda r: x[0] + x[1] * r ** 2 + x[2] * r ** 4; return np.c_[X, y, zz(r) + (corner[2] - zz(1.)) * r ** 10]
low = A(json.loads((HERE / "measured/lines.json").read_text())["tl_low"]["at"]); low = low[low[:, 0] > .30]; low = np.vstack([[(0, 0, 2.392), (.15, 0, 2.389)], low]); q = np.r_[0, np.cumsum(np.hypot(*np.diff(low[:, [0, 2]], axis=0).T))]; t = np.linspace(0, q[-1], 240)
plan = np.stack([Smooth(q[::6].tolist() + [q[-1]] if (len(q) - 1) % 6 else q[::6], np.r_[low[::6, k], low[-1:, k]] if (len(q) - 1) % 6 else low[::6, k])(t) for k in (0, 2)], 1); from scipy.ndimage import gaussian_filter1d as calm
plan = calm(plan, 6, axis=0, mode="nearest"); out_ = np.gradient(plan, axis=0); out_ = np.c_[out_[:, 1], -out_[:, 0]] / np.linalg.norm(out_, axis=1)[:, None]; ky = [0, .3, .55, .72, .82, .89, .93, .965, 1]
def lamp(x): p = plan + out_ * (np.interp(s, [0, .5, .8, .95, 1], [x[0], x[0], x[1], x[2], 0]))[:, None]; return np.c_[p[:, 0], Smooth(ky, x[3:])(s), p[:, 1]]
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text())
    for name, c, x0, w, half in (("ditch", ditch, A([.55, 0, 0, 1.54, 1.61, 1.64, 1.65, 1.655, 1.655, 1.65, 1.64, 1.591]), A([.05, .05, .05] + [.003] * 8 + [.05]), False), ("spoil", spoil, A([2.17, 0, -.05, 1.568, 1.57, 1.585, 1.59, 1.585, 1.57, 1.55]), A([.03, .05, .05] + [.01] * 7), True), ("tl_top", lamp, A([.022, .010, .008, 1.132, 1.130, 1.128, 1.126, 1.128, 1.130, 1.128, 1.11, 1.068]), A([.3, 3, 3] + [.002] * 8 + [.2]), True)):
        p, miss = run(name, c, x0, w, half); out[name] = dict(at=np.round(p, 5).tolist(), miss=miss); print(p[::30].round(3).tolist())
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
