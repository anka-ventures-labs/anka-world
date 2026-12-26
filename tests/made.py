"""Made-up shapes that more than one test needs."""

import numpy as np


def ball(radius, at, n=60):
    """Places, directions and triangles of a ball."""
    a, b = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n), indexing="ij")
    way = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
    k = (np.arange(n - 1)[:, None] * 2 * n + np.arange(2 * n - 1)).ravel()
    return way * radius + at, way, np.r_[np.c_[k, k + 1, k + 2 * n], np.c_[k + 1, k + 2 * n + 1, k + 2 * n]]
