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
from fit import nearest, follow, clear
OUT = ROOT+'library/'
LIST = json.load(open(os.path.join(HERE, 'library.json')))


def write(name, head, arrays):
    os.makedirs(OUT+'raw', exist_ok=True); rows, blob, at = [], [], 0
    for k, a in arrays.items():
        a = np.ascontiguousarray(a); assert a.dtype in (np.float32, np.int32, np.uint8), (k, a.dtype); b = a.tobytes()
        rows.append(dict(name=k, type=str(a.dtype), shape=list(a.shape), at=at, bytes=len(b))); blob.append(b); at += len(b)
    line = (json.dumps({**head, 'arrays': rows}, default=lambda x: x.item())+'\n').encode()
    with open(OUT+f'raw/{name}.part', 'wb') as f: f.write(line); f.writelines(blob)
    print(name, '%.1f MB' % (at/1e6))


def surface(V, Fv, N, uv, Fu, W, extra=None, limit=4):
    """Split corners by texture coordinate, Godot's winding (clockwise) and v downwards. Returns arrays and the source vertex of each."""
    c = np.stack([Fv.ravel(), Fu.ravel()], 1); u, i = np.unique(c, axis=0, return_inverse=True); i = i.ravel().reshape(-1, 3); a, b = u.T
    tg = tangents(V, N, Fv, uv, Fu)[b]; o = np.argsort(-W[a], 1)[:, :limit]; w = np.take_along_axis(W[a], o, 1); lost = 1-w.sum(1); w[w < .004] = 0; w /= w.sum(1, keepdims=True); o[w == 0] = 0
    out = dict(V=V[a].astype(np.float32), N=N[a].astype(np.float32), tangent=tg.astype(np.float32), uv=np.stack([uv[b, 0], 1-uv[b, 1]], 1).astype(np.float32),
               index=i[:, ::-1].astype(np.int32), bones=o.astype(np.int32), weights=w.astype(np.float32))
    if extra is not None: out['color'] = extra[a].astype(np.float32)
    return out, a, lost


def picture(src, name, size=4096, quality=92):
    im = Image.open(src); im = im.convert('RGBA' if im.mode == 'RGBA' else 'RGB'); os.makedirs(OUT+'textures', exist_ok=True)
    if max(im.size) > size: im = im.resize((size, size), Image.LANCZOS)
    im.save(OUT+f'textures/{name}.webp', quality=quality, method=4)
    if name.endswith('_albedo'):          # mean luminance in linear light, for dyeing
        a = np.asarray(im.resize((256, 256))).astype(float)/255; w = a[..., 3] if a.shape[2] == 4 else (a[..., :3].sum(-1) > .02).astype(float); f = OUT+'textures/tones.json'
        tones = json.load(open(f)) if os.path.exists(f) else {}; tones[name[:-7]] = round(float(((a[..., :3]**2.2)@[.2126, .7152, .0722]*w).sum()/max(w.sum(), 1e-6)), 4); json.dump(tones, open(f, 'w'), indent=1, sort_keys=True)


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
                    vertices=len(X), surfaces=list(surf), textures={**{s: f'{name}_{s}' for s in ('head', 'body', 'eyes')}, 'lashes': 'lashes'}, measures={**measures(X, F, N, part, B, J, uv, uf, Z, settings(key)), **sitting(X, part, B, J)}, iris=[.5, .5, 1/.027, .0059])
        print(' ', head['measures']); write('body.'+name, head, arrays)


def spread(P, n):
    """n of these points, as far from one another as they get."""
    k = [int(P[:, 1].argmin())] if len(P) else []; d = np.full(len(P), np.inf)
    while len(k) < min(n, len(P)): d = np.minimum(d, np.linalg.norm(P-P[k[-1]], axis=1)); k.append(int(d.argmax()))
    return k


def measures(X, F, N, part, B, J, uv, uf, Z, mk):
    """What contacts need to know about a body, in the rest pose."""
    ab = Z['ab']; ff = Z['ff']; u = np.zeros((len(X), 2)); u[F[ff].ravel()] = (uv[uf[ff].ravel()]-ab[:2])/(ab[2:]-ab[:2]); u[:, 1] = 1-u[:, 1]
    a, b, c, d = mk['uv_mouth']; on = np.zeros(len(X), bool); on[F[ff].ravel()] = True; m = on & (u[:, 0] > a) & (u[:, 0] < c) & (u[:, 1] > b-.02) & (u[:, 1] < d+.02)
    mid = np.median(X[m, 0]); m &= np.abs(X[m, 0].mean()*0+X[:, 0]-mid) < .006; lips = X[m]; lips = lips[lips[:, 2] > np.quantile(lips[:, 2], .75)].mean(0)
    h, k = J[NAMES.index('LeftUpperLeg')], J[NAMES.index('LeftLowerLeg')]; leg = X[np.isin(part, ['leg', 'trunk']) & (X[:, 0] > .02)]; t = (leg-h)@(k-h)/((k-h)@(k-h)); off = leg-h-t[:, None]*(k-h); front = off[:, 2] > .6*np.linalg.norm(off, axis=1)
    thigh = np.polyfit(t[(t > .2) & (t < .9) & front], np.linalg.norm(off, axis=1)[(t > .2) & (t < .9) & front], 1)      # skin above the thigh bone, at the hip and at the knee
    out = {'lips': lips.round(5).tolist(), 'thigh': [float(thigh[1]), float(thigh.sum())]}
    for S in ('Left', 'Right'):
        at = lambda n: J[NAMES.index(S+n)]; h, i, l, k = at('Hand'), at('IndexProximal'), at('LittleProximal'), at('MiddleProximal'); f = k-h; f /= np.linalg.norm(f); s = i-l; n = np.cross(f, s)*(1 if S == 'Left' else -1); n /= np.linalg.norm(n)
        c = (i+l+k)/3*.75+h*.25; p = X[part == 'hand']-c; off = (p@n)[np.linalg.norm(p-(p@n)[:, None]*n, axis=1) < .02].max()       # skin of the palm, out from the bones
        sole = X[(part == 'foot') & (X[:, 0]*(1 if S == 'Left' else -1) > 0) & (X[:, 1] < .012)]
        lead, sure = B.argmax(1), B.max(1); skin = {}
        for b, more in [('Hand', ['LittleMetacarpal']), ('ThumbMetacarpal', ['ThumbTwist']), ('ThumbProximal', []), ('ThumbDistal', [])]+[(f+k, []) for f in ('Index', 'Middle', 'Ring', 'Little') for k in ('Proximal', 'Intermediate', 'Distal')]:
            q = X[np.isin(lead, [NAMES.index(S+x) for x in [b]+more])]; q = q[(q-c)@n > 0] if b == 'Hand' else q; skin[b] = q[spread(q, 60 if b == 'Hand' else 26)].round(5).tolist()
        toe = X[(lead == NAMES.index(S+'Toes')) & (X[:, 1] < .015)]
        out[S] = {'skin': skin, 'toe': [float(np.median(toe[:, 0])), 0., float(toe[:, 2].max()-.008)], 'palm': n.round(5).tolist(), 'depth': float(off), 'heel': [float(sole[sole[:, 2] < np.quantile(sole[:, 2], .1), 0].mean()), 0., float(sole[:, 2].min()+.02)], 'ball': [float(sole[sole[:, 2] > np.quantile(sole[:, 2], .7), 0].mean()), 0., float(sole[:, 2].max()-.05)]}
    return out


def sitting(X, part, B, J):
    """From the hips' joint down to the seat, and back to the backrest, in the captured sitting pose."""
    line, blob = open(OUT+'raw/clip.f.Sit.part', 'rb').read().split(b'\n', 1); h = json.loads(line); a = {r['name']: np.frombuffer(blob, r['type'], count=r['bytes']//4 if r['type'] != 'uint8' else r['bytes'], offset=r['at']).reshape(r['shape']) for r in h['arrays']}
    q, G = dict(zip(h['tracks'], a['q'][0])), []
    for i, n in enumerate(NAMES):
        L = quat(q[n][None])[0] if n in q else np.eye(3); G.append(L if PARENT[i] < 0 else G[PARENT[i]]@L)
    P = [J[0]]
    for i in range(1, len(NAMES)): P.append(P[PARENT[i]]+G[PARENT[i]]@(J[i]-J[PARENT[i]]))
    M = np.concatenate([np.array(G), (np.array(P)-np.einsum('jab,jb->ja', np.array(G), J))[..., None]], 2); V = pose(X, B, M)[0]-P[0]
    k = np.isin(part, ['trunk', 'leg']) & (np.abs(V[:, 2]) < .12) & (np.abs(V[:, 0]) < .2) & (V[:, 1] < 0); low = np.quantile(V[k, 1], .002); back = V[(part == 'trunk') & (np.abs(V[:, 1]-.12) < .06), 2].min()
    q = np.where(np.isin(part, ['trunk', 'leg']) & (np.abs(V[:, 2]) < .13) & (np.abs(V[:, 0]) < .2) & (V[:, 1] < low+.07))[0]; q = q[spread(V[q], 90)]; o = np.argsort(-B[q], 1)[:, :2]; w = np.take_along_axis(B[q], o, 1); w /= w.sum(1, keepdims=True)
    return {'seat': float(-low), 'back': float(-back), 'sits': [[*X[i].round(5).tolist(), NAMES[a[0]], round(float(c[0]), 3), NAMES[a[1]]] for i, a, c in zip(q, o, w)]}


def band(d, path):
    """Cloth nobody saw above a waistband: made up so a loose top shows no gap, left off under a tucked one."""
    G = np.asarray(Image.open(path+'_relief.png').convert('RGB'))[..., 2]; h, w = G.shape; u = d['uv']; seen = cv2.erode(G, np.ones((5, 5), np.uint8))[((1-u[:, 1])*h).astype(int).clip(0, h-1), (u[:, 0]*w).astype(int).clip(0, w-1)] > 127
    V = d['V']; c = V[V[:, 1] > np.quantile(V[:, 1], .9)].mean(0); a = np.arctan2(V[:, 0]-c[0], V[:, 2]-c[2]); up = V[:, 1] > V[:, 1].max()-.16; bins = np.linspace(-np.pi, np.pi, 49); mid = (bins[1:]+bins[:-1])/2; t = np.array([np.quantile(V[k, 1], .97) if (k := up & seen & (a >= lo) & (a < hi)).sum() > 3 else np.nan for lo, hi in zip(bins, bins[1:])]); ok = np.isfinite(t)
    t = np.interp(mid, mid[ok], t[ok], period=2*np.pi); t = np.convolve(np.r_[t[-3:], t, t[:3]], np.ones(7)/7, 'valid'); return up & ~seen & (V[:, 1] > np.interp(a, mid, t, period=2*np.pi)-.002)


def under(d, r):
    """How thick the cloth lies on the seat: from the skin of the buttocks out."""
    X, n, J = r['X'], normals(r['X'], r['F']), r['J']; h = J[NAMES.index('LeftUpperLeg')][1]; k = np.isin(r['part'], ['trunk', 'leg']) & (n[:, 2] < -.3) & (np.abs(X[:, 1]-h+.06) < .07)
    f, i, w, c = nearest(X[k], d['V'], d['F']); return float(np.quantile(f, .3))


def garments():
    for name, g in LIST['garments'].items():
        for body, key in LIST['bodies'].items():
            d = np.load(ROOT+key+f"/worn_{g['from']}_{g['name']}.npz"); a, src, lost = surface(d['V'], d['F'], d['N'], d['uv'], d['F'], d['W'])
            r = np.load(ROOT+key+'/rest.npz', allow_pickle=True); X, n = r['X'], normals(r['X'], r['F']); k = np.where(np.isin(r['part'], g.get('parts') or settings(g['from'])['garments'][g['name']]['parts']))[0]
            dd, ii = cKDTree(X[k]).query(d['V'], k=12); on = k[ii[np.arange(len(ii)), (dd+.05*(1-np.einsum('pkj,pj->pk', n[k][ii], d['N']))).argmin(1)]]       # the skin each point lies over
            write(f'garment.{name}.{body}', dict(kind='garment', name=name, body=body, slot=g['slot'], lift=float(max(0, -d['V'][:, 1].min())) if g['slot'] == 'feet' else 0., under=under(d, r) if g['slot'] == 'legs' else 0., surfaces=['cloth'], textures={'cloth': name}, rough=g.get('rough', .85)),
                  {**{'cloth/'+k: v for k, v in a.items()}, **({'cloth/extra': band(d, ROOT+g['from']+'/'+g['name'])[src].astype(np.uint8)} if g['slot'] == 'legs' else {}), 'cloth/ids': on[src].astype(np.int32), 'cover': d['cover'].astype(np.uint8), 'rim': (d['rim']*1000).clip(0, 255).astype(np.uint8)})


def strips(d, few):
    """The hair ribbons as they were made, or a lighter set: every other row, no middle, wider."""
    n = d['rows']; at = np.r_[0, np.cumsum(3*n)][:-1]; V, N, U, W, C = (d['hair/'+k] for k in ('V', 'N', 'uv', 'W', 'C')); who, F, o = [], [], 0; wide = []
    for k, a in zip(n, at):
        rows = np.arange(k)
        if few:         # more rows where the hair bends
            c = d['hair/V'][a+k:a+2*k]; b = np.r_[0, np.linalg.norm(c[2:]-2*c[1:-1]+c[:-2], axis=1), 0]; b = np.cumsum(b/max(b.max(), 1e-9)+.25); rows = np.unique(np.interp(np.linspace(b[0], b[-1], max(round(k*.5), 3)), b, rows).round().astype(int))
        m = len(rows)
        for c in ((0, 1, 2) if not few else (0, 2)): who.append(a+c*k+rows); wide.append(np.full(m, c-1))
        for c in range(2 if not few else 1):
            i = o+c*m+np.arange(m-1); F += [np.stack([i, i+m, i+1], 1), np.stack([i+m, i+m+1, i+1], 1)]
        o += m*(2 if few else 3)
    who = np.concatenate(who); return V[who], np.vstack(F), N[who], U[who], W[who], C[who]


def hair():
    """Every hairstyle on every head: a cap that carries the colour, and ribbons over it."""
    bod = {b: np.load(ROOT+k+'/rest.npz', allow_pickle=True) for b, k in LIST['bodies'].items()}
    for name, owner in LIST['hair'].items():
        d = dict(np.load(ROOT+owner+'/hair_rest.npz')); a = next(bod[b] for b, k in LIST['bodies'].items() if k == owner)
        for body, key in LIST['bodies'].items():
            b = bod[body]; arrays = {}; hd = np.isin(a['part'], ['head', 'neck', 'trunk'])
            for id, (V, F, N, U, W, C) in {'cap': tuple(d['hairbase/'+k] for k in ('V', 'F', 'N', 'uv', 'W', 'C')), 'ribbons': strips(d, False), 'few': strips(d, True)}.items():
                if key != owner:
                    V = follow(V, a['B'][hd], W, a['X'][hd], b['X'][hd]); f, i, w, c = nearest(V, b['X'], b['F']); n = (normals(b['X'], b['F'])[b['F'][i]]*w[..., None]).sum(1); up = ((V-c)*n).sum(1); low = V[:, 1] < b['J'][NAMES.index('Neck')][1]
                    if id == 'cap':
                        V, left = clear(V, F, b['X'], b['F'], np.where(low, .012, .0015)); print(name, '->', body, 'cap left inside mm %.1f' % (left*1000)); N = normals(V, F)
                    else: V = V+n*np.maximum(np.where(low, .014, .002)-up, 0)[:, None]*(f < .05)[:, None]
                s, _, _ = surface(V, F, N, U, F, W, np.stack([C, C*0+.06, C*0, C*0], 1)); arrays.update({f'{id}/{k}': v for k, v in s.items()})
            write(f'hair.{name}.{body}', dict(kind='hair', name=name, body=body, surfaces=['cap', 'ribbons'], textures={'cap': name+'_cap', 'ribbons': name+'_ribbons'}), arrays)


def hair_textures():
    for name, key in LIST['hair'].items():
        R = ROOT+key+'/out/'; picture(R+'hair_albedo.png', name+'_ribbons_albedo'); picture(R+'hairbase_albedo.png', name+'_cap_albedo'); picture(R+'hairbase_flow.png', name+'_cap_flow', 1024)
        for m in ('surface', 'flow'): picture(R+f'hair_{m}.png', f'{name}_ribbons_{m}', quality=100)
        picture(R+'hair_surface.png', name+'_cap_surface', quality=100)


def textures():
    hair_textures()
    for name, key in LIST['bodies'].items():
        for s, maps in (('head', ('albedo', 'normal', 'surface')), ('body', ('albedo', 'normal', 'surface'))):
            for m in maps: picture(ROOT+key+f'/out/{s}_{m}.png', f'{name}_{s}_{m}')
        picture(ROOT+key+'/out/eye_albedo.png', name+'_eyes_albedo')
    picture(ROOT+LIST['bodies'][next(iter(LIST['bodies']))]+'/out/lash_albedo.png', 'lashes_albedo')
    for name, g in LIST['garments'].items():
        R = ROOT+g['from']+'/'+g['name']; picture(R+'.jpg', name+'_albedo'); r = np.asarray(Image.open(R+'_relief.png').convert('RGB')).astype(np.float32); xy = (r[..., :2]-128)/127
        n = np.dstack([xy, np.sqrt(np.clip(1-(xy**2).sum(-1), .1, 1))]); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(((n*.5+.5)*255).round().astype(np.uint8)).save('data/n.png'); picture('data/n.png', name+'_normal'); os.remove('data/n.png')


if __name__ == '__main__':
    for step in sys.argv[1:] or ['bodies', 'garments', 'hair', 'textures']: globals()[step]()
