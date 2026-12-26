"""A sheet's own samples as a mesh, to look at before anything is cut from it."""
import numpy as np


def grid(S):
    n, m = S.shape; i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); f = np.r_[np.c_[a, b, c], np.c_[a, c, d]]
    g = np.cross(S.P[f[:, 1]] - S.P[f[:, 0]], S.P[f[:, 2]] - S.P[f[:, 0]]); return S.P, S.N, f if np.einsum("ij,ij", g, S.N[f[:, 0]]) > 0 else f[:, ::-1]
