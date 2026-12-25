"""Pressed creases on a smooth sheet.

A maker folds a line into a door that is otherwise smooth over a metre. Knots close enough to
draw it would make the whole sheet wavy, so the fold is added on top: highest on its line, gone
at `wide` on each side, where it meets the sheet without an edge.

    side = Creased(sheet, [dict(line=flat_points, high=0.006, wide=(0.10, 0.25))])
    panels.cut(side, Flat(side), ...)            # wherever a Sheet was used

line: places in panels.Flat metres, from one end of the crease to the other. high: metres the
line stands out (negative: sunk), one number or one per point; let it end at 0 for a crease that
dies away. wide: metres to its left and right, seen along the line, each one number or one per
point. sharp: radius of the fold.

Or a crease known by the lean of the paint on either side, as `lean.Strip.fold` makes it: dict(line, across, rise), where rise[point of the line][place in
`across`] is the height in metres and `across` runs from the right of the line (negative) to its left.
table: metres. The heights are then read once onto a grid this fine and taken from there, some fifty times as fast, for sheets on which many lines are laid.
"""

import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.spatial import cKDTree

from .panels import Flat


class Creased:
    table = None  # a recipe may derive from this with heights of its own and never call __init__

    def __init__(self, sheet, folds, table=None):
        self.base, self.flat0, self.folds, self.table = sheet, Flat(sheet), [], None
        for q in folds:
            p = np.asarray(q["line"], float)
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            t = np.linspace(0, s[-1], max(60, int(s[-1] / 0.004)))
            at = np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], 1)
            way = np.gradient(at, axis=0)
            way /= np.linalg.norm(way, axis=1)[:, None]
            if "rise" in q:
                self.folds.append((at, way, RectBivariateSpline(s, q["across"], q["rise"], kx=3, ky=3), t, q["across"], None, cKDTree(at)))
                continue
            each = lambda a: np.interp(t, s, np.broadcast_to(np.asarray(a, float), len(p)))
            self.folds.append((at, way, each(q["high"]), each(q["wide"][0]), each(q["wide"][1]), q.get("sharp", 0.003), cKDTree(at)))
        if table:
            x, y = (np.linspace(0, p[-1], max(8, int(p[-1] / table))) for p in (self.flat0.pu, self.flat0.pv))
            q = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2)
            high = np.concatenate([self.rise(q[i:i + 200000]) for i in range(0, len(q), 200000)])
            self.table = RectBivariateSpline(x, y, high.reshape(len(x), len(y)))
        self.grid()

    def __getattr__(self, name):
        if name == "base":
            raise AttributeError(name)
        return getattr(self.base, name)

    def rise(self, p):
        """How far each flat place stands out of the sheet."""
        if self.table is not None:
            return self.table.ev(p[:, 0], p[:, 1])
        out = np.zeros(len(p))
        for at, way, high, left, right, sharp, tree in self.folds:
            _, i = tree.query(p)
            along = ((p - at[i]) * way[i]).sum(1)
            # Read between the samples. From the nearest one alone a fold that tapers climbs in steps of some hundredths of a millimetre,
            # nothing to a ruler and ragged marks in gloss paint.
            step = np.linalg.norm(at[1] - at[0])
            k = np.clip(i + along / step, 0, len(at) - 1)
            between = lambda a: np.interp(k, np.arange(len(at)), a)
            t = np.stack([between(way[:, 0]), between(way[:, 1])], 1)
            t /= np.linalg.norm(t, axis=1)[:, None]
            w = p - np.stack([between(at[:, 0]), between(at[:, 1])], 1)
            d = t[:, 0] * w[:, 1] - t[:, 1] * w[:, 0]
            if sharp is None:
                table, s, across = high, left, right
                over = np.where((k == 0) | (k == len(at) - 1), np.abs((w * t).sum(1)), 0)
                out += np.where((d > across[0]) & (d < across[-1]), table.ev(between(s), d), 0) * np.clip(1 - over / 0.1, 0, 1) ** 2
                continue
            wide = np.where(d > 0, between(left), between(right))
            # Beyond an end only its own height, fading with the distance from it.
            far = np.hypot(d, np.where((k == 0) | (k == len(at) - 1), (w * t).sum(1), 0))
            r = np.sqrt(far**2 + sharp**2) - sharp
            out += between(high) * np.clip(1 - r / wide, 0, 1) ** 2
        return out

    def eval(self, u, v):
        return self.base.eval(u, v) + self.base.frame(u, v)[2] * self.rise(self.flat0.to(u, v))[:, None]

    def frame(self, u, v):
        b = self.base
        if self.table is not None:
            p, (e, f, m) = self.flat0.to(u, v), b.frame(u, v)
            h = 1e-4
            e = e + (self.table.ev(p[:, 0], p[:, 1], dx=1) * (self.flat0.to(u + h, v)[:, 0] - self.flat0.to(u - h, v)[:, 0]) / (2 * h))[:, None] * m
            f = f + (self.table.ev(p[:, 0], p[:, 1], dy=1) * (self.flat0.to(u, v + h)[:, 1] - self.flat0.to(u, v - h)[:, 1]) / (2 * h))[:, None] * m
            n = np.cross(e, f)
            return e, f, b.sign * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
        e = []
        for k, (x, t) in enumerate(((u, b.tu), (v, b.tv))):
            h = 0.0012 / (np.linalg.norm(b.frame(u, v)[k], axis=1) + 1e-9)
            lo, hi = np.maximum(x - h, t[0]), np.minimum(x + h, t[-1])
            a = (self.eval(hi, v) - self.eval(lo, v)) if k == 0 else (self.eval(u, hi) - self.eval(u, lo))
            e.append(a / np.maximum(hi - lo, 1e-9)[:, None])
        n = np.cross(*e)
        return e[0], e[1], b.sign * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)

    def grid(self):
        self.P = self.eval(self.base.U, self.base.V)
        self.N = self.frame(self.base.U, self.base.V)[2]
        self.tree = cKDTree(self.P)
        return self.P, self.N

    def foot(self, X, it=6):
        """(u, v, distance) of the nearest place, as Sheet.foot gives it."""
        X = np.asarray(X, float)
        _, i = self.tree.query(X)
        b, u, v = self.base, self.base.U[i].copy(), self.base.V[i].copy()
        for _ in range(it):
            r = X - self.eval(u, v)
            a, c, _n = self.frame(u, v)
            E, F, G = (a * a).sum(1), (a * c).sum(1), (c * c).sum(1)
            p, q = (r * a).sum(1), (r * c).sum(1)
            D = E * G - F * F + 1e-12
            u = np.clip(u + np.clip((G * p - F * q) / D, -0.02, 0.02), b.tu[0], b.tu[-1])
            v = np.clip(v + np.clip((E * q - F * p) / D, -0.05, 0.05), b.tv[0], b.tv[-1])
        return u, v, np.linalg.norm(X - self.eval(u, v), axis=1)
