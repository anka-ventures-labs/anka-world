"""Small helpers for triangle meshes that need nothing but numpy and scipy."""
import numpy as np, scipy.sparse as sp


def normals(v, f):
    """Area-weighted vertex normals."""
    n = np.zeros((len(v), 3)); fn = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    return n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12)


def adjacency(F, n):
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    a = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr()
    return ((a+a.T) > 0).astype(float)


def weld(V, digits=6):
    """First of every group of vertices that share a place, and the map to it."""
    _, first, back = np.unique(np.round(V, digits), axis=0, return_index=True, return_inverse=True)
    return first, back.ravel()
