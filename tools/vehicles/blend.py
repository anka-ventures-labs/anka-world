"""Let two sheets flow into each other across their seam.

Sheets fitted apart can share an edge exactly and still meet at a crease. This
swaps both surfaces near the seam for one smooth section, so that a reflection
crosses the gap unbroken, and carries along whatever was cut from them.

    b = Blend(below, above, weight)
    v, n = b.carry(v, n, side, t, d, normal)

`below` and `above` are grids [along, out, 3] of each surface, sampled at even
steps from the seam outwards, with the same places along it. `weight` [along] is 0
where the sheets already agree and 1 where the crease must go.
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates

from .shapes import nrm


def steps(line, n, reach):
    """n even steps along the first `reach` metres of lines [along, k, 3]."""
    out = []
    for p in line:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        if s[-1] < reach:
            raise ValueError(f"a section of {s[-1]:.3f} m cannot blend over {reach} m")
        out.append(np.stack([np.interp(np.linspace(0, reach, n), s, p[:, i]) for i in range(3)], 1))
    return np.array(out)


class Blend:
    def __init__(self, below, above, weight, even=3.0):
        self.reach = [np.linalg.norm(np.diff(q, axis=1), axis=2).sum(1).mean() for q in (below, above)]
        self.n, k, m = len(below), below.shape[1], above.shape[1]
        old = np.concatenate([below[:, ::-1], above[:, 1:]], 1)
        s = np.r_[np.linspace(-self.reach[0], 0, k), np.linspace(0, self.reach[1], m)[1:]]
        self.s = s
        t = ((s - s[0]) / (s[-1] - s[0]))[None, :, None]
        a, b = old[:, :1], old[:, -1:]
        span = np.linalg.norm(b - a, axis=2, keepdims=True)
        ta = nrm(old[:, 1:2] - a) * span
        tb = nrm(b - old[:, -2:-1]) * span
        smooth = (
            (2 * t**3 - 3 * t**2 + 1) * a
            + (t**3 - 2 * t**2 + t) * ta
            + (3 * t**2 - 2 * t**3) * b
            + (t**3 - t**2) * tb
        )
        shift = (smooth - old) * np.asarray(weight, float)[:, None, None]
        shift = gaussian_filter1d(shift, even, axis=0, mode="nearest")
        self.old, self.new = old, old + shift
        self.way = nrm(np.cross(np.gradient(self.new, axis=0), np.gradient(self.new, axis=1)))
        # The new directions hold in the middle and hand over towards the edges.
        rim = np.minimum((s - s[0]) / self.reach[0], (s[-1] - s) / self.reach[1])
        ease = np.clip(rim / 0.6, 0, 1)
        self.share = np.asarray(weight, float)[:, None] * (ease**2 * (3 - 2 * ease))

    def _at(self, grid, t, d):
        i = np.interp(d, self.s, np.arange(len(self.s)))
        return np.stack(
            [map_coordinates(grid[..., k], [t, i], order=1, mode="nearest") for k in range(grid.shape[-1])], 1
        )

    def carry(self, v, n, side, t, d, normal):
        """Move vertices that were cut from one sheet, rims and hems with them.

        side: -1 below the seam, 1 above. t: place along the grid, as an index. d:
        metres from the seam along the sheet, NaN for a vertex that stays. normal: the
        sheet's direction there, which the vertex was shaded by.
        """
        v, n, d = v.copy(), n.copy(), np.asarray(d, float)
        on = np.isfinite(d) & (d < self.reach[side > 0]) & (t >= 0) & (t <= self.n - 1)
        t, d, normal = np.asarray(t, float)[on], side * d[on], normal[on]
        old, new = self._at(self.old, t, d), self._at(self.new, t, d)
        way = self._at(self.way, t, d)
        way *= np.sign((way * normal).sum(1).mean())
        share = self._at(self.share[..., None], t, d)
        want = nrm(normal * (1 - share) + way * share)
        # Turn each rim with its surface: the shortest turn from the old direction.
        axis = np.cross(normal, want)
        c = (normal * want).sum(1, keepdims=True)

        def turned(q):
            return q * c + np.cross(axis, q) + axis * (axis * q).sum(1, keepdims=True) / (1 + c)

        v[on] = new + turned(v[on] - old)
        n[on] = nrm(turned(n[on]))
        return v, n
