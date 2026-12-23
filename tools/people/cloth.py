"""Garments as clean single surfaces, built from the scan in the shared rest pose.

People were captured with their arms down, so sleeves lie against the chest
and the scan fuses them. The captured cloth is carried to the rest pose first,
where arms stand clear, torn where the scan had bridged two layers, filled in
from the body where nothing was seen, and only then made into a surface.

python cloth.py KEY [garment ...]     writes KEY/NAME.npz (shape, bones), NAME.jpg (colour)
                                  and NAME_relief.png (slope along u and v, seen or not)
"""
import sys
from bake import *
import pymeshlab as ml, xatlas, igl, scipy.sparse as sp, scipy.sparse.linalg as sl, fast_simplification as fs
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from rig import pose, unpose, turn, adjacency, NAMES
from fit import transfer, clear, nearest
LUMA = np.array([.3, .59, .11], np.float32)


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


def rims(T):
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    u, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); return u[c == 1]


def hem(V, T, k=60):
    """Even out torn edges: slide each open edge along itself."""
    e, n = rims(T), len(V)
    M = sp.coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    d = np.asarray(M.sum(1)).ravel(); b = d > 0; start = V.copy(); V = V.copy()
    for i in range(k): a = (M@V)[b]/d[b][:, None]; V[b] += (.5 if i % 2 == 0 else -.505)*(a-V[b])
    A = adjacency(T, n); D = np.asarray(A.sum(1)).ravel()[:, None]+1e-9; m = V-start
    for _ in range(12): m = np.where(b[:, None], m, (A@m)/D*.92)
    return start+m


def smooth(V, T, k):
    A = adjacency(T, len(V)); D = np.asarray(A.sum(1)).ravel()[:, None]+1e-9
    for _ in range(k): V = .5*V+.5*(A@V)/D
    return V


def simple(V, T, n, ragged):
    V, T = largest(hem(V, T) if ragged else V, T)
    v, t = fs.simplify(smooth(V, T, 2).astype(np.float32), T.astype(np.int32), target_count=n, agg=4)
    ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(v.astype(float), t))
    ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(); ms.meshing_close_holes(maxholesize=60)
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=n, preserveboundary=True, boundaryweight=1., qualitythr=.4)
    a = ms.current_mesh(); return largest(a.vertex_matrix(), a.face_matrix())


class Garment:
    def __init__(s, key):
        s.key, s.mk, s.R = key, settings(key), ROOT+key+'/'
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
        got = ~np.isnan(h); A = adjacency(s.F, len(X)); k = got.astype(float); val = np.where(got, h, 0)
        med = np.array(A@val)/np.maximum(A@k, 1); val = np.where(got & (A@k > 2), np.median([val, med, val], 0), val)
        L = sp.diags(np.asarray(A.sum(1)).ravel())-A; Q = (L@sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@L)
        out = sl.splu((sp.diags(k*.3+1e-5)+Q*2+L*.02).tocsc()).solve(val*(k*.3)+1e-5*g['gap'])
        return out.clip(.002, g.get('loose', .07)), sel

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
        g, S, mk = s.mk['garments'][name], s.S, s.mk; lab = g['label']; parts = g['parts']
        k = (S.lab == lab) & (S.v[:, 1] >= mk.get('floor', .004))
        if name == 'shoe': k &= S.v[:, 0]*mk['shoe_side'] > mk['shoe_split']
        P, n = S.v[k], S.n[k]; back = np.full(len(S.v), -1); back[k] = np.arange(k.sum()); T = back[S.f]; T = T[(T >= 0).all(1)]
        Q, m, ok, _ = s.unfold(P, n, T, parts); print(name, 'points %d, bridges torn %d' % (len(P), (~ok).sum())); s.torn = Q[~ok]; Q, m = Q[ok], m[ok]
        for bx in g.get('other', []):          # a side that a hand rubbed against: take the other side
            keep = ~s.inside(Q, bx); j = s.inside(Q*[-1, 1, 1], bx); Q, m = np.vstack([Q[keep], Q[j]*[-1, 1, 1]]), np.vstack([m[keep], m[j]*[-1, 1, 1]])
        real = Q.copy(); edges = [s.edge(c, real) for c in s.both(g.get('open', []))]
        if g.get('gap'):
            h, sel = s.height(g, Q, m)      # flaps beside a tear stand off from the cloth around them
            if (~ok).any() and 'arm' in parts:
                d, i, w, c = nearest(Q, s.X, s.F); up = ((Q-c)*(s.N[s.F[i]]*w[..., None]).sum(1)).sum(1); e = np.abs(up-(h[s.F[i]]*w).sum(1))
                j = (cKDTree(s.torn).query(Q, workers=-1)[0] < g.get('frayed', .03)) & (e > .008); Q, m = Q[~j], m[~j]; print(name, 'frayed points dropped', int(j.sum())); h, sel = s.height(g, Q, m)
            q, qn = s.hidden(name, g, Q, h, sel); print(name, 'guessed points', len(q))
            if len(q) > 8:        # split the coarse body faces they sit on
                ii = cKDTree(q).query(q, k=7)[1]; q, qn = np.vstack([q]+[(q+q[ii[:, j]])/2 for j in range(1, ii.shape[1])]), np.vstack([qn]*ii.shape[1])
                Q, m = np.vstack([Q, q]), np.vstack([m, qn])
        V, T = poisson(Q, m, g['depth'], None if edges else g.get('near', .012))
        for f in edges: V, T = largest(*cut(V, T, f(V)))
        # what is left must lie near something captured, or over a part of the body the garment covers
        if edges:
            far = cKDTree(real).query(V, workers=-1)[0]; seen = cKDTree(s.S.v[s.S.lab == 0]).query(s.Xc, workers=-1)[0]
            ok = (far < .006) | ((s.within(g) & (seen > g.get('skin', .015)))[cKDTree(s.X).query(V, workers=-1)[1]] & (far < .2))
            T = T[ok[T].all(1)]; V, T = largest(V, T)
        D, DT = V, T; V, T = simple(V, T, g['tris'], not edges); print(name, 'dense', len(DT), 'final', len(T))
        s.finish(name, g, V, T, D, DT)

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
        dn = normals(D, DT)[DT[fi]].mean(1); n0 = np.where(((dn*n0).sum(1) > .3)[:, None], dn, n0); n0 /= np.linalg.norm(n0, axis=1, keepdims=True)
        N2 = n0[vm]; Vc, A = pose(V2, W2, s.M); Nc = turn(N2, A)
        tg = tangents(Vc, Nc, T2, uv, T2); P_, Nn, Tt, m = layout(Vc, Nc, tg[:, :3], T2, uv, T2, size); idx = np.where(m); q = P_[idx]
        ok = S.lab == g['label']; Ad = adjacency(S.f, len(S.v)).astype(np.float32); bad = (S.lab == 1).astype(np.float32)
        for i in range(10): bad = ((Ad@bad > 0) | ((S.lab == 0) & (i > 7))).astype(np.float32)
        ok &= bad == 0; clean = ok[S.f].all(1)
        d, fi, w = S.at(q, clean); col = S.color(fi, w); sn = S.normal(fi, w); nn = Nn[idx]/np.linalg.norm(Nn[idx], axis=1, keepdims=True)
        good = ((d < g.get('sure', .009)) & ((sn*nn).sum(1) > .2)).astype(np.float32); soft = np.zeros(0, int)
        for pt in mk.get('patch', {}).get(name, []): soft = np.r_[soft, s.patch(name, pt, q, nn, col, sn, clean)]
        if name != 'shoe':       # what nobody saw is taken from the same place on the other side
            Pr = layout(V2, N2, W2[:, :3], T2, uv, T2, size)[0][idx]
            for bx in g.get('other', []): good[s.inside(Pr, bx)] = 0
            j = np.where(good < .5)[0]; Pr = Pr[j]
            d1, f1, w1, _ = nearest(Pr*[-1, 1, 1], V2, T2); qm = (Vc[T2[f1]]*w1[..., None]).sum(1); nm = (Nc[T2[f1]]*w1[..., None]).sum(1)
            d2, f2, w2 = S.at(qm, clean); s2 = S.normal(f2, w2); b = (d1 < .03) & (d2 < g.get('sure', .009)) & ((s2*nm).sum(1) > .2)
            col[j[b]] = S.color(f2[b], w2[b]); sn[j[b]] = nn[j[b]]; good[j[b]] = 1; print(name, 'taken from the other side %.2f' % (b.sum()/len(good)))
        C = np.zeros((size, size, 3), np.float32); G = np.zeros((size, size), np.float32); C[idx] = col; G[idx] = good
        tone = np.percentile(col[good > 0], 62, axis=0); fr = cv2.GaussianBlur(cv2.dilate(G, np.ones((9, 9))), (0, 0), size/200)[..., None].clip(0, 1)
        a = np.where((G > 0) | ~m, 1, fr[..., 0])[..., None]; C = fill(C, G)*a+tone*(1-a); C = np.where(m[..., None], C, fill(C, m.astype(np.float32)))
        rng = np.random.default_rng(1)
        if len(soft):
            on = np.zeros((size, size), np.float32); on[idx[0][soft], idx[1][soft]] = 1; F0 = fill(C, m*(1-on)); a = cv2.GaussianBlur(on, (0, 0), 2)[..., None]
            C = C*(1-a)+(F0+cv2.GaussianBlur(rng.normal(size=(size, size)).astype(np.float32), (0, 0), .8)[..., None]*5)*a
        print(name, 'colour seen %.2f' % good.mean())
        t = Tt[idx]; t /= np.linalg.norm(t, axis=1, keepdims=True)
        sign = np.sign(layout(Vc, Nc, np.repeat(tg[:, 3:], 3, 1), T2, uv, T2, size)[2][idx][:, 0]); b = np.cross(nn, t)*sign[:, None]
        r = np.zeros((size, size, 2), np.float32); r[idx] = np.stack([(sn*t).sum(1), (sn*b).sum(1)], 1).clip(-.7, .7)*good[:, None]
        if name == 'shoe' and 'logo' in mk: C, r = s.logo(C, r, P_, m, size, rng)
        np.savez_compressed(s.R+name+'.npz', V=V2, F=T2, N=N2, uv=uv, W=W2, src=vm)
        Image.fromarray(C.clip(0, 255).astype(np.uint8)).save(s.R+name+'.jpg', quality=95, subsampling=0)
        relief = np.dstack([(r*127+128).clip(0, 255).round().astype(np.uint8), (G > .5)*np.uint8(255)]); Image.fromarray(relief).save(s.R+name+'_relief.png')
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
