"""Lines of the scooter: followed along the ink of VinFast's drawings, along edges of the photographs, and put together in space.

    ink("d_right", (3440, 3002), (3690, 2060), (3560, 1345))     the drawn line that passes those places, in pixels
    edge("n006", (1155, 866), (1161, 898))                    the same along the strongest edge of a photograph
    lift(ink(...), n006=edge(...), n010=edge(...))       height and place along the bike from the side drawing, distance from the middle from photographs

PHOTOS names the folder of the pictures, the drawings among them (kit.py says how they are named). Followed lines are kept in PHOTOS/traces.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles.photos import Camera
from vehicles.shapes import arc, even

PHOTOS = Path(os.environ.get("PHOTOS", "photos"))
CAMS = {k: Camera(r["c"], r["size"]) for k, r in json.loads((HERE / "measured/cameras.json").read_text()).items()}
RIGHT = {"d_right", "n006", "n007", "n011"}
_pages = {}


def picture(view, grey=True):
    if (view, grey) not in _pages:
        file = next(PHOTOS / (view + e) for e in (".png", ".jpg") if (PHOTOS / (view + e)).exists())
        img = cv2.imread(str(file), 0 if grey else 1)
        if grey and view[0] == "n":          # a black one in a dim hall: lift the shadows before looking for edges
            img = cv2.createCLAHE(5, (12, 9)).apply((255 * (img / 255.0) ** .6).astype(np.uint8))
        _pages[view, grey] = img
    return _pages[view, grey]


def _follow(cost, a, b, off, step):
    h, w = cost.shape
    ids = np.arange(h * w).reshape(h, w)
    rows, cols, vals = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        A = ids[: h - dy, max(0, -dx) : w - max(0, dx)]
        B = ids[dy:, max(0, dx) : w + min(0, dx)]
        c = (cost.ravel()[A] + cost.ravel()[B]).ravel() / 2 * np.hypot(dy, dx)
        rows.append(A.ravel()), cols.append(B.ravel()), vals.append(c)
    g = csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (h * w, h * w))
    at = lambda p: int(np.clip(round((p[1] - off[1]) / step), 0, h - 1)) * w + int(np.clip(round((p[0] - off[0]) / step), 0, w - 1))
    s, t = at(a), at(b)
    _, before = dijkstra(g, directed=False, indices=s, return_predecessors=True)
    way = [t]
    while way[-1] != s: way.append(before[way[-1]])
    way = np.array(way[::-1])
    return np.c_[way % w, way // w] * step + off


def _walk(view, through, cost, step, margin, smooth):
    key = hashlib.md5(repr((view, through, step, margin, smooth, cost.__name__)).encode()).hexdigest()[:16]
    file = PHOTOS / "traces" / f"{view}-{key}.npy"
    if file.exists(): return np.load(file)
    img, out = picture(view), []
    for a, b in zip(through[:-1], through[1:]):
        lo = np.maximum(np.floor(np.minimum(a, b) - np.array(margin)), 0).astype(int)
        hi = np.minimum(np.ceil(np.maximum(a, b) + np.array(margin)), [img.shape[1], img.shape[0]]).astype(int)
        out.append(_follow(cost(img[lo[1] : hi[1], lo[0] : hi[0]], step), a, b, lo + step / 2 - .5, step))
    p = np.vstack(out)
    p = even(p, max(8, int(arc(p)[-1] / 3)))
    p = gaussian_filter1d(p, smooth, axis=0, mode="nearest")
    file.parent.mkdir(exist_ok=True)
    np.save(file, p)
    return p


def _black(img, step):
    small = cv2.resize(img, None, fx=1 / step, fy=1 / step, interpolation=cv2.INTER_AREA).astype(float)
    return 1 + 40 * np.clip((small - 60) / 195, 0, 1)


def _steep(img, step):
    g = cv2.GaussianBlur(img, (0, 0), 1.0).astype(np.float32)
    m = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    m = m / (cv2.GaussianBlur(m, (0, 0), 25) + 12)
    return 1 / (0.04 + np.minimum(m / 3, 1.0) ** 1.5)


def ink(view, *through, smooth=2.0):
    return _walk(view, through, _black, 2, 60, smooth) + .5


def edge(view, *through, smooth=2.0):
    return _walk(view, through, _steep, 1, 25, smooth) + .5


def flat(view, p, x=0.0):
    """Places on the plane x of what a side drawing shows, or on z = x of what one from the front does."""
    c = CAMS[view]
    d = c.sight(np.atleast_2d(np.asarray(p, float)))
    k = 2 if view in ("d_front", "d_rider") else 0
    return c.place + d * ((np.broadcast_to(x, len(d)) - c.place[k]) / d[:, k])[:, None]


def lift(side, rough=.2, knots=7, stiff=.02, name="", ends=None, held=(), report=True, tight=4.0, **traces):
    """x of a line whose y and z the side drawing gives (`side`, pixels in d_right, or places [n, 3]), such that it falls on its traces in photographs. `held`: pairs (share of the way, x).
    A place that lies past the end of a trace is hardly asked there. Returns places [n, 3] and prints the misses across the traces, in mm."""
    P = np.asarray(side, float)
    P = flat("d_right", P) if P.shape[1] == 2 else P.copy()
    P = even(P, 160, False)
    s = arc(P)
    s /= s[-1]
    t = np.r_[[0] * 3, np.linspace(0, 1, knots - 2), [1] * 3]
    B = BSpline(t, np.eye(knots), 3)(s)
    look, gone = {}, {}
    for v, tr in traces.items():
        tr = even(np.asarray(tr, float), 400, False)
        look[v] = (tr, cKDTree(tr), np.gradient(tr, axis=0))

    def misses(q):
        X, out = P.copy(), {}
        gone.clear()
        X[:, 0] = B @ q
        for v, (tr, tree, way) in look.items():
            k = np.array([1.0 if v in RIGHT or v.endswith("_R") else -1.0, 1, 1])
            c = CAMS[v.removesuffix("_R").removesuffix("_L")]
            px, _ = c.project(X * k)
            i = tree.query(px)[1]
            n = np.c_[-way[i, 1], way[i, 0]] / np.linalg.norm(way[i], axis=1)[:, None]
            e = ((px - tr[i]) * n).sum(1) / c.focal * np.linalg.norm(X * k - c.place, axis=1)
            along = ((px - tr[i]) * way[i]).sum(1)
            past = ((i < 2) & (along < 0)) | ((i > 397) & (along > 0))
            out[v], gone[v] = np.where(past, np.nan, e), np.where(past, np.linalg.norm(px - tr[i], axis=1), 0) / c.focal
        return out

    def residual(q):
        r = [np.nan_to_num(e, nan=0.0) * 1000 / tight for e in misses(q).values()]
        r = [np.sign(e) * np.sqrt(np.log1p(e**2 / 4) * 4) / 4 for e in r]
        # Past the end of a trace a place is let go, but not for nothing, or whole lines would flee there.
        r += [e * 8 for e in gone.values()]
        r += [np.diff(q, 2) / stiff * 2, [(np.interp(a, s, B @ q) - x) / .001 for a, x in held], (q - q0) / 1.0]
        return np.concatenate([np.ravel(e) for e in r])

    q0 = np.interp(np.linspace(0, 1, knots), np.linspace(0, 1, np.size(rough)), np.ravel(rough)) if np.size(rough) > 1 else np.full(knots, float(rough))
    q = least_squares(residual, q0, x_scale=.01, max_nfev=200).x
    P[:, 0] = B @ q
    if report:
        m = {v: f"{np.nanmedian(np.abs(e)) * 1000:.1f}/{np.nanmax(np.abs(e)) * 1000:.0f} ({np.isfinite(e).mean():.0%})" for v, e in misses(q).items()}
        print(f"{name:12s} x", (P[:: 40, 0] * 1000).round().astype(int).tolist(), (P[-1, 0] * 1000).round().astype(int), "mm", m, flush=True)
    return P
