"""Fitting things made on one body to another body of the same mesh.

A thing (garment, hairstyle, hat) is stored in the shared rest pose on the
body it came from. To move it: every body vertex says how far it goes from
the first body to the second, the thing's vertices follow a smooth blend of
the moves nearest them, then whatever ended up inside the new body is pushed
out again without losing the folds.
"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, igl
from scipy.spatial import cKDTree
from trimath import adjacency, weld, normals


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


def unfrayed(V, T, r):
    """Cloth without the shreds along its open edges: what hangs on by a strip narrower than twice `r` goes, the rest
    keeps its edge. Distances run along the cloth."""
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); u, k = np.unique(np.sort(e, 1), axis=0, return_counts=True); edge = np.unique(u[k == 1]); n = len(V)
    if not len(edge): return V, T
    G = sp.coo_matrix((np.linalg.norm(V[u[:, 0]]-V[u[:, 1]], axis=1)+1e-9, (u[:, 0], u[:, 1])), (n, n)).tocsr()
    far = lambda start: sp.csgraph.dijkstra(G, False, start, min_only=True, limit=4*r)
    core = far(edge) > r; c = sp.csgraph.connected_components(G[core][:, core], False)[1]; core = np.where(core)[0][c == np.bincount(c).argmax()]
    T = T[(far(core) < 1.2*r)[T].all(1)]; v, i = np.unique(T, return_inverse=True); return V[v], i.reshape(-1, 3)


def facing(V, T, X, F, reach=.05, turn=.1):
    """The inside of a collar or placket: cloth within `reach` of an open edge, along the cloth, that looks at the skin."""
    A = adjacency(T, len(V)); N = smooth_field(normals(V, T), A, 6); N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-9
    _, i, w, _ = nearest(V, X, F); n = (normals(X, F)[F[i]]*w[..., None]).sum(1)
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); u, k = np.unique(np.sort(e, 1), axis=0, return_counts=True); edge = np.unique(u[k == 1])
    if not len(edge): return np.zeros(len(V), bool)
    G = sp.coo_matrix((np.linalg.norm(V[u[:, 0]]-V[u[:, 1]], axis=1)+1e-9, (u[:, 0], u[:, 1])), (len(V),)*2).tocsr()
    return ((N*n).sum(1) < turn) & (sp.csgraph.dijkstra(G, False, edge, min_only=True, limit=reach) < reach)


def anchors(V, W, BW, body, BF):
    """Where on the body each vertex sits: face and weights, sought among
    faces on the same bones."""
    lead, mine = BW.argmax(1), W.argmax(1)
    out_f, out_w, dist = np.zeros(len(V), int), np.zeros((len(V), 3)), np.zeros(len(V))
    d, i, w, _ = nearest(V, body, BF)
    out_f[:], out_w[:], dist[:] = i, w, d
    return out_f, out_w, dist


def settle(V, T, W, a, b):
    """The same person's own cloth on their measured body: it has its true size already, so it only goes with the bones,
    and with what supple.py moved to make the skin bend well."""
    first, back = weld(V); v = V[first]; A = adjacency(back[T], len(first)); v = v+smooth_field(W[first]@(b['J']-a['J']), A, 12); k = ~np.isin(b['part'], ['head', 'hand'])
    return (v+smooth_field(follow(v, b['B'][k], W[first], b['true'][k], b['X'][k])-v, A, 6))[back]


def clearance(V, n, P, T):
    """How far cloth P, T lies off the points V along n, and where it is there at all."""
    first, back = weld(P); P, T = P[first], back[T]; h = np.full(len(V), .006)
    for _ in range(12): q = V+n*h[:, None]; dd, i, w, c = nearest(q, P, T); h = np.clip(h+.8*((c-q)*n).sum(1), .001, .06)
    q = V+n*h[:, None]; dd, i, w, c = nearest(q, P, T); return h, dd < .004


def finer(V, T):
    """Every triangle into four. Also the edges the new vertices halve, in order."""
    e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, k = np.unique(e, axis=0, return_inverse=True); k = k.ravel().reshape(3, -1).T+len(V); a, b, c = T.T; ab, bc, ca = k.T
    return np.vstack([V, (V[u[:, 0]]+V[u[:, 1]])/2]), np.vstack([np.c_[a, ab, ca], np.c_[ab, b, bc], np.c_[ca, bc, c], np.c_[ab, bc, ca]]), u


def harmonic(A, x, known):
    """Values at the known vertices, spread smoothly over the others."""
    k = known.astype(float); L = sp.diags(np.asarray(A.sum(1)).ravel())-A; return sl.splu((sp.diags(k*8+1e-6)+L).tocsc()).solve(x*(k*8+1e-6))


def simplex(w):
    """The nearest weights that are not negative and add up to one."""
    u = -np.sort(-w, 1); c = np.cumsum(u, 1)-1; r = (u-c/np.arange(1, w.shape[1]+1) > 0).sum(1); return np.maximum(w-(c[np.arange(len(w)), r-1]/r)[:, None], 0)


def blend_weights(x, M, Q, C, w, count=None, rounds=250, stay=3e-5):
    """Weights with which plain skinning takes the rest points x closest to Q in every pose. M is pose, bone, 3 x 4,
    Q is pose, point, 3; C names the bones a point may use and w is where to start and, a little, to stay."""
    h = np.c_[x, np.ones(len(x))]; k_ = C.shape[1]; G = np.zeros((len(x), k_, k_)); b = np.zeros((len(x), k_)); count = np.ones(len(M)) if count is None else count/count.mean()
    for k in range(len(M)):
        a = np.einsum('vcab,vb->vca', M[k][C], h); G += np.einsum('vca,vda->vcd', a, a)*count[k]; b += np.einsum('vca,va->vc', a, Q[k])*count[k]
    G = G/len(M)+np.eye(k_)*stay; b = b/len(M)+stay*w; step = 1/np.linalg.norm(G, axis=(1, 2))[:, None]; y, t = w.copy(), 1.
    for _ in range(rounds): new = simplex(y-step*(np.einsum('vcd,vd->vc', G, y)-b)); t2 = (1+np.sqrt(1+4*t*t))/2; y = new+(t-1)/t2*(new-w); w, t = new, t2
    return w


def standoff(V, X, F, parts, spread=0):
    """How far a garment lies off the skin at every body vertex under it. With `spread`, the skin beside it that many
    rings on counts too, as for a strap that lies across the gap of an open coat."""
    n = normals(X, F); f, i, w, c = nearest(V, X, F); up = ((V-c)*(n[F[i]]*w[..., None]).sum(1)).sum(1); v = F[i][np.arange(len(i)), w.argmax(1)]; h = np.zeros(len(X)); k = (f < .06) & parts[v]; np.maximum.at(h, v[k], up[k])
    A = adjacency(F, len(X))
    for _ in range(3): h = np.maximum(h, np.where(h > 0, h, (A@h)/np.maximum(A@(h > 0), 1)*.98))
    k = h > 0
    for _ in range(3): h = np.where(k, .5*h+.5*(A@h)/np.maximum(A@k, 1), 0)
    for _ in range(spread): h = np.maximum(h, np.asarray(A.multiply(h[None]).max(1).todense()).ravel()*.96)
    return h


def depth(cover, rim, X):
    """How far inside a garment each skin point lies: from the garment's edge, and from the nearest skin that is not
    covered. So it falls to nothing wherever cover ends, and what is drawn in by it keeps a smooth line."""
    if cover.all() or not cover.any(): return np.where(cover, rim, 0.)
    return np.where(cover, np.minimum(rim, cKDTree(X[~cover]).query(X)[0]), 0.)


def closed(cover, F):
    """Skin under a garment has no holes: a few missed points between covered ones are covered too."""
    A = adjacency(F, len(cover)); c = cover.astype(bool)
    for _ in range(3): c = c | ((A@c) > 0)
    for _ in range(3): c = c & ~((A@~c) > 0)
    return c | cover.astype(bool)


def tuck(V, F, W, X, BF, names, waist, end, snug=.004, ease=.07):
    """A shirt as it goes into trousers: free down to a hand above `waist`, drawn in to `snug` off the skin at it and
    below, and cut off at `end`, all heights. Sleeves stay as they are. Returns the moved places and what lies below
    zero of the line where it is cut."""
    first, back = weld(V); P, T = V[first], back[F]; d, i, w, c = nearest(P, X, BF); n = normals(X, BF); n = (n[BF[i]]*w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
    high = ((P-c)*n).sum(1); t = np.clip((P[:, 1]-waist)/ease, 0, 1); most = snug+t*t*(3-2*t)*.06+np.where(t >= 1, 1, 0); arm = W[first][:, [k for k, b in enumerate(names) if 'Arm' in b or 'Hand' in b]].sum(1)
    A = adjacency(T, len(P)); m = smooth_field(n*np.minimum(most-high, 0)[:, None]*np.clip(1-3*arm, 0, 1)[:, None], A, 6); P, left = clear(P+m, T, X, BF, snug*.7); return P[back], (end-P[:, 1])[back]


def belted(V, F, W, X, BF, line, level, snug=.009, deep=.036, ease=.13):
    """The top of trousers drawn in to a waist: `snug` off the skin from `line` (height over the edge of every point,
    zero on it) down over the band, `deep`, and free `ease` below that. The edge itself lies at the height `level`."""
    first, back = weld(V); P, T, h = V[first], back[F], line[first]; d, i, w, c = nearest(P, X, BF); n = normals(X, BF); n = (n[BF[i]]*w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
    P = P.copy(); up = level+h-P[:, 1]; P[:, 1] += up*np.clip(1+(h+deep)/max(.06, 3*np.abs(np.median(up[np.abs(h) < .02]))), 0, 1); A = adjacency(T, len(P)); t = np.clip((-h-deep)/ease, 0, 1); most = snug+t*t*(3-2*t)*.05+(t >= 1)
    for _ in range(6):          # the nearest skin changes as the cloth comes in
        d, i, w, c = nearest(P, X, BF); n = normals(X, BF); n = (n[BF[i]]*w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12; m = smooth_field(n*np.minimum(most-((P-c)*n).sum(1), 0)[:, None], A, 4); m[:, 1] *= np.clip(-h/.03, 0, 1); P = P+m
    d, i, w, c = nearest(P, X, BF); n = normals(X, BF); n = (n[BF[i]]*w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
    return (P+n*np.maximum(np.where(h > -.12, snug*.9, .003)-((P-c)*n).sum(1), 0)[:, None])[back]          # a waist has no folds to spare, so no push is spread


def fork(X, part, hips, knee):
    """The height at which the legs part."""
    m = np.isin(part, ['trunk', 'leg']) & (np.abs(X[:, 0]) < .006) & (X[:, 1] < hips) & (X[:, 1] > knee); return float(X[m, 1].min())


def crotch(V, hips, knee):
    """The same of a pair of trousers, or nothing if they have none there."""
    m = (np.abs(V[:, 0]) < .012) & (V[:, 1] < hips) & (V[:, 1] > knee); return float(V[m, 1].min()) if m.any() else None


def raised(V, F, X, BF, part, hips, knee, low=.03, gap=.004, side=.11):
    """Trousers pulled up between the legs until they part `low` under where the legs do. Where somebody's thighs touch,
    no camera saw the cloth between them, and what a scan has there hangs down like a web. The outer seams stay."""
    first, back = weld(V); P, T = V[first].copy(), back[F]; at = crotch(P, hips, knee)
    if at is None: return V, 0.
    up = fork(X, part, hips, knee)-low-at
    if up < .01: return V, 0.
    soft = lambda t: (lambda t: t*t*(3-2*t))(np.clip(t, 0, 1)); y = P[:, 1]; above = soft((hips+.03-y)/(hips+.03-at)); below = soft((y-knee-.02)/(at-knee-.02)); P[:, 1] += up*np.where(y > at, above, below)*soft(1-np.abs(P[:, 0])/side)
    P, _ = clear(P, T, X, BF, gap); return P[back], up


def nudged(V, F, body, BF, gap, rounds=8):
    """What `clear` does, for cloth that is nearly clear already: small pushes, shared with the neighbours, that cannot
    run away. In layers of cloth, as in a lapel, `clear` can."""
    first, back = weld(V); P, T = V[first].copy(), back[F]; A = adjacency(T, len(P)); BN = normals(body, BF)
    def need(gap):
        d, i, w, c = nearest(P, body, BF); way = (BN[BF[i]]*w[..., None]).sum(1); way /= np.linalg.norm(way, axis=1, keepdims=True)+1e-12; return way*(np.maximum(gap-((P-c)*way).sum(1), 0)*(d < .05))[:, None]
    for _ in range(rounds): P = P+smooth_field(need(gap*1.1), A, 6)*1.5
    P = P+need(gap*.8); return P[back], float(np.linalg.norm(need(gap*.8), axis=1).max())


def evened(V, F, rounds=30, turns=10, share=1.):
    """A garment as an even body would wear it. People do not stand straight while they are scanned: one shoulder is
    up, a shirt has slipped, and the cloth keeps it for good. Every point goes halfway to where its counterpart on the
    mirrored garment lies, edges to edges, and because that move is smoothed the folds stay as they are."""
    first, back = weld(V); P, T = V[first].copy(), back[F]; A = adjacency(T, len(P)); e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, n_ = np.unique(e, axis=0, return_counts=True); rim = np.unique(u[n_ == 1]); flip = np.array([-1, 1, 1.])
    assert 0 <= share <= 1, 'a share of the way, not %s' % share
    for _ in range(turns):
        n = normals(P, T); d, i, w, c = nearest(P, P*flip, T[:, ::-1]); m = ((n*flip)[T[:, ::-1][i]]*w[..., None]).sum(1); go = c-P; sure = ((m*n).sum(1) > .3) & (d < .08)
        if len(rim):
            e_ = u[n_ == 1]; q = np.vstack([P[e_[:, 0]]*(1-k)+P[e_[:, 1]]*k for k in (0, .25, .5, .75)])*flip; d, i = cKDTree(q).query(P[rim]); go[rim] = q[i]-P[rim]; sure[rim] = d < .08
        go = np.where(sure[:, None], go, 0)*.5*share; much = sure.astype(float); D = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
        for _ in range(rounds): go = .5*go+.5*(A@go)/D[:, None]; much = .5*much+.5*(A@much)/D
        P = P+go/np.maximum(much, .3)[:, None]
    return P[back]


def loops(T):
    """The open edges as closed rings of vertices, in the direction of their triangles. Rings that touch themselves are left out."""
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); key = np.sort(e, 1); _, i, c = np.unique(key, axis=0, return_index=True, return_counts=True); e = e[i[c == 1]]; a, n = np.unique(e[:, 0], return_counts=True); twice = set(a[n > 1].tolist()); to = dict(e.tolist()); out = []
    while to:
        a = next(iter(to)); ring = []; 
        while a in to: ring.append(a); a = to.pop(a)
        if a == ring[0] and not twice.intersection(ring): out.append(np.array(ring))
    return out


def sewn_up(V, T, longest):
    """Slits and small holes closed: every ring of open edge shorter than `longest` metres, or so narrow that it holds next to nothing."""
    more, faces, n = [], [], len(V)
    for r in loops(T):
        P = V[r]; around = np.linalg.norm(P-np.roll(P, -1, 0), axis=1).sum(); hold = np.linalg.norm(np.cross(P-P.mean(0), np.roll(P, -1, 0)-P.mean(0)).sum(0))/2
        if around < longest or (around < 2.5*longest and hold < .1*around**2/(4*np.pi)): more.append(P.mean(0)); faces.append(np.stack([np.roll(r, -1), r, np.full(len(r), n+len(more)-1)], 1))
    print('  slits sewn up: %d' % len(more)); return (np.vstack([V, more]), np.vstack([T]+faces)) if more else (V, T)
