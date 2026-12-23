"""Fitting things made on one body to another body of the same mesh.

A thing (garment, hairstyle, hat) is stored in the shared rest pose on the
body it came from. To move it: every body vertex says how far it goes from
the first body to the second, the thing's vertices follow a smooth blend of
the moves nearest them, then whatever ended up inside the new body is pushed
out again without losing the folds.
"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, igl
from scipy.spatial import cKDTree
from rig import adjacency, weld
from scan import normals


def nearest(P, V, F):
    """Nearest surface point: distance, face, weights, place."""
    d, i, c = igl.point_mesh_squared_distance(P.astype(float), V.astype(float), F.astype(np.int64))[:3]
    T = V[F[i]]
    a, b, e = T[:, 1]-T[:, 0], T[:, 2]-T[:, 0], c-T[:, 0]
    aa, ab, bb, ea, eb = ((x*y).sum(1) for x, y in ((a, a), (a, b), (b, b), (e, a), (e, b)))
    D = np.maximum(aa*bb-ab*ab, 1e-20)
    y, z = (bb*ea-ab*eb)/D, (aa*eb-ab*ea)/D
    return np.sqrt(np.maximum(d, 0)), i, np.stack([1-y-z, y, z], 1).clip(0, 1), c


def transfer(V, F, body, BF, BW, allowed=None, far=.05, bend=.55):
    """Skin weights for a garment from the body under it.

    Only points that plainly lie over the body (near, and facing the same way)
    take its weights. The rest, such as the inside of a loose sleeve that lies
    against the chest, are filled in along the cloth itself. After Abdrashitov
    et al. 2023, Robust Skin Weights Transfer via Weight Inpainting.
    """
    first, back = weld(V)
    P, T = V[first], back[F]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
    f = BF if allowed is None else BF[allowed[BF].all(1)]
    N, BN = normals(P, T), normals(body, BF)
    d, i, w, _ = nearest(P, body, f)
    here = (BW[f[i]]*w[..., None]).sum(1)
    way = (BN[f[i]]*w[..., None]).sum(1)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    sure = (d < far) & ((way*N).sum(1) > bend)
    L = -igl.cotmatrix(P, T.astype(np.int64))
    M = igl.massmatrix(P, T.astype(np.int64), igl.MASSMATRIX_TYPE_VORONOI)
    M = sp.diags(1/np.maximum(M.diagonal(), 1e-9))
    Q = (L@M@L).tocsr()
    # a loose end with nothing sure on it would leave the system singular
    n, part = sp.csgraph.connected_components(adjacency(T, len(P)), False)
    for k in np.setdiff1d(np.arange(n), np.unique(part[sure])): sure |= part == k
    u, s = np.where(~sure)[0], np.where(sure)[0]
    out = here.copy()
    if len(u):
        A = Q[u][:, u]+1e-9*sp.identity(len(u))
        out[u] = sl.splu(A.tocsc()).solve(-(Q[u][:, s]@here[s]))
    out = np.maximum(out, 0)
    A = adjacency(T, len(P)); D = np.asarray(A.sum(1)).ravel()[:, None]
    for _ in range(3): out = .5*out+.5*(A@out)/np.maximum(D, 1)
    out /= out.sum(1, keepdims=True)
    return out[back], sure[back]


def follow(V, BW, W, body, other, count=24, reach=.02):
    """Move V as the body under it moves. Vertices listen to body points that
    hang on the same bones, so a sleeve does not follow the hip beside it."""
    move = other-body
    tree = cKDTree(body)
    d, i = tree.query(V, k=count*4, workers=-1)
    same = np.einsum('vkj,vj->vk', np.sqrt(BW[i]), np.sqrt(W))+1e-3       # overlap of the two sets of weights
    near = 1/(np.maximum(d-d[:, :1], 0)+reach)**2*same**4
    near /= near.sum(1, keepdims=True)
    return V+(move[i]*near[..., None]).sum(1)


def smooth_field(m, A, rounds):
    D = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    for _ in range(rounds): m = .5*m+.5*(A@m)/D
    return m


def clear(V, F, body, BF, gap, rounds=12, stiff=2., keep=None):
    """Push V out of the body to at least `gap` (a number or one per vertex),
    spreading each push over its surroundings so folds survive."""
    first, back = weld(V)
    P, T = V[first].copy(), back[F]
    n = len(P)
    gap = np.broadcast_to(gap, len(V))[first]
    A = adjacency(T, n)
    L = sp.identity(n)-sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A
    Q = (L.T@L).tocsc()
    BN = normals(body, BF)
    start = P.copy()
    held = np.zeros(n) if keep is None else keep[first].astype(float)*50
    push = np.zeros((n, 3))
    worst = 0
    for r in range(rounds):
        d, i, w, c = nearest(P, body, BF)
        way = (BN[BF[i]]*w[..., None]).sum(1); way /= np.linalg.norm(way, axis=1, keepdims=True)+1e-12
        high = ((P-c)*way).sum(1)
        short = np.maximum(gap-high, 0)*(d < .08)
        worst = short.max()
        if worst < 2e-4: break
        bad = short > 0
        want = (P-start)+way*(short*1.05)[:, None]
        # whatever was pushed stays pushed; the rest follows smoothly
        k = sp.diags(bad*4.+(np.linalg.norm(push, axis=1) > 1e-5)*.4+held+.004)
        rhs = k@np.where((held > 0)[:, None] & ~bad[:, None], 0, want*(bad | (np.linalg.norm(push, axis=1) > 1e-5))[:, None])
        push = sl.splu((k+stiff*Q).tocsc()).solve(rhs)
        P = start+push
    # nothing may be left inside: the last bit is a plain push
    d, i, w, c = nearest(P, body, BF)
    way = (BN[BF[i]]*w[..., None]).sum(1); way /= np.linalg.norm(way, axis=1, keepdims=True)+1e-12
    short = np.maximum(gap*.8-((P-c)*way).sum(1), 0)*(d < .08)
    P += way*short[:, None]
    return P[back], float(short.max())


def anchors(V, W, BW, body, BF):
    """Where on the body each vertex sits: face and weights, sought among
    faces on the same bones."""
    lead, mine = BW.argmax(1), W.argmax(1)
    out_f, out_w, dist = np.zeros(len(V), int), np.zeros((len(V), 3)), np.zeros(len(V))
    d, i, w, _ = nearest(V, body, BF)
    out_f[:], out_w[:], dist[:] = i, w, d
    return out_f, out_w, dist
