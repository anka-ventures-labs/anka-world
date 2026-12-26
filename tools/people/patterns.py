"""Sewing patterns for our bodies: python patterns.py [NAME ...]

Cuts the garments of wardrobe.json with GarmentCode (Maria Korosteleva, MIT) to
the measures that fitting.py took, one pattern for each body, and makes one mesh
of all of them: the panels of the first body are filled with triangles, and the
same triangles are carried onto the panels of everybody else. So a garment has
the same points and the same picture on every body, and still its true size.

Beside `cut`, which are GarmentCode's own names, a garment may have a `neck` (its size), a `tail` (a hem that rises towards the sides), an
`open` neck and a `turnup` (sleeves rolled up, or the legs of jeans), all in centimetres.

Runs in an environment of its own, because GarmentCode wants an older numpy:
GARMENTCODE is a checkout of https://github.com/maria-korosteleva/GarmentCode.
Writes $ATUM_HUMANS/patterns/NAME.npz. drape.py sews and hangs it.
"""
import copy, json, os, sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.spatial import Delaunay, cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'), 'patterns/')


class Outline:
    """A closed line in the plane that says which points lie within it."""
    def __init__(self, ring): self.a, self.b = ring, np.roll(ring, -1, 0)
    def contains_points(self, p):
        p = np.asarray(p, float); a, b = self.a[None], self.b[None]; x, y = p[:, None, 0], p[:, None, 1]; over = (a[..., 1] > y) != (b[..., 1] > y); d = np.where(over, b[..., 1]-a[..., 1], 1); return (over & (x < a[..., 0]+(y-a[..., 1])/d*(b[..., 0]-a[..., 0]))).sum(1) % 2 == 1


def cut(name, how, who):
    """One garment for one body, as GarmentCode writes it."""
    from assets.garment_programs.meta_garment import MetaGarment; from assets.bodies.body_params import BodyParameters; from pygarment.pattern.wrappers import VisPattern; import yaml
    d = copy.deepcopy(yaml.safe_load(open(CODE+'/assets/design_params/default.yaml'))['design']); m = json.load(open(ROOT+f'measures/{who}.json'))['body']; m.update({k: m[k]*v for k, v in how.get('scale', {}).items()}); os.makedirs(ROOT+'cut', exist_ok=True)
    for k, v in how['cut'].items():
        q = d; *way, last = k.split('.')
        for w in way: q = q[w]
        q[last]['v'] = v if not isinstance(v, dict) else v['times']*m[v['of']]/m[v['by']]          # a hem band as wide as a share of the hips, though it is counted in waists
    y = ROOT+f'measures/{who}.yaml'; yaml.safe_dump({'body': m}, open(y, 'w')); g = MetaGarment(name, BodyParameters(y), d); p = g.assembly()
    if g.is_self_intersecting(): print('  ', name, 'on', who, 'has a panel that crosses itself')
    f = p.serialize(ROOT+'cut', tag='_'+who, to_subfolder=True, with_3d=False, with_text=False, view_ids=False); return VisPattern(str(f)+f'/{name}__{who}_specification.json')


def panels(p):
    """Every panel as its edges' curves in the plane, with its place in the room."""
    from pygarment.pattern.rotation import euler_xyz_to_R
    out = {}
    for n, q in p.pattern['panels'].items():
        v = np.array(q['vertices'], float); R = np.array(euler_xyz_to_R(q['rotation'])).reshape(3, 3); t = np.array(q['translation'], float); curves = []
        for e in q['edges']:
            c = p._edge_as_curve(v*[1, -1], e); s = np.array([c.point(x) for x in np.linspace(0, 1, 200)]); curves.append(np.c_[s.real, -s.imag])          # GarmentCode draws with y downwards
        out[n] = dict(curves=curves, room=lambda x, R=R, t=t: np.c_[x, np.zeros(len(x))]@R.T+t, labels=[e.get('label') for e in q['edges']])
    return out


def along(c, n):
    """n steps of equal length on a curve."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; k = np.linspace(0, s[-1], n+1); return np.stack([np.interp(k, s, c[:, i]) for i in range(2)], 1)


def filled(ring, step):
    """Triangles over a closed outline: its own points and an even grid inside."""
    lo, hi = ring.min(0), ring.max(0); h = step*np.sqrt(3)/2; rows = np.arange(lo[1]+h/2, hi[1], h); g = np.vstack([np.c_[np.arange(lo[0]+(i % 2)*step/2, hi[0], step), np.full(len(np.arange(lo[0]+(i % 2)*step/2, hi[0], step)), y)] for i, y in enumerate(rows)]) if len(rows) else np.zeros((0, 2))
    path = Outline(ring); dense = np.vstack([ring*(1-k)+np.roll(ring, -1, 0)*k for k in (0, .25, .5, .75)]); g = g[path.contains_points(g)] if len(g) else g; g = g[cKDTree(dense).query(g)[0] > .55*step] if len(g) else g; P = np.vstack([ring, g]); T = Delaunay(P).simplices
    keep = path.contains_points(P[T].mean(1)); a = P[T]; u, v = a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]; area = np.abs(u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]); return P, T[keep & (area > 1e-3*step**2)]


def carried(P, T, n, ring):
    """The points inside a panel, when its outline becomes another one: every point stays the same mean of its neighbours."""
    N = len(P)
    if N == n: return ring.copy()
    W = sp.lil_matrix((N, N)); e = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); near = [[] for _ in range(N)]; [(near[a].append(b), near[b].append(a)) for a, b in e]
    for i in range(n, N):          # weights that make the point the mean of its neighbours where it is now
        q = P[near[i]]-P[i]; k = len(q); M = np.vstack([q.T, np.ones(k)]); w = np.full(k, 1/k); w = w-np.linalg.pinv(M)@(M@w-[0, 0, 1]); W[i, near[i]] = w
    W = W.tocsr(); A = sp.identity(N-n)-W[n:, n:]; return np.vstack([ring, sl.spsolve(A.tocsc(), W[n:, :n]@ring).reshape(-1, 2)])


def tailed(ps, tail):
    """A shirt's hem: it rises towards the side seams by `sides` centimetres and hangs lower behind by `back`. Both halves of a side seam move alike, so they stay as long as one another."""
    torso = [n for n in ps if 'torso' in n]; wide = {n: max(np.abs(ps[n]['room'](c)[:, 0]).max() for c in ps[n]['curves']) for n in torso}; reach = tail.get('reach', 16.)
    for n in torso:
        low = min(ps[n]['room'](c)[:, 1].min() for c in ps[n]['curves'])
        for c in ps[n]['curves']: p = ps[n]['room'](c); u = np.clip(np.abs(p[:, 0])/wide[n], 0, 1)**tail.get('round', 2.6); g = np.clip(1-(p[:, 1]-low)/reach, 0, 1); c[:, 1] += g*g*(3-2*g)*(tail['sides']*u-(tail.get('back', 0) if 'btorso' in n else 0)*(1-u))


def kneed(ps, knee):
    """Legs that follow the leg: at `at` of the way from the fork to the hem they are `narrow` times as wide as cut, at the hem `hem` times. Skinny .7 and .6, flared .7 and 1.2.
    All panels of a leg narrow at the same heights by the same share, each about its own middle, so what is sewn together stays equally long."""
    legs = [n for n in ps if n.startswith('pant')]; ends = {}
    for n in legs:
        y = np.vstack([ps[n]['room'](c) for c in ps[n]['curves']])[:, 1]; p = np.vstack(ps[n]['curves']); low = y.min()
        # the fork is where the panel is broadest: seat curve and inner leg meet there
        h = np.linspace(low, y.max(), 80); w = np.array([np.ptp(p[np.abs(y-q) < (h[1]-h[0])*1.5, 0]) if (np.abs(y-q) < (h[1]-h[0])*1.5).sum() > 1 else 0 for q in h]); ends[n] = low, h[w.argmax()]
    low, fork = np.mean(list(ends.values()), 0); at, narrow, hem = knee.get('at', .52), knee['narrow'], knee['hem']; ease = lambda t: np.clip(t, 0, 1)**2*(3-2*np.clip(t, 0, 1))
    share = lambda t: np.where(t < at, 1+(narrow-1)*ease((t-.04)/(at-.04)), narrow+(hem-narrow)*ease((t-at)/(1-at)*.5)*2)
    for n in legs:
        P = np.vstack(ps[n]['curves']); y = np.vstack([ps[n]['room'](c) for c in ps[n]['curves']])[:, 1]; hs = np.linspace(low, fork, 40); mid = np.array([(lambda q: (q.min()+q.max())/2 if len(q) else np.nan)(P[np.abs(y-h) < 1.5, 0]) for h in hs]); mid = np.interp(hs, hs[~np.isnan(mid)], mid[~np.isnan(mid)])
        for c in ps[n]['curves']: h = ps[n]['room'](c)[:, 1]; m = np.interp(h, hs, mid); c[:, 0] = m+(c[:, 0]-m)*share((fork-h)/(fork-low))


def necked(ps, neck, open_=0):
    """A neckline of a given size: `wide` from side to side, `front` and `back` how far it dips below the shoulder's inner end, `apart` how far the two sides of an open front stand from each other at the collar. The band of a collar gets the length of the new line. GarmentCode's own depth depends on how sloped the shoulders are."""
    long = lambda c: float(np.linalg.norm(np.diff(c, axis=0), axis=1).sum()); t = np.linspace(0, np.pi/2, 200)
    for n in [n for n in ps if 'torso' in n]:
        q = ps[n]; i = next(k for k, l in enumerate(q['labels']) if l and 'collar' in l); c = q['curves'][i]; was = long(c); rev = c[0, 1] < c[-1, 1]; c = c[::-1] if rev else c; A, B = c[0].copy(), c[-1].copy(); sg = np.sign(A[0]-B[0]); deep = neck['front'] if 'ftorso' in n else neck['back']
        sh = next(k for k, e in enumerate(q['curves']) if k != i and min(np.abs(e[0]-A).max(), np.abs(e[-1]-A).max()) < 1e-6); e = q['curves'][sh]; O = e[0] if np.abs(e[-1]-A).max() < 1e-6 else e[-1]; A2 = np.array([B[0]+sg*neck['wide']/2, 0.]); A2[1] = A[1]+(A[1]-O[1])/(A[0]-O[0])*(A2[0]-A[0]); apart = neck.get('apart', 0)/2 if 'ftorso' in n else 0; B2 = np.array([B[0]+sg*apart, A2[1]-deep])
        k = np.linspace(0, 1, 200)[:, None]; q['curves'][sh] = A2*(1-k)+O*k if np.abs(e[0]-A).max() < 1e-6 else O*(1-k)+A2*k; p = 1. if 'ftorso' in n else .75; new = np.c_[B2[0]+sg*(neck['wide']/2-apart)*np.cos(t)**p, A2[1]-deep*np.sin(t)**p]; q['curves'][i] = new[::-1] if rev else new
        mid = next(k for k, e in enumerate(q['curves']) if k not in (i, sh) and min(np.abs(e[0]-B).max(), np.abs(e[-1]-B).max()) < 1e-6); e = q['curves'][mid]; far = e[0] if np.abs(e[-1]-B).max() < 1e-6 else e[-1]; e[:, 1] = far[1]+(e[:, 1]-far[1])*(B2[1]-far[1])/(B[1]-far[1]); u = np.clip((e[:, 1]-B2[1]+open_)/max(open_, 1e-6), 0, 1); e[:, 0] += sg*apart*u*u*(3-2*u)*.4+sg*apart*u*.6 if apart else 0
        band = n.split('_')[0]+'_collar_'+('front' if 'ftorso' in n else 'back')
        if band in ps:
            for e in ps[band]['curves']: e[:, 0] *= long(new)/was


def garment(name, how, bodies):
    specs = {w: cut(name, how, w) for w in bodies}; first = bodies[0]; ps = {w: panels(s) for w, s in specs.items()}; [necked(q, how['neck'], how.get('open', 0)) for q in ps.values() if 'neck' in how]; [tailed(q, how['tail']) for q in ps.values() if 'tail' in how]; [kneed(q, how['knee']) for q in ps.values() if 'knee' in how]; base = ps[first]; stitches = specs[first].pattern['stitches']; step = how.get('step', 1.3)
    for w in bodies: assert set(ps[w]) == set(base) and all(len(ps[w][n]['curves']) == len(base[n]['curves']) for n in base), (name, w, 'is cut into other pieces')
    # how many steps each edge has: what is sewn together has as many
    of = {(n, i): (n, i) for n in base for i in range(len(base[n]['curves']))}; find = lambda a: a if of[a] == a else find(of[a]); long = lambda c: float(np.linalg.norm(np.diff(c, axis=0), axis=1).sum())
    pairs = [((a['panel'], a['edge']), (b['panel'], b['edge'])) for a, b, *_ in stitches]; [of.__setitem__(find(a), find(b)) for a, b in pairs]; group = {}
    for a in of: group.setdefault(find(a), []).append(long(base[a[0]]['curves'][a[1]]))
    steps = {a: max(1, round(np.mean(group[find(a)])/step)) for a in of}
    # panels on her or his right are the left ones in a mirror, triangle by triangle
    left = lambda n: 'right'+n[4:] if n.startswith('left') else n[:-2]+'_r' if n.endswith('_l') else None; names = sorted(base, key=lambda n: (left(n) is not None, n)); at, flat, tris, which, edge, count = {}, [], [], [], {}, 0; shape = {w: [] for w in bodies}; room = {w: [] for w in bodies}; made, twins = {}, []
    for n in names:
        ring_ = lambda w: np.vstack([along(c, steps[n, i])[:-1] for i, c in enumerate(ps[w][n]['curves'])]); ring = ring_(first); twin = left(n)
        if twin in made:
            P2, T2, r2 = made[twin]; a = base[n]['room'](ring); b = base[twin]['room'](r2)*[-1, 1, 1]; d, j = cKDTree(a).query(b)
            if len(ring) == len(r2) and d.max() < .05 and len(set(j)) == len(j):
                inner = base[twin]['room'](P2[len(r2):])*[-1, 1, 1]; fit = np.linalg.lstsq(np.c_[a, np.ones(len(a))], ring, rcond=None)[0]; P = np.vstack([ring, np.c_[inner, np.ones(len(inner))]@fit]); T = np.where(T2 < len(r2), j[np.minimum(T2, len(r2)-1)], T2)
            else: P, T = filled(ring, step)
        else: P, T = filled(ring, step)
        if twin in made and len(P) == len(made[twin][0]): a_ = base[n]['room'](P); b_ = base[twin]['room'](made[twin][0])*[-1, 1, 1]; twins.append(np.c_[np.arange(len(P))+count, cKDTree(b_).query(a_)[1]+at[twin]])
        made[n] = (P, T, ring); at[n] = count; k = 0
        for i in range(len(base[n]['curves'])): edge[n, i] = count+np.r_[np.arange(k, k+steps[n, i]), (k+steps[n, i]) % len(ring)]; k += steps[n, i]
        flat.append(P); tris.append(T+count); which.append(np.full(len(T), len(which))); count += len(P)
        for w in bodies: q = carried(P, T, len(ring), ring_(w)) if w != first else P; shape[w].append(q); room[w].append(ps[w][n]['room'](q))
    # the leaf of a shirt collar is not sewn and hung but folded over its stand in drape.py: here it only gets its cloth
    if 'fall' in how.get('collar', {}):
        deep, point = how['collar']['fall']
        for n, s in (('fall_r', 1), ('fall_l', -1)):
            top = lambda w: sum(long(c) for m in ps[w] if m.startswith('right_collar') for c, e in [max(((c, long(c)) for c in ps[w][m]['curves']), key=lambda q: q[1])]); nu, nv = max(6, round(top(first)/step)), 6; u, v = np.meshgrid(np.linspace(0, 1, nu+1), np.linspace(0, 1, nv+1), indexing='ij'); g = np.arange((nu+1)*(nv+1)).reshape(nu+1, nv+1)
            sheet = lambda w: np.stack([s*(u*top(w)+np.maximum(u-.8, 0)/.2*v*1.2), -v*(deep+(point-deep)*u**2.2)], 2).reshape(-1, 2); T_ = np.vstack([np.c_[g[:-1, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, :-1].ravel()], np.c_[g[1:, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, 1:].ravel()]]); T_ = T_ if s > 0 else T_[:, ::-1]
            names.append(n); flat.append(sheet(first)); tris.append(T_+count); which.append(np.full(len(T_), len(which))); at[n] = count; count += len(flat[-1])
            for w in bodies: shape[w].append(sheet(w)); room[w].append(np.c_[sheet(w), np.full(len(flat[-1]), 0.)])
    # what is turned up at the end of a sleeve or a leg is a strip of its own, laid round the hem in drape.py. It begins and ends at the seam under the arm or inside the leg
    turned = {}
    if 'turnup' in how:
        sewn_ = {q for p in pairs for q in p}; room_ = np.vstack(room[first])
        for side, s in (('r', -1), ('l', 1)):
            ends = [(n, i) for (n, i) in edge if ('sleeve' in n or 'pant' in n or 'cuff' in n) and (n, i) not in sewn_ and room_[edge[n, i], 0].mean()*s > 0]; assert len(ends) == 2, (name, 'a hem of two pieces was expected', ends)
            a, b = (edge[q] for q in ends); inner = lambda e: e if abs(room_[e[0], 0]) < abs(room_[e[-1], 0]) else e[::-1]; ring = np.r_[inner(a), inner(b)[::-1][1:]]; nu, nv = len(ring)-1, how['turnup'].get('rows', 6); v = np.linspace(0, 1, nv+1); g = np.arange((nu+1)*(nv+1)).reshape(nu+1, nv+1); T_ = np.vstack([np.c_[g[:-1, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, :-1].ravel()], np.c_[g[1:, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, 1:].ravel()]])
            def sheet(w): p = np.vstack(shape[w]); l = np.r_[0, np.cumsum(np.r_[np.linalg.norm(np.diff(p[inner(a)], axis=0), axis=1), np.linalg.norm(np.diff(p[inner(b)[::-1]], axis=0), axis=1)])]; return np.stack(np.meshgrid(l, v*how['turnup']['wide'], indexing='ij'), 2).reshape(-1, 2)
            names.append('turn_'+side); flat.append(sheet(first)); tris.append(T_+count); which.append(np.full(len(T_), len(which))); at['turn_'+side] = count; count += len(flat[-1]); turned['turn_'+side] = ring
        for q in ('turn_r', 'turn_l'):
            for w in bodies:
                a_ = turned[q]; p = np.vstack(shape[w][:len(base)+2*('fall' in how.get('collar', {}))]); half = np.flatnonzero(np.diff(a_) == 0); l = np.r_[0, np.cumsum(np.minimum(np.linalg.norm(np.diff(p[a_], axis=0), axis=1), 4.))]; nv = how['turnup'].get('rows', 6); m = np.stack(np.meshgrid(l, np.linspace(0, 1, nv+1)*how['turnup']['wide'], indexing='ij'), 2).reshape(-1, 2); shape[w].append(m); room[w].append(np.c_[m, np.zeros(len(m))])
    # which end of one edge meets which end of the other: the nearer ones
    R = np.vstack(room[first]); seams = []
    for a, b in pairs: i, j = edge[a], edge[b]; j = j if np.linalg.norm(R[i]-R[j], axis=1).sum() < np.linalg.norm(R[i]-R[j[::-1]], axis=1).sum() else j[::-1]; seams.append(np.c_[i, j])
    # a front worn open at the neck: its uppermost centimetres are not sewn
    open_ = [np.zeros(len(q), bool) for q in seams]
    if how.get('open', 0):
        for i, (a, b) in enumerate(pairs):
            if 'ftorso' in a[0] and 'ftorso' in b[0]: y = R[seams[i][:, 0], 1]; open_[i] = y > y.max()-how['open']
            if 'collar_front' in a[0] and 'collar_front' in b[0]: open_[i][:] = True
    # the pieces side by side in one picture, in centimetres
    size = [np.ptp(p, axis=0) for p in flat]
    def laid(side):
        """In rows on a square of this side, or nothing if they do not fit."""
        place, x, y, row = {}, 1., 1., 0.
        for i in sorted(range(len(flat)), key=lambda i: -size[i][1]):
            if x+size[i][0]+1 > side: x, y, row = 1., y+row+1.6, 0.
            place[i] = np.array([x, y])-flat[i].min(0); x += size[i][0]+1.6; row = max(row, size[i][1])
        return place if y+row+1 <= side and max(s[0] for s in size)+2 <= side else None
    side = next(k for k in np.arange(np.sqrt(sum(s[0]*s[1] for s in size)), 400, .5) if laid(k)); place = laid(side)
    uv = np.vstack([p+place[i] for i, p in enumerate(flat)])/side; T = np.vstack(tris)
    out = dict(T=T, panel=np.concatenate(which), names=np.array(names), uv=uv, side=side, seams=np.vstack(seams), seam=np.concatenate([np.full(len(s), i) for i, s in enumerate(seams)]), edges=np.concatenate(list(edge.values())), edge=np.concatenate([np.full(len(v), i) for i, v in enumerate(edge.values())]), edge_names=np.array([f'{n}/{i}' for n, i in edge]), edge_labels=np.array([str(base[n]['labels'][i]) for n, i in edge]), bodies=np.array(bodies))
    out['open'] = np.concatenate(open_); out.update({'ring/'+k: v for k, v in turned.items()})
    out['twins'] = np.vstack(twins) if twins else np.zeros((0, 2), int)
    out['panel_of'] = np.concatenate([np.full(len(p), i) for i, p in enumerate(flat)])
    for w in bodies: out[f'flat/{w}'] = np.vstack(shape[w]); out[f'room/{w}'] = np.vstack(room[w])
    np.savez_compressed(ROOT+name+'.npz', **out); print(name, len(names), 'panels,', count, 'points,', len(T), 'triangles, picture', round(side), 'cm wide;', ', '.join(names))


if __name__ == '__main__':
    CODE = os.environ['GARMENTCODE']; sys.path.insert(0, CODE); os.chdir(CODE)
    LIST = json.load(open(HERE+'/wardrobe.json')); bodies = LIST['bodies']
    for name in sys.argv[1:] or LIST['garments']: garment(name, LIST['garments'][name], LIST['garments'][name].get('for', bodies))          # `for`: made for these people only
