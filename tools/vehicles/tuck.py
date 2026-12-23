"""Keep what is modelled inside a car inside its measured skin."""

import numpy as np
from scipy.spatial import cKDTree


class Skin:
    """`pieces` are (v, n, f, gap): outer surfaces and how far to stay in from each.

    middle: a place inside. The skin is sampled every `step` metres."""

    def __init__(self, pieces, step=0.005, middle=(0, 0.85, 0)):
        self.step = step
        P, N, G = [], [], []
        for v, n, f, gap in pieces:
            a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            size = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
            many = np.maximum(1, np.ceil(size / step**2)).astype(int)
            i = np.repeat(np.arange(len(f)), many)
            r = np.random.default_rng(1).random((len(i), 2))
            r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
            w = np.c_[1 - r.sum(1), r]
            p = (v[f[i]] * w[..., None]).sum(1)
            m = (n[f[i]] * w[..., None]).sum(1)
            m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
            # Hems and gap walls face back or along: only the skin counts.
            out = p - np.array(middle)
            out[:, 2] *= 0.15
            out /= np.linalg.norm(out, axis=1, keepdims=True)
            keep = (m * out).sum(1) > 0.25
            P.append(p[keep])
            N.append(m[keep])
            G.append(np.full(keep.sum(), gap))
        self.p, self.n, self.gap = np.vstack(P), np.vstack(N), np.concatenate(G)
        self.tree = cKDTree(self.p)

    def over(self, v, reach=0.12):
        """How far past its place each point is, and which way is out."""
        d, i = self.tree.query(v, k=8, distance_upper_bound=reach)
        far = ~np.isfinite(d)
        i = np.where(far, 0, i)
        # Beside the skin's edge there is nothing to be inside of.
        off = np.abs(((v[:, None] - self.p[i]) * self.n[i]).sum(2))
        far |= (off < 0.8 * d) & (d > max(0.012, 2.4 * self.step))
        w = np.where(far, 0, 1 / (d + 0.002) ** 2)
        t = np.maximum(w.sum(1), 1e-9)[:, None]
        n = (self.n[i] * w[..., None]).sum(1) / t
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        h = (((v[:, None] - self.p[i]) * self.n[i]).sum(2) * w).sum(1) / t[:, 0] + (self.gap[i] * w).sum(
            1
        ) / t[:, 0]
        return np.where(far.all(1), -1, h), n

    def tuck(self, v, rounds=3):
        v = v.copy()
        worst = 0
        for _ in range(rounds):
            h, n = self.over(v)
            s = h > 0
            worst = max(worst, h.max(initial=0))
            v[s] -= n[s] * h[s, None]
        return v, worst
