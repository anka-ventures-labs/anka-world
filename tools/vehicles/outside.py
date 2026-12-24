"""What it takes to cut a car's outside from its large surfaces: the heap of finished meshes, traces and lines laid on a surface, panels with dark
walls in their shut lines and a board behind them, raised trim, lamps with a depth, and slabs and tubes that keep their outside out.

    H = Heap(); B = Skin(surface)                      surface: a sheet.Sheet, relief.Relief or crease.Creased; the car's right side
    q = B.lay(camera, pixels)                          a trace of one photograph where its sight lines meet the surface
    q = B.on(places)                                   a line in space laid down on it
    panel(H, B, "body", "paint", polygon, gap=.0035)
    raised(H, B, "body", "chrome", polygon, high=.004)

Everything is built on the right side, and Heap.put makes the left. recipes/cars/vinfast_limo/body.py is a whole car made this way."""

import numpy as np
import shapely
import shapely.geometry as sg
from shapely import affinity

from . import panels
from .cabin import outward, plate, tube  # noqa: F401, for the recipes
from .shapes import nrm

A = np.array


class Heap(dict):
    """{(part, finish): [(v, n, f), ...]}. mirror: True both sides, False as it is, "left" the left alone."""

    def put(s, part, finish, *meshes, mirror=True):
        other = lambda n: n[:-1] + "l" if n.endswith(("-fr", "-rr", "-r")) else n
        for m in meshes:
            v, n, f = (np.asarray(q) for q in m[:3])
            if not len(f):
                continue
            if mirror is True:                          # where the halves meet they share one normal, or the middle would show as a line
                v = np.where(np.abs(v) < [3e-4, -1, -1], 0, v)      # and one place: set in from the surface, a corner may leave the centre plane by a hair
                n = np.where((np.abs(v[:, 0]) < 1e-4)[:, None] & (np.abs(n[:, :1]) < 0.5), n * [0, 1, 1], n)
                n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            if mirror != "left":
                s.setdefault((part, finish), []).append((v, n, f))
            if mirror in (True, "left"):
                s.setdefault((other(part), other(finish)), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))


class Skin:
    """A surface with its flat map."""

    def __init__(s, surface, ends=None):
        """ends: (x, z of the nose, z of the tail). Lines within x of the middle and beyond these z are laid on straight along the car, since there
        photographs know height well and depth badly."""
        s.S, s.F, s.ends = surface, panels.Flat(surface), ends
        s.along = [s.F.to(*surface.flat0.back(q[0][:: max(1, len(q[0]) // 150)])) for q in getattr(surface, "folds", ()) if q[5] < 0.008]
        s.along = [q[len(q) // 25 : -(len(q) // 25) or None] for q in s.along]   # pressed lines sharp enough to show their triangles

    @property
    def size(s):
        return s.F.pu[-1], s.F.pv[-1]

    def beam(s, o, d):
        """Where rays first meet the surface."""
        S = s.S
        d = np.atleast_2d(A(d, float))
        d = d / np.linalg.norm(d, axis=1)[:, None]
        o = np.broadcast_to(A(o, float), d.shape)
        i = np.empty(len(d), int)
        for r in range(len(d)):
            w = S.P - o[r]
            t = w @ d[r]
            e = np.linalg.norm(w - t[:, None] * d[r], axis=1) + np.where((S.N @ d[r]) < 0, 0, 9)
            k = np.nonzero(e < e.min() + 0.03)[0]
            i[r] = k[np.argmin(t[k] + e[k] * 20)]
        u, v = S.U[i].copy(), S.V[i].copy()
        su, sv = 0.05 * (S.tu[-1] - S.tu[0]), 0.05 * (S.tv[-1] - S.tv[0])
        for _ in range(12):
            X = S.eval(u, v)
            a, b, _n = S.frame(u, v)
            x = np.linalg.solve(np.stack([a, b, -d], 2) + np.eye(3) * 1e-9, (o - X)[..., None])[..., 0]
            u = np.clip(u + np.clip(x[:, 0], -su, su), S.tu[0], S.tu[-1])
            v = np.clip(v + np.clip(x[:, 1], -sv, sv), S.tv[0], S.tv[-1])
        return s.F.to(u, v)

    def lay(s, camera, pixels, flip=None):
        """flip: the picture shows the left side; by default it is the camera's own place that says so."""
        m = A([-1.0, 1, 1]) if (camera.place[0] < 0 if flip is None else flip) else 1
        return s.beam(camera.place * m, camera.sight(A(pixels, float)) * m)

    def on(s, P, ext=0.0, n=200):
        P = A(P, float)
        if not s.ends:
            return panels.on(s.S, s.F, P, n, ext)
        from .sheet import resample

        P = resample(P, n)
        q = s.F.to(*s.S.foot(P)[:2])
        m = (P[:, 0] < s.ends[0]) & ((P[:, 2] < s.ends[1]) | (P[:, 2] > s.ends[2]))
        for way in (1, -1):
            i = np.nonzero(m & (P[:, 2] * way < 0))[0]
            if len(i):
                q[i] = s.beam(np.c_[np.maximum(P[i, 0], 1e-4), P[i, 1], np.full(len(i), -9.0 * way)], np.tile([0.0, 0, way], (len(i), 1)))
        if ext:
            k = max(4, n // 20)
            q = np.vstack([q[0] + nrm(q[0] - q[k]) * ext, q, q[-1] + nrm(q[-1] - q[-1 - k]) * ext])
        return q

    def at(s, q, inset=0.0):
        u, v = s.F.back(np.atleast_2d(q))
        return s.S.eval(u, v) - s.S.frame(u, v)[2] * np.reshape(inset, (-1, 1))

    def normal(s, q):
        return s.S.frame(*s.F.back(np.atleast_2d(q)))[2]

    def box(s, grow=0.0):
        return sg.box(-grow, -grow, s.size[0] + grow, s.size[1] + grow)

    def cut(s, poly, **k):
        return panels.cut(s.S, s.F, poly, **{"along": s.along, **k})

    def shrunk(s, poly, d):
        """Drawn back by d, but not from the car's centre plane."""
        for ax, c in s.F.sym:
            poly = poly.union(affinity.scale(poly, *((-1, 1) if ax == 0 else (1, -1)), origin=(c, 0) if ax == 0 else (0, c)).buffer(1e-5))
        return poly.buffer(-d, join_style=2).buffer(0.002).buffer(-0.002).intersection(s.box())


def tidy(p, r=0.0):
    return panels.rnd(panels.big(p.buffer(0)), r)


def outline(*lines, r=0.0):
    """A closed shape through lines, one after another."""
    return tidy(sg.Polygon(np.vstack(lines)), r)


def past(q, u, v, by=0.01):
    """A line that ends on the surface's edge runs on over it, so that it surely cuts."""
    q = A(q, float)
    for i in (0, -1):
        for k, m in ((0, u), (1, v)):
            q[i, k] = -by if q[i, k] < 0.002 else m + by if q[i, k] > m - 0.002 else q[i, k]
    return q


def each(p, least=3e-5):
    """The pieces of a shape, without crumbs and slivers thinner than 3 mm."""
    return [q for q in getattr(p, "geoms", [p]) if q.area > least and (least < 1e-5 or q.buffer(-0.0015).area > 1e-6)]


def panel(H, sk, part, finish, poly, mirror=True, dark="black", back=0.020, behind="within", **k):
    """back: how far behind it a board stands, so that no daylight comes through the shut lines; 0 for none."""
    walls = []
    for p in each(poly):
        H.put(part, finish, sk.cut(p, walls=walls, **k), mirror=mirror)
        if back:
            H.put(part, behind, sk.cut(p.buffer(0.004), gap=0, inset=back, cell=0.05, step=0.03, radius=0.001, depth=0.002), mirror=mirror)
    for m in walls:
        H.put(part, dark, m, mirror=mirror)


def raised(H, sk, part, finish, p, high, r=0.002, depth=0.012, round_=0.0, cell=0.010, step=0.004, mirror=True):
    """Trim that stands `high` proud, or lies that far in if it is less than nothing."""
    q = p if hasattr(p, "area") else tidy(sg.Polygon(p), round_)
    for g in each(q, 1e-5):
        if g.buffer(-max(r, 0.002)).area < 2e-6: continue               # nothing would be left between its rounded edges
        H.put(part, finish, sk.cut(g, gap=0, inset=-high, radius=r, depth=depth, cell=cell, step=step), mirror=mirror)


def ridged(H, sk, part, finish, p, spine, low, high, depth=0.014, cell=0.005, step=0.003, mirror=True):
    """Bright trim with a ridge: `low` proud at its edges and `high` along `spine`, a line or several, so that one flank mirrors the sky and the other the ground."""
    lines = [np.asarray(q, float) for q in (spine if np.ndim(spine[0]) == 2 else [spine])]
    for g in each(p, 1e-5):
        edge, top = g.boundary, sg.MultiLineString(lines)

        def rise(q):
            q = shapely.points(q)
            a, b = shapely.distance(q, edge), shapely.distance(q, top)
            return -(low + (high - low) * a / (a + b + 1e-6))

        H.put(part, finish, sk.cut(g, gap=0, inset=rise, radius=0.0008, depth=depth, cell=cell, step=step, along=lines), mirror=mirror)


def strip(H, sk, part, finish, line, wide, high, r=0.0015, depth=0.006, **k):
    raised(H, sk, part, finish, sg.LineString(line).buffer(wide / 2, cap_style=2, join_style=2), high, r, depth, **k)


def bowl(p, deep, rim=0.012, more=None):
    """How far in a lamp's reflector lies: slanting from its outline down to a floor, with whatever pattern `more` gives the floor."""
    b = p.boundary
    shapely.prepare(p)

    def f(q):
        d = shapely.distance(shapely.points(q), b) * np.where(shapely.contains_xy(p, q[:, 0], q[:, 1]), 1, -1)
        t = np.clip(d / rim, 0, 1)
        return deep * t * t * (3 - 2 * t) + (0 if more is None else more(q) * t)

    return f


def lamp(H, sk, part, finish, p, inset, cell=0.005, step=0.004, mirror=True):
    """A lamp's inside: `inset` says how far in it lies, a number or a function of the place."""
    for g in each(p, 1e-6):
        H.put(part, finish, sk.cut(g, gap=0, inset=inset, radius=0.0006, depth=0.002, cell=cell, step=step), mirror=mirror)


def cover(H, sk, part, p, high=0.0015, finish="lens", mirror=True):
    for g in each(p, 1e-6):
        H.put(part, finish, sk.cut(g.buffer(0.0015), gap=0, inset=-high, radius=0.0015, depth=0.004, cell=0.03, step=0.008), mirror=mirror)


def arch(H, edge, own, z0, high, deep=0.40, lip=0.012, part="body", finish="paint", behind="within"):
    """What lies behind a wheel arch. edge: the opening from foot over top to foot, down to the floor; own: the finished part of it, which alone turns in by `lip`; then a dark tunnel to x = deep. (z0, high): the wheel's middle."""
    from .sheet import resample
    from .shapes import face, lerp, skin

    mid = A([high, z0])
    o = resample(own, 96)
    inn = o - [lip, 0, 0]
    inn[:, 1:] += nrm(mid - o[:, 1:]) * 0.010
    H.put(part, finish, face(skin([o - [0.002, 0, 0], inn], 2), (o[:, 0].mean(), high, z0)))
    o = resample(edge, 96) - [lip, 0, 0]
    o[:, 1:] += nrm(mid - o[:, 1:]) * 0.010
    back = o - [0.05, 0, 0]
    H.put(part, behind, face(skin([o, back, np.c_[np.full(96, deep), lerp(back[:, 1:], mid[None], 0.02)]], [2, 3]), (0.6, high, z0)))


def mirror(H, part, c, wide=0.165, high=0.105, deep=0.068, foot=None, cap="gloss", low="trim", square=2.7):
    """A mirror: a shell round c with its lower third in another finish, the glass behind, and an arm to `foot`. square: how angular it is, 2 an egg, 6 a box. Returns what a sheet needs for the picture in it."""
    from .shapes import grid, oval

    c = A(c, float)
    out, back = nrm(A([1.0, 0, 0.16])), nrm(A([-0.16, 0, 1.0]))
    s = np.r_[0, 0.03, 0.08, 0.18, 0.35, 0.55, 0.72, 0.86, 0.95, 1.0]
    e = np.interp(square, [2, 6], [0.0, 1.0])
    full = lambda *y: np.interp(s, [0, 0.08, 0.35, 0.7, 0.9, 1], y) * (1 - e) + e * np.interp(s, [0, 0.03, 0.08, 0.92, 0.97, 1], [0.86, 0.95, 1, 1, 0.95, 0.86])
    hi, lo, dp = 0.60 * high * full(0.62, 0.90, 1, 0.92, 0.68, 0.36), 0.40 * high * full(0.90, 0.95, 1, 0.92, 0.65, 0.45), deep * full(0.68, 0.90, 1, 0.88, 0.62, 0.42)
    a = np.linspace(0, 2 * np.pi, 56, endpoint=False)
    ca, sa, pw = np.cos(a), np.sin(a), lambda v, p: np.sign(v) * np.abs(v) ** (2 / p)
    ring = []
    for k, h, l, d in zip(s, hi, lo, dp):
        ring.append(c + (k - 0.5) * wide * out + [0, (h - l) / 2, 0] + np.outer(np.where(ca > 0, 0.22 * deep * pw(ca, 7), d * pw(ca, 2.3)), back) + np.outer((h + l) / 2 * pw(sa, square), [0, 1, 0]))
    ends = [r.mean(0) + (r - r.mean(0)) * k for r, k in ((ring[0], 0.3), (ring[-1], 0.2))]
    v, n, f = grid(np.stack([ends[0], *ring, ends[1]]), closed=True)
    if ((v - v.mean(0)) * n).sum() < 0:
        n, f = -n, f[:, ::-1]
    dark = v[f].mean(1)[:, 1] < c[1] - 0.15 * high
    H.put(part, cap, (v, n, f[~dark]))
    H.put(part, low, (v, n, f[dark]))
    g = sg.box(-0.42 * wide, -0.31 * high, 0.41 * wide, 0.47 * high).buffer(-0.12 * high).buffer(0.12 * high)
    gc = c + back * 0.24 * deep + [0, 0.0, 0]
    H.put(part, "mirror", plate(g, lambda p, h: gc + p[:, :1] * out + p[:, 1:] * A([[0, 1.0, 0]]) + np.reshape(h, (-1, 1)) * back, 0.004, 0.0015, 2))
    if foot is not None:
        b = c - [0.27 * wide, 0.33 * high, 0]
        H.put(part, low, tube(A([foot, (A(foot, float) + b) / 2, b]), np.stack([oval(x, y, 20, 4) for x, y in ((0.050, 0.018), (0.040, 0.015), (0.034, 0.013))]), up=(0, 1, 0)))
    return dict(part=part, center=gc.round(4).tolist())


STROKES = dict(A=[(0, 0), (0, 1), (1, 1), (1, 0), (1, 0.45), (0, 0.45)], C=[(1, 1), (0, 1), (0, 0), (1, 0)], V=[(0, 1), (0.5, 0), (1, 1)], L=[(0, 1), (0, 0), (1, 0)], I=[(0.5, 0), (0.5, 1)], M=[(0, 0), (0, 1), (0.5, 0.35), (1, 1), (1, 0)], O=[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)], G=[(1, 1), (0, 1), (0, 0), (1, 0), (1, 0.5), (0.55, 0.5)], R=[(0, 0), (0, 1), (1, 1), (1, 0.5), (0, 0.5), (0.45, 0.5), (1, 0)], E=[(1, 1), (0, 1), (0, 0), (1, 0), (0, 0), (0, 0.5), (0.85, 0.5)], N=[(0, 0), (0, 1), (1, 0), (1, 1)])


def word(H, sk, part, finish, text, a, b, high, thick=0.0031, proud=0.003):
    """A car's name in raised strokes, not in the maker's own letters: from a to b on the flat map, along the foot of the letters."""
    a, b = A(a, float), A(b, float)
    wide = np.linalg.norm(b - a)
    way = (b - a) / wide
    step = wide / (len(text) - 0.15)
    for i, c in enumerate(text):
        if c == " ": continue
        q = A(STROKES[c], float) * [step * (0.3 if c == "I" else 0.62), high]
        q = a + np.outer(q[:, 0] + i * step, way) + np.outer(q[:, 1], [0, 1])
        H.put(part, finish, sk.cut(sg.LineString(q).buffer(thick, cap_style=2, join_style=2), gap=0, inset=-proud, radius=0.0006, depth=0.003, cell=0.02, step=0.01), mirror=False)


def block(c, size, r, yaw=0.0, taper=0.0):
    """A rounded block: size across, up and deep; r the rounding of its outline."""
    w, h, d = size
    P = sg.box(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r).buffer(r, quad_segs=6)
    a = np.radians(yaw)
    turn = A([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])

    def place(p, k):
        q = np.c_[p * (1 - taper * np.clip(-np.reshape(k, (-1, 1)) / d, 0, 1)), np.broadcast_to(np.reshape(k, -1), len(p)) + d / 2]
        return q @ turn.T + A(c)

    return plate(P, place, d, min(r, 0.022), 4)
