"""Labels for the two captures with bare arms: python seg_bare.py KEY

The rules were read off the pictures of each capture, like seg.py and
seg_him.py. A new person needs new ones.
"""
import sys
from scan import *; from seg import *
KEY = sys.argv[1]; mk = settings(KEY)


def runner(v, r, g, b, lum, sat):
    """HSR0028-093: pale T-shirt, black joggers, long brown hair, one foot in the air."""
    x, y, z = v.T; l = np.full(len(v), TOP); skin = (r > b*1.17) & (r > g*1.04) & (lum > .36)
    l[(lum < .30) & (y < 1.0)] = LEGS; l[(y < .62) & (z > -.4)] = LEGS; l[skin] = SKIN
    l[(y > .93) & (lum < .40) & (r > b*1.12) & ((z < .22) | (y > 1.18))] = HAIR
    l[(y < .105)] = SHOE; l[(z < -.375) & (y < .6)] = SHOE
    return l


def polo(v, r, g, b, lum, sat):
    """HSR0040-086: navy polo, denim shorts, sandals, grey hair, something green in the right hand."""
    x, y, z = v.T; l = np.full(len(v), TOP); skin = (r > b*1.15) & (r > g*1.03) & (lum > .25)
    l[y < 1.02] = LEGS; l[(b > r*1.15) & (lum < .28) & (y > .9)] = TOP; l[skin] = SKIN; l[(y < .5) & (l != SKIN)] = SKIN
    l[(y > 1.63) & (sat < .13) & ((y > 1.795) | (z < .07))] = HAIR
    l[(y < .2) & (lum < .30) & (sat < .2)] = SHOE; l[(y < .035) | ((y < .13) & (z < -.33))] = SHOE; l[(g > r*1.08) & (g > b*1.5)] = JUNK
    return l


if __name__ == '__main__':
    import gl
    v, f, t, g_ = load(KEY, mk['stem']); c = vcolor(KEY, v, f, t, g_); r, g, b = c.T
    l = {'runner': runner, 'polo': polo}[mk['labels']](v, r, g, b, c@[.3, .59, .11], c.max(1)-c.min(1))
    A = adj(f, len(v)); l = vote(l, A, 14); l = islands(l, f, len(v), 1500); [np.save(ROOT+KEY+f'/{n}.npy', l) for n in ('labels', 'labels2')]; print(dict(zip(NAMES, np.bincount(l, minlength=6))))
    pal = np.array([[1, .7, .5], [.45, .2, .1], [.9, .9, .95], [.2, .4, .8], [.2, .8, .4], [1, 0, 1]]); m = gl.mesh(v, f, c=pal[l]); o = (v.min(0)+v.max(0))/2
    gl.sheet([gl.draw([m], y, (o[0], .93, o[2]), .97, (560, 1000)) for y in (0, 1.57, 3.14, -1.57)], f'o1_{KEY}.png')
