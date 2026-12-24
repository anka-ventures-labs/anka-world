"""Cameras and marks together, as photos.solve, but a cropped photograph may have its lens axis beside its middle.
ba.py SMALL.json OUT_FOLDER. SMALL: {view: {"size": [w, h]}}. Writes cameras.json (axis: how far the lens axis lies from the
middle, in pixels) and points.json, and prints what misses."""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0, str(Path(__file__).resolve().parent))
from marks import marks
M = marks()
SIZE = {k: v["size"] for k, v in json.load(open(sys.argv[1])).items()}
OUT = Path(sys.argv[2])
WB, WIDE = 2.730, 1.834
views = sorted({v for m in M.values() for v in m})
F0 = dict(front=5800, fl=5800, right=5800, fr=5800, fl4=5800, rear=5800, g68=3307, g77=3733, g572=3733, g575=3733, han=1800, red=1280)
CROP = dict(fr=.06, g68=.06, g77=.06, g572=.06, g575=.06, g577=.06, han=.12, fl4=.06)      # cut by their authors: the lens axis is free
# rough places: from the side view for what is on the side, from the front and rear views for the ends
X = dict(belt0=.80, belt1=.84, belt2=.80, top1=.62, dtip=.66, dtop=.66, ab_low=.90, ab_bot=.89, a_low=.89, a_bot=.89, rd_arch=.90, q_arch=.88, bar_r=.80, hr0=.92, hr1=.92, hf0=.92, hf1=.92, wc_r=.86, wc_f=.86, iwc_r=.86, iwc_f=.86, q_low=.85, f_arch=.88, bar_f=.80, hd_c=.80, f_low=.88)
R0 = {}
for n, m in M.items():
    b = n[:-1] if n[-1] in "LR" else n; s = -1 if n[-1] == "L" else 1
    if b in X:
        r = M.get(b + "R") or M.get("i" + b + "R")
        r = r.get("right") or M["i" + b + "R"]["right"]
        R0[n] = [s * X[b], .347 + (1470 - r[1]) / 634, -(r[0] - 1449) / 634]
    elif b == "wsU": R0[n] = [s * .58, 1.46, -.33]
    elif "front" in m:
        x, y = m["front"]; k = 1200 / 1560
        R0[n] = [-(x - 1509) / k * .00103, (1665 - y) / k * .00103, -2.02 if b in ("sf", "gr") else (-1.98 if b in ("hp", "fp") else -.3 if b == "rr" else -2.08)]
    else:
        x, y = m["rear"]; k = 1300 / 1560
        R0[n] = [(x - 1481) / k * .00108, (1725 - y) / k * .00108, {"fin": 1.2, "hb": 1.55, "gl": 1.75}.get(b, 1.95)]
names = list(M); at = {n: i for i, n in enumerate(names)}
P0 = np.array([R0[n] for n in names], float)
obs = [(views.index(v), at[n], *p) for n, m in M.items() for v, p in m.items()]
O = np.array(obs); ov, on, op = O[:, 0].astype(int), O[:, 1].astype(int), O[:, 2:]
sc = np.array([SIZE[v][0] for v in views], float); half = np.array([SIZE[v] for v in views], float) / 2
C0 = []
for i, v in enumerate(views):
    k = ov == i; f = F0.get(v, 3733 if v[0] == "g" else 5800)
    K = np.array([[f, 0, half[i, 0]], [0, f, half[i, 1]], [0, 0, 1.0]])
    ok, r, t = cv2.solvePnP(P0[on[k]], op[k], K, None, flags=cv2.SOLVEPNP_SQPNP)
    ok, r, t = cv2.solvePnP(P0[on[k]], op[k], K, None, r, t, True, flags=cv2.SOLVEPNP_ITERATIVE)
    Rm = Rotation.from_rotvec(r[:, 0]); place = -Rm.inv().apply(t[:, 0]); C0.append(np.r_[r[:, 0], place, np.log(f), 0, 0, 0, 0])
C0 = np.array(C0)
def project(C, i, P):
    q = Rotation.from_rotvec(C[i, :3]).apply(P - C[i, 3:6]); a = q[:, :2] / np.maximum(q[:, 2:], .02); r = (a**2).sum(1, keepdims=True)
    return a * (1 + C[i, 7:8] * r + C[i, 8:9] * r**2) * np.exp(C[i, 6:7]) + half[i] + C[i, 9:11] * sc[i, None], q[:, 2]
free = np.array([CROP.get(v, .003) for v in views])
pairs = [(at[n], at[n[:-1] + "L"]) for n in names if n[-1] == "R" and n[:-1] + "L" in at]
pa = np.array(pairs)
mid = [at[n] for n in ("bfb", "brb", "fin")]
S = 2.0
def res(x):
    C = x[:len(views) * 11].reshape(-1, 11); P = x[len(views) * 11:].reshape(-1, 3)
    q, z = project(C, ov, P[on]); e = (q - op) / (S * sc[ov, None] / 1920)
    return np.concatenate([e.ravel(), ((C[:, 6] - C0[:, 6]) / FS), C[:, 7] / .03, C[:, 8] / .01, (C[:, 9:11] / free[:, None]).ravel(),
        ((P[pa[:, 0]] * [-1, 1, 1] - P[pa[:, 1]]) / .004).ravel(), P[mid, 0] / .003, ((P - P0) / .5).ravel(),
        [(P[at[p + "wc_r" + s]] - P[at[p + "wc_f" + s]])[2] / .001 - WB / .001 for p in ("", "i") for s in "RL"],
        [(P[at["wc_r" + s]] - P[at["wc_f" + s]])[1] / .002 for s in "RL"], [(P[at["wc_r" + s]][2] + P[at["wc_f" + s]][2]) / .002 for s in "RL"], [(P[at["wc_r" + s]][1] - .347) / .002 for s in "RL"]])
FS = np.array([.05 if v in ("red",) else .08 if v[0] == "g" else .5 for v in views])
nC = len(views) * 11
x = np.r_[C0.ravel(), P0.ravel()]
N2 = 2 * len(O)
r0 = res(x); LIN = np.stack([(res(x + 1e-3 * np.eye(1, len(x), j)[0])[N2:] - r0[N2:]) / 1e-3 for j in range(len(x))], 1)     # everything but the pixels is linear


def jac(x):
    """The pixels depend on their own camera and their own mark alone, so one step serves all of each kind."""
    J = np.zeros((N2 + len(LIN), len(x))); J[N2:] = LIN; r = res(x)[:N2].reshape(-1, 2); i = np.arange(len(O))
    for d in range(11):
        h = 1e-6; y = x.copy(); y[d:nC:11] += h; g = (res(y)[:N2].reshape(-1, 2) - r) / h
        for k in (0, 1): J[2 * i + k, ov * 11 + d] = g[:, k]
    for d in range(3):
        h = 1e-6; y = x.copy(); y[nC + d::3] += h; g = (res(y)[:N2].reshape(-1, 2) - r) / h
        for k in (0, 1): J[2 * i + k, nC + on * 3 + d] = g[:, k]
    return J


def settle(x, keep, turns):
    """Levenberg-Marquardt on the normal equations: small, and quick on a busy machine."""
    cost = lambda r: (2 * (np.sqrt(1 + r**2) - 1)).sum(); r = res(x); now = cost(r); lam = 1e-3
    for t in range(turns):
        J = jac(x)[:, :keep]; w = 1 / np.sqrt(1 + r**2); H = J.T @ (w[:, None] * J); g = J.T @ (w * r)
        for _ in range(8):
            y = x.copy(); y[:keep] -= np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-9), g); q = res(y); new = cost(q)
            if new < now: break
            lam *= 5
        else: break
        gain = (now - new) / now; x, r, now, lam = y, q, new, lam / 5
        if gain < 1e-6: break
    print("settled after", t, "at", now); return x


x = settle(x, nC, 60); x = settle(x, len(x), 300)
C = x[:nC].reshape(-1, 11); P = x[nC:].reshape(-1, 3)
q, z = project(C, ov, P[on]); e = np.linalg.norm(q - op, axis=1); mm = e / np.exp(C[ov, 6]) * z * 1000
for i, v in enumerate(views):
    k = np.nonzero(ov == i)[0]; w = sorted(k, key=lambda j: -mm[j])[:6]
    print(f"{v:6s} f35 {np.exp(C[i,6])/sc[i]*36:6.1f} at {np.round(C[i,3:6],2)} axis {np.round(C[i,9:11]*sc[i])} k {C[i,7]:.3f} rms {np.sqrt((mm[k]**2).mean()):.1f} mm:", " ".join(f"{names[on[j]]}={mm[j]:.0f}" for j in w))
print("rms all", np.sqrt((mm**2).mean()), "median", np.median(mm))
OUT.mkdir(exist_ok=True)
json.dump({v: dict(c=C[i, :9].tolist(), size=SIZE[v], axis=(C[i, 9:11] * sc[i]).tolist()) for i, v in enumerate(views)}, open(OUT / "cameras.json", "w"))
json.dump({n: np.round(P[at[n]], 4).tolist() for n in names}, open(OUT / "points.json", "w"))
for n in names:
    if n[-1] != "L": print(f"{n:8s}", np.round(P[at[n]], 3), len(M[n]))
