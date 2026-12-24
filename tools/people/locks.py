"""Longer hair in curved locks, for cards.py: each lock has the colour and shine that was photographed where it lies.

Tufts of a cropped head share a few strips of strands and lie flat. Hair some centimetres long
is seen as locks: they root deep, rise over one another, swing sideways and part at their tips.
So every lock has hairs of its own that run through from root to tip, takes its colour and shine along its line
from the picture, and has room under the outline to lie in several layers. Single loose hairs stand off outside. Metres.
"""
import numpy as np, cv2

SIDE, W, L = 4096, 64, 384          # the picture, and one lock's strip in it: 64 across and 10 down
SPARE = 32                          # strips of 128 by 256 along the bottom, for single hairs


def threads(rng, wide, tall, count, ends, thick, heads=3, root=.0, uneven=.0):
    """Hairs side by side that draw together and end one by one. How dense they are, and how light each one is along all its length."""
    y = np.linspace(0, 1, tall); x = np.arange(wide)[None]+.5; a = np.zeros((tall, wide), np.float32); tone = np.full((tall, wide), 1-uneven, np.float32); to = rng.uniform(.25, .75, heads)*wide; all_ = np.interp(y, np.linspace(0, 1, 5), rng.normal(0, wide*.030, 5))
    for i in rng.permutation(count):
        x0 = (.06+.88*(i+rng.uniform(.1, .9))/count)*wide; end = rng.uniform(*ends)*(1-.25*abs(2*x0/wide-1)**1.5); goal = to[np.abs(to-x0).argmin()]+rng.normal(0, wide*.05); pull = np.clip((y-.25)/.75, 0, 1)**1.4*rng.uniform(.5, .95); wave = all_+np.interp(y, np.linspace(0, 1, 4), rng.normal(0, wide*.020, 4))
        c = np.clip(x0+(goal-x0)*pull+wave, 1.5, wide-1.5); w = thick*rng.uniform(.7, 1.3)*np.clip((end-y)/.40, 0, 1)**.6*np.clip((y-rng.uniform(0, 1)*root)/.06+(root == 0), 0, 1); on = np.clip(w[:, None]/2+.5-np.abs(x-c[:, None]), 0, 1)*np.minimum(1, w/.6)[:, None]
        own = np.exp(rng.normal(0, uneven))*(1+.35*uneven*np.sin(6.28*(y*rng.uniform(.6, 1.6)+rng.random()))); tone = tone*(1-on)+own[:, None]*on; a = np.maximum(a, on)
    return a, tone


def lay(k, count, long, loose=140):
    """k: what cards.py knows of the head. Returns the cards, a function for further single hairs, and the picture with its mean light."""
    rng, H, Hn, Hs, unit, near, flat = k.rng, k.H, k.Hn, k.Hs, k.unit, k.near, k.flat; atlas = np.zeros((SIDE, SIDE, 4), np.float32); cards = []; top = k.top
    pool = rng.choice(k.inside, min(len(k.inside), 16000), replace=False); high_ = lambda p: np.clip((p[:, 1]-(top-.10))/.06, 0, 1); front = k.front[pool]; pick = pool[k.spread(H[pool], count, 1+.7*high_(H[pool])+.6*front)]; q0 = H[pick]; up = high_(q0); ahead = k.front[pick]; n_ = len(pick); steps = 14
    size = (.056+.078*up+.022*ahead)*long*rng.uniform(.75, 1.25, n_); back = k.track(q0, size*.30, 3, turn=-1.)[:, -1]          # from its root, a third of its length before the place it was picked for
    lines = k.track(back, size, steps, rng.normal(0, .06, (n_, 3)), .0030); x = np.linspace(0, 1, steps+1)
    off = k.tree.query(lines.reshape(-1, 3), workers=-1)[0].reshape(n_, steps+1); over = off > np.where(ahead > .5, .012, .006)[:, None]; way = unit(np.diff(lines, axis=1).reshape(-1, 3)).reshape(n_, steps, 3); bent = np.zeros_like(over); bent[:, 3:] = (way[:, 2:]*way[:, :-2]).sum(2) < .55; spill = k.combed[pick] & (off > .0035).any(1); over |= bent          # a lock ends where the hair about it turns sharply: it belongs to another
    end = np.where(over.any(1), np.maximum(over.argmax(1)-1, 1), steps); j = x[None]*end[:, None]; i0 = np.minimum(j.astype(int), steps-1); f = (j-i0)[..., None]; r = np.arange(n_)[:, None]; lines = lines[r, i0]*(1-f)+lines[r, i0+1]*f; size = size*end/steps
    for _ in range(6): lines[:, 1:-1] = .5*lines[:, 1:-1]+.25*(lines[:, 2:]+lines[:, :-2])          # no corners
    good = (size > .016) & ~spill;          # hair combed back from its line never lies on the forehead
    print('combed back: %d locks left out, they would lie on the forehead' % spill.sum()); order = np.flatnonzero(good)[:640]; layer = rng.random(n_)**.8; strips, grain = [], []; wide = rng.uniform(.85, 1.3, n_)*np.where(up > .3, .0145, .0105)
    for i in order:          # the picture along each line, looked at from outside
        q = lines[i]; s = np.linspace(0, 1, L); c = np.stack([np.interp(s, x, cv2.GaussianBlur(q[:, j:j+1].astype(np.float32), (1, 3), 0)[:, 0]) for j in range(3)], 1); n = unit(near(c, Hn)); fw = unit(np.gradient(c, axis=0)); side = np.cross(n, fw); u = (np.arange(W)+.5)/W-.5
        d, fi, w = k.photo((c[:, None]+side[:, None]*(u*wide[i])[None, :, None]).reshape(-1, 3), np.repeat(n, W, 0)); C = k.S.color(fi, w).reshape(L, W, 3); Y = C@k.LUM; g = np.abs(Y-cv2.GaussianBlur(Y, (0, 0), 3)); strips.append(C); grain.append(float(np.quantile(cv2.blur(g, (W, 65))[32:-32:32], .2)/max(Y.mean(), 4)))
    grain = np.array(grain); level = np.median(grain[grain > np.quantile(grain, .4)]); seen = np.flatnonzero(grain > level*.55); print('locks: %d, of which %d wear what was photographed there and %d a strip from elsewhere' % (len(order), len(seen), len(order)-len(seen))); mean = np.median(np.concatenate([strips[i].reshape(-1, 3)[::97] for i in seen]), 0); light = mean@k.LUM
    for a_, i in enumerate(order):
        C = strips[a_] if grain[a_] > level*.55 else strips[rng.choice(seen)]; C = cv2.GaussianBlur(C.astype(np.float32), (0, 0), sigmaX=24, sigmaY=11, borderType=cv2.BORDER_REPLICATE); Y = C@k.LUM          # the picture says how light the lock is along its way and which colour. Its single hairs are cut wherever the lock bends off them
        Y = light*np.clip(Y/light, .35, 3.4)**1.1*np.exp(rng.normal(0, .16)); C = C*.25*(Y/np.maximum(C@k.LUM, 1))[..., None]+Y[..., None]*(mean/light)*.75          # of one hue: skin that shone through a fringe is no fair hair
        x0, y0 = a_ % 64*W, a_//64*L; al, tone = threads(rng, W, L, 30, (.62, 1.), 2.3, heads=rng.integers(1, 4), root=.20, uneven=.30); atlas[y0:y0+L, x0:x0+W, :3] = C*tone[..., None]; atlas[y0:y0+L, x0:x0+W, 3] = al*255
        q = lines[i]; n = unit(near(q, Hs)); n0 = unit(near(q, Hn)); fw = unit(np.gradient(q, axis=0)); side = np.cross(n0, fw); room = np.maximum(near(q, k.high[:, None])[:, 0]-.0030, .0004); deep = np.minimum(k.deep, room); l = layer[i]; swing = size[i]/.08
        rise = -deep*(1-l)*.70-np.minimum(deep*1.15, room)*(1-x)**2+(.0006+.0042*l*swing)*np.sin(np.pi*np.clip(x*1.05, 0, 1))+rng.normal(.0002, .0015)*swing*x**3; bend = rng.normal(0, .0022)*swing*np.sin(np.pi*(x*rng.uniform(1., 1.8)+rng.uniform(0, 1)))*np.clip(x*2.5, 0, 1)
        c = q+n0*rise[:, None]+side*bend[:, None]; hs, on, sn = k.skin(c); c = np.where((hs < .0022)[:, None], on+sn*.0022, c)
        for _ in range(2): c[1:-1] = .5*c[1:-1]+.25*(c[2:]+c[:-2])
        tilt = rng.normal(0, .28); roll = rng.normal(0, .22)*np.interp(x, [0, .4, 1], [.2, 1, 1]); nt = unit(n+side*tilt); s2 = side*np.cos(roll)[:, None]+n0*np.sin(roll)[:, None]; w = wide[i]*.5*np.interp(x, [0, .15, .7, 1], [.7, 1, .95, .5])[:, None]
        if k.ears.query(c)[0].min() < .004: continue
        e = np.array([x0+1, x0+W-1])/SIDE; v = 1-(y0+1+x*(L-2))/SIDE; m = steps+1; shade = .50+.50*np.clip(l+x*.5, 0, 1)
        cards.append(dict(V=np.vstack([c-s2*w, c+s2*w]), N=np.vstack([unit(nt-s2*.38), unit(nt+s2*.38)]), D=np.vstack([flat(fw, nt)]*2), uv=np.vstack([np.c_[np.full(m, e[0]), v], np.c_[np.full(m, e[1]), v]]), C=np.tile(shade, 2), tone=np.ones(2*m), weight=float(size[i]*(.6+l)*rng.uniform(.7, 1.3)), rows=m))
    for t in range(SPARE): C = strips[rng.choice(seen)][64:320]; y0 = SIDE-256; atlas[y0:, t*128:t*128+128, :3] = cv2.resize(C.astype(np.float32), (128, 256))*.5+mean*.5; atlas[y0:, t*128:t*128+128, 3] = threads(rng, 128, 256, 5 if t < 16 else 12, (.35, .95), 2.6 if t < 16 else 1.7, heads=4, root=.3)[0]*255

    def single(c, n, wide, tile, lift, weight, shade, pale=1., part=None):
        """One card with a few single hairs along a line."""
        if k.ears.query(c)[0].min() < .005: return
        m = len(c); x = np.linspace(0, 1, m); fw = unit(np.gradient(c, axis=0)); n = flat(n, fw); s = np.cross(n, fw); c = c+n*np.reshape(lift, (-1, 1)); t = int(tile) % SPARE; e = np.array([t*128+1, t*128+127])/SIDE; v = 1-(SIDE-256+1+x*254)/SIDE
        cards.append(dict(V=np.vstack([c-s*wide/2, c+s*wide/2]), N=np.vstack([unit(n-s*.3), unit(n+s*.3)]), D=np.vstack([fw]*2), uv=np.vstack([np.c_[np.full(m, e[0]), v], np.c_[np.full(m, e[1]), v]]), C=np.full(2*m, float(np.mean(shade))), tone=np.full(2*m, pale), weight=weight, rows=m))

    pick = pool[k.spread(H[pool], loose, .3+high_(H[pool]))]; x = np.linspace(0, 1, 6)          # loose hairs: they leave the outline and come back, or do not
    for q, l in zip(k.track(H[pick], rng.uniform(.03, .065, len(pick))*long, 5, rng.normal(0, .35, (len(pick), 3)), .0035), rng.uniform(.3, 1., len(pick))):
        if k.tree.query(q)[0].max() < .012: single(q, unit(near(q, Hs)), .006*rng.uniform(.7, 1.3), rng.integers(16), -.005*(1-x)**3+.0075*l*np.sin(np.pi*x*rng.uniform(.6, .98))*(1+.9*high_(q[:1])[0]), .010*rng.uniform(.5, 1.5), 1.)
    atlas[..., :3] *= np.array(k.tone, np.float32); a = atlas[..., 3]; lin = lambda c: (c/255.)**2.2@np.array([.2126, .7152, .0722]); return cards, single, atlas, float((lin(atlas[..., :3])*a).sum()/a.sum())
