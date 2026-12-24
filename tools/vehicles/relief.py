"""One smooth surface as heights over a simple one, on a fine grid, bent sharply only along named folds.

A car's side is all long quiet curves with a few pressed lines in it. Few knots cannot hold the lines and many knots ripple. Here every
grid place has a height of its own, held to its neighbours by bending stiffness that is let go along the folds, and pulled onto what was measured:
points in space, and outlines against the background, which the surface touches somewhere but never crosses.

    s = Relief(base, u, v)                      # base(u, v) -> places and the unit directions in which heights are counted
    s.fit(points, weight, folds=[...], outlines=[...])

It answers eval, frame and foot like vehicles.sheet.Sheet, so that vehicles.panels can cut it."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl
from scipy.interpolate import RectBivariateSpline
from scipy.spatial import cKDTree


class Relief:
    sign = 1
    square = 50.0               # how firmly `centre` is held
    quiet = (0.0, 0.0)          # metres: how much an even bend counts beside a small one, along u and v

    def __init__(s, base, gu, gv, away):
        s.gu, s.gv, s.shape, s.base = np.asarray(gu, float), np.asarray(gv, float), (len(gu), len(gv)), base
        s.tu, s.tv = s.gu[[0, -1]], s.gv[[0, -1]]
        U, V = np.meshgrid(s.gu, s.gv, indexing="ij")
        s.U, s.V = U.ravel(), V.ravel()
        s.B, s.D = base(s.U, s.V)
        s.h, s.away = np.zeros(len(s.U)), np.asarray(away, float)
        s.grid()

    def grid(s):
        """After any change of the heights."""
        s.P = s.B + s.D * s.h[:, None]
        X = s.P.reshape(*s.shape, 3)
        s.f = [RectBivariateSpline(s.gu, s.gv, X[..., k], kx=3, ky=3) for k in range(3)]
        s.N = s.frame(s.U, s.V)[2]
        if ((s.P - s.away) * s.N).sum() < 0:
            s.sign = -s.sign
            s.N = -s.N
        s.tree = cKDTree(s.P)

    def eval(s, u, v):
        u, v = np.clip(u, *s.tu), np.clip(v, *s.tv)
        return np.stack([f.ev(u, v) for f in s.f], 1)

    def frame(s, u, v):
        u, v = np.clip(u, *s.tu), np.clip(v, *s.tv)
        a, b = (np.stack([f.ev(u, v, *k) for f in s.f], 1) for k in ((1, 0), (0, 1)))
        n = np.cross(a, b)
        return a, b, s.sign * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)

    def foot(s, X, it=8):
        X = np.asarray(X, float)
        i = s.tree.query(X)[1]
        u, v = s.U[i].copy(), s.V[i].copy()
        su, sv = 3 * np.diff(s.gu).mean(), 3 * np.diff(s.gv).mean()
        for _ in range(it):
            r = X - s.eval(u, v)
            a, b, _n = s.frame(u, v)
            E, F, G, p, q = (a * a).sum(1), (a * b).sum(1), (b * b).sum(1), (r * a).sum(1), (r * b).sum(1)
            D = E * G - F * F + 1e-12
            u = np.clip(u + np.clip((G * p - F * q) / D, -su, su), *s.tu)
            v = np.clip(v + np.clip((E * q - F * p) / D, -sv, sv), *s.tv)
        return u, v, np.linalg.norm(X - s.eval(u, v), axis=1)

    def spot(s, u, v):
        """What each grid place adds at (u, v): four corners."""
        nu, nv = s.shape
        i, j = np.clip(np.searchsorted(s.gu, u) - 1, 0, nu - 2), np.clip(np.searchsorted(s.gv, v) - 1, 0, nv - 2)
        a, b = (u - s.gu[i]) / (s.gu[i + 1] - s.gu[i]), (v - s.gv[j]) / (s.gv[j + 1] - s.gv[j])
        r = np.arange(len(u))
        return sp.csr_matrix((np.r_[(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b], (np.r_[r, r, r, r], np.r_[i * nv + j, (i + 1) * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1])), (len(u), nu * nv))

    def drop(s, X, it=25):
        """(u, v, height) of points, counted in the base's own direction."""
        X = np.asarray(X, float)
        i = cKDTree(s.B).query(X)[1]
        u, v = s.U[i].copy(), s.V[i].copy()
        e = 1e-4
        for _ in range(it):
            b, d = s.base(u, v)
            h = ((X - b) * d).sum(1)
            r = X - b - d * h[:, None]
            f = lambda du, dv: (lambda q: q[0] + q[1] * h[:, None])(s.base(u + du, v + dv))
            a, c = (f(e, 0) - f(-e, 0)) / (2 * e), (f(0, e) - f(0, -e)) / (2 * e)
            E, F, G, p, q = (a * a).sum(1), (a * c).sum(1), (c * c).sum(1), (r * a).sum(1), (r * c).sum(1)
            D = E * G - F * F + 1e-12
            u, v = np.clip(u + (G * p - F * q) / D, *s.tu), np.clip(v + (E * q - F * p) / D, *s.tv)
        b, d = s.base(u, v)
        h = ((X - b) * d).sum(1)
        return u, v, h, np.linalg.norm(X - b - d * h[:, None], axis=1)

    def bend(s, folds, stiff_u, stiff_v, soft):
        """Bending in both directions and twist. folds: [(line in (u, v), how much stiffness is left on it, how wide)]."""
        nu, nv = s.shape
        U, V = s.U.reshape(s.shape), s.V.reshape(s.shape)
        q = np.ones(s.shape)
        b = s.B.reshape(*s.shape, 3)
        lu, lv = np.linalg.norm(np.diff(b, axis=0), axis=2).mean(), np.linalg.norm(np.diff(b, axis=1), axis=2).mean()
        su, sv = lu / np.diff(s.gu).mean(), lv / np.diff(s.gv).mean()
        for line, left, wide in folds:
            p = np.asarray(line, float)
            t = np.r_[0, np.cumsum(np.hypot(*(np.diff(p, axis=0) * [su, sv]).T))]
            k = np.linspace(0, t[-1], max(4, int(t[-1] / 0.004)))
            at = np.stack([np.interp(k, t, p[:, i]) * m for i, m in ((0, su), (1, sv))], 1)
            left = np.interp(k, np.linspace(0, t[-1], np.size(left)), np.atleast_1d(left))
            d, i = cKDTree(at).query(np.c_[U.ravel() * su, V.ravel() * sv])
            q = np.minimum(q, np.where(d < wide, left[i], 1).reshape(s.shape))
        if soft is not None: q = q * soft(U, V)
        D = lambda n, k: sp.diags([[(-1) ** (k - i) * [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1]][k][i] for _ in range(n - k)] for i in range(k + 1)], range(k + 1), (n - k, n), dtype=float)
        I = sp.identity
        A = sp.diags(np.sqrt(stiff_u * q[1:-1]).ravel()) @ sp.kron(D(nu, 2), I(nv)) / lu**2
        C = sp.diags(np.sqrt(stiff_v * q[:, 1:-1]).ravel()) @ sp.kron(I(nu), D(nv, 2)) / lv**2
        T = sp.diags(np.sqrt(stiff_u * stiff_v) ** 0.5 * np.sqrt(q[1:, 1:]).ravel()) @ sp.kron(D(nu, 1), D(nv, 1)) / (lu * lv)
        # And how the bending changes along the way: this is what lets light run down a car's side in one quiet band.
        E = sp.diags(np.sqrt(stiff_u * np.minimum(q[1:-2], q[2:-1])).ravel()) @ sp.kron(D(nu, 3), I(nv)) / lu**3
        G = sp.diags(np.sqrt(stiff_v * np.minimum(q[:, 1:-2], q[:, 2:-1])).ravel()) @ sp.kron(I(nu), D(nv, 3)) / lv**3
        return lu * lv * (A.T @ A + C.T @ C + 2 * T.T @ T + s.quiet[0] ** 2 * (E.T @ E) + s.quiet[1] ** 2 * (G.T @ G))

    def fit(s, points, weight=1.0, folds=(), outlines=(), hold=1.0, stiff=(3e-3, 1e-3), soft=None, centre=(), rounds=6, reach=0.12):
        """stiff: along u and v; higher is stiffer. centre: "u0", "u1" or "v0" where the car's centre plane cuts the surface squarely.
        Returns how far it stays from each point, in metres."""
        nu, nv = s.shape
        w = np.broadcast_to(np.asarray(weight, float), len(points))
        u, v, h, off = s.drop(points)
        ok = off < 0.01
        s.left_out = int((~ok).sum())
        R = s.spot(u[ok], v[ok])
        K = s.bend(folds, *stiff, soft)
        # Bending is about the car's shape, not about the heights over the base: the base's own bends count as well.
        bent = sum(sp.diags(s.D[:, k]) @ (K @ s.B[:, k]) for k in range(3))
        M0 = sum(sp.diags(s.D[:, k]) @ K @ sp.diags(s.D[:, k]) for k in range(3)) + R.T @ sp.diags(w[ok]) @ R + 1e-9 * sp.identity(nu * nv)
        r0 = R.T @ (w[ok] * h[ok]) - bent
        for c in centre:
            if c == "v0":
                E = sp.kron(sp.identity(nu), sp.csr_matrix(([1.0, -1.0], ([0, 0], [0, 1])), (1, nv)))
                M0 = M0 + s.square * E.T @ E
                continue
            on = np.arange(nv) if c == "u0" else np.arange(nv) + (nu - 1) * nv
            by = on + nv if c == "u0" else on - nv
            E = sp.csr_matrix((np.r_[np.ones(nv), -np.ones(nv)], (np.r_[np.arange(nv)] .tolist() * 2, np.r_[on, by])), (nv, nu * nv))
            M0 = M0 + s.square * E.T @ E
        s.h = sl.spsolve((M0).tocsc(), r0)
        s.grid()
        for turn in range(rounds if outlines else 0):
            M, r = M0 + 0.3 * sp.identity(nu * nv), r0 + 0.3 * s.h
            s.miss = []
            for q in outlines:
                out, share = _touch(s, q)
                k = np.abs(out) < reach
                s.miss.append(np.where(k, out, np.nan))
                if not k.any(): continue
                m = q["off"][k]
                T = sum(sp.diags(m[:, a]) @ share[k] @ sp.diags(s.D[:, a]) for a in range(3))
                g = m @ q["at"] - q.get("back", 0.0)
                M = M + hold * q.get("weight", 1.0) * (T.T @ T)
                r = r + hold * q.get("weight", 1.0) * T.T @ (g - (m * (share[k] @ s.B)).sum(1))
            s.h = sl.spsolve(M.tocsc(), r)
            s.grid()
        return np.linalg.norm(points - s.eval(u, v), axis=1)


def _touch(s, q, wide=0.02, soft=0.0015):
    w = s.P - q["at"]
    depth = q["ray"] @ w.T
    side = np.abs(q["along"] @ w.T) / np.maximum(depth, 0.1) * np.median(depth)
    out = np.where((side < wide) & (depth > 0), q["off"] @ w.T + q.get("back", 0.0), -9.0)
    if q["where"] is not None: out[:, ~q["where"](s.P)] = -9.0
    top = out.max(1)
    share = np.where(out > top[:, None] - 6 * soft, np.exp((out - top[:, None]) / soft), 0)
    return top, sp.csr_matrix(share / share.sum(1, keepdims=True))
