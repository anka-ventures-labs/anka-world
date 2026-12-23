"""A closed, rounded part carved from its outlines in several photographs.

Mirrors, lamps, handles and bottles have no lines to triangulate: what a photograph
shows of them is an outline. Each short piece of outline, with the camera, makes a
plane that just touches the part. ``fit`` finds the smoothest body that touches all of
them, and the small misplacement of each photograph along the way. ``Body`` is that
shape, ``split`` and ``piece`` cut it into panels with rounded edges and dark gaps.

Take outlines from many directions, and check first that the part is in the same
position in all of them: a door mirror may be folded in some and open in others.
"""

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import HalfspaceIntersection, cKDTree


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def sphere(k):
    """Directions spread evenly over a sphere, and the triangles between them."""
    p = (1 + 5**0.5) / 2
    v = [[-1, p, 0], [1, p, 0], [-1, -p, 0], [1, -p, 0], [0, -1, p], [0, 1, p]]
    v += [[0, -1, -p], [0, 1, -p], [p, 0, -1], [p, 0, 1], [-p, 0, -1], [-p, 0, 1]]
    f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4]]
    f += [[11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8]]
    f += [[3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    v, f = unit(np.array(v, float)), np.array(f)
    for _ in range(k):
        e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        u, inv = np.unique(e, axis=0, return_inverse=True)
        m = inv.reshape(3, -1) + len(v)
        v = np.vstack([v, unit(v[u].sum(1))])
        a, b, c = f.T
        f = np.vstack([np.c_[a, m[0], m[2]], np.c_[b, m[1], m[0]], np.c_[c, m[2], m[1]], m.T])
    return v, f


class _Ball:
    """Values on a sphere: how to read between them and how unevenly a body bends."""

    def __init__(self, k=4):
        self.v, self.f = sphere(k)
        n = len(self.v)
        i, j, w, area = [], [], [], np.zeros(n)
        for q in range(3):
            a, b, c = self.f[:, q], self.f[:, (q + 1) % 3], self.f[:, (q + 2) % 3]
            s, t = self.v[a] - self.v[c], self.v[b] - self.v[c]
            r = np.linalg.norm(np.cross(s, t), axis=1)
            i += [a, b]
            j += [b, a]
            w += [(s * t).sum(1) / r / 2] * 2
            np.add.at(area, a, r / 6)
        lap = sp.csr_matrix((np.concatenate(w), (np.concatenate(i), np.concatenate(j))), (n, n))
        lap = sp.diags(1 / area) @ (lap - sp.diags(np.asarray(lap.sum(1)).ravel()))
        self.area = area
        # the sum of the two radii of curvature, for a body known by its reach
        self.radii = (lap + 2 * sp.eye(n)).tocsr()
        self.tree = cKDTree(self.v[self.f].mean(1))

    def read(self, d):
        """Weights that give the reach in directions ``d`` from the reach at the points."""
        _, near = self.tree.query(d, k=6)
        w = np.zeros((len(d), 3))
        face = np.zeros(len(d), int)
        best = np.full(len(d), -9.0)
        for q in range(near.shape[1]):
            t = self.v[self.f[near[:, q]]].transpose(0, 2, 1)
            x = np.linalg.solve(t, d[..., None])[..., 0]
            m = x.min(1) > best
            best[m], w[m], face[m] = x.min(1)[m], x[m], near[m, q]
        rows = np.repeat(np.arange(len(d)), 3)
        return sp.csr_matrix((w.ravel(), (rows, self.f[face].ravel())), (len(d), len(self.v)))


def fit(origin, normal, photo, centre, slack=0.004, bend=1e-3, close=0.0015, rounds=8):
    """The smoothest body touched by planes through ``origin`` with ``normal``.

    ``photo`` names the photograph each plane came from and ``slack`` says how far one
    may be misplaced, in metres (a number, or one per name). ``centre`` is any point well
    inside. Returns directions, reach, the miss of each plane, and each photo's move.
    """
    ball = _Ball()
    d = ((origin - centre) * normal).sum(1)
    n = normal * np.sign(d)[:, None]
    d = np.abs(d)
    names = list(dict.fromkeys(photo))
    at = np.array([names.index(q) for q in photo])
    cols = (at[:, None] * 3 + np.arange(3)).ravel()
    move = sp.csr_matrix((n.ravel(), (np.repeat(np.arange(len(d)), 3), cols)), (len(d), 3 * len(names)))
    a = sp.hstack([ball.read(n), move]).tocsr()
    give = [slack if np.isscalar(slack) else slack.get(q, 0.004) for q in names]
    hold = sp.diags(np.repeat([20 * (0.001 / g) ** 2 for g in give], 3))
    k, area, m = ball.radii, sp.diags(ball.area), len(ball.v)
    w, hollow = np.ones(len(d)), np.zeros(m)
    for _ in range(rounds):
        rough = bend * (k.T @ area @ k + 30 * k.T @ sp.diags(hollow) @ area @ k)
        q = a.T @ sp.diags(w) @ a + sp.block_diag([rough, hold])
        x = spsolve(q.tocsc(), a.T @ (w * d))
        miss = a @ x - d
        reach = x[:m]
        hollow = np.where(k @ reach < 0, 2 * hollow + 1, 0)
        w = 1 / np.maximum(1, np.abs(miss) / close)
    moves = {q: x[m + 3 * i : m + 3 * i + 3] for i, q in enumerate(names)}
    return ball.v, reach, miss, moves


class Body:
    """A convex body held between planes: ``n`` the directions, ``d`` the reach along each."""

    def __init__(self, centre, n, d):
        self.centre, self.n, self.d = np.asarray(centre, float), np.asarray(n), np.asarray(d)

    def reach(self, v):
        out = []
        for i in range(0, len(v), 800):
            q = v[i : i + 800] @ self.n.T
            out.append(np.where(q > 0.01, self.d / np.maximum(q, 0.01), 9.0).min(1))
        return np.concatenate(out)

    def mesh(self, k=6, soften=6):
        """Points, normals and triangles; ``soften`` passes take the facets out of the normals."""
        u, f = sphere(k)
        v = self.centre + u * self.reach(u)[:, None]
        n = normals(v, f)
        e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        e = np.vstack([e, e[:, ::-1]])
        a = sp.csr_matrix((np.ones(len(e)), e.T), (len(v),) * 2)
        a = sp.diags(1 / np.asarray(a.sum(1)).ravel()) @ a
        for _ in range(soften):
            n = unit(n + a @ n)
        return v, n, f


def normals(v, f):
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for q in range(3):
        np.add.at(n, f[:, q], g)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]


def split(v, n, f, s, keep=False):
    """Cut along ``s`` = 0, dropping what lies below unless ``keep``."""
    s = np.where(np.abs(s) < 1e-7, 0, s)
    up = s[f] > 0
    dn = s[f] < 0
    cross = up.any(1) & dn.any(1)
    out = [f[~cross & (up.any(1) | keep)]]
    g = f[cross]
    e = np.sort(np.vstack([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), axis=1)
    e = np.unique(e[s[e[:, 0]] * s[e[:, 1]] < 0], axis=0)
    t = (s[e[:, 0]] / (s[e[:, 0]] - s[e[:, 1]]))[:, None]
    new = {(a, b): len(v) + i for i, (a, b) in enumerate(e.tolist())}
    v2 = np.vstack([v, v[e[:, 0]] * (1 - t) + v[e[:, 1]] * t])
    n2 = np.vstack([n, unit(n[e[:, 0]] * (1 - t) + n[e[:, 1]] * t)])
    extra = []
    for tri in g.tolist():
        sides = {1: [], -1: []}
        for a, b in zip(tri, tri[1:] + tri[:1]):
            if s[a] >= 0:
                sides[1].append(a)
            if s[a] <= 0:
                sides[-1].append(a)
            if s[a] * s[b] < 0:
                c = new[(min(a, b), max(a, b))]
                sides[1].append(c)
                sides[-1].append(c)
        for way, p in sides.items():
            if way > 0 or keep:
                extra += [[p[0], p[i], p[i + 1]] for i in range(1, len(p) - 1)]
    f2 = np.vstack(out + [np.array(extra, int).reshape(-1, 3)])
    used, inv = np.unique(f2, return_inverse=True)
    return v2[used], n2[used], inv.reshape(-1, 3)


def piece(v, n, f, cuts, wall=0.006):
    """What is left above every cut, with rounded edges and a wall going in at each.

    ``cuts`` are pairs: a function giving the distance above the cut, and the radius of
    the edge there.
    """
    for s, r in cuts:
        v, n, f = split(v, n, f, s(v))
        for q in (0.12, 0.35, 0.65, 1.0):
            v, n, f = split(v, n, f, s(v) - q * r, keep=True)
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, i, c = np.unique(np.sort(e, axis=1), axis=0, return_index=True, return_counts=True)
    rim = e[i[c == 1]]
    p, m = v.copy(), n.copy()
    parts = []
    for s, r in cuts:
        h = 1e-5
        away = -np.stack([(s(v + h * a) - s(v - h * a)) / (2 * h) for a in np.eye(3)], 1)
        away = unit(away - (away * n).sum(1)[:, None] * n)
        t = np.clip(1 - s(v) / r, 0, 1)
        c = np.sqrt(1 - t**2)
        p -= n * (r * (1 - c))[:, None]
        m = m * c[:, None] + away * t[:, None]
        on = rim[(s(v)[rim] < 1e-6).all(1)]
        if len(on):
            u, inv = np.unique(on, return_inverse=True)
            a, b = inv.reshape(-1, 2).T
            k = len(u)
            q = np.vstack([p[u], p[u] - n[u] * wall])
            parts.append(
                (q, np.vstack([away[u]] * 2), np.vstack([np.c_[b, a, a + k], np.c_[b, a + k, b + k]]))
            )
    base = len(p)
    vs, ns, fs = [p], [unit(m)], [f]
    for q, g, t in parts:
        vs.append(q)
        ns.append(g)
        fs.append(t + base)
        base += len(q)
    return np.vstack(vs), np.vstack(ns), np.vstack(fs)


def opened(n, d, radius, k=5):
    """Round every edge and corner of the shape between planes to ``radius``.

    Use the planes that were measured and nothing else: directions no photograph speaks
    for are where the part turns a corner, and guessing a smooth reach there cuts it off.
    """
    corners = HalfspaceIntersection(np.c_[n, radius - d], np.zeros(3)).intersections
    u, _ = sphere(k)
    return u, (u @ corners.T).max(1) + radius
