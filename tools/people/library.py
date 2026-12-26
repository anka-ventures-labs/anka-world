"""Write everything a game can pick from as plain parts: python library.py [bodies|fit|garments|hair|textures|plain ...]

`fit` puts the garments of donors (people who only lend clothes, see donor.py)
on every body. `plain` makes the grey copy of a cloth's colour that dyes use.

$ATUM_HUMANS/library/raw/KIND.NAME[.BODY].part is one line of JSON followed by
raw little-endian arrays. godot/pack.gd turns them into Godot resources with
distance levels. Colours and relief go to library/textures as WebP.

Which capture gives which part is in library.json.
"""
import sys
from bake import *
from scipy.spatial import cKDTree
from rig import *
from fit import tuck, belted, nearest, follow, clear, standoff, closed, depth
from refit import covered
from strands import buried, close, eased, height, over
import mouth
from cloth import cut, hem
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


SKIN = (1.055, .968, .925)          # what a film-like tone curve (AgX) takes out of the colour of skin, given back: drawn beside their pictures light and dark people came out alike 4 % short of red, with 6 % too much green and 11 % too much blue


def picture(src, name, size=4096, quality=92, times=None):
    im = Image.open(src); im = im.convert('RGBA' if im.mode == 'RGBA' else 'RGB')
    if times: im = Image.merge('RGB', [c.point([min(255, round(i*k)) for i in range(256)]) for c, k in zip(im.convert('RGB').split(), times)])
    os.makedirs(OUT+'textures', exist_ok=True)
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


def lashes(X, eyes, caps, moves, size=1.):
    """Two rows of cards on the lid rims, with the lid's own moves. size: shorter for somebody with short lashes."""
    V, F, U, N, src, o = [], [], [], [], [], 0
    for s in 'rl':
        ring = caps['loop_'+s]; L = X[ring]; c = eyes[s]; a, b = L[:, 0].argmin(), L[:, 0].argmax(); n = len(L); k = (b-a) % n; r1 = np.arange(a, a+k+1) % n; r2 = np.arange(b, b+n-k+1) % n
        up, lo = (r1, r2[::-1]) if L[r1][:, 1].mean() > L[r2][:, 1].mean() else (r2[::-1], r1)
        for run, ln, row, sg in ((up, .0075*size, 0, 1), (lo, .0030*size, 1, -1)):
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


def bearing_of(key):
    """How that person holds themselves, out of bearing.py, or nothing: then they stand as whoever was captured."""
    p = ROOT+key+'/bearing.json'; return {'bearing': json.load(open(p))} if os.path.exists(p) else {}


def lids_of(key):
    """How far down that person's lids rest, 0 to 1 of a blink, as features.py found it on the finished face."""
    p = ROOT+key+'/lids.json'; return {'lids': json.load(open(p))} if os.path.exists(p) else {}


def iris_of(key):
    """Radius of the iris on that person's eye_albedo, metres."""
    p = ROOT+key+'/face_fit.npz'
    if not os.path.exists(p): return .0059
    Z = np.load(p); from picture import iris_radius; return round(iris_radius(Z), 5) if 'marks' in Z and 's0' in Z else .0059


def corners(X, caps, eyes, rows=5):
    """The tissue between an eyeball and the corners of its lids: a ball does not reach into a corner, and without this one looks past it into the dark. From the rim of the lids a cone goes back into the ball.
    Coloured by the two outer corners of iris.py's picture, a white in deep shade and, next to the nose, pink. Returns points, triangles and places on that picture."""
    V, F, U = [], [], []
    for s in 'lr':
        ring = X[caps['loop_'+s]]; n = len(ring); to = eyes[s]-np.array([0, 0, .0030]); t = np.linspace(0, 1, rows)[:, None, None]; out = ring+(ring-ring.mean(0))*[.02, .02, 0]-[0, 0, .0004]; P = (out*(1-t)+to*t).reshape(-1, 3); i = np.arange((rows-1)*n); j = i-i % n+(i+1) % n; f = np.r_[np.c_[i, j, i+n], np.c_[j, j+n, i+n]]
        if normals(P, f)[:n, 2].mean() < 0: f = f[:, ::-1]
        F.append(f+sum(len(v) for v in V)); V.append(P); a = np.abs(ring[:, 0]); by = np.clip((.17-(a-a.min())/np.ptp(a))/.06, 0, 1); U.append(np.tile(np.c_[.02+.96*by, np.full(n, .02)], (rows, 1)))
    return np.vstack(V), np.vstack(F), np.vstack(U)


def bodies():
    q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; caps = np.load('data/mhr_eyes.npz')
    for name, key in whom(LIST['bodies']).items():
        R = ROOT+key+'/'; r = np.load(R+'rest.npz', allow_pickle=True); X, F, part, B, J = r['X'], r['F'], r['part'], r['B'], r['J']; N = normals(X, F)
        W = dict(np.load(R+'wrap.npz', allow_pickle=True)); Z = np.load(R+'head_raw.npz'); ab = Z['ab']; cap = np.r_[caps['cap_r'], caps['cap_l']]
        move = shapes(W, X, J); ball = lambda V: np.linalg.lstsq(np.c_[2*V, np.ones(len(V))], (V**2).sum(1), rcond=None)[0][:3]; eyes = {s: ball(r[f'eye_{s}/V'][60:]) for s in 'lr'}; print('  joint to middle of the eyeball, mm', [round(float(np.linalg.norm(eyes[s]-J[NAMES.index(n)])*1000), 1) for s, n in (('l', 'LeftEye'), ('r', 'RightEye'))])
        for s in 'lr':
            move['blink_'+s] = close(X, move['blink_'+s], eyes[s], np.delete(F, cap, 0), caps['loop_'+s])
        for s in 'lr':          # skin inside the fold of an open eye looks backwards. Nobody sees it there, and halfway down it must not be lit from behind
            M = normals(X+move['blink_'+s], F); k = np.clip((.5-(M*N).sum(1))/.6, 0, 1)*(np.linalg.norm(move['blink_'+s], axis=1) > 1e-4); N = N+(M-N)*k[:, None]; N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-12
        gone, inner = mouth.build(X, F, {k: move[k] for k in ('jaw', 'smile', 'purse')}, settings(key)['teeth']['show']); cap = np.r_[cap, gone]
        surf = {}; hf = np.setdiff1d(Z['ff'], cap); rest = np.setdiff1d(np.arange(len(F)), np.r_[Z['ff'], cap])
        surf['head'] = surface(X, F[hf], N, (uv-ab[:2])/(ab[2:]-ab[:2]), uf[hf], B); surf['body'] = surface(X, F[rest], N, uv, uf[rest], B)
        ev = [r[f'eye_{s}/{k}'] for s in 'lr' for k in ('V', 'F', 'N', 'uv', 'W')]; n = len(ev[0]); EF = np.vstack([ev[1], ev[6]+n])
        cv, cf, cu = corners(X, caps, eyes); cw = np.zeros((len(cv), len(NAMES))); cw[:, NAMES.index('Head')] = 1; EF = np.vstack([EF, cf+n+len(ev[5])])
        surf['eyes'] = surface(np.vstack([ev[0], ev[5], cv]), EF, np.vstack([ev[2], ev[7], normals(cv, cf)]), np.vstack([ev[3], ev[8], cu]), EF, np.vstack([ev[4], ev[9], cw]))
        V, LF, LN, LU, lm = lashes(X, eyes, caps, move, settings(key).get('lash', 1.)); w = np.zeros((len(V), len(NAMES))); w[:, NAMES.index('Head')] = 1; surf['lashes'] = surface(V, LF, LN, LU, LF, w, np.tile([.8, .06, 0, 0], (len(V), 1)))
        o = np.cumsum([0]+[len(q['V']) for q in inner.values()]); V, MF, U, dp = np.vstack([q['V'] for q in inner.values()]), np.vstack([q['F']+i for q, i in zip(inner.values(), o)]), np.vstack([q['uv'] for q in inner.values()]), np.concatenate([q['depth'] for q in inner.values()])
        mm = {k: np.vstack([q['shape'][k] for q in inner.values()]) if k in ('jaw', 'smile', 'purse') else V*0 for k in SHAPES}; w = np.zeros((len(V), len(NAMES))); w[:, NAMES.index('Head')] = 1; light = np.concatenate([np.full(len(q['V']), l) for q, l in zip(inner.values(), (.62, .55, .42, .36, .8, .05))])*(1-dp)**np.concatenate([np.full(len(q['V']), .9 if k == 'tongue' else 1.7) for k, q in inner.items()])+.01
        surf['mouth'] = surface(V, MF, normals(V, MF), np.c_[U[:, 0], 1-U[:, 1]], MF, w, np.stack([np.minimum(light, 1), np.full(len(V), .1), V[:, 0]*0, V[:, 0]*0], 1))          # COLOR.r: how much light finds its way in between the lips
        arrays = {}
        for s, (a, src, lost) in surf.items():
            for k, v in a.items(): arrays[s+'/'+k] = v
            if s in ('head', 'body'): arrays[s+'/ids'] = src.astype(np.int32)
            if s in ('head', 'lashes', 'mouth'):
                for k in SHAPES: arrays[f'{s}/shape/{k}'] = {'head': move, 'lashes': lm, 'mouth': mm}[s][k][src].astype(np.float32)
            print(' ', name, s, 'tris', len(a['index']), 'weight left out by four bones: mean %.4f, worst %.2f' % (lost.mean(), lost.max()))
        head = dict(kind='body', name=name, bones=NAMES, parents=PARENT.tolist(), at=J.round(6).tolist(), tips=dict(zip([str(t) for t in r['tip_names']], r['tips'].round(6).tolist())), height=float(X[:, 1].max()),
                    vertices=len(X), surfaces=list(surf), textures={**{s: f'{name}_{s}' for s in ('head', 'body', 'eyes', 'mouth')}, 'lashes': 'lashes'}, measures={**measures(X, F, N, part, B, J, uv, uf, Z, settings(key)), **sitting(X, part, B, J), **bearing_of(key), **lids_of(key)}, iris=[.5, .5, 1/.027, iris_of(key)])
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
    """Metres above the line where the captured trousers end, for every vertex. What is above it was made up so that a
    loose top shows no gap. The line is smooth: what was seen ends raggedly, and a ragged cut looks torn."""
    G = np.asarray(Image.open(path+'_relief.png').convert('RGB'))[..., 2]; h, w = G.shape; u = d['uv']; seen = cv2.erode(G, np.ones((5, 5), np.uint8))[((1-u[:, 1])*h).astype(int).clip(0, h-1), (u[:, 0]*w).astype(int).clip(0, w-1)] > 127
    V = d['V']; c = V[V[:, 1] > np.quantile(V[:, 1], .9)].mean(0); a = np.arctan2(V[:, 0]-c[0], V[:, 2]-c[2]); bins = np.linspace(-np.pi, np.pi, 49); mid = (bins[1:]+bins[:-1])/2
    for reach in (.16, .24, .32, .4):       # a long shirt can hide the trousers down to the thighs
        up = V[:, 1] > V[:, 1].max()-reach; t = np.array([np.quantile(V[k, 1], .97) if (k := up & seen & (a >= lo) & (a < hi)).sum() > 3 else np.nan for lo, hi in zip(bins, bins[1:])]); ok = np.isfinite(t)
        if ok.sum() >= 30: break
    t = np.interp(mid, mid[ok], t[ok], period=2*np.pi); t = np.convolve(np.r_[t[-3:], t, t[:3]], np.ones(7)/7, 'valid'); return V[:, 1]-np.interp(a, mid, t, period=2*np.pi)+.002


def under(d, r):
    """How thick the cloth lies on the seat: from the skin of the buttocks out."""
    X, n, J = r['X'], normals(r['X'], r['F']), r['J']; h = J[NAMES.index('LeftUpperLeg')][1]; k = np.isin(r['part'], ['trunk', 'leg']) & (n[:, 2] < -.3) & (np.abs(X[:, 1]-h+.06) < .07)
    f, i, w, c = nearest(X[k], d['V'], d['F']); return float(np.quantile(f, .3))


MADE = ('sewn', 'hung', 'shod')          # not captured: sewn.py, drape.py and shoes.py put these on everybody themselves
THICK = {'under': .0012, 'top': .0016, 'legs': .002, 'over': .003}         # metres of cloth, where it ends


def fit():
    """Donors' clothes on every body. What our own people wore is done by refit.py."""
    from refit import fitted, person
    done = set()
    for g in LIST['garments'].values():
        if g['from'] in MADE or person(g['from']) or (g['from'], g['name']) in done: continue
        done.add((g['from'], g['name']))
        for key in whom(LIST['bodies']).values(): print(g['from'], g['name'], '->', key, 'hides', int(fitted(g['from'], g['name'], key)[-1].sum()))


def garments():
    for body, key in whom(LIST['bodies']).items():
        mine = {name: g for name, g in LIST['garments'].items() if body in g.get('for', [body])}          # some are made for one person only
        r = np.load(ROOT+key+'/rest.npz', allow_pickle=True); X, F, n = r['X'], r['F'], normals(r['X'], r['F']); worn = {name: dict(np.load(ROOT+key+f"/worn_{g['from']}_{g['name']}.npz")) for name, g in mine.items()}
        off = {name: standoff(worn[name]['V'], X, F, np.isin(r['part'], ['trunk', 'leg', 'arm', 'neck'])) for name, g in mine.items() if g['slot'] in ('legs', 'top', 'under')}
        for name, g in mine.items():
            d = worn[name]
            if 'tucked' in g:               # the same shirt, inside the trousers
                h = r['J'][NAMES.index('Hips')][1]; up = g.get('rise', {}).get(body, 0); V, f = tuck(d['V'], d['F'], d['W'], X, F, NAMES, h+g['tucked'][0]+up, h+g['tucked'][1]+up); q, T = cut(np.hstack([V, d['N'], d['uv'], d['W']]), d['F'], f); d.update(zip(('V', 'N', 'uv', 'W'), np.split(q, [3, 6, 8], 1)), F=T)
                first, back = weld(d['V']); d['N'] = normals(d['V'][first], back[T])[back]; d['cover'], d['rim'] = covered(r, d['V'], T, d['N']); d['cover'] &= np.isin(r['part'], g.get('parts') or settings(g['from'])['garments'][g['name']]['parts'])
            parts = np.isin(r['part'], g.get('parts') or settings(g['from'])['garments'][g['name']]['parts']); k = np.where(parts)[0]; arrays = {}; pieces = {'cloth': d}
            inner = [off[m] for m, o in mine.items() if m in off and (m in g['on'] if 'on' in g else g['slot'] == 'top' and o['slot'] == 'legs')]
            if inner:                       # an outer garment runs outside what may be worn under it
                h = np.max(inner, 0).clip(0, g.get('room', .03)); h = h*np.clip((.13-d['rim'])/.07, 0, 1) if g['slot'] == 'top' else h         # trousers deep under a top are not drawn: only near its hem must it run outside them
                at_ = cKDTree(X).query(d['V'])[1]; V, left = clear(d['V'], d['F'], X, F, np.maximum(h[at_]+.003, .003)); print('  %s %s: room for %.1f mm, moved out by up to %.1f mm, left short %.1f' % (name, body, 1000*np.quantile(h[h > 0], .9), 1000*np.linalg.norm(V-d['V'], axis=1).max(), left*1000))
                first, back = np.unique(np.round(d['V'], 6), axis=0, return_index=True, return_inverse=True)[1:]; back = back.ravel(); d['N'] = normals(V[first], back[d['F']])[back]; d['V'] = V
            if g['slot'] in THICK:          # moving a garment to another body pushes its corners one by one: draw its edges smooth again
                first, back = weld(d['V']); V = hem(d['V'][first], back[d['F']], g.get('hem', 40)); d['V'] = V[back]
                if inner and g['slot'] == 'top': d['V'], left = clear(d['V'], d['F'], X, F, np.maximum(h[at_]+.003, .003)); first, back = weld(d['V']); d['N'] = normals(d['V'][first], back[d['F']])[back]         # smoothing drew it back in
            d['cover'] = closed(d['cover'], F) if g['slot'] != 'bag' else d['cover']; d['rim'] = depth(d['cover'].astype(bool), d['rim'], X)
            if g['slot'] == 'legs' and 'waist' in d:         # a made waistband: cut along its upper edge
                d['V'] = belted(d['V'], d['F'], d['W'], X, F, d['waist'], r['J'][NAMES.index('Hips')][1]+g.get('rise', {}).get(body, settings(g['from'])['garments'][g['name']]['waist'])); first, back = weld(d['V']); d['N'] = normals(d['V'][first], back[d['F']])[back]; q, T = cut(np.hstack([d['V'], d['N'], d['uv'], d['W']]), d['F'], d['waist']); pieces['cloth'] = d = {**d, **dict(zip(('V', 'N', 'uv', 'W'), np.split(q, [3, 6, 8], 1))), 'F': T}
                hit, rim = covered(r, d['V'], d['F'], d['N']); d['cover'] = closed(hit & parts, F); d['rim'] = depth(d['cover'], rim, X)
            elif g['slot'] == 'legs' and g['from'] not in MADE:         # two pieces: what was captured, and the made-up cloth above its waistband
                f = band(d, ROOT+g['from']+'/'+g['name']); wide = np.cumsum([3, 3, 2])
                for id, side in (('cloth', f), ('band', -f)): q, T = cut(np.hstack([d['V'], d['N'], d['uv'], d['W']]), d['F'], side); pieces[id] = dict(zip(('V', 'N', 'uv', 'W'), np.split(q, wide, 1)), F=T)
                low = pieces['cloth']; hit, rim = covered(r, low['V'], low['F'], low['N']); hit = closed(hit & parts, F); rim = depth(hit, rim, X)      # what the captured piece hides by itself
                arrays.update(cover_low=hit.astype(np.uint8), rim_low=(rim*1000).clip(0, 255).astype(np.uint8)); print(' ', name, body, 'hides', int(d['cover'].sum()), 'and without the band', int(hit.sum()))
            for id, p in pieces.items():
                a, src, lost = surface(p['V'], p['F'], p['N'], p['uv'], p['F'], p['W'])
                dd, ii = cKDTree(X[k]).query(p['V'], k=12); on = k[ii[np.arange(len(ii)), (dd+.05*(1-np.einsum('pkj,pj->pk', n[k][ii], p['N']))).argmin(1)]]       # the skin each point lies over
                arrays.update({f'{id}/{k_}': v for k_, v in a.items()}); arrays[id+'/ids'] = on[src].astype(np.int32)
            if g['slot'] == 'bag': arrays.update({'cloth/out': d['out'][src].astype(np.float32), 'cloth/ids': d['on'][src].astype(np.int32)})
            else: arrays['off'] = (standoff(d['V'], X, F, parts, 10 if g['slot'] == 'over' else 0)*4000).clip(0, 255).astype(np.uint8)
            write(f'garment.{name}.{body}', dict(kind='garment', name=name, body=body, slot=g['slot'], lift=float(max(0, -d['V'][:, 1].min())) if g['slot'] == 'feet' else 0., under=under(d, r) if g['slot'] == 'legs' else 0., surfaces=list(pieces), textures={'cloth': g.get('looks', name)}, rough=g.get('rough', .85), **({'budget': g['budget']} if 'budget' in g else {}), thick=g.get('thick', THICK.get(g['slot'], 0.))),
                  {**arrays, 'cover': d['cover'].astype(np.uint8), 'rim': (d['rim']*1000).clip(0, 255).astype(np.uint8)})


def even(g, stripes=False, window=.05, grain=1.):
    """A cloth's own light and dark without the light it was captured in, as a factor about 1 for every texel.
    The slow part of the brightness is measured over the surface, not over the picture, so no chart edge shows.
    With `stripes`, what goes with the hue goes too: a striped shirt becomes a plain one."""
    R = ROOT+g['from']+'/'+g['name']; d = np.load(R+'.npz'); im = np.asarray(Image.open(R+'.jpg').convert('RGB')).astype(np.float32); size = im.shape[0]; s = 1024; T = d['F']
    P, N, _, m = layout(d['V'], d['N'], d['N'], T, d['uv'], T, s); L = np.log(im@np.array([.3, .59, .11], np.float32)+4); hue = (im[..., 2]-im[..., 0])/(im.mean(2)+20)
    small = lambda a: cv2.resize(a, (s, s), interpolation=cv2.INTER_AREA)
    at_ = np.where(m); few = np.arange(len(at_[0]))[::7]; p, q = P[at_][few], N[at_][few]; q /= np.linalg.norm(q, axis=1, keepdims=True)+1e-9; dist, near = cKDTree(p).query(p, k=400, distance_upper_bound=window*2, workers=-1); ok = np.isfinite(dist); near = np.where(ok, near, 0); w = np.exp(-(np.where(ok, dist, 9)/window)**2)*ok*(np.einsum('pkj,pj->pk', q[near], q) > .3)
    def slow(a):
        v = small(a)[at_][few]; g_ = np.zeros((s, s), np.float32); on = g_.copy(); i = at_[0][few], at_[1][few]; g_[i] = (w*v[near]).sum(1)/w.sum(1); on[i] = 1; return cv2.resize(fill(g_, on), (size, size), interpolation=cv2.INTER_LINEAR)
    if stripes:
        hue = cv2.GaussianBlur(hue, (0, 0), 1.5); a, b = (small(x-slow(x))[at_] for x in (hue, L)); k = np.abs(a) > np.quantile(np.abs(a), .3); slope = float(np.median(b[k]/a[k])); print('  light goes with hue by %.2f' % slope); L = L-slope*hue
    D = L-slow(L); D -= np.median(D[cv2.resize(m.astype(np.uint8), (size, size), interpolation=cv2.INTER_NEAREST) > 0]); return np.exp((D*grain).clip(-.7, .35))


def plain():
    """NAME_plain_albedo: what a dye is laid over. See `even`."""
    for name, g in LIST['garments'].items():
        if g['from'] == 'hung' and 'looks' not in g: picture(ROOT+f"hung/{g['name']}_plain.jpg", name+'_plain_albedo')
        if g['from'] in MADE or 'plain' not in g or 'looks' in g: continue
        k = even(g, **g['plain'])
        if 'color' in g: a = (np.array(g['color'], np.float32)*255)*k[..., None]; out = name+'_albedo'          # a garment that is only sold recoloured
        else: a = np.repeat((k*140)[..., None], 3, 2); out = name+'_plain_albedo'
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save('data/p.png'); picture('data/p.png', out, 2048 if 'color' not in g else 4096); os.remove('data/p.png'); print(out, 'grain %.2f' % np.log(k).std())


# Triangles of cards in the game version, and what is left of them as the head gets smaller: the edge length
# Godot compares with a pixel, and the share of the cards. They are in order of importance, so a share is the first ones.
CARDS = {'short': (6400, ((.0032, .5), (.007, .18), (.015, .03))), 'long': (6900, ((.0032, .55), (.007, .25), (.015, .06)))}
GROWN = (24000, ((.0032, .5), (.007, .18), (.015, .03)))          # hair from groom.py
SWINGS = ('long',)          # hair that hangs free, and trails behind a moving head (hair.gd)


def hair():
    """Every hairstyle on every head: a cap with the photographed hair, and cards over it. `few` is the game's share of the cards."""
    bod = {b: np.load(ROOT+k+'/rest.npz', allow_pickle=True) for b, k in LIST['bodies'].items()}
    for name, owner in LIST['hair'].items():
        d = dict(np.load(ROOT+owner+'/hair_rest.npz')); a = np.load(ROOT+owner+'/rest.npz', allow_pickle=True); rows = d['rows']; tri = np.cumsum(2*(rows-1)); ver = np.cumsum(2*rows); most, steps = CARDS.get(name, GROWN); most = settings(owner).get('groom', {}).get('triangles', most)
        swings = name in SWINGS or bool(settings(owner).get('groom', {}).get('hangs'))
        first = lambda n: min(int(np.searchsorted(tri, n, 'right')), len(rows))          # whole cards within n triangles
        k = first(most); trails = 'hair/trail' in d; cards = {q: d['hair/'+q] for q in ('V', 'F', 'N', 'uv', 'W', 'C', 'D')+(('trail',) if trails else ())}; swings = swings or trails; few = {q: v[:tri[k-1]] if q == 'F' else v[:ver[k-1]] for q, v in cards.items()}
        levels = {id: [[e, int(tri[max(first(n*x), 1)-1])] for e, x in steps] for id, n in (('ribbons', tri[-1]), ('few', tri[k-1]))}
        for body, key in whom(LIST['bodies']).items():
            b = bod[body]; arrays = {}; hd = np.isin(a['part'], ['head', 'neck', 'trunk'])
            for id, q in {'cap': {q: d['hairbase/'+q] for q in ('V', 'F', 'N', 'uv', 'W', 'C', 'D')}, 'ribbons': cards, 'few': few}.items():
                V, F, N, U, W, C, D = (q[x] for x in ('V', 'F', 'N', 'uv', 'W', 'C', 'D'))
                own = owner in settings(key).get('captures', [])         # the same head: only what lies on the shoulders has to give way
                if key != owner:
                    V = follow(V, a['B'][hd], W, a['X'][hd], b['X'][hd]); f, i, w, c = nearest(V, b['X'], b['F']); n = (normals(b['X'], b['F'])[b['F'][i]]*w[..., None]).sum(1); up = ((V-c)*n).sum(1); y = b['J'][NAMES.index('Neck')][1]; low = V[:, 1] < (y if own else b['J'][NAMES.index('Head')][1]); room = lambda under, over: np.where(low, under, -.01) if own else np.interp(V[:, 1], [y-.02, y+.06], [under, over])
                    if id == 'cap': keep = buried(V, F, up, low); print('  under the shoulders, faces dropped', int((~keep).sum())); F = F[keep]; used = np.unique(F); V, _ = clear(V, F, b['X'], b['F'], room(.012, .0024)); V = over(V, F, b['X'], b['F'], b['X'][:, 1].max()-.09); left = -min(0, height(V[used], b['X'], b['F'])[0].min()); print(name, '->', body, 'cap left inside mm %.1f' % (left*1000))
                    else: V = eased(V, n*np.maximum(room(.014, .0020)-up, 0)[:, None]*(f < .05)[:, None], rows[:np.searchsorted(ver, len(V))+1])
                swing = np.clip((b['J'][NAMES.index('Head')][1]-.01-V[:, 1])/.34, 0, 1)**1.5 if swings and not trails else q.get('trail', C[:, 0]*0); s, src, _ = surface(V, F, N, U, F, W, np.stack([C[:, 0], C[:, 1], swing, C[:, 0]*0], 1)); t = D[src]-N[src]*(D[src]*N[src]).sum(1, keepdims=True)
                s['tangent'] = np.c_[t/(np.linalg.norm(t, axis=1, keepdims=True)+1e-9), np.ones(len(t))].astype(np.float32); arrays.update({f'{id}/{k_}': v for k_, v in s.items()})
            write(f'hair.{name}.{body}', dict(kind='hair', name=name, body=body, surfaces=['cap', 'ribbons'], levels=levels, swings=swings, loose=.15 if name == 'long' else 1., textures={'cap': name+'_cap', 'ribbons': name+'_ribbons'}), arrays)


def hair_textures():
    for name, key in LIST['hair'].items():
        R = ROOT+key+'/out/'; picture(R+'hair_albedo.png', name+'_ribbons_albedo', quality=95); picture(R+'hairbase_albedo.png', name+'_cap_albedo', quality=95); picture(R+'hairbase_normal.png', name+'_cap_normal', quality=95); picture(R+'hairbase_surface.png', name+'_cap_surface', quality=100); picture(R+'hair_surface.png', name+'_ribbons_surface', quality=100)
        for q in ('cap', 'ribbons'): picture(R+'hair_flow.png', f'{name}_{q}_flow', quality=100)


def lash_texture():
    """One set of lashes for everybody. The lower row is thin and pale: cut out hard it turns into a row of dots."""
    p = ROOT+LIST['bodies'][next(iter(LIST['bodies']))]+'/out/lash_albedo.png'
    if not os.path.exists(p): return          # it is there already, from those who have
    im = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32); h = len(im)//2
    im[h:, :, 3] *= .38; im[h:, :, :3] = im[h:, :, :3]*.6+np.array([70, 50, 40])*.4; os.makedirs('data', exist_ok=True); Image.fromarray(im.clip(0, 255).astype(np.uint8)).save('data/lash.png'); picture('data/lash.png', 'lashes_albedo'); os.remove('data/lash.png')


def mouths(name, key):
    for m, q in zip(('albedo', 'surface'), mouth.picture(settings(key)['teeth']['shade'])): Image.fromarray(q).save(ROOT+key+f'/out/mouth_{m}.png'); picture(ROOT+key+f'/out/mouth_{m}.png', f'{name}_mouth_{m}')


def skins():
    """The pictures of the people themselves: all a new one needs."""
    for name, key in whom(LIST['bodies']).items():
        for s, maps in (('head', ('albedo', 'normal', 'surface')), ('body', ('albedo', 'normal', 'surface'))):
            for m in maps: picture(ROOT+key+f'/out/{s}_{m}.png', f'{name}_{s}_{m}', times=SKIN if m == 'albedo' else None)
        picture(ROOT+key+'/out/eye_albedo.png', name+'_eyes_albedo')
        mouths(name, key)


def textures():
    hair_textures(); skins(); lash_texture()
    for name, g in LIST['garments'].items():
        if 'looks' in g: continue
        R = ROOT+g['from']+'/'+g['name']; r = np.asarray(Image.open(R+'_relief.png').convert('RGB')).astype(np.float32); xy = (r[..., :2]-128)/127
        n = np.dstack([xy, np.sqrt(np.clip(1-(xy**2).sum(-1), .1, 1))]); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(((n*.5+.5)*255).round().astype(np.uint8)).save('data/n.png'); picture('data/n.png', name+'_normal'); os.remove('data/n.png')
        if 'color' not in g or g['from'] in MADE: picture(R+'.jpg', name+'_albedo')
    plain()


def looks():
    """Whole descriptions the library brings along, for `like` in a game: `man` is who comes when nobody is named."""
    for name, look in LIST['looks'].items():
        for slot, id in look.items(): assert slot not in ('under', 'feet', 'legs', 'top', 'over', 'bag') or LIST['garments'][id]['slot'] == slot, (name, slot, id)
        assert look['body'] in LIST['bodies'] and look['hair'] in LIST['hair'], name
    json.dump(LIST['looks'], open(OUT+'looks.json', 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1:2] == ['only']:          # `only a,b`: of the garments and hair those with these names, for one person who is new
        for k in ('garments', 'hair'): LIST[k] = {n: v for n, v in LIST[k].items() if n in sys.argv[2].split(',')}
        del sys.argv[1:3]
    for step in sys.argv[1:] or ['looks', 'bodies', 'garments', 'hair', 'textures']: globals()[step]()
