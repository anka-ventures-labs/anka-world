"""A small modelling kit for trim: skins over measured rails, rounded slabs, tubes, thread.

A mesh is (vertices, normals, triangles). Lengths are metres.
"""

import mapbox_earcut as ec
import numpy as np
import shapely, shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from scipy.spatial import Delaunay

A = np.array


def ease(t):
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def arc(P):
    """Length along a line at each of its points."""
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def even(P, n, round_=True):
    """n even steps along a line, rounded between its points unless told not to."""
    P = A(P, float)
    s = arc(P)
    k = np.r_[True, np.diff(s) > 1e-9]
    s, P = s[k], P[k]
    f = (
        PchipInterpolator
        if round_
        else lambda a, b: lambda q: np.stack([np.interp(q, a, b[:, i]) for i in range(b.shape[1])], -1)
    )(s, P)
    return f(np.linspace(0, s[-1], n))


def nrm(v):
    """Unit length."""
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def grid(P, flip=False, closed=False):
    """A mesh from rows of points P[n, m, 3]. `closed` joins the second direction."""
    n, m = P.shape[:2]
    du = np.gradient(P, axis=0)
    dv = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if closed else np.gradient(P, axis=1)
    N = np.cross(du, dv)
    L = np.linalg.norm(N, axis=-1)
    for _ in range(3):  # a pinched point takes its neighbours' direction
        bad = L < 1e-12
        if not bad.any():
            break
        Q = np.pad(N, ((1, 1), (1, 1), (0, 0)), "edge")
        N[bad] = (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:])[bad]
        L = np.linalg.norm(N, axis=-1)
    N = nrm(N)
    i = np.arange(n * m).reshape(n, m)
    j = np.concatenate([i, i[:, :1]], 1) if closed else i
    a, b, c, d = j[:-1, :-1].ravel(), j[1:, :-1].ravel(), j[1:, 1:].ravel(), j[:-1, 1:].ravel()
    f = np.r_[np.c_[a, b, c], np.c_[a, c, d]]
    V = P.reshape(-1, 3)
    ar = np.linalg.norm(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]), axis=1)
    f = f[ar > 1e-12]
    return (V, -N.reshape(-1, 3), f[:, ::-1]) if flip else (V, N.reshape(-1, 3), f)


def face(m, toward):
    """Turn a mesh so that most of it faces a point."""
    v, n, f = m
    s = ((A(toward, float) - v) * n).sum(1).mean()
    return m if s > 0 else (v, -n, f[:, ::-1])


def join(*M):
    V = []
    N = []
    F = []
    o = 0
    for v, n, f in M:
        V.append(v)
        N.append(n)
        F.append(f + o)
        o += len(v)
    return np.vstack(V), np.vstack(N), np.vstack(F)


def mirror(m):
    """The other side of the car."""
    v, n, f = m
    k = A([-1, 1, 1])
    return v * k, n * k, f[:, ::-1]


def both(m):
    return join(m, mirror(m))


def skin(rails, rows, flip=False):
    """A surface over measured lines with matching samples; rows: steps between neighbours."""
    R = np.stack(rails, 1)
    m = R.shape[1]
    s = np.r_[
        0, np.cumsum([max(np.linalg.norm(R[:, k + 1] - R[:, k], axis=1).mean(), 1e-5) for k in range(m - 1)])
    ]
    rows = [rows] * (m - 1) if np.isscalar(rows) else rows
    q = np.concatenate([np.linspace(s[k], s[k + 1], rows[k] + 1)[:-1] for k in range(m - 1)] + [s[-1:]])
    P = (
        PchipInterpolator(s, R, axis=1)(q)
        if m > 2
        else np.stack([lerp(R[:, 0], R[:, 1], t / s[-1]) for t in q], 1)
    )
    return grid(P, flip)


def frames(P, up, closed=False):
    P = A(P, float)
    t = nrm(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else nrm(np.gradient(P, axis=0))
    u = np.broadcast_to(A(up, float), P.shape)
    s = nrm(np.cross(t, u))
    return t, s, np.cross(s, t)


def tube(P, sec, up=(0, 1, 0), closed=False, caps=True):
    """A section [k, 2], or one per point [n, k, 2], in (sideways, up) metres round a path."""
    P = A(P, float)
    t, s, u = frames(P, up, closed)
    sec = A(sec, float)
    sec = np.broadcast_to(sec, (len(P),) + sec.shape[-2:]) if sec.ndim == 2 else sec
    Q = P[:, None] + sec[..., :1] * s[:, None] + sec[..., 1:] * u[:, None]
    if closed:
        Q = np.concatenate([Q, Q[:1]])
    m = grid(Q, True, True)
    if closed:  # same direction at the join
        v, n, f = m
        k = Q.shape[1]
        e = nrm(n[:k] + n[-k:])
        n[:k] = e
        n[-k:] = e
    M = [m]
    if caps and not closed:
        for i, g in ((0, -1), (-1, 1)):
            c = Q[i].mean(0)
            v = np.vstack([c, Q[i]])
            k = len(Q[i])
            f = np.c_[np.zeros(k, int), 1 + np.arange(k), 1 + (np.arange(k) + 1) % k]
            nn = np.broadcast_to(t[i] * g, v.shape)
            f = f if ((np.cross(v[2] - v[1], c - v[1]) * t[i] * g).sum() > 0) else f[:, ::-1]
            M.append((v, nn.copy(), f))
    return join(*M)


def oval(a, b, n=20, p=2.0):
    """A section with half axes a, b; p above 2 squares it off."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.c_[a * np.sign(c) * np.abs(c) ** (2 / p), b * np.sign(s) * np.abs(s) ** (2 / p)]


def stitches(P, N, pitch=0.0066, length=0.0046, r=0.00055, lift=0.0004, slant=0.0):
    """Thread along a line P lying on a surface with normals N."""
    s = arc(P)
    n = int(s[-1] / pitch)
    q = (np.arange(n) + 0.5) * s[-1] / n
    at = lambda X, q: np.stack([np.interp(q, s, X[:, i]) for i in range(3)], 1)
    c = at(P, q)
    u = nrm(at(N, q))
    t = nrm(at(P, q + length / 2) - at(P, q - length / 2))
    b = nrm(np.cross(t, u))
    t = nrm(t + b * slant)
    b = nrm(np.cross(t, u))
    st = A([-1, -0.45, 0.45, 1.0])
    rr = A([0.35, 1, 1, 0.35])
    hh = A([-0.9, 0.15, 0.15, -0.9])
    k = 4
    an = np.linspace(0, 2 * np.pi, k, endpoint=False) + np.pi / 4
    m = len(st)
    X = (
        c[:, None, None]
        + t[:, None, None] * (st[None, :, None, None] * length / 2)
        + b[:, None, None] * (np.cos(an)[None, None, :, None] * (rr * r)[None, :, None, None])
        + u[:, None, None]
        * ((np.sin(an)[None, :] * (rr * r)[:, None] + (lift + hh * r)[:, None])[None, :, :, None])
    )
    M = nrm(
        b[:, None, None] * np.cos(an)[None, None, :, None]
        + u[:, None, None] * np.sin(an)[None, None, :, None]
    )
    M = np.broadcast_to(M, X.shape)
    i = np.arange(m * k).reshape(m, k)
    a = i[:-1]
    d = i[1:]
    f = np.r_[
        np.c_[a.ravel(), d.ravel(), np.roll(d, -1, 1).ravel()],
        np.c_[a.ravel(), np.roll(d, -1, 1).ravel(), np.roll(a, -1, 1).ravel()],
    ]
    F = (f[None] + np.arange(n)[:, None, None] * m * k).reshape(-1, 3)
    v = X.reshape(-1, 3)
    nn = M.reshape(-1, 3)
    fn = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]])
    if (fn * nn[F[:, 0]]).sum() < 0:
        F = F[:, ::-1]
    return v, nn.copy(), F


def fill(poly, h=None):
    """A flat polygon as 2-D vertices and triangles; h adds a lattice of inner points."""
    big = max(poly.geoms, key=lambda g: g.area) if hasattr(poly, "geoms") else poly
    R = [A(big.exterior.coords)[:-1]] + [A(r.coords)[:-1] for r in big.interiors]
    if h is None:
        v = np.vstack(R)
        e = np.cumsum([len(r) for r in R]).astype(np.uint32)
        return v, ec.triangulate_float64(v, e).reshape(-1, 3).astype(int)
    R = [A(shapely.segmentize(sg.LinearRing(r), h).coords)[:-1] for r in R]
    b = np.vstack(R)
    x0, y0, x1, y1 = big.bounds
    g = np.stack(np.meshgrid(np.arange(x0, x1, h), np.arange(y0, y1, h * 0.87)), -1)
    g[1::2, :, 0] += h / 2
    g = g.reshape(-1, 2)
    g = g[shapely.contains_xy(big.buffer(-h * 0.45), g[:, 0], g[:, 1])]
    v = np.vstack([b, g])
    t = Delaunay(v).simplices
    c = v[t].mean(1)
    t = t[shapely.contains_xy(big, c[:, 0], c[:, 1])]
    return v, t


def smoothn(v, f):
    """Smooth normals."""
    n = np.zeros_like(v)
    k = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    [np.add.at(n, f[:, i], k) for i in range(3)]
    return nrm(n)


def plate(poly, place, thick, r=0.002, steps=3, h=None):
    """A rounded slab. place(points2, height) puts it in space. Its top is at height 0,
    the edge rolls down by r, then a wall drops to -thick."""
    rows = [
        (r * (1 - np.sin(a)), -r * (1 - np.cos(a))) for a in np.linspace(0, np.pi / 2, steps + 1)
    ]  # from the flat rim outward
    M = []
    big = max(poly.geoms, key=lambda g: g.area) if hasattr(poly, "geoms") else poly
    inn = big.buffer(-r, join_style=1, quad_segs=6) if r else big
    v, t = fill(inn, h)
    P = place(v, np.zeros(len(v)))
    n = smoothn(P, t)
    M.append((P, n, t))
    for inner, ring in enumerate([inn.exterior, *inn.interiors]):
        # Outlines clockwise and holes the other way: the slab's outside is on the left.
        c = A(ring.coords)[:-1]
        if ring.is_ccw != bool(inner):
            c = c[::-1]
        d = nrm(np.roll(c, -1, 0) - c)
        e = nrm(np.roll(c, 1, 0) - c) * -1
        nn = nrm(np.c_[-(d + e)[:, 1], (d + e)[:, 0]])
        co = np.maximum((nn * np.c_[-d[:, 1], d[:, 0]]).sum(1), 0.3)
        L = [place(c + nn * ((r - o) / co[:, None]), np.full(len(c), z)) for o, z in rows] + [
            place(c + nn * (r / co[:, None]), np.full(len(c), -thick))
        ]
        Q = np.stack(L, 1)
        Q = np.concatenate([Q, Q[:1]])
        g = grid(Q[:, :-1])
        w = grid(Q[:, -2:])
        for m in (g, w):
            vv, nm, ff = m
            k = Q.shape[1] - 1 if m is g else 2
            e_ = nrm(nm[:k] + nm[-k:])
            nm[:k] = e_
            nm[-k:] = e_
            i = int(np.argmax(np.abs(c[:, 0] - c[:, 0].mean())))
            o3 = place(c[i : i + 1] + nn[i : i + 1] * 0.01, A([-r])) - place(c[i : i + 1], A([-r]))
            M.append((vv, nm, ff) if (nm[i * k + k - 1] * o3[0]).sum() > 0 else (vv, -nm, ff[:, ::-1]))
    return join(*M)
