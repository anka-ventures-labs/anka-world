"""Orthographic samples of exported surfaces. Coordinates and depths in metres."""

import numpy as np


def depth(vertices, faces, across, along, axis=1, sign=1):
    """Highest signed depth for each pair of sample coordinates, -inf in air.

    Axis 1 looks down from +Y onto X,Z. Axis 2 and sign -1 look from
    the front onto X,Y. Counts either winding. Uses a bounded tile of
    grid points at a time to avoid a points-by-triangles allocation.
    """
    if axis not in (0, 1, 2) or sign not in (-1, 1):
        raise ValueError("Invalid sight line")
    u, v = (np.asarray(a, dtype=float) for a in (across, along))
    for a in (u, v):
        if a.ndim != 1 or not np.isfinite(a).all() or np.any(np.diff(a) <= 0):
            raise ValueError("Sample coordinates must be finite and increasing")
    z = np.full((len(v), len(u)), -np.inf)
    order = [i for i in range(3) if i != axis] + [axis]
    points = np.asarray(vertices, dtype=float)[:, order]
    tri = points[faces]
    lo, hi = tri.min(axis=1), tri.max(axis=1)
    # Include vertices that fall on a grid line up to roundoff.
    x0, y0 = np.searchsorted(u, lo[:, 0] - 1e-12), np.searchsorted(v, lo[:, 1] - 1e-12)
    x1 = np.searchsorted(u, hi[:, 0] + 1e-12, side="right")
    y1 = np.searchsorted(v, hi[:, 1] + 1e-12, side="right")
    # Small body triangles usually cover only a handful of sample points.
    count = (x1 - x0) * (y1 - y0)
    for start in range(0, len(v), 32):
        end = min(start + 32, len(v))
        active = np.flatnonzero((count > 0) & (y0 < end) & (y1 > start))
        for group in range(0, len(active), 1024):
            take = active[group:group + 1024]
            width = x1[take] - x0[take]
            row = np.maximum(start, y0[take])
            size = width * (np.minimum(y1[take], end) - row)
            slot = np.repeat(np.arange(len(take)), size)
            i = take[slot]
            offset = np.arange(len(i)) - (np.cumsum(size) - size)[slot]
            col = x0[i] + offset % width[slot]
            r = row[slot] + offset // width[slot]
            p, q, t = tri[i].transpose(1, 2, 0)
            a, b = q - p, t - p
            det = a[0] * b[1] - a[1] * b[0]
            live = np.abs(det) > 1e-15
            det[~live] = 1
            dx, dy = u[col] - p[0], v[r] - p[1]
            s = (dx * b[1] - dy * b[0]) / det
            h = (dy * a[0] - dx * a[1]) / det
            keep = live & (s >= -1e-9) & (h >= -1e-9) & (s + h <= 1 + 1e-9)
            level = sign * (p[2] + a[2] * s + b[2] * h)
            np.maximum.at(z, (r[keep], col[keep]), level[keep])
    return z
