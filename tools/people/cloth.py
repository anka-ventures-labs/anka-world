"""Garments as clean single surfaces, built from the scan in the shared rest pose.

People were captured with their arms down, so sleeves lie against the chest
and the scan fuses them. The captured cloth is carried to the rest pose first,
where arms stand clear, torn where the scan had bridged two layers, filled in
from the body where nothing was seen, and only then made into a surface.

Colour is taken only from cloth that had room round it. Where layers touched,
the scan holds a dark mash of both. Such places, and what nobody saw, get the
cloth from the other side of the body or from further along the same limb.

python cloth.py KEY [garment ...]     writes KEY/NAME.npz (shape, bones), NAME.jpg (colour)
                                  and NAME_relief.png (slope along u and v, seen or not)
"""
import sys
from bake import *
import pymeshlab as ml, xatlas, igl, scipy.sparse as sp, scipy.sparse.linalg as sl, fast_simplification as fs
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from rig import pose, unpose, turn, adjacency, NAMES
from fit import transfer, clear, nearest, sewn_up, unfrayed, facing
from strands import rims
from lend import Lender, evenly, spread, nearest_of, links, quilt, Stripes, LUMA


# --- surfaces -------------------------------------------------------------
def poisson(P, n, depth, near=None):
    """A closed surface through oriented points, or only its part within `near` of them."""
    _, u = np.unique((P*2e4).round(), axis=0, return_index=True)
    P, n = P[u]+np.random.default_rng(0).normal(size=(len(u), 3))*3e-5, n[u]
    k = np.isfinite(n).all(1) & (np.linalg.norm(n, axis=1) > .5); P, n = P[k], n[k]
    ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(vertex_matrix=P, v_normals_matrix=n))
    ms.generate_surface_reconstruction_screened_poisson(depth=depth, pointweight=6, samplespernode=1.5, preclean=True, threads=1)
    a = ms.current_mesh(); V, T = a.vertex_matrix(), a.face_matrix()
    if near: T = T[(cKDTree(P).query(V, workers=-1)[0] < near)[T].all(1)]
    return V, T


def cut(V, T, f):
    """Keep where f < 0, splitting the triangles that f crosses so the edge is clean."""
    f = np.where(np.abs(f) < 1e-7, -1e-7, f); s = f[T] > 0; k = s.sum(1); out = [T[k == 0]]; new = []; made = {}; n = len(V)
    def on(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in made: t = f[key[0]]/(f[key[0]]-f[key[1]]); made[key] = n+len(new); new.append(V[key[0]]+t*(V[key[1]]-V[key[0]]))
        return made[key]
    for tri, o in zip(T[(k == 1) | (k == 2)], s[(k == 1) | (k == 2)]):
        i = int(np.argmax(o)) if o.sum() == 1 else int(np.argmin(o)); a, b, c = np.roll(tri, -i); p, q = on(a, b), on(a, c)
        out.append(np.array([[p, b, c], [p, c, q]] if o.sum() == 1 else [[a, p, q]]))
    V = np.vstack([V, np.array(new)]) if new else V; T = np.vstack(out); u, i = np.unique(T, return_inverse=True)
    return V[u], i.reshape(-1, 3)


def largest(V, T, least=.1):
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]]])
    c = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),)*2), False)[1]
    b = np.bincount(c[T[:, 0]]); T = T[b[c[T[:, 0]]] >= max(b.max()*least, 1)]
    u, i = np.unique(T, return_inverse=True); return V[u], i.reshape(-1, 3)


def hem(V, T, k=60, draw=None):
    """Even out torn edges: slide each open edge along itself. Where `draw` is true the edge is drawn towards a
    straight line instead, as a tailor cuts the front of a coat."""
    e, n = rims(T), len(V)
    M = sp.coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    d = np.asarray(M.sum(1)).ravel(); b = d > 0; start = V.copy(); V = V.copy()
    back = np.where(draw[b], 0, -.505)[:, None] if draw is not None else -.505
    for i in range(k): a = (M@V)[b]/d[b][:, None]; V[b] += (.5 if i % 2 == 0 else back)*(a-V[b])
    A = adjacency(T, n); D = np.asarray(A.sum(1)).ravel()[:, None]+1e-9; m = V-start
    for _ in range(12 if draw is None else 50): m = np.where(b[:, None], m, (A@m)/D*(.92 if draw is None else .97))
    return start+m


def smooth(V, T, k):
    A = adjacency(T, len(V)); D = np.asarray(A.sum(1)).ravel()[:, None]+1e-9
    for _ in range(k): V = .5*V+.5*(A@V)/D
    return V


def simple(V, T, n, ragged, mouths=None):
    """A lighter mesh without tears. `mouths` are points on the edges that are meant to be open."""
    V, T = largest(hem(V, T) if ragged else V, T); torn = np.zeros(len(T))
    if mouths is not None and len(mouths):
        e = np.unique(rims(T)); tear = np.zeros(len(V), bool); tear[e] = cKDTree(mouths).query(V[e])[0] > 1e-6; torn = tear[T].any(1).astype(float)
    ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(smooth(V, T, 2), T, f_scalar_array=torn)); ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices()
    ms.meshing_close_holes(maxholesize=60)          # done while the mesh is fine, when a cuff still has hundreds of edges
    if torn.any(): ms.compute_selection_by_condition_per_face(condselect='fq > 0.5'); ms.meshing_close_holes(maxholesize=600, selected=True)
    ms.meshing_remove_unreferenced_vertices(); a = ms.current_mesh(); a.compact(); V, T = largest(a.vertex_matrix(), a.face_matrix())
    if len(T) > n*8: ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(*(lambda v, t: largest(v.astype(float), t))(*fs.simplify(V.astype(np.float32), T.astype(np.int32), target_count=n*8, agg=2))))
    else: ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(V, T))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=n, preserveboundary=False, boundaryweight=2., qualitythr=.3)
    a = ms.current_mesh(); a.compact(); return largest(a.vertex_matrix(), a.face_matrix())


class Garment:
    def __init__(s, key):
        s.key, s.mk, s.R, s.lenders = key, settings(key), ROOT+key+'/', []
        s.S = Source(key, s.mk)
        r = np.load(s.R+'rest.npz', allow_pickle=True); s.X, s.F, s.part, s.B, s.M = r['X'], r['F'], r['part'], r['B'], r['M']
        s.J = r['J']; s.N = normals(s.X, s.F)
        s.Xc = np.load(s.R+'wrap.npz', allow_pickle=True)['X']; s.Nc = normals(s.Xc, s.F)

    # --- from the captured pose to the rest pose ---------------------------
    def weigh(s, P, n, T, parts):
        """Bones for captured cloth points. A limb and the trunk side by side: the nearest skin that faces the
        same way, evened out among neighbours. Otherwise found on a light copy of the cloth and filled in along it."""
        if 'arm' in parts:
            k = np.where(np.isin(s.part, parts))[0]; d, i = cKDTree(s.Xc[k]).query(P, k=48, workers=-1)
            j = (d+.05*(1-np.einsum('pkj,pj->pk', s.Nc[k][i], n))).argmin(1); w = s.B[k[i[np.arange(len(P)), j]]]
            use = np.where(w.max(0) > .01)[0]; a = w[:, use].astype(np.float32); f = np.c_[P, n*.02]; i = cKDTree(f).query(f, k=9, workers=-1)[1]
            for _ in range(30): a = a[i].mean(1)
            w = np.zeros((len(P), w.shape[1])); w[:, use] = a; return w/w.sum(1, keepdims=True)
        ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(vertex_matrix=P, face_matrix=T)); ms.meshing_remove_duplicate_vertices(); ms.meshing_remove_unreferenced_vertices()
        ms.meshing_decimation_quadric_edge_collapse(targetfacenum=12000, preserveboundary=True, qualitythr=.4)
        ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(); ms.meshing_remove_unreferenced_vertices()
        a = ms.current_mesh(); v, t = a.vertex_matrix(), a.face_matrix()
        w, sure = transfer(v, t, s.Xc, s.F, s.B, np.isin(s.part, parts)); m = normals(v, t)
        d, i = cKDTree(np.c_[v, m*.03]).query(np.c_[P, n*.03], k=4, workers=-1); k = 1/(d+1e-3); k /= k.sum(1, keepdims=True)
        return np.einsum('pk,pkj->pj', k, w[i])

    def unfold(s, P, n, T, parts, tear=1.8):
        """Captured points to the rest pose. Triangles that would have to stretch were bridges between layers."""
        w = s.weigh(P, n, T, parts)
        Q, inv = unpose(P, w, s.M); m = turn(n, inv); ok = np.ones(len(P), bool)
        if len(T):
            L = lambda V: np.stack([np.linalg.norm(V[T[:, a]]-V[T[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1)
            r = (L(Q)/np.maximum(L(P), 1e-5)).max(1); ok[T[r > tear].ravel()] = False
        return Q, m, ok, w

    def height(s, g, P, n):
        """How far the cloth hangs off every body vertex: measured along the skin's normal, spread over the
        skin where nothing was measured, so an unseen stretch continues the cloth around it."""
        X, N = s.X, s.N; tree = cKDTree(P); h = np.full(len(X), np.nan); sel = np.isin(s.part, g['parts']) & s.within(g)
        for z in np.arange(.002, g.get('loose', .07), .004):
            d, i = tree.query(X+N*z, workers=-1); hit = np.isnan(h) & sel & (d < .006) & ((n[i]*N).sum(1) > .5); h[hit] = ((P[i]-X)*N).sum(1)[hit]
        s.got = got = ~np.isnan(h); s.met = h; A = adjacency(s.F, len(X)); k = got.astype(float); val = np.where(got, h, 0)
        med = np.array(A@val)/np.maximum(A@k, 1); val = np.where(got & (A@k > 2), np.median([val, med, val], 0), val)
        L = sp.diags(np.asarray(A.sum(1)).ravel())-A; Q = (L@sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@L)
        out = sl.splu((sp.diags(k*.3+1e-5)+Q*2+L*.02).tocsc()).solve(val*(k*.3)+1e-5*g['gap'])
        return out.clip(.002, g.get('loose', .07)), sel

    def others(s, g, name):
        """The same garment in other captures, see lend.py. They are kept for the colours."""
        s.lenders = []
        for key in g.get('more', []): o = Garment(key); o.mk['garments'] = {name: {**g, **o.mk.get('garments', {}).get(name, {})}}; s.lenders.append(Lender(o, name)); s.lenders[-1].g = o.mk['garments'][name]
        return s.lenders

    def lent(s, h, sel):
        """How far the cloth hangs off the skin where this capture saw nothing, from the others: let in or out until each
        is level with the cloth around the gap. Only the height is taken, for cloth bunched up in another pose unfolds badly."""
        A = adjacency(s.F, len(s.X)); D = np.asarray(A.sum(1)).ravel(); L = sp.diags(D)-A; stiff = (L@sp.diags(1/np.maximum(D, 1))@L)*2+L*.02; even = lambda k, x: sl.splu((sp.diags(k*.3+1e-4)+stiff).tocsc()).solve(x*k*.3); mine, h0 = s.got.copy(), s.met.copy(); num, den = np.zeros(len(s.X)), np.zeros(len(s.X))
        for o in s.lenders:
            k = o.good[o.cloth] & o.ok; s.height(o.g, o.Q[k], o.m[k]); his, h1 = s.got, s.met; both = mine & his; e = even(both*1., np.where(both, h0-h1, 0).clip(-.03, .03)); new = his & ~mine & sel; num[new] += (h1+e)[new]; den[new] += 1; print('  height from %s: %d skin points, out of level by mm %.1f' % (o.key, new.sum(), 1000*np.median(np.abs((h0-h1)[both]))))
        k = den > 0; new = num/np.maximum(den, 1); fill_ = even(mine*1.+k*.15, np.where(k & ~mine, new, np.where(mine, h0, 0))); print('  height known of %.2f, of %.2f with the others' % (mine[sel].mean(), (mine | k)[sel].mean())); return np.where(k & ~mine, fill_, h).clip(.002, .07)

    def hidden(s, name, g, P, h, sel):
        """Body points where this garment must run but nothing was seen of it, all in the rest pose."""
        seen = cKDTree(s.S.v[s.S.lab == 0]).query(s.Xc, workers=-1)[0]
        Q = s.X+s.N*h[:, None]; k = sel & (seen > g.get('skin', .015)) & (cKDTree(P).query(Q, workers=-1)[0] > g.get('reach', .014))
        return Q[k], s.N[k]

    def within(s, g):
        """The part of the body a garment covers, told in bone lengths so that it holds for any body."""
        out = np.ones(len(s.X), bool)
        for limb, (a, b) in g.get('span', {}).items():
            for side in ('Left', 'Right'):
                p, q = {'arm': ('UpperArm', 'Hand'), 'leg': ('UpperLeg', 'Foot')}[limb]; p, q = s.J[NAMES.index(side+p)], s.J[NAMES.index(side+q)]
                L = np.linalg.norm(q-p); t = (s.X-p)@(q-p)/L/L
                on = np.isin(s.part, {'arm': ['arm', 'hand'], 'leg': ['leg', 'foot']}[limb]) & (s.X[:, 0]*(1 if side == 'Left' else -1) > 0)
                out &= ~on | ((t > a) & (t < b))
        trunk = np.isin(s.part, ['trunk', 'neck']); lo, hi = g.get('trunk', (0, 9)); hips, neck = s.J[NAMES.index('Hips')][1], s.J[NAMES.index('Neck')][1]
        t = (s.X[:, 1]-hips)/(neck-hips); out &= ~trunk | ((t > lo) & (t < hi)); return out

    def make(s, name):
        g, S, mk = s.mk['garments'][name], s.S, s.mk; g['size'] = int(os.environ.get('CLOTH_SIZE', g['size'])); lab = g['label']; parts = g['parts']
        k = (S.lab == lab) & (S.v[:, 1] >= mk.get('floor', .004))
        if name == 'shoe': k &= S.v[:, 0]*mk['shoe_side'] > mk['shoe_split']
        if 'shy' in g: k &= cKDTree(S.v[S.lab == 1]).query(S.v, workers=-1)[0] > g['shy']         # cloth right beside hair is torn in the scan: rebuilt from what surrounds it
        P, n = S.v[k], S.n[k]; back = np.full(len(S.v), -1); back[k] = np.arange(k.sum()); T = back[S.f]; T = T[(T >= 0).all(1)]
        Q, m, ok, _ = s.unfold(P, n, T, parts); print(name, 'points %d, bridges torn %d' % (len(P), (~ok).sum())); s.torn = Q[~ok]; s.doubt = s.mashed(g, k, ok, Q, T); Q, m = Q[ok], m[ok]
        for bx in g.get('other', []):          # a side that a hand rubbed against: take the other side
            keep = ~s.inside(Q, bx); j = s.inside(Q*[-1, 1, 1], bx); Q, m = np.vstack([Q[keep], Q[j]*[-1, 1, 1]]), np.vstack([m[keep], m[j]*[-1, 1, 1]])
        real = Q.copy(); edges = [s.edge(c, real) for c in s.both(g.get('open', []))]
        if g.get('beside'):          # it ends where the scan shows something else next to it: lapels, vents, sleeves
            j = np.isin(S.lab, g['beside']) & (cKDTree(P).query(S.v, workers=-1)[0] < .12); o, on, ook, _ = s.unfold(S.v[j], S.n[j], np.zeros((0, 3), int), g.get('beside_parts', parts)); far_ = cKDTree(o); near_ = cKDTree(real)
            ledge = (cKDTree(real).query(o, workers=-1)[0] < .03); s.other = o[ledge], on[ledge]
            sleeved = any('Arm' in k for c in g.get('open', []) for k in c['axis'])          # then a curve ends the sleeves, and only that
            def boundary(V): f = near_.query(V, workers=-1)[0]-far_.query(V, workers=-1)[0]; return np.where(np.isin(s.part[cKDTree(s.X).query(V, workers=-1)[1]], ['arm', 'hand']), -.015, f) if sleeved else f
            edges.append(boundary); boundary.even = True
        else: s.other = None
        if g.get('gap'):
            h, sel = s.height(g, Q, m)      # flaps beside a tear stand off from the cloth around them
            if (~ok).any() and 'arm' in parts:
                d, i, w, c = nearest(Q, s.X, s.F); up = ((Q-c)*(s.N[s.F[i]]*w[..., None]).sum(1)).sum(1); e = np.abs(up-(h[s.F[i]]*w).sum(1))
                j = (cKDTree(s.torn).query(Q, workers=-1)[0] < g.get('frayed', .03)) & (e > .008); Q, m = Q[~j], m[~j]; print(name, 'frayed points dropped', int(j.sum())); h, sel = s.height(g, Q, m)
            if s.others(g, name): h = s.lent(h, sel)
            q, qn = s.hidden(name, g, Q, h, sel); k = ~s.within_any(q, g.get('opened', [])); q, qn = q[k], qn[k]; print(name, 'guessed points', len(q))
            if len(q) > 8:        # split the coarse body faces they sit on
                ii = cKDTree(q).query(q, k=7)[1]; q, qn = np.vstack([q]+[(q+q[ii[:, j]])/2 for j in range(1, ii.shape[1])]), np.vstack([qn]*ii.shape[1])
                Q, m = np.vstack([Q, q]), np.vstack([m, qn])
        if s.other is not None: Q, m = np.vstack([Q, s.other[0]]), np.vstack([m, s.other[1]])
        V, T = poisson(Q, m, g['depth'], None if edges else g.get('near', .012))
        for f in edges:
            h = f(V)
            if hasattr(f, 'even'):
                A = adjacency(T, len(V)); D = np.asarray(A.sum(1)).ravel()+1e-9; h = h.clip(-.015, .015)
                for _ in range(g.get('even', 12)): h = .5*h+.5*(A@h)/D
            V, T = largest(*cut(V, T, h))
        # what is left must lie near something captured, or over a part of the body the garment covers
        if edges:
            far = cKDTree(real).query(V, workers=-1)[0]; seen = cKDTree(s.S.v[s.S.lab == 0]).query(s.Xc, workers=-1)[0]
            ok = (far < .006) | ((s.within(g) & (seen > g.get('skin', .015)))[cKDTree(s.X).query(V, workers=-1)[1]] & (far < .2))
            ok &= (far < .004) | ~s.within_any(V, g.get('opened', []))          # an open collar stays open
            T = T[ok[T].all(1)]; V, T = largest(V, T)
        if g.get('front'):          # the free edges of a coat cut along a line (height, x), inside the facing that shows beside them in the scan
            for q in g['front']:
                q = np.array(q); side = np.sign(q[0, 1]); order = np.argsort(q[:, 0]); x = np.interp(V[:, 1], q[order, 0], side*q[order, 1]); V, T = largest(*cut(V, T, np.where((V[:, 2] > s.J[NAMES.index('Hips')][2]+.03) & (side*V[:, 0] > -.05) & (V[:, 1] < q[:, 0].max()), x-side*V[:, 0], -1.)))
        if 'facing' in g:       # half a view of the inside of a collar is only shreds: in these boxes the cloth ends where it turns inwards
            T = T[~(facing(V, T, s.X, s.F) & s.within_any(V, g['facing']))[T].any(1)]; V, T = largest(V, T)
        if 'unfray' in g: V, T = largest(*unfrayed(V, T, g['unfray'])); V = hem(V, T, g.get('draw', 300))
        mouths = None
        if edges: mouths = s.mouths(V, T, edges)
        if s.other is not None: V = hem(V, T, g.get('hem', 14), ~np.isin(s.part[cKDTree(s.X).query(V)[1]], ['arm', 'hand']) if g.get('drawn') else None)
        D, DT = V, T; V, T = simple(V, T, g['tris'], not edges, V[mouths] if edges else None)
        if edges: V, T = sewn_up(V, T, g.get('slit', .12))
        if g.get('cuffs'): V = hem(V, T, g['cuffs'], np.isin(s.part[cKDTree(s.X).query(V)[1]], ['arm', 'hand']))          # the rings of the sleeves evened out
        if g.get('drawn'):      # thinning the mesh leaves teeth in a long free edge: the front of a coat falls in one line, its lapels keep theirs
            arm = np.isin(s.part[cKDTree(s.X).query(V)[1]], ['arm', 'hand']); V = hem(V, T, g.get('line', 80), ~arm & (V[:, 1] < g['drawn'] if g['drawn'] is not True else ~arm))
        s.calm = np.zeros(len(V))
        if 'shy' in g or 'waist' in g:          # what was guessed meets what was seen without a step
            A = adjacency(T, len(V)); Dg = np.asarray(A.sum(1)).ravel()+1e-9; w = np.clip((cKDTree(real).query(V, workers=-1)[0]-.0015)/.004, 0, 1)
            for _ in range(g.get('calm', 8)): w = np.maximum(w, (A@w)/Dg)
            for i in range(40): V = V+w[:, None]*((A@V)/Dg[:, None]-V)*(.6 if i % 2 == 0 else -.5)
            for bx in g.get('calmed', []):          # a groove between captured cloth and made cloth, drawn across like the seat of trousers
                w = s.inside(V, bx).astype(float); inner = w.copy()
                for _ in range(2): w = np.maximum(w, .6*(A@w)/Dg)
                for i in range(120): V = V+w[:, None]*((A@V)/Dg[:, None]-V)*.5
                s.calm = np.maximum(s.calm if isinstance(s.calm, np.ndarray) else 0, w)
            s.calm = np.maximum(s.calm, np.clip((cKDTree(real).query(V, workers=-1)[0]-.0015)/.004, 0, 1)) if 'calmed' in g else w
        print(name, 'dense', len(DT), 'final', len(T))
        s.finish(name, g, V, T, D, DT)

    def mouths(s, V, T, edges):
        """Which open edges are meant: for every hem, cuff or collar the one loop that follows it best. All others are tears."""
        r = rims(T); loop = connected_components(sp.coo_matrix((np.ones(len(r)), (r[:, 0], r[:, 1])), (len(V),)*2), False)[1]; e = np.unique(r); l = loop[e]; size = np.bincount(l); keep = np.zeros(len(size), bool)
        for f in edges:
            on = np.bincount(l, np.abs(f(V[e])) < .008, len(size))
            if hasattr(f, 'even'): keep |= (on > size*.25) & (size > 80)
            else: keep[on.argmax()] |= on.max() > 0
        print('  open edges kept %d, tears closed %d' % (keep.sum(), (size[np.unique(l)] > 0).sum()-keep.sum())); return e[keep[l]]

    def mashed(s, g, k, ok, Q, T):
        """Captured cloth whose colour is not to be trusted: with no room round it, broken into shards, or pulled out
        of a small mash when the layers come apart. Judged by the company it keeps, so that specks stay."""
        S = s.S; i = np.where(k)[0]; P = S.v[i]; L = lambda V: np.stack([np.linalg.norm(V[T[:, a]]-V[T[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1)
        bad = ~ok; r = (L(Q)/np.maximum(L(P), 1e-5)); bad[T[(r.max(1) > g.get('pull', 1.45)) | (r.min(1) < .45)].ravel()] = True
        A = (adjacency(S.f, len(S.v)) > 0).astype(np.float32); D = np.maximum(np.asarray(A.sum(1)).ravel(), 1); sm = S.n.copy()
        for _ in range(4): sm = A@sm+sm
        sm /= np.linalg.norm(sm, axis=1, keepdims=True)+1e-12; rough = (1-(S.n*sm).sum(1)).astype(np.float32)
        for _ in range(10): rough = .5*rough+.5*(A@rough)/D
        shut = np.asarray(igl.ambient_occlusion(S.v, S.f.astype(np.int64), P+S.n[i]*.0008, S.n[i], 48)).ravel(); bad |= (rough[i] > g.get('shards', .08)) | (shut > g.get('shut', .8))
        s.alien = np.zeros(len(S.v), bool)
        if 0 in g.get('beside', []) or 'hue' in g:      # skin that shows through the label, and red badges: nearer to skin than to cloth in colour
            uv = np.zeros((len(S.v), 2)); uv[S.f.ravel()] = S.t[S.g.ravel()]; h, w = S.img.shape[:2]; c = S.img[((1-uv[:, 1])*h).astype(int).clip(0, h-1), (uv[:, 0]*w).astype(int).clip(0, w-1)].astype(np.float32); red = c[:, 0]-c[:, 2]
            for _ in range(2): red = .5*red+.5*(A@red)/D
            line = .6*np.median(red[i])+.4*np.median(red[S.lab == 0]) if 'hue' not in g else 0; s.alien[i] = red[i] > line if 'hue' not in g else (np.abs(red[i]-np.median(red[i])) > g['hue']) | (c[i].mean(1) < .55*np.median(c[i].mean(1))); al = s.alien.astype(np.float32)
            for _ in range(3): al = ((A@al+al) > 0).astype(np.float32)
            s.alien = al > 0; print('  of another colour %.3f' % s.alien[i].mean())
        few = np.arange(len(P))[::6]; near = cKDTree(Q[few]).query(Q, k=48, workers=-1)[1]; share = bad[few][near].mean(1); out = np.zeros(len(S.v), bool); out[i] = share > g.get('doubt', .22)
        print('  colour not trusted %.2f' % out[i].mean()); return out | s.alien

    def along(s, W):
        """Which way the cloth's threads run at each vertex: down the trunk, down the limbs."""
        a = np.tile([0., -1, 0], (len(NAMES), 1))
        for S in ('Left', 'Right'):
            for p, q, words in (('UpperArm', 'Hand', ('Arm', 'Hand')), ('UpperLeg', 'Foot', ('Leg', 'Foot'))):
                v = s.J[NAMES.index(S+q)]-s.J[NAMES.index(S+p)]; v /= np.linalg.norm(v)
                for i, n in enumerate(NAMES):
                    if n.startswith(S) and any(w in n for w in words): a[i] = v
        out = W@a; return out/(np.linalg.norm(out, axis=1, keepdims=True)+1e-9)

    def carry(s, name, V, N, T, uv, W, C, G, size):
        """Fill what nobody saw with the same cloth from elsewhere: round the same limb or the trunk, further along it, or
        from the other side. Each piece moves as a whole, and a graph cut chooses few large pieces whose seams show least
        (lend.quilt). Seen scraps inside a hole go with the hole."""
        g = s.mk['garments'][name]; P, Nn, a, m = layout(V, N, s.along(W), T, uv, T, size); h = (slice(None, None, 2),)*2; at = np.where(m[h]); p, n, ax, c, ok = P[h][at], Nn[h][at], a[h][at], C[h][at], G[h][at] > .5; n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; ax /= np.linalg.norm(ax, axis=1, keepdims=True)+1e-9
        lead = layout(V, N, np.repeat(W.argmax(1)[:, None], 3, 1).astype(float), T, uv, T, size)[2][h][at][:, 0].round().astype(int).clip(0, len(NAMES)-1); hub = np.zeros((len(NAMES), 3)); limb = np.zeros(len(NAMES), int); mid = (s.J[NAMES.index('Hips')]+s.J[NAMES.index('Chest')])/2
        for i, b in enumerate(NAMES):
            S_ = b[:4] if b.startswith('Left') else b[:5]; k = 1 if 'Arm' in b or 'Hand' in b else 2 if 'Leg' in b or 'Foot' in b else 0; limb[i] = 2*k+(S_ == 'Right')*(k > 0); hub[i] = mid if not k else s.J[NAMES.index(S_+('Lower' if 'Lower' in b or 'Hand' in b or 'Foot' in b else 'Upper')+('Arm' if k == 1 else 'Leg'))]
        limb = limb[lead]; other = np.array([0, 0, 3, 2, 5, 4]); some = np.arange(len(p))[::max(len(p)//150000, 1)]; few = some[evenly(p[some], n[some], .006)]; at_ = p[few], n[few]; own = nearest_of(at_, p, n); known = s.share(ok, p, n, at_, 14) > .7; beside = links(*at_); e = beside[known[beside].all(1)]
        part_ = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(few),)*2), False)[1]; known &= np.bincount(part_)[part_] > g.get('scrap', 40); ok &= known[own] | (s.share(ok, p, n, at_, 40) > .85)[own]; first = ok.copy()
        far = s.share(ok, p, n, at_, 1500) < .35 if g.get('bare') else np.zeros(len(few), bool)         # a great stretch nobody saw stays plain
        moves = [(t, y, f) for f in (0, 1) for t in ([0]+[x*k for x in range(12, 181, 12) for k in (1, -1)] if not f else (0, 15, -15)) for y in (0, .03, -.03, .06, -.06, .1, -.1, .15, -.15) if f or t or y]
        def source(i, move, tree, srcs, beyond):          # which seen point the points i would copy, -1 for none
            t, y, f = move; q = np.radians(t); o = hub[lead[i]]; r = p[i]-o; lon = (r*ax[i]).sum(1, keepdims=True)*ax[i]; r = r-lon; nl = (n[i]*ax[i]).sum(1, keepdims=True)*ax[i]; nr = n[i]-nl; mir = np.array([-1, 1, 1]) if f else 1
            to = (o+lon+r*np.cos(q)+np.cross(ax[i], r)*np.sin(q)+ax[i]*y)*mir; tn = (nl+nr*np.cos(q)+np.cross(ax[i], nr)*np.sin(q))*mir; d, j = tree.query(to, distance_upper_bound=.045 if t or f else .02, workers=-1); hit = np.isfinite(d); j = srcs[np.where(hit, j, 0)]
            u = to-p[j]; u -= n[j]*(u*n[j]).sum(1, keepdims=True); return np.where(hit & (np.linalg.norm(u, axis=1) < beyond) & ((n[j]*tn).sum(1) > .4) & (limb[j] == (other[limb[i]] if f else limb[i])), j, -1)
        for round_, dear in enumerate((1.6, 3., 5.)):          # leaving a place plain gets dearer
            known = s.share(ok, p, n, at_, 12) > .7
            if ok.all(): break
            lum = s.share(c@LUMA, p, n, at_, 4)/np.median(c[ok]@LUMA); srcs = np.where(ok)[0][::3]; tree = cKDTree(p[srcs]); tone = np.full((len(few), len(moves)+1), np.nan, np.float32); alone = np.full((len(few), len(moves)+1), 6, np.float32); tone[known, 0] = lum[known]; alone[:, 0] = np.where(known | far, 0, dear); full = (c@LUMA)/np.median(c[ok]@LUMA)
            for j, v in enumerate(moves): k = source(few, v, tree, srcs, .005); hit = k >= 0; tone[hit, j+1] = full[k[hit]]; alone[hit & ~known & ~far, j+1] = .2+abs(v[1])+abs(v[0])*.001-.1*(v == (0, 0, 1))
            who = quilt(alone, tone, beside, g.get('seam', 1.2), .5)-1; t = np.where(~ok)[0]; d, i = cKDTree(np.c_[at_[0], at_[1]*.03]).query(np.c_[p[t], n[t]*.03], k=5, workers=-1); w = np.exp(-(d/.0035)**2)+1e-9; w[who[i] < 0] = 0; num, den = np.zeros((len(t), 3)), np.zeros(len(t)); srcs = np.where(ok)[0]; tree = cKDTree(p[srcs])
            for j in np.unique(who[who >= 0]):
                wj = (w*(who[i] == j)).sum(1); k = np.where(wj > 1e-4)[0]
                if len(k): f = source(t[k], moves[j], tree, srcs, .003); hit = f >= 0; num[k[hit]] += c[f[hit]]*wj[k[hit]][:, None]; den[k[hit]] += wj[k[hit]]
            got = den > 1e-4; c[t[got]] = num[got]/den[got][:, None]; ok[t[got]] = True
        # copied cloth takes the light of its surroundings: how bright they are on the whole, carried evenly over the gap
        if (ok & ~first).any():
            real = s.share(first, p, n, at_, 14) > .7; bright = s.share((c@LUMA)*ok, p, n, at_, 160)/np.maximum(s.share(ok*1., p, n, at_, 160), .05); mine = s.share((c@LUMA)*first, p, n, at_, 160)/np.maximum(s.share(first*1., p, n, at_, 160), .05)
            L = sp.coo_matrix((np.ones(2*len(beside)), (np.r_[beside[:, 0], beside[:, 1]], np.r_[beside[:, 1], beside[:, 0]])), (len(few),)*2).tocsr(); K = sp.diags(real*1.+1e-6)+sp.diags(np.asarray(L.sum(1)).ravel())-L; want = sl.spsolve(K.tocsc(), mine*real); k = np.where(ok & ~first)[0]; c[k] *= spread(at_, (want/np.maximum(bright, 1)).clip(.5, 1.8), p[k], n[k], .01)[:, None]
        got = np.zeros((size//2,)*2, np.float32); im = np.zeros((size//2, size//2, 3), np.float32); fresh = got.copy(); got[at] = ok; im[at] = c; fresh[at] = ok & ~first; gone = np.zeros_like(got); gone[at] = ~first
        new = cv2.resize(np.maximum(fresh, gone), (size, size), interpolation=cv2.INTER_NEAREST)*m; im = cv2.resize(fill(im, got), (size, size), interpolation=cv2.INTER_LINEAR); print(name, 'carried on from elsewhere %.2f of the cloth, left plain %.2f' % (fresh[at].mean(), 1-ok.mean()))
        return np.where(new[..., None] > 0, im, C), np.maximum(G, new)

    def borrow(s, name, g, V, N, T, uv, W, tg, size, idx, q, nn, col, sn, good):
        """What this capture did not see, from the others: laid on at a few thousand points, chosen by worth, blended at the seams."""
        ax = s.along(W); P, n, a, _ = (x[idx] if x.ndim > 2 else x for x in layout(V, N, ax, T, uv, T, size)); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; some = np.arange(len(P))[::max(len(P)//150000, 1)]; few = some[evenly(P[some], n[some], .005)]; at_ = P[few], n[few]
        d, i = cKDTree(np.c_[V, N*.02]).query(np.c_[P[few], n[few]*.02], k=4, workers=-1); w = 1/(d+1e-3); w /= w.sum(1, keepdims=True); Wf = np.einsum('pk,pkj->pj', w, W[i]); ok = s.share(good > .5, P, n, at_) > .6; soft = np.stack([col[few]]).mean(0); moves, worth, shown = [], [good_ := s.share(good > .5, P, n, at_, 12)], [soft@LUMA]
        for o in s.lenders:
            off, up = o.slide(P[few], n[few], Wf, a[few], soft, ok); moves.append(off+up); f, nf, _ = o.lay(P[few], n[few], Wf, a[few]); c, _, wo = o.see(f+off+up, nf, g.get('sure', .009)); worth.append(wo); shown.append(c@LUMA)
        worth = np.array(worth); top_ = np.quantile(shown[0][ok], .85); tone = np.array(shown)/top_; tone[worth < .1] = np.nan; worth[1:] = np.array([s.share(x, *at_, at_, 10) for x in worth[1:]])
        alone = np.c_[np.full(len(few), .8), np.where(worth[0] > .4, 1-worth[0], 4), np.where(worth[1:] > .1, .15+1.2*(1-np.minimum(worth[1:]*2.5, 1)), 4).T]; who = quilt(alone, np.vstack([tone[0]*np.nan, tone]).T, links(*at_), sweeps=4)-1; print('  points taken from', ' '.join('%s %.2f' % (k, (who == j-1).mean()) for j, k in enumerate(['nobody', s.key]+[o.key for o in s.lenders]))); s.shares = {}
        total = np.zeros(len(P), np.float32); C = np.zeros((len(P), 3), np.float32); R = C.copy(); here = spread(at_, (who == 0)*1., P, n, .0035)*(good > .5); own = who[nearest_of(at_, P, n)] >= 0; total += here; C += col*here[:, None]; R += sn*here[:, None]; t = tg[:, :3]; tc = layout(V, tg[:, :3], tg[:, :3], T, uv, T, size)[2][idx]; tc /= np.linalg.norm(tc, axis=1, keepdims=True)+1e-9; bc = np.cross(nn, tc)
        inv = np.linalg.inv(pose(V, W, s.M)[1]); rest = np.einsum('vab,vb->va', inv, t)
        for j, o in enumerate(s.lenders):
            hold = np.maximum(spread(at_, (who == j+1)*1., P, n, .0035), .002*(own & (here < .3))); k = np.where(hold > .0015)[0]
            if not len(k): continue
            q_, n_, t_ = o.lay(V, N, W, rest); lq, ln, lt, _ = layout(q_, n_, t_, T, uv, T, size); lq, ln, lt = (x[idx][k] for x in (lq, ln, lt)); ln /= np.linalg.norm(ln, axis=1, keepdims=True)+1e-9; lt -= ln*(lt*ln).sum(1, keepdims=True); lt /= np.linalg.norm(lt, axis=1, keepdims=True)+1e-9
            c, r, wo = o.see(lq+spread(at_, moves[j], P[k], n[k]), ln, g.get('sure', .009)); wo = hold[k]*np.minimum(wo*4, 1); lb = np.cross(ln, lt); r = nn[k]*(r*ln).sum(1, keepdims=True)+tc[k]*(r*lt).sum(1, keepdims=True)+bc[k]*(r*lb).sum(1, keepdims=True); C[k] += c*wo[:, None]; R[k] += r*wo[:, None]; total[k] += wo; s.shares[o.key] = float(((wo > .3) & (here[k] < .3)).sum()/len(P))
        s.shares = {s.key: float((here > .3).mean()), **s.shares}; new = (total > 5e-4) & (here < .98); col[new] = C[new]/total[new][:, None]; R /= np.linalg.norm(R, axis=1, keepdims=True)+1e-9; sn[new] = R[new]; good[:] = np.where(total > 5e-4, 1, 0); print('  cloth seen by', ' '.join('%s %.2f' % x for x in s.shares.items()), '= %.2f' % good.mean())

    def share(s, x, P, N, at_, k=30):
        """The mean of x around a few points."""
        few = np.arange(len(P))[::max(len(P)//400000, 1)]; return x[few][cKDTree(np.c_[P[few], N[few]*.03]).query(np.c_[at_[0], at_[1]*.03], k=k, workers=-1)[1]].mean(1).astype(np.float32)

    def striped(s, name, V, N, T, uv, W, C, G, size):
        """What no capture saw of a striped cloth: its stripes carried on from all sides, see `Stripes`."""
        g = s.mk['garments'][name]; P, Nn, a, m = layout(V, N, s.along(W), T, uv, T, size); at = np.where(m); p, n, ax = P[at], Nn[at], a[at]; n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; ok = G[at] > .5; first = ok.mean()
        few = np.arange(len(p))[::max(len(p)//150000, 1)]; few = few[evenly(p[few], n[few], .005)]; at_ = p[few], n[few]; known = s.share(ok, p, n, at_, 14) > .7; e = links(*at_); e = e[known[e].all(1)]
        part_ = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(few),)*2), False)[1]; small = np.bincount(part_)[part_] < g.get('scrap', 150); known &= ~small         # scraps with nothing real around them only confuse
        own = nearest_of(at_, p, n); ok &= known[own]; tone = s.share(C[at]*ok[:, None], p, n, at_, 8)/np.maximum(s.share(ok*1., p, n, at_, 8), .05)[:, None]
        S_ = Stripes(*at_, ax[few], tone, known, g['stripe']); ok &= ~S_.torn[own]; t = np.where(~ok)[0]; c = np.concatenate([S_.color(p[k], n[k]) for k in np.array_split(t, max(len(t)//400000, 1))]); C = C.copy(); G = G.copy()
        c = c+np.random.default_rng(2).normal(size=(len(t), 1))*2.5; C[at[0][t], at[1][t]] = c; G[at] = 1; s.shares['made'] = float((~ok).mean()); print(name, 'real cloth %.2f, stripes carried on over %.2f' % (ok.mean(), s.shares['made'])); return C, G

    def both(s, rows):
        """A record that names Left bones stands for both sides."""
        out = []
        for c in rows:
            out.append(c)
            if any('Left' in k for k in c['axis']): out.append({**c, 'axis': [k.replace('Left', 'Right') for k in c['axis']]})
        return out

    def opening(s, c):
        """The frame of a hem, cuff or collar: height along a bone line and angle round it, for the points that belong to it."""
        a, b = (s.J[NAMES.index(k)] for k in c['axis']); L = np.linalg.norm(b-a); x = (b-a)/L
        z = np.array([0, 0, 1.])-x*x[2]; z /= np.linalg.norm(z); y = np.cross(z, x)
        def frame(P):
            t = (P-a)@x/L; r = P-a-t[:, None]*x*L; return t, np.arctan2(r@y, r@z), np.linalg.norm(r, axis=1)
        return frame, L

    def edge(s, c, real):
        """How far the cloth really runs at each angle: a smooth closed curve through its ends, deaf to flaps and tears."""
        frame, L = s.opening(c); o = c.get('order', 2)
        if c.get('like') and c['like'] not in c['axis'][0]:
            other = {**c, 'axis': [k.replace('Left', 'x').replace('Right', 'Left').replace('x', 'Right') for k in c['axis']]}; h = s.curve(other, real)*np.array([1]+[1, -1]*o)
        else: h = s.curve(c, real)
        A = lambda x: np.stack([np.ones_like(x)]+[f(k*x) for k in range(1, o+1) for f in (np.cos, np.sin)], 1)
        def f(P): t, th, r = frame(P); return np.where((t > c['from']-.15) & (r < c['wide']*1.3), (t-A(th)@h)*L+c.get('in', .003), -1)
        return f

    def curve(s, c, real):
        frame, L = s.opening(c); t, th, r = frame(real); on = (t > c['from']) & (t < c.get('to', 9)) & (r < c['wide']); t, th = t[on], th[on]
        n = 48; bin_ = ((th+np.pi)/(2*np.pi)*n).astype(int) % n; mid = (np.arange(n)+.5)/n*2*np.pi-np.pi; o = c.get('order', 2)
        end = np.array([np.quantile(t[bin_ == k], .99) if (bin_ == k).sum() > 5 else np.nan for k in range(n)]); 
        if 'unseen' in c: end = np.where(np.isnan(end), c['unseen'], end)        # hidden under hair, say
        ok = ~np.isnan(end)
        A = lambda x: np.stack([np.ones_like(x)]+[f(k*x) for k in range(1, o+1) for f in (np.cos, np.sin)], 1); w = np.ones(ok.sum())
        for _ in range(30): h = np.linalg.lstsq(A(mid[ok])*w[:, None], end[ok]*w, rcond=None)[0]; e = (end[ok]-A(mid[ok])@h)*L; w = 1/(1+(e/.006)**2)
        print('  edge at', c['axis'], 'mean %.3f, spread of the torn ends mm %.1f' % (h[0], 1000*np.median(np.abs(e))))
        return h

    @classmethod
    def within_any(s, P, boxes): return np.any([s.inside(P, b) for b in boxes], 0) if boxes else np.zeros(len(P), bool)

    @staticmethod
    def inside(P, bx): return ((P > bx[:3]) & (P < bx[3:])).all(1)

    # --- colour and relief ---------------------------------------------------
    def finish(s, name, g, V, T, D, DT):
        S, mk, size = s.S, s.mk, g['size']
        W, sure = transfer(V, T, s.X, s.F, s.B, np.isin(s.part, g['parts']), far=.08); print(name, 'sure of its bones %.2f' % sure.mean())
        low = g.get('clear', .003) if name != 'shoe' else -.01
        V, left = clear(V, T, s.X, s.F, low); print(name, 'inside the body after clearing, mm %.1f' % (left*1000))
        vm, ti, uv = xatlas.parametrize(V.astype(np.float32), T.astype(np.uint32)); V2, T2, W2 = V[vm], ti.astype(np.int64), W[vm]
        n0 = normals(V, T); d, fi, _ = igl.point_mesh_squared_distance(V, D, DT.astype(np.int64))[:3]      # shading follows the dense surface
        dn = normals(D, DT)[DT[fi]].mean(1); n0 = np.nan_to_num(np.where(((dn*n0).sum(1) > .3)[:, None], dn, n0)); n0 = n0*(1-s.calm[:, None])+normals(V, T)*s.calm[:, None]; n0 /= np.linalg.norm(n0, axis=1, keepdims=True)+1e-9
        N2 = n0[vm]; Vc, A = pose(V2, W2, s.M); Nc = turn(N2, A)
        tg = tangents(Vc, Nc, T2, uv, T2); P_, Nn, Tt, m = layout(Vc, Nc, tg[:, :3], T2, uv, T2, size); idx = np.where(m); q = P_[idx]
        ok = S.lab == g['label']; Ad = adjacency(S.f, len(S.v)).astype(np.float32); bad = (S.lab == 1).astype(np.float32)
        for i in range(10): bad = ((Ad@bad > 0) | ((S.lab == 0) & (i > 7))).astype(np.float32)
        ok &= (bad == 0) & ~s.doubt
        if 'shy' in g: ok &= cKDTree(S.v[S.lab == 1]).query(S.v, workers=-1)[0] > g['shy']
        clean = ok[S.f].all(1)
        d, fi, w = S.at(q, clean); col = S.color(fi, w); sn = S.normal(fi, w); nn = Nn[idx]/np.linalg.norm(Nn[idx], axis=1, keepdims=True)
        good = ((d < g.get('sure', .009)) & ((sn*nn).sum(1) > .2) & ((S.aside(q, fi, w, sn) < g.get('aside', .002)) | (name == 'shoe'))).astype(np.float32); soft = np.zeros(0, int)
        if 'cool' in g: good *= (col[:, 2] > col[:, 0]*g['cool'])         # skin or hair showing through at an edge
        if 'dark' in g: good *= (col@LUMA > g['dark']*np.median((col@LUMA)[good > 0]))          # the bottom of a fold or an armpit: no colour of the cloth
        if 'pale' in g: good *= (col@LUMA < g['pale']*np.median((col@LUMA)[good > 0]))          # what is worn under it, showing at an edge
        for pt in mk.get('patch', {}).get(name, []): soft = np.r_[soft, s.patch(name, pt, q, nn, col, sn, clean)]
        if name != 'shoe' and not s.lenders:       # what nobody saw is taken from the same place on the other side
            Pr = layout(V2, N2, W2[:, :3], T2, uv, T2, size)[0][idx]
            for bx in g.get('other', []): good[s.inside(Pr, bx)] = 0
            j = np.where(good < .5)[0]; Pr = Pr[j]
            d1, f1, w1, _ = nearest(Pr*[-1, 1, 1], V2, T2); qm = (Vc[T2[f1]]*w1[..., None]).sum(1); nm = (Nc[T2[f1]]*w1[..., None]).sum(1)
            d2, f2, w2 = S.at(qm, clean); s2 = S.normal(f2, w2); b = (d1 < .03) & (d2 < g.get('sure', .009)) & ((s2*nm).sum(1) > .2) & (S.aside(qm, f2, w2, s2) < g.get('aside', .002))
            col[j[b]] = S.color(f2[b], w2[b]); sn[j[b]] = nn[j[b]]; good[j[b]] = 1; print(name, 'taken from the other side %.2f' % (b.sum()/len(good)))
        if 'waist' in g:        # right under the hem that hid the rest, the cloth lies in its shadow
            Q_ = layout(V2, N2, W2[:, :3], T2, uv, T2, size)[0][idx]; a_ = ((np.arctan2(Q_[:, 0], Q_[:, 2])/np.pi+1)*36).astype(int) % 72; k = np.flatnonzero(good > .5)[::11]; ends = np.array([np.quantile(Q_[k][a_[k] == b][:, 1], .97) if (a_[k] == b).sum() > 9 else np.nan for b in range(72)]); ends = np.where(np.isnan(ends), np.nanmedian(ends), ends)
            ends = np.min([np.roll(ends, j) for j in (-2, -1, 0, 1, 2)], 0); good[Q_[:, 1] > ends[a_]-g.get('shadow', .025)] = 0; s.blend = np.clip((ends[a_]-g.get('shadow', .025)-Q_[:, 1])/.03, 0, 1)
            for bx in g.get('calmed', []): good[s.inside(Q_, bx)] = 0
        if s.lenders:
            d_, f_, _ = S.at(q, np.ones(len(clean), bool)); good[~clean[f_] & (d_ < d-.0015)] = 0
            s.borrow(name, g, V2, N2, T2, uv, W2, tg, size, idx, q, nn, col, sn, good)
        if 'unclear' in g:      # boxes in the rest pose where every capture saw only a jumble
            Q_ = layout(V2, N2, W2[:, :3], T2, uv, T2, size)[0][idx]; good[s.within_any(Q_, g['unclear'])] = 0
        C = np.zeros((size, size, 3), np.float32); G = np.zeros((size, size), np.float32); C[idx] = col; G[idx] = good
        if os.environ.get('CLOTH_KEEP'): np.savez(os.environ['CLOTH_KEEP'], V2=V2, N2=N2, T2=T2, uv=uv, W2=W2, C=C.astype(np.uint8), G=G, size=size)
        if 'dots' in g:          # a print of small pale dots: any pale spot wider than this many texels is one of them pulled out of shape
            L_ = C@LUMA; wide = cv2.morphologyEx(((L_ > 1.6*np.median(L_[G > .5])) & m).astype(np.uint8), cv2.MORPH_OPEN, np.ones((g['dots'],)*2)); G = G*(1-cv2.dilate(wide, np.ones((2*g['dots']+1,)*2)))
        seen = G
        if s.lenders: C, G = s.striped(name, V2, N2, T2, uv, W2, C, G, size)
        if name != 'shoe' and not s.lenders and 'waist' not in g and g.get('carry', True): C, G = s.carry(name, V2, N2, T2, uv, W2, C, G, size)
        tone = np.percentile(col[good > 0], 62, axis=0); fr = cv2.GaussianBlur(cv2.dilate(G, np.ones((9, 9))), (0, 0), size/g.get('spread', 200))[..., None].clip(0, 1)
        a = np.where((G > 0) | ~m, 1, fr[..., 0])[..., None]; C = fill(C, G)*a+tone*(1-a); C = np.where(m[..., None], C, fill(C, m.astype(np.float32)))
        if 'waist' in g:         # and no line where the made cloth begins
            far_ = np.zeros((size, size), np.float32); far_[idx] = good*(s.blend > .98); a = np.zeros((size, size), np.float32); a[idx] = 1-s.blend; F0 = fill(C, far_); C = C*(1-a[..., None])+F0*a[..., None]
        rng = np.random.default_rng(1)
        if len(soft):
            on = np.zeros((size, size), np.float32); on[idx[0][soft], idx[1][soft]] = 1; F0 = fill(C, m*(1-on)); a = cv2.GaussianBlur(on, (0, 0), 2)[..., None]
            C = C*(1-a)+(F0+cv2.GaussianBlur(rng.normal(size=(size, size)).astype(np.float32), (0, 0), .8)[..., None]*5)*a
        print(name, 'colour seen %.2f' % good.mean())
        t = Tt[idx]; t /= np.linalg.norm(t, axis=1, keepdims=True)
        sign = np.sign(layout(Vc, Nc, np.repeat(tg[:, 3:], 3, 1), T2, uv, T2, size)[2][idx][:, 0]); b = np.cross(nn, t)*sign[:, None]
        r = np.zeros((size, size, 2), np.float32); r[idx] = np.stack([(sn*t).sum(1), (sn*b).sum(1)], 1).clip(-.7, .7)*good[:, None]*g.get('relief', 1.)
        if 'print' in g: C, r = s.plain(C, r, layout(V2, N2, W2[:, :3], T2, uv, T2, size)[0], m, g['print'], size, rng)
        if 'level' in g:         # cloth of one colour: shade and patches go, the weave and any pattern stay
            k = m.astype(np.float32); lp = cv2.GaussianBlur(C*k[..., None], (0, 0), size/100)/np.maximum(cv2.GaussianBlur(k, (0, 0), size/100), 1e-3)[..., None]; C = np.where(m[..., None], C-(lp-np.percentile(lp[m][::50], 60, axis=0))*g['level'], C)
        if name == 'shoe' and 'logo' in mk: C, r = s.logo(C, r, P_, m, size, rng)
        extra = {}
        if 'waist' in g:         # the made top of trousers, see tailor.py
            import tailor
            top = s.J[NAMES.index('Hips')][1]+g['waist']; R_ = layout(V2, N2, W2[:, :3], T2, uv, T2, size)[0]; k = np.abs(V2[:, 1]-top) < .03; mid = (V2[k].max(0)+V2[k].min(0))[[0, 2]]/2; C, r = tailor.trousers(C, r, R_, m, top, mid, rng); extra['waist'] = V2[:, 1]-top
        np.savez_compressed(s.R+name+'.npz', V=V2, F=T2, N=N2, uv=uv, W=W2, src=vm, **extra)
        Image.fromarray(C.clip(0, 255).astype(np.uint8)).save(s.R+name+'.jpg', quality=95, subsampling=0)
        relief = np.dstack([(r*127+128).clip(0, 255).round().astype(np.uint8), (seen > .5)*np.uint8(255)]); Image.fromarray(relief).save(s.R+name+'_relief.png')
        s.shown = V2, T2, N2, uv, C

    def patch(s, name, pt, q, nn, col, sn, clean):
        """Badges and maker's marks: the same cloth from a little further along, or its surroundings."""
        S = s.S; ce = np.array(pt['at']); e = np.linalg.norm((q-ce)/np.array(pt['half']), axis=1); inb = e < 1
        if 'from' not in pt: sn[inb] = nn[inb]; print(name, 'smoothed texels', int(inb.sum())); return np.where(inb)[0]
        _, f0, w0 = S.at(np.stack([ce, ce+pt['from']]), clean); p0 = (S.v[S.f[f0]]*w0[..., None]).sum(1)
        a, b = (x/np.linalg.norm(x) for x in (np.median(S.n[np.linalg.norm(S.v-x, axis=1) < .012], 0) for x in p0))
        v = np.cross(a, b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Ro = np.eye(3)+K+K@K/(1+a@b)
        d2, f2, w2 = S.at((q[inb]-p0[0])@Ro.T+p0[1], clean); al = np.clip((1-e[inb])/.2, 0, 1)[:, None]
        col[inb] = col[inb]*(1-al)+S.color(f2, w2)*al; sn[inb] = sn[inb]*(1-al)+S.normal(f2, w2)@Ro*al
        print(name, 'patched texels', int(inb.sum()), 'mm off %.1f' % (1000*np.median(d2))); return np.zeros(0, int)

    def plain(s, C, r, P_, m, marks, size, rng):
        """White print on coloured cloth: inside the boxes (rest pose), whatever has less colour than `least` is dyed like its surroundings."""
        q = cv2.GaussianBlur(C, (0, 0), size/1300); colour = (q.max(2)-q.min(2))/(q.max(2)+1); on = np.zeros((size, size), bool)
        for bx in marks['boxes']: on |= ((P_ > bx[:3]) & (P_ < bx[3:])).all(2)
        on = cv2.morphologyEx((on & m & (colour < marks['least'])).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))); on = cv2.dilate(cv2.morphologyEx(on, cv2.MORPH_CLOSE, np.ones((size//140,)*2)), np.ones((size//200,)*2)).astype(np.float32)
        F0 = fill(C, (m*(1-on)).astype(np.float32)); a = cv2.GaussianBlur(on, (0, 0), 3)[..., None]; print('dyed over a print %.3f' % (on.sum()/m.sum()))
        return C*(1-a)+(F0+cv2.GaussianBlur(rng.normal(size=(size, size)).astype(np.float32), (0, 0), .8)[..., None]*4)*a, r*(1-a)

    def logo(s, C, r, P_, m, size, rng):
        """Maker's marks: anything pale on the dark upper goes, and the badge on the heel."""
        lg = s.mk['logo']; lum = cv2.GaussianBlur(C, (0, 0), 1.5)@LUMA; z, y = P_[..., 2], P_[..., 1]; on = np.zeros((size, size), bool)
        for a in lg['boxes']: on |= (z > a[0]) & (z < a[1]) & (y > a[2]) & (y < a[3])
        on = cv2.dilate((on & (lum > lg['pale']) & m).astype(np.uint8), np.ones((size//100,)*2))
        on = cv2.dilate(cv2.morphologyEx(on, cv2.MORPH_CLOSE, np.ones((size//60,)*2)), np.ones((5, 5))).astype(np.float32)
        keep = m*(1-on)*(lum < lg['pale']*.9); F0 = fill(C, keep.astype(np.float32)); gr = rng.normal(size=(size, size, 1)).astype(np.float32)*5
        a = cv2.GaussianBlur(on, (0, 0), 2)[..., None]; C = C*(1-a)+(F0+gr)*a; r = r*(1-a); hb = lg.get('heel')
        if hb:
            hm = ((z > hb[0]) & (z < hb[1]) & (y > hb[2]) & (y < hb[3]) & m).astype(np.float32); a = cv2.GaussianBlur(hm, (0, 0), 4)[..., None]
            C = C*(1-a)+(np.percentile(C[hm > 0], 80, axis=0)+cv2.GaussianBlur(gr, (0, 0), 1)[..., None]*2)*a; r = r*(1-a)
        return C, r


if __name__ == '__main__':
    KEY = sys.argv[1]; G = Garment(KEY); ims = []; body = gl.mesh(G.X, G.F, c=np.tile([.95, .5, .4], (len(G.X), 1)))
    for name in sys.argv[2:] or list(G.mk['garments']):
        G.make(name); V, T, n, uv, C = G.shown; at, half = (V.max(0)+V.min(0))/2, np.ptp(V[:, 1])*.56
        a, b = gl.mesh(V, T, n), gl.mesh(V, T, n, t=uv, tx=gl.tex(Image.fromarray(C.clip(0, 255).astype(np.uint8))), lit=0.)
        w = int(700*max(np.ptp(V[:, 0]), np.ptp(V[:, 2]))/np.ptp(V[:, 1]))+20
        gl.sheet([gl.draw(m, y, at, half, (w, 700)) for m, y in (([a, body], 0), ([b], 0), ([a, body], 3.14), ([b], 3.14), ([a, body], 1.57))], f'{KEY}-{name}.png', 3)
