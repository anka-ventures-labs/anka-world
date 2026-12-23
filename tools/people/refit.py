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
from fit import follow, clear, transfer, nearest, smooth_field



def body(key):
    r = np.load(ROOT+key+'/rest.npz', allow_pickle=True); return {k: r[k] for k in ('X', 'F', 'part', 'B', 'J')}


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


def pair(g, J):
    """One captured shoe makes two."""
    R = 'Right' if W_of(g, 'Right') > W_of(g, 'Left') else 'Left'; L = 'Left' if R == 'Right' else 'Right'; flip = np.array([-1, 1, 1.]); n = len(g['V'])
    V = (g['V']-J[NAMES.index(R+'Foot')])*flip+J[NAMES.index(L+'Foot')]; V[:, 1] += g['V'][:, 1].min()-V[:, 1].min()
    return {'V': np.vstack([g['V'], V]), 'N': np.vstack([g['N'], g['N']*flip]), 'uv': np.vstack([g['uv']]*2), 'W': np.vstack([g['W'], g['W'][:, SWAP]]), 'F': np.vstack([g['F'], g['F'][:, ::-1]+n])}


def W_of(g, side): return g['W'][:, [i for i, n in enumerate(NAMES) if n.startswith(side)]].sum()


def fitted(owner, name, wearer, gap=None):
    g = dict(np.load(ROOT+owner+'/'+name+'.npz')); a, b = body(owner), body(wearer); mk = settings(owner)['garments'][name]
    if name == 'shoe': g = pair(g, a['J'])
    V, T, W = g['V'], g['F'], g['W']; parts = np.isin(b['part'], mk['parts'])
    if owner != wearer:
        first, back = weld(V); v, t = V[first], back[T]; k = np.isin(a['part'], mk['parts'])
        M = follow(v, a['B'][k], W[first], a['X'][k], b['X'][k])-v
        M = smooth_field(M, adjacency(t, len(v)), 12); v = v+M
        if name != 'shoe':       # what hung off the owner's belly need not hang as far off the wearer
            d, i, w, c = nearest(v, b['X'], b['F']); n = (normals(b['X'], b['F'])[b['F'][i]]*w[..., None]).sum(1); up = ((v-c)*n).sum(1); loose = mk.get('loose_fit', .018)
            pull = smooth_field(-n*(np.maximum(up-loose, 0)*.6*(d < .09))[:, None], adjacency(t, len(v)), 60); v = v+pull
            v, left = clear(v, t, b['X'], b['F'], gap or mk.get('clear', .003)); print(name, owner, '->', wearer, 'left inside mm %.1f' % (left*1000))
        V = v[back]
        if name != 'shoe': W, _ = transfer(V, T, b['X'], b['F'], b['B'], parts, far=.08)
    first, back = weld(V); N = normals(V[first], back[T])[back] if owner != wearer else g['N']
    hit, rim = covered(b, V, T, N); hit &= parts
    if name == 'shoe': hit |= b['part'] == 'foot'
    np.savez_compressed(ROOT+wearer+f'/worn_{owner}_{name}.npz', V=V, N=N, W=W, F=T, uv=g['uv'], cover=hit, rim=rim)
    return V, T, N, g['uv'], hit


if __name__ == '__main__':
    KEYS = ['HSR0028-058', 'HSR0040-037']
    for wearer in KEYS:
        for owner in KEYS:
            ms = []; b = body(wearer)
            for name in sys.argv[1:] or ['top', 'legs', 'shoe']:
                V, T, N, uv, hit = fitted(owner, name, wearer); print(' ', name, 'hides', int(hit.sum()))
                ms.append((gl.mesh(V, T, N, t=uv, tx=gl.tex(Image.open(ROOT+owner+'/'+name+'.jpg').resize((2048, 2048))), lit=.5), gl.mesh(V, T, N)))
            sk = gl.mesh(b['X'], b['F'], c=np.tile([.95, .5, .4], (len(b['X']), 1))); H = b['X'][:, 1].max(); at = np.array([0, H/2, 0])
            gl.sheet([gl.draw([m[k] for m in ms]+[sk], y, at, H*.53, (900, 1300)) for k, y in ((0, 0), (1, 0), (1, 1.57), (1, 3.14))], f'fit-{owner}-on-{wearer}.png')
