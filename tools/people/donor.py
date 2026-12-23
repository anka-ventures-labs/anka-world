"""People who only lend their clothes: python donor.py KEY labels|carry

Nobody's face or body is taken from these scans, so the long chain for heads,
hands, eyes and hair is not run. `labels` writes labels.npy, which body.py fits
a body under, and labels2.npy, which cloth.py cuts garments by: here a blazer
and what is worn under it are two garments. `carry` hands the fitted body on to
rest.py as it is.

    seg   labels:  python donor.py KEY labels ; python body.py KEY
          rest:    python donor.py KEY carry  ; python rest.py KEY ; python cloth.py KEY
"""
import sys
from scan import *
INNER = 5          # in labels2.npy: cloth seen under an open outer garment


def smoothed(A, D, x, k):
    x = x.astype(np.float32)
    for _ in range(k): x = .5*x+.5*(A@x)/(D if x.ndim == 1 else D[:, None])
    return x


def suit(v, q, lum, busy):
    """Black blazer, mottled top, black trousers, black shoes."""
    from seg import SKIN, HAIR, TOP, LEGS, SHOE, JUNK
    x, y, z = v.T; r, g, b = q.T; l = np.full(len(v), TOP); skin = (r > b*1.35) & (r > .22)
    inner = (busy > .05) & (lum > .12) & (y > .80) & (y < 1.44) & ~skin
    sleeve = ((x < -.262) & (z > np.where(y < .9, 0, -.09))) | ((x > .098) & (y > .80))
    l[(y < np.where(z > .08, .836, .868)) & ~sleeve] = LEGS; l[y < .80] = LEGS; l[(y < .80) & (x < -.262) & (y > .765) & (z > -.02)] = TOP
    l[inner] = JUNK; l[y < .075] = SHOE; l[skin & (y > 1.38)] = SKIN; l[skin & (y > .68) & (y < .9) & ((x < -.24) | (x > .09))] = SKIN
    l[(g > r*1.15) & (g > b*1.5) & (lum > .2)] = JUNK; l[(y > 1.47) & ~skin] = HAIR
    return l


def polo(v, q, lum, busy):
    """Striped polo, light trousers, trainers; the arms are bare and hold a bar."""
    from seg import SKIN, HAIR, TOP, LEGS, SHOE, JUNK
    x, y, z = v.T; r, g, b = q.T; l = np.full(len(v), TOP); skin = (r > b*1.28) & (r > .4)
    hem = np.interp(z, [-.15, -.06, .02, .2], [.772, .776, .788, .793]); l[y < hem] = JUNK; l[y < hem-.02] = LEGS; l[y < .055] = SHOE       # the underside of the hem belongs to nothing
    l[(y < .13) & (b > r*1.03)] = SHOE; l[skin & (y > .95)] = SKIN; l[(z > .24) & (y > .9)] = SKIN; l[(z > .24) & (y > .9) & ~skin & (lum > .55)] = JUNK
    l[(y > 1.462) & ~skin] = HAIR; l[(y > 1.40) & ~skin & (np.hypot(x-.03, z+.02) < .115) & (lum < .5)] = HAIR
    return l


def blouse(v, q, lum, busy):
    """Striped blouse with the arms anywhere, blue jeans, dark hair, a phone in the hand."""
    from seg import SKIN, HAIR, TOP, LEGS, SHOE, JUNK
    x, y, z = v.T; r, g, b = q.T; l = np.full(len(v), TOP); s = (q.max(1)-q.min(1))/(q.max(1)+1e-6)
    l[(y < .985) & (s > .4) & (b > r*1.25) & (lum > .12)] = LEGS; l[(y < .985) & (y > .1) & (np.abs(x) < .16) & (np.abs(z) < .15) & (lum < .55)] = LEGS; l[(y < .8) & (y > .1)] = LEGS
    skin = (r > b*1.17) & (r > g*1.04) & (lum > .36); l[skin & (y > .68)] = SKIN; l[y < .1] = SHOE
    dark = (lum < .36) & (r >= b*1.02); l[dark & (y > .95) & (z < .03)] = HAIR; l[dark & (y > 1.33)] = HAIR; l[(y > 1.37) & (l == TOP)] = HAIR
    l[dark & (y > 1.05) & (z > .16)] = JUNK
    return l


if __name__ == '__main__':
    KEY, what = sys.argv[1], sys.argv[2]; R = ROOT+KEY+'/'; mk = settings(KEY)
    if what == 'labels':
        from seg import *
        import gl
        p = R+'color8k.jpg'
        if not os.path.exists(p): Image.open(R+mk['stem']+'_u0_v0_diffuse.png').convert('RGB').resize((8192, 8192), Image.LANCZOS).save(p, quality=93)
        v, f, t, g = load(KEY, mk['stem']); c = vcolor(KEY, v, f, t, g); A = adj(f, len(v)); D = np.asarray(A.sum(1)).ravel()+1e-9
        raw = c@[.3, .59, .11]; q = smoothed(A, D, c, 8); lum = smoothed(A, D, raw, 30); busy = np.sqrt(np.maximum(smoothed(A, D, raw**2, 30)-lum**2, 0))
        l = globals()[mk['donor']](v, q, lum, busy); l = vote(l, A, 14); l = islands(l, f, len(v), 2500); np.save(R+'labels2.npy', l)
        fit = l.copy()
        if mk['donor'] == 'suit': fit[(l == JUNK) & (v[:, 1] > .8) & (v[:, 0] < .1)] = TOP       # both layers bound the body
        w = np.array(mk['joints']['l_wrist']), np.array(mk['joints']['r_wrist'])
        fit[(l == SKIN) & (v[:, 1] < mk['chest']) & (np.minimum(*(np.linalg.norm(v-k, axis=1) for k in w)) > .17)] = JUNK        # a bare forearm is not a hand
        fit[(l == SKIN) & (v[:, 1] < mk['chest']) & (np.maximum(*((v-k)@(k-np.array(mk['joints'][e])) for k, e in zip(w, ('l_lowarm', 'r_lowarm')))) < 0)] = JUNK
        np.save(R+'labels.npy', fit); print(dict(zip(NAMES, np.bincount(l, minlength=6))))
        pal = np.array([[1, .7, .5], [.45, .2, .1], [.9, .9, .95], [.2, .4, .8], [.2, .8, .4], [1, 0, 1]])
        gl.sheet([gl.draw([gl.mesh(v, f, c=pal[a])], y, (v[:, 0].mean(), .84, .03), .9, (480, 900)) for a in (l, fit) for y in (0, 1.57, 3.14, -1.57)], f'{KEY}-labels.png', 4)
    else:
        b = dict(np.load(R+'body.npz', allow_pickle=True))
        np.savez(R+'wrap.npz', X=b['P'], F=b['F'], part=b['part'], state=b['state'], rstate=b['rstate'], pose=b['pose'], idc=b['idc'], ex=b['ex'], dom=b['dom'])
