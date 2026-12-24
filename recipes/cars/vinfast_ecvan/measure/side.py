"""The van's side as one cross-section that is drawn along its length and narrows towards both ends: fitted so that every line, laid on it from one photograph, falls on the same line in the others.
Prints what stands in firm.py as SECTION and PLAN, and the median miss of every line from one view to another in millimetres."""
import json
import numpy as np
from scipy.interpolate import PchipInterpolator as Smooth
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); X = json.loads((HERE / "measured/points.json").read_text()); A = np.array
Y, Z = A([.24, .36, .60, .95, 1.20, 1.42, 1.60, 1.68]), A([-1.35, -.8, 0., .9, 1.4, 1.62, 1.75])
S0, P0 = A([.805, .838, .842, .840, .812, .795, .775, .750]), A([.01, 0, 0, 0, .012, .035, .070])
def surface(q): s, p = Smooth(Y, q[:8], extrapolate=True), Smooth(Z, q[8:], extrapolate=True); return lambda y, z: s(np.clip(y, .2, 1.72)) - p(np.clip(z, -1.6, 1.80))
def lay(view, px, f, near=1.2, n=40):
    """Where sight lines first meet the side; the left side's are mirrored."""
    side = -1. if K[view].place[0] < 0 else 1.; o = K[view].place * [side, 1, 1]; d = K[view].sight(A(px, float)) * [side, 1, 1]; x = np.full(len(d), .82)
    for _ in range(n): p = o + d * ((x - o[0]) / d[:, 0])[:, None]; x = .4 * x + .6 * f(p[:, 1], p[:, 2])
    return p
LINES = [(n, a, b) for n, V in dict(groove=("v0", "v7", "v11"), window=("v0", "v7", "v11"), belt=("v0", "v7", "v11"), sill=("v0", "v7", "v11"), arch_r=("v0", "v7", "v11"), field=("v0", "v7")).items() for a in V for b in V if a != b]
TREE = {(n, v): cKDTree(A(t)) for n, r in T.items() for v, t in r.items()}
def miss(f, n, a, b, m=24):
    t = A(T[n][a]); t = t[np.linspace(4, len(t) - 5, m).astype(int)]; p = lay(a, t, f); q = K[b].project(p * [np.sign(K[b].place[0]), 1, 1])[0]; d, i = TREE[n, b].query(q); far = np.linalg.norm(p * [np.sign(K[b].place[0]), 1, 1] - K[b].place, axis=1)
    return np.where((i > 2) & (i < TREE[n, b].n - 3), d * far / K[b].focal, 0)      # beyond the ends of the other trace nothing is known
def res(q):
    f = surface(q); return np.concatenate([np.minimum(miss(f, *l), .08) for l in LINES] + [(q[:8] - S0) * .1, (q[8:] - P0) * .1, [f(.97, 0.) - .840, q[10] * 1.], np.diff(q[:8], 2) * .1])
if __name__ == "__main__":
    q0 = np.r_[S0, P0]; s = least_squares(res, q0, loss="soft_l1", f_scale=.006, diff_step=2e-4)
    for q in (q0, s.x): f = surface(q); print({f"{n} {a}>{b}": round(float(np.median(miss(f, n, a, b))) * 1000, 1) for n, a, b in LINES})
    print("SECTION", Y.tolist(), s.x[:8].round(3).tolist()); print("PLAN", Z.tolist(), s.x[8:].round(3).tolist())
