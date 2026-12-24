"""A car measured in photographs, from clicks to lines in space. photos.py holds the camera; this adds what a whole survey needs:

    K, X, miss = solve(marks, plan)          cameras and corners together. A lens axis may lie off the middle, as in a cropped picture
    snap(image, clicks, kind, reach)         a roughly clicked line, pulled onto the edge that is there
    at, miss = fit(K, traces, rough)         one line in space through its traces in several photographs, as the car's right side
    piece(image, x0, y0, x1, y1, scale)      an enlarged piece with a grid that carries the photograph's own pixels, to click on

Metres, x right, y up, -z forward, the middle between the axles on the ground at 0. Mark names: _r the car's right, _l its left, without either on the
centre plane. recipes/cars/vinfast_limo/measure shows how a recipe uses it."""

import json
from pathlib import Path

import cv2
import numpy as np
from scipy.interpolate import BSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.optimize import least_squares
from scipy.sparse import csr_matrix

from .photos import Camera, _calm


class Cam(Camera):
    """A camera whose axis lies `mid` pixels from the picture's middle."""

    def __init__(s, c, size, mid=(0, 0)):
        super().__init__(c, size)
        s.mid = np.array(mid, float)

    def project(s, p):
        q, z = super().project(p)
        return q + s.mid, z

    def sight(s, p):
        return super().sight(np.atleast_2d(p) - s.mid)

    def save(s, name=""):
        """`size` is twice the axis's place and `page` the picture's own size, as look.py wants them."""
        return dict(c=s.c.tolist(), size=(np.array(s.size) + 2 * s.mid).tolist(), page=list(s.size), mid=s.mid.tolist(), photo=name + ".png")


def load(path):
    return {k: Cam(r["c"], r.get("page", r["size"]), r.get("mid", (0, 0))) for k, r in json.loads(Path(path).read_text()).items()}


def solve(marks, views, lengths=(), held=(), old=None, sigma=1.6, even=0.004, rounds=3):
    """marks {name: {"at": rough place, "seen": {view: pixels}}}.
    views {view: dict(size, focal in pixels, at, to, sure=the picture itself says its focal length, cropped=False)}.
    lengths [(name, name, metres, by how much it may miss)]. held [(name, axis, metres, by how much)].
    Returns the cameras, the places and by how many pixels each mark is missed in each view."""
    names, order = list(marks), [v for v in views if sum(v in m["seen"] for m in marks.values()) >= 6]
    at = {n: i for i, n in enumerate(names)}
    X0 = np.array([m["at"] for m in marks.values()], float)
    idx = {v: np.array([at[n] for n, m in marks.items() if v in m["seen"]]) for v in order}
    px = {v: np.array([m["seen"][v] for m in marks.values() if v in m["seen"]], float) for v in order}
    first = lambda v: np.r_[Camera.rough(views[v]["at"], views[v]["to"], views[v]["focal"], views[v]["size"]).c, 0, 0]
    C0 = np.array([np.r_[old[v].c, old[v].mid / 1000] if old and v in old else first(v) for v in order])
    nc, pairs = len(order), [(at[n], at[n[:-1] + "r"]) for n in names if n.endswith("_l") and n[:-1] + "r" in at]
    middle = [at[n] for n in names if n[-2:] not in ("_l", "_r")]

    def residual(p):
        X, r = p[11 * nc :].reshape(-1, 3), []
        for v, c in zip(order, p[: 11 * nc].reshape(-1, 11)):
            w = views[v]
            q, z = Cam(c[:9], w["size"], c[9:] * 1000).project(X[idx[v]])
            r += [_calm((q - px[v]) / (sigma * w["size"][0] / 1500)).ravel(), np.minimum(z - 0.05, 0) * 100]
            r += [[(c[6] - np.log(w["focal"])) / (0.04 if w.get("sure") else 0.3)], c[7:9] / ([0.05, 0.02] if w.get("sure") else [0.01, 0.004]), c[9:] / (0.15 if w.get("cropped") else 0.012)]
        r += [(X[a] * [-1, 1, 1] - X[b]) / even for a, b in pairs] + [[X[a, 0] / 0.002] for a in middle]
        r += [[(np.linalg.norm(X[at[a]] - X[at[b]]) - d) / e] for a, b, d, e in lengths if a in at and b in at]
        r += [[(X[at[n], k] - d) / e] for n, k, d, e in held if n in at] + [((X - X0) / 0.5).ravel()]
        return np.concatenate([np.ravel(q) for q in r])

    p, n = np.r_[C0.ravel(), X0.ravel()], 11 * nc
    for v, k in zip(order, range(nc)):
        if old and v in old:
            continue
        f = lambda c: residual(np.r_[p[: 11 * k], c, p[11 * (k + 1) :]])
        p[11 * k : 11 * (k + 1)] = least_squares(f, p[11 * k : 11 * (k + 1)], x_scale="jac", max_nfev=200).x
    base = residual(p)
    S = np.zeros((len(base), len(p)), np.int8)
    for j in range(len(p)):
        q = p.copy()
        q[j] += 1e-4
        S[residual(q) != base, j] = 1
    for _ in range(rounds):
        p = least_squares(residual, p, x_scale="jac", jac_sparsity=csr_matrix(S), max_nfev=200).x
    K = {v: Cam(c[:9], views[v]["size"], c[9:] * 1000) for v, c in zip(order, p[:n].reshape(-1, 11))}
    X = p[n:].reshape(-1, 3)
    miss = {v: {names[i]: float(d) for i, d in zip(idx[v], np.linalg.norm(K[v].project(X[idx[v]])[0] - px[v], axis=1))} for v in order}
    return K, dict(zip(names, X)), miss


def told(K, X, miss, worst=6):
    """Prints how far each view misses, in millimetres at the car."""
    for v, m in miss.items():
        mm = {n: d / K[v].focal * float(np.linalg.norm(K[v].place - X[n])) * 1000 for n, d in m.items()}
        print(f"{v:6} at {K[v].place.round(2)} f {K[v].focal:.0f} k {K[v].c[7:9].round(3)} mid {K[v].mid.round()} median {np.median(list(mm.values())):.1f} mm worst", [(n, round(d, 1)) for n, d in sorted(mm.items(), key=lambda a: -a[1])[:worst]])


def snap(image, clicks, kind="edge", reach=5, step=3.0, bend=1.0):
    """Clicks on a line, pulled within `reach` pixels onto the edge (or, kind "dark", onto the dark gap) that is there."""
    p = np.array(clicks, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    k = np.r_[True, np.diff(s) > 1e-6]
    P = PchipInterpolator(s[k], p[k])(np.linspace(0, s[-1], max(8, int(s[-1] / step))))
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    N = np.c_[t[:, 1], -t[:, 0]]
    g = cv2.GaussianBlur(image, (0, 0), 0.8).astype(np.float32)
    o = np.arange(-reach - 4, reach + 4.01, 0.25)
    Q = P[:, None] + o[None, :, None] * N[:, None]
    G = gaussian_filter1d(np.stack([map_coordinates(g[..., c], [Q[..., 1], Q[..., 0]], order=1, mode="nearest") for c in range(3)], -1), 1.5, axis=0)
    if kind == "dark":
        c = gaussian_filter1d(G.mean(-1), 2, axis=1)
        R = np.minimum(np.roll(c, 9, 1), np.roll(c, -9, 1)) - c
    else:
        R = np.linalg.norm(gaussian_filter1d(G, 3.0, axis=1, order=1), axis=-1)
    keep = np.abs(o) <= reach
    R, oo = R[:, keep], o[keep]
    C = -R / (np.percentile(R, 97) + 1e-3) + (oo / reach) ** 2 * 0.3
    n = len(oo)
    d = np.abs(np.arange(n)[:, None] - np.arange(n))
    turn = np.where(d <= 4, bend * 0.05 * d**2, 1e6)
    total, back = C[0].copy(), []
    for r in C[1:]:
        q = total[None] + turn
        b = q.argmin(1)
        back.append(b)
        total = q[np.arange(n), b] + r
    i = [int(total.argmin())]
    for b in back[::-1]:
        i.append(int(b[i[-1]]))
    return P + gaussian_filter1d(oo[np.array(i[::-1])], 1.2, mode="nearest")[:, None] * N


def side_of(cam, p, across=False):
    """Which side of the car a trace starts on: the camera's, or for a view from straight ahead or behind, `across`, where it is clicked."""
    return float(np.sign(cam.sight(p[0])[0, 0] * np.sign(cam.sight(p[0])[0, 2]) * -np.sign(cam.place[2]))) if across else float(np.sign(cam.place[0]))


def flat(cam, trace, axis, at, side=1.0, most=24):
    """A trace on a plane of the car, as the right side: where fit() starts from."""
    p = np.array(trace, float)
    d, o = cam.sight(p), cam.place
    k = (at * (side if axis == 0 else 1) - o[axis]) / d[:, axis]
    return (o + d * k[:, None])[:: max(1, len(p) // most)] * [side, 1, 1]


def fit(K, traces, rough, sides={}, knots=12, n=240, stiff=0.02, rounds=40):
    """One line in space. traces {view: pixels}, sides {view: +1 or -1} which side of the car that view shows. Every click pulls the line
    square to itself in its picture. Returns n places on the right side, and the miss of each view in metres."""
    t = np.r_[[0] * 3, np.linspace(0, 1, knots - 2), [1] * 3]
    B = BSpline(t, np.eye(knots), 3)(np.linspace(0, 1, n))
    r = np.array(rough, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]
    q = np.linalg.lstsq(B, np.stack([np.interp(np.linspace(0, s[-1], n), s, r[:, i]) for i in range(3)], 1), rcond=None)[0]
    q0 = q.copy()
    D, E = np.diff(np.eye(knots), 3, axis=0), np.diff(np.eye(knots), 1, axis=0)
    tr = {v: (np.array(p, float), sides.get(v, side_of(K[v], p))) for v, p in traces.items()}
    see = lambda v, X, side: K[v].project(X * [side, 1, 1])[0]
    for turn in range(rounds):
        A, b, miss, C = [], [], {}, B @ q
        for v, (p, side) in tr.items():
            c = see(v, C, side)
            mm = np.linalg.norm(K[v].place - C.mean(0) * [side, 1, 1]) / K[v].focal
            if turn == 0 and np.linalg.norm(c[0] - p[0]) + np.linalg.norm(c[-1] - p[-1]) > np.linalg.norm(c[0] - p[-1]) + np.linalg.norm(c[-1] - p[0]):
                p = p[::-1]
                tr[v] = (p, side)
            d = np.linalg.norm(p[:, None] - c[None], axis=2)
            i = np.clip(np.maximum.accumulate(d.argmin(1)) if turn > 3 else d.argmin(1), 1, n - 2)
            T = c[i + 1] - c[i - 1]
            T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
            N = np.c_[-T[:, 1], T[:, 0]]
            e = ((p - c[i]) * N).sum(1) * mm
            w = 1 / (1 + (e / (0.03 if turn < 8 else 0.006)) ** 2) * (np.abs(((p - c[i]) * T).sum(1)) * mm <= 0.02)
            J = np.stack([(see(v, C[i] + h * 1e-4, side) - c[i]) / 1e-4 for h in np.eye(3)], 1)
            a = (J * N[:, None]).sum(2) * mm
            W = np.sqrt(w)[:, None] / np.sqrt(len(p)) * 8
            A.append((a[:, :, None] * B[i][:, None, :]).reshape(len(p), -1) * W)
            b.append(e * W[:, 0])
            miss[v] = float(np.sqrt((w * e**2).sum() / max(w.sum(), 1)))
        k = stiff if turn > 5 else 0.3
        for ax in range(3):
            for M, wt, now in ((D, k, D @ q[:, ax]), (E[1:] - E[:-1], k * 0.1, (E[1:] - E[:-1]) @ q[:, ax]), (np.eye(knots) * 0.02, 1, 0.02 * (q - q0)[:, ax]), (np.eye(knots)[[0, -1]] * 0.1, 1, 0.1 * (q - q0)[[0, -1], ax])):
                Z = np.zeros((len(M), 3 * knots))
                Z[:, ax * knots : (ax + 1) * knots] = M * wt
                A.append(Z)
                b.append(-now * wt)
        x = np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)[0]
        q = q + np.clip(x.reshape(3, knots).T, -0.05, 0.05)
    return B @ q, miss


def piece(image, x0, y0, x1, y1, s=1.0, grid=50, lines=()):
    """An enlarged piece with a grid in the photograph's own pixels. lines: [(points, colour)] drawn over it."""
    out = cv2.warpAffine(image, np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), (int((x1 - x0) * s), int((y1 - y0) * s)), flags=cv2.INTER_CUBIC if s >= 1 else cv2.INTER_AREA)
    pale = out.copy()
    ticks = [(k, int((g - o) * s), g) for k, o, e in ((0, x0, x1), (1, y0, y1)) for g in range(int(np.ceil(o / grid)) * grid, int(e), grid)]
    for k, a, _ in ticks:
        cv2.line(pale, (a, 0) if k == 0 else (0, a), (a, out.shape[0]) if k == 0 else (out.shape[1], a), (0, 255, 255), 1)
    out = cv2.addWeighted(pale, 0.4, out, 0.6, 0)
    for k, a, g in ticks:
        for c in (2, out.shape[1 - k] // 2 if k else out.shape[0] // 2):
            at = (a + 2, c + 9) if k == 0 else (c, a - 2)
            cv2.putText(out, str(g), at, 0, 0.4, (0, 0, 0), 3), cv2.putText(out, str(g), at, 0, 0.4, (0, 255, 255), 1)
    for p, colour in lines:
        cv2.polylines(out, [((np.array(p, float) - [x0, y0]) * s * 8).astype(np.int32)], False, colour, 1, cv2.LINE_AA, 3)
    return out
