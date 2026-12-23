"""The large smooth surfaces of the car, each from a small table of rough places, then drawn onto what was measured."""
from kit import *
from scipy.interpolate import PchipInterpolator
from vehicles.sheet import Sheet


def lofted(rows, bu, bv, nu=260, nv=90, soft=None):
    """A sheet through a table of places [row][station] that all rows cross in the same order.
    u runs along a row from 0 to 1 and v across the rows, so that knots are shares of the whole."""
    T = A(rows, float)
    step = lambda a: np.r_[0, np.cumsum(a)] / a.sum()
    s = step(np.linalg.norm(np.diff(T, axis=1), axis=2).mean(0))
    t = step(np.linalg.norm(np.diff(T, axis=0), axis=2).mean(1))
    along = PchipInterpolator(s, T, axis=1)

    def init(u, v):
        P = along(u)  # [rows, points, 3]
        k = np.clip(np.searchsorted(t, v, side="right") - 1, 0, len(t) - 2)
        out = np.empty((len(u), 3))
        f = PchipInterpolator(t, P, axis=0)
        for i in range(0, len(u), 2000):
            j = np.arange(i, min(i + 2000, len(u)))
            out[j] = PchipInterpolator(t, P[:, j], axis=0)(v[j])[np.arange(len(j)), np.arange(len(j))]
        return out

    S = Sheet(np.interp(bu, np.arange(len(s)), s) if max(bu) > 1.0001 else bu, bv, init, nu, nv, soft)
    return S


def outside(S, inside_):
    """Normals away from a place inside the car."""
    if ((S.P - inside_) * S.N).sum(1).mean() < 0:
        S.sign = -S.sign
        S.grid()
    return S
