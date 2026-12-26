"""Cut a fitted sheet into panels.

A panel is a closed loop of measured lines on the sheet. Its edge is set back by
half the shut gap, rolled over a small radius and taken inwards, and every visible
vertex keeps the uncut sheet's own normal, so reflections run across the gaps.
"""

import numpy as np
import shapely.geometry as sg, shapely.ops as so
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import Delaunay, cKDTree
from shapely import affinity

from .sheet import resample


class Flat:
    """A sheet's (u, v) stretched to near true lengths, so gaps come out even."""

    def __init__(f, s):
        f.s = s
        a = np.linalg.norm(np.diff(s.P.reshape(*s.shape, 3), axis=0), axis=2).mean(1)
        b = np.linalg.norm(np.diff(s.P.reshape(*s.shape, 3), axis=1), axis=2).mean(0)
        f.pu = np.r_[0, np.cumsum(a)]
        f.pv = np.r_[0, np.cumsum(b)]
        G = s.P.reshape(*s.shape, 3)
        f.sym = [
            (ax, c)
            for ax, c, x in (
                (0, 0.0, G[0, :, 0]),
                (0, f.pu[-1], G[-1, :, 0]),
                (1, 0.0, G[:, 0, 0]),
                (1, f.pv[-1], G[:, -1, 0]),
            )
            if np.abs(x).max() < 0.004
        ]  # edges on the centre plane: no gap, no rim

    def to(f, u, v):
        return np.stack([np.interp(u, f.s.gu, f.pu), np.interp(v, f.s.gv, f.pv)], 1)

    def back(f, p):
        return np.interp(p[:, 0], f.pu, f.s.gu), np.interp(p[:, 1], f.pv, f.s.gv)


def evenc(p, h, ang=25):
    """A closed loop at an even step that keeps its corners."""
    p = np.asarray(p, float)
    p = p[np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 1e-6]
    a = p - np.roll(p, 1, 0)
    b = np.roll(p, -1, 0) - p
    t = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))))
    k = np.nonzero(t > ang)[0]
    if len(k) == 0:
        return even(p, h)
    out = []
    for i, j in zip(k, np.r_[k[1:], k[0] + len(p)]):
        g = p[np.arange(i, j + 1) % len(p)]
        L = np.linalg.norm(np.diff(g, axis=0), axis=1).sum()
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]
        n = max(1, int(round(L / h)))
        q = np.linspace(0, s[-1], n + 1)[:-1]
        out.append(np.stack([np.interp(q, s, g[:, 0]), np.interp(q, s, g[:, 1])], 1))
    return np.concatenate(out)


def area(p):
    x, y = p.T
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def even(p, h, closed=True):
    """A line at steps of about h metres."""
    q = np.vstack([p, p[:1]]) if closed else p
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = max(8, int(round(s[-1] / h)))
    t = np.linspace(0, s[-1], n + 1)
    r = np.stack([np.interp(t, s, q[:, i]) for i in range(q.shape[1])], 1)
    return r[:-1] if closed else r


def offset(p, d):
    """Move a closed loop inwards by d, corners mitred."""
    p = p if area(p) > 0 else p[::-1]
    a = p - np.roll(p, 1, 0)
    b = np.roll(p, -1, 0) - p
    na = np.stack([-a[:, 1], a[:, 0]], 1) / (np.linalg.norm(a, axis=1)[:, None] + 1e-12)
    nb = np.stack([-b[:, 1], b[:, 0]], 1) / (np.linalg.norm(b, axis=1)[:, None] + 1e-12)
    m = na + nb
    m /= np.maximum((m * nb).sum(1), 0.35)[:, None]
    return p + m * d


def ring(*parts):
    """Join lines end to end into a closed loop, each trimmed where it crosses the next."""
    L = [np.asarray(p, float) for p in parts]
    n = len(L)
    lo = [0.0] * n
    hi = [len(l) - 1.0 for l in L]
    for i in range(n):
        a, b = L[i], L[(i + 1) % n]
        ia = np.arange(0, len(a) - 1 + 1e-9, 0.25)
        pa = np.stack([np.interp(ia, np.arange(len(a)), a[:, k]) for k in range(a.shape[1])], 1)
        ib = np.arange(0, len(b) - 1 + 1e-9, 0.25)
        pb = np.stack([np.interp(ib, np.arange(len(b)), b[:, k]) for k in range(b.shape[1])], 1)
        d, j = cKDTree(pb).query(pa)
        k = int(np.argmin(d + (ia < (len(a) - 1) * 0.5) * 1.0))
        hi[i] = ia[k]
        lo[(i + 1) % n] = ib[j[k]]
    out = []
    for l, a, b in zip(L, lo, hi):
        if b <= a:
            a, b = 0, len(l) - 1.0
        t = np.r_[a, np.arange(np.ceil(a + 1e-6), b), b]
        out.append(np.stack([np.interp(t, np.arange(len(l)), l[:, k]) for k in range(l.shape[1])], 1)[:-1])
    return np.concatenate(out)


def mesh2d(loop, holes, cell, along=()):
    """A regular grid inside, stitched to the exact outline. along: lines the triangles' edges follow, for a fold that has to stay sharp;
    five rows of points on and beside each take the grid's place there."""
    lo, hi = loop.min(0), loop.max(0)
    gx = np.arange(lo[0] + cell / 2, hi[0], cell)
    gy = np.arange(lo[1] + cell / 2, hi[1], cell)
    G = np.stack(np.meshgrid(gx, gy, indexing="ij"), -1).reshape(-1, 2)
    B = [loop] + holes
    ins = inside(G, loop)
    for h in holes:
        ins &= ~inside(G, h)
    d = cKDTree(np.concatenate(B)).query(G)[0]
    G = G[ins & (d > cell * 0.55)]
    for line in along:
        q = even(np.asarray(line, float), min(cell, 0.010), False)
        t = np.gradient(q, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        R = np.concatenate([q + np.c_[-t[:, 1], t[:, 0]] * w for w in (0, 0.0025, -0.0025, 0.0075, -0.0075)])
        k = inside(R, loop)
        for h in holes:
            k &= ~inside(R, h)
        R = R[k & (cKDTree(np.concatenate(B)).query(R)[0] > 0.0015)]
        if len(R):
            G = np.concatenate([G[cKDTree(R).query(G)[0] > cell * 0.6], R])
    P = np.concatenate(B + [G])
    # Delaunay, less what lies outside. Outline points are dense enough for its edges to appear.
    T = Delaunay(P).simplices
    c = P[T].mean(1)
    k = inside(c, loop)
    for h in holes:
        k &= ~inside(c, h)
    a = P[T]
    e, f = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
    ar = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    k &= np.abs(ar) > 1e-12
    T = T[k]
    ar = ar[k]
    T[ar < 0] = T[ar < 0][:, ::-1]
    return P, T


def inside(q, poly):
    """Which points lie in a closed loop."""
    x, y = q[:, 0], q[:, 1]
    r = np.zeros(len(q), bool)
    p = poly
    o = np.roll(p, -1, 0)
    for (x1, y1), (x2, y2) in zip(p, o):
        k = (y1 > y) != (y2 > y)
        r[k] ^= x[k] < (x2 - x1) * (y[k] - y1) / (y2 - y1) + x1
    return r


def lay(origin, directions, s, flat=None):
    """Sight lines from one photo laid onto a sheet: where each first meets it."""
    out = []
    see = ((origin - s.P) * s.N).sum(1) > 0
    for r in directions:
        w = s.P - origin
        t = w @ r
        e = np.linalg.norm(w - t[:, None] * r, axis=1) + np.where(see, 0, 9)
        k = np.nonzero(e < e.min() + 0.03)[0]
        i = k[np.argmin(t[k] + e[k] * 20)]
        u, v = np.array([s.U[i]]), np.array([s.V[i]])
        for _ in range(12):
            X = s.eval(u, v)
            a, b, _n = s.frame(u, v)
            x = np.linalg.lstsq(np.stack([a[0], b[0], -r], 1), origin - X[0], rcond=None)[0]
            u = np.clip(u + np.clip(x[0], -0.1, 0.1), s.tu[0], s.tu[-1])
            v = np.clip(v + np.clip(x[1], -0.1, 0.1), s.tv[0], s.tv[-1])
        out.append((u[0], v[0]))
    o = np.array(out)
    return flat.to(o[:, 0], o[:, 1]) if flat else o


def faces(lines):
    """Every closed face between crossing lines, as shapely polygons."""
    return list(so.polygonize(so.unary_union([sg.LineString(l) for l in lines])))


def crossing(guide, boundary, reach):
    """Finish a measured cut at a specified seam in flat metres.

    Only the last tangent can grow, and only to the first crossing. Go
    slightly through the seam so polygonize sees a node even after rounding.
    """
    p = np.asarray(guide, float)
    if len(p) < 2 or not np.isfinite(p).all() or not np.isfinite(reach) or reach <= 0:
        raise ValueError("Expected a finite guide and positive extension limit")
    delta = p[-1] - p[-min(4, len(p))]
    length = np.linalg.norm(delta)
    if length < 1e-8:
        raise ValueError("Cut has no end tangent")
    target = sg.LineString(boundary)
    if sg.LineString(p).crosses(target):
        return p
    direction = delta / length
    ray = sg.LineString([p[-1], p[-1] + reach * direction])
    hit = ray.intersection(target)
    if hit.is_empty or hit.geom_type not in ("Point", "MultiPoint"):
        raise ValueError(f"No crossing within {reach:g} m")
    distance = hit.distance(sg.Point(p[-1]))
    extended = np.vstack([p, p[-1] + min(distance + 1e-5, reach) * direction])
    if not sg.LineString(extended).crosses(target):
        raise ValueError("Cut only touches the boundary")
    return extended


def regions(lines, seeds):
    """Find one distinct region for each named probe on a divided sheet."""
    pieces = faces(lines)
    selected = {}
    for name, point in seeds.items():
        piece = face(pieces, point)
        for other, previous in selected.items():
            if piece is previous:
                raise ValueError(f"{name} and {other} occupy the same panel. Check the seam endpoints.")
        selected[name] = piece
    return selected


def face(F, *pts):
    """The face, or joined faces, holding the given points."""
    r = []
    for p in pts:
        k = [f for f in F if f.contains(sg.Point(p))]
        if not k:
            raise ValueError(f"no panel at {p}")
        r.append(k[0])
    return so.unary_union([f.buffer(1e-6) for f in r]) if len(r) > 1 else r[0]


def smooth(p, w=0.03):
    """Take waves shorter than about w metres out of an open line; its ends stay."""
    q = even(p, 0.004, False)
    k = max(1, w / 0.004)
    a = 2 * q[0] - q[1 : int(4 * k) + 2][::-1]
    b = 2 * q[-1] - q[-int(4 * k) - 2 : -1][::-1]
    r = gaussian_filter1d(np.vstack([a, q, b]), k, axis=0)[len(a) : -len(b)]
    return r


def cut(s, flat, poly, gap=0.0035, **k):
    """A panel from a face; its rim drawn back to leave `gap` open, except on the centre plane."""
    q = poly
    for ax, c in flat.sym:
        if abs((poly.bounds[ax] if c == 0 else poly.bounds[ax + 2]) - c) < 0.003:
            q = so.unary_union(
                [
                    q.buffer(1e-5),
                    affinity.scale(
                        poly, *((-1, 1) if ax == 0 else (1, -1)), origin=(c, 0) if ax == 0 else (0, c)
                    ).buffer(1e-5),
                ]
            )
    # the rounded edge stands out from the cut by 0.8 of its radius: the slot you see is `gap` wide
    back = gap / 2 + 0.8 * k.get("radius", 0.0025)
    p = q.buffer(-back, join_style="mitre", mitre_limit=3) if gap else q
    p = p.intersection(sg.box(flat.pu[0], flat.pv[0], flat.pu[-1], flat.pv[-1]))
    p = max(p.geoms, key=lambda g: g.area) if p.geom_type == "MultiPolygon" else p
    return panel(
        s,
        flat,
        np.array(p.exterior.coords)[:-1],
        [np.array(h.coords)[:-1] for h in p.interiors],
        gap=0,
        **k,
    )


def panel(
    s,
    flat,
    loop,
    holes=(),
    gap=0.0035,
    cell=0.016,
    step=0.006,
    radius=0.0025,
    depth=0.014,
    inset=0.0,
    open=None,
    walls=None,
    along=(),
):
    """Vertices, normals and triangles of one panel.

    `loop` and `holes` are in flat metres. `inset` sets the face in from the sheet,
    a number or a function of the flat place. `open(points)` marks edges to leave
    flush because the same skin goes on beyond them. Pass a list as `walls` to get the
    sides of the shut lines apart from the panel, so they can be given a dark finish (along: see mesh2d):
    painted, they catch the sun and draw every shut line white.
    """
    L = evenc(offset(even(loop, step), gap / 2), step) if gap else evenc(loop, step)
    L = L if area(L) > 0 else L[::-1]
    H = []
    for h in holes:
        h = h if area(h) < 0 else h[::-1]
        H.append(evenc(h, step))
    P, T = mesh2d(L, H, cell, along)
    u, v = flat.back(P)
    X = s.eval(u, v)
    a, b, N = s.frame(u, v)
    if callable(inset):
        f = lambda q: (lambda a: s.eval(*a) - s.frame(*a)[2] * inset(q)[:, None])(flat.back(q))
        e = 2e-3
        X = f(P)
        lo, hi = np.array([flat.pu[0], flat.pv[0]]), np.array([flat.pu[-1], flat.pv[-1]])
        g = [f(np.clip(P + d, lo, hi)) - f(np.clip(P - d, lo, hi)) for d in ((e, 0), (0, e))]
        M = np.cross(*g)
        M /= np.linalg.norm(M, axis=1)[:, None] + 1e-12
        N = M * np.sign((M * N).sum(1))[:, None]
    else:
        X = X - N * inset
    V = [X]
    NN = [N]
    F = [T]
    W = []
    off = 0
    # which way the flat triangles wind against the sheet's outward side
    flip = (
        np.sum(np.einsum("ij,ij->i", np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), N[T[:, 0]]))
        < 0
    )
    if flip:
        F[0] = T[:, ::-1]
    start = 0
    count = len(P)
    for B in [L] + H:
        n = len(B)
        i = np.arange(start, start + n)
        start += n
        x, nn = X[i], N[i]
        mid = np.zeros(n, bool)
        for ax, c0 in flat.sym:
            mid |= (np.abs(B[:, ax] - c0) < 1e-4) & (
                np.abs(np.roll(B, -1, 0)[:, ax] - c0) < 1e-4
            )  # edge i -> i+1 on the centre plane
        if open is not None:
            mid |= open(B) & open(np.roll(B, -1, 0))
        fw, bw = np.roll(x, -1, 0) - x, x - np.roll(x, 1, 0)
        fw[mid] = 0
        bw[np.roll(mid, 1)] = 0
        t = fw + bw
        t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
        o = np.cross(t, nn)
        o /= np.linalg.norm(o, axis=1)[:, None] + 1e-12  # outwards across the edge
        # outward is away from the panel: test against the flat loop's own side
        side = np.stack(
            [(np.roll(B, -1, 0) - np.roll(B, 1, 0))[:, 1], -(np.roll(B, -1, 0) - np.roll(B, 1, 0))[:, 0]],
            1,
        )
        uu, vv = flat.back(B + side / (np.linalg.norm(side, axis=1)[:, None] + 1e-12) * 0.002)
        w = s.eval(uu, vv) - s.eval(*flat.back(B))
        o *= np.sign((o * w)[~mid & ~np.roll(mid, 1)].sum())
        rows = []
        for ang in (0, 30, 60, 90):
            r = np.radians(ang)
            rows.append(
                (
                    x - nn * radius * (1 - np.cos(r)) + o * radius * np.sin(r) * 0.8,
                    nn * np.cos(r) + o * np.sin(r),
                )
            )
        if depth > 0.008:
            rows.append(
                (x - nn * (radius + 0.0025) + o * radius * 0.8, o)
            )  # a gap is dark within a few millimetres: give the baked shade a row there
        rows.append((x - nn * (radius + depth) + o * radius * 0.8, o))
        base = count + off
        for y, m in rows:
            V.append(y)
            NN.append(m)
        for k in range(len(rows) - 1):
            e = np.nonzero(~mid)[0]
            a0 = base + k * n + e
            a1 = base + k * n + (e + 1) % n
            b0, b1 = a0 + n, a1 + n
            q = np.concatenate([np.stack([a0, b0, b1], 1), np.stack([a0, b1, a1], 1)])
            vv = np.concatenate(V)
            g = np.einsum(
                "ij,ij->i",
                np.cross(vv[q[:, 1]] - vv[q[:, 0]], vv[q[:, 2]] - vv[q[:, 0]]),
                np.concatenate(NN)[q[:, 0]],
            ).sum()
            q = q if g > 0 else q[:, ::-1]
            (F if walls is None or k < 3 else W).append(q)
        off += n * len(rows)
    V, NN = np.concatenate(V), np.concatenate(NN)
    # Edges on the centre plane have no rim: their spare corners belong to no triangle.
    NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-12)[:, None]
    if W:
        walls.append((V, NN, np.concatenate(W)))
    return V, NN, np.concatenate(F)


def bare(s, flat, poly, gap=0.0, cell=0.25, step=0.12, inset=0.0):
    """The face of a panel alone, in few triangles, for a car that is seen from afar. It has no rim, so
    nothing bends its reflections, and neighbours cut with the same lines still meet."""
    poly = big(poly.buffer(-gap / 2, join_style="mitre", mitre_limit=3) if gap else poly)
    x = poly.simplify(step * 0.06)
    L = evenc(np.array(x.exterior.coords)[:-1], step)
    L = L if area(L) > 0 else L[::-1]
    P, T = mesh2d(L, [evenc(np.array(h.coords)[:-1], step) for h in x.interiors if abs(area(np.array(h.coords)[:-1])) > step**2 / 4], cell)
    u, v = flat.back(P)
    X, N = s.eval(u, v), s.frame(u, v)[2]
    g = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
    return X - N * (inset(P)[:, None] if callable(inset) else inset), N, T if (g * N[T[:, 0]]).sum() > 0 else T[:, ::-1]


def on(s, flat, P, n=200, ext=0.0):
    """A measured 3-D line laid onto the sheet, in flat metres.
    `ext` runs its ends on a little so that it crosses its neighbours."""
    P = resample(P, n)
    u, v, d = s.foot(P)
    q = flat.to(u, v)
    if ext:
        k = max(4, int(n * 0.05))
        a = q[0] - q[k]
        b = q[-1] - q[-1 - k]
        q = np.vstack([q[0] + a / np.linalg.norm(a) * ext, q, q[-1] + b / np.linalg.norm(b) * ext])
    return q


def curve(p, ang=38, h=0.004, closed=False):
    """A smooth line through traced points, kept sharp where the trace turns sharply."""
    p = np.asarray(p, float)
    if closed:
        p = np.vstack([p, p[:1]]) if np.linalg.norm(p[0] - p[-1]) > 1e-6 else p
    d = np.diff(p, axis=0)
    t = np.degrees(np.abs(np.arctan2(d[:-1, 0] * d[1:, 1] - d[:-1, 1] * d[1:, 0], (d[:-1] * d[1:]).sum(1))))
    k = list(np.nonzero(t > ang)[0] + 1)
    k = [0] + k + [len(p) - 1]
    out = []
    for a, b in zip(k[:-1], k[1:]):
        g = p[a : b + 1]
        L = np.linalg.norm(np.diff(g, axis=0), axis=1)
        s = np.r_[0, np.cumsum(np.maximum(L, 1e-6) ** 0.5)]
        n = max(2, int(L.sum() / h))
        x = np.linspace(0, s[-1], n)
        out.append(
            (
                CubicSpline(s, g, bc_type="natural")(x)
                if len(g) > 2
                else np.stack([np.interp(x, s, g[:, i]) for i in (0, 1)], 1)
            )[:-1]
        )
    return np.vstack(out + [p[-1:]])


def rnd(p, r):
    """A polygon with its corners rounded, inwards and outwards."""
    return p.buffer(-r).buffer(2 * r).buffer(-r) if r else p


def big(p):
    """The largest piece of a shape."""
    return max(p.geoms, key=lambda g: g.area) if hasattr(p, "geoms") else p
