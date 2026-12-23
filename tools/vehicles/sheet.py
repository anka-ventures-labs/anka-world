"""A smooth body surface through measured points and lines: one bicubic B-spline.

    s = Sheet(bu, bv, lambda u, v: rough points)
    s.fit(points, centre=("u0",))
    s.foot(points), s.eval(u, v), s.frame(u, v)

`bu`, `bv` are the knot places: put them closer together where the body turns
tightly. A maker's own surfaces are smooth over a metre or more, so few knots and
some stiffness give truer reflections than many knots that follow every error.
"""

import numpy as np
import scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.interpolate import BSpline
from scipy.spatial import cKDTree


def knots(br):
    br = np.asarray(br, float)
    return np.r_[[br[0]] * 3, br, [br[-1]] * 3]


def rows(t, x, d=0):
    """Sparse basis rows, or their d-th derivative."""
    n = len(t) - 4
    x = np.clip(x, t[0], t[-1] - 1e-9)
    if d == 0:
        return BSpline.design_matrix(x, t, 3).tocsr()
    c = np.eye(n)
    return sp.csr_matrix(BSpline(t, c, 3).derivative(d)(x))


def kr(A, B):
    """Row-wise Kronecker product of two sparse matrices with four entries a row."""
    A = A.tocsr()
    B = B.tocsr()
    n = A.shape[0]
    a = A.toarray()
    b = B.toarray()
    ia = np.argsort(-np.abs(a), 1)[:, :4]
    ib = np.argsort(-np.abs(b), 1)[:, :4]
    r = np.arange(n)[:, None]
    va = a[r, ia]
    vb = b[r, ib]
    col = (ia[:, :, None] * B.shape[1] + ib[:, None, :]).reshape(n, -1)
    val = (va[:, :, None] * vb[:, None, :]).reshape(n, -1)
    return sp.csr_matrix(
        (val.ravel(), (np.repeat(np.arange(n), 16), col.ravel())), shape=(n, A.shape[1] * B.shape[1])
    )


class Sheet:
    sign = 1

    def __init__(s, bu, bv, init, nu=260, nv=90, soft=None):
        s.soft = soft
        s.tu, s.tv = knots(bu), knots(bv)
        s.nu, s.nv = len(s.tu) - 4, len(s.tv) - 4
        # sample parameters follow the knots so that fine regions get more samples
        s.gu = np.interp(np.linspace(0, 1, nu), np.linspace(0, 1, len(bu)), bu)
        s.gv = np.interp(np.linspace(0, 1, nv), np.linspace(0, 1, len(bv)), bv)
        U, V = np.meshgrid(s.gu, s.gv, indexing="ij")
        s.U, s.V = U.ravel(), V.ravel()
        s.G = kr(rows(s.tu, s.U), rows(s.tv, s.V))
        s.Gu = kr(rows(s.tu, s.U, 1), rows(s.tv, s.V))
        s.Gv = kr(rows(s.tu, s.U), rows(s.tv, s.V, 1))
        s.shape = (nu, nv)
        P = init(s.U, s.V)
        s.fair = s._fair()
        A = s.G.T @ s.G + 1e-3 * s.fair
        s.C = np.stack([sl.spsolve(A.tocsc(), s.G.T @ P[:, i]) for i in range(3)], 1)
        s.grid()

    def _fair(s):
        """Second and third differences on the net, scaled by the local spacing so
        that fine knots do not stiffen the sheet. `soft(u, v)` loosens places."""

        def D(t, n, k):
            g = np.array([t[i + 1 : i + 4].mean() for i in range(n)])
            M = sp.identity(n, format="csr")
            for _ in range(k):
                h = np.diff(g)
                M = sp.diags(1 / h) @ (M[1:] - M[:-1])
                g = (g[1:] + g[:-1]) / 2
            return M

        s.g = lambda t, n: np.array([t[i + 1 : i + 4].mean() for i in range(n)])
        hu = np.gradient(s.g(s.tu, s.nu))
        hv = np.gradient(s.g(s.tv, s.nv))
        s.F = []
        gu, gv = s.g(s.tu, s.nu), s.g(s.tv, s.nv)
        GU, GV = np.meshgrid(gu, gv, indexing="ij")
        q = np.ones(s.nu * s.nv) if s.soft is None else s.soft(GU.ravel(), GV.ravel())
        Q = q.reshape(s.nu, s.nv)
        av = lambda k, ax: sp.diags(
            np.exp(
                np.apply_along_axis(
                    lambda r: np.convolve(r, np.ones(k + 1) / (k + 1), "valid"), ax, np.log(Q)
                )
            ).ravel()
        )
        for k, w in ((2, 0.15), (3, 1.0)):
            Du, Dv = D(s.tu, s.nu, k), D(s.tv, s.nv, k)
            mid = lambda h, k: np.convolve(h, np.ones(k + 1) / (k + 1), "valid")
            s.F.append(
                w
                * av(k, 0)
                @ sp.kron(sp.diags(mid(hu, k) ** (k - 0.5)) @ Du, sp.diags(np.sqrt(hv / hv.mean())))
            )
            s.F.append(
                w
                * av(k, 1)
                @ sp.kron(sp.diags(np.sqrt(hu / hu.mean())), sp.diags(mid(hv, k) ** (k - 0.5)) @ Dv)
            )
        s.F.append(
            0.5
            * sp.kron(
                sp.diags(mid(hu, 1) ** 0.5) @ D(s.tu, s.nu, 1),
                sp.diags(mid(hv, 1) ** 0.5) @ D(s.tv, s.nv, 1),
            )
        )
        return sum(f.T @ f for f in s.F)

    def eval(s, u, v, C=None):
        C = s.C if C is None else C
        return kr(rows(s.tu, u), rows(s.tv, v)) @ C

    def row(s, u, v):
        """What each control point adds at (u, v)."""
        return kr(rows(s.tu, u), rows(s.tv, v))

    def frame(s, u, v):
        """Both tangents and the outward normal."""
        a = kr(rows(s.tu, u, 1), rows(s.tv, v)) @ s.C
        b = kr(rows(s.tu, u), rows(s.tv, v, 1)) @ s.C
        n = np.cross(a, b)
        return a, b, s.sign * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)

    def grid(s):
        s.P = s.G @ s.C
        a, b = s.Gu @ s.C, s.Gv @ s.C
        n = np.cross(a, b)
        s.N = s.sign * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
        s.tree = cKDTree(s.P)
        return s.P, s.N

    def foot(s, X, it=6):
        """(u, v, distance) of the nearest place on the sheet to each point."""
        d, i = s.tree.query(X)
        u, v = s.U[i].copy(), s.V[i].copy()
        for _ in range(it):
            r = X - s.eval(u, v)
            a, b, _n = s.frame(u, v)
            E, F, G = (a * a).sum(1), (a * b).sum(1), (b * b).sum(1)
            p, q = (r * a).sum(1), (r * b).sum(1)
            D = E * G - F * F + 1e-12
            u = np.clip(u + np.clip((G * p - F * q) / D, -0.02, 0.02), s.tu[0], s.tu[-1])
            v = np.clip(v + np.clip((E * q - F * p) / D, -0.05, 0.05), s.tv[0], s.tv[-1])
        return u, v, np.linalg.norm(X - s.eval(u, v), axis=1)

    def fit(s, points, weight=1.0, stiff=1e-4, centre=(), rounds=6):
        """Move the sheet onto measured points. Returns how far it stays from each.

        weight: one number or one per point. stiff: higher for smoother. centre: edges
        that lie on the car's centre plane, of "u0", "u1", "v0", "v1"; the sheet
        crosses it squarely there, so that its reflection goes on without a crease.
        """
        X = np.asarray(points, float)
        w = np.broadcast_to(np.asarray(weight, float), len(X))
        net = np.arange(s.nu * s.nv).reshape(s.nu, s.nv)
        edge = dict(u0=net[:2], u1=net[:-3:-1], v0=net[:, :2].T, v1=net[:, :-3:-1].T)
        free = sp.identity(net.size, format="csr")
        on, beside = [np.concatenate([edge[c][k] for c in centre] or [[]]).astype(int) for k in (0, 1)]
        hold = 1e4 * len(X)
        flat = hold * (free[on].T @ free[on])
        square = hold * ((free[on] - free[beside]).T @ (free[on] - free[beside]))
        for _ in range(rounds):
            u, v, _d = s.foot(X)
            R = s.row(u, v)
            M = R.T @ sp.diags(w) @ R + stiff * len(X) / len(s.U) * s.fair
            for k, held in enumerate((flat, square, square)):
                s.C[:, k] = sl.spsolve((M + held).tocsc(), R.T @ (w * X[:, k]))
            s.grid()
        return s.foot(X)[2]


def resample(P, n):
    """n even steps along a 3-D line."""
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, P[:, i]) for i in range(3)], 1)


def chain(*c):
    """Lines that share their ends, as one."""
    return np.concatenate([np.asarray(p)[(0 if i == 0 else 1) :] for i, p in enumerate(c)])
