"""A sheet through a table of places [row][station], as in the other recipes: u counts stations and v counts rows, so knots are named by them."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from vehicles.sheet import Sheet


def lofted(rows, bu, bv, nu=260, nv=90):
    T = np.array(rows, float)
    m, n = T.shape[:2]
    along = PchipInterpolator(np.arange(n), T, axis=1)

    def init(u, v):
        P = along(u)
        out = np.empty((len(u), 3))
        for i in range(0, len(u), 2000):
            j = np.arange(i, min(i + 2000, len(u)))
            out[j] = PchipInterpolator(np.arange(m), P[:, j], axis=0)(v[j])[np.arange(len(j)), np.arange(len(j))]
        return out

    return Sheet(bu, bv, init, nu, nv)
