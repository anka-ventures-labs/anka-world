"""Where every picture was taken from: drawings and photographs solved together with the marks, with a free middle for drawings, which are cut out of
a larger window. photos.solve does the same for photographs whose middle is known.  python ba.py writes measured/cameras.json and points.json."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3] / "tools")]
from vehicles.photos import Camera
import marks_cad
try: import marks_photo
except ImportError: marks_photo = None
OUT = HERE.parent / "measured"
WB = 2.6108
ASPECT = dict(T=.05, Q=.01, R=.01, F=.01)
marks = {k: (np.array(p, float), dict(v)) for k, (p, v) in marks_cad.M.items()}
view = {}
d = 25.0
for v, at, to in (("S", (d, .8, 0), (0, .8, 0)), ("F", (0, .8, -d), (0, .8, 0)), ("R", (0, .8, d), (0, .8, 0)), ("T", (0, d, 0.01), (0, 0, 0)), ("Q", (d * .5, d * .5, d * .75), (0, .8, 0))):
    k = dict(S=568, F=425, R=391, T=424, Q=400)[v]
    c = Camera.rough(at, to, k * d, marks_cad.SIZE[v])
    if v == "T":
        from scipy.spatial.transform import Rotation
        # forward to the picture's left, the right side up
        c.c[:3] = Rotation.from_matrix(np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0.]])).as_rotvec()
    w, h = marks_cad.SIZE[v]
    view[v] = dict(c=c.c[:7], pp=(w / 2, h / 2), size=(w, h), cad=True, sig=1.2, sf=0.6, spp=(0.5 if v == "Q" else 0.12) * w)
if marks_photo:
    for v, r in marks_photo.V.items():
        c = Camera.rough(r["at"], r["to"], r["f"], r["size"])
        view[v] = dict(c=c.c[:7], pp=(r["size"][0] / 2, r["size"][1] / 2), size=r["size"], picture=r.get("picture", r["size"]), cad=r.get("cad", False), sig=r.get("sig", 1.5 * r["size"][0] / 1500), sf=r.get("sf", 0.12), spp=r.get("spp", 0.004) * r["size"][0], file=r["file"], prior=dict(at=r["at"]))
    for k, (p, m) in marks_photo.M.items():
        if k in marks: marks[k][1].update(m)
        else: marks[k] = (np.array(p, float), dict(m))
    assert all(np.size(p) == 3 for p, _ in marks.values()), [k for k, (p, _) in marks.items() if np.size(p) != 3]
names, order = list(marks), list(view)
at = {n: i for i, n in enumerate(names)}
P = 12                                              # turn 3, place 3, log focal, middle 2, distortion 2, how much wider than high its pixels are
obs = [(order.index(v), at[n], *q) for n, (_, m) in marks.items() for v, q in m.items() if v in view]
vi, pi = np.array([o[0] for o in obs]), np.array([o[1] for o in obs])
px = np.array([o[2:] for o in obs], float)
start = np.array([marks[n][0] for n in names])
nc = P * len(order)
x0 = np.concatenate([np.r_[view[v]["c"], view[v]["pp"], 0, 0, 0] for v in order] + [start.ravel()])
sig = np.array([view[v]["sig"] for v in order])[vi]
from scipy.spatial.transform import Rotation


def project(C, X):
    q = Rotation.from_rotvec(C[:, :3]).apply(X - C[:, 3:6])
    a = q[:, :2] / np.maximum(q[:, 2:], .05)
    r = (a**2).sum(1, keepdims=True)
    return a * (1 + C[:, 9:10] * r + C[:, 10:11] * r**2) * np.exp(C[:, 6:7]) * np.c_[np.exp(C[:, 11]), np.exp(-C[:, 11])] + C[:, 7:9]


def residual(x, calm=True):
    C, X = x[:nc].reshape(-1, P), x[nc:].reshape(-1, 3)
    e = (project(C[vi], X[pi]) - px) / sig[:, None]
    if not calm: return e * sig[:, None]
    n = np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
    r = [(e / n * np.sqrt(np.log1p(n**2 / 9) * 9)).ravel()]
    for i, v in enumerate(order):
        w = view[v]
        r.append([(C[i, 6] - w["c"][6]) / w["sf"], (C[i, 7] - w["pp"][0]) / w["spp"], (C[i, 8] - w["pp"][1]) / w["spp"], C[i, 9] / (1e-5 if w["cad"] else .04), C[i, 10] / (1e-5 if w["cad"] else .01), C[i, 11] / (ASPECT.get(v, 1e-5))])
    for n, i in at.items():
        if n.endswith("L") and n[:-1] in at: r.append((X[i] * [-1, 1, 1] - X[at[n[:-1]]]) / .003)
        if n.endswith("C") and n != "spC" and n != "tlC" and n != "seamC": r.append([X[i, 0] / .002])
    h = lambda a, b, k: X[at[a], k] - X[at[b], k]
    r.append([(h("hub_r", "hub_f", 2) - WB) / .001, (X[at["hub_r"], 2] + X[at["hub_f"], 2]) / .001, h("hub_r", "hub_f", 1) / .003, (X[at["hub_f"], 0] - .85) / .02, (X[at["hub_r"], 0] - .85) / .02, (h("endrC", "endfC", 2) - 4.300) / .004])
    r.append([X[at[c], 1] / .003 for c in ("con_f", "con_r")])
    r.append([h("con_f", "hub_f", 2) / .003, h("con_r", "hub_r", 2) / .003, h("low_f", "hub_f", 2) / .003, h("low_r", "hub_r", 2) / .003])
    r.append(((X - start) / .4).ravel())
    return np.concatenate([np.ravel(q) for q in r])


m = len(residual(x0))
S = np.zeros((m, len(x0)), bool)
# which number moves which miss, by trying: marks of one column in ten at a time would be neater, this is short
rng = np.random.default_rng(1)
base = residual(x0 + 1e-3 * rng.normal(size=len(x0)))
for j in range(len(x0)):
    y = x0 + 0; y += 1e-3 * np.random.default_rng(1).normal(size=len(x0)); y[j] += 1e-4
    S[:, j] = residual(y) != base
x = x0.copy()
for _ in range(2):
    f = lambda c: residual(np.r_[c, x[nc:]])
    x[:nc] = least_squares(f, x[:nc], x_scale="jac", jac_sparsity=S[:, :nc], max_nfev=60).x
    x = least_squares(residual, x, x_scale="jac", jac_sparsity=S, max_nfev=150).x
C, X = x[:nc].reshape(-1, P), x[nc:].reshape(-1, 3)
miss = np.linalg.norm(residual(x, False).reshape(-1, 2), axis=1)
cams = {}
for i, v in enumerate(order):
    k = vi == i
    dist = np.linalg.norm(C[i, 3:6] - [0, .8, 0])
    mm = miss[k] / np.exp(C[i, 6]) * dist * 1000
    print(v, "rms px %.2f wide %.4f  mm %.1f  distance %.1f  focal %.0f middle %s" % (np.sqrt((miss[k]**2).mean()), C[i, 11], np.sqrt((mm**2).mean()), dist, np.exp(C[i, 6]), C[i, 7:9].round()), {names[pi[j]]: round(float(miss[j]), 1) for j in np.nonzero(k)[0] if miss[j] > 2.2 * sig[j]})
    cams[v] = dict(c=[*C[i, :7].tolist(), *C[i, 9:11].tolist()], wide=float(C[i, 11]), size=(2 * C[i, 7:9]).tolist(), photo=view[v].get("file", marks_cad.FILE.get(v)), picture=view[v].get("picture", view[v]["size"]))
(OUT / "cameras.json").write_text(json.dumps(cams, indent=1))
(OUT / "points.json").write_text(json.dumps({n: X[i].round(4).tolist() for n, i in at.items()}, indent=0))
if __name__ == "__main__":
    for n in names: print(n, X[at[n]].round(3), end=" | ")
