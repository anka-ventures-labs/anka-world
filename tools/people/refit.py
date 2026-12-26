"""Everything that can be worn, fitted to everybody: python refit.py [garment ...]

A garment is stored on the body it was captured on. Here it is moved to each
other body (fit.follow), pushed clear of the skin (fit.clear) and given the new
body's bones. Writes KEY/worn_OWNER_NAME.npz with V, N, W and `cover`: which
vertices of the shared body the garment hides.
"""
import sys
from bake import *
import gl
from scipy.spatial import cKDTree
from rig import *
from fit import follow, clear, transfer, nearest, smooth_field, settle, raised, evened, nudged



def body(key):
    r = np.load(ROOT+key+'/rest.npz', allow_pickle=True); return {**{k: r[k] for k in ('X', 'F', 'part', 'B', 'J')}, 'true': r['X_true'] if 'X_true' in r else r['X']}


def covered(b, V, F, N, near=.07):
    """Skin that cannot be seen: cloth straight outside it, and well away from the garment's own edges."""
    X, BF = b['X'], b['F']; n = normals(X, BF); hit = np.zeros(len(X), bool)
    first, back = weld(V); P, T = V[first], back[F]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
    e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); rim = P[np.unique(u[c == 1])]
    cn = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); cn /= np.linalg.norm(cn, axis=1, keepdims=True)+1e-12
    for z in np.arange(0, near, .004):          # walk outwards until the cloth is behind us
        d, i, w, c = nearest(X+n*z, P, T); hit |= (((X+n*z-c)*cn[i]).sum(1) > -.0005) & (d < .006) & ((n*cn[i]).sum(1) > .2)
    d = cKDTree(rim).query(X)[0]; return hit, d


SWAP = np.array([NAMES.index(n.replace('Left', '@').replace('Right', 'Left').replace('@', 'Right')) for n in NAMES])


def person(key):
    """Whose capture this is, if they are one of the shared bodies."""
    for k in json.load(open(os.path.join(HERE, 'library.json')))['bodies'].values():
        if key in settings(k).get('captures', []): return k


WAIST = .006          # how far trousers may stand off somebody else's waist


def pair(g, J):
    """One captured shoe makes two."""
    R = 'Right' if W_of(g, 'Right') > W_of(g, 'Left') else 'Left'; L = 'Left' if R == 'Right' else 'Right'; flip = np.array([-1, 1, 1.]); n = len(g['V'])
    V = (g['V']-J[NAMES.index(R+'Foot')])*flip+J[NAMES.index(L+'Foot')]; V[:, 1] += g['V'][:, 1].min()-V[:, 1].min()
    return {'V': np.vstack([g['V'], V]), 'N': np.vstack([g['N'], g['N']*flip]), 'uv': np.vstack([g['uv']]*2), 'W': np.vstack([g['W'], g['W'][:, SWAP]]), 'F': np.vstack([g['F'], g['F'][:, ::-1]+n])}


def W_of(g, side): return g['W'][:, [i for i, n in enumerate(NAMES) if n.startswith(side)]].sum()


def fitted(owner, name, wearer, gap=None):         # the owner is a capture, the wearer a person
    g = dict(np.load(ROOT+owner+'/'+name+'.npz')); a, b = body(owner), body(wearer); mk = settings(owner)['garments'][name]
    if name == 'shoe': g = pair(g, a['J'])
    if 'longer' in mk:          # the wearer leant or lifted an arm in the capture: let the hem down by this much, in front and at the back, from the chest on
        front, back = mk['longer']; top, z = a['J'][NAMES.index('Chest')][1], a['J'][NAMES.index('Hips')][2]; much = front+(back-front)*np.clip(.5-(g['V'][:, 2]-z)/.2, 0, 1)
        g['V'] = g['V']-np.outer(np.clip((top-g['V'][:, 1])/(top-g['V'][:, 1].min()), 0, 1)*much, [0, 1, 0])
    V, T, W = g['V'], g['F'], g['W']; parts = np.isin(b['part'], mk['parts']); who = person(owner)
    if who:
        c = body(who); V = settle(V, T, W, a, c); a = c
        if name != 'shoe': V, left = clear(V, T, a['X'], a['F'], gap or mk.get('clear', .003)); print(name, owner, 'on', who, 'left inside mm %.1f' % (left*1000))
    if wearer != who:
        first, back = weld(V); v, t = V[first], back[T]; k = np.isin(a['part'], mk['parts'])
        M = follow(v, a['B'][k], W[first], a['X'][k], b['X'][k])-v
        M = smooth_field(M, adjacency(t, len(v)), 12); v = v+M
        if name != 'shoe':       # what hung off the owner's belly need not hang as far off the wearer
            loose = mk.get('loose_fit', .018); lap = adjacency(t, len(v)); much = .6; rounds = 1
            if name == 'legs':          # and trousers are held up at the waist, whoever wears them: again and again, because the smoothing takes most of it back
                belt = np.clip((v[:, 1]-v[:, 1].max()+.13)/.07, 0, 1); loose = loose+(min(loose, WAIST)-loose)*belt; rounds = 8
            else: belt = np.ones(len(v))
            tight, reach = settings(wearer).get('drape', {}).get(name), .09
            if tight: loose, rounds, reach = np.minimum(loose, tight), 6, .16          # somebody slim in the clothes of somebody who is not
            for r_ in range(rounds):
                d, i, w, c = nearest(v, b['X'], b['F']); n = (normals(b['X'], b['F'])[b['F'][i]]*w[..., None]).sum(1); up = ((v-c)*n).sum(1)
                v = v+smooth_field(-n*(np.maximum(up-loose, 0)*(much if r_ == 0 else belt)*(d < reach))[:, None], lap, 60 if r_ == 0 else 12)
            v, left = clear(v, t, b['X'], b['F'], gap or mk.get('clear', .003)); print(name, owner, '->', wearer, 'left inside mm %.1f' % (left*1000))
        V = v[back]
    if name != 'shoe' and mk.get('straight', 1):
        was = V; V, left = nudged(evened(V, T, share=mk.get('straight', 1)), T, b['X'], b['F'], gap or mk.get('clear', .003)); far = np.linalg.norm(V-was, axis=1).max(); print(name, owner, 'on', wearer, 'made even, moved by up to %.0f mm, left inside mm %.1f' % (far*1000, left*1000))
        if far > .1: print('  too far for a correction: left as it was'); V = was
    if name == 'legs':
        q = lambda n: b['J'][NAMES.index(n)][1]; V, up = raised(V, T, b['X'], b['F'], b['part'], q('Hips'), q('LeftLowerLeg'), gap=gap or mk.get('clear', .003)); print(name, owner, 'on', wearer, 'pulled up between the legs by %.0f mm' % (up*1000))
    if name != 'shoe': W, _ = transfer(V, T, b['X'], b['F'], b['B'], parts, far=.08)
    first, back = weld(V); N = g['N'] if wearer == who else normals(V[first], back[T])[back]
    hit, rim = covered(b, V, T, N); hit &= parts
    if name == 'shoe': hit |= b['part'] == 'foot'
    np.savez_compressed(ROOT+wearer+f'/worn_{owner}_{name}.npz', V=V, N=N, W=W, F=T, uv=g['uv'], cover=hit, rim=rim, **({'waist': g['waist']} if 'waist' in g else {}))
    return V, T, N, g['uv'], hit


if __name__ == '__main__':
    # what our own people wore in their captures, on everybody: python refit.py [OWNER/NAME ...]. Donors' clothes: library.py fit
    LIST = json.load(open(os.path.join(HERE, 'library.json'))); WORN = {}
    for g in LIST['garments'].values():
        if g['from'] not in ('sewn', 'hung', 'shod') and person(g['from']) and (not sys.argv[1:] or g['from']+'/'+g['name'] in sys.argv[1:]): WORN.setdefault(g['from'], []).append(g['name'])
    for wearer in whom(LIST['bodies']).values():
        for owner in WORN:
            ms = []; b = body(wearer)
            for name in WORN[owner]:
                V, T, N, uv, hit = fitted(owner, name, wearer); print(' ', name, 'hides', int(hit.sum()))
                ms.append((gl.mesh(V, T, N, t=uv, tx=gl.tex(Image.open(ROOT+owner+'/'+name+'.jpg').resize((2048, 2048))), lit=.5), gl.mesh(V, T, N)))
            sk = gl.mesh(b['X'], b['F'], c=np.tile([.95, .5, .4], (len(b['X']), 1))); H = b['X'][:, 1].max(); at = np.array([0, H/2, 0])
            gl.sheet([gl.draw([m[k] for m in ms]+[sk], y, at, H*.53, (900, 1300)) for k, y in ((0, 0), (1, 0), (1, 1.57), (1, 3.14))], f'fit-{owner}-on-{wearer}.png')
