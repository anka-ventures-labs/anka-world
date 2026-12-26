"""Cameras and marks together, as tools/vehicles/photos.solve does, but the lens axis of a cropped picture may lie off its middle.
cams.py writes measured/cameras.json ({view: c, size, mid}) and points.json. `mid`: how far the axis is from the picture's middle."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE.parents[2] / "tools"), str(HERE / "measure")]
from vehicles.photos import Camera, _calm
from marks import SIZE, marks
# Focal lengths in pixels: from the picture's own data where it has any (35 mm equivalents), else a start that may drift.
SURE = dict(mint=75 / 36 * 4896 * 1920 / 4110, side=49 / 43.27 * 2404, rear=26 / 43.27 * 2400, left=26 / 43.27 * 2400, anta=26 / 43.27 * 2400)
FOC = {**SURE, "studf": 2600, "studr": 2600, "pink": 1300, "front": 1900, "top": 2300, "autumn": 1500, "plate": 1500}
CROP = {"mint", "studf", "studr", "pink", "front", "top"}
START = dict(mint=((7, 1.5, -7), (0, .8, 0)), rear=((2.6, 1.6, 4), (.2, .8, .3)), side=((-9, 1.5, 0), (0, .8, 0)), studf=((-8, 1.3, -6), (0, .8, 0)), studr=((-8, 1.3, 6), (0, .8, 0)), pink=((-3, 1.7, -5), (-.2, .8, -.3)), front=((0, 1.6, -7), (0, .8, 0)), left=((-1.5, 1.6, -3.8), (-.3, .8, -.5)), anta=((3.4, 1.7, -3.2), (.3, .8, -.2)), top=((-4, 4.5, 3), (0, .7, 0)), autumn=((-3.2, 1.6, -5), (1.2, .6, 0)), plate=((-1.5, 1.7, 6.5), (.2, .4, 0)))
class Cam(Camera):
    def __init__(s, c, size, mid=(0, 0)): super().__init__(c, size); s.mid = np.array(mid, float)
    def project(s, p): q, z = super().project(p); return q + s.mid, z
    def sight(s, p): return super().sight(np.atleast_2d(p) - s.mid)
    def save(s, name=""):
        """`size` is twice the lens axis's place, `page` the picture's own size, as tools/vehicles/look.py wants them; `mid` how far the axis is from the picture's middle."""
        return dict(c=s.c.tolist(), size=(np.array(s.size) + 2 * s.mid).tolist(), page=list(s.size), mid=s.mid.tolist(), photo=name + ".png")
def load(path=HERE / "measured/cameras.json"): return {k: Cam(r["c"], r.get("page", r["size"]), r.get("mid", (0, 0))) for k, r in json.loads(Path(path).read_text()).items()}
LENGTHS = [("wf_l", "wr_l", 2.075), ("wf_r", "wr_r", 2.075), *[("pf_r" + k, "pf_l" + k, .520) for k in "tb"], *[("pf_" + k + "t", "pf_" + k + "b", .110) for k in "rl"], *[("pr_r" + k, "pr_l" + k, .330) for k in "tb"], *[("pr_" + k + "t", "pr_" + k + "b", .165) for k in "rl"]]
def solve(M, old=None, sigma=1.6, even=.004, loose=()):
    names = list(M); at = {n: i for i, n in enumerate(names)}
    order = [v for v in FOC if sum(v in m["seen"] for m in M.values()) >= 6]
    X0 = np.array([m["at"] for m in M.values()], float)
    idx = {v: np.array([at[n] for n, m in M.items() if v in m["seen"]]) for v in order}
    px = {v: np.array([m["seen"][v] for m in M.values() if v in m["seen"]], float) for v in order}
    C0 = np.array([np.r_[old[v].c, old[v].mid / 1000] if old and v in old else np.r_[Camera.rough(*START[v], FOC[v], SIZE[v]).c, 0, 0] for v in order])
    nc = len(order)
    pairs = [(at[n], at[n[:-1] + "r"]) for n in names if n.endswith("_l") and n[:-1] + "r" in at]
    mid = [at[n] for n in ("vf", "vr")]
    def res(p):
        X = p[11 * nc:].reshape(-1, 3); r = []
        for v, c in zip(order, p[:11 * nc].reshape(-1, 11)):
            q, z = Cam(c[:9], SIZE[v], c[9:] * 1000).project(X[idx[v]])
            r += [_calm((q - px[v]) / (sigma * SIZE[v][0] / 1500)).ravel(), np.minimum(z - .05, 0) * 100]
            r += [[(c[6] - np.log(FOC[v])) / (.04 if v in SURE else .3)], c[7:9] / [.05, .02] if v in SURE else c[7:9] / [.01, .004], c[9:] / (.15 if v in CROP else .012)]
        for a, b in pairs: r.append((X[a] * [-1, 1, 1] - X[b]) / even)
        for a in mid: r.append([X[a, 0] / .002])
        for a, b, d in LENGTHS:
            if a in at and b in at: r.append([(np.linalg.norm(X[at[a]] - X[at[b]]) - d) / (.001 if a[0] == "w" else .003)])
        for n in ("wf_l", "wr_l"): r.append([(X[at[n], 1] - .325) / .01, (abs(X[at[n], 2]) - 1.0375) / .001])
        r.append(((X - X0) / .5).ravel())
        return np.concatenate([np.ravel(q) for q in r])
    p = np.r_[C0.ravel(), X0.ravel()]; n = 11 * nc
    if not old:
        for v, k in zip(order, range(nc)):
            f = lambda c: res(np.r_[p[:11 * k], c, p[11 * (k + 1):]])
            p[11 * k:11 * (k + 1)] = least_squares(f, p[11 * k:11 * (k + 1)], x_scale="jac", max_nfev=200).x
    base = res(p); S = np.zeros((len(base), len(p)), np.int8)
    for j in range(len(p)): q = p.copy(); q[j] += 1e-4; S[res(q) != base, j] = 1
    from scipy.sparse import csr_matrix
    for _ in range(3): p = least_squares(res, p, x_scale="jac", jac_sparsity=csr_matrix(S), max_nfev=200).x
    K = {v: Cam(c[:9], SIZE[v], c[9:] * 1000) for v, c in zip(order, p[:n].reshape(-1, 11))}; X = p[n:].reshape(-1, 3)
    miss = {v: {names[i]: float(d) for i, d in zip(idx[v], np.linalg.norm(K[v].project(X[idx[v]])[0] - px[v], axis=1))} for v in order}
    return K, dict(zip(names, X)), miss
if __name__ == "__main__":
    M = marks(); old = load() if "old" in sys.argv else None
    K, X, miss = solve(M, old)
    for v, m in miss.items():
        mm = {n: d / K[v].focal * float(np.linalg.norm(K[v].place - X[n])) * 1000 for n, d in m.items()}
        print(f"{v:6} at {K[v].place.round(2)} f {K[v].focal:.0f} k {K[v].c[7:9].round(3)} mid {K[v].mid.round()} median {np.median(list(mm.values())):.1f} mm worst", [(n, round(d, 1)) for n, d in sorted(mm.items(), key=lambda a: -a[1])[:6]])
    for n, x in X.items():
        if not n.endswith("_r") or n[:-1] + "l" not in X: print(n, x.round(3), len(M[n]["seen"]) + len(M.get(n[:-1] + "r", dict(seen=()))["seen"]) * n.endswith("_l"), end="; ")
    (HERE / "measured/cameras.json").write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
