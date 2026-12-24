"""Shoes out of pictures of somebody wearing them: python cobbler.py NAME AS

The side view gives a shoe its outline, the front and the back view give it its breadth at every height, the foot inside
gives it the way it bends. Between the outline and the middle it is round as a last is. The colour comes from whichever view
looks at a place most squarely; the side that nobody sees gets the mirror image of the other. Under trouser legs the shaft is
drawn on upwards from what shows of it.

What a small picture does not hold is not made up: laces and stitches are colour here, not shape. `shoes` in NAME.json says
what has to be read off the side view by eye, in centimetres: `thick` (how high the bare sole stands over the ground), `heel` (how
long the heel is), `arch` (the gap before it), `welt` (where the upper begins, at the heel and at the toe) and `shaft` (its height).

Writes $ATUM_HUMANS/shod/AS.jpg, AS_plain.jpg, AS_relief.png and NAME/worn_shod_AS.npz.
"""
import sys
from outfit import *
from fit import transfer
from patterns import filled
OUT = ROOT+'shod/'


def outline(img, wall, box, up=4, thick=None):
    """The edge of a thing before an even wall, to a fraction of a pixel: its contour in pixels of the picture."""
    x0, y0, x1, y1 = box; a = cv2.resize(img[y0:y1, x0:x1], None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC); d = np.linalg.norm(cv2.cvtColor((a/255).clip(0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)-wall, axis=2); m = nd.binary_fill_holes(cv2.GaussianBlur(d, (0, 0), up*.5) > 17); l, n = nd.label(m); m = l == 1+np.argmax(np.bincount(l.ravel())[1:]); return m


def rows(m, up, y0, x0):
    """Left and right end of every row, in pixels of the picture."""
    y = np.flatnonzero(m.any(1)); a = m[y].argmax(1); b = m.shape[1]-1-m[y][:, ::-1].argmax(1); return y/up+y0, a/up+x0, b/up+x0


def shape(s, r, shaft=17.):
    """The shoe in centimetres: z from heel to toe, y from the ground, and how far it reaches to either side of its middle."""
    px = s.px; wall = np.median(s.lab[:40, :12].reshape(-1, 3), 0); up = 4; f = r[1]['feet'].copy(); f[:int(s.at(s.J['LeftLowerLeg'], 1)[1])] = False; ys, xs = np.where(f); ground = ys.max()+1; l = nd.label(f)[0]; ys, xs = np.where(l == 1+np.argmax(np.bincount(l.ravel())[1:])); box = (xs.min()-8, ys.min()-2, xs.max()+9, ground+4); m = outline(s.rgb, wall, box, up)
    # what is no shoe any more: the hem above it, which is wider or has another colour
    y, a, b = rows(m, up, box[1], box[0]); heel = np.median(a[(ground-y) < 1.2*px]); seen = np.array([f[int(q), int(u)+2:int(v)-1].mean() if int(v)-int(u) > 6 else 1. for q, u, v in zip(y, a, b)]); h = (ground-y)/px; leg_ = r[1]['legs']; hem = (ground-np.where(leg_ & (np.arange(leg_.shape[0])[:, None] < ground))[0].max())/px; return dict(m=m, up=up, box=box, ground=ground, heel=heel, h=h, a=(a-heel)/px, b=(b-heel)/px, hem=hem, shaft=shaft, wall=wall, seen=seen)


def widths(s, r, i, wall, ground):
    """How broad one shoe is at each height, from the front or the back: the mean of both feet, and where the middle is in the picture."""
    out = []
    for q in ('Left', 'Right'):
        x, y = s.at(s.J[q+'Foot'], i); box = (int(x-9*s.px), int(y-12*s.px), int(x+9*s.px), int(min(ground+5, s.rgb.shape[0]))); f = outline(s.rgb, wall, box); yy, a, b = rows(f, 4, box[1], box[0]); g = yy.max(); h = (g-yy)/s.px; out.append((h[::-1], (b-a)[::-1]/s.px, ((a+b)/2)[::-1], g))
    return out


def last(foot, breadth, long, plan_heel):
    """The outline of the sole from below: the bare foot's own bend, as broad at the ball and the heel as the pictures say. Middle and half breadth at every centimetre from the heel."""
    z, x = foot[:, 2], foot[:, 0]; t = np.linspace(0, 1, 41); u = (z-z.min())/np.ptp(z); lo, hi = [], []
    for k in t: q = x[np.abs(u-k) < .035]; lo.append(q.min()); hi.append(q.max())
    lo, hi = (nd.gaussian_filter1d(np.array(v), 2.2, mode='nearest') for v in (lo, hi)); mid, half = (lo+hi)/2, (hi-lo)/2; k = np.interp(t, [0, .18, .62, 1], [plan_heel/2/half[6], plan_heel/2/half[6], breadth/2/half[24:28].max(), breadth/2/half[24:28].max()]); half = half*k
    return lambda q: (np.interp(np.asarray(q)/long, t, nd.gaussian_filter1d(mid, 3, mode='nearest')), np.interp(np.asarray(q)/long, t, np.maximum(half, np.interp(t, [0, .5, 1], [plan_heel/2, 0, breadth*.36]))))


def low_line(long, heel, arch): ease = lambda t: (lambda t: t*t*(3-2*t))(np.clip(t, 0, 1)); return lambda z: arch*(z > heel)*(1-ease((z-heel-.6)/(long*.58-heel-.6)))+np.maximum(z-long*.80, 0)**2*.028


def build(q, W, H, plan, welt, heel, arch, step=.42):
    """Both sides of the shoe over the outline of its side view, and the sole under it as a slab of its own. Centimetres: x to the outer side, y up, z to the toe."""
    h, a, b = q['h'], q['a'], q['b']; long = np.nanmax(b); keep = (h > 0) & (h < q['top']); h, a, b = h[keep], a[keep], b[keep]; o = np.argsort(h); h, a, b = h[o], a[o], b[o]; a, b = (nd.gaussian_filter1d(v, 5, mode='nearest') for v in (a, b))
    top = q['shaft']; hh = np.r_[h, np.arange(h[-1]+.25, top, .25)]; a = np.r_[a, np.full(len(hh)-len(h), a[-8:].mean())]; b = np.r_[b, np.full(len(hh)-len(h), b[-8:].mean())]; h = hh
    line = lambda z: np.interp(z, [0, long*.28, long*.42, long], [welt[0], welt[0], welt[1], welt[1]+.25]); ring = np.vstack([np.c_[a, h][::-1], np.c_[b, h]]); keep = ring[:, 1] > line(ring[:, 0])-.35; left, right = np.c_[a, h][np.c_[a, h][:, 1] > line(a)-.35], np.c_[b, h][np.c_[b, h][:, 1] > line(b)-.35]; zb = np.linspace(left[0, 0], right[0, 0], 60); ring = np.vstack([np.c_[zb, line(zb)-.35], right[1:], np.c_[np.linspace(right[-1, 0], left[-1, 0], 24)[1:-1], np.full(22, top)], left[::-1][:-1]])
    # the outline at even steps, and points inside it closer together towards the edge, where it turns most
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([ring, ring[:1]]), axis=0), axis=1))]; k = np.linspace(0, d[-1], int(d[-1]/step)+1)[:-1]; ring = np.stack([np.interp(k, d, np.r_[ring[:, i], ring[0, i]]) for i in (0, 1)], 1); P, T = filled(ring, step); n = len(ring)
    from scipy.spatial import cKDTree
    upper = ring[(ring[:, 1] > line(ring[:, 0])+.1) & (ring[:, 1] < top-.05)]; near = cKDTree(upper).query(P)[0]
    broad = np.interp(P[:, 1], H, W['shaft'])/2; c, half = plan(P[:, 0]); low = 1-np.clip((P[:, 1]-4.5)/5.5, 0, 1); low = low*low*(3-2*low); full = half*low+broad*(1-low); R = np.minimum(full*np.where(P[:, 0] > long*.45, 1.15, 1.0), 5.2); t = np.clip(near/R, 0, 1); w = full*(1-(1-t)**2.3)**(1/2.1); c = c*low
    side = [np.c_[c+sg*w, P[:, 1], P[:, 0]] for sg in (1, -1)]; edge = np.r_[np.where((np.arange(len(P)) < n) & (near < 1e-6))[0]]; same = np.arange(len(P))+len(P); same[edge] = edge; V = np.vstack(side); F = np.vstack([T, same[T][:, ::-1]])
    # the sole: the plan, a little wider all round, from the ground (or the arch before the heel) to the welt
    z = np.unique(np.r_[np.linspace(-.25, long+.1, 70), heel, heel+.02]); m, hw = plan(np.clip(z, 0, long)); u = np.clip((z+.25)/4.2, 0, 1); v = np.clip((long+.1-z)/5.6, 0, 1); hw = (hw+.30)*np.sqrt(np.clip(1-(1-u)**2.4, 0, 1))*np.sqrt(np.clip(1-(1-v)**2.4, 0, 1)); lift = np.where((z > long*.30) & (z < long*.52), 0, 0.)
    lowest = q['low'](z); heights = [lambda z, l: l, lambda z, l: l+.0*z, lambda z, l: line(z)-.0, lambda z, l: line(z)]; inset = [.25, 0, 0, .45]; rim = []
    for f, i in zip(heights, inset): y = f(z, lowest); hw_ = np.maximum(hw-i, .02); rim.append(np.vstack([np.c_[m+hw_, y, z], np.c_[m-hw_, y, z][::-1]]))
    rim = np.array(rim); r_, n_ = rim.shape[:2]; g = np.arange(r_*n_).reshape(r_, n_)+len(V); a_, b_, c_, d_ = g[:-1], np.roll(g[:-1], -1, 1), g[1:], np.roll(g[1:], -1, 1); S = np.vstack([np.c_[a_.ravel(), c_.ravel(), b_.ravel()], np.c_[b_.ravel(), c_.ravel(), d_.ravel()]]); half_ = n_//2; i = np.arange(half_-1); caps = np.vstack([np.c_[g[k, i], g[k, i+1], g[k, n_-1-i]] if k == 0 else np.c_[g[k, i], g[k, n_-1-i], g[k, i+1]] for k in (0, r_-1)]+[np.c_[g[k, i+1], g[k, n_-2-i], g[k, n_-1-i]] if k == 0 else np.c_[g[k, i+1], g[k, n_-1-i], g[k, n_-2-i]] for k in (0, r_-1)]); V = np.vstack([V, rim.reshape(-1, 3)]); F = np.vstack([F, S, caps])
    return V, F, len(side[0])*2


def inside_out(V, F):
    a = V[F]; return F if np.einsum('ij,ij->i', a[:, 0], np.cross(a[:, 1], a[:, 2])).sum() > 0 else F[:, ::-1]


def coloured(s, q, fr, bk, V, F, vm, ix, uv, upper, r_, size=2048):
    """Every texel gets its colour from the views that look at it most squarely."""
    lab, wall = s.lab, q['wall']; far = np.linalg.norm(lab-wall, axis=2); own = (far > 22) & ((lab[..., 0] < 46) | (lab[..., 2] > wall[2]+7)) & ~cv2.dilate(sum(x['legs'].astype(np.uint8) for x in r_), np.ones((3, 3))).astype(bool); own = nd.binary_erosion(own, iterations=1); i = nd.distance_transform_edt(~own, return_distances=False, return_indices=True); only = s.rgb[tuple(i)]          # floor, wall and trousers give way to the nearest leather
    N = normals(V, F); U = uv*size; at, nn, done, sole = np.zeros((size, size, 3), np.float32), np.zeros((size, size, 3), np.float32), np.zeros((size, size), np.uint8), np.zeros((size, size), bool)
    for t in range(len(ix)):
        p = U[ix[t]]; lo = np.floor(p.min(0)).astype(int)-1; hi = np.ceil(p.max(0)).astype(int)+2; lo = np.maximum(lo, 0); hi = np.minimum(hi, size); x, y = np.meshgrid(np.arange(lo[0], hi[0])+.5, np.arange(lo[1], hi[1])+.5); A = np.array([p[1]-p[0], p[2]-p[0]]).T; det = np.linalg.det(A)
        if abs(det) < 1e-9: continue
        b = np.einsum('ij,jkl->ikl', np.linalg.inv(A), np.stack([x-p[0, 0], y-p[0, 1]])); w = np.stack([1-b[0]-b[1], b[0], b[1]], -1); ok = (w > -.12).all(-1) & (done[lo[1]:hi[1], lo[0]:hi[0]] < 1); v = vm[ix[t]]; sl = (slice(lo[1], hi[1]), slice(lo[0], hi[0])); at[sl][ok] = (w@V[v])[ok]; nn[sl][ok] = (w@N[v])[ok]; sole[sl][ok] = v.min() >= upper; inner = (w > -1e-4).all(-1); done[sl][inner] = 1; done[sl][ok & ~inner] = np.maximum(done[sl][ok & ~inner], 0)
    k = np.abs(nn).sum(-1) > 0; X, M = at[k], nn[k]; M /= np.linalg.norm(M, axis=1, keepdims=True); px = s.px; pick = lambda x, y: np.stack([nd.map_coordinates(only[..., c], [y, x], order=2, mode='nearest') for c in range(3)], 1); y = np.minimum(X[:, 1], q['top']-.35)
    pull = lambda z, h: np.clip(z, np.interp(h, q['h'][::-1], q['a'][::-1])+.35, np.interp(h, q['h'][::-1], q['b'][::-1])-.35)          # never the wall beside the outline
    views = [(np.abs(M[:, 0])**2, pick(q['heel']+pull(X[:, 2], y)*px, q['ground']-y*px))]
    for (h, w_, mid, g), sg in ((fr, 1), (bk, -1)): half = np.interp(y, h, w_)/2-.35; views.append((np.clip(M[:, 2]*sg, 0, 1)**2*1.3+(np.clip(M[:, 1], 0, 1)*.8 if sg > 0 else 0)*(X[:, 2] > 8), pick(np.interp(y, h, mid)+np.clip(-X[:, 0], -half, half)*px*(1 if sg < 0 else 1), g-y*px)))
    w = np.stack([v[0] for v in views], 1)**3+1e-6; w /= w.sum(1, keepdims=True); means = [np.median(v[1][v[0] > .6], 0) for v in views]; so = sole[k]; C = sum(w[:, i:i+1]*v[1]*(means[0]/np.maximum(means[i], 1)).clip(.88, 1.12) for i, v in enumerate(views)); gap = q['low'](X[:, 2]); under = np.clip(X[:, 1], gap+.45, np.maximum(gap+.5, 2.5)); C[so] = pick(q['heel']+np.clip(X[:, 2], 1.0, np.nanmax(q['b'])-1.6)*px, q['ground']-under*px)[so]; C[so & (M[:, 1] < -.7)] = np.median(C[so], 0)*.75; out = np.zeros((size, size, 3), np.float32); out[k] = C; from bake import fill; return np.dstack([fill(out[..., c], k.astype(np.float32)) for c in range(3)]), k


if __name__ == '__main__':
    import xatlas
    NAME, AS = sys.argv[1:3]; how = {'thick': 2.6, 'heel': 8., 'arch': .8, 'welt': [3.4, 2.8], 'shaft': 17., **settings(NAME).get('shoes', {}).get(AS, {})}; thick = how['thick']; s = Scene(NAME); r = regions(s); q = shape(s, r, how['shaft']); px = s.px; fr, bk = widths(s, r, 0, q['wall'], q['ground']), widths(s, r, 2, q['wall'], q['ground'])
    H = np.arange(0, 24, .25); W = {n: np.nanmean([np.interp(H, w[0], w[1], right=np.nan) for w in v], 0) for n, v in (('front', fr), ('back', bk))}
    # the shaft ends where the hem begins: there the side view gets wider or the front does
    f = np.nanmean([W['front'], W['back']], 0); jump = [i for i in range(int(9/.25), len(H)-6) if f[i+4]-f[i] > .9]; q['top'] = H[jump[0]]-.3 if jump else 14.; i = int(q['top']/.25); W['shaft'] = np.where(H < q['top'], f, np.nanmean(f[i-6:i])); W['shaft'] = nd.gaussian_filter1d(np.nan_to_num(W['shaft'], nan=np.nanmean(f[i-6:i])), 2)
    long = float(np.nanmax(q['b']));
    q['low'] = low_line(long, how['heel'], how['arch'])          # the heel, the gap before it, and the toe a little off the ground
    rest = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True); X, part = rest['X'], rest['part']; foot = X[(part == 'foot') & (X[:, 0] > 0) & (X[:, 1] < .035)]*100; way = np.linalg.svd(foot[:, [0, 2]]-foot[:, [0, 2]].mean(0))[2][0]; way *= np.sign(way[1]); side = np.array([way[1], -way[0]]); local = np.c_[foot[:, [0, 2]]@side, foot[:, 1], foot[:, [0, 2]]@way]; off = np.array([(local[:, 0].max()+local[:, 0].min())/2, 0, (local[:, 2].max()+local[:, 2].min())/2]); foot_ = local-[off[0], 0, 0]
    plan = last(foot_, np.nanmax(W['front'][:12])-1.2, long, np.nanmean(W['back'][4:10])*.86); V, F, upper = build(q, W, H, plan, how['welt'], how['heel'], how['arch']); F = inside_out(V, F); print('shoe %.1f cm long, foot %.1f, shaft seen up to %.1f cm, broadest %.1f; %d points, %d triangles' % (long, np.ptp(local[:, 2]), q['top'], np.ptp(V[:, 0]), len(V), len(F)))
    vm, ix, uv = xatlas.parametrize(V.astype(np.float32), F.astype(np.uint32)); C, k = coloured(s, q, fr[0], bk[1], V, F, vm, ix, uv, upper, r); os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(4); grain = sum(cv2.GaussianBlur(rng.normal(size=C.shape[:2]).astype(np.float32), (0, 0), g)*g for g in (1.3, 2.6, 5.)); grain /= grain.std(); C = (C*(1+.035*grain[..., None])).clip(0, 255); L = C@np.array([.2126, .7152, .0722], np.float32); fine = L-cv2.GaussianBlur(L, (0, 0), 14); h_ = np.clip(fine, -30, 30)*.10+grain*.35; gx, gy = cv2.Sobel(h_, cv2.CV_32F, 1, 0), cv2.Sobel(h_, cv2.CV_32F, 0, 1)
    flip = lambda a: a[::-1]; uv = np.c_[uv[:, 0], 1-uv[:, 1]]; Image.fromarray(C.round().astype(np.uint8)).save(OUT+AS+'.jpg', quality=95); Image.fromarray(np.repeat((L*(150/np.median(L[k])))[..., None], 3, 2).clip(0, 255).astype(np.uint8)).save(OUT+AS+'_plain.jpg', quality=95); Image.fromarray(np.dstack([(np.dstack([-gx, gy])*9+128).clip(0, 255), np.full(C.shape[:2], 255.)]).round().astype(np.uint8)).save(OUT+AS+'_relief.png')
    P = V[vm]; z0 = (P[:, 2].max()+P[:, 2].min())/2; loc = np.c_[P[:, 0]+off[0], P[:, 1]-thick, P[:, 2]-z0+off[2]]; world = np.c_[np.outer(loc[:, 0], side)+np.outer(loc[:, 2], way), loc[:, 1]][:, [0, 2, 1]]/100; two = np.vstack([world, world*[-1, 1, 1]]); T = np.vstack([ix.astype(int), ix.astype(int)[:, ::-1]+len(world)]); T = inside_out(two, T) if False else T
    first, back = np.unique(np.round(two, 6), axis=0, return_index=True, return_inverse=True)[1:]; back = back.ravel(); N = normals(two[first], back[T])[back]; B = rest['B']; Wt = transfer(two[first], back[T], X, rest['F'], B, np.isin(part, ['foot', 'leg']), far=.2)[0][back]; hide = (part == 'foot') | ((part == 'leg') & (X[:, 1] < q['shaft']/100-thick/100-.02)); np.savez_compressed(ROOT+NAME+f'/worn_shod_{AS}.npz', V=two, N=N, W=Wt, F=T, uv=np.vstack([uv, uv]), cover=hide, rim=np.where(hide, .05, 0.))
    import gl; tex = np.clip(np.stack([nd.map_coordinates(C[..., c], [(1-uv[:, 1])*2048, uv[:, 0]*2048], order=1, mode='nearest') for c in range(3)], 1)/255, 0, 1); m = [gl.mesh(two, T, N, c=np.vstack([tex, tex]), lit=.6)]; gl.sheet([gl.draw(m, y, np.array([.0, .06, 0]), .22, (640, 480)) for y in (0, -np.pi/2, np.pi, .7)], f'shod_{AS}.png')
