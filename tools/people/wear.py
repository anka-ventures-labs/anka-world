"""Solid things to wear, sized from each body's own measurements: python wear.py [glasses|cap|watch|bag ...]

Writes library/raw/piece.NAME.BODY.part, and for the bag, which bends with the
body, KEY/worn_sewn_bag.npz with its made grain in sewn/.
"""
import sys
from bake import *
import xatlas
from fit import nearest
from rig import *
OUT = ROOT+'sewn/'; LIST = json.load(open(os.path.join(HERE, 'library.json')))
body = lambda key: (lambda r: {k: r[k] for k in ('X', 'F', 'part', 'B', 'J')})(np.load(ROOT+key+'/rest.npz', allow_pickle=True))
at = lambda b, n: b['J'][NAMES.index(n)]


def tube(P, r, k=8, closed=False):
    """A round bar along points; r is a radius, or (n, 2) half sizes across and along `flat`."""
    P = np.asarray(P, float); n = len(P); t = np.roll(P, -1, 0)-np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-12; u = np.cross(t, [0, 1, 0]); bad = np.linalg.norm(u, axis=1) < 1e-3; u[bad] = np.cross(t[bad], [0, 0, 1]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(u, t)
    r = np.broadcast_to(np.asarray(r, float), (2,)) if np.ndim(r) < 2 else r; a = np.linspace(0, 2*np.pi, k, endpoint=False); ring = P[:, None]+u[:, None]*(np.cos(a)*r[..., 0, None] if np.ndim(r) == 2 else np.cos(a)*r[0])[..., None]+v[:, None]*(np.sin(a)*r[..., 1, None] if np.ndim(r) == 2 else np.sin(a)*r[1])[..., None]
    V = ring.reshape(-1, 3); T = []; m = n if closed else n-1
    for i in range(m):
        for j in range(k): p, q, s, w = i*k+j, i*k+(j+1) % k, ((i+1) % n)*k+j, ((i+1) % n)*k+(j+1) % k; T += [(p, s, q), (q, s, w)]
    if not closed:
        V = np.vstack([V, P[:1], P[-1:]]); T += [(n*k, j, (j+1) % k) for j in range(k)]+[(n*k+1, (n-1)*k+(j+1) % k, (n-1)*k+j) for j in range(k)]
    return V, outward(V, np.array(T))


def outward(V, T):
    v = np.einsum('ij,ij->i', V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum(); return T if v > 0 else T[:, ::-1]


def join(*parts):
    V, T, o = [], [], 0
    for v, t in parts: V.append(v); T.append(t+o); o += len(v)
    return np.vstack(V), np.vstack(T)


def grid(P):
    """A sheet through a (rows, columns, 3) lattice."""
    h, w = P.shape[:2]; i = np.arange(h*w).reshape(h, w); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); return P.reshape(-1, 3), np.vstack([np.c_[a, b, c], np.c_[b, d, c]])


def ray(V, T, o, d, far=.4):
    """How far a line goes before it leaves the body for the last time."""
    s = np.linspace(0, far, 161); d = d/np.linalg.norm(d); w = igl.signed_distance((o+d*s[:, None]).astype(float), V.astype(float), T.astype(np.int64), sign_type=igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]; k = np.where(w < 0)[0]; return s[k[-1]] if len(k) else 0.


def glasses(b):
    X, F = b['X'], b['F']; e = {s: at(b, s+'Eye') for s in ('Left', 'Right')}; c = (e['Left']+e['Right'])/2; half = e['Left'][0]-c[0]; hd = X[(b['part'] == 'head') & (X[:, 2] > c[2])]; front = lambda x, y: (lambda d: hd[d < max(.004, np.sort(d)[3])][:, 2].max())(np.abs(hd[:, :2]-[x, y]).max(1))          # the foremost of the points there: at least three, however far apart they lie on this nose
    bridge = front(c[0], c[1]-.004)+.0025; z = max(bridge-.004, front(e['Left'][0], c[1])+.012); a = np.linspace(0, 2*np.pi, 48, endpoint=False); rims_, lens = [], []; wide, tall = .0245, .0205
    def ring(s, k=1.):
        x = np.sign(np.cos(a))*np.abs(np.cos(a))**.8*wide*k; y = np.sign(np.sin(a))*np.abs(np.sin(a))**.8*tall*k; cx = c[0]+s*(half+.0015); return np.stack([cx+x, c[1]-.004+y, z-((cx+x-c[0])/.07)**2*.010-(c[1]+y-c[1])*-.10*0-y*.08*-1*0], 1)
    for s in (1, -1):
        R = ring(s); rims_.append(tube(R, .0017, 8, True)); m = R.mean(0); lens.append((np.vstack([R, m]), np.array([(i, (i+1) % 48, 48) for i in range(48)])))
    x = np.linspace(-1, 1, 9)*(half+.0015-wide*.93); rims_.append(tube(np.stack([c[0]+x, c[1]+.002+.0035*(1-(x/x.max())**2), z-((x)/.07)**2*.010+.001*(1-(x/x.max())**2)], 1), .0015))
    side = X[(b['part'] == 'head') & (np.abs(X[:, 1]-c[1]) < .006)]
    for s in (1, -1):                       # arms from the hinge over the ear
        ear = X[(b['part'] == 'head') & (np.abs(X[:, 0]-c[0])*1 > np.abs(side[:, 0]-c[0]).max()*.93) & ((X[:, 0]-c[0])*s > 0) & (X[:, 1] > c[1]-.03)]; ez = ear[:, 2].mean()-.004; h = np.array([c[0]+s*(half+wide+.003), c[1]+.004, z-((half+wide)/.07)**2*.010]); t = np.linspace(0, 1, 14); P = []
        for q in t: zz = h[2]+(ez-h[2])*q; k = side[(np.abs(side[:, 2]-zz) < .008) & ((side[:, 0]-c[0])*s > 0)]; w = (np.abs(k[:, 0]-c[0]).max() if len(k) else 0)+.003; P.append([c[0]+s*max(w, abs(h[0]-c[0]) if q < .15 else w), c[1]+.004+.004*q, zz])
        P = np.array(P); P[1:-1, 0] = .5*P[1:-1, 0]+.25*(P[2:, 0]+P[:-2, 0]); P = np.vstack([P, P[-1]+[-s*.001, -.012, -.012], P[-1]+[-s*.004, -.032, -.018]]); rims_.append(tube(P, (.0011, .0022), 8))
    return 'Head', {'frame': join(*rims_), 'lenses': join(*lens)}, {'frame': dict(color='#17120f', rough=.28, dye=True), 'lenses': dict(color='#dfe6e6', rough=.03, alpha=.12)}


def cap(b):
    """A baseball cap. It sits level above the brows and runs down over the back of the head, a hair's thickness off the
    skin. The peak is an arch: its middle is its highest line, so it never hangs before the eyes."""
    X, F = b['X'], b['F']; e = (at(b, 'LeftEye')+at(b, 'RightEye'))/2; hd = b['part'] == 'head'; f = F[hd[F].all(1)]; o = np.array([e[0], e[1]+.048, X[hd & (np.abs(X[:, 1]-e[1]-.05) < .01)][:, 2].mean()]); A = np.linspace(0, 2*np.pi, 49); behind = (.5-.5*np.cos(A)); low = -.62*behind**1.6; k = 14; P = np.zeros((k, 49, 3))
    way = lambda az, el: np.array([np.sin(az)*np.cos(el), np.sin(el), np.cos(az)*np.cos(el)])
    R = np.array([[ray(X, F, o, way(az, lo+(np.pi/2-lo)*q), .2) for az, lo in zip(A[:-1], low)] for q in np.linspace(0, 1, k)]); R = np.hstack([R, R[:, :1]]); R += .011+.012*np.sin(np.linspace(0, np.pi/2, k))[:, None]+.010*np.sin(np.linspace(0, np.pi, k))[:, None]*np.clip(np.cos(A), 0, 1)
    R = cv2.GaussianBlur(np.hstack([R[:, 24:48], R, R[:, 1:25]]), (0, 0), 1.6)[:, 24:73]; R[-1] = R[-1].mean()
    for i, q in enumerate(np.linspace(0, 1, k)):
        for j, (az, lo) in enumerate(zip(A, low)): P[i, j] = o+way(az, lo+(np.pi/2-lo)*q)*R[i, j]
    P[:, -1] = P[:, 0]; dome = dict(at=o, height=R.tolist(), low=low.tolist()); lip = P[0]+(o-P[0])*[1, 0, 1]*.05; crown = grid(np.concatenate([[lip+[0, .012, 0]], [P[0]-[0, .001, 0]], P])); s = np.linspace(-1, 1, 21); a = s*1.12
    rim = np.stack([np.interp(a % (2*np.pi), A, P[0, :, i]) for i in range(3)], 1); level = rim[len(s)//2, 1]; out = np.stack([np.sin(a)*.35, 0*a, np.cos(a)*.65+.35], 1); out /= np.linalg.norm(out, axis=1, keepdims=True); reach = .070*np.maximum(1-np.abs(s)**2.6, 0)**.62; rows = []
    for q in np.linspace(0, 1, 7): p = rim+out*(reach*q)[:, None]; p[:, 1] = rim[:, 1]*(1-q)+level*q+.004*q*(1-s**2)-.004*q-.024*s**2*q-.006*q**2; rows.append(p)
    peak = np.array(rows); under = peak-[0, .0028, 0]; edge = grid(np.array([peak[-1], under[-1]])); ball = tube(np.stack([o[0]+np.zeros(4), P[-1, 0, 1]+np.array([-.002, .001, .003, .004]), o[2]+np.zeros(4)], 1), np.array([[.007, .007], [.0068, .0068], [.004, .004], [.0005, .0005]]), 12)
    return 'Head', {'crown': join(crown, ball), 'peak': join(grid(peak), (grid(under)[0], grid(under)[1][:, ::-1]), edge)}, {'crown': dict(color='#2b3a4d', rough=.88, dye=True), 'peak': dict(color='#2b3a4d', rough=.88, dye=True)}, {'dome': dome}


def loop(b, bone, end, share, parts):
    """The body's outline round a bone at a share of its length: centre, axes and radii."""
    X = b['X']; p, q = at(b, bone), at(b, end); w = (q-p)/np.linalg.norm(q-p); c = p+(q-p)*share; u = np.cross(w, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(w, u); k = np.isin(b['part'], parts) & (np.abs((X-c)@w) < .008) & (np.linalg.norm(X-c, axis=1) < .07); d = X[k]-c; a = np.arctan2(d@v, d@u); r = np.hypot(d@v, d@u); A = np.linspace(-np.pi, np.pi, 41)[:-1]
    R = np.array([r[np.abs((a-x+np.pi) % (2*np.pi)-np.pi) < .35].max() for x in A]); R = (np.roll(R, 1)+2*R+np.roll(R, -1))/4; return c, u, v, w, A, R


def watch(b):
    c, u, v, w, A, R = loop(b, 'LeftLowerArm', 'Hand' if False else 'LeftHand', .93, ['arm', 'hand']); R = R+.0018; row = lambda h, k=0.: c+w*h+(u*np.cos(A)[:, None]+v*np.sin(A)[:, None])*(R+k)[:, None]
    H = [(-.009, 0), (-.0085, .0014), (.0085, .0014), (.009, 0)]; P = np.array([row(h, k) for h, k in H]); P = np.concatenate([P, P[:, :1]], 1); strap = grid(P)
    out = -np.cross(at(b, 'LeftMiddleProximal')-at(b, 'LeftHand'), at(b, 'LeftIndexProximal')-at(b, 'LeftLittleProximal')); out -= w*(out@w); out /= np.linalg.norm(out); j = int(np.argmax((u*np.cos(A)[:, None]+v*np.sin(A)[:, None])@out)); f = c+out*(R[j]); disc = lambda r0, a0, r1, a1: tube(np.stack([f+out*x for x in (a0, a0+(a1-a0)*.6, a1)]), np.array([[r0, r0], [r0, r0], [r1, r1]]), 32)
    face = disc(.0165, .0085, .0165, .0088); hands = [tube(np.stack([f+out*.0092, f+out*.0092+(w*np.cos(q)+np.cross(out, w)*np.sin(q))*l]), .0005, 5) for q, l in ((.9, .008), (-1.1, .012))]
    under = np.where((b['part'] == 'arm') & (np.linalg.norm(b['X']-c, axis=1) < .05) & (np.abs((b['X']-c)@w) < .010))[0]
    return 'LeftLowerArmTwist2', {'strap': strap, 'case': disc(.0185, -.001, .0172, .0085), 'face': face, 'hands': join(*hands)}, {'strap': dict(color='#3a2417', rough=.7, dye=True), 'case': dict(color='#b9bcc0', rough=.25, metal=1.), 'face': dict(color='#f2efe6', rough=.2), 'hands': dict(color='#1a1a1a', rough=.4)}, {'on': under.tolist()}


def bag(b, reach=.003):
    """A bag on a strap from the left shoulder to the right hip, made against the bare skin. `out` says which way each
    point moves when clothes come between. The bag hangs behind the hip, where the arm does not swing."""
    X, F, B = b['X'], b['F'], b['B']; sh = (at(b, 'LeftShoulder')*.35+at(b, 'LeftUpperArm')*.65); hip = at(b, 'RightUpperLeg'); k = np.isin(b['part'], ['trunk', 'neck', 'leg']); c = np.array([0, (sh[1]+hip[1])/2, X[k & (np.abs(X[:, 1]-at(b, 'Chest')[1]) < .02)][:, 2].mean()])
    low = np.array([-(np.abs(X[k & (np.abs(X[:, 1]-hip[1]-.03) < .02)][:, 0]).max()+.02), hip[1]-.02, c[2]]); up = np.array([sh[0], sh[1]+.05, c[2]]); n = np.cross(up-low, [0, 0, 1.]); n /= np.linalg.norm(n); f = F[k[F].all(1)]; e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); s = (X-low)@n; h = s[e[:, 0]]*s[e[:, 1]] < 0; e = e[h]; t = (s[e[:, 0]]/(s[e[:, 0]]-s[e[:, 1]]))[:, None]; Q = X[e[:, 0]]*(1-t)+X[e[:, 1]]*t
    d = (up-low)/np.linalg.norm(up-low); z = np.array([0, 0, 1.]); p = np.stack([(Q-low)@d, (Q-low)@z], 1); from_ = p[p[:, 0] > .0]; hull = cv2.convexHull(from_.astype(np.float32))[:, 0]; m = hull.mean(0); o = hull-m; hull = m+o*(1+reach/np.linalg.norm(o, axis=1, keepdims=True)); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([hull, hull[:1]]), axis=0), axis=1))]; g = np.linspace(0, a[-1], 97)[:-1]; H = np.vstack([hull, hull[:1]]); L = np.stack([np.interp(g, a, H[:, i]) for i in (0, 1)], 1)
    for _ in range(4): L = .5*L+.25*(np.roll(L, 1, 0)+np.roll(L, -1, 0))
    C = low+L[:, :1]*d+L[:, 1:]*z; tan = np.roll(C, -1, 0)-np.roll(C, 1, 0); tan /= np.linalg.norm(tan, axis=1, keepdims=True); out = np.cross(tan, n); out *= np.sign((out*(C-C.mean(0))).sum(1))[:, None]; P = np.array([C+n*x+out*y for x, y in ((-.014, 0), (-.0135, .0022), (.0135, .0022), (.014, 0))]); P = np.concatenate([P, P[:, :1]], 1); strap = grid(P)
    # the bag: a soft box hanging against the hip
    i = int(np.argmin(C[:, 1])); turned = np.radians(-38); ce = np.array([low[0]-.012, hip[1]-.040, c[2]-.085]); swing = np.array([[np.cos(turned), 0, np.sin(turned)], [0, 1, 0], [-np.sin(turned), 0, np.cos(turned)]]); u, v = np.meshgrid(np.linspace(-np.pi/2, np.pi/2, 15), np.linspace(-np.pi, np.pi, 33), indexing='ij'); pw = lambda x, q: np.sign(x)*np.abs(x)**q; box = np.stack([pw(np.cos(u), .35)*pw(np.cos(v), .5)*.030, pw(np.sin(u), .45)*.088, pw(np.cos(u), .35)*pw(np.sin(v), .35)*.125], 2); box[..., 0] *= 1-.25*np.clip(box[..., 1]/.088, 0, 1)
    flap = box[7:, :].copy()*[1.07, 1.03, 1.02]; flap[0] = flap[0]*[1, 1, 1]-[0, .018, 0]; (b_, bt), (f_, ft) = grid(box@swing.T), grid(flap@swing.T); body_ = b_+ce, outward(b_, bt); lid = f_+ce, outward(f_, ft); V, T = join(strap, body_, lid); ns = len(strap[0]); _, fi, w, _ = nearest(V, X, F); W = (B[F[fi]]*w[..., None]).sum(1); hang = np.zeros(len(V)); hang[ns:] = 1; near = np.exp(-(np.linalg.norm(V-ce, axis=1)/.16)**2); hang = np.maximum(hang, near); keep = np.array(['Arm' in x or 'Hand' in x for x in NAMES]); W[:, keep] = 0; W /= np.maximum(W.sum(1, keepdims=True), 1e-9); H_ = np.zeros(len(NAMES)); H_[0] = .75; H_[NAMES.index('RightUpperLeg')] = .25; W = W*(1-hang[:, None])+H_*hang[:, None]
    sk = normals(X, F); out = (sk[F[fi]]*w[..., None]).sum(1); out[ns:] = np.array([-1., 0, 0])@swing.T; out /= np.linalg.norm(out, axis=1, keepdims=True); on = F[fi][np.arange(len(fi)), w.argmax(1)]; on[ns:] = np.linalg.norm(X-(ce+swing@[.03, .02, 0]), axis=1).argmin()
    return V, T, W, out, on


def leather(name, how):
    """The bag on everybody, in a made grain."""
    os.makedirs(OUT, exist_ok=True); pattern = None
    for key in LIST['bodies'].values():
        b = body(key); V, T, W, out, on = bag(b); N = normals(V, T)
        if pattern is None: pattern = xatlas.parametrize(V.astype(np.float32), T.astype(np.uint32))
        vm, ix, uv = pattern; n = len(b['X']); np.savez_compressed(ROOT+key+f'/worn_sewn_{name}.npz', V=V[vm], N=N[vm], W=W[vm], F=ix.astype(np.int64), uv=uv, out=out[vm], on=on[vm], cover=np.zeros(n, bool), rim=np.zeros(n)); print(name, key, 'triangles', len(T))
    rng = np.random.default_rng(5); g = sum(cv2.GaussianBlur(rng.normal(size=(1024, 1024)).astype(np.float32), (0, 0), k)*k for k in (1.2, 2.5, 5, 24)); g /= g.std(); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    Image.fromarray(((np.array(how['color'])*150)*(1+.05*g[..., None])).clip(0, 255).astype(np.uint8)).save(OUT+name+'.jpg', quality=95); Image.fromarray(np.dstack([(np.dstack([gx, gy])*7+128).clip(0, 255), np.full((1024, 1024), 255.)]).astype(np.uint8)).save(OUT+name+'_relief.png')


if __name__ == '__main__':
    from library import write
    todo = sys.argv[1:]
    if not todo or 'bag' in todo: leather('bag', LIST['garments']['bag'])
    for piece in (glasses, cap, watch):
        for n, key in whom(LIST['bodies']).items():
            if todo and piece.__name__ not in todo: continue
            b = body(key); bone, parts, mats, *more = piece(b); o = at(b, bone); arrays = {}; more = more[0] if more else {}
            if 'dome' in more: more['dome'] = [more['dome']['at'].tolist(), more['dome']['height'], more['dome']['low']]
            for id, (V, T) in parts.items(): N = normals(V, T); arrays.update({id+'/V': (V-o).astype(np.float32), id+'/N': N.astype(np.float32), id+'/index': T[:, ::-1].astype(np.int32), id+'/uv': np.zeros((len(V), 2), np.float32), id+'/tangent': np.tile([1, 0, 0, 1], (len(V), 1)).astype(np.float32)})
            write(f'piece.{piece.__name__}.{n}', dict(kind='piece', name=piece.__name__, body=n, bone=bone, surfaces=list(parts), materials=mats, **more), arrays)
