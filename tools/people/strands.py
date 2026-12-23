"""Geometry of hair and eyelids that needs no scan and no body model: tests/people_tools.py runs it on made-up heads."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, scipy.sparse.csgraph
from scipy.spatial import cKDTree
from trimath import adjacency, normals, weld
from fit import nearest

MIX = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])          # places on a triangle


def rims(T):
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    u, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); return u[c == 1]


def height(P, X, BF):
    """Height over a surface, the nearest point of it and which way is out."""
    f, i, w, c = nearest(P, X, BF); n = (normals(X, BF)[BF[i]]*w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12; return ((P-c)*n).sum(1), c, n


def closed_top(H, T, D, X, BF, rings=14):
    """Fills holes in the hair that do not reach its hem. No camera looked down on the crown. The patch follows the skull at the height the hair has round the hole."""
    e = rims(T); label = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(e)), e.T), (len(H),)*2), directed=False)[1][e[:, 0]]; names = np.unique(label); old = len(H); made = []; d_ = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); way = {(a, b) for a, b in d_.tolist()}
    long = {q: np.linalg.norm(H[e[label == q][:, 0]]-H[e[label == q][:, 1]], axis=1).sum() for q in names}
    for q in names:
        if long[q] > .3 or long[q] < 1e-3: continue          # hems are longer
        next_ = {}
        for a, b in e[label == q].tolist(): a, b = (a, b) if (b, a) in way else (b, a); next_[a] = b          # against the faces beside it
        loop = [next(iter(next_))]
        while len(loop) <= len(next_) and next_.get(loop[-1], loop[0]) != loop[0]: loop.append(next_[loop[-1]])
        if len(loop) != len(next_) or len(loop) < 3: print('hole left open: its rim touches itself'); continue
        L = H[loop]; h, c, _ = height(L, X, BF); mid = L.mean(0); new = np.vstack([L*(1-t)+mid*t for t in np.arange(1, rings)/rings]+[mid[None]]); hn, cn, nn = height(new, X, BF); w = 1/(np.linalg.norm(new[:, None]-L[None], axis=2)+.003)**2; w /= w.sum(1, keepdims=True); new = cn+nn*(w@h)[:, None]
        n, k = len(loop), len(H); made.append((slice(k, k+len(new)), loop, w)); at = lambda r, i: loop[i % n] if r == 0 else k+(n*(r-1)+i % n if r < rings else n*(rings-1)); f = [t for r in range(rings) for i in range(n) for t in ([(at(r, i), at(r, i+1), at(r+1, i))]+([(at(r, i+1), at(r+1, i+1), at(r+1, i))] if r+1 < rings else []))]
        H = np.vstack([H, new]); T = np.vstack([T, f]); q_ = w@D[loop]; D = np.vstack([D, q_/(np.linalg.norm(q_, axis=1, keepdims=True)+1e-9)]); print('hole closed: rim %.0f cm' % (long[q]*100))
    if len(H) > old:          # patches and a collar round them settle into one smooth sheet: a rim that runs crooked would fold them
        loose = cKDTree(H[old:]).query(H, distance_upper_bound=.01)[0] < .01; A = adjacency(T, len(H)); Q = sp.identity(len(H), format='csr')-sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A; B = (Q.T@Q).tocsr(); H[loose] = sp.linalg.splu(B[loose][:, loose].tocsc()).solve(-(B[loose][:, ~loose]@H[~loose]))
        for part, loop, w in made: h, c, n = height(H[part], X, BF); H[part] = c+n*(w@height(H[loop], X, BF)[0])[:, None]          # no higher than the hair round about
    return H, T, D


def tidy(p, al, rim, shut, trim, hang, narrow=.006, thin=.0055, least=6e-4):
    """Cut-out hair by its size in the world, wherever its pieces lie in the picture. Gaps narrower than twice `narrow` close
    where `shut` says so (a parting); shreds thinner than twice `thin`, and scraps smaller than `least` m2, go where `trim` says so,
    and so does what is half there round them where hair hangs free (`hang`)."""
    al = al.copy(); far = lambda q, to: cKDTree(to).query(q, workers=-1)[0]
    on = al > .39; k = shut & ~on; wide = p[k][far(p[k], p[on]) > narrow]
    if k.any(): al[np.where(k)[0][far(p[k], wide) > narrow if len(wide) else slice(None)]] = 1.
    on = al > .39; z = trim & on; around = (p[:, 1] > p[z][:, 1].min()-.02) & (p[:, 1] < p[z][:, 1].max()+.02); i = np.where(around & on)[0]; core = i[far(p[i], np.vstack([p[around & ~on], rim])) > thin]
    ok = np.zeros(len(p), bool); ok[i] = far(p[i], p[core]) < thin*1.3
    cell, at_ = np.unique(np.floor(p[ok]/.0025).astype(int), axis=0, return_inverse=True); at_ = at_.ravel(); pairs = cKDTree(cell).query_pairs(1.8, output_type='ndarray'); part_ = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(pairs)), pairs.T), (len(cell),)*2), directed=False)[1]
    size = np.bincount(part_)*.0025**2; ok[np.where(ok)[0][size[part_[at_]] < least]] = False; al[(z | trim & hang) & ~ok] = 0; print('hairline: closed %d, trimmed %d of %d texels' % (k.sum(), (z & ~ok).sum(), z.sum())); return al


def thinned(p, al, rim, where, wide=.0013, to=.2):
    """Solid strokes narrower than twice `wide` become see-through: cut out hard they look drawn on."""
    al = al.copy(); on = al > .39; z = where & on
    if not z.any(): return al
    near = (p > p[z].min(0)-.01).all(1) & (p < p[z].max(0)+.01).all(1); i = np.where(near & on)[0]; core = i[cKDTree(np.vstack([p[near & ~on], rim])).query(p[i], workers=-1)[0] > wide]
    j = np.where(z)[0]; al[j[cKDTree(p[core]).query(p[j], workers=-1)[0] > wide*1.25]] = to; return al


def buried(V, F, up, low, deep=.004, least=60):
    """Faces of a shell to keep: what lies deep under the shoulders was hidden in the scan and must not be lifted out as a lump, nor leave crumbs."""
    gone = (up < -deep) & low; keep = ~gone[F].any(1); T = weld(V)[1][F]; n = T.max()+1; e = np.vstack([T[keep][:, [0, 1]], T[keep][:, [1, 2]]]); _, l = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(e)), e.T), (n, n)), directed=False)
    whole = sp.csgraph.connected_components(sp.coo_matrix((np.ones(2*len(T)), np.vstack([T[:, [0, 1]], T[:, [1, 2]]]).T), (n, n)), directed=False)[1]
    now, was = (np.bincount(q[T[:, 0]][k], minlength=n) for q, k in ((l, keep), (whole, slice(None)))); return keep & ((now[l[T[:, 0]]] >= least) | (now[l[T[:, 0]]] == was[whole[T[:, 0]]]))


def over(V, F, X, BF, above, gap=.0012, rounds=10):
    """Lifts a shell until its faces, not only their corners, clear the skull: a wide triangle cuts across what is round."""
    first, back = weld(V); P, T = V[first].copy(), back[F]; T = T[(P[T][..., 1] > above).all(1)]; N = height(P, X, BF)[2]
    for _ in range(rounds):
        need = np.maximum(gap-height(np.einsum('sk,fkd->fsd', MIX, P[T]).reshape(-1, 3), X, BF)[0].reshape(len(T), -1), 0); need[need > .008] = 0; lift = np.zeros(len(P))          # deeper is an inner layer
        for k in range(3): np.maximum.at(lift, T[:, k], need.max(1)*(MIX[need.argmax(1), k] > 0))
        if lift.max() < 1e-4: break
        P += N*lift[:, None]
    return P[back]


def eased(V, push, rows, over=.07):
    """Moves each strand card by `push`, begun gently further up the strand, so that hair bends over a shoulder and has no shelf there."""
    out = V.copy(); at = 0
    for r in rows:
        i = slice(at, at+2*r); at += 2*r; p = push[i].reshape(-1, 2, 3).mean(1); m = np.linalg.norm(p, axis=1)
        if m.max() < 1e-5: continue
        mid = V[i].reshape(-1, 2, 3).mean(1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]; w = np.exp(-((s[:, None]-s[None])/over)**2)*m[None]; q = w@p/(w@m+1e-12)[:, None]
        q = q/(np.linalg.norm(q, axis=1, keepdims=True)+1e-9)*(w.max(1))[:, None]; out[i] += np.repeat(q, 2, 0)
    return out


def halves(X, ring):
    """The rim of an eye in two: upper and lower, both with the corners at their ends."""
    L = X[ring]; a, b, n = L[:, 0].argmin(), L[:, 0].argmax(), len(ring); r1, r2 = ring[np.arange(a, a+(b-a) % n+1) % n], ring[np.arange(b, b+(a-b) % n+1) % n]
    return (r1, r2) if X[r1][:, 1].mean() > X[r2][:, 1].mean() else (r2, r1)


def facing_way(X, F, ring):
    """Where the skin round an eye looks, level. The rim itself will not do: its normals turn into the eye."""
    d = np.linalg.norm(X-X[ring].mean(0), axis=1); way = (normals(X, F)*((d > .018) & (d < .045))[:, None]).sum(0)*[1, 0, 1]; return way/np.linalg.norm(way)


def walked(X, F, to, limit):
    """Way along the surface to the nearest of the points `to`, no further than `limit`."""
    e = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); d = np.linalg.norm(X[e[:, 0]]-X[e[:, 1]], axis=1)
    return np.minimum(sp.csgraph.dijkstra(sp.csr_matrix((np.r_[d, d], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(X),)*2), indices=to, min_only=True, limit=limit), limit)


def tucked(X, F, ring, most=.022):
    """How far the upper lid is folded away: 1 for skin that nothing sees from the front, and all between it and the lashes, fading out over 3 mm."""
    up, low = halves(X, ring); d, e = walked(X, F, up, most), walked(X, F, low, most); N = normals(X, F); ahead = facing_way(X, F, ring)
    own = np.where((d < most) & (d < e))[0]; T = X[F[(np.linalg.norm(X[F].mean(1)-X[ring].mean(0), axis=1) < .04)]]; a, u, v = T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; h = np.cross(ahead, v); k = (u*h).sum(1); k = np.where(np.abs(k) < 1e-15, 1e-15, k); gone = np.zeros(len(own), bool)
    for i, p in enumerate(X[own]+N[own]*.0004):
        s = p-a; q = np.cross(s, u); b, c, t = (s*h).sum(1)/k, (q@ahead)/k, (v*q).sum(1)/k; gone[i] = ((b >= 0) & (c >= 0) & (b+c <= 1) & (t > 1e-6)).any()
    gone |= N[own]@ahead < .12; c0, c1 = X[ring[X[ring][:, 0].argmin()]], X[ring[X[ring][:, 0].argmax()]]; t = ((X[own]-c0)@(c1-c0))/((c1-c0)@(c1-c0)); out = np.zeros(len(X)); g = own[gone]
    if len(g):
        w = np.exp(-((t[:, None]-t[gone][None])/.12)**2)*1.; reach = np.array([np.max(np.where(w_ > .3, d[g], 0)) for w_ in w]); out[own] = np.clip((np.maximum(reach, .003)+.004-d[own])/.003, 0, 1)
    return out


def close(X, move, c, F, ring, r=.01262, reach=.028):
    """The move that shuts an eye. The rims are led until they meet. The skin that was folded away comes out as one smooth sheet between the lashes
    and the skin that shows; that skin goes along less and less, stiff by the lashes; and nothing comes nearer the ball than it was."""
    up, low = halves(X, ring); A = adjacency(F, len(X)); mid = lambda e: e[np.abs(X[e][:, 0]-X[ring][:, 0].mean()) < np.ptp(X[ring][:, 0])*.3]; best = None
    for k in np.linspace(.5, 1.8, 40):
        P = X+move*k; gap = np.abs(P[mid(up)][:, 1].mean()-P[mid(low)][:, 1].mean()); best = min(best, (gap, k)) if best else (gap, k)
    P = X+move*best[1]; hi, o = up[1:-1], low[np.argsort(P[low][:, 0])]
    onto = lambda e: c+(P[e]-c)/np.linalg.norm(P[e]-c, axis=1, keepdims=True)*np.maximum(np.linalg.norm(P[e]-c, axis=1, keepdims=True), r+.0004)
    P[low] = onto(low); a, b = P[o[0]][0], P[o[-1]][0]; lap = lambda x: .0014*np.sin(np.pi*np.clip((x-a)/(b-a), 0, 1))**.5
    for _ in range(6): P[hi, 1] = np.interp(P[hi][:, 0], P[o][:, 0], P[o][:, 1])-lap(P[hi][:, 0]); P[hi] = onto(hi)          # along their whole length, a little over the wet line
    free = (np.linalg.norm(X-c, axis=1) < reach) & (X[:, 2] > c[2]) & (np.asarray(A.sum(1)).ravel() > 0); free[ring] = False; G = X.copy(); G[ring] = P[ring]
    e = sp.coo_matrix(A); far = walked(X, F, ring, 2*reach); fold = tucked(X, F, ring); w = (np.exp(-(far[e.row]+far[e.col])/2/.0035)+.02)*(1-np.minimum(fold[e.row], fold[e.col]))+1e-4
    K = sp.csr_matrix((w, (e.row, e.col)), A.shape); K = (sp.diags(np.asarray(K.sum(1)).ravel())-K).tocsr(); U = sp.identity(len(X), format='csr')-sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A; Q = (U.T@sp.diags(fold)@U+.05*K).tocsr()
    G[free] = sl.splu(Q[free][:, free].tocsc()).solve(.05*(K@X)[free]-Q[free][:, ~free]@G[~free])
    n0 = np.linalg.norm(X-c, axis=1); least = np.maximum(np.minimum(n0, r+.004*(1-fold)+.0008*fold), r); d = G-c; n = np.linalg.norm(d, axis=1); G += d/n[:, None]*np.where(free & (d[:, 2] > 0), np.maximum(least-n, 0), 0)[:, None]
    may = np.where(free, .0032, 0.); may[ring] = .0008; D = np.asarray(A.sum(1)).ravel()+1e-9; given = np.zeros(len(X)); moves = np.linalg.norm(G-X, axis=1) > 3e-4
    near = F[(may[F] > 0).all(1) & moves[F].any(1) & (n0[F] > r-.0002).all(1) & (X[F].mean(1)[:, 2] > c[2]+.004)]; rest = np.linalg.norm(np.einsum('sk,fkd->fsd', MIX, (X-c)[near]), axis=2)
    for _ in range(60):          # the ball must not come through the middle of a face either, nor on the straight way down
        lift = np.zeros(len(X)); through = 0.
        for k in (.25, .5, .75, 1.):
            need = (np.minimum(r, rest+k*.001)-np.linalg.norm(np.einsum('sk,fkd->fsd', MIX, (X+(G-X)*k-c)[near]), axis=2)).max(1); through = max(through, need.max())
            for i in range(3): np.maximum.at(lift, near[:, i], np.maximum(need, 0)/k)
        if through < 5e-5: break
        lift = np.minimum(np.maximum(lift, .8*(A@lift)/D)*.6, may-given); given += lift; d = G-c; G += d/np.linalg.norm(d, axis=1, keepdims=True)*lift[:, None]
    ahead = facing_way(X, F, ring); up_way = walked(X, F, up, reach); mine = free & (up_way < walked(X, F, low, reach)); sheet = F[(mine[F] | (up_way[F] == 0)).all(1) & (up_way[F] < .02).all(1)]
    for _ in range(80):          # what a scan tangled in the fold is combed out: no skin of a shut lid shows its back, nor bends sharply
        f = np.cross(G[sheet[:, 1]]-G[sheet[:, 0]], G[sheet[:, 2]]-G[sheet[:, 0]]); f /= np.linalg.norm(f, axis=1, keepdims=True)+1e-15; bad = f@ahead < .15
        if not bad.any(): break
        comb = np.zeros(len(X)); comb[sheet[bad]] = 1
        for _ in range(2): comb = np.maximum(comb, .8*(A@comb > .5))
        comb *= mine; G = G+comb[:, None]*.6*((A@G)/D[:, None]-G); d = G-c; n = np.linalg.norm(d, axis=1, keepdims=True); G = np.where(mine[:, None] & (n < r+.0003), c+d/n*(r+.0003), G)
    print('  lid gap left, mm %.2f, folded away up to %.0f mm, ball through the lid %.2f mm, lifted up to %.1f mm, faces left turned %d' % (1000*(G[hi][:, 1]-np.interp(G[hi][:, 0], G[o][:, 0], G[o][:, 1])).max(), 1000*far[fold > .5].max() if (fold > .5).any() else 0, max(through, 0)*1000, given.max()*1000, bad.sum())); return G-X
