"""Hair that grows out of the skin: python groom.py NAME [hairline grow]

For people made out of pictures. picture.py `shell` has found two surfaces round one middle point: the skull and the
outside of the hair. Every place on a head is then a direction from that middle, and a height between the two.

hairline  Where hair grows. Read from $ATUM_HUMANS/pictures/NAME/hairline.webp, six fields of 512: front with the hair
          swept back, right side, left side, above, nape, back turned. The first three and the nape are laid over the
          pictures whose cameras are known; how thick the hair stands is read there and put on the skull.
grow      Locks from roots on the skull to the outside of the hair, and a closed layer under them that lies on the skin
          at the hairline. Nothing is cut out of a floating surface, so there is no edge that could be ragged.

Under "groom" in NAME.json: `hairline` points seen in both pictures, [old, new] in pixels, for the right, left and back;
`locks`, `line` and `single` how many on the outside, in the hairline and loose; `long` their length, `rise` over how many
metres they leave the skin, `fringe` how much denser hair is that hangs over the brow (0 for long hair that is combed away from it), `hangs` 1 for hair that hangs past the hairline all round: `hanging` how many locks run from root to cut, `layered` which share ends higher up, `ends` by how much the last
centimetres turn in, over which length, and how far apart their tufts are, `rows` how finely such a lock is worked out before tress.py spends its triangles where it bends,
`before` how many more fall in front of the shoulders, `forward` how far before the middle of the head they hang, `thick` how thick that curtain is, `wave` how far locks swing, over which length and how much they coil (below 0 flatter still, 0 a flat
wave, 1 a corkscrew), `ringlets` how many short curls instead of long locks and `turns` how
often each turns, `ramp` over how many metres from its line hair gets thick, `fill` how far the closed layer
fills the hair, `triangles` how many a game draws close up (24,000 unless said; loose hair that hangs has no more than these), `streaks` how much of its own hue each place of the picture keeps (0 all of one
hue, for black hair with skin shining through; more for highlights), `broad` how wide locks are, `ends` between which shares of a hanging lock its hairs end and `taper` over which share they thin out (a blunt cut: [0.97, 1] and 0.05), `together` over how far they swing as one, `contrast` how much further than in the pictures' average dark and light hair lie apart (1), `warm` a factor for red, green and blue, set with stage.gd's light "studio" beside the photograph.

combed.py has more: `parted` and `tucked` for sleek hair that falls from a parting and goes behind the ears, `tail` for hair tied at the back.
tress.py lays the locks of loose hair that hangs; `tips` is how its ends turn in: how far, over how much, and how broad a tuft.

Metres. Writes NAME/roots.npz, hair_rest.npz and out/hair*.png.
"""
import sys
import cv2
from scan import *
from scipy.optimize import least_squares
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh

FIELDS = {'front': (0, 0), 'right': (0, 1), 'left': (0, 2), 'above': (1, 0), 'back': (1, 1), 'behind': (1, 2)}
LUM = np.array([.3, .59, .11], np.float32)


def fields(path):
    """The six pictures of the file, in its own pixels: name -> (picture, its corner)."""
    a = cv2.imread(path)[..., ::-1]; h, w = a.shape[0]//2, a.shape[1]//3
    return {n: (a[i*h+4:(i+1)*h-4, j*w+4:(j+1)*w-4].astype(np.float32), np.array([j*w+4, i*h+4], float)) for n, (i, j) in FIELDS.items()}


def seen(p, cam, top, far):
    """Points of the head as pixels, and how squarely the camera looks at them along the normals."""
    q = (p-top)@cam['r'].T; k = far/(far-q[..., 2])
    return np.stack([cam['t'][0]+q[..., 0]*k*cam['s'], cam['t'][1]-q[..., 1]*k*cam['s']], -1)


def moved(cam, old, new):
    """The camera of a picture that shows the same view as a known one, from points seen in both."""
    a, b = old-old.mean(0), new-new.mean(0); U, S, Vt = np.linalg.svd(b.T@a); R = U@np.diag([1, np.sign(np.linalg.det(U@Vt))])@Vt; k = S.sum()/(a**2).sum()
    roll = np.arctan2(R[1, 0], R[0, 0]); z = np.array([[np.cos(roll), np.sin(roll), 0], [-np.sin(roll), np.cos(roll), 0], [0, 0, 1]])
    return dict(r=z@cam['r'], t=k*R@(cam['t']-old.mean(0))+new.mean(0), s=k*cam['s']), np.linalg.norm(k*a@R.T-b, axis=1)/(k*cam['s'])*1000


def only_skin(img):
    """Light and dark of the skin with ears, brows and eyes. Hair, wall and cloth are one flat tone: hair lies differently in every picture."""
    import hairmask
    P = hairmask.classes(img); m = (P[..., hairmask.FACE]+P[..., hairmask.BODY] > .5) & (hairmask.hair(img, P) < .4); m = cv2.erode(m.astype(np.uint8), np.ones((5, 5))) > 0; g = img@LUM; g = np.where(m, g, g[m].mean()-70); return cv2.GaussianBlur(g.astype(np.float32), (0, 0), 2.)


def same_view(known, new):
    """Where the close picture `new` lies in the known one of the same view: (3, 3) from pixels of the new to pixels of the known, and how alike they are. Tried at all sizes and turns, coarse and then fine."""
    a, b = only_skin(known), only_skin(new); h, w = b.shape; best = (-1,)
    def tried(sizes, turns, best):
        for k in sizes:
            for t in turns:
                hh, ww = int(h/k), int(w/k)
                if hh >= a.shape[0] or ww >= a.shape[1]: continue
                M = cv2.getRotationMatrix2D((w/2, h/2), t, 1/k); M[:, 2] += [ww/2-w/2, hh/2-h/2]; c = cv2.matchTemplate(a, cv2.warpAffine(b, M, (ww, hh), borderMode=cv2.BORDER_REPLICATE), cv2.TM_CCOEFF_NORMED); _, v, _, at = cv2.minMaxLoc(c)
                if v > best[0]: M = np.vstack([M, [0, 0, 1]]); M[:2, 2] += at; best = (v, k, t, M)
        return best
    best = tried(np.arange(1.0, 2.6, .06), (-6, -3, 0, 3, 6), best); best = tried(np.arange(best[1]-.06, best[1]+.061, .015), np.arange(best[2]-2, best[2]+2.1, 1), best); best = tried(np.arange(best[1]-.012, best[1]+.013, .004), np.arange(best[2]-.75, best[2]+.76, .25), best)
    return best[3], best[0]


def turn(v):
    a = np.linalg.norm(v)+1e-12; x, y, z = v/a; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K


def frontal(NAME, img, corner, cam, top, far, X, F):
    """The swept-back picture is a new pose: solved from the points of brows, eyes and nose, whose places on the head are known."""
    from picture import landmarks
    pad = 150; p = cv2.copyMakeBorder(img[..., ::-1].astype(np.uint8), pad, 2*pad, pad, pad, cv2.BORDER_CONSTANT, value=(170, 170, 170)); w = p.shape[1]
    new = landmarks(np.hstack([p]*3), [0, w, 2*w, 3*w])[0]-pad+corner; old = np.load(ROOT+NAME+'/face_fit.npz')['marks'][0]
    s = EmbreeScene(); TriangleMesh(s, X[F].astype(np.float32)); eye = top+np.array([0, 0, far])@cam['r']
    d = np.c_[(old[:, 0]-cam['t'][0])/cam['s'], (cam['t'][1]-old[:, 1])/cam['s'], np.full(len(old), -far)]@cam['r']; d /= np.linalg.norm(d, axis=1, keepdims=True)
    hit = s.run(np.repeat(eye[None], len(d), 0).astype(np.float32), d.astype(np.float32), output=True); P = eye+d*hit['tfar'][:, None]
    level = old[[33, 263], 1].mean(); use = (hit['primID'] >= 0) & (old[:, 1] < level+.035*cam['s']) & (np.arange(len(old)) < 468)          # the mouth is outside the picture: what is said of it is invented
    put = lambda v: dict(r=turn(v[:3])@cam['r'], t=v[3:5], s=np.exp(v[5]))
    k0 = np.ptp(new[use, 0])/np.ptp(old[use, 0]); v0 = np.r_[1e-3, 1e-3, 1e-3, new[use].mean(0)+k0*(cam['t']-old[use].mean(0)), np.log(cam['s']*k0)]
    v = least_squares(lambda v: np.r_[(seen(P[use], put(v), top, far)-new[use]).ravel()/3, v[:3]*2], v0, loss='soft_l1').x
    return put(v), np.linalg.norm(seen(P[use], put(v), top, far)-new[use], axis=1)/np.exp(v[5])*1000, np.degrees(v[:3])


def thickness(img):
    """How thick hair stands at each pixel, 0 to 1. Single hairs across the skin do not count."""
    import hairmask
    h = hairmask.hair(img); return cv2.min(h, cv2.dilate(cv2.morphologyEx(h, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))), np.ones((5, 5))))


def grid(V, fine=6):
    """Skull and hair over the directions from the middle, `fine` times as close as they were solved."""
    el, az = V['el'], V['az']; na, nl = len(el), len(az); step = (el[1]-el[0])/fine; more = max(int(min(np.radians(18), el[0]+np.pi/2-.03)/step), 0); E = el[0]+step*np.arange(-more, (na-1)*fine+1);          # and further down, for the corners of the nape
    A = np.linspace(-np.pi, np.pi, nl*fine, endpoint=False)
    def big(f): g = np.hstack([f[:, -3:], f, f[:, :3]]).astype(np.float32); y, x = np.meshgrid(np.maximum(np.arange(len(E))-more, 0)/fine, np.arange(len(A))/fine+3, indexing='ij'); return cv2.remap(g, x.astype(np.float32), y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    e, a = np.meshgrid(E, A, indexing='ij'); return E, A, np.stack([np.sin(a)*np.cos(e), np.sin(e), np.cos(a)*np.cos(e)], -1), big


def ears():
    """The points of the ears on the shared mesh, both sides."""
    q = np.load('mhr/assets/lod1.npz')['base_shape']/100.; top, front = q[:, 1].max(), q[np.abs(q[:, 1]-q[:, 1].max()+.12) < .02][:, 2].max()
    return (np.abs(q[:, 0]) > .074) & (np.abs(q[:, 0]) < .12) & (q[:, 1] > top-.17) & (q[:, 1] < top-.09) & (q[:, 2] < front-.06)


def hairline(NAME):
    from picture import sheet, view_of; V = np.load(ROOT+NAME+'/views.npz'); W = np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True); X, F = W['X'], W['F']; top, far = V['top'], float(V['far'])
    pics = fields(sheet(NAME, 'hairline')); cam = lambda n: dict(r=V['r_'+n], t=V['t_'+n], s=float(V['s_'+n])); cams = {}
    cams['front'], off, by = frontal(NAME, *pics['front'], cam('front'), top, far, X, F); print('front: points off by %.1f mm, head turned %s degrees against the known picture' % (off.mean(), by.round(1)))
    for n in ('right', 'left', 'back'):
        known, at = view_of(NAME, n); new, corner = pics[n]
        if n == 'back' and known.shape[:2] == (new.shape[0]+2, new.shape[1]+2): cams[n] = dict(cam(n), t=cam(n)['t']-1+corner); print('back: the known picture is this one'); continue          # nobody drew the back twice
        M, like = same_view(known[..., ::-1].astype(np.float32), new); p = np.array([[100., 100], [400, 120], [250, 400], [120, 380]]); q = (np.c_[p, np.ones(4)]@M.T)[:, :2]; c = cam(n); c['t'] = c['t']-(at if n == 'right' else 0); cams[n], off = moved(c, q, p); cams[n]['t'] = cams[n]['t']+corner
        print('%s: laid over the known picture, alike by %.2f, one metre is %.0f pixels' % (n, like, cams[n]['s']))
    E, A, D, big = grid(V); body = EmbreeScene(); TriangleMesh(body, X[F].astype(np.float32)); skull = big(V['skull'])
    ear = ears()[F].any(1); without = EmbreeScene(); TriangleMesh(without, X[F[~ear]].astype(np.float32))          # the skull goes on behind an ear
    ray = without.run((V['mid']+D*.4).reshape(-1, 3).astype(np.float32), (-D).reshape(-1, 3).astype(np.float32), output=True); r = np.where(ray['primID'] >= 0, .4-ray['tfar'], skull.ravel()).reshape(skull.shape); r = np.where((np.abs(r-skull) < .02) | (D[..., 1] < np.sin(V['el'][0])), r, skull); r = cv2.GaussianBlur(np.hstack([r, r, r]), (0, 0), 2)[:, r.shape[1]:2*r.shape[1]]
    both = body.run((V['mid']+D*.4).reshape(-1, 3).astype(np.float32), (-D).reshape(-1, 3).astype(np.float32), output=True); behind = (ear[np.maximum(both['primID'], 0)] & (both['primID'] >= 0)).reshape(r.shape); behind = cv2.dilate(behind.astype(np.uint8), np.ones((13, 13))) > 0; w3 = np.hstack([behind]*3); r3 = np.hstack([r]*3); fill_ = r3.copy(); near_ = nd.distance_transform_edt(w3, return_distances=False, return_indices=True); fill_ = r3[tuple(near_)]
    for _ in range(300): fill_ = np.where(w3, cv2.blur(fill_.astype(np.float32), (5, 5)), r3)
    r = fill_[:, r.shape[1]:2*r.shape[1]]
    P = V['mid']+D*r[..., None]; du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True)+1e-9; N *= np.sign((N*D).sum(2, keepdims=True))
    total, weight = np.zeros(r.shape, np.float32), np.full(r.shape, 1e-4, np.float32); shown = []
    for n, c in cams.items():
        img, at = pics[n]; t = thickness(img); q = seen(P, c, top, far)-at; eye = top+np.array([0, 0, far])@c['r']; to = eye-P; to /= np.linalg.norm(to, axis=2, keepdims=True); face = (to*N).sum(2)
        on = (q[..., 0] > 3) & (q[..., 1] > 3) & (q[..., 0] < img.shape[1]-4) & (q[..., 1] < img.shape[0]-4) & (face > .15)
        hid = body.run((P+N*.002)[on].astype(np.float32), to[on].astype(np.float32)) >= 0; on[on] = ~hid          # behind an ear
        w = on*np.clip((face-.15)/.6, 0, 1)**2; m = q.astype(np.float32); total += w*cv2.remap(t.astype(np.float32), m[..., 0], m[..., 1], cv2.INTER_LINEAR); weight += w; shown.append((n, img, c, at))
    M = total/weight; sure = weight > .05; from_ = (D[..., 1] > .55) & ~sure; M[from_] = 1; sure |= from_          # the crown, which none of the four shows
    wide = np.hstack([M, M, M]); known = np.hstack([sure]*3); i = nd.distance_transform_edt(~known, return_distances=False, return_indices=True); M = wide[tuple(i)][:, M.shape[1]:2*M.shape[1]].astype(np.float32); M = cv2.GaussianBlur(M, (0, 0), 1.2)
    lab, count = nd.label(M > .5); size = np.bincount(lab.ravel()); keep = lab == 1+np.argmax(size[1:]); near = cv2.dilate(keep.astype(np.uint8), np.ones((13, 13))) > 0; M = np.where(near, M, 0)          # brows and beard are not the head's hair
    w = M.shape[1]; wide = np.hstack([M]*3); bald, _ = nd.label(wide <= .5); skin_ = np.unique(bald[0]); hole = (bald > 0) & ~np.isin(bald, skin_[skin_ > 0]); wide = np.where(cv2.dilate(hole.astype(np.uint8), np.ones((9, 9))) > 0, 1, wide)          # face and neck are one bare patch. Any other is light on the hair
    ball = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)); wide = cv2.morphologyEx(wide.astype(np.float32), cv2.MORPH_OPEN, ball); M = wide[:, w:2*w]          # and no spike of hair narrower than 5 mm
    np.savez(ROOT+NAME+'/roots.npz', M=M.astype(np.float32), sure=sure, E=E, A=A, skull=r.astype(np.float32), hair=(r+big(V['hair']-V['skull'])).astype(np.float32), mid=V['mid'], N=N.astype(np.float32)); print('hair grows on %.0f %% of the directions; seen in the new pictures: %.0f %%' % (100*(M > .5).mean(), 100*(weight > .05).mean()))
    out = []          # the line found, drawn back into the pictures it came from
    lines, _ = cv2.findContours((M > .5).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    for n, img, c, at in shown:
        o = img.astype(np.uint8).copy(); eye = top+np.array([0, 0, far])@c['r']
        for l in lines:
            l = l[:, 0]; p = P[l[:, 1], l[:, 0]]; nn = N[l[:, 1], l[:, 0]]; to = eye-p; to /= np.linalg.norm(to, axis=1, keepdims=True); ok = (to*nn).sum(1) > .1; q = seen(p, c, top, far)-at
            for x, y in q[ok]:
                if 0 <= x < o.shape[1] and 0 <= y < o.shape[0]: cv2.circle(o, (int(x), int(y)), 1, (0, 255, 80), -1)
        out.append(o)
    Image.fromarray(np.vstack([np.hstack(out[:2]), np.hstack(out[2:])])).save(ROOT+'work/hairline.png')


unit = lambda a: a/(np.linalg.norm(a, axis=-1, keepdims=True)+1e-9)
flat = lambda a, n: unit(a-n*(a*n).sum(-1, keepdims=True))
ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))


class Head:
    """Everything known of a head by direction from its middle. Fields are pictures over height (rows) and turn (columns)."""
    def __init__(k, NAME):
        Q = np.load(ROOT+NAME+'/roots.npz'); k.E, k.A, k.M, k.skull, k.hair, k.N, k.mid = (Q[n] for n in ('E', 'A', 'M', 'skull', 'hair', 'N', 'mid')); e, a = np.meshgrid(k.E, k.A, indexing='ij')
        k.D = np.stack([np.sin(a)*np.cos(e), np.sin(e), np.cos(a)*np.cos(e)], -1); k.P = k.mid+k.D*k.skull[..., None]; k.shape = k.M.shape

    def at(k, field, u):
        """A field at directions."""
        y = (np.arcsin(np.clip(u[..., 1], -1, 1))-k.E[0])/(k.E[1]-k.E[0]); x = (np.arctan2(u[..., 0], u[..., 2])+np.pi)/(2*np.pi)*len(k.A); f = np.concatenate([field[:, -2:], field, field[:, :3]], 1).astype(np.float32); sh = y.shape; y, x = y.reshape(-1, 1).astype(np.float32), (x+2).reshape(-1, 1).astype(np.float32)
        out = np.concatenate([cv2.remap(f, x[i:i+30000], y[i:i+30000], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(len(x[i:i+30000]), *f.shape[2:]) for i in range(0, max(len(x), 1), 30000)]) if len(x) else np.zeros((0, *f.shape[2:]), np.float32)
        return out.reshape(*sh, *f.shape[2:])

    def even(k, field, metres):
        """Evened out over that length on the skull, across the seam."""
        s = metres/(.09*(k.E[1]-k.E[0])); n = len(k.A)//4; f = np.concatenate([field[:, -n:], field, field[:, :n]], 1).astype(np.float32); return cv2.GaussianBlur(f, (0, 0), s)[:, n:-n]


def evened(Y, light, span):
    """The brightness of one lock, as a whole no further from that of the hair than `span` times, its own streaks kept. In a plait every lock lies in the open: one that took its
    brightness from a gleam or a bit of cheek in the picture ran through it as an orange stripe."""
    m = float(Y.mean()); return Y*np.clip(m/light, 1/span, span)*light/max(m, 1e-3)


def contrasted(rgb, much, middle, soft=0):
    """Dark parts of a head of hair darker and light parts lighter about the brightness `middle`, each in its own hue: roots and ends of another colour. By parts, not by
    streaks, or it gets blotches: `soft` is how many pixels of a picture make a part, and 0 takes all that is given for one, such as a lock."""
    if much == 1: return rgb
    y = np.maximum(rgb@LUM, 1.); y = cv2.GaussianBlur(y.astype(np.float32), (0, 0), soft) if soft else np.full(y.shape, y.mean()); return rgb*np.clip((y/max(middle, 1.))**(much-1), .4, 2.2)[..., None]


def flow(k, NAME):
    """Which way hair lies on its outside, root to tip: the strands hair.py read, one side of each line chosen by where hair comes from."""
    how = settings(NAME); G = np.load(ROOT+NAME+'/guides.npz'); H, d = G['H'], unit(G['d']); u = unit(H-k.mid); tree = cKDTree(u); far, j = tree.query(k.D, k=6, workers=-1)
    part = np.array(how['parting'], float); line = np.vstack([part[0]*(1-t)+part[1]*t for t in np.linspace(0, 1, 40)]); from_ = line[cKDTree(line).query(k.P)[1]]
    away = flat(k.P-from_, k.D); away = flat(away+np.array([0, -.35, 0])+0*k.D, k.D)
    L = flat(d[j], k.D[:, :, None]); L = L*np.sign((L*away[:, :, None]).sum(-1, keepdims=True)); w = np.exp(-(far/.02)**2)+1e-9; L = (L*w[..., None]).sum(2)/w.sum(2)[..., None]
    seen_ = np.exp(-(far[..., 0]/.05)**2); L = L*seen_[..., None]+away*(1-seen_[..., None])
    for _ in range(2): L = k.even(L, .003); L = flat(L, k.D)
    return L, far[..., 0] < .03


def walk(k, u, way, length, steps, start=None, turned=1.):
    """Directions met on the way along the hair. `length` in metres for each, `start(u, s)` may bend the way near a root."""
    out = [u]; old = None; st = length/steps
    for i in range(steps):
        r = k.at(k.hair, u); f = k.at(way, u)*turned
        if start is not None: f = start(u, f, i*st)
        f = flat(f, u); f = f if old is None else flat(.55*f+.45*old, u); old = f; u = unit(u+f*(st/r)[:, None]); out.append(u)
    return np.stack(out, 1)


def scattered(k, rng, weight, count):
    """Directions spread evenly over the skull, denser where `weight` is more, none where it is nothing."""
    area = weight*np.cos(k.E)[:, None]*k.skull**2; c = np.cumsum(area.ravel()); pick = np.searchsorted(c, rng.random(count*12)*c[-1]).clip(0, c.size-1); u = k.D.reshape(-1, 3)[pick]; r = 1/np.sqrt(weight.ravel()[pick]); lo, hi = 1e-3, .3
    for _ in range(16):
        gap = (lo*hi)**.5; tree = cKDTree(u); free = np.ones(len(u), bool); got = []
        for i in range(len(u)):
            if free[i]: got.append(i); free[tree.query_ball_point(u[i], gap*r[i])] = False
            if len(got) > count: break
        if len(got) > count: lo = gap
        else: hi = gap
    return u[got[:count]]


def curtain(k, rng, way, how, NAME, eyes, over=()):
    """Long hair as it is: locks from a root at the parting or the hairline over the head and down to the cut. Round the head a place is a direction,
    as everywhere here; below the ears it is a turn about the upright axis and a height. Picked at the ears, evenly round, then followed up to the root
    and down to the end, so that as many locks hang at the bottom as pass over the top. `over`: the sides, -1 and 1, where hair falls over the ear. Returns lines in metres, by lock."""
    import igl
    G = np.load(ROOT+NAME+'/guides.npz')['H']; W = np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True); X, F = W['X'].astype(float), W['F'].astype(np.int64); BN = np.cross(X[F[:, 1]]-X[F[:, 0]], X[F[:, 2]]-X[F[:, 0]]); BN = unit(BN); axis = k.mid.copy(); low = cut_line(NAME)
    # the outside of the hair and where there is any, by turn (2 degrees) and height (5 mm)
    nt, hs = 180, np.arange(low-.03, k.P[..., 1].max()+.05, .005); S = (k.mid+k.D*k.hair[..., None]).reshape(-1, 3); turn_ = lambda p: np.arctan2(p[..., 0]-axis[0], p[..., 2]-axis[2]); cell = lambda p: (np.clip(((p[..., 1]-hs[0])/.005).round().astype(int), 0, len(hs)-1), ((turn_(p)+np.pi)/(2*np.pi)*nt).astype(int) % nt)
    out_, has = np.zeros((len(hs), nt)), np.zeros((len(hs), nt)); np.maximum.at(out_, cell(S), np.hypot(S[:, 0]-axis[0], S[:, 2]-axis[2])); np.add.at(has, cell(G), 1); has = nd.gaussian_filter((has > 0).astype(float), (3, 1.5), mode=('nearest', 'wrap')) > .35
    t0 = (np.arange(nt)+.5)/nt*2*np.pi-np.pi
    for x in over: has[np.ix_(hs < eyes+.05, (x*t0 > 1.) & (x*t0 < 2.2))] = 1          # the view from the side has it behind the ear, those from the front do not: they count
    gone = out_ == 0; i = nd.distance_transform_edt(np.hstack([gone]*3), return_distances=False, return_indices=True); out_ = nd.gaussian_filter(nd.median_filter(np.hstack([out_]*3)[tuple(i)], (9, 5), mode='nearest'), (3, 2))[:, nt:2*nt]
    for x in over:          # and there it is no hollow: from the temple to behind the ear at least straight across
        i = np.flatnonzero((x*t0 > 1.1) & (x*t0 < 2.15)); i = i[::x]; a, b = (np.stack([np.sin(t0[j])*out_[:, j], np.cos(t0[j])*out_[:, j]], 1) for j in (i[0], i[-1])); d = b-a; w = np.stack([np.sin(t0[i]), np.cos(t0[i])], 1); out_[:, i] = np.maximum(out_[:, i], 1.03*(a[:, :1]*d[:, 1:]-a[:, 1:]*d[:, :1])/(w[None, :, 0]*d[:, 1:]-w[None, :, 1]*d[:, :1]))
    ear = int((eyes-.035-hs[0])/.005); below = np.arange(len(hs))[:, None] < ear; first = has[ear-6:ear+7].mean(0) > .5; reach = np.where(has.any(0), hs[has.argmax(0)], 9.)
    look = lambda f, t, y: nd.map_coordinates(np.hstack([f, f[:, :1]]).astype(float), [np.clip((y-hs[0])/.005, 0, len(hs)-1), ((t+np.pi)/(2*np.pi)*nt) % nt], order=1, mode='nearest')
    # locks round the head at the height of the ears, more where hair falls before the shoulder
    n = how.get('hanging', 420); w = first*(1+how.get('before', .8)*np.exp(-((np.abs(t0)-1.15)/.45)**2)); c = np.cumsum(w)/w.sum(); t = np.interp((np.arange(n)+rng.random(n))/n, np.r_[0, c], np.r_[-np.pi, t0+np.pi/nt]); rng.shuffle(t); y0 = hs[ear]+rng.normal(0, .008, n); layer = rng.random(n)
    at = np.stack([axis[0]+np.sin(t)*look(out_, t, y0), y0, axis[2]+np.cos(t)*look(out_, t, y0)], 1); u = unit(at-k.mid); up = walk(k, u, way, np.full(n, .26), 40, turned=-1.); grown = k.at(k.M, up) > .5; lines = []
    end = low+np.where(rng.random(n) < how.get('layered', .35), rng.uniform(.01, .10, n), rng.normal(-.022, .014, n))
    for i in range(n):
        on = np.flatnonzero(grown[i])
        if not len(on): continue
        stop = on[0]
        while stop+1 < 41 and grown[i, stop+1]: stop += 1
        stop = max(on[0], int(stop*rng.uniform(.75, 1.))); w_ = up[i, :stop+1][::-1]; x = np.linspace(0, 1, len(w_)); f = (.55+.45*layer[i])*(1-np.exp(-x*len(w_)*.0065/how.get('rise', .014))); head_ = k.mid+w_*(k.at(k.skull, w_)+.001+np.maximum(k.at(k.hair, w_)-k.at(k.skull, w_)-.003, 0)*f)[:, None]
        p = [head_[-1]]; th, y = t[i], head_[-1][1]; drift = float(rng.normal(0, .10))          # down: straight, a little aside, never across the face
        while y > end[i]:
            y -= .008; near_ = look(has, np.array([th]), np.array([y]))[0]
            if near_ < .5:
                side = np.array([-.10, .10]); pull = look(has, th+side, np.full(2, y)); th += .035*np.sign(pull[1]-pull[0]) if abs(pull[1]-pull[0]) > .05 else .02*np.sign(th)*(abs(th) < 1.9)
            th += drift*.008/.12; R_ = look(out_, np.array([th]), np.array([y]))[0]; R_ = R_-(1-layer[i])*how.get('thick', .035); p.append([axis[0]+np.sin(th)*R_, y, axis[2]+np.cos(th)*R_])
        q = np.vstack([head_[:-1], np.array(p)]); lines.append((q, layer[i], len(head_)))
    # nothing goes through neck or shoulders: it lies on them
    rows = how.get('rows', 26); made = []
    for q, l, joint in lines:
        for _ in range(12): q[1:-1] = .5*q[1:-1]+.25*(q[2:]+q[:-2])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; x = np.linspace(0, s[-1], rows); made.append((np.stack([np.interp(x, s, q[:, j]) for j in range(3)], 1), x, l))
    P = np.concatenate([q for q, _, _ in made]); d, f, c = igl.point_mesh_squared_distance(P, X, F)[:3]; nn = BN[f]; h = np.sign(((P-c)*nn).sum(1))*np.sqrt(d); room = .004+.012*np.repeat([l for _, _, l in made], rows); hang = P[:, 1] < eyes-.03; P = np.where(((h < room) & hang)[:, None], c+nn*room[:, None], P)
    print('hanging: %d locks to a cut at %.2f m, a tenth of them no longer than %.0f cm, the middle %.0f' % (len(made), low, 100*np.quantile([x[-1] for _, x, _ in made], .1), 100*np.median([x[-1] for _, x, _ in made])))
    return [dict(p=P[i*rows:(i+1)*rows], u=unit(P[i*rows:(i+1)*rows]-k.mid), s=x, layer=l, up=.5, kind=5) for i, (_, x, l) in enumerate(made)]


def aside(ok):
    """For each pixel, how many pixels along its row the nearest one is that will do: 0 where it does itself, or where none in the row does."""
    x = np.arange(ok.shape[1]); out = np.zeros(ok.shape, np.float32)
    for y in range(ok.shape[0]):
        w = np.flatnonzero(ok[y])
        if len(w): i = np.searchsorted(w, x).clip(0, len(w)-1); j = (i-1).clip(0); near = np.where(np.abs(w[i]-x) < np.abs(w[j]-x), w[i], w[j]); out[y] = near-x
    return out


def framed(NAME, eyes, mid, forward=.05):
    """Hair that frames a face, from the pictures from the front and from three quarters: a function that moves the points of a lock sideways until those before the head lie where the
    picture shows hair, and not on the face or the wall, and those behind it at least not on the wall. A whole lock moves together."""
    import hairmask; from picture import panels
    a, cut, masks = panels(ROOT+f'pictures/{NAME}/face.png'); V = np.load(ROOT+NAME+'/views.npz'); top, far = V['top'], float(V['far']); views = []
    for i, n in enumerate(('front', 'turned')):
        img = a[:, cut[i]:cut[i+1], ::-1].astype(np.float32); hair_ = hairmask.hair(img) > .5; who = masks[i][:, cut[i]:cut[i+1]] | hair_; views.append((dict(r=V['r_'+n], t=V['t_'+n]-[cut[i], 0], s=float(V['s_'+n])), aside(hair_), aside(who), int(np.quantile(np.where(hair_)[0], .992))))
        if i == 0: over = hair_
    def f(p):
        for i, (cam, front, any_, last) in enumerate(views):          # from the front sideways, from three quarters in depth: neither undoes the other
            q = seen(p, cam, top, far); h, w = front.shape; y, x = np.clip(q[:, 1].round().astype(int), 0, last), np.clip(q[:, 0].round().astype(int), 0, w-1); on = (p[:, 1] < eyes+.055) & (q[:, 0] > 2) & (q[:, 0] < w-3); before = p[:, 2] > mid[2]+.015
            way = np.array([1., 0, 0]) if i == 0 else np.array([0, 0, 1.]); d = np.where(before, front[y, x], any_[y, x] if i == 0 else 0)/cam['s']*on/(cam['r'][0]@way); d = np.clip(d, -.08, .08) if i == 0 else np.clip(d, -.045, 0)
            for _ in range(3): d = np.where(np.abs(d) > np.abs(cv2.blur(d.astype(np.float32)[:, None], (1, 5))[:, 0]), d, cv2.blur(d.astype(np.float32)[:, None], (1, 5))[:, 0])
            p = p+way*d[:, None]
        most = mid[2]+forward+.045*ease((p[:, 1]-eyes+.05)/.06); p = p.copy(); p[:, 2] = np.where(p[:, 1] < eyes+.01, np.minimum(p[:, 2], most), p[:, 2]); return p          # beside the cheek, not over it
    def hidden(p): q = seen(p, views[0][0], top, far).round().astype(int); h, w = over.shape; return over[q[:, 1].clip(0, h-1), q[:, 0].clip(0, w-1)].mean() > .9          # an ear that shows takes away a fifth of its own points
    f.hidden = hidden; return f


def cut_line(NAME):
    """How far down hair hangs, in metres: the end of it in the three pictures of the face."""
    import hairmask; from picture import panels
    a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); V = np.load(ROOT+NAME+'/views.npz'); out = []
    for i, n in enumerate(('front', 'turned', 'right')): h = hairmask.hair(a[:, cut[i]:cut[i+1], ::-1].astype(np.float32)) > .5; y = np.where(h)[0]; out.append(V['top'][1]-(np.quantile(y, .992)-V['t_'+n][1])/float(V['s_'+n]))
    return float(np.median(out))


def swing(k, rng, how):
    """Waves and curls. Neighbours swing together: where in its swing a lock begins is a smooth field over the head. Returns a function of where a lock is, how far along it and which way is sideways."""
    size, length, coil = how.get('wave', [.0026, .055, 0.]); n = rng.normal(size=k.shape); phase = k.even(np.dstack([n, rng.normal(size=k.shape)]).astype(np.float32), how.get('together', .013)); phase = np.arctan2(phase[..., 0], phase[..., 1])          # an angle, so that it closes on itself
    def f(u, s, side, up, much, own):
        a = float(np.arctan2(np.sin(k.at(phase, u[:1])[0]), np.cos(k.at(phase, u[:1])[0])))+own*.55; t = 2*np.pi*s/(length*(1+.18*own))+a; grow = np.clip(s/(length*.55), 0, 1)*much*size*(1+.25*own); return side*(np.sin(t)*grow)[:, None]+up*((np.cos(t)-np.cos(a)*np.clip(1-s/length, 0, 1))*grow*(.45+.55*coil))[:, None]
    return f


def locks(k, rng, way, cover, how, eyes):
    """Every lock from its root: directions, height between skull (0) and outside (1), width, and how it looks."""
    edge = k.P[cv2.morphologyEx((k.M > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3))) > 0]; depth = cKDTree(edge).query(k.P, workers=-1)[0]*np.where(k.M > .5, 1, -1); depth = depth.astype(np.float32); inward = k.even(depth, .006); g = np.stack(np.gradient(inward), -1); du = unit(np.gradient(k.D, axis=1)); dv = unit(np.gradient(k.D, axis=0)); cs = np.maximum(np.cos(k.E), .05)[:, None]; inward = flat(dv*g[..., :1]+du*(g[..., 1]/cs)[..., None], k.D)
    top = k.P[..., 1].max(); front = k.P[..., 2].max(); brow = (ease((k.P[..., 1]-eyes-.030)/.020)*ease((k.P[..., 2]-front+.085)/.03)).astype(np.float32); high = ease((k.P[..., 1]-top+.10)/.06).astype(np.float32); long = how.get('long', 1.); rows = how.get('rows', 15); sets = []
    fringe = cover & ((k.P[..., 1] > eyes-.012) & (k.P[..., 2] > front-.075) | bool(how.get('hangs', 0))) & (how.get('fringe', 9.) > 0);          # `hangs`: long hair, which hangs free all round cover = (k.M > .5) & cover | fringe | (depth > -.007) & (k.M <= .5)          # past its line hair hangs over the brow; elsewhere only its tips do
    over_brow = ((k.P[..., 1] > eyes-.030) & (k.P[..., 2] > front-.075)).astype(np.float32); cover_far = cv2.dilate(cover.astype(np.uint8), np.ones((17, 17))).astype(np.float32)          # the tips of some go past where the hair as a whole ends
    # 1. the outside of the hair: from places all over it back to where they come from, then down their whole way
    u = scattered(k, rng, (cover & ((k.M > .5) | fringe))*(1+.7*high+.8*brow+how.get('fringe', 9.)*(fringe & (k.M < .5))), how.get('locks', 620)); up = k.at(high, u); f = k.at(brow, u); n = len(u); hang = k.at(k.M, u) < .5; back = (.016+.045*up+.030*f)*long*rng.uniform(.7, 1.3, n); past = walk(k, u, way, back+.045, 32, turned=-1.); grown = k.at(k.M, past) > .5; s = np.linspace(0, 1, 33)[None]*(back+.045)[:, None]
    root = np.zeros(n, int); ok = np.zeros(n, bool)
    for i in range(n):          # as far back as asked, but never out over a hairline, and always to where hair does grow
        on = np.flatnonzero(grown[i])
        if not len(on): continue
        a = on[0]; b = a
        while b+1 < 33 and grown[i, b+1] and s[i, b+1] < max(back[i], s[i, a]+(.020 if hang[i] else .006)): b += 1
        root[i], ok[i] = b, True
    u, up, f, back = past[np.arange(n), root][ok], up[ok], f[ok], s[np.arange(n), root][ok]; n = len(u); hang = hang[ok]; length = back+(.020+.050*up+.018*f*(~hang)+.042*hang)*long*rng.uniform(.75, 1.25, n); sets += [(u[q], length[q], rng.random(q.sum())**.7, up[q], c) for q, c in ((~hang, 0), (hang, 3))]
    # 2. the hairline: finer locks, close together, that rise off the skin
    band = np.exp(-((depth-.004)/.0045)**2)*(depth > -.0005); u = scattered(k, rng, (band*np.maximum(.45+.55*brow, ease((.02-k.P[..., 2])/.03)*ease((eyes-.02-k.P[..., 1])/.03))).astype(np.float32), how.get('line', 260)); up = k.at(high, u); f = k.at(brow, u); length = (.022+.040*f)*long*rng.uniform(.6, 1.2, len(u)); sets.append((u, length, rng.uniform(.25, .95, len(u)), up, 1))
    # 3. single hairs that stand off
    u = scattered(k, rng, (k.M > .9)*(.25+high+.5*brow).astype(np.float32), how.get('single', 170)); sets.append((u, rng.uniform(.045, .085, len(u))*long, rng.uniform(.9, 1., len(u)), k.at(high, u), 2))
    # 4. tight curls: ringlets of two or three turns all over the outside, instead of long locks
    if how.get('ringlets', 0):
        full = np.clip((depth+.005)/.004, 0, 1)*(1+1.6*np.exp(-(depth/.010)**2))*(cover | (k.M > .5) | (depth > -.003));u = scattered(k, rng, full.astype(np.float32), how['ringlets']); sets = [(u, how.get('turns', 2.4)*how.get('wave', [.0045, .013, 1.])[1]*rng.uniform(.7, 1.3, len(u)), rng.random(len(u)), k.at(high, u), 4)]
    out = []
    for u, length, layer, up, kind in sets:
        if not len(u): continue
        def start(q, way_, s, share={0: .45, 1: 1., 2: .45, 3: 0., 4: 0.}[kind]):          # over the brow hair leaves its line upwards, and only then falls the way it is combed
            b = share*k.at(brow, q)*np.exp(-(s/.016)**2)*np.exp(-np.maximum(k.at(depth, q), 0)/.020); return way_*(1-b)[:, None]+k.at(inward, q)*b[:, None]
        w = walk(k, u, way, length, 30, start); x = np.linspace(0, 1, 31)
        away = k.at(k.hair, w); sane = away < away[:, :1]*(1.4 if not how.get('hangs', 0) else 9.); beyond = k.at(cover_far, w) > .5;          # under the nape the way out from the middle runs on into the back
        spill = rng.random(len(u)) < (.75 if kind == 3 else .35); inside = (k.at(cover.astype(np.float32), w) > .5) | (k.at(k.M, w) > .5) | (beyond & spill[:, None] & (k.at(over_brow, w) > .5)); inside &= sane; f_ = unit(np.diff(w, axis=1)); bend = np.ones_like(inside); bend[:, 4:] = np.cumprod((f_[:, 3:]*f_[:, :-3]).sum(-1) > .35, 1); go = np.cumprod(inside & (bend > 0), 1); end = go.sum(1)-1
        for i in range(len(u)):
            if kind != 4 and end[i]*length[i]/30 < (.055 if kind == 0 and how.get('hangs', 0) else .012): continue
            if kind == 0 and how.get('hangs', 0) and k.at(brow, w[i, end[i]][None])[0] > .3 and k.at(depth, w[i, end[i]][None])[0] < .010: continue          # long hair has no stubs that end over the brow
            q = np.linspace(0, end[i] if kind != 4 else 30, rows); c = np.stack([np.interp(q, np.arange(31), w[i, :, j]) for j in range(3)], 1)
            for _ in range(2): c[1:-1] = .5*c[1:-1]+.25*(c[2:]+c[:-2])
            out.append(dict(u=unit(c), s=q/30*length[i], layer=layer[i], up=up[i], kind=kind))
    return out, depth, brow, high


def threads(rng, wide, tall, count, ends, thick, heads=3, root=.0, uneven=.0, taper=.40):
    """Hairs side by side that draw together and end one by one. How dense they are, and how light each one is along all its length."""
    y = np.linspace(0, 1, tall); x = np.arange(wide)[None]+.5; a = np.zeros((tall, wide), np.float32); tone = np.full((tall, wide), 1-uneven, np.float32); to = rng.uniform(.25, .75, heads)*wide; all_ = np.interp(y, np.linspace(0, 1, 5), rng.normal(0, wide*.030, 5))
    for i in rng.permutation(count):
        x0 = (.06+.88*(i+rng.uniform(.1, .9))/count)*wide; end = rng.uniform(*ends)*(1-.25*abs(2*x0/wide-1)**1.5); goal = to[np.abs(to-x0).argmin()]+rng.normal(0, wide*.05); pull = np.clip((y-.25)/.75, 0, 1)**1.4*rng.uniform(.5, .95); wave = all_+np.interp(y, np.linspace(0, 1, 4), rng.normal(0, wide*.020, 4))
        c = np.clip(x0+(goal-x0)*pull+wave, 1.5, wide-1.5); w = thick*rng.uniform(.7, 1.3)*np.clip((end-y)/taper, 0, 1)**.6*np.clip((y-rng.uniform(0, 1)*root)/.06+(root == 0), 0, 1); on = np.clip(w[:, None]/2+.5-np.abs(x-c[:, None]), 0, 1)*np.minimum(1, w/.6)[:, None]
        own = np.exp(rng.normal(0, uneven))*(1+.35*uneven*np.sin(6.28*(y*rng.uniform(.6, 1.6)+rng.random()))); tone = tone*(1-on)+own[:, None]*on; a = np.maximum(a, on)
    return a, tone


def grow(NAME):
    import fast_simplification as fs; from rig import unpose, turn as turned
    mk = settings(NAME); how = {**mk['hair'], **mk['groom']}; k = Head(NAME); R = ROOT+NAME+'/'; W = np.load(R+'wrap.npz', allow_pickle=True); rng = np.random.default_rng(11); V = np.load(R+'views.npz'); eyes = float(np.nanmean(np.load(R+'fine.npz')['scan'][468:478, 1])); import combed
    if how.get('tail', 0): k.M = combed.without_strands(k)
    balls = np.load(R+'rest.npz', allow_pickle=True); balls = [balls['J'][[str(n) for n in balls['names']].index(n)] for n in ('LeftEye', 'RightEye')]; k.M = k.M*combed.beside_eyes(k.P, balls)
    if how.get('tail', 0): k.M = k.M*combed.at_the_nape(k.P, balls[0][1], k.mid)
    way, cover = flow(k, NAME); tail = None if not how.get('tail', 0) else combed.Braid(how['braid'], k, W['X'].astype(float), W['F'].astype(np.int64), eyes) if how.get('braid') else combed.Tail(NAME, mk['picture'].get('tie'), k.mid, how.get('wide', 1.1)); way = combed.to_the_tie(k, tail) if tail else way; gap = k.hair-k.skull; warm = np.array(how.get('warm', [1, 1, 1]), np.float32)
    hangs = bool(how.get('hangs', 0)) and not how.get('parted', 0) and not tail;          # loose hair: tress.py. What is combed or tied goes by combed.py
    near_ears = W['X'][(np.abs(W['X'][:, 0]) > .074) & (np.abs(W['X'][:, 1]-eyes) < .045) & (W['part'] == 'head')]; over = ()
    if hangs: import tress; skin_ = tress.Skin(W['X'], W['F']); frame = framed(NAME, eyes, k.mid, how.get('forward', .05)); over = tuple(x for x in (-1, 1) if frame.hidden(near_ears[near_ears[:, 0]*x > 0])); under_ = [near_ears[near_ears[:, 0]*x > 0] for x in over]; near_ears = near_ears[~np.isin(np.sign(near_ears[:, 0]), over)]; print('hair over the ear on', over)
    cards, depth, brow, high = locks(k, rng, way, cover, how, eyes); cards += combed.tailed(k, rng, how, tail, W['X'].astype(float), W['F'].astype(np.int64), eyes) if tail else combed.parted(k, rng, how, np.array(mk['parting'], float), cut_line(NAME), W['X'].astype(float), W['F'].astype(np.int64), eyes, np.isin(W['part'], ['trunk', 'neck']) if how.get('shoulders', 0) else None) if how.get('parted', 0) else curtain(k, rng, way, how, NAME, eyes, over) if hangs else []; crown_ = float(k.P[..., 1].max()); print('fringe: %d locks' % sum((k.at(k.M, c['u'][-3:]) < .3).any() and c['kind'] in (0, 3) for c in cards)); print('locks %d, of them %d in the hairline' % (len(cards), sum(c['kind'] == 1 for c in cards)))
    # what was photographed, as a field: picture.py keeps it by direction already
    pic = np.asarray(Image.open(R+mk['stem']+'_u0_v0_diffuse.png').convert('RGB')).astype(np.float32); pic = pic[:len(pic)//2][::-1]; h, w_ = pic.shape[:2]; el = V['el']
    def photo(u): y = (np.arcsin(np.clip(u[..., 1], -1, 1))-el[0])/(el[-1]-el[0])*(h-1); x = (np.arctan2(u[..., 0], u[..., 2])+np.pi)/(2*np.pi)*(w_-1); return cv2.remap(pic, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    all_ = photo(k.D); hairy = (k.M > .9) & cover; mean = np.median(all_[hairy], 0); light = mean@LUM; shade = float(np.clip(1.15-light/115, .35, 1)); vivid = float(np.clip(1.3-light/200, .8, 1.1)); least = float(np.clip(light/130, .35, .62))          # fair hair lets light through: its depths are never black, and one lock is less unlike the next
    S = k.even(k.mid+k.D*k.hair[..., None], .010); Ns = np.cross(np.gradient(S, axis=1), np.gradient(S, axis=0)); Ns = unit(Ns)*np.sign((Ns*k.D).sum(-1, keepdims=True)); Ns = unit(k.even(Ns.astype(np.float32), .006)); lay = ease(depth/.028); Ns = unit(Ns*lay[..., None]+k.N*(1-lay[..., None])).astype(np.float32); Ns[-3:] = [0, 1, 0]
    own_ = how.get('streaks', .25); free_calm = .2 if tail else 1.; waves = swing(k, rng, how)
    if not hangs: frame = framed(NAME, eyes, k.mid, how.get('forward', .05)) if how.get('hangs', 0) else None; frame = combed.above(frame, float(W['X'][np.isin(W['part'], ['trunk']) & (np.abs(np.abs(W['X'][:, 0])-.10) < .015), 1].max())+.01, k.mid) if frame and how.get('shoulders', 0) else frame; frame = combed.tucked(combed.from_the_sides(NAME, how['tucked']), k.mid, eyes, frame, (W['X'].astype(float), W['F'][np.ptp(W['X'][W['F']][..., 1], axis=1)+np.abs(W['X'][W['F']][..., 1].mean(1)-eyes+.16) < .15].astype(np.int64))) if how.get('tucked', 0) else frame          # combed.py: hair that is combed and put behind the ears
    # pictures of the locks
    SIDE, WIDE, TALL = (4096, 64, 256) if hangs else (4096, 48, 320); across = SIDE//WIDE; atlas = np.zeros((SIDE, SIDE, 4), np.float32); near_ears = near_ears if hangs else W['X'][ears() if how.get('tucked', 0) else (np.abs(W['X'][:, 0]) > .074) & (np.abs(W['X'][:, 1]-eyes) < .045) & (W['part'] == 'head')]; near_ear = cKDTree(near_ears) if len(near_ears) else None; made = []; order = rng.permutation(len(cards))[:across*(SIDE//TALL)]
    for a, i in enumerate(order):
        c = cards[i]; u = c['u']; m = len(u); x = np.linspace(0, 1, m); l = c['layer']; line_ = c['kind'] == 1; curl = c['kind'] == 4; loose = c['kind'] == 2; L = c['s'][-1]; r0 = k.at(k.skull, u); r1 = k.at(k.hair, u); f = l*(1-np.exp(-c['s']/how.get('rise', .014))) if line_ else (np.full(m, .70+.34*l)+.25*np.exp(-np.maximum(k.at(depth, u[:1])[0], 0)/.006) if curl else (.45+.55*l)*(1-np.exp(-c['s']/how.get('rise', .014)*1.2))); off_ = rng.uniform(.002, .011)*np.sin(np.pi*x*rng.uniform(.55, 1.))**1.5 if loose else 0.
        f = 1-(1-f)*np.minimum(1, how.get('thick', .035)/np.maximum(r1-r0, 1e-3)) if how.get('hangs', 0) and not line_ else f          # hair on shoulders is a curtain as thick as `thick`, not a block down to the neck
        swing_ = L/.09; n = k.at(Ns, u); lift = (.0004+.0050*l*swing_*(.4+.6*c['up']))*np.sin(np.pi*np.clip(x*1.04, 0, 1))+rng.normal(.0006, .0018)*swing_*x**3; p = k.mid+u*(r0+.0006+np.maximum(r1-r0-.0012, 0)*f+lift*(.25+.75*f)+off_)[:, None]
        if 'p' in c: p = c['p'].copy(); n = c['n'] if 'n' in c else unit(np.where((p[:, 1] < eyes)[:, None], unit((p-k.mid)*[1, .15, 1]), n))
        free_ = ease((eyes+.045-p[:, 1])/.07) if how.get('hangs', 0) else 1.          # combed flat over the head, waves begin where hair hangs
        fw = unit(np.gradient(p, axis=0)); side = np.cross(n, fw); side = unit(side)          # a lock may bring its own way out (`n`), breadth, colour and share of the waves (`calm`): combed.py
        if curl:
            size, pitch, _ = how.get('wave', [.0045, .013, 1.]); size, pitch, t = size*rng.uniform(.75, 1.3), pitch*rng.uniform(.8, 1.25), rng.random()*2*np.pi; t = t+rng.choice([-1, 1])*2*np.pi*c['s']/pitch; axis = unit(fw+n*rng.normal(.25, .35)+side*rng.normal(0, .5)); a_ = unit(np.cross(axis, n+1e-3)); b__ = np.cross(axis, a_); out_ = a_*np.cos(t)[:, None]+b__*np.sin(t)[:, None]; p = p[:1]+axis*(c['s']*.45)[:, None]+out_*(size*(1-.45*x**2))[:, None]
        elif c.get('calm', free_calm) > 0: p = p+c.get('calm', free_calm)*waves(c.get('kin', u), c['s'], side, n, .35+.65*c['up'] if how.get('sides_flat', 1) else 1., rng.normal(0, .5))*np.reshape(.15+.85*free_ if how.get('hangs', 0) else 1., (-1, 1))+side*c.get('calm', free_calm)*(rng.normal(0, .0016)*swing_*np.sin(np.pi*(x*rng.uniform(1., 1.9)+rng.random()))*np.clip(x*3, 0, 1))[:, None]
        for _ in range(0 if curl or c['kind'] == 5 else 2): p[1:-1] = .5*p[1:-1]+.25*(p[2:]+p[:-2])
        if how.get('hangs', 0) and not loose: d_ = p-k.mid; l_ = np.linalg.norm(d_, axis=1); most = k.at(k.hair, d_/l_[:, None])+.002; p = np.where(((l_ > most) & (p[:, 1] > eyes-.02))[:, None], k.mid+d_/l_[:, None]*most[:, None], p)          # waves stay inside the outline of the head
        if hangs and not line_:
            before = ease((p[:, 2]-k.mid[2])/.02)*ease((eyes+.075-p[:, 1])/.035)*ease((p[:, 1]-eyes+.09)/.04); least_ = .0008+(.003+.009*l)*ease((eyes+.035-p[:, 1])/.03)
            for e_ in under_: p = tress.spanned(p, e_, .002+.010*l)
            for _ in range(0 if loose else 3): p = tress.steady(p, skin_.laid(p+tress.steady(p, frame(p)-p, .020), least_, .005+.009*l+.035*(1-ease((p[:, 2]-k.mid[2]-.015)/.045)), before), .007)
            n = unit(n*(1-before[:, None])+skin_.under(p)[2]*before[:, None])
            if c['kind'] == 5:          # the ends turn in, neighbours in one tuft
                size, over, tuft = how.get('tips', [.007, .06, .024]); t = np.arctan2(p[-1, 0]-k.mid[0], p[-1, 2]-k.mid[2]); R_ = np.hypot(p[-1, 0]-k.mid[0], p[-1, 2]-k.mid[2]); j = round(t*R_/tuft); to = (j+.35*np.sin(j*12.9898))*tuft-t*R_
                p = skin_.laid(p+tress.ends(tress.along(p), side, unit(n*[1, .1, 1]), size*rng.uniform(.6, 1.4), over, np.sin(j*78.233)+rng.normal(0, .3), .55*to), least_); p, cut_ = tress.landed(p, skin_, eyes-.13, .006); n = n[cut_]; u = u[cut_]; f = f[cut_]; r1 = r1[cut_]
        elif not hangs and frame is not None and not line_ and not loose: p = frame(frame(p))
        if near_ear is not None and near_ear.query(p)[0].min() < .0035 and 'solid' not in c: continue
        if np.abs(p-k.mid).max() > .9 or np.linalg.norm(np.diff(p, axis=0), axis=1).max() > .06: continue          # one that has run away
        if 'solid' not in c and combed.over_the_throat(p-[k.mid[0], 0, 0], eyes, k.mid[2]): continue
        n = unit(out_*.75+n*.5) if curl else n; fw = unit(np.gradient(p, axis=0)); side = unit(np.cross(n, fw)); roll = rng.normal(0, .25)*np.interp(x, [0, .4, 1], [.2, 1, 1]); s2 = side*np.cos(roll)[:, None]+n*np.sin(roll)[:, None]; tilt = unit(n+side*rng.normal(0, .26)); wide = (rng.uniform(.0050, .0085) if line_ or loose else rng.uniform(.0040, .0068)*how.get('broad', 1.) if curl else how.get('broad', 1.)*rng.uniform(.85, 1.3)*(.0105+.004*(c['up'] > .3)))*np.interp(x, [0, .15, .7, 1], [.35 if hangs else .8, 1, .95, .45] if not curl and c['kind'] != 5 else ([.4, 1, 1, .8] if hangs else [.8, 1, 1, .8]) if not curl else [.35, 1, .8, .15])/2; wide = wide*c.get('slim', 1.)*(np.interp(c['s'], [0, c['fine']], [.3, 1]) if c.get('fine', 0) else 1.)          # combed back from the hairline a lock begins as a few hairs, not as a flap
        if 'solid' in c: side = s2 = c['side']; tilt = n; wide = np.full(m, c['broad'])
        t = np.linspace(0, 1, TALL); look_ = c.get('look', u); uu = unit(np.stack([np.interp(t, x, look_[:, j]) for j in range(3)], 1)); across_ = np.stack([np.interp(t, x, side[:, j]*wide/r1) for j in range(3)], 1); C = cv2.GaussianBlur(photo(unit(uu[:, None]+across_[:, None]*np.linspace(-1, 1, WIDE)[None, :, None])).astype(np.float32) if 'paint' not in c else c['paint'](np.stack([np.interp(t, x, p[:, j]) for j in range(3)], 1)[:, None]+np.stack([np.interp(t, x, side[:, j]*wide) for j in range(3)], 1)[:, None]*np.linspace(-1, 1, WIDE)[None, :, None]).astype(np.float32), (0, 0), sigmaX=2.5, sigmaY=9);          # streaks of the picture run through a lock, not only from lock to lock
        Y = C@LUM; Y = light*np.clip(Y/light, least, 3.4)**vivid*np.exp(rng.normal(0, .16*(.5+.5*shade)))
        if hangs: C = .5*cv2.GaussianBlur(C, (0, 0), sigmaX=2, sigmaY=TALL*.07)+.5*cv2.GaussianBlur(C, (0, 0), sigmaX=6, sigmaY=TALL*.28); Y = light*np.clip(C@LUM/light, least*.7, 2.1)**(vivid*1.3)*np.exp(rng.normal(0, .16*(.5+.5*shade)))          # a lighter lock is lighter for a long way
        if 'even' in c: Y = evened(Y, light, c['even'])
        keep_ = c.get('streaks', own_); C = C*keep_*(Y/np.maximum(C@LUM, 1))[..., None]+Y[..., None]*(mean/light)*(1-keep_)
        al, tone = tress.strands(rng, WIDE, TALL, 44, 1.8, root=.16, last=.30 if c['kind'] == 5 else .45, tufts=rng.integers(2, 5)) if hangs and c['kind'] in (0, 3, 5) else threads(rng, WIDE, TALL, 13 if line_ or curl else 5 if loose else int(23*max(how.get('broad', 1.), 1)), c.get('ends', how.get('ends', (.86, 1.))) if c['kind'] == 5 else (.6, 1.) if line_ or curl else (.4, .97) if loose else (.62, 1.), 1.9 if line_ else 2.2/max(how.get('broad', 1.), 1)**.8, heads=rng.integers(1, 4), root=c.get('root', .16 if line_ else .10), uneven=.14+.16*shade, taper=c.get('taper', how.get('taper', .40)) if c['kind'] == 5 else .40); C, al, tone = (C*0+np.array(c['solid'], np.float32)/warm, al*0+1, tone*0+1) if 'solid' in c else (C*c.get('light', 1.), al, tone); x0, y0 = a % across*WIDE, a//across*TALL; atlas[y0:y0+TALL, x0:x0+WIDE, :3] = (contrasted(C*warm, how.get('contrast', 1.) if 'even' not in c else 1., light*float(np.dot(np.broadcast_to(warm, 3), LUM))) if 'solid' not in c and 'paint' not in c else C*warm)*tone[..., None]; atlas[y0:y0+TALL, x0:x0+WIDE, 3] = al*255
        e = np.array([x0+1, x0+WIDE-1])/SIDE; v = 1-(y0+1+x*(TALL-2))/SIDE; dark = 1-shade*(1-np.clip(.38+.62*f/np.maximum(l, .3), 0, 1)*(.55+.45*l)) if 'shade' not in c else np.full(m, 1-shade*(1-c['shade']))
        edge_ = np.vstack([p-s2*wide[:, None], p+s2*wide[:, None]])
        if hangs and not loose: d_ = edge_-k.mid; l_ = np.linalg.norm(d_, axis=1); most = k.at(k.hair, d_/l_[:, None])+.003; edge_ = np.where(((l_ > most) & (edge_[:, 1] > eyes+.03))[:, None], k.mid+d_/l_[:, None]*most[:, None], edge_)          # a ribbon does not stick out sideways over a parting
        made.append(dict(V=edge_, N=np.vstack([unit(tilt-s2*.38), unit(tilt+s2*.38)]), D=np.vstack([flat(fw, tilt)]*2), uv=np.vstack([np.c_[np.full(m, e[0]), v], np.c_[np.full(m, e[1]), v]]), C=np.tile(dark, 2), trail=np.tile(c.get('trail', np.zeros(m)), 2), rows=m, seen=.5 if line_ or loose else .5+.5*l, weight=float(L*(.6+l)*rng.uniform(.7, 1.3)*(1.6 if line_ else .45 if loose else 1)*(99 if 'solid' in c else 1))))
    if hangs:          # the rows where locks bend
        kept = tress.thinned([(c['V'][:c['rows']]+c['V'][c['rows']:])/2 for c in made], how.get('triangles', 46000), [c['seen'] for c in made])
        for c, i in zip(made, kept): both_ = np.r_[i, c['rows']+i]; c.update({q: c[q][both_] for q in ('V', 'N', 'D', 'uv', 'C', 'trail')}, rows=len(i))
    made.sort(key=lambda c: -c['weight']); a_ = atlas[..., 3]; lin = lambda c: (c/255.)**2.2@np.array([.2126, .7152, .0722]); ref = float((lin(atlas[..., :3])*a_).sum()/a_.sum())
    # the closed layer: the skull lifted into the hair, down on the skin at the hairline
    g = how.get('fill', .74)*ease(depth/how.get('ramp', .030))**.8;ground = k.mid+k.D*(k.skull+.0009+np.maximum(gap-.002, 0)*g)[..., None]; st = 4; rows_ = np.arange(0, k.shape[0], st); cols = np.arange(0, k.shape[1], st); on = depth[np.ix_(rows_, cols)] > -.004; Q = ground[np.ix_(rows_, cols)]; nr, nc = len(rows_), len(cols); q = np.arange(nr*nc).reshape(nr, nc); q2 = np.roll(q, -1, 1); F = np.vstack([np.c_[q[:-1].ravel(), q2[:-1].ravel(), q[1:].ravel()], np.c_[q2[:-1].ravel(), q2[1:].ravel(), q[1:].ravel()]]); F = F[on.ravel()[F].all(1)]; from cloth import largest; Vc, Fc = largest(Q.reshape(-1, 3), F); v, f = fs.simplify(Vc.astype(np.float32), Fc.astype(np.int32), target_count=how.get('cap', 4200), agg=3); Vc, Fc = largest(v.astype(float), f.astype(np.int64))
    u = unit(Vc-k.mid); tx = (np.arctan2(u[:, 0], u[:, 2])+np.pi)/(2*np.pi); ty = (np.arcsin(u[:, 1].clip(-1, 1))-k.E[0])/(k.E[-1]-k.E[0]); tri = tx[Fc]; seam = np.ptp(tri, axis=1) > .5; again = np.unique(Fc[seam][tri[seam] < .5]); new = np.full(len(Vc), -1); new[again] = len(Vc)+np.arange(len(again)); Fs = Fc[seam]; Fc[seam] = np.where(tri[seam] < .5, new[Fs], Fs); Vc = np.vstack([Vc, Vc[again]]); tx = np.r_[tx, tx[again]+1]; ty = np.r_[ty, ty[again]]; u = unit(Vc-k.mid); nv = unit(k.at(Ns, u)); if_ = (np.cross(Vc[Fc[:, 1]]-Vc[Fc[:, 0]], Vc[Fc[:, 2]]-Vc[Fc[:, 0]])*nv[Fc[:, 0]]).sum(1).mean() < 0; Fc = Fc[:, ::-1] if if_ else Fc
    Hc, Wc = 1024, 2048; e, a = np.meshgrid(np.linspace(k.E[-1], k.E[0], Hc), np.linspace(-np.pi, np.pi, Wc), indexing='ij'); U = np.stack([np.sin(a)*np.cos(e), np.sin(e), np.cos(a)*np.cos(e)], -1); C = photo(U); Y = C@LUM; wideY = cv2.GaussianBlur(Y, (0, 0), 40); Y2 = np.clip(Y*(light/np.maximum(wideY, 4))**.35, 0, 2.2*light); C = C*.3*(Y2/np.maximum(Y, 1))[..., None]+Y2[..., None]*(mean/light)*.7; deep = k.at(depth, U); Mu = k.at(k.M, U)
    fw = flat(k.at(way, U), U); b_ = np.stack([np.cos(a), 0*a, -np.sin(a)], -1); up_ = np.cross(U, b_); ax, ay = (fw*b_).sum(-1)/np.maximum(np.cos(e), .1), -(fw*up_).sum(-1)*(1 if (up_[Hc//2, Wc//2, 1] > 0) else -1); q = np.hypot(ax, ay)+1e-6; ax, ay = ax/q, ay/q; yy, xx = np.mgrid[0:Hc, 0:Wc].astype(np.float32); lic = rng.normal(size=(Hc, Wc)).astype(np.float32)
    for s in (1, 2, 4, 8): lic = (lic+cv2.remap(lic, (xx+ax*s).astype(np.float32), (yy+ay*s).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)+cv2.remap(lic, (xx-ax*s).astype(np.float32), (yy-ay*s).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP))/3
    lic /= lic.std(); alpha = np.clip((deep-.0050+.0042*lic)/.0050 if not how.get('ringlets', 0) else (deep-.0035+.0022*lic)/.0015, 0, 1); C = C*(1+.10*lic[..., None])*(1-shade*.55*(1-ease(deep/.03)))[..., None]; Image.fromarray(np.dstack([contrasted(C*warm, how.get('contrast', 1.), light*float(np.dot(np.broadcast_to(warm, 3), LUM)), C.shape[0]/45), alpha*255]).clip(0, 255).astype(np.uint8)).save(R+'out/hairbase_albedo.png'); big = cv2.GaussianBlur(lin(C*warm).astype(np.float32), (0, 0), 16)
    Image.fromarray(np.dstack([np.sqrt(big)*255, big*0, big*0+255]).clip(0, 255).round().astype(np.uint8)).resize((512, 256), Image.BOX).save(R+'out/hairbase_surface.png')
    h_ = np.clip((Y-cv2.GaussianBlur(Y, (0, 0), 3))/np.maximum(cv2.GaussianBlur(Y, (0, 0), 12), 6), -.6, .6); gx, gy = cv2.Sobel(h_, cv2.CV_32F, 1, 0)/8, cv2.Sobel(h_, cv2.CV_32F, 0, 1)/8; ac = -ay*gx+ax*gy; nm = np.dstack([ac*0, np.clip(ac*1.6, -.6, .6)]); nz = np.dstack([nm, np.sqrt(1-(nm**2).sum(-1))]); Image.fromarray(((nz*.5+.5)*255).round().clip(0, 255).astype(np.uint8)).save(R+'out/hairbase_normal.png')
    Image.fromarray(atlas.clip(0, 255).astype(np.uint8)).save(R+'out/hair_albedo.png'); Image.fromarray(np.full((8, 8, 3), (round(np.sqrt(ref)*255), 0, 255), np.uint8)).save(R+'out/hair_surface.png'); Image.fromarray(np.full((8, 8, 3), (255, 128, 255), np.uint8)).save(R+'out/hair_flow.png')
    o = np.cumsum([0]+[2*c['rows'] for c in made]); FF = []
    for c, b in zip(made, o): m = c['rows']; i = np.arange(m-1); FF.append(np.stack([np.c_[b+i, b+m+i, b+i+1], np.c_[b+m+i, b+m+i+1, b+i+1]], 1).reshape(-1, 3))
    J_ = lambda q: np.concatenate([c[q] for c in made]); n_ = len(J_('C')); dc = k.at(depth, u)
    parts = {'hair': dict(V=J_('V'), F=np.vstack(FF), N=J_('N'), D=J_('D'), uv=J_('uv'), C=np.c_[J_('C'), np.full(n_, .4)]), 'hairbase': dict(V=Vc, F=Fc, N=nv, D=flat(k.at(way, u), nv), uv=np.c_[tx, ty], C=np.c_[1-shade*(.58-.40*ease(dc/.03)), np.full(len(Vc), .4)])}
    names = [str(x) for x in np.load('mhr/assets/rig.npz')['joint_names']]; rest = np.load(R+'rest.npz', allow_pickle=True); fin = {}
    for n, q in parts.items():
        w = np.zeros((len(q['V']), len(names))); y0, y1 = W['state'][names.index('c_neck'), 1]/100, W['state'][names.index('c_head'), 1]/100; t = ease((q['V'][:, 1]-y0)/(y1-y0+.01)); w[:, names.index('c_head')] = t; w[:, names.index('c_neck')] = 1-t; from rig import FOLD
        if how.get('hangs', 0):          # what lies on the shoulders goes with them
            t = ease((q['V'][:, 1]-y0+.12)/(y1-y0+.13)); low_ = np.interp(q['V'][:, 1], [y0-.24, y0-.10], [.5, 0]); w[:] = 0; w[:, names.index('c_head')] = t; w[:, names.index('c_neck')] = (1-t)*.25; w[:, names.index('c_spine3')] = (1-t)*.75*(1-low_); w[:, names.index('c_spine2')] = (1-t)*.75*low_
        if tail and not how.get('braid'): w[:] = 0; w[:, names.index('c_head')] = 1          # all of it goes with the head, and trails
        if how.get('braid'): t = ease((q['V'][:, 1]-y0+.12)/(y1-y0+.13)); low_ = np.interp(q['V'][:, 1], [y0-.24, y0-.10], [.5, 0]); w[:] = 0; w[:, names.index('c_head')] = t; w[:, names.index('c_neck')] = (1-t)*.25; w[:, names.index('c_spine3')] = (1-t)*.75*(1-low_); w[:, names.index('c_spine2')] = (1-t)*.75*low_          # a plait lies on the chest
        w = w@FOLD; V_, inv = unpose(q['V'], w, rest['M']); fin.update({n+'/V': V_, n+'/N': turned(q['N'], inv), n+'/D': turned(q['D'], inv), n+'/W': w, n+'/F': q['F'], n+'/uv': q['uv'], n+'/C': q['C']})
    fin['rows'] = np.array([c['rows'] for c in made]); fin.update({'hair/trail': J_('trail')} if tail else {}); np.savez_compressed(R+'hair_rest.npz', **fin); print('triangles: closed layer', len(Fc), 'locks', len(parts['hair']['F']))


if __name__ == '__main__':
    for step in sys.argv[2:] or ['hairline', 'grow']: print('==', step, flush=True); globals()[step](sys.argv[1])
