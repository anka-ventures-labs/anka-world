"""What other captures of the same clothes saw, laid onto a garment.

One capture never sees all of a garment: hair, arms and the cloth itself lie
over some of it. The same clothes on the same person in another pose show more.
The garment is put into that pose, laid onto the cloth found there, and slid
along it until the pattern both captures saw agrees; places only the second one
saw are carried along by those around them. Used by cloth.py (`more`).
"""
import numpy as np
from trimath import adjacency
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import maximum_flow, breadth_first_order, minimum_spanning_tree, connected_components
LUMA = np.array([.3, .59, .11], np.float32)


def evenly(P, n, far):
    """Points of P at least `far` apart that cover it, sides of a fold apart."""
    q = np.c_[P, n*.02]; left = np.ones(len(P), bool); out = []; tree = cKDTree(q)
    for i in np.random.default_rng(0).permutation(len(P)):
        if left[i]: out.append(i); left[tree.query_ball_point(q[i], far)] = False
    return np.array(out)


class Lender:
    def __init__(s, made, name):
        """`made` is the other capture as cloth.py knows it: its scan, its body and which of its colours to trust."""
        g, S = made.mk['garments'][name], made.S; s.S, s.M, s.key = S, made.M, made.key; k = S.lab == g['label']
        P, n = S.v[k], S.n[k]; back = np.full(len(S.v), -1); back[k] = np.arange(k.sum()); T = back[S.f]; T = T[(T >= 0).all(1)]
        s.Q, s.m, s.ok, _ = made.unfold(P, n, T, g['parts']); doubt = made.mashed(g, k, s.ok, s.Q, T)
        A = adjacency(S.f, len(S.v)).astype(np.float32); bad = np.isin(S.lab, [0, 1, 3]).astype(np.float32)
        for i in range(8): bad = ((A@bad) > 0).astype(np.float32)
        s.cloth = k; s.good = k & ~doubt & (bad == 0); uv = np.zeros((len(S.v), 2)); uv[S.f.ravel()] = S.t[S.g.ravel()]; h, w = S.img.shape[:2]
        c = S.img[((1-uv[:, 1])*h).astype(int).clip(0, h-1), (uv[:, 0]*w).astype(int).clip(0, w-1)].astype(np.float32)
        for _ in range(2): c = .5*c+.5*(A@c)/np.maximum(np.asarray(A.sum(1)), 1)
        s.c = c; s.clean = s.good[S.f].all(1); s.gain = np.ones(3, np.float32)

    def slide(s, P, N, W, ax, c, ok, reach=.036, step=.004):
        """How far each garment point (rest pose) must move, in the captured pose, to lie on its own bit of cloth."""
        from rig import pose, turn
        q, A = pose(P, W, s.M); n = turn(N, A); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; a = turn(ax, A); a -= n*(a*n).sum(1, keepdims=True); a /= np.linalg.norm(a, axis=1, keepdims=True)+1e-9; b = np.cross(n, a)
        v, vn, vc, vg = s.S.v[s.cloth], s.S.n[s.cloth], s.c[s.cloth], s.good[s.cloth]; tree = cKDTree(np.c_[v, vn*.03]); near = cKDTree(np.c_[P, N*.03]); up = np.zeros(len(P)); hood = near.query(np.c_[P, N*.03], k=24, workers=-1)[1]
        for _ in range(3):          # first onto the cloth: puffed out or pressed in, but evenly
            d, i = tree.query(np.c_[q+n*up[:, None], n*.03], workers=-1); e = ((v[i]-q)*n).sum(1); w = (d < .04)*1.
            for _ in range(6): e = (e*w)[hood].sum(1)/np.maximum(w[hood].sum(1), 1e-6); w = np.minimum(w[hood].mean(1)+1e-6, 1)
            up = e
        q = q+n*up[:, None]; r = np.arange(-reach, reach+1e-9, step); G = np.stack(np.meshgrid(r, r, indexing='ij'), -1).reshape(-1, 2); G = G[np.hypot(*G.T) <= reach+1e-9]; cost = np.zeros((len(P), len(G)), np.float32); seen = cost.copy()
        d, i = tree.query(np.c_[q, n*.03], workers=-1); j = ok & vg[i] & (d < .01) & (c@LUMA > np.quantile(c[ok]@LUMA, .6)) & (vc[i]@LUMA > np.quantile(vc[vg]@LUMA, .6)); s.gain = (np.median(c[j], 0)/np.median(vc[i[j]], 0)).astype(np.float32).clip(.7, 1.4)
        lum, vl = c@LUMA, vc@LUMA; k = np.quantile(lum[ok], [.1, .85]); lum = ((lum-k[0])/(k[1]-k[0])).clip(-.1, 1.2); k = np.quantile(vl[vg], [.1, .85]); vl = ((vl-k[0])/(k[1]-k[0])).clip(-.1, 1.2)
        for j, (x, y) in enumerate(G):
            d, i = tree.query(np.c_[q+a*x+b*y, n*.03], distance_upper_bound=.03, workers=-1); hit = np.isfinite(d); i = np.where(hit, i, 0); w = hit & vg[i] & ok; cost[:, j] = np.abs(lum-vl[i])*w; seen[:, j] = w
        dist, hood = near.query(np.c_[P, N*.03], k=160, workers=-1); w = np.exp(-(dist/.016)**2).astype(np.float32); num = np.zeros_like(cost); den = np.zeros_like(cost)
        for m in range(hood.shape[1]): num += cost[hood[:, m]]*w[:, m, None]; den += seen[hood[:, m]]*w[:, m, None]
        sure = den/w.sum(1, keepdims=True); trust = sure.max(1); C = np.where(sure > .15, num/np.maximum(den, 1e-6), np.nan); trust[np.isnan(C).all(1)] = 0; C = np.where(np.isnan(C), .5, C)
        # a slide that agrees with its surroundings, first loosely and then firmly
        off = np.zeros((len(P), 3)); link = near.query(np.c_[P, N*.03], k=40, workers=-1)[1][:, 1:]; free = a[:, None]*G[None, :, :1]+b[:, None]*G[None, :, 1:]
        for lam in np.geomspace(40, 2500, 24):
            mean = off[link].mean(1)
            for _ in range(4): mean = mean[link].mean(1)
            j = (C*trust[:, None]+lam*((free-mean[:, None])**2).sum(2)+4*(G**2).sum(1)[None]).argmin(1); off = free[np.arange(len(P)), j]*trust[:, None]+mean*(1-trust[:, None])
        for _ in range(8): off = off[link[:, :20]].mean(1)*.8+off*.2; up = up[link[:, :20]].mean(1)*.8+up*.2
        z = np.argmin((G**2).sum(1)); j = np.argmin(((free-off[:, None])**2).sum(2), 1); t = trust > .3; far = 1000*np.linalg.norm(off, axis=1)
        print('  %s: pattern apart %.3f before, %.3f after; moved mm %.0f, 95th %.0f; places both saw %.2f' % (s.key, C[t, z].mean(), C[np.arange(len(P)), j][t].mean(), np.median(far), np.quantile(far, .95), t.mean()), flush=True)
        return off, n*up[:, None]

    def lay(s, V, N, W, t):
        """A garment's vertices, normals and tangents as this capture's pose has them."""
        from rig import pose, turn
        q, A = pose(V, W, s.M); n = turn(N, A); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; return q, n, np.einsum('vab,vb->va', A, t)

    def see(s, q, n, sure):
        """Colour, slope and worth of the cloth at points of this capture. The nearer, the more level with the garment and
        the freer of other cloth, the more it is worth."""
        if len(q) > 1000000: return tuple(np.concatenate(x) for x in zip(*(s.see(q[a:a+1000000], n[a:a+1000000], sure) for a in range(0, len(q), 1000000))))
        d, fi, w = s.S.at(q, np.ones(len(s.clean), bool)); m = s.S.normal(fi, w)          # what is nearest decides: beside a fold or a hand there is no cloth to see
        return s.S.color(fi, w)*s.gain, m.astype(np.float32), (np.clip(1-d/sure, 0, 1)*np.clip(((m*n).sum(1)-.3)/.5, 0, 1)*s.clean[fi]*(s.S.aside(q, fi, w, m) < .002)).astype(np.float32)


def spread(few, field, P, N, width=.006, k=12):
    """A field known at a few points, for every point between them."""
    tree = cKDTree(np.c_[few[0], few[1]*.03]); field = field.astype(np.float32); out = np.zeros((len(P),)+field.shape[1:], np.float32)
    for a in range(0, len(P), 500000):          # millions of texels: in pieces, or memory runs out
        o = slice(a, a+500000); d, i = tree.query(np.c_[P[o], N[o]*.03], k=k, workers=-1); w = np.exp(-(d/width)**2)+1e-9; w = (w/w.sum(1, keepdims=True)).astype(np.float32); out[o] = np.einsum('pk,pk...->p...', w, field[i])
    return out


def nearest_of(few, P, N):
    """The nearest of a few points to every point."""
    tree = cKDTree(np.c_[few[0], few[1]*.03]); return np.concatenate([tree.query(np.c_[P[a:a+500000], N[a:a+500000]*.03], workers=-1)[1].astype(np.int32) for a in range(0, len(P), 500000)])


def links(P, N, k=8):
    """Which points lie beside one another."""
    q = np.c_[P, N*.03]; j = cKDTree(q).query(q, k=k+1, workers=-1)[1][:, 1:]; e = np.sort(np.stack([np.repeat(np.arange(len(P)), k), j.ravel()], 1), 1); return np.unique(e, axis=0)


def swap(now, new, apart, near_a, near_b, e):
    """Which points should change to a new label, at least cost: `now` and `new` are what each point pays by itself,
    the other three what each neighbouring pair pays if neither, only the second, or only the first changes. A minimum cut."""
    n = len(now); u = new-now; i, j = e.T; np.add.at(u, i, near_b-apart); np.add.at(u, j, -near_b); w = np.maximum(near_a+near_b-apart, 0); S, T = n, n+1; k = 1000
    row = np.r_[i, np.full(n, S), np.arange(n)]; col = np.r_[j, np.arange(n), np.full(n, T)]; cap = np.r_[w, np.maximum(u, 0), np.maximum(-u, 0)]; g = sp.coo_matrix(((cap*k).round().astype(np.int32), (row, col)), (n+2, n+2)).tocsr(); f = maximum_flow(g, S, T).flow
    left = g-f; left.data = (left.data > 0).astype(np.int8); left.eliminate_zeros(); out = np.ones(n, bool); r = breadth_first_order(left, S, return_predecessors=False); out[r[r < n]] = False; return out


def quilt(alone, tone, e, seam=1., eps=.05, sweeps=2):
    """One label for every point, as few and as well hidden seams as possible (Kwatra and others, Graphcut Textures,
    2003). alone[i, l] is what label l costs point i by itself, tone[i, l] how bright the cloth is that it would put
    there, not a number where it has none. A seam costs as much as the two pieces differ along it."""
    use = alone.argmin(1); at = np.arange(len(use)); order = np.argsort(alone.sum(0))
    def pair(a, b):          # two labels on either side of each link
        x = np.stack([np.abs(tone[e[:, 0], a]-tone[e[:, 0], b]), np.abs(tone[e[:, 1], a]-tone[e[:, 1], b])]); ok = np.isfinite(x); return np.where(a == b, 0, seam*np.where(ok.any(0), np.where(ok, x, 0).sum(0)/np.maximum(ok.sum(0), 1), 0)+eps)
    cost = lambda: alone[at, use].sum()+pair(use[e[:, 0]], use[e[:, 1]]).sum()
    use = np.zeros(len(use), int) if np.isfinite(alone[:, 0]).all() else use; print('    seams: cost %.0f' % cost(), end='')
    for r in range(sweeps):
        for l in order:
            may = (alone[:, l] < 3) | (use == l)
            if (may & (use != l)).sum() < 5: continue
            # only points this label can serve take part, the others stay as they are
            sub = np.full(len(use), -1); sub[may] = np.arange(may.sum()); inside = may[e].all(1); lone = may[e].sum(1) == 1; a, b = use[e[:, 0]], use[e[:, 1]]; L = np.full(len(e), l); now = pair(a, b); second = pair(a, L); first = pair(L, b); u0, u1 = alone[at, use][may].copy(), alone[may, l].copy()
            for side, chg in ((0, first), (1, second)): k = lone & may[e[:, side]]; np.add.at(u0, sub[e[k, side]], now[k]); np.add.at(u1, sub[e[k, side]], chg[k])
            t = swap(u0, u1, now[inside], second[inside], first[inside], sub[e[inside]]); use[np.where(may)[0][t]] = l
        print(' %.0f' % cost(), end='')
    print(', %d labels' % len(np.unique(use))); return use


class Stripes:
    """The stripes of a cloth carried on into the places nobody saw. A striped cloth is one number everywhere, how far
    through the pattern it is. Round a gap that number and the way it grows are read off the real cloth, in the gap they
    are solved for so that they meet it on all sides. The pattern itself is the middle of all real cloth."""
    def __init__(s, P, N, ax, c, known, period):
        s.P, s.N, s.k = P, N, 2*np.pi/period; q = np.c_[P, N*.03]; e = links(P, N, 10); n = len(P); e = e[np.linalg.norm(P[e[:, 0]]-P[e[:, 1]], axis=1) < .02]
        lum = c@LUMA; lum = (lum/np.quantile(lum[known], .8)).clip(0, 1.1)
        a = ax-N*(ax*N).sum(1, keepdims=True); a /= np.linalg.norm(a, axis=1, keepdims=True)+1e-9; b = np.cross(N, a)
        # which way brightness changes, from the real cloth, evened out and carried into the gaps
        d, i = cKDTree(q).query(q, k=26, workers=-1); w = np.exp(-(d/.009)**2)*known[i]; D = P[i]-P[:, None]; u = np.stack([np.einsum('pkj,pj->pk', D, a), np.einsum('pkj,pj->pk', D, b)], 2); mean = (w*lum[i]).sum(1)/np.maximum(w.sum(1), 1e-6)
        M = np.einsum('pk,pki,pkj->pij', w, u, u)+np.eye(2)*2e-5; g = np.linalg.solve(M, np.einsum('pk,pki->pi', w*(lum[i]-mean[:, None]), u)[..., None])[..., 0]*(known & (w.sum(1) > 2))[:, None]
        two = np.stack([g[:, 0]**2-g[:, 1]**2, 2*g[:, 0]*g[:, 1]], 1); L = sp.coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); deg = np.maximum(np.asarray(L.sum(1)).ravel(), 1); hood = lambda x, k: x if not k else hood((x+L@x)/(1+deg[:, None]), k-1)
        two = hood(two, 6); size = np.linalg.norm(two, axis=1); sure = np.clip(size/np.quantile(size[known], .5), 0, 1)*known; two = two/(size[:, None]+1e-9); K = sp.diags(sure*2+1e-6)+(sp.diags(deg)-L)*.5; two = spsolve(K.tocsc(), two*sure[:, None]*2); t = np.arctan2(two[:, 1], two[:, 0])/2; g = a*np.cos(t)[:, None]+b*np.sin(t)[:, None]
        # at every real point the straight stripes that fit its surroundings best: turned a little, spaced a little closer or wider
        want = (lum < .6).astype(np.float32); share = float((lum[known] < .6).mean()); s.edge = float(np.cos(np.pi*np.clip(share, .1, .4))); dark = lambda x: np.clip((np.cos(x)-s.edge)/(1-s.edge)*3, 0, 1); real = np.where(known)[0]; d, i = cKDTree(q).query(q[real], k=110, workers=-1); some = np.arange(0, 110, 2); d, i = d[:, some], i[:, some]
        w = (np.exp(-(d/.022)**2)*known[i]).astype(np.float32); w /= w.sum(1, keepdims=True)+1e-9; D = P[i]-P[real][:, None]; best = np.full(len(real), 9., np.float32); mean = np.zeros(len(real), np.float32); phase = mean.copy(); way = g[real].copy(); tries = 0
        for turn_ in np.radians([-36, -24, -12, 0, 12, 24, 36]):
            v = g[real]*np.cos(turn_)+np.cross(N[real], g[real])*np.sin(turn_); along = np.einsum('pkj,pj->pk', D, v).astype(np.float32)
            for f in (.85, 1., 1.2):
                for z in np.linspace(0, 2*np.pi, 20, endpoint=False):
                    r = (w*np.abs(dark(along*s.k*f+z)-want[i])).sum(1)+.02*abs(f-1)*5+.02*abs(turn_); mean += r; tries += 1; k = r < best; best[k] = r[k]; phase[k] = z; way[k] = v[k]*f
        good = np.zeros(n); good[real] = np.clip((.5-best/(mean/tries+1e-6))/.3, 0, 1); at0 = np.zeros(n); at0[real] = phase; g[real] = np.where((good[real] > .1)[:, None], way, g[real]); s.good = good
        # where the pattern cannot be read the way and the spacing come from around it; then the same sense everywhere, as far as that goes
        two = np.stack([(g*a).sum(1), (g*b).sum(1)], 1); size = np.linalg.norm(two, axis=1); t = np.arctan2(two[:, 1], two[:, 0])*2; keep = good*2; K = sp.diags(keep+1e-6)+(sp.diags(deg)-L)*.5; f = spsolve(K.tocsc(), np.stack([np.cos(t), np.sin(t), size], 1)*keep[:, None]); t = np.arctan2(f[:, 1], f[:, 0])/2; g = (a*np.cos(t)[:, None]+b*np.sin(t)[:, None])*f[:, 2:].clip(.7, 1.4)
        flip = (g[real]*way).sum(1) < 0; at0[real] = np.where(flip, -phase, phase); dot = (g[e[:, 0]]*g[e[:, 1]]).sum(1); tree = minimum_spanning_tree(sp.coo_matrix((1.02-np.abs(dot).clip(0, 1)+.6*(1-np.minimum(good[e[:, 0]], good[e[:, 1]])), (e[:, 0], e[:, 1])), (n, n)).tocsr()); tree = tree+tree.T; done = np.zeros(n, bool); x = np.zeros(n); wrap = lambda y: (y+np.pi) % (2*np.pi)-np.pi
        for r in np.argsort(-good):          # from the clearest point outwards, the phase counted on from one point to the next
            if done[r]: continue
            order, up = breadth_first_order(tree, r, directed=False); done[order] = True; x[r] = at0[r]
            for y in order[1:]:
                u = up[y]
                if g[y]@g[u] < 0: g[y] = -g[y]; at0[y] = -at0[y]
                to = x[u]+s.k*(g[u]+g[y])@(P[y]-P[u])/2; x[y] = to+wrap(at0[y]-to)*min(good[y]*1.5, 1)
        # one step per link; where the two ends count in opposite senses, the second counts backwards
        s.g = g; dot = (g[e[:, 0]]*g[e[:, 1]]).sum(1); way = np.where(dot < 0, -1., 1.); step = s.k*((g[e[:, 0]]+way[:, None]*g[e[:, 1]])/2*(P[e[:, 1]]-P[e[:, 0]])).sum(1); f = (np.abs(dot) > .3) & ((np.abs(wrap(way*x[e[:, 1]]-x[e[:, 0]]-step)) < 1.5) | (np.minimum(good[e[:, 0]], good[e[:, 1]]) < .1))          # real cloth may break at a seam, a gap may not
        e0, way0 = e, way; e, step, way = e[f], step[f], way[f]; m = len(e); G = sp.coo_matrix((np.r_[-np.ones(m), way], (np.r_[np.arange(m), np.arange(m)], np.r_[e[:, 0], e[:, 1]])), (m, n)).tocsr(); A = G.T@G         # a whole stripe more or less between two points shows nowhere
        for r in range(12): aim = x+wrap(at0-x); w = good*1.5; dx = G@x; rhs = G.T@(step+2*np.pi*np.round((dx-step)/(2*np.pi))); x = spsolve((A+sp.diags(w+1e-6)).tocsc(), rhs+w*aim+1e-6*x)
        s.x = x; hold = known & (good > .1); print('    the pattern read at %.2f of the real points; dark and light agree there at %.2f' % (hold[known].mean(), ((dark(x) > .5) == (want > .5))[hold].mean()))
        # real cloth that breaks the pattern all round it, near a gap, is torn or mixed with something else
        odd = ((dark(x) > .5) != (want > .5))*known*1.; i = cKDTree(q).query(q, k=30, workers=-1)[1]; s.torn = known & (odd[i].sum(1)/np.maximum(known[i].sum(1), 1) > .18) & (cKDTree(q[~known]).query(q, workers=-1)[0] < .06)
        # the pattern as measured, and which side of the dark stripe the coloured one lies on
        s.sign = np.ones(n); red = (c[:, 0]-c[:, 2])/np.quantile(lum[known], .8); y = (x+np.pi) % (2*np.pi)-np.pi; side = (red-np.median(red[hold & (want < .5)])).clip(0, None)*np.sign(y)*hold*(want < .5)
        L = sp.coo_matrix((np.r_[way0, way0], (np.r_[e0[:, 0], e0[:, 1]], np.r_[e0[:, 1], e0[:, 0]])), (n, n)).tocsr(); side = spsolve((sp.diags(hold*1.+1e-6)*.05+(sp.diags(deg)-L)).tocsc(), side*.05); s.sign = np.where(side < 0, -1., 1.); y = y*s.sign; bins = ((y+np.pi)/(2*np.pi)*64).astype(int) % 64; k = hold & ((dark(x) > .5) == (want > .5)); s.row = np.array([np.median(c[k & (bins == v)], 0) if (k & (bins == v)).sum() > 5 else [np.nan]*3 for v in range(64)])
        ok = np.isfinite(s.row[:, 0]); s.row = np.stack([np.interp(np.arange(64), np.where(ok)[0], s.row[ok, j], period=64) for j in range(3)], 1).astype(np.float32); s.tree = cKDTree(q)

    def color(s, P, N, k=8):
        """The pattern at any point, from the points around it, each told how fast it grows."""
        d, i = s.tree.query(np.c_[P, N*.03], k=k, workers=-1); w = np.exp(-(d/.004)**2)+1e-9; w /= w.sum(1, keepdims=True); flip = np.where((s.g[i]*s.g[i[:, :1]]).sum(2) < 0, -1., 1.); x = flip*(s.x[i]+s.k*(s.g[i]*(P[:, None]-s.P[i])).sum(2)); x -= 2*np.pi*np.round((x-x[:, :1])/(2*np.pi)); w = w*(np.abs(x-x[:, :1]) < 1); w /= w.sum(1, keepdims=True); x = (x*w).sum(1)*s.sign[i[:, 0]]
        y = (x/(2*np.pi)+.5) % 1*64-.5; j = np.floor(y).astype(int); y = (y-j)[:, None]; return s.row[j % 64]*(1-y)+s.row[(j+1) % 64]*y
