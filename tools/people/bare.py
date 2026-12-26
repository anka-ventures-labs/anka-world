"""Real skin on arms and legs: python bare.py NAME

limbs.py had only hands to work with and filled the rest with one tone. The
capture with bare limbs shows them, so they are read off it through the body
person.py fitted to it. What one side does not show is taken from the other,
what neither shows runs on from its surroundings. Colours are matched on the
face, which both captures show. Hands stay those of limbs.py.
Writes NAME/out/body_albedo.png, body_normal.png and body_surface.png.
"""
import sys
import scipy.sparse as sp, scipy.sparse.linalg as sl
from bake import *; from seg import vcolor, adj; from scipy.spatial import cKDTree
LUMA = np.array([.3, .59, .11], np.float32)
NAME = sys.argv[1]; WHO = settings(NAME); A, B = WHO['captures']; SZ = 4096; O = ROOT+NAME+'/'


def face(key):
    mk = settings(key); v, f, t, g = load(key, mk['stem']); l = np.load(ROOT+key+'/labels.npy'); k = (l == 0) & (v[:, 1] > mk['face']['low']) & (v[:, 2] > mk['face']['back']); return np.median(vcolor(key, v, f, t, g)[k], 0)


match = face(A)/face(B); print('colour of', A, 'over', B, match.round(3))
S = Source(B, settings(B)); W = np.load(ROOT+B+'/person.npz', allow_pickle=True); X, F, part = W['P'].astype(float), W['F'], W['part']; N = normals(X, F)
q = np.load('mhr/assets/lod1.npz'); base = q['base_shape']/100.; uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; Z = np.load(O+'head_raw.npz'); rest = np.ones(len(F), bool); rest[Z['ff']] = False
P, n, b, m = layout(X, N, base, F[rest], uv, uf[rest], SZ); limb = (np.isin(part, ['arm', 'leg', 'foot', 'neck']) | ((part == 'trunk') & (base[:, 1] > 1.25))).astype(float); hand = (part == 'hand').astype(float)
who = layout(X, N, np.stack([limb, hand, hand], 1), F[rest], uv, uf[rest], SZ)[2]; on = m & (who[..., 0] > .5); idx = np.where(on)
ad = adj(S.f, len(S.v)); D = np.asarray(ad.sum(1)).ravel()+1e-9; ok = (S.lab == 0).astype(np.float32)
for _ in range(30): ok = np.minimum(ok, (ad@ok)/D)          # away from sleeves and hems
d, fi, w = S.at(P[idx], ok[S.f].min(1) > .9); col = S.color(fi, w)*match; sn = S.normal(fi, w); nn = n[idx]/np.linalg.norm(n[idx], axis=1, keepdims=True); g = np.clip((.022-d)/.006, 0, 1)*np.clip(((sn*nn).sum(1)-.3)/.3, 0, 1)
g *= (col[:, 0] > col[:, 2]*1.12) & (col[:, 0] > col[:, 1]*1.04); away = P[idx]-(S.v[S.f[fi]]*w[..., None]).sum(1); away -= nn*(away*nn).sum(1, keepdims=True); g *= np.clip((.004-np.linalg.norm(away, axis=1))/.0025, 0, 1)         # only skin straight above: at a sleeve's edge the nearest point is the same for a whole strip
lum = col@LUMA; g *= np.clip((lum/np.median(lum[g > .9])-.55)/.15, 0, 1); S = None; col = col.astype(np.float32); print('limb texels seen %.2f' % (g > .5).mean())
C = np.zeros((SZ, SZ, 3), np.float32); G = np.zeros((SZ, SZ), np.float32); C[idx] = col; G[idx] = g; q_ = b[idx]
src = np.where(g > .7)[0]; dst = np.where(g < .3)[0]; dd, ii = cKDTree(q_[src]*[-1, 1, 1]).query(q_[dst], workers=2, distance_upper_bound=.004); k = np.isfinite(dd); j = dst[k]; C[idx[0][j], idx[1][j]] = col[src][ii[k]]; G[idx[0][j], idx[1][j]] = 1; print('from the other side %.2f' % (len(j)/len(g)))
G = np.minimum(G, cv2.GaussianBlur(cv2.erode(np.where(m, G, 1), np.ones((9, 9))), (0, 0), 4)); seen = G[idx] > .8; 
# broad colour lives on the body's surface, not in the texture, so it crosses seams and evens out light and shade; fine detail comes on top
old = np.asarray(Image.open(ROOT+A+'/out/body_albedo.png').convert('RGB').resize((SZ, SZ))).astype(np.float32); h = m & (who[..., 1] > .5); G = np.where(h, 1, G); C = np.where(h[..., None], old, C)
blur = lambda x, k: cv2.GaussianBlur(x, (0, 0), k); gb = blur(G, 26); broad = blur(C*G[..., None], 26)/np.maximum(gb, 1e-3)[..., None]; fine = (C-broad).clip(-24, 24)*G[..., None]
at = np.zeros((len(X), 3)); wt = np.zeros(len(X)); rf, ru = F[rest].ravel(), uf[rest].ravel(); px = (uv[ru]*[SZ, -SZ]+[0, SZ]).astype(int).clip(0, SZ-1); hv = np.isin(part, ['hand'])
np.add.at(at, rf, broad[px[:, 1], px[:, 0]]*gb[px[:, 1], px[:, 0], None]); np.add.at(wt, rf, gb[px[:, 1], px[:, 0]]); at /= np.maximum(wt, 1e-6)[:, None]; know = np.where(np.isin(part, ['hand']), 0, (wt > .5*np.bincount(rf, minlength=len(X)))*1.)
ha = np.asarray(Image.open(O+'out/head_albedo.png').convert('RGB')).astype(np.float32); hw = ha.shape[0]; ab = Z['ab']; ff, fu = F[Z['ff']].ravel(), uf[Z['ff']].ravel(); seam = np.isin(ff, rf); p2 = (((uv[fu[seam]]-ab[:2])/(ab[2:]-ab[:2]))*[hw, -hw]+[0, hw]).astype(int).clip(0, hw-1); hb = blur(ha, 12)[p2[:, 1], p2[:, 0]]
for v_ in np.unique(ff[seam]): at[v_] = hb[ff[seam] == v_].mean(0); know[v_] = 30
Am = adj(F, len(X)); Lp = sp.diags(np.asarray(Am.sum(1)).ravel())-Am; low = sl.splu((sp.diags(know*.02+1e-7)+Lp).tocsc()).solve(at*(know*.02)[:, None])
T3 = lambda c: layout(X, N, c, F[rest], uv, uf[rest], SZ)[2]
# hands: their own detail and shading, on the tone of the arm they join
fine = fine.astype(np.float32); own = blur(old*h[..., None], 60)/np.maximum(blur(h.astype(np.float32), 60), 1e-3)[..., None]; hf = blur((who[..., 1]).astype(np.float32), 6)[..., None]
del broad, P, n; base_ = T3(low.astype(np.float32)); out = base_+fine*(1-hf)+(old-own)*hf; tone = np.median(low[np.isin(part, ['arm'])], 0); print('skin', tone.round())
rng = np.random.default_rng(2); pores = sum(cv2.resize(cv2.GaussianBlur(rng.normal(size=(SZ//s, SZ//s)).astype(np.float32), (0, 0), 1.2), (SZ, SZ))*k for s, k in ((1, 5.), (4, 7.), (16, 9.))); out = out*(1+(1-np.clip(G, 0, 1))[..., None]*pores[..., None]/255*1.2)       # skin nobody saw is not one flat tone
out = np.where(m[..., None], out, fill(out, m.astype(np.float32))).astype(np.float32)
L = out@LUMA; h1 = cv2.GaussianBlur(np.clip((L-cv2.GaussianBlur(L, (0, 0), 9))/255, -.06, .06), (0, 0), 1.); gx, gy = cv2.Sobel(h1, cv2.CV_32F, 1, 0), cv2.Sobel(h1, cv2.CV_32F, 0, 1); nm = np.dstack([-gx, gy]); nm = np.dstack([nm, np.sqrt(np.clip(1-(nm**2).sum(-1), .05, 1))])
sur = np.dstack([np.full((SZ, SZ), .13*255)+h1*200, np.full((SZ, SZ), 255), np.zeros((SZ, SZ))])
sv = lambda x, name, s: Image.fromarray(np.clip(x+.5, 0, 255).astype(np.uint8)).resize((s, s), Image.LANCZOS).save(O+'out/'+name)
sv(out, 'body_albedo.png', 4096); sv((nm*.5+.5)*255, 'body_normal.png', 4096); sv(sur, 'body_surface.png', 512)
Y = np.load(O+'rest.npz', allow_pickle=True)['X']; me = lambda t: gl.mesh(Y, F[rest], normals(Y, F), t=uv, g=uf[rest], tx=gl.tex(Image.fromarray(t.astype(np.uint8))), lit=.25)
gl.sheet([gl.draw([x], y, (0, Y[:, 1].max()*.5, 0), Y[:, 1].max()*.53, (700, 1000)) for x in (me(old), me(out)) for y in (0, 3.14)], f'bare_{NAME}.png')
