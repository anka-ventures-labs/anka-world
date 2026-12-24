"""Hair in three layers, from the captured surface and the strand directions hair.py read: python cards.py KEY

cap     The captured surface itself with the photographed hair on it, cut out
        strand by strand along the hairline. It carries colour and volume.
cards   Tufts (short hair) or long ribbons over the cap, which break up its
        outline and move the highlight. Each takes its lightness from the
        photograph under it, so it does not stand out as a patch.
fringe  Sparse short cards across the hairline: hairs that hang over it, and
        hairs that root outside it.

Every vertex's tangent runs along the hair, so no direction map is needed.
Cards come in order of importance: any first part of the list is a lighter
version with the same look. Writes KEY/hair_rest.npz and KEY/out/hair*.png.
"""
import sys
from bake import *
from scipy.spatial import cKDTree
import scipy.sparse as sp, scipy.sparse.csgraph, scipy.sparse.linalg
import fast_simplification as fs, xatlas
from cloth import largest, cut
from strands import closed_top, rims, thinned, tidy
from trimath import adjacency
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
KEY = sys.argv[1]; mk = settings(KEY); how = mk['hair']; R = ROOT+KEY+'/'
W = dict(np.load(R+'wrap.npz', allow_pickle=True)); X, BF, part = W['X'], W['F'], W['part']; BN = normals(X, BF)
Z = np.load(R+'guides.npz'); H, T, Hn, D = Z['H'], Z['T'], Z['Hn'], Z['d']; top = float(Z['top'])
short = np.ptp(H[:, 1]) < .3; LOCKS = how.get('locks', 0) if short else 0; rng = np.random.default_rng(11); LUM = np.array([.3, .59, .11], np.float32)
unit = lambda a: a/(np.linalg.norm(a, axis=-1, keepdims=True)+1e-9)
flat = lambda a, n: unit(a-n*(a*n).sum(-1, keepdims=True))
def skin(p):
    """Height over the skin, the nearest point of it and which way is out."""
    d, i, c = igl.point_mesh_squared_distance(np.asarray(p, float).reshape(-1, 3), X, BF.astype(np.int64))[:3]; fn = unit(np.cross(X[BF[:, 1]]-X[BF[:, 0]], X[BF[:, 2]]-X[BF[:, 0]]))[i]
    n = unit(BN[BF[i]].mean(1)); o = np.asarray(p, float).reshape(-1, 3)-c; return np.sign((o*fn).sum(1))*np.sqrt(d), c, n


H, T, D = closed_top(H, T, D, X, BF); Hn = normals(H, T)
# the crown is made up or badly seen, and its lumps would throw shadows on one another
A = adjacency(T, len(H)); deg = np.asarray(A.sum(1)).ravel()[:, None]+1e-9; k = np.clip((H[:, 1:2]-(top-.085))/.035, 0, 1); q = H.copy()
for i in range(240 if short else 160): q = q+(.6 if i % 2 == 0 else -.61)*((A@q)/deg-q)
H = H*(1-k)+q*k; Hn = normals(H, T); D = flat(D, Hn); Hs = Hn.copy()
for _ in range(500 if short else 30): Hs = .4*Hs+.6*(A@Hs)/deg
Hs = unit(unit(Hs)*.8+Hn*.2)            # what light goes by: the shape of the head. Locks and strands are in the relief
if short and how.get('locks'):          # where hair flows away from its edge it grows there: the edge goes down to the skin. Where it flows over it, it hangs
    e_ = rims(T); m_ = (H[e_[:, 0]]+H[e_[:, 1]])/2; near_ = cKDTree(H).query(m_, k=80)[1]; out_ = flat(m_-H[near_].mean(1), Hn[e_[:, 0]])
    if 'back' in how:          # one side of the hairline where hair is combed back (1: his left). A picture shows which way a strand lies, not where it begins
        side_ = how['back']; brow_ = (m_[:, 0]*side_ > .012) & (m_[:, 2] > X[part == 'head'][:, 2].max()-.085) & (m_[:, 1] > np.load(R+'rest.npz')['X'][part == 'head'][:, 1].max()-.115); d_, j_ = cKDTree(m_[brow_]).query(H, workers=-1); seed_ = d_ < .016; F_ = np.where(seed_[:, None], D*np.sign(-(D*out_[brow_][j_]).sum(1, keepdims=True)+1e-9), D*.25); far_side = ((H[:, 0]*side_) < .0) | (d_ > .085); F_[far_side] = D[far_side]; hold_ = (seed_ | far_side)[:, None]; F0 = F_.copy()
        for _ in range(400): F_ = np.where(hold_, F0, .3*F_+.7*(A@F_)/deg)
        turned = (D*F_).sum(1) < 0; D[turned] *= -1; print('combed back: %.0f %% of the hair turned round' % (100*turned.mean()))
    grows = np.clip(-(D[e_[:, 0]]*out_).sum(1)*2., 0, 1)*(m_[:, 2] > X[part == 'head'][:, 2].max()-.10); d_, j_ = cKDTree(m_).query(H, k=24, workers=-1); w_ = np.exp(-(d_/.006)**2)+1e-9; far_ = d_[:, 0]; g_ = (grows[j_]*w_).sum(1)/w_.sum(1)*np.clip(1-far_/how.get('rooted', .022), 0, 1)**.8
    g_ = g_*(far_ < .022); lift_, on_, sn_ = skin(H); down_ = g_*np.maximum(lift_-.0030, 0)
    for _ in range(12): g_ = .5*g_+.5*(A@g_)/deg[:, 0]
    H = np.where((lift_ > .003)[:, None], H*(1-g_[:, None])+(on_+sn_*.0030)*g_[:, None], H)          # straight down on the skin: along the hair's own slope the hairline would slip back
    for _ in range(3): H = H+.5*g_[:, None]*((A@H)/deg-H)
    lay_ = skin(H); H = np.where((lay_[0] < .0026)[:, None], lay_[1]+lay_[2]*.0026, H); print('hairline: %.0f %% of its edge grows, up to %.0f mm laid down' % (100*(grows > .5).mean(), 1000*down_.max())); Hn = normals(H, T); D = flat(D, Hn)
tree = cKDTree(H); some = rng.choice(len(H), min(9000, len(H)), replace=False); wide_tree = cKDTree(H[some])


def near(p, field, k=8):
    """A field on the hair surface, evened out over the nearest few points."""
    d, i = tree.query(p, k=k, workers=-1); w = 1/(d+.002); w /= w.sum(-1, keepdims=True); return (field[i]*w[..., None]).sum(-2)


def calm(p, field):
    """The same over about 15 mm. Curls turn every way: lit one by one they glitter like scales."""
    d, i = wide_tree.query(p, k=60 if short else 24, workers=-1); w = np.exp(-(d/.008)**2)+1e-6; return (field[some][i]*w[..., None]).sum(-2)


def shelter(p, n):
    """How much of the open sky a point on the hair sees: less where the way out meets the body or more hair."""
    shut = np.zeros(len(p))
    for s, k in ((.02, .45), (.04, .35), (.075, .2)):
        q = p+n*s; shut += k*np.maximum(skin(q)[0] < .010, tree.query(q, workers=-1)[0] < .010)
    return 1-shut


bs = np.load('mhr/assets/lod1.npz')['base_shape']/100.; bh = bs[part == 'head']; ear = np.zeros(len(X), bool); ear[np.where(part == 'head')[0][(np.abs(bh[:, 0]) > .074) & (bh[:, 2] < bh[:, 2].max()-.08) & (bh[:, 1] > bh[:, 1].max()-.17) & (bh[:, 1] < bh[:, 1].max()-.095)]] = True; ear &= (np.abs(np.load('mhr/assets/lod1.npz')['base_shape'][:, 0]) > 7.9) & (X[:, 1] < X[ear][:, 1].max()-.012); ef = X[BF[ear[BF].all(1)]]; share = rng.dirichlet(np.ones(3), (len(ef), 24)); ears = cKDTree(np.einsum('fnk,fkj->fnj', share, ef).reshape(-1, 3))

# --- the cap -------------------------------------------------------------------
S = Source(KEY, mk); hv = Z['hv']; hairy = hv[S.f].all(1); scene = EmbreeScene(); hf = np.where(hairy)[0]; TriangleMesh(scene, S.v[S.f[hf]].astype(np.float32))


middles = cKDTree(S.v[S.f[hf]].mean(1)) if how.get('locks') and short else None


def photo(p, n, reach=.009+(how.get('deep', .007)+.016 if how.get('locks') and short else 0)):
    """What the cameras saw at a point of the hair, looking straight in: distance, face, weights. The nearest point of
    the scan will not do, for its surface is pitted and every pit takes the colour of the nearest peak."""
    r = scene.run((p+n*reach).astype(np.float32), (-n).astype(np.float32), output=True); k = (r['primID'] >= 0) & (r['tfar'] < reach*1.8); u, v = r['u'], r['v']; w = np.stack([1-u-v, u, v], 1).clip(0, 1).astype(float); fi = hf[np.minimum(r['primID'], len(hf)-1) if len(hf) else r['primID']].copy(); d = np.abs(r['tfar']-reach).astype(float)
    if (~k).any():
        if len(p) > 200000 or not LOCKS: d[~k], fi[~k], w[~k] = S.at(p[~k], hairy)
        else: d[~k], j = middles.query(p[~k], workers=-1); fi[~k] = hf[j]; w[~k] = 1/3          # lock by lock: S.at would sort all triangles anew each time
    return d, fi, w


A = adjacency(T, len(H)); deg = np.asarray(A.sum(1)).ravel()+1e-9
high = skin(H)[0]
for _ in range(20): high = .5*high+.5*(A@high)/deg
closed, naked = cKDTree(S.v[Z['core']]), cKDTree(S.v[(S.lab == 0) & ~Z['core']]); past = lambda q: (closed.query(q, workers=-1)[0]-naked.query(q, workers=-1)[0])*1000; beyond = past(H)
ey = np.nanmean(np.load(R+'fine.npz')['scan'][468:478, 1]); line = lambda q: np.clip((q[:, 1]-ey+.022)/.01, 0, 1)*np.clip((q[:, 2]-X[part == 'head'][:, 2].max()+.145)/.015, 0, 1)          # 1 along the hairline, 0 where hair hangs
#         # mm past the edge of the closed hair, less than nothing inside it
off = high.copy()
for _ in range(120): off = .5*off+.5*(A@off)/deg          # how far hair stands off the skin round about
sunk_ = how.get('deep', .007) if LOCKS else 0.          # locks need room under the outline they fill
sink = np.minimum(sunk_ or (.001 if short else .003), high-.0026)              # a little inside, never under the skin
V0 = H-Hn*sink[:, None]
if not short: lay = skin(H); k = (np.clip((beyond+1)/5, 0, 1)*line(H)*np.clip((.0024-off)/.0016, 0, 1))[:, None]*(lay[0][:, None] < .02); V0 = V0*(1-k)+(lay[1]+lay[2]*.0022)*k          # thin hair lies on the skin
bare = cKDTree(S.v[(S.lab == 0) & ~hv]).query(H, workers=-1)[0]; own = cKDTree(S.v[hv]).query(H, workers=-1)[0]
edge = np.maximum(own-(bare if short else bare*0+.004)-(.001 if LOCKS else -.003), own-.02) if LOCKS else np.maximum(own-(bare if short else bare*0+.004)-.003, own-.02)
if not short: edge = np.maximum(edge, how['low']+.045-H[:, 1])
crown = (H[:, 1] > top-.12) & (H[:, 2] < X[part == 'head'][:, 2].max()-.07); edge = np.where(crown, -.02, edge).clip(-.02, .02)
for _ in range(12 if short else 70): edge = .5*edge+.5*(A@edge)/deg
within = edge.copy(); combed = (H[:, 0]*how.get('back', 0) > .004) & (H[:, 2] > X[part == 'head'][:, 2].max()-.105)          # the side of the hairline where hair is combed back
if LOCKS: edge = edge+how.get('open', .007)*np.clip((off-.005)/.006, 0, 1)*(1-crown)*~combed          # where hair hangs free its tips are locks, and the closed layer ends before them
Vc, Tc = cut(V0, T, edge); Vc, Tc = largest(Vc, Tc); np.savez(R+'covered.npz', V=Vc, F=Tc)          # for the roots on the skin
v, t = fs.simplify(Vc.astype(np.float32), Tc.astype(np.int32), target_count=how.get('cap', 3600 if short else 3200), agg=3); Vc, Tc = largest(v.astype(float), t.astype(np.int64))
vm, ix, uv = xatlas.parametrize(Vc.astype(np.float32), Tc.astype(np.uint32)); V2, T2 = Vc[vm], ix.astype(np.int64); N2 = unit(near(V2, Hs)); D2 = calm(V2, D); agree = np.clip((np.linalg.norm(D2, axis=1)-.35)/.5, 0, 1); D2 = flat(D2, N2)          # along a parting strands run apart: no common shine there
SZ = 2048; P_, Nn, Dd, m = layout(V2, N2, D2, T2, uv, T2, SZ); at = np.where(m); p = P_[at].astype(float); n = unit(Nn[at]); f = flat(Dd[at], n); a = np.cross(n, f)
d, fi, w = photo(p, n); col = S.color(fi, w); sn = S.normal(fi, w); d2 = cKDTree(S.v[hv]).query(p, workers=-1)[0]
big = lambda x: (lambda o: (o.__setitem__(at, x), o)[1])(np.zeros((SZ, SZ)+np.shape(x)[1:], np.float32)); mf = m.astype(np.float32)
soft = lambda im, s, k=mf: cv2.GaussianBlur(im*k, (0, 0), s)/np.maximum(cv2.GaussianBlur(k, (0, 0), s), 1e-3)
C = big(col); L = C@LUM
tu, bu = (lambda tg: (tg[:, :3], np.cross(N2, tg[:, :3])*tg[:, 3:]))(tangents(V2, N2, T2, uv, T2)); Tt = layout(V2, tu, bu, T2, uv, T2, SZ); fx = (Tt[1][at]*f).sum(1); fy = -(Tt[2][at]*f).sum(1); q = np.hypot(fx, fy)+1e-6; fx, fy = big(fx/q), big(fy/q); beyond_t = past(p)
# no camera looked down on the crown: the scan closes it with a smooth patch, and smears what lies round it
grain = soft(np.abs(L-soft(L, 2.)), 9)/np.maximum(soft(L, 9), 4); level = np.median(grain[m]); lost = grain < level*.38
if not short: lost |= soft(C[..., 0]-C[..., 2], 7) < .35*np.median((C[..., 0]-C[..., 2])[m])
lost &= big(p[:, 1]) > top-.1; lost |= big(d2) > .005+sunk_
if not short:          # curdled places, where what was photographed does not run along the hair
    g_ = cv2.GaussianBlur(np.where(m, L, soft(L, 3)), (0, 0), 1.5); gx, gy = cv2.Sobel(g_, cv2.CV_32F, 1, 0), cv2.Sobel(g_, cv2.CV_32F, 0, 1); a_ = soft((gx*fx+gy*fy)**2, 11); c_ = soft((gx*fy-gy*fx)**2, 11); cross = a_/(a_+c_+1e-3); print('runs across the hair, middle and worst', np.quantile(cross[m], [.5, .9]).round(2)); lost |= m & (cross > .30) & (big(p[:, 1]) < top-.06) & (big(beyond_t) < -14)
sure = layout(V2, N2, np.repeat(agree[:, None], 3, 1), T2, uv, T2, SZ)[2][..., 0]; in_ = layout(V2, N2, np.repeat(shelter(V2, N2)[:, None], 3, 1), T2, uv, T2, SZ)[2][..., 0]; lost |= m & (in_ < .55)        # the inside of long hair, which cameras saw badly
lost = cv2.dilate((lost & m).astype(np.uint8), np.ones((15, 15))); lost = cv2.GaussianBlur(lost.astype(np.float32), (0, 0), 5)*mf
print('cap', len(T2), 'crown made up %.0f%% of it' % (100*(lost > .5).sum()/m.sum()))
# photographs carry the studio's light. Keep strands and the dark between locks, level the rest halfway
keep = mf*(1-lost); low = fill(C, keep); mean = np.median(C[keep > .9], 0); wide = np.dstack([soft(low[..., i], 60) for i in range(3)])
# made-up strands: noise drawn out along the hair, with the measured contrast
yy, xx = np.mgrid[0:SZ, 0:SZ].astype(np.float32)
lic = rng.normal(size=(SZ, SZ)).astype(np.float32); lic += 1.5*cv2.GaussianBlur(rng.normal(size=(SZ, SZ)).astype(np.float32), (0, 0), 2.5)*5
for s in (1, 2, 4, 8, 16): lic = (lic+cv2.remap(lic, xx+fx*s, yy+fy*s, cv2.INTER_LINEAR)+cv2.remap(lic, xx-fx*s, yy-fy*s, cv2.INTER_LINEAR))/3
lic /= lic[m].std(); con = np.std((L/np.maximum(soft(L, 25), 4)-1)[keep > .9]); base = np.dstack([soft(low[..., i], 25, np.maximum(keep, 1e-3)) for i in range(3)])
C = C*(1-lost[..., None])+(base*(1+con*(1 if short else .6)*lic[..., None]))*lost[..., None]; C = np.clip(C*(np.maximum(mean@LUM, 1)/np.maximum(wide@LUM, 4))[..., None]**.35, 0, 255); L = C@LUM; L_ = np.minimum(np.minimum(L, 2.2*soft(L, 12)), (1.9 if short else 1.35)*(mean@LUM)*L/np.maximum(soft(L, 8), 1)); C = C*.35+(L[..., None]*mean/(mean@LUM))*.65 if short else C; C = np.clip(C*(L_/np.maximum(L, 1))[..., None], 0, 255)        # no specks of cloth or skin
# the hairline: how far each texel is from the edge, and whether the photograph shows hair or skin there
er = rims(Tc); rim = np.vstack([Vc[er[:, 0]]*(1-k)+Vc[er[:, 1]]*k for k in np.linspace(0, 1, 14)[:-1]]); rim = rim[(rim[:, 1] > how['low']+(0 if short else .06)) & (short | (rim[:, 1] < top-.03))]; rt = cKDTree(rim); inside = rt.query(p, workers=-1)[0]*1000
bareC = np.median(S.color(*(lambda r: (r[1], r[2]))(S.at(X[(part == 'head') & (X[:, 2] > X[part == 'head'][:, 2].max()-.05)][::7], (S.lab[S.f] == 0).all(1)))), 0); hc = C[at]; near_hair = np.linalg.norm(hc-mean, axis=1); near_skin = np.linalg.norm(hc-bareC, axis=1); ch = lambda c: (c[..., 0]-c[..., 2])/(c.sum(-1)+1); matte = np.clip((ch(bareC)*.62+ch(mean)*.38-ch(hc))/(abs(ch(bareC)-ch(mean))*.25), 0, 1) if short else np.ones(len(hc))
stripe = lic[at]; fade = np.clip((inside-2.5+2.2*stripe)/2.2 if short else (inside-3.5-2*stripe)/4, 0, 1); pull = big(np.clip((20-inside)/10, 0, 1))[..., None]*(not short); C = C*(1-pull)+(np.minimum(C@LUM, 1.15*(mean@LUM))[..., None]*mean/(mean@LUM))*pull          # at the edge skin shines through; the scalp under it is painted on the head
alpha = np.where(inside < 16, np.minimum(fade, np.maximum(matte, np.clip((inside-8)/8, 0, 1))), 1.)
if not short:          # along the hairline hair thins out over 15 mm: hairs where the photograph shows them, and fewer and fewer drawn ones
    sl, hl = bareC@LUM, mean@LUM; raw = big(col@LUM); light = cv2.GaussianBlur(cv2.dilate(raw, np.ones((31, 31))), (0, 0), 9)[at].clip(.72*sl, sl)*.95; seen = np.clip((light-col@LUM)/(light-1.2*hl), 0, 1); rho = np.clip((9-beyond_t)/20, 0, 1); free = np.maximum(seen*np.clip(rho*1.1, 0, 1), np.clip((rho-.62+.16*stripe)/.2, 0, 1)); free *= np.clip((ears.query(p, workers=-1)[0]*1000-1.5)/9, 0, 1); swept = np.clip((1.5-beyond_t-.8*stripe)/2.5, 0, 1); lies = np.clip((.0024-near(p, off[:, None])[:, 0])/.0016, 0, 1)*np.clip((top-.045-p[:, 1])/.01, 0, 1); free = free*lies+swept*(1-lies)          # hair swept across the forehead stands off it and ends in an edge
    k = line(p); alpha = alpha*(1-k)+np.where(free > .85, 1., free/.85*.39)*k         # the shader takes .4 for solid. Below it hair is as dense as it says
shown = C = fill(C, mf); alpha = alpha*np.clip((ears.query(p, workers=-1)[0]-np.where((p[:, 1] < ey-.02) & (p[:, 2] > np.median(ears.data[:, 2])), .009, .003))/.004, 0, 1); al = big(alpha); part_, of = cv2.connectedComponents((al > .3).astype(np.uint8))[:2]; deep = np.zeros(part_); np.maximum.at(deep, of[at], inside); al *= (deep[of] > 7) | (of == 0) | (big(line(p)) > .5)        # no crumbs outside the edge
if not short: lay = skin(p); al[at] = al[at]*~((p[:, 1] < ey-.012) & (p[:, 2] > np.median(ears.data[:, 2])+.005) & ((lay[0] < .004) | (lay[0] < .015) & ((n*lay[2]).sum(1) < .2)))          # the inner side of a front lock: its scraps cling to the jaw
if not short: al[at] = thinned(p, al[at], rim, line(p) > .3)          # single strokes at the hairline are hairs, not ink
part_, of, st_ = cv2.connectedComponentsWithStats((al > .39).astype(np.uint8))[:3]; al = np.where((of > 0) & (st_[of, 4] < 220) & (big(line(p)) > .3), .15, al)         # specks
if not short: al = big(tidy(p, al[at], rim, p[:, 1] > top-.05, (p[:, 1] < ey+.01) & (p[:, 1] > how['low']+.10), p[:, 1] < ey-.012))
al = np.where(m, al, cv2.dilate(al, np.ones((7, 7)))); Image.fromarray(np.dstack([C*np.array(how.get('warm', [1, 1, 1]), np.float32), al*255]).clip(0, 255).astype(np.uint8)).save(R+'out/hairbase_albedo.png')
# relief: the shape of the locks from the scan, and single hairs from their lightness
rel = sn-n*(sn*n).sum(1, keepdims=True); L = C@LUM; hi = big(rel) ; hi = hi-np.dstack([soft(hi[..., i], 45) for i in range(3)]); hi *= (1-lost)[..., None]; e = np.clip((L-soft(L, 3))/np.maximum(soft(L, 12), 6), -.6, .6); gx, gy = cv2.Sobel(e, cv2.CV_32F, 1, 0)/8, -cv2.Sobel(e, cv2.CV_32F, 0, 1)/8
g3 = Tt[1][at]*gx[at][:, None]+Tt[2][at]*gy[at][:, None]; nm = np.stack([(hi[at]*f).sum(1), (hi[at]*a).sum(1)-(g3*a).sum(1)*1.6], 1); nm[:, 0] *= 1. if short else .3; nm *= np.minimum(1, .75/np.maximum(np.linalg.norm(nm, axis=1), 1e-6))[:, None]
nz = big(np.c_[nm, np.sqrt(1-(nm**2).sum(1))]); nz = np.where(m[..., None], nz, [0, 0, 1]); Image.fromarray(((nz*.5+.5)*255).round().astype(np.uint8)).save(R+'out/hairbase_normal.png')
# lightness of the neighbourhood, linear light under a square root: what a dye is laid over
lin = lambda c: (c/255.)**2.2@np.array([.2126, .7152, .0722]); wide = np.sqrt(np.clip(fill(np.where(m, lin(C), 0).astype(np.float32), mf), 0, 1)); wide = soft(wide, 16); wide = fill(wide.astype(np.float32), mf); Image.fromarray(np.dstack([wide*255, np.zeros((SZ, SZ)), np.where(m, sure, 1)*255.]).round().astype(np.uint8)).resize((512, 512), Image.BOX).save(R+'out/hairbase_surface.png')

# --- strands on the cards ------------------------------------------------------
TW, TH = 128, 512 if short else 2048; NX, NY = 16, 2048//TH; NT = NX*NY; few = NT*2//5 if short else 4; SH = 256; WID = .0085 if short else .016
G = np.split(Z['P'], np.cumsum(Z['n'])[:-1]); ln = np.array([np.linalg.norm(np.diff(g, axis=0), axis=1).sum() for g in G]); LONG = how.get('long', 1.); LEN = .034*LONG if short else .42          # `long`: how many times the tufts of a cropped head
atlas = np.zeros((2048, 2048, 4), np.float32); good = np.where(ln > min(LEN*1.05, np.quantile(ln, .8)))[0]


def strip(g):
    """A photographed strip of hair along a guide, light levelled out."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]; a0 = rng.uniform(0, max(s[-1]-LEN, 0)); q = np.linspace(a0, min(a0+LEN, s[-1]), TH); c = np.stack([np.interp(q, s, g[:, j]) for j in range(3)], 1)
    nn = unit(near(c, Hn)); fw = unit(np.gradient(cv2.GaussianBlur(c.astype(np.float32), (1, 0), sigmaX=.01, sigmaY=6) if TH > 4 else c, axis=0)); sd = np.cross(nn, fw); u = (np.arange(TW)+.5)/TW-.5
    d, fi, w = photo((c[:, None]+sd[:, None]*(u*WID)[None, :, None]).reshape(-1, 3), np.repeat(nn, TW, 0)); C = S.color(fi, w).reshape(TH, TW, 3); ok = (d.reshape(TH, TW) < .006).astype(np.float32); C = fill(C, ok) if .1 < ok.mean() < 1 else C
    L = C@LUM; L = L*np.median(L)/np.maximum(cv2.GaussianBlur(L, (0, 0), 24), 6); near_ = cv2.GaussianBlur(L, (0, 0), sigmaX=4, sigmaY=16); L = np.clip(L, near_*.4, near_*1.9)          # a fleck in the scan would show on every card
    x_, y_ = (np.abs(cv2.Sobel(L.astype(np.float32), cv2.CV_32F, *k)) for k in ((1, 0), (0, 1))); low = np.quantile((cv2.blur(x_, (31, 63))/(cv2.blur(x_+y_, (31, 63))+1))*cv2.blur(ok, (31, 63)), .03)          # its worst place: how well seen, and how far it runs along the hair
    return L[..., None]*mean/(mean@LUM), low


def strands(count, ends, clumps, thick, roots=0., TH=TH):
    """Hairs side by side, drawing together towards their ends."""
    y = np.arange(TH)/TH; x = np.arange(TW)[None]; al = np.zeros((TH, TW), np.float32); br = np.ones((TH, TW), np.float32); heads = rng.uniform(.16, .84, clumps)*TW
    for j in range(count):
        x0 = rng.uniform(.05, .95)*TW; to = heads[np.abs(heads-x0+rng.normal(0, 9, clumps)).argmin()]+rng.normal(0, 4.5); pull = np.clip(y, 0, 1)**1.6*rng.uniform(.35, .95); xs = x0+(to-x0)*pull+np.interp(y, np.linspace(0, 1, 5), rng.normal(0, 2.2, 5)); xs = np.clip(xs, 2, TW-3)
        end = np.clip(rng.uniform(*ends)+rng.normal(0, .03), .1, .995); w = thick*rng.uniform(.6, 1.3)*np.clip((end-y)/.22, 0, 1)**.6*np.clip((y-rng.uniform(0, 1)*roots)/.12+(roots == 0), 0, 1); g = np.clip(w[:, None]/2+.5-np.abs(x-xs[:, None]), 0, 1)*(y < end)[:, None]*np.minimum(1, w/.55)[:, None]
        up = g > al*.8; br[up] = rng.uniform(.78, 1.22); al = np.maximum(al, g)
    return al.astype(np.float32), cv2.GaussianBlur(br, (0, 0), .5)


if not LOCKS:
    tiles = [strip(G[i]) for i in rng.choice(good, NT if short else min(NT*3, len(good)), replace=short)]; tiles = sorted(tiles, key=lambda q: -q[1])[:NT]; print('strips, worst place of the best and the last taken', round(float(tiles[0][1]), 2), round(float(tiles[-1][1]), 2))
    for k in range(NT):
        C = tiles[k][0]; sparse = k >= NT-few; al, br = strands(*(((11, (.5, 1.), 4, 1.7, .3) if short else (15, (.35, 1.), 15, 1.35, .6)) if sparse else ((34, (.5, 1.), 5, 1.7) if short else (74, (.80, 1.), 7, 2.1, .07)))) if short or not sparse else (np.vstack(q) for q in zip(*[strands(9, (.45, 1.), 9, 1.5, .6, TH=SH) for _ in range(TH//SH)])); C = C*br[..., None]; C *= (mean@LUM)/max(np.average(C@LUM, weights=al+1e-6), 1); x, y = (k % NX)*TW, (k//NX)*TH; al[:, :1] = 0; al[:, -1:] = 0; al[-2:] = 0; al[::SH] = np.where(sparse and not short, 0, al[::SH]); atlas[y:y+TH, x:x+TW] = np.dstack([C.clip(0, 255), al*255])
    Image.fromarray(atlas.astype(np.uint8)).save(R+'out/hair_albedo.png'); ref = float((lin(atlas[..., :3])*atlas[..., 3]).sum()/atlas[..., 3].sum()); Image.fromarray(np.full((8, 8, 3), (round(np.sqrt(ref)*255), 0, 255), np.uint8)).save(R+'out/hair_surface.png'); Image.fromarray(np.full((8, 8, 3), (255, 128, 255), np.uint8)).save(R+'out/hair_flow.png')

# --- cards ----------------------------------------------------------------------
tone_tree = cKDTree(p[::23]); tones = lin(shown[at][::23]); tone = lambda q: np.sqrt(tones[tone_tree.query(q, k=12, workers=-1)[1]].mean(-1)/(ref if not LOCKS else 1.))
cards = []


def card(c, n, wide, tile, lift, weight, shade, pale=1., part=None):
    """One card along a line. weight: how much is missed without it."""
    if ears.query(c)[0].min() < .005: return
    k = len(c); f = unit(np.gradient(c, axis=0)); n = flat(n, f); s = np.cross(n, f); x = np.linspace(0, 1, k); roll = np.interp(x, [0, 1], rng.normal(0, .10 if short else .13, 2)); s2 = s*np.cos(roll)[:, None]+n*np.sin(roll)[:, None]; c = c+n*np.reshape(lift, (-1, 1)); w = wide*np.interp(x, [0, .12, .8, 1], [.8, 1, 1, .85])[:, None]/2
    x0, y0 = (tile % NX)*TW/2048, (tile//NX)*TH/2048; e = np.array([1, TW-1])/2048; e = e[::-1] if rng.random() < .5 else e; tall = TH if part is None else SH; y0 += (part or 0)*SH/2048; vv = 1-(y0+(x*(tall-3)+1)/2048); q = np.clip(tone(c), .5, 1.6 if short else 1.25)*pale
    cards.append(dict(V=np.vstack([c-s2*w, c+s2*w]), N=np.vstack([unit(n-s2*.3), unit(n+s2*.3)]), D=np.vstack([flat(calm(c, D), n)]*2), uv=np.vstack([np.c_[np.full(k, x0+e[0]), vv], np.c_[np.full(k, x0+e[1]), vv]]), C=np.tile(np.full(k, shade), 2), tone=np.tile(q, 2), weight=weight, rows=k))


def track(p0, length, steps, give=None, over=.0020, turn=1.):
    """From points along the hair direction, kept on the hair or, past its edge, just over the skin."""
    q = p0.copy(); out = [q.copy()]; st = length/steps; old = None
    for i in range(steps):
        f = near(q, D)*turn; n = near(q, Hn); f = flat(f, unit(n)); f = f if give is None else unit(f+give); f = f if old is None else unit(.65*f+.35*old); old = f; q = q+f*st[:, None]
        g, h = near(q, H, 6), near(q, Hn, 6); off = ((q-g)*unit(h)).sum(1, keepdims=True); on = q-unit(h)*off; away = tree.query(on, workers=-1)[0]; hs, c, sn = skin(q); down = c+sn*over; k = np.clip((away-.002)/.004, 0, 1)[:, None]; q = on*(1-k)+down*k; hs, c, sn = skin(q); q = np.where((hs < over)[:, None], c+sn*over, q); out.append(q.copy())
    return np.stack(out, 1)


def spread(P, count, room=None):
    """That many points, evenly apart; `room` makes some places denser."""
    r = np.ones(len(P)) if room is None else room; area = np.zeros(len(P)); pr = rng.random(len(P))**(1/r); o = np.argsort(-pr); lo, hi = .0005, .05
    for _ in range(18):
        gap = (lo*hi)**.5; free = np.ones(len(P), bool); got = []; tr = cKDTree(P)
        for i in o:
            if free[i]: got.append(i); free[tr.query_ball_point(P[i], gap/np.sqrt(r[i]))] = False
            if len(got) > count*1.02: break
        if len(got) > count: lo = gap
        else: hi = gap
    return np.array(got)


front = np.clip((H[:, 2]-(X[part == 'head'][:, 2].max()-.09))/.03, 0, 1)
inb = np.where(within < -.003)[0]
if LOCKS:
    import locks; from types import SimpleNamespace
    cards, card, atlas, ref = locks.lay(SimpleNamespace(rng=rng, H=H, Hn=Hn, Hs=Hs, unit=unit, near=near, flat=flat, track=track, spread=spread, tree=tree, photo=photo, S=S, LUM=LUM, inside=inb, front=front, combed=combed, high=high, deep=sunk_, tone=how.get('warm', [1, 1, 1]), skin=skin, ears=ears, top=top), LOCKS, LONG, how.get('single', 260)); NT, few = locks.SPARE, locks.SPARE//2
    Image.fromarray(atlas.clip(0, 255).astype(np.uint8)).save(R+'out/hair_albedo.png'); Image.fromarray(np.full((8, 8, 3), (round(np.sqrt(ref)*255), 0, 255), np.uint8)).save(R+'out/hair_surface.png'); Image.fromarray(np.full((8, 8, 3), (255, 128, 255), np.uint8)).save(R+'out/hair_flow.png')
elif short:
    pool = rng.choice(inb, min(len(inb), 14000), replace=False); up = np.clip((H[pool][:, 1]-(top-.10))/.05, 0, 1); seeds = pool[spread(H[pool], how.get('tufts', 1500), 1+.9*up+.8*front[pool])]; up = np.clip((H[seeds][:, 1]-(top-.10))/.05, 0, 1)
    L_ = rng.uniform(.75, 1.25, len(seeds))*(.018+.014*up)*LONG; steps_ = 3 if LONG < 1.5 else 6; give = rng.normal(0, .3/LONG, (len(seeds), 3)); lines = track(H[seeds], L_, steps_, give); x = np.linspace(0, 1, steps_+1)
    if LONG > 1.5:          # long tufts end soon after the hair does: none runs down a cheek or over the nose
        away = tree.query(lines.reshape(-1, 3), workers=-1)[0].reshape(lines.shape[:2]); far_ = away > how.get('overhang', .009); end = np.where(far_.any(1), np.maximum(far_.argmax(1)-1, 1), steps_)/steps_; j = x[None]*end[:, None]*steps_; i0 = np.minimum(j.astype(int), steps_-1); f_ = (j-i0)[..., None]; r_ = np.arange(len(lines))[:, None]; lines = lines[r_, i0]*(1-f_)+lines[r_, i0+1]*f_; L_ = L_*end; keep = end > .34; lines, up, L_ = lines[keep], up[keep], L_[keep]
    for q, u, l in zip(lines, up, L_):
        rise = rng.uniform(.2, 1.)*(.0012+.0034*u)*LONG; card(q, near(q, Hs), WID*rng.uniform(.75, 1.2), rng.integers(NT-few), -.0012+(rise+.0012)*x**.8, l*rng.uniform(.6, 1.4), 1.)
else:
    layer = Z['layer']; order = [i for i in rng.permutation(len(G)) if ln[i] > .08]; order.sort(key=lambda i: layer[i]); order = order[:how.get('ribbons', 420)]
    over = lambda g: g-unit(near(g, Hn))*(((g-near(g, H, 6))*unit(near(g, Hn))).sum(1)*np.clip((g[:, 1]-top+.1)/.03, 0, 1))[:, None]          # the crown has been calmed since they were drawn
    G = [over(g) for g in G]
    for i in order:          # ribbons are opaque. They start where the hair has closed
        ok = ~((past(G[i]) > -5) & (line(G[i]) > .3)); a, b = (lambda e: (e[0], e[1]) if len(e) else (0, 0))(max(np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])).reshape(-1, 2).tolist(), key=lambda e: e[1]-e[0], default=[])); G[i] = G[i][a:b]
    order = [i for i in order if len(G[i]) > 16]; run = lambda g: np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]
    # hair gathers into locks that draw together downwards, end where they like and catch the light one by one
    mid = np.array([G[i][int(len(G[i])*.65)] for i in order]); heads = spread(mid, how.get('locks', 30)); own_ = cKDTree(mid[heads]).query(mid)[1]; longer = rng.normal(0, .013, len(heads)); paler = np.exp(rng.normal(0, .16, len(heads)))
    for r, i in enumerate(order):
        g = G[i]; s = run(g); lock = own_[r]; h = G[order[heads[lock]]]; free = g[-1, 1] < how['low']+.03; l = s[-1]+(longer[lock]+rng.uniform(-.02, .012) if free else 0); l = max(l, .06)
        a0 = 0 if s[-1] < .15 or rng.random() < .6 else rng.uniform(0, s[-1]*.3); k = int(np.clip(round((l-a0)/.024), 5, 20)); q = np.linspace(a0, l, k+1); c = np.stack([np.interp(q, s, g[:, j]) for j in range(3)], 1); c[q > s[-1], 1] -= q[q > s[-1]]-s[-1]
        x = np.linspace(0, 1, k+1); n_ = unit(near(c, Hn)); f_ = unit(np.gradient(c, axis=0)); s_ = np.cross(n_, f_)
        o_ = np.argsort(-h[:, 1]); to = np.stack([np.interp(-c[:, 1], -h[o_, 1], h[o_, j]) for j in (0, 2)], 1)-c[:, [0, 2]]; away = (np.c_[to[:, 0], np.zeros(k+1), to[:, 1]]*s_).sum(1); away = np.clip(away, -.02, .02)*(np.abs(away) < .035); pull = np.clip((x-.3)/.7, 0, 1); pull = pull*pull*(3-2*pull) if free else pull*0
        c = c+s_*(away*pull*.6)[:, None]+n_*(.0035*pull*(1-np.minimum(np.abs(away)/.014, 1)))[:, None]
        for _ in range(3): c[1:-1] = .5*c[1:-1]+.25*(c[2:]+c[:-2])
        low_ = 1-.75*np.clip((c[:, 1]-top+.08)/.03, 0, 1); layer_ = [.0002, .0009, .0017, .0005][int(layer[i]) % 4]; hs = skin(c[:1])[0][0]; root = np.clip(1-(q-a0)/.03, 0, 1)**2; n_ = unit(n_-s_*(np.clip(away/.014, -1, 1)*pull*.55)[:, None])
        card(c, n_, WID*rng.uniform(.7, 1.2), rng.integers(NT-few), (layer_+rng.normal(0, .0003)+.0025*x*rng.random())*low_*(1-root)-min(max(hs-.0012, 0), .006)*root, rng.uniform(.7, 1.3)*(l-a0)/.3/(1+.35*layer[i]), 1., paler[lock]*np.exp(rng.normal(0, .08)))
body = len(cards)
# across the hairline
if LOCKS: thick, dense = cKDTree(p[::7]), np.where(al[at][::7] > .39, 1., 0.)
if short:
    gap = .0016; o = rng.permutation(len(rim)); keep_ = []; free = np.ones(len(rim), bool)
    for i in o:
        if free[i]: keep_.append(i); free[rt.query_ball_point(rim[i], gap)] = False
    q0 = rim[keep_]; inn = near(q0, Hn); fw = flat(near(q0, D), unit(inn)); cen = tree.query(q0, k=60)[1]; out = flat(q0-H[cen].mean(1), unit(inn)); s = (fw*out).sum(1); L_ = rng.uniform(.012, .022, len(q0)) if short else rng.uniform(.014, .04, len(q0))
    back = np.where(s > .15, L_*rng.uniform(*((-.2, .8) if short else (.45, .8)), len(q0)), rng.uniform(-.001, .006, len(q0))); start = q0-fw*back[:, None]+out*np.where(s > .15, 0, rng.uniform(-.002, .0025, len(q0)))[:, None]; lines = track(start, L_, 3, rng.normal(0, .22, (len(q0), 3)), .0022); x = np.linspace(0, 1, 4)
    for q in lines:
        if tree.query(q)[0].mean() > .0045: continue        # strayed onto the cheek
        if LOCKS and dense[thick.query(q[0], k=60)[1]].mean() < .45: continue        # no hair about it to belong to
        n_ = unit(near(q, Hn)); card(q, n_, .0085*rng.uniform(.7, 1.2), rng.integers(NT-few, NT), .0004+.0014*x*rng.random(), .02*rng.uniform(.5, 1.5) if short else rng.uniform(.25, .8), 1.)
else:          # short fine hairs of every length, rooted all over the zone where hair thins out, lying back the way it goes
    pool = np.flatnonzero((line(H) > .5) & (beyond > -10) & (beyond < np.where(high < .0018, 7, -2))); q0 = H[pool[spread(H[pool], how.get('fine', 380))]]; b_ = past(q0); L_ = rng.uniform(.010, .038, len(q0)); x = np.linspace(0, 1, 4)
    for q, t_ in zip(track(q0, L_, 3, rng.normal(0, .12, (len(q0), 3)), .0022), b_):
        if ears.query(q)[0].min() < .011 or past(q[-1:])[0] > 9: continue
        card(q, unit(near(q, Hn)), .009*rng.uniform(.7, 1.2), rng.integers(NT-few, NT), .0005+.0012*x*rng.random(), rng.uniform(.4, .9), 1., part=int(rng.integers(TH//SH)))
print('cards', body, 'across the hairline', len(cards)-body)
cards = [cards[i] for i in np.argsort([-c['weight'] for c in cards])]; o = np.cumsum([0]+[2*c['rows'] for c in cards]); F = []
for c, b in zip(cards, o): k = c['rows']; i = np.arange(k-1); F.append(np.stack([np.c_[b+i, b+k+i, b+i+1], np.c_[b+k+i, b+k+i+1, b+i+1]], 1).reshape(-1, 3))
J_ = lambda k: np.concatenate([c[k] for c in cards])
out = {'hair': dict(V=J_('V'), F=np.vstack(F), N=J_('N'), D=J_('D'), uv=J_('uv'), C=np.c_[J_('C')*(.35+.65*shelter(J_('V'), J_('N'))), (J_('tone')/2.5).clip(0, 1)]), 'hairbase': dict(V=V2, F=T2, N=N2, D=D2, uv=uv, C=np.c_[(.9 if short else .85)*(.3+.7*shelter(V2, N2))*(.12+.88*agree), np.full(len(V2), .4)])}
print('triangles: cap', len(T2), 'cards', len(out['hair']['F']))


def weights(V):
    """Hair hangs on the head and hands over to the chest below it."""
    from rig import FOLD
    names = [str(x) for x in np.load('mhr/assets/rig.npz')['joint_names']]; J = W['state'][:, :3]/100; hd, nk, s3, s2 = (names.index(k) for k in ('c_head', 'c_neck', 'c_spine3', 'c_spine2')); y = V[:, 1]
    a = np.interp(y, [J[nk][1]-.12, J[hd][1]+.01], [0, 1]); a = a*a*(3-2*a); b = np.interp(y, [J[nk][1]-.24, J[nk][1]-.10], [.5, 0]); w = np.zeros((len(V), len(names))); w[:, hd] = a; w[:, nk] = (1-a)*.25; w[:, s3] = (1-a)*.75*(1-b); w[:, s2] = (1-a)*.75*b; return w@FOLD


from rig import unpose, turn
r_ = np.load(R+'rest.npz', allow_pickle=True); fin = {}
for k, q in out.items():
    w = weights(q['V']); V_, inv = unpose(q['V'], w, r_['M']); fin.update({k+'/V': V_, k+'/N': turn(q['N'], inv), k+'/D': turn(q['D'], inv), k+'/W': w, k+'/F': q['F'], k+'/uv': q['uv'], k+'/C': q['C']})
fin['rows'] = np.array([c['rows'] for c in cards]); np.savez(R+'hair_rest.npz', **fin)
