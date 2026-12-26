"""Sews the panels of patterns.py round a body and lets them hang: python drape.py NAME [BODY ...]

Cloth as points and springs, solved by position (XPBD, Macklin and others 2016), written
for Warp (NVIDIA, Apache 2.0) so that it runs on any processor. First the panels are
drawn together at their seams with no weight on them, then the seams are closed for
good and the garment hangs, rubs on the skin and comes to rest. It does not know its
own folds: cloth may pass through cloth. Centimetres and seconds.

Reads $ATUM_HUMANS/patterns/NAME.npz, writes $ATUM_HUMANS/patterns/hung/NAME.BODY.npz.
"""
import sys, time
from scan import *
from rig import NAMES, PARENT
import warp as wp
wp.config.quiet = True; wp.init()
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components


TORN = .45          # cloth that hangs well has one edge in a hundred that is longer than it was cut by 14 to 28 hundredths, over a seam or a hip; at 86 the back of a pair of trousers was gone


def torn(longer, what):
    """Stops when cloth is pulled out of its shape. `longer`: how much longer each edge hangs than it was cut, as a share."""
    q = float(np.quantile(longer, .99))
    if not q < TORN: raise SystemExit('%s is torn: one edge in a hundred is %.0f %% longer than it was cut' % (what, 100*q))
    return q


@wp.kernel
def solve(x: wp.array(dtype=wp.vec3), was: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), w: wp.array(dtype=float),
          e: wp.array(dtype=wp.vec2i), rest: wp.array(dtype=float), soft: wp.array(dtype=float), push: wp.array(dtype=float), held: wp.array(dtype=wp.vec4), body: wp.uint64,
          dt: float, down: float, drag: float, gap: float, rub: float, rounds: int, pull: float, seam: int, thin: int):
    """One step. A single thread runs it, so each spring sees what the one before it did."""
    n = x.shape[0]
    for i in range(n):
        was[i] = x[i]; vel = v[i]*drag; speed = wp.length(vel)
        if speed > 250.0: vel = vel*(250.0/speed)
        if w[i] > 0.0: x[i] = x[i]+dt*(vel+dt*wp.vec3(0.0, -down, 0.0))
    m = e.shape[0]
    for r in range(rounds):
        for k0 in range(m):
            k = k0
            if r % 2 == 1: k = m-1-k0
            a = e[k][0]; b = e[k][1]; d = x[a]-x[b]; l = wp.length(d); s = w[a]+w[b]
            if l < 1.0e-6 or s <= 0.0: continue
            c = l-rest[k]
            if k >= seam: c = wp.min(c, pull*dt/float(rounds))          # a seam closes no faster than this
            part = c/(s+soft[k]/(dt*dt))
            if c < 0.0: part = part*push[k]            # cloth buckles sooner than it is squeezed
            x[a] = x[a]-d*(w[a]*part/l); x[b] = x[b]+d*(w[b]*part/l)
        for i in range(n):
            h = held[i]
            if h[3] > 0.0: x[i] = x[i]+wp.vec3(0.0, (h[1]-x[i][1])*h[3], 0.0)
        if r % 4 == 3 or r == rounds-1:
            for i in range(n):
                if thin > 0: q = wp.mesh_query_point_sign_winding_number(body, x[i], 12.0)          # a body drawn in on its bones is so folded that only this knows its inside. Slow
                else: q = wp.mesh_query_point_sign_normal(body, x[i], 12.0)
                if q.result:
                    p = wp.mesh_eval_position(body, q.face, q.u, q.v); nn = wp.mesh_eval_face_normal(body, q.face); d = x[i]-p; far = wp.length(d)*q.sign
                    if far < gap:
                        out = nn
                        if wp.length(d) > 1.0e-4: out = wp.normalize(d)*q.sign
                        deep = gap-far; x[i] = x[i]+out*deep; move = x[i]-was[i]; side = move-out*wp.dot(move, out); l = wp.length(side)
                        if l > 1.0e-7: x[i] = x[i]-side*wp.min(1.0, rub*wp.max(deep, 0.02)/l)
    for i in range(n):
        v[i] = (x[i]-was[i])/dt


@wp.kernel
def rays(m: wp.uint64, p: wp.vec3, way: wp.array(dtype=wp.vec3), hit: wp.array(dtype=int)):
    """How often a ray meets the cloth: an odd number of times from inside a sleeve."""
    i = wp.tid(); o = p; n = int(0)
    for k in range(9):
        q = wp.mesh_query_ray(m, o, way[i], 40.0)
        if not q.result: break
        n = n+1; o = o+way[i]*(q.t+0.02)
    hit[i] = n


def springs(T, flat, how):
    """Along every edge of the cloth, and across every pair of triangles, where it bends."""
    e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); far = np.r_[T[:, 2], T[:, 0], T[:, 1]]; o = np.lexsort(e.T[::-1]); e, far = e[o], far[o]; same = (e[1:] == e[:-1]).all(1); u = np.r_[True, ~same]; edges = e[u]; bend = np.c_[far[:-1][same], far[1:][same]]
    length = lambda p: np.linalg.norm(flat[p[:, 0]]-flat[p[:, 1]], axis=1); return edges, length(edges), bend, length(bend)


def collars(d, how, who, x, group, X, F, J):
    """A collar is stiff, so it is not left to hang: the band stands on the seam at the neck and follows it, a little inwards, and a shirt's leaf folds over it and lies on the shoulders. Centimetres."""
    from fit import nearest
    flat, names, of, where = d[f'flat/{who}'], d['names'], d['panel_of'], x[group].copy(); up = J[NAMES.index('Head')]-J[NAMES.index('Neck')]; up /= np.linalg.norm(up); mid = J[NAMES.index('Neck')]; tops, N = {}, normals(X, F)
    def off(P, gap, rounds=1):
        _, i, w, c = nearest(P, X, F); n = (N[F[i]]*w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True); return P+n*np.maximum(gap-((P-c)*n).sum(1), 0)[:, None]
    sewn = {}; [sewn.setdefault(int(a), set()).add(int(b)) for q in d['seams'] for a, b in (q, q[::-1])]
    for i, name in enumerate(names):
        if '_collar_' not in name: continue
        k = np.where(of == i)[0]; torso = [j for j, m in enumerate(names) if 'torso' in m]; low = np.array([p for p in k if any(of[q] in torso for q in sewn.get(int(p), ()))]); f = flat[low]; o = np.argsort(f[:, 0]); low, f = low[o], f[o]; dist = np.array([np.min(np.hypot(*(f-flat[p]).T)) for p in k]); near = np.array([np.argmin(np.hypot(*(f-flat[p]).T)) for p in k]); high = how['stand']*dist/dist.max()
        base = where[low][near]; out = base-mid; out -= np.outer(out@up, up); out /= np.linalg.norm(out, axis=1, keepdims=True); P = base+np.outer(high, up)*np.sqrt(1-how['lean']**2)-out*(high*how['lean'])[:, None]; where[k] = np.where((high > .25)[:, None], off(P, .45), base)          # at its seam it stays sewn on
        e = k[dist > dist.max()-.02]; tops[name] = where[e[np.argsort(np.arctan2(*(where[e]-mid)[:, [0, 2]].T))]]
    return where, tops, up, mid, off


def leaf(d, how, who, where, tops, up, mid, off, V, S):
    """The fold-over part: from the middle of the back to the point in front, laid outside the band and on whatever is under it."""
    from fit import nearest
    flat, names, of = d[f'flat/{who}'], list(d['names']), d['panel_of']; ring = np.vstack([v for n, v in tops.items() if n.startswith('right')]); side = -1.
    a = np.arctan2((ring-mid)[:, 0]*side, (ring-mid)[:, 2]); ring = ring[np.argsort(-a)]; ring = ring[np.r_[True, np.linalg.norm(np.diff(ring, axis=0), axis=1) > .05]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]; s /= s[-1]
    for n, m in (('fall_r', 1.), ('fall_l', -1.)):
        k = np.where(of == names.index(n))[0]; nv = 7; f = flat[k].reshape(-1, nv, 2); u = np.linspace(0, 1, len(f)); top = np.stack([np.interp(u, s, ring[:, i]) for i in range(3)], 1); out = top-mid; out -= np.outer(out@up, up); out /= np.linalg.norm(out, axis=1, keepdims=True); long = -f[..., 1]; v = np.linspace(0, 1, nv); P = np.zeros((len(f), nv, 3))
        for j in range(nv):          # over the edge in a small bend, then down and away from the neck
            l = long[:, j]; r = .35; bend = np.minimum(l/r, 2.55); P[:, j] = top+up*(np.sin(np.minimum(bend, np.pi))*r)[:, None]+out*((1-np.cos(np.minimum(bend, np.pi)))*r)[:, None]+(-up*np.sqrt(1-how.get('fan', .50)**2)+out*how.get('fan', .50))*np.maximum(l-2.55*r, 0)[:, None]; P[:, j] += np.array([side*0, 0, 0])+np.c_[side*np.maximum(u-.8, 0)/.2*v[j]*1.2, 0*u, 0*u]
        q = P.reshape(-1, 3); Nv = normals(V, S)
        for _ in range(3):
            q = off(q, .5); _, i, w, c = nearest(q, V, S); nn = (Nv[S[i]]*w[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True)+1e-9; h = ((q-c)*nn).sum(1); t = np.tile(v, len(f)); q = q+nn*(np.maximum(.55-h, 0)*(np.abs(h) < 4)*(t > .3))[:, None]
        where[k] = q*[m, 1, 1]
    return where


def along(limbs, mid):
    """Up the limb that is nearest to a place, as a direction, or None."""
    lines = [np.vstack([a+(b-a)*np.linspace(0, 1, 60)[:, None] for a, b in zip(l[:-1], l[1:])]) for l in limbs]
    if not lines: return None
    l = min(lines, key=lambda l: np.linalg.norm(l-mid, axis=1).min()); i = np.linalg.norm(l-mid, axis=1).argmin(); far = np.linalg.norm(l-l[i], axis=1); up = np.where((np.arange(len(l)) < i) & (far > 7))[0]; down = np.where((np.arange(len(l)) > i) & (far > 2))[0]; w = l[up[-1] if len(up) else 0]-l[down[0] if len(down) else -1]; return w/np.linalg.norm(w)


def turned_up(d, how, who, where, V, S, limbs=()):
    """The end of a sleeve or a leg turned up on the outside: from the hem back along the cloth, `thick` off it, stiffer than the folds underneath, and a little wider at its upper edge.
    It goes evenly round the limb (`limbs`: lines of joints from the trunk outwards) and not along the hem, which may be caught on an elbow and crumpled: what the hem says is only how high it hangs, how it leans and which way round it runs."""
    names, of, nv = [str(n) for n in d['names']], d['panel_of'], how.get('rows', 6)+1
    for q in ('turn_r', 'turn_l'):
        k = np.where(of == names.index(q))[0]; hem = where[d['ring/'+q]]; mid = hem[:-1].mean(0); near = V[np.linalg.norm(V-mid, axis=1) < 16]; axis = near.mean(0)-mid
        axis = axis if not limbs else along(limbs, mid)
        axis = axis/np.linalg.norm(axis); u = np.cross(axis, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(axis, u); n = len(hem); p = hem-mid; arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(d[f'flat/{who}'][d['ring/'+q]] if f'flat/{who}' in d else hem, axis=0), axis=1).clip(0, 4))]; arc /= arc[-1]; seen = np.unwrap(np.arctan2(p@v, p@u)); sg = 1. if seen[-1] > seen[0] else -1.; first = np.angle(np.exp(1j*(seen-sg*2*np.pi*arc)).mean()); t = first+sg*2*np.pi*arc; out = np.outer(np.cos(t), u)+np.outer(np.sin(t), v)
        A = np.c_[np.ones(n), np.cos(seen), np.sin(seen)]; level = np.c_[np.ones(n), np.cos(t), np.sin(t)]@np.linalg.lstsq(A, p@axis, rcond=None)[0]; low = np.quantile(p@axis-A@np.linalg.lstsq(A, p@axis, rcond=None)[0], .04); level = level.mean()+low+(level-level.mean())*min(1, how['wide']*.35/max(np.abs(level-level.mean()).max(), 1e-6)); P = np.zeros((n, nv, 3)); up = np.linspace(0, 1, nv)*how['wide']
        above = None
        for j in range(nv)[::-1]:          # the cloth under each height: how far out it is at every angle. At and below the hem, as far as above it
            c = mid+axis*(up[j]+level.mean()); band = V[(np.abs((V-c)@axis) < 1.4) & (np.linalg.norm(V-c, axis=1) < 14)]; c = c if len(band) < 8 else c+((band.max(0)+band.min(0))/2-c)-axis*(((band.max(0)+band.min(0))/2-c)@axis); r = band-c; r -= np.outer(r@axis, axis); l_ = np.linalg.norm(r, axis=1); near_ = (r/np.maximum(l_, 1e-6)[:, None])@out.T > .94 if len(band) else np.zeros((0, n), bool); far = np.where(near_.any(0), np.where(near_, l_[:, None], 0).max(0) if len(band) else 0, np.linalg.norm(p, axis=1).mean() if above is None else above); far = above if above is not None and up[j]+level.mean() < 1. else far; above = far;          # the hem itself may be crumpled and says nothing
            far = np.maximum(.4*far+.6*nd_wrap(far[:, None], 3.)[:, 0], far-.15)
            thick = how.get('thick', .35)*min(1., .35+j*.9); P[:, j] = c+out*(far+thick+how.get('flare', .25)*(j/(nv-1))**2)[:, None]+axis*(level-level.mean())[:, None]
        P[:, 0] = P[:, 1]*.55+P[:, 0]*.45-axis*up[1]*.62; P[-1] = P[0]; where[k] = P.reshape(-1, 3)
    return where


def nd_wrap(a, s):
    """Evened out along a closed line whose last point is its first."""
    from scipy.ndimage import gaussian_filter1d
    b = gaussian_filter1d(a[:-1], s, axis=0, mode='wrap'); return np.vstack([b, b[:1]])


def over_seams(T, S, flat):
    """The springs against bending between two triangles that only meet at a seam: how far their tips would be apart if the cloth lay flat."""
    e = np.vstack([np.c_[S[:, k], S[:, (k+1) % 3], np.arange(len(S)), np.full(len(S), k)] for k in range(3)]); key = np.sort(e[:, :2], 1); o = np.lexsort(key.T[::-1]); key, e = key[o], e[o]; j = np.where((key[1:] == key[:-1]).all(1))[0]; out, far = [], []
    for a, b in zip(e[j], e[j+1]):
        if len(set(T[a[2]]) & set(T[b[2]])) > 1: continue
        tip = []
        for q, first in ((a, a[0]), (b, a[0])):
            i, k = q[2], q[3]; p = flat[T[i]]; u, v, w = p[k], p[(k+1) % 3], p[(k+2) % 3]
            if S[i][k] != first: u, v = v, u
            g = v-u; long = np.linalg.norm(g)+1e-9; tip.append((S[i][(k+2) % 3], (w-u)@g/long**2, abs(g[0]*(w-u)[1]-g[1]*(w-u)[0])/long, long))
        (m, s1, h1, l1), (n, s2, h2, l2) = tip
        if m != n: out.append((m, n)); far.append(np.hypot((s1-s2)*(l1+l2)/2, h1+h2))
    return np.array(out, int).reshape(-1, 2), np.array(far)


def thin(X, B, J):
    """For every point of the skin a place on the bones it follows: the body drawn in on itself. A garment is sewn round that, and then the body fills it."""
    out = np.zeros_like(X); child = {}
    for i, p in enumerate(PARENT):
        if p >= 0: child.setdefault(p, []).append(i)
    for i in range(len(NAMES)):
        w = B[:, i]; k = w > 1e-4
        if not k.any(): continue
        c = [j for j in child.get(i, []) if 'Twist' not in NAMES[j]]; a = J[i]
        end = next((J[NAMES.index(n)] for n in {'Hips': ['Spine'], 'UpperChest': ['Neck']}.get(NAMES[i], []) if n in NAMES), J[c[0]] if c else a+.6*(a-J[PARENT[i]] if PARENT[i] >= 0 else 0*a)); d = end-a; t = np.clip((X[k]-a)@d/max(d@d, 1e-9), 0, 1); out[k] += w[k, None]*(a+t[:, None]*d)
    return out/B.sum(1, keepdims=True)


def astray(x, T, J, names, how):
    """Limbs that the cloth does not go all the way round: from a place on the bone it must be met in every direction."""
    at = lambda n: J[NAMES.index(n)]; has = lambda *w: any(q in n for n in names for q in w); long = has('cuff'); look = []
    for S in ('Left', 'Right'):
        if has('sleeve'): look += [(S+' upper arm', S+'UpperArm', S+'LowerArm', k) for k in ((.2, .38, .55, .75) if long else (.2, .38))]+([(S+(' wrist' if k > .9 else ' forearm'), S+'LowerArm', S+'Hand', k) for k in (.3, .6, .93)] if long else [])
        if has('pant'): look += [(S+' thigh', S+'UpperLeg', S+'LowerLeg', k) for k in (.45, .8)]+[(S+' shin', S+'LowerLeg', S+'Foot', k) for k in (.3, .7)]
    if has('torso'): look += [('trunk', 'Hips', 'Spine', .2), ('trunk', 'Spine', 'Chest', .5), ('trunk', 'Chest', 'UpperChest', .5)]          # a back that hangs before the spine is pushed up by the growing body
    m = wp.Mesh(points=wp.array(x.astype(np.float32), dtype=wp.vec3), indices=wp.array(T.ravel().astype(np.int32), dtype=int)); out = []
    def ends(p):          # how high the hem is where it is highest, round the trunk. Points that were sewn into others lie about on the floor and are no hem
        q = x[np.unique(T)]; q = q[np.abs(q[:, 0]) < 20]; t = np.arctan2(q[:, 0]-p[0], q[:, 2]-p[2]); low = [q[k, 1].min() for k in (np.abs(np.angle(np.exp(1j*(t-c)))) < .4 for c in np.linspace(-np.pi, np.pi, 8, endpoint=False)) if k.any()]; return max(low)
    for what, a, b, k in look:
        if what == 'trunk' and a == 'Hips' and ends(at(a)*(1-k)+at(b)*k) > (at(a)*(1-k)+at(b)*k)[1]-4: continue          # a short top does not come down this far
        w = at(b)-at(a); w /= np.linalg.norm(w); u = np.cross(w, [0, .3, 1.]); u /= np.linalg.norm(u); v = np.cross(w, u); p = at(a)*(1-k)+at(b)*k; way = np.stack([np.cos(t)*u+np.sin(t)*v for t in np.linspace(0, 2*np.pi, 16, endpoint=False)]).astype(np.float32); hit = wp.zeros(16, dtype=int)
        wp.launch(rays, dim=16, inputs=[m.id, wp.vec3(*p.astype(float)), wp.array(way, dtype=wp.vec3), hit]); odd = (hit.numpy() % 2 == 1).mean()
        if odd < (.7 if 'forearm' in what or 'wrist' in what else .85): out.append(what+' at %.0f cm (%.0f %%)' % (p[1], 100*odd))
    return sorted(set(out))


def smooth(V, T):
    """Normals that do not see the seams: points in one place count as one."""
    first, back = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True)[1:]; back = back.ravel(); return normals(V[first], back[T])[back]


def along_arms(x, of, names, J, rise=3.5):
    """Sleeves turned about the shoulder until their middle lies on the arm, wrist to cuff. The whole top starts a little higher than it will hang, less so towards the hand, so that the arm lies below its upper edge."""
    x = x.copy(); x[:, 1] += rise; at = lambda n: J[NAMES.index(n), :2]
    for side in ('Left', 'Right'):
        a, b = at(side+'UpperArm'), at(side+'Hand'); k = np.isin(of, [i for i, n in enumerate(names) if ('sleeve' in n or 'cuff' in n)]) & (x[:, 0]*np.sign(b[0]) > 0)
        if not k.any(): continue
        p = x[k, :2]-[0, rise]-a; s = np.linalg.norm(p, axis=1); far = p[s > s.max()-(s.max()-s.min())*.12]; c = (far.max(0)+far.min(0))/2; w = b-a; t = np.arctan2(w[1], w[0])-np.arctan2(c[1], c[0]); q = p@np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        out = np.clip(q@w/(w@w), 0, 1); x[k, :2] = a+q+np.outer(rise*(1-out), [0, 1])
    return x


def cleared(V, T, X, F, gap=.0025, rounds=12):
    """Cloth keeps its points off the body, but a sharp shoulder may still come through between three of them. Those three are moved out until it lies `gap` under the cloth."""
    from fit import nearest; from scipy.spatial import cKDTree
    first, back = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True)[1:]; V, T = V[first], T; back = back.ravel(); T = back[T]; NX = normals(X, F); most = 0.
    for _ in range(rounds):
        N = normals(V, T); d, _j = cKDTree(V).query(X, distance_upper_bound=.02); k = np.where(np.isfinite(d))[0]; _, i, w, c = nearest(X[k], V, T); n = (N[T[i]]*w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; h = ((X[k]-c)*n).sum(1)+gap
        ok = (h > 1e-5) & (np.abs(X[k]-c-n*((X[k]-c)*n).sum(1)[:, None]).max(1) < .004) & ((NX[k]*n).sum(1) > .4) & (h < .02)
        if not ok.any(): break
        most = max(most, float(h[ok].max())); move = np.zeros(len(V)); np.maximum.at(move, T[i[ok]].ravel(), np.repeat(h[ok], 3)); V = V+N*move[:, None]
    return V[back], most


def hang(name, who, how, say=True):
    d = dict(np.load(ROOT+f'patterns/{name}.npz', allow_pickle=True)); T, flat, x0 = d['T'].astype(int), d[f'flat/{who}'], d[f'room/{who}'].copy(); r = np.load(ROOT+who+'/rest.npz', allow_pickle=True); X, F, J = r['X']*100, r['F'].astype(np.int32), r['J']*100; z = J[NAMES.index('Neck'), 2]; X = X-[0, 0, z]; n = len(flat); t0 = time.time()
    loose = np.isin(d['panel_of'], [i for i, q in enumerate(d['names']) if q.startswith(('fall', 'turn'))]); all_, T = T, T[~loose[T].any(1)]
    # turned the right way round: outwards on the front panels, which stand before the body
    side = x0[T].mean(1); nrm = np.cross(x0[T[:, 1]]-x0[T[:, 0]], x0[T[:, 2]]-x0[T[:, 0]]); T = np.where(((nrm[:, 2]*side[:, 2]) < 0)[:, None], T[:, ::-1], T)
    inner = thin(X, r['B'].astype(float), J-[0, 0, z])
    for side in ('Left', 'Right') if 'LeftMiddleProximal' in NAMES else ():          # fingers laid together, or no cuff goes over them
        a = J[NAMES.index(side+'Hand')]-[0, 0, z]; way = J[NAMES.index(side+'MiddleProximal')]-[0, 0, z]-a
        if way@way > 0: way /= np.linalg.norm(way); k = (r['part'] == 'hand') & (X[:, 0]*np.sign(a[0]) > 0); inner[k] = a+np.maximum((X[k]-a)@way, 0)[:, None]*way
    full = np.select([r['part'] == 'foot', r['part'] == 'hand', r['part'] == 'head'], [how.get('foot', .3), .3, .8], 1.)[:, None]; grown = lambda s: wp.array((inner+np.minimum(s*np.maximum(full, 1), full)*(X-inner)).astype(np.float32), dtype=wp.vec3); mesh = wp.Mesh(points=grown(.06), indices=wp.array(F.ravel(), dtype=int), support_winding_number=True); edges, le, bend, lb = springs(T, flat, how); seams = d['seams'][~d['open']] if 'open' in d else d['seams']; seams = seams[seams[:, 0] != seams[:, 1]]
    # (the dummy has slim hands and feet: hems would hang on real ones)
    # each panel close before or behind the bones that it will go round, instead of a foot away
    from scipy.spatial import cKDTree
    if any('sleeve' in str(q) for q in d['names']): x0 = along_arms(x0, d['panel_of'], [str(q) for q in d['names']], J)
    near = cKDTree(inner[:, :2]).query(x0[:, :2], k=30)[1]; around = cKDTree(inner[:, :2]).query_ball_point(x0[:, :2], 7.); front = np.sign([x0[d['panel_of'] == i, 2].mean() for i in range(len(d['names']))])[d['panel_of']]; middle = inner[near, 2].mean(1); beyond = np.array([(inner[k, 2].max() if f > 0 else inner[k, 2].min()) if len(k) else m for k, f, m in zip(around, front, middle)])          # beyond the bone that stands out furthest there, or the small of a back lies in front of its panel
    still, used = np.where(loose, 0., 1.), np.zeros(0)
    right = np.sign(np.median(x0[d['twins'][:, 1], 0]))
    def run(x, e, le, soft, push, steps, down, seam, held, dt=1/60, drag=.96, pull=200., gap=how.get('gap', .35), rub=how.get('rub', .6), rounds=how.get('rounds', 14), size=None, twins=None, thin=0.):
        a = lambda v, t=float: wp.array(np.asarray(v, np.int32 if t is wp.vec2i else np.float32), dtype=t); xs = a(x, wp.vec3); was, v = wp.zeros_like(xs), wp.zeros_like(xs); w = a(still if len(still) == len(x) else np.ones(len(x))); arrays = [a(e, wp.vec2i), a(le), a(soft), a(push), a(held, wp.vec4)]
        for k in range(steps):
            if twins is not None and k % 5 == 4:          # both halves alike and each on its own side, or the first point that slips decides for a side and the seam in front buckles
                q_ = xs.numpy(); w_ = v.numpy(); l_, r_ = twins.T; m_ = (q_[l_]*[-1, 1, 1]+q_[r_])/2; m_[:, 0] = right*np.maximum(m_[:, 0]*right, 0); q_[r_] = m_; q_[l_] = m_*[-1, 1, 1]; m_ = (w_[l_]*[-1, 1, 1]+w_[r_])/2; w_[r_] = m_; w_[l_] = m_*[-1, 1, 1]; xs.assign(q_); v.assign(w_)
            if size: wp.copy(mesh.points, grown(size(k/max(1, steps-1)))); mesh.refit()
            wp.launch(solve, dim=1, inputs=[xs, was, v, w, *arrays, mesh.id, dt, float(down), drag, gap, rub, rounds, pull, seam, int(k < thin*steps)])
            if os.environ.get('WATCH') and k % 20 == 0: q_ = xs.numpy(); print('     ', k, 'y %.1f to %.1f, z %.1f to %.1f' % (q_[:, 1].min(), q_[:, 1].max(), q_[:, 2].min(), q_[:, 2].max()))
        out = xs.numpy().astype(float); return out, float(np.quantile(np.linalg.norm(v.numpy(), axis=1)[(still if len(still) == len(x) else used if len(used) == len(x) else np.ones(len(x))) > 0], .95))
    heavy = how.get('heavy', 981)          # these springs give under a long garment's own weight as no cloth does: less weight, the same folds, and a true length
    free = np.zeros((n, 4)); tight, limp, easy = how.get('stretch', 1e-7), how.get('bend', 2e-5), how.get('squeeze', .35)
    e = np.vstack([edges, bend, seams]); l = np.r_[le, lb, np.zeros(len(seams))]; soft = np.r_[np.full(len(edges), tight), np.full(len(bend), limp*3), np.zeros(len(seams))]; push = np.r_[np.full(len(edges), easy), np.full(len(bend), 1.), np.ones(len(seams))]
    tries = [(beyond, 3., .4, 1.), (beyond, 3., .4, .25), (middle, 3., .4, 0.), (middle, 3., -99., 0.), (beyond, 4.5, .4, .5), (middle, 6., .3, 0.)]
    for mid, apart, close, sure in sorted(tries, key=lambda t: t[2] > 0) if 'waist' in how else tries:          # until every limb is in its sleeve. Neither way to tell inside from outside is right for every body while it is thin
        start = x0.copy(); start[:, 2] = mid+front*apart; wp.copy(mesh.points, grown(.06)); mesh.refit(); e = np.vstack([edges, bend, seams]); l = np.r_[le, lb, np.zeros(len(seams))]; soft = np.r_[np.full(len(edges), tight), np.full(len(bend), limp*3), np.zeros(len(seams))]; push = np.r_[np.full(len(edges), easy), np.full(len(bend), 1.), np.ones(len(seams))]
        x, v = run(start, e, l, soft, push, how.get('closing', 160), 0, len(edges)+len(bend), free, drag=.55, pull=60., rub=.0, gap=close, twins=d['twins'], thin=1.); open_ = np.linalg.norm(x[seams[:, 0]]-x[seams[:, 1]], axis=1)
        if say: print(name, who, 'seams open by cm, median %.2f, worst %.1f after %.0f s' % (np.median(open_), open_.max(), time.time()-t0))
        # sewn: one point where there were two or more
        c, group = connected_components(sp.csr_matrix((np.ones(len(seams)), seams.T), (n, n)), False); size = np.bincount(group); mean = np.stack([np.bincount(group, x[:, i])/size for i in range(3)], 1); S = group[T]; used = np.zeros(c); used[S] = 1
        both = np.unique(group[d['twins']], axis=0); pin = np.zeros((c, 4))
        if 'waist' in how:          # trousers are held up by their band
            names = d['names']; band_ = [i for i, q in enumerate(names) if q.startswith('wb_')]; top = np.concatenate([np.where((d['panel_of'] == i) & (flat[:, 1] > flat[d['panel_of'] == i, 1].max()-.01))[0] for i in band_]); k = np.unique(group[top]); pin[k, 1] = json.load(open(ROOT+f'patterns/measures/{who}.json'))['at'][how['waist'][0]]*100+how['waist'][1]; pin[k, 3] = how.get('held', .2)
        e = group[np.vstack([edges, bend])]; keep = e[:, 0] != e[:, 1]; l = np.r_[le, lb][keep]; soft = np.r_[np.full(len(edges), tight), np.full(len(bend), limp)][keep]; push = np.r_[np.full(len(edges), easy), np.full(len(bend), 1.)][keep]; e = e[keep]
        more = over_seams(T, S, flat); e = np.vstack([e, more[0]]); l = np.r_[l, more[1]]; soft = np.r_[soft, np.full(len(more[1]), limp)]; push = np.r_[push, np.ones(len(more[1]))]
        x, v = run(mean, e, l, soft, push, how.get('filling', 200), 0, len(e)+1, pin, drag=.6, rub=.02, size=lambda t: .06+.94*t, twins=both, gap=min(.35, how.get('gap', .35)), thin=sure); out = astray(x, S, J-[0, 0, z], [str(q) for q in d['names']], how)
        if out and 'waist' not in how: print('  ', name, who, 'is filled but does not go round the', ', '.join(out)+': once more'); continue
        x, v = run(x, e, l, soft, push, how.get('hanging', 260), heavy, len(e)+1, pin, drag=.985); x, v2 = run(x, e, l, soft, push, how.get('settling', 120), heavy, len(e)+1, pin, drag=.90, rounds=how.get('rounds', 14)*2)
        out = astray(x, S, J-[0, 0, z], [str(q) for q in d['names']], how)
        if not out: break
        print('  ', name, who, 'does not go round the', ', '.join(out)+': once more')
    else: raise SystemExit(f'{name} cannot be put on {who}')
    long = np.linalg.norm(x[e[:, 0]]-x[e[:, 1]], axis=1); k = soft == tight; q_ = torn(long[k]/l[k]-1, f'{name} on {who}'); noted(who, **{f'stretch of {name}': 100*q_})
    if say: print('   hangs after %.0f s, still moving %.1f cm/s; cloth longer than cut, median %.1f %%, 99 of 100 below %.1f %%' % (time.time()-t0, v2, 100*np.median(long[k]/l[k]-1), 100*np.quantile(long[k]/l[k]-1, .99)))
    where = x[group]
    if 'collar' in how: B_ = [F[~np.isin(r['part'], ['hand', 'foot'])[F].any(1)], J-[0, 0, z]]; where, *rest_ = collars(d, how['collar'], who, x, group, X, *B_); first, back = np.unique(group, return_index=True)[1], group; V_ = where[first]; where = leaf(d, how['collar'], who, where, *rest_, V_, S) if 'fall' in how['collar'] else where
    limbs_ = [np.array([J[NAMES.index(side+n)]-[0, 0, z] for n in line]) for side in ('Left', 'Right') for line in (('UpperArm', 'LowerArm', 'Hand'), ('UpperLeg', 'LowerLeg', 'Foot'))]
    if 'turnup' in how: where = turned_up(d, how['turnup'], who, where, x, S, limbs_)
    lone = all_[loose[all_].any(1)]
    for q in ('turn_r', 'turn_l') if 'turnup' in how else ():          # the strips lie on the outside of a limb: turned so that they are seen from there, whichever side they were cut for
        k = np.isin(lone, np.where(d['panel_of'] == list(d['names']).index(q))[0]).all(1); p = where[lone[k]]; out = np.einsum('ij,ij->i', np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), p.mean(1)-where[d['ring/'+q]].mean(0)).sum(); lone[k] = lone[k] if out > 0 else lone[k][:, ::-1]
    T = np.vstack([T, lone]); os.makedirs(ROOT+'patterns/hung', exist_ok=True); np.savez_compressed(ROOT+f'patterns/hung/{name}.{who}.npz', V=(where+[0, 0, z])/100, F=T, back=group); return (where+[0, 0, z])/100, T


def wear(name, who, V, T, shoe='plimsoll'):
    """The hung garment as library.py takes clothes: with the skin's weights, the skin it hides and its place in the picture."""
    from fit import transfer, nearest; from refit import covered, body
    d = np.load(ROOT+f'patterns/{name}.npz', allow_pickle=True); b = body(who); legs = any(n.startswith('pant') for n in d['names']); parts = ['trunk', 'leg'] if legs else ['trunk', 'arm', 'neck', 'leg']; on = np.isin(b['part'], parts); N = smooth(V, T)
    shoe = ROOT+who+f'/worn_shod_{shoe}.npz'
    if legs and os.path.exists(shoe):          # the hems fall over the shoes: outside the hull of heel and instep
        from scipy.spatial import ConvexHull; from fit import nudged
        q = np.load(shoe)['V']; H, HF = [], []
        for sg in (1, -1):
            p = q[q[:, 0]*sg > 0]; p = p[(p[:, 1] > .005) & (p[:, 2] < p[:, 2].min()+.55*np.ptp(p[:, 2]))]; h = ConvexHull(p); f = h.simplices; flip = np.einsum('ij,ij->i', np.cross(p[f[:, 1]]-p[f[:, 0]], p[f[:, 2]]-p[f[:, 0]]), h.equations[:, :3]) < 0; f = np.where(flip[:, None], f[:, ::-1], f); HF.append(f+sum(map(len, H))); H.append(p)
        low = V[:, 1] < .22; V = np.where(low[:, None], nudged(V, T, np.vstack(H), np.vstack(HF), .004)[0], V); N = smooth(V, T)
    from fit import clear
    first, back = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True)[1:]; back = back.ravel(); U, left = clear(V[first], back[T], b['X'], b['F'], .003); V = U[back]; V, most = cleared(V, T, b['X'], b['F']); N = smooth(V, T)
    if most > .006: print('   %s on %s: the body stood out by %.1f mm between the points' % (name, who, 1000*most-2.5))
    W = transfer(V[first], back[T], b['X'], b['F'], b['B'], on, far=.12)[0][back]
    hit, rim = covered(b, V, T, N); hit &= on; np.savez_compressed(ROOT+who+f'/worn_hung_{name}.npz', V=V, N=N, W=W, F=T, uv=d['uv'], cover=hit, rim=rim); print('  ', name, 'on', who, 'hides', int(hit.sum()), 'points of skin')


if __name__ == '__main__':
    import gl
    LIST = json.load(open(os.path.join(HERE, 'wardrobe.json'))); name = sys.argv[1]; how = {**LIST['cloth'].get(LIST['garments'][name].get('cloth', 'cotton'), {}), **LIST['garments'][name].get('hang', {}), **{k: v for k, v in LIST['garments'][name].items() if k in ('collar', 'turnup')}}; shown = []
    for who in sys.argv[2:] or LIST['garments'][name].get('for', LIST['bodies']):
        V, S = hang(name, who, how); wear(name, who, V, S, LIST['garments'][name].get('shoe', 'plimsoll')); r = np.load(ROOT+who+'/rest.npz', allow_pickle=True); N = smooth(V, S); m = [gl.mesh(V, S, N, c=np.tile([.75, .78, .85], (len(V), 1)), lit=.9), gl.mesh(r['X'], r['F'], c=np.tile([.8, .55, .45], (len(r['X']), 1)))]; h = V.mean(0); h = np.array([0, (V[:, 1].max()+V[:, 1].min())/2, 0]); shown += [gl.draw(m, y, h, np.ptp(V[:, 1])*.62, (640, 760)) for y in (0, .9, 3.14)]
    gl.sheet(shown, f'hung_{name}.png')
