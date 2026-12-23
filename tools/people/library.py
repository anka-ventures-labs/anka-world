"""Write everything a game can pick from as plain parts: python library.py [bodies|garments|hair|textures ...]

$ATUM_HUMANS/library/raw/KIND.NAME[.BODY].part is one line of JSON followed by
raw little-endian arrays. godot/pack.gd turns them into Godot resources with
distance levels. Colours and relief go to library/textures as WebP.

Which capture gives which part is in library.json.
"""
import sys
from bake import *
from scipy.spatial import cKDTree
from rig import *
from fit import nearest
OUT = ROOT+'library/'
LIST = json.load(open(os.path.join(HERE, 'library.json')))


def write(name, head, arrays):
    os.makedirs(OUT+'raw', exist_ok=True); rows, blob, at = [], [], 0
    for k, a in arrays.items():
        a = np.ascontiguousarray(a); assert a.dtype in (np.float32, np.int32, np.uint8), (k, a.dtype); b = a.tobytes()
        rows.append(dict(name=k, type=str(a.dtype), shape=list(a.shape), at=at, bytes=len(b))); blob.append(b); at += len(b)
    with open(OUT+f'raw/{name}.part', 'wb') as f: f.write((json.dumps({**head, 'arrays': rows})+'\n').encode()); f.writelines(blob)
    print(name, '%.1f MB' % (at/1e6))


def surface(V, Fv, N, uv, Fu, W, extra=None, limit=4):
    """Split corners by texture coordinate, Godot's winding (clockwise) and v downwards. Returns arrays and the source vertex of each."""
    c = np.stack([Fv.ravel(), Fu.ravel()], 1); u, i = np.unique(c, axis=0, return_inverse=True); i = i.ravel().reshape(-1, 3); a, b = u.T
    tg = tangents(V, N, Fv, uv, Fu)[b]; o = np.argsort(-W[a], 1)[:, :limit]; w = np.take_along_axis(W[a], o, 1); lost = 1-w.sum(1); w[w < .004] = 0; w /= w.sum(1, keepdims=True); o[w == 0] = 0
    out = dict(V=V[a].astype(np.float32), N=N[a].astype(np.float32), tangent=tg.astype(np.float32), uv=np.stack([uv[b, 0], 1-uv[b, 1]], 1).astype(np.float32),
               index=i[:, ::-1].astype(np.int32), bones=o.astype(np.int32), weights=w.astype(np.float32))
    if extra is not None: out['color'] = extra[a].astype(np.float32)
    return out, a, lost


def picture(src, name, size=4096, normal=False, quality=92, tint=None):
    im = Image.open(src); im = im.convert('RGBA' if im.mode == 'RGBA' else 'RGB'); os.makedirs(OUT+'textures', exist_ok=True)
    if max(im.size) > size: im = im.resize((size, size), Image.LANCZOS)
    im.save(OUT+f'textures/{name}.webp', quality=quality, method=4)


# --- expressions -------------------------------------------------------------
SHAPES = {'blink_l': {12: 1.}, 'blink_r': {13: 1.}, 'jaw': {24: .5}, 'smile': {32: .5, 33: .5}, 'purse': {27: .6}}


def shapes(W, X, eyes):
    """Expression shapes of the shared model, as moves of this head in the rest pose."""
    import torch; from mhr import MHR
    T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32); keep = np.array([any(k in n for k in ('scale', 'length', 'width')) for n in MHR_PARAMETERS])
    m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); out = {}
    with torch.no_grad():
        run = lambda ex: m(T(W['idc']), T(W['pose']*keep), T(ex), False)[0][0].numpy().astype(float)/100
        base = run(W['ex'])
        for name, mix in SHAPES.items():
            ex = W['ex'].copy()
            for k, v in mix.items(): ex[0, k] += v
            out[name] = run(ex)-base
    return out


def close(X, move, c, up, low, r=.01262):
    """Scale a lid move until upper and lower rim meet, sliding over the ball."""
    best = None
    for k in np.linspace(.5, 1.8, 40):
        P = X+move*k; gap = np.abs(P[up][:, 1].mean()-X[low][:, 1].mean()); best = min(best, (gap, k)) if best else (gap, k)
    P = X+move*best[1]; d = P-c; n = np.linalg.norm(d, axis=1); near = (np.linalg.norm(move, axis=1) > 1e-5) & (n < r) & (d[:, 2] > 0); P[near] = c+d[near]/n[near, None]*r
    print('  lid gap left, mm %.2f at %.2f' % (best[0]*1000, best[1])); return P-X


def lashes(X, eyes, caps, moves):
    """Two rows of cards on the lid rims, with the lid's own moves."""
    V, F, U, N, src, o = [], [], [], [], [], 0
    for s in 'rl':
        ring = caps['loop_'+s]; L = X[ring]; c = eyes[s]; a, b = L[:, 0].argmin(), L[:, 0].argmax(); n = len(L); k = (b-a) % n; r1 = np.arange(a, a+k+1) % n; r2 = np.arange(b, b+n-k+1) % n
        up, lo = (r1, r2[::-1]) if L[r1][:, 1].mean() > L[r2][:, 1].mean() else (r2[::-1], r1)
        for run, ln, row, sg in ((up, .0075, 0, 1), (lo, .0038, 1, -1)):
            p = L[run]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t /= t[-1]; q = np.linspace(.06, .97, 26) if s == 'r' else np.linspace(.03, .94, 26)
            who = ring[run][np.abs(t[:, None]-q[None]).argmin(0)]; p = np.stack([np.interp(q, t, p[:, j]) for j in range(3)], 1)
            outer = (q if s == 'l' else 1-q)[:, None]; d = p-c; d /= np.linalg.norm(d, axis=1, keepdims=True); side = np.array([1. if s == 'l' else -1, 0, 0]); l = ln*np.interp(outer[:, 0], [0, .35, .85, 1], [.45, .8, 1.1, .9])[:, None]
            d1 = d+np.array([0, -.35*sg, 0])+side*(outer-.45)*.7; d2 = d*.45+np.array([0, sg, 0])+side*(outer-.45)*.9; d1 /= np.linalg.norm(d1, axis=1, keepdims=True); d2 /= np.linalg.norm(d2, axis=1, keepdims=True)
            p0 = p+d*.0002; p1 = p0+d1*l*.5; p2 = p1+(d1*.45+d2*.55)*l*.35; p3 = p2+d2*l*.3
            for g, v in zip((p0, p1, p2, p3), (0, .45, .75, 1)): V.append(g); N.append(d); src.append(who); U.append(np.stack([np.linspace(0, 1, 26), np.full(26, 1-(row+.02+v*.96)/2)], 1))
            for a_ in range(3):
                for i in range(25): A = o+a_*26+i; F += [[A, A+26, A+1], [A+1, A+26, A+27]]
            o += 104
    src = np.concatenate(src); return np.vstack(V), np.array(F), np.vstack(N), np.vstack(U), {k: m[src] for k, m in moves.items()}


def bodies():
    q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; caps = np.load('data/mhr_eyes.npz')
    for name, key in LIST['bodies'].items():
        R = ROOT+key+'/'; r = np.load(R+'rest.npz', allow_pickle=True); X, F, part, B, J = r['X'], r['F'], r['part'], r['B'], r['J']; N = normals(X, F)
        W = dict(np.load(R+'wrap.npz', allow_pickle=True)); Z = np.load(R+'head_raw.npz'); ab = Z['ab']; cap = np.r_[caps['cap_r'], caps['cap_l']]
        move = shapes(W, X, J); eyes = {'l': J[NAMES.index('LeftEye')], 'r': J[NAMES.index('RightEye')]}
        for s in 'lr':
            ring = caps['loop_'+s]; L = X[ring]; lo, hi = L[:, 0].min(), L[:, 0].max(); mid = np.abs(L[:, 0]-(lo+hi)/2) < (hi-lo)*.3; high = L[:, 1] > L[:, 1].mean()
            move['blink_'+s] = close(X, move['blink_'+s], eyes[s], ring[mid & high], ring[mid & ~high])
        surf = {}; hf = np.setdiff1d(Z['ff'], cap); rest = np.setdiff1d(np.arange(len(F)), np.r_[Z['ff'], cap])
        surf['head'] = surface(X, F[hf], N, (uv-ab[:2])/(ab[2:]-ab[:2]), uf[hf], B); surf['body'] = surface(X, F[rest], N, uv, uf[rest], B)
        ev = [r[f'eye_{s}/{k}'] for s in 'lr' for k in ('V', 'F', 'N', 'uv', 'W')]; n = len(ev[0]); EF = np.vstack([ev[1], ev[6]+n])
        surf['eyes'] = surface(np.vstack([ev[0], ev[5]]), EF, np.vstack([ev[2], ev[7]]), np.vstack([ev[3], ev[8]]), EF, np.vstack([ev[4], ev[9]]))
        V, LF, LN, LU, lm = lashes(X, eyes, caps, move); w = np.zeros((len(V), len(NAMES))); w[:, NAMES.index('Head')] = 1; surf['lashes'] = surface(V, LF, LN, LU, LF, w, np.tile([.8, .06, 0, 0], (len(V), 1)))
        arrays = {}
        for s, (a, src, lost) in surf.items():
            for k, v in a.items(): arrays[s+'/'+k] = v
            if s in ('head', 'body'): arrays[s+'/ids'] = src.astype(np.int32)
            if s in ('head', 'lashes'):
                for k in SHAPES: arrays[f'{s}/shape/{k}'] = (move if s == 'head' else lm)[k][src].astype(np.float32)
            print(' ', name, s, 'tris', len(a['index']), 'weight left out by four bones: mean %.4f, worst %.2f' % (lost.mean(), lost.max()))
        head = dict(kind='body', name=name, bones=NAMES, parents=PARENT.tolist(), at=J.round(6).tolist(), tips=dict(zip([str(t) for t in r['tip_names']], r['tips'].round(6).tolist())), height=float(X[:, 1].max()),
                    vertices=len(X), surfaces=list(surf), textures={s: f'{name}_{s}' for s in ('head', 'body', 'eyes')}, iris=[.5, .5, 1/.027, .0059])
        write('body.'+name, head, arrays)


def garments():
    for name, g in LIST['garments'].items():
        for body, key in LIST['bodies'].items():
            d = np.load(ROOT+key+f"/worn_{g['from']}_{g['name']}.npz"); a, src, lost = surface(d['V'], d['F'], d['N'], d['uv'], d['F'], d['W'])
            r = np.load(ROOT+key+'/rest.npz', allow_pickle=True)
            write(f'garment.{name}.{body}', dict(kind='garment', name=name, body=body, slot=g['slot'], lift=float(max(0, -d['V'][:, 1].min())) if g['slot'] == 'feet' else 0., surfaces=['cloth'], textures={'cloth': name}, rough=g.get('rough', .85)),
                  {**{'cloth/'+k: v for k, v in a.items()}, 'cover': d['cover'].astype(np.uint8), 'rim': (d['rim']*1000).clip(0, 255).astype(np.uint8)})


def textures():
    for name, key in LIST['bodies'].items():
        for s, maps in (('head', ('albedo', 'normal', 'surface')), ('body', ('albedo', 'normal', 'surface'))):
            for m in maps: picture(ROOT+key+f'/out/{s}_{m}.png', f'{name}_{s}_{m}')
        picture(ROOT+key+'/out/eye_albedo.png', name+'_eyes_albedo')
    picture(ROOT+LIST['bodies'][next(iter(LIST['bodies']))]+'/out/lash_albedo.png', 'lashes_albedo')
    for name, g in LIST['garments'].items():
        R = ROOT+g['from']+'/'+g['name']; picture(R+'.jpg', name+'_albedo'); r = np.asarray(Image.open(R+'_relief.png').convert('RGB')).astype(np.float32); xy = (r[..., :2]-128)/127
        n = np.dstack([xy, np.sqrt(np.clip(1-(xy**2).sum(-1), .1, 1))]); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(((n*.5+.5)*255).round().astype(np.uint8)).save('data/n.png'); picture('data/n.png', name+'_normal'); os.remove('data/n.png')


if __name__ == '__main__':
    for step in sys.argv[1:] or ['bodies', 'garments', 'textures']: globals()[step]()
