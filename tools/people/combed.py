"""Hair that is combed: locks along paths somebody drew with a comb, instead of paths read off a picture. groom.py's `grow` calls these.

parted   Sleek hair that falls from a parting: every lock leaves the parting at right angles, goes over the head the shortest way to its place at
         the height of the ears and hangs straight down to one clean cut. `parted` 1 under "groom" in NAME.json, with `hangs`.
tucked   Hair behind the ears: locks are moved forward or back until they lie where the pictures from both sides show hair. `tucked` 1, or [right, left].

Under "groom": `hanging` how many locks, `layered` which share ends higher up, `layers` by up to how many metres, `shoulders` 1 for hair longer than the neck and `fore` which share of it falls before the right and the left shoulder, `cut` how uneven the cut is and `lower` how far below groom.cut_line it lies, in metres, `turned` how many metres
the ends turn in, `thick` how thick the curtain is, `rows` of points along a lock.
"""
import numpy as np
import cv2
from scipy import ndimage as nd

unit = lambda a: a/(np.linalg.norm(a, axis=-1, keepdims=True)+1e-9)
ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))


def slerp(a, b, t):
    """The shortest way over a ball from a to b, at shares t of it: (len(t), 3)."""
    c = np.arccos(np.clip(a@b, -1, 1)); t = np.asarray(t)[:, None]
    return np.repeat(a[None], len(t), 0) if c < 1e-5 else (np.sin((1-t)*c)*a+np.sin(t*c)*b)/np.sin(c)


class Round:
    """The outside of the hair by turn about an upright axis (2 degrees) and height (5 mm), for hair that has left the head."""
    def __init__(o, points, axis, low, high, nt=180):
        o.axis, o.nt, o.hs = axis, nt, np.arange(low-.03, high+.05, .005); r = np.zeros((len(o.hs), nt)); d = points-axis
        i, j = np.clip(((points[:, 1]-o.hs[0])/.005).round().astype(int), 0, len(o.hs)-1), ((np.arctan2(d[:, 0], d[:, 2])+np.pi)/(2*np.pi)*nt).astype(int) % nt; np.maximum.at(r, (i, j), np.hypot(d[:, 0], d[:, 2]))
        near = nd.distance_transform_edt(np.hstack([r == 0]*3), return_distances=False, return_indices=True); o.r = nd.gaussian_filter(nd.median_filter(np.hstack([r]*3)[tuple(near)], (9, 5), mode='nearest'), (3, 2))[:, nt:2*nt]

    def at(o, turn, y):
        return nd.map_coordinates(np.hstack([o.r, o.r[:, :1]]), [np.clip((y-o.hs[0])/.005, 0, len(o.hs)-1), ((turn+np.pi)/(2*np.pi)*o.nt) % o.nt], order=1, mode='nearest')

    def point(o, turn, y, less=0.):
        r = o.at(turn, y)-less; return np.stack([o.axis[0]+np.sin(turn)*r, y, o.axis[2]+np.cos(turn)*r], -1)


def outside(P, X, F, rooms, below):
    """Points of locks (n, rows, 3) kept out of a body: each lock its own `rooms` metres off the skin, wherever it hangs `below` that height."""
    import igl
    n, rows = P.shape[:2]; q = P.reshape(-1, 3); N = unit(np.cross(X[F[:, 1]]-X[F[:, 0]], X[F[:, 2]]-X[F[:, 0]])); d, f, c = igl.point_mesh_squared_distance(q, X, F)[:3]; h = np.sign(((q-c)*N[f]).sum(1))*np.sqrt(d); room = np.repeat(rooms, rows)
    return np.where(((h < room) & (q[:, 1] < below))[:, None], c+N[f]*room[:, None], q).reshape(P.shape)


def evenly(q, rows):
    """A line with `rows` points at equal distances, and how far along each is."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; x = np.linspace(0, s[-1], rows); return np.stack([np.interp(x, s, q[:, j]) for j in range(3)], 1), x


def parted(k, rng, how, line, low, X, F, eyes, trunk=None):
    """k: groom.Head. line: the parting from front to crown, metres. low: height of the cut. `trunk`: which points are neck and trunk. With them hair longer than the neck goes before the shoulders or behind them, and lies on chest and back. Returns locks as groom.curtain does."""
    axis = k.mid; hair = (k.mid+k.D*k.hair[..., None]).reshape(-1, 3); far = Round(hair, axis, low, k.P[..., 1].max()); n, rows = how.get('hanging', 420), how.get('rows', 26); ear = eyes-.02; back = .0
    along = unit(np.vstack([line[0]*(1-t)+line[-1]*t for t in np.linspace(0, 1, 60)])-k.mid); on = np.array([k.at(k.M, u[None])[0] > .5 for u in along]); along = along[max(np.argmax(on)-1, 0):] if on.any() else along          # from where hair begins
    # places round the head at the height of the ears, from beside the face to the middle of the back, as many for each centimetre
    front = how.get('beside', .95); t = np.linspace(front, np.pi, 200); w = far.at(t, np.full(200, ear)); w = w*(1+how.get('before', .8)*np.exp(-((t-front)/.35)**2)); c = np.r_[0, np.cumsum(w)]; turn = np.interp((np.arange(n)+rng.random(n))/n*c[-1], c, np.r_[t, np.pi]); side = np.where(np.arange(n) % 2, 1., -1.); layer = rng.random(n); first = np.where(rng.random(n) < .45, rng.uniform(0, .04, n), rng.uniform(.04, .75, n)); layer = np.where(first < .05, .55+.45*layer, layer*.85)
    end = low-how.get('lower', .0)+rng.normal(0, how.get('cut', .004), n)+np.where(rng.random(n) < how.get('layered', .1), rng.uniform(.01, how.get('layers', .07), n), 0)+(1-layer)*.004; lines = []
    skin = None
    if trunk is not None: tri = np.isin(np.arange(len(X)), np.flatnonzero(trunk))[F].all(1); q_ = X[F[tri]]; w3 = np.array([[a_, b_, 4-a_-b_] for a_ in range(5) for b_ in range(5-a_)])/4.; skin = Round((w3[None, :, :, None]*q_[:, None]).sum(2).reshape(-1, 3), axis, X[trunk, 1].min(), X[trunk, 1].max()); at_ = trunk & (np.abs(np.abs(X[:, 0])-.10) < .015); top_ = X[at_, 1].max()
    for i in range(n):
        s = ease((turn[i]-front)/(2.75-front)); a = along[int(round(s*(len(along)-1)))]; a = unit(a+np.array([side[i]*.012, 0, 0])); th = side[i]*turn[i]; b = unit(far.point(np.array([th]), np.array([ear]))[0]-k.mid)
        x = np.linspace(first[i], 1, 26); u = unit(slerp(a, b, x)); r0, r1 = k.at(k.skull, u), k.at(k.hair, u); m = x*np.arccos(np.clip(a@b, -1, 1))*.11; f = (1-(1-layer[i])*np.minimum(1, how.get('thick', .035)/np.maximum(r1-r0, 1e-3)))*(1-np.exp(-(m-m[0])/how.get('rise', .014)-.05)); head = k.mid+u*(r0+.001+np.maximum(r1-r0-.002, 0)*f)[:, None]
        y = np.arange(ear-.006, end[i], -.006); y = np.r_[y, end[i]]; ths = np.full(len(y), th)
        if skin is not None:          # nobody's hair lies across the top of a shoulder: it goes before it or behind it on the way down
            t0 = turn[i]; fore = how.get('fore', (.5, .5))[int(side[i] > 0)]; ahead = t0 < (.7+.9*fore+.45*rng.random() if fore > 0 else 0); to = min(t0, .50+.55*rng.random()) if ahead else max(t0, 2.25+.5*rng.random()); ths = side[i]*(t0+(to-t0)*ease((top_+.14-y)/.14))
        hang = far.point(ths, y, (1-layer[i])*how.get('thick', .035)+how.get('turned', 0.)*ease((end[i]+.055-y)/.055)*(.6+.4*layer[i])*(.2+.8*ease((turn[i]-1.)/.7)))
        if skin is not None: r_ = skin.at(ths, y)+.007+.014*layer[i]; have = np.hypot(hang[:, 0]-axis[0], hang[:, 2]-axis[2]); have = np.where((np.abs(ths) < .95) & (y > top_-.03), np.minimum(have, .070+.02*layer[i]), have); most = np.where(y < top_+.02, np.maximum(have, r_), have); hang = np.stack([axis[0]+np.sin(ths)*most, y, axis[2]+np.cos(ths)*most], 1)
        q = np.vstack([head[:-1], hang])
        low_ = q[:, 1] < eyes-.09; q[:, 0] = np.where(low_, side[i]*np.maximum(side[i]*q[:, 0], how.get('apart', .03)), q[:, 0])          # two halves that do not meet under the chin
        for _ in range(10): q[1:-1] = .5*q[1:-1]+.25*(q[2:]+q[:-2])
        lines.append(evenly(q, rows))
    P = outside(np.stack([q for q, _ in lines]), X, F, .004+.010*layer, eyes-.03); print('parted: %d locks to a cut at %.2f m' % (n, low))
    return [dict(p=P[i], u=unit(P[i]-k.mid), s=lines[i][1], layer=layer[i], up=.5, kind=5) for i in range(n)]


def above(frame, low, mid):
    """groom.framed for hair that is longer than the neck: over the shoulders the picture shows a lock from the front or not at all, so `frame` counts above `low` only, and never puts a lock on the other side."""
    def f(p): q = frame(p); return p+(q-p)*(ease((p[:, 1]-low)/.05)*((q[:, 0]-mid[0])*(p[:, 0]-mid[0]) > 0))[:, None]
    return f


def behind(ok, ahead):
    """For each pixel, how many pixels against the way `ahead` (1 or -1) along its row the next one is that will do: 0 where it does itself, or where none in the row does."""
    m = ok if ahead > 0 else ok[:, ::-1]; x = np.arange(m.shape[1])[None]; last = np.maximum.accumulate(np.where(m, x, -1), 1); d = np.where(last >= 0, x-last, 0); return (d if ahead > 0 else d[:, ::-1]).astype(np.float32)


def tucked(sides, mid, eyes, then=None, body=None, most=.085, inner=.045):
    """A function that moves the points of a lock back along the head until they lie on hair in the picture from their own side, and with it all of the lock, evenly. `sides`: for
    +1 (left) and -1 (right) a function from points to pixels, what `behind` says of that picture, and how many metres one pixel is. `body`: points and triangles that no lock goes through."""
    def f(p):
        s = 1 if p[len(p)//2, 0] > mid[0] else -1
        if s in sides:
            see, back, metre = sides[s]; q = see(p); h, w = back.shape; x, y = q[:, 0].round().astype(int), q[:, 1].round().astype(int); on = (x > 2) & (x < w-3) & (y > 2) & (y < h-3) & (np.abs(p[:, 0]-mid[0]) > inner) & (p[:, 1] < eyes+.06)
            d = np.where(on, back[y.clip(0, h-1), x.clip(0, w-1)], 0)*metre; d = np.clip(np.where(d > .0005, d+.003, 0), 0, most); d = nd.gaussian_filter1d(nd.maximum_filter1d(d, 5, mode='nearest'), 1.6, mode='nearest'); p = p.copy(); p[:, 2] -= d*ease((eyes+.045-p[:, 1])/.03)          # over the brow the picture from the front decides
        p = then(p) if then is not None else p
        return outside(p[None], *body, np.array([.004]), eyes-.03)[0] if body is not None else p
    return f


def from_the_sides(NAME, which=1):
    """What `tucked` needs, out of the right side in face.png and the left side of the other sheets. `which`: 1 for both, or [right, left], for hair that is worn differently in the other sheets."""
    import hairmask; from scan import ROOT; from picture import view_of; from groom import seen
    V = np.load(ROOT+NAME+'/views.npz'); top, far = V['top'], float(V['far']); out = {}
    for s, n in ((-1, 'right'), (1, 'left')):
        img, at = view_of(NAME, n)
        if img is None or 'r_'+n not in V or not (which if np.ndim(which) == 0 else which[s > 0]): continue
        cam = dict(r=V['r_'+n], t=V['t_'+n]-(at if n == 'right' else 0), s=float(V['s_'+n])); h = hairmask.hair(img[..., ::-1].astype(np.float32)) > .5; ahead = np.sign(seen(np.array([[0, top[1], top[2]+.01]]), cam, top, far)-seen(np.array([[0, top[1], top[2]]]), cam, top, far))[0, 0]
        out[s] = (lambda p, c=cam: seen(p, c, top, far), behind(h, ahead), 1/cam['s'])
    return out


def find_tie(img, hairy, metre):
    """The band round a tail in a picture of the right side: the largest patch in the hair that is dark and without colour or strands. Its lower back and its upper front end, [x, y, x, y], or nothing. RGB, 0 to 255; `hairy`: where hair is.
    For bands darker than the hair. Hair as black as its band hides it."""
    soft = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 2); near = cv2.dilate(hairy.astype(np.uint8), np.ones((9, 9))) > 0; dark = (soft.mean(2) < min(48, .55*np.median(img[hairy].mean(1)))) & (np.ptp(soft, axis=2) < 16) & near
    n, _, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5)))); st = st[1:]; st = st[st[:, 4] > (.012*metre)**2] if n > 1 else st
    if not len(st): return None
    x, y, w, h, _ = st[st[:, 4].argmax()]; return [int(x), int(y+h), int(x+w), int(y)]


class Tail:
    """Hair combed back to a tie and hanging from there, out of the right side of face.png. `tie`: the two ends of the band in that picture, [x, y, x, y] in pixels, lower and upper, or None to look for it.
    Everything lies in the middle plane: a pixel is a height and a depth there. `wide`: how wide the tail is for each metre it is deep."""
    def __init__(o, NAME, tie, mid, wide=1.1):
        import hairmask; from scan import ROOT; from picture import panels
        a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); V = np.load(ROOT+NAME+'/views.npz'); o.mid, o.wide = mid, wide; o.r, o.t, o.s, o.top, o.far = V['r_right'], V['t_right'], float(V['s_right']), V['top'], float(V['far']); o.img = a[..., ::-1].astype(np.float32); o.x0 = cut[2]
        h = np.zeros(a.shape[:2], bool); h[:, cut[2]:cut[3]] = hairmask.hair(o.img[:, cut[2]:cut[3]]) > .5; 
        if tie is None: tie = find_tie(o.img[:, cut[2]:cut[3]], h[:, cut[2]:cut[3]], o.s); assert tie, 'no band found: give `tie` under "picture"'; tie = [tie[0]+cut[2], tie[1], tie[2]+cut[2], tie[3]]; print('the band found at', tie)
        p = np.array(tie, float).reshape(2, 2); q = o.back(p); o.at, o.half = q.mean(0), np.linalg.norm(q[0]-q[1])/2; d = (q[1]-q[0])/np.linalg.norm(q[1]-q[0]); out = np.array([0, d[2], -d[1]]); o.up, o.out = d, out*np.sign(-out[2] if abs(out[2]) > .2 else out[1])          # the way hair leaves the band: back and up
        lum = o.img@np.array([.3, .59, .11], np.float32)
        # the tail: hair behind the band and, below it, behind the head. Row by row from where to where, as heights and depths
        rows = []; skull = V['skull']; el, az = V['el'], V['az']; j = np.abs(np.abs(az)-np.pi).argmin(); behind_ = mid+np.stack([0*el, np.sin(el), -np.cos(el)], 1)*skull[:, j][:, None]; edge = o.pixel(behind_)
        for y in range(3, a.shape[0]-3):
            w = np.flatnonzero(h[y]); w = w[w > cut[2]+2]
            if not len(w): continue
            run = w[0]+np.argmax(np.diff(np.r_[w, w[-1]+99]) > 6)          # the first stretch of hair from the back
            stop = np.interp(y, *(lambda e: (e[:, 1], e[:, 0]))(edge[np.argsort(edge[:, 1])]))+.004*o.s if y > p[0, 1] else np.interp(y, [p[1, 1], p[0, 1]], [p[1, 0], p[0, 0]]) if y > p[1, 1]-.012*o.s else p[1, 0]+.012*o.s
            i = np.flatnonzero(h[y, w[0]:int(max(stop, w[0]+3))]); z = o.back(np.array([[w[0], y], [w[0]+(i[-1] if len(i) else 2), y]], float)); rows.append((z[0, 1], z[0, 2], z[1, 2]))
        r = np.array(rows)[::-1]; o.y, o.z0, o.z1 = r[:, 0], nd.gaussian_filter1d(nd.median_filter(r[:, 1], 21), 6), nd.gaussian_filter1d(nd.median_filter(r[:, 2], 21), 6); o.z1 = np.maximum(o.z1, o.z0+.004); o.low, o.high = o.y[0], o.y[-1]; print('tail: from the band at %.2f m up to %.2f and down to %.2f, up to %.0f mm deep' % (o.at[1], o.high, o.low, 1000*(o.z1-o.z0)[o.y < o.at[1]].max()))

    def pixel(o, p):
        q = (p-o.top)@o.r.T; k = o.far/(o.far-q[..., 2]); return np.stack([o.t[0]+q[..., 0]*k*o.s, o.t[1]-q[..., 1]*k*o.s], -1)

    def back(o, px):
        """Pixels as points of the middle plane, where x is 0."""
        eye = o.top+np.array([0, 0, o.far])@o.r; d = np.c_[(px[:, 0]-o.t[0])/o.s, (o.t[1]-px[:, 1])/o.s, np.full(len(px), -o.far)]@o.r; return eye+d*(-eye[0]/d[:, 0])[:, None]

    def middle(o, y):
        """Middle and half the depth of the tail at a height."""
        a, b = np.interp(y, o.y, o.z0), np.interp(y, o.y, o.z1); return (a+b)/2, (b-a)/2

    def colour(o, p):
        """What the picture shows where a point is, seen from the side. A little inside the tail, so that no wall shines through."""
        z, d = o.middle(p[..., 1]); q = p*[0, 1, 1]; q[..., 2] = np.clip(q[..., 2], z-d*.82, z+d*.9); m = o.pixel(q).astype(np.float32); return cv2.remap(o.img, m[..., 0], m[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


class Braid:
    """Hair combed back to the nape and plaited from there, over one shoulder and down before it. `how`: `side` 1 for her or his left, `x` how far from the middle it hangs in front, `wide`, `end`, a height.
    Where a tail has a band this has the place at which the plait begins."""
    def __init__(o, how, k, X, F, eyes):
        o.how = {'side': 1, 'x': .10, 'wide': .040, 'end': eyes-.36, **how}; s, w = o.how['side'], o.how['wide']; back = lambda y: float(X[(np.abs(X[:, 1]-y) < .008) & (np.abs(X[:, 0]) < .02)][:, 2].min())
        o.at = np.array([s*.012, eyes-.050, back(eyes-.050)-w*.35]); o.half = w*.42; o.out = unit(np.array([s*.35, -.8, -.25])); o.up = unit(np.cross(o.out, [1., 0, 0])); o.up = o.up*np.sign(o.up[1]) if abs(o.up[1]) > .1 else o.up
        top = lambda x: float(X[(np.abs(X[:, 0]-x) < .012) & (X[:, 1] < eyes-.13)][:, 1].max()); x1 = s*.092; way = [o.at, [s*.045, eyes-.105, back(eyes-.105)-w*.30], [s*.075, max(top(s*.075), eyes-.17)+w*.55, back(eyes-.12)+.035], [x1, top(x1)+w*.45, back(eyes-.12)+.085]]
        y = top(x1)-.035
        while y > o.how['end']: x = s*np.interp(y, [o.how['end'], top(x1)], [abs(o.how['x']), .098]); near = (np.abs(X[:, 1]-y) < .010) & (np.abs(X[:, 0]-x) < .015); way.append([x, y, float(X[near][:, 2].max())+w*.42 if near.any() else way[-1][2]]); y -= .03
        way.append([way[-1][0], o.how['end'], way[-1][2]]); q = np.array(way, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; keep = np.r_[True, np.diff(t) > 1e-4]; from scipy.interpolate import PchipInterpolator; u = np.linspace(0, t[keep][-1], 260); p = np.stack([PchipInterpolator(t[keep], q[keep][:, j])(u) for j in range(3)], 1)
        for _ in range(60): p[1:-1] = .5*p[1:-1]+.25*(p[2:]+p[:-2])
        for _ in range(8): p[8:-8] = outside(p[None, 8:-8], X, F, np.array([w*.36]), eyes)[0]; p[1:-1] = .5*p[1:-1]+.25*(p[2:]+p[:-2])
        o.path, o.s = evenly(p, 260); o.X, o.F = X, F; print('plait: %.0f cm long from the nape, over the %s shoulder, down to %.2f m' % (100*o.s[-1], 'left' if s > 0 else 'right', o.path[-1, 1]))

    def locks(o, rng, k, rows):
        """Three bundles that go round one another, each a tube of flat locks, then the tie and what sticks out under it."""
        import igl
        w, made = o.how['wide'], []; fw = unit(np.gradient(o.path, axis=0)); d, f, c = igl.point_mesh_squared_distance(o.path, o.X, o.F)[:3]; n = unit(o.path-c); n = unit(nd.gaussian_filter1d(n-fw*(n*fw).sum(1, keepdims=True), 12, axis=0)); r = np.cross(fw, n); long = o.s[-1]; tuft = .045; thin = np.interp(o.s/long, [0, .06, .75, 1.], [.80, 1., .92, .62]); turn = 2*np.pi*o.s/(w*2.1); stop = int(np.searchsorted(o.s, long-tuft)); around = 15
        for b in range(3):
            a = turn+2*np.pi*b/3; mid = o.path+r*(w*.27*np.sin(a)*thin)[:, None]+n*(w*.17*np.sin(2*a)*thin)[:, None]; along = unit(np.gradient(mid, axis=0)); e1 = unit(n-along*(n*along).sum(1, keepdims=True)); e2 = np.cross(along, e1); fat = w*.265*thin
            for i in range(around*2):
                deep = 1. if i < around else .8; ph = 2*np.pi*(i+.5*(i >= around))/around+rng.normal(0, .08)+.9*o.s/w*.25; out = e1*np.cos(ph)[:, None]+e2*np.sin(ph)[:, None]; at = np.linspace(rng.integers(0, 6), stop-1, rows*4).round().astype(int); q = (mid+out*(fat*deep*rng.uniform(.93, 1.04))[:, None])[at]
                made.append(dict(p=q, u=unit(q-k.mid), s=o.s[at]-o.s[at[0]], layer=deep, up=0., kind=5, calm=0., even=1.18, n=out[at], look=np.tile(unit(np.array([o.how['side']*.75, .35, -.45+rng.normal(0, .25)])), (len(at), 1)), root=0., ends=(1., 1.03), taper=.03, slim=.62*w/.045, shade=.45+.55*max(float((out[at]*n[at]).sum(1).mean()), 0)+.15*(deep == 1.), trail=np.zeros(len(at))))
        for i in range(46):          # under the tie it opens
            g = rng.normal(0, 1, 2); t = np.linspace(0, 1, 14)[:, None]; q = o.path[stop]+(o.path[-1]-o.path[stop])*t*rng.uniform(.6, 1.1)+(r[stop]*g[0]+n[stop]*abs(g[1]))*w*(.10+.16*np.sin(np.pi*np.minimum(t, .7))); made.append(dict(p=q, u=unit(q-k.mid), s=np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))], layer=1., up=0., kind=5, calm=0., n=np.tile(unit(n[stop]*.8+r[stop]*g[0]*.4), (14, 1)), look=np.tile(unit(np.array([o.how['side']*.75, .35, -.45])), (14, 1)), slim=.42, trail=np.zeros(14)))
        for h in (-.003, .002): t = np.linspace(0, 2*np.pi, rows); ring = o.path[stop]+fw[stop]*h+(r[stop]*np.cos(t)[:, None]+n[stop]*np.sin(t)[:, None])*w*.24; made.append(dict(p=ring, u=unit(ring-k.mid), s=t*w*.24, layer=1., up=0., kind=5, calm=0., n=unit(ring-o.path[stop]-fw[stop]*h), side=np.repeat(fw[stop][None], rows, 0), solid=(24, 23, 25), broad=.0034, trail=np.zeros(rows)))
        return made


def to_the_tie(k, tail):
    """For each direction of the head the way along the skull to the band."""
    from groom import flat
    return flat(unit(tail.at-k.mid)-k.D, k.D).astype(np.float32)


def without_strands(k, least=.022):
    """Where hair grows, without what is narrower than that many metres: a loose strand before the cheek is seen as hair, and no hair grows there."""
    px = least/(.09*(k.E[1]-k.E[0])); n = k.shape[1]//4; g = (np.hstack([k.M[:, -n:], k.M, k.M[:, :n]]) > .5).astype(np.uint8); e, a = np.mgrid[-1:1:complex(0, int(px)|1), -1:1:complex(0, int(px)|1)]
    return (cv2.GaussianBlur(cv2.morphologyEx(g, cv2.MORPH_OPEN, (np.hypot(e, a) <= 1).astype(np.uint8)).astype(np.float32), (0, 0), px*.12)[:, n:-n]*np.maximum(k.M, .5)*2).clip(0, 1)


def beside_eyes(P, balls, near=.030):
    """1 where hair may have its root, 0 beside the outer corner of an eye: what is seen there hangs over it, and grows further back."""
    return np.min([np.clip((np.linalg.norm(P-(b+[np.sign(b[0])*.020, 0, .004]), axis=-1)-near)/.004, 0, 1) for b in balls], 0).astype(np.float32)


def at_the_nape(P, eyes, mid):
    """1 where hair may have its root as far as the neck goes: below the ears it grows at the back alone. What is seen beside the throat of somebody with their hair tied are strands that slipped out."""
    round_ = np.abs(np.arctan2(P[..., 0]-mid[0], P[..., 2]-mid[2])); return np.maximum(ease((P[..., 1]-eyes+.058)/.012), ease((round_-2.15)/.25)).astype(np.float32)


def over_skin(grown, share=.27):
    """Whether a lock combed over the head runs over places where nothing grows for more than its first bit. `grown`: 0 to 1 along it, from the root on."""
    g = np.asarray(grown)[2:]; return bool((g < .4).mean() > share)


def over_the_throat(p, eyes, middle):
    """Whether a lock goes from one side to the other in front, below the chin."""
    on = (p[:, 1] < eyes-.075) & (p[:, 2] > middle+.005); x = p[on, 0]; return bool(on.any() and (np.abs(x).min() < .012 or x.min()*x.max() < 0))


def tailed(k, rng, how, tail, X, F, eyes):
    """Every lock of a tail of hair: combed from all round the hairline and from between over the head to the band; from the band out, over and down; a few that slipped out before the ears and in the nape; and the band."""
    rows = how.get('rows', 26); made = []; goal = unit(tail.at-k.mid); reach = np.linalg.norm(tail.at-k.mid)
    # 1. over the head: from the hairline, and from places between that lie lower
    grown = (k.M > .5).astype(np.uint8); rim = (grown > 0) & (cv2.erode(np.hstack([grown]*3), np.ones((3, 3)))[:, k.shape[1]:2*k.shape[1]] == 0) & (k.D[..., 1] > -.93); n = how.get('combed', 330); area = lambda w: (w*np.cos(k.E)[:, None]).ravel(); pick = lambda w, n: k.D.reshape(-1, 3)[np.searchsorted(np.cumsum(area(w)), (np.arange(n)+rng.random(n))/n*area(w).sum()).clip(0, w.size-1)]
    e = k.D[rim]; turn_ = np.arctan2(*(lambda q: (q@np.cross(goal, [1., 0, 0]), q@np.array([1., 0, 0])))(e)); o_ = np.argsort(turn_); e = e[o_]; s = np.r_[0, np.cumsum(np.minimum(np.linalg.norm(np.diff(e, axis=0), axis=1), .05))]; at = np.interp((np.arange(int(n*.55))+rng.random(int(n*.55)))/int(n*.55)*s[-1], s, np.arange(len(e))).astype(int)
    roots = np.vstack([e[at], pick((k.M > .8).astype(float), n-int(n*.55))]); outer = np.arange(n) < int(n*.55)
    for i in range(n):
        a = roots[i]; far = np.arccos(np.clip(a@goal, -1, 1))
        if far < .25: continue
        layer = rng.uniform(.6, 1.) if outer[i] else rng.uniform(.1, .95); end = goal+rng.normal(0, .10, 3); u = unit(slerp(a, unit(end), np.linspace(0, 1, 30)))
        if over_skin(k.at(k.M, u)): continue          # combed back over a cheek or round a bare neck
        r0, r1 = k.at(k.skull, u), k.at(k.hair, u); m = np.linspace(0, far, 30)*r0; f = layer*(1-np.exp(-m/how.get('rise', .020))); r = r0+.0018+np.maximum(np.minimum(r1-r0, how.get('tight', .02))-.002, .003)*f; near = ease((m-m[-1]+.045)/.045); r = r*(1-near)+near*(reach+rng.normal(-.002, .003)); q, x = evenly(k.mid+u*r[:, None], rows); look = unit(q-k.mid); look = unit(np.c_[np.where(look[:, 0] < 0, -1, 1)*np.maximum(np.abs(look[:, 0]), how.get('top_from', .5)), look[:, 1:]]); made.append(dict(p=q, u=unit(q-k.mid), s=x, layer=layer, up=.3, kind=5, calm=.25, root=.35 if outer[i] else .1, look=look, fine=.022 if outer[i] else 0., trail=np.zeros(rows)))          # nobody took the crown from above: its colours come from beside it
    if isinstance(tail, Braid): made += tail.locks(rng, k, rows); n = 0
    else:
        # 2. the tail: every lock has its place in an oval that goes down with it
        n = how.get('hanging', 300); ax = np.array([1., 0, 0]); tall = tail.at[1]-tail.low; crest = tail.high-tail.at[1]
        for i in range(n):
            phi, rho = rng.uniform(0, 2*np.pi), np.sqrt(rng.uniform(.03, 1.))*.97; rho = max(rho, .9) if i < n*.45 else rho; b, c = np.cos(phi)*rho, np.sin(phi)*rho          # b: 1 at the back, -1 next to the head
            start = tail.at+(ax*c+tail.up*b)*tail.half*.8; long = tall*np.clip(1-abs(rng.normal(0, how.get('layered', .16)))-.05*rho, .35, 1.02); y1 = tail.at[1]-.015-.02*(1-b)/2; y = np.linspace(y1, tail.at[1]-long, 40); z, d = tail.middle(y); thin = (1-.25*ease((tail.at[1]-y)/long*2-1))*(.7+.3*ease((tail.at[1]-y)/.13));          # narrow at the band, fullest a hand below it
            hang = np.stack([tail.wide*d*c*thin, y, z-d*b*.96], 1)
            push = crest*(.9+1.35*(b+1)/2)+.012; t = np.linspace(0, 1, 16)[:, None]; m0 = (tail.out*1.0+np.array([0, .25*(b+.4), 0])+ax*c*.35)*push*2.4; m1 = np.array([0, -1., 0])*(.05+.05*(b+1)/2); arc = (2*t**3-3*t**2+1)*start+(t**3-2*t**2+t)*m0+(-2*t**3+3*t**2)*hang[0]+(t**3-t**2)*m1
            q = np.vstack([arc[:-1], hang]); drift = np.cumsum(rng.normal(0, .0012, (len(q), 2)), 0); drift -= drift[:1]; q[:, 0] += drift[:, 0]; q[:, 2] += drift[:, 1]*.5; q, x = evenly(q, rows); lo = q[:, 1]; z, d = tail.middle(lo); nn = unit(np.stack([q[:, 0]/np.maximum(tail.wide, .5), 0*lo+.05, (q[:, 2]-z)], 1)); nn[x < .03] = unit(nn[x < .03]+tail.up*.8)
            made.append(dict(p=q, u=unit(q-k.mid), s=x, layer=float(.35+.65*rho), up=1., kind=5, calm=1., n=nn, kin=np.tile(unit(np.array([np.sin(phi), .8*rho-.2, np.cos(phi)])), (rows, 1)), paint=tail.colour, shade=float(.55+.45*rho), streaks=.95, trail=np.clip(x/max(tall, .1), 0, 1)**1.3))
    # 3. what slipped out: strands that frame the face from the middle of the hairline, some before the ears, all of them free of the skin by some millimetres
    front = [k.E[max(np.flatnonzero(k.M[:, a_] > .5).min(), 1)] if (k.M[:, a_] > .5).any() else .8 for a_ in np.searchsorted(k.A, [-.35, .35])]; begins = lambda t: (lambda c: k.mid[1]+np.sin(k.E[c.min()])*k.at(k.skull, unit(np.array([[np.sin(t), np.tan(k.E[c.min()]), np.cos(t)]])))[0] if len(c) else top_)(np.flatnonzero(k.M[:, np.searchsorted(k.A, t).clip(0, len(k.A)-1)] > .5)); top_ = k.mid[1]+.07; many = how.get('framing', 6)
    for i in range(many+how.get('wisps', 10)):
        s, own = (1 if i % 2 else -1), rng.normal(0, 1, 4); frames = i < many; top = k.mid[1]+np.sin(front[i % 2])*k.at(k.skull, unit(np.array([[s*.35, np.tan(front[i % 2]), 1.]])))[0]; low_ = eyes-(rng.uniform(.08, .135) if frames else rng.uniform(.06, .17))
        way = np.array([[.22+.05*own[0], begins(s*(.22+.05*own[0]))+.018], [.62+.05*own[0], begins(s*(.62+.05*own[0]))+.002], [.93+.07*own[1], eyes+.030], [1.08+.08*own[1], eyes-.02], [1.02+.10*own[2], (eyes-.02+low_)/2], [1.10+.08*own[3], low_]]) if frames else np.array([[1.10+.07*own[0], eyes+.055], [1.17+.05*own[0], eyes+.02], [1.20+.05*own[1], eyes-.03], [1.16+.07*own[2], (eyes-.03+low_)/2], [1.22+.1*own[3], low_]])
        t = np.linspace(0, len(way)-1, 40); th, y = (nd.gaussian_filter1d(np.interp(t, np.arange(len(way)), way[:, j]), 3.5, mode='nearest') for j in (0, 1)); u = np.stack([np.sin(th), (y-k.mid[1])/.088, np.cos(th)], 1); u = unit(np.c_[s*u[:, 0], u[:, 1:]]); hold = k.at(k.skull, u); stop = max(int(np.argmax(y < eyes-.075)), 1) if (y < eyes-.075).any() else 40; q = k.mid+u*(hold+.0015+.007*np.sin(np.pi*np.clip(t/t[-1]*1.6, 0, 1)))[:, None]
        if stop < 40: q[stop:, [0, 2]] = q[stop-1, [0, 2]]+(q[stop:, [0, 2]]-q[stop-1, [0, 2]])*.25; q[stop:, 1] = y[stop:]
        q[:, 2] += .004*np.sin(t*2.1+own[0])*np.clip(t/t[-1]*2-.6, 0, 1); q, x = evenly(q, rows); q = outside(q[None], X, F, np.array([.003]), eyes+.06)[0]; made.append(dict(p=q, u=unit(q-k.mid), s=x, layer=1., up=1., kind=5 if frames else 2, calm=.7, slim=rng.uniform(.18, .42) if frames else .3, light=how.get('fair', 1.25), look=np.tile(unit(np.array([s*.8, .45, .5])), (rows, 1)), trail=.6*np.clip(x/.25, 0, 1)**1.5))
    # 3b. a fringe that parts in the middle: thin locks out of the hairline, over the forehead and out to the side, to the brows or past the eyes
    for i in range(how.get('curtain', 0)):
        s, r = (1 if i % 2 else -1), rng.random(4); t0 = .02+.50*r[0]; t1 = t0+.26+.40*r[1]*(1-.4*r[0]);          # beside each other from the parting outwards, none across another
        top = begins(s*t0)+.004+.012*r[2]; low_ = eyes+how.get('curtain_to', .012)-.030*max(t1-.62, 0)/.4-.020*r[3]*(t1 > .7); y0 = top-low_
        t = np.linspace(0, 1, 40); th = t0+(t1-t0)*(t**1.35)+.05*np.sin(np.pi*t)*(r[2]-.3); y = top-y0*(.10*t+.90*t**1.25); u = unit(np.stack([s*np.sin(th), (y-k.mid[1])/.088, np.cos(th)], 1)); hold = k.at(k.skull, u); stand = .0035+how.get('curtain_off', .010)*np.sin(np.pi*np.clip(t*1.15, 0, 1))**.8*(.6+.6*r[2]); q = k.mid+u*(hold+stand)[:, None]
        q, x = evenly(q, rows); q = outside(q[None], X, F, np.array([.0025]), top+.02)[0]; made.append(dict(p=q, u=unit(q-k.mid), s=x, layer=1., up=1., kind=5, calm=.7, slim=rng.uniform(*how.get('curtain_slim', (.12, .34))), fine=.25, light=how.get('curtain_light', 1.), look=np.tile(unit(np.array([s*.80, .60, .0])), (rows, 1)), trail=.35*np.clip(x/.10, 0, 1)**1.5))
    # 4. the band: a ring of short straps that nothing shines through
    t = np.linspace(0, 2*np.pi, rows)
    for w in () if isinstance(tail, Braid) else (-.0045, 0., .0045): ring = tail.at+tail.out*(w+.002)+(ax*np.cos(t)[:, None]+tail.up*np.sin(t)[:, None])*(tail.half*(1.03 if w == 0 else .97)); made.append(dict(p=ring, u=unit(ring-k.mid), s=t*tail.half, layer=1., up=0., kind=5, calm=0., n=unit(ring-tail.at-tail.out*(w+.002)), side=np.repeat(tail.out[None], rows, 0), solid=(24, 23, 25), broad=.0034, trail=np.zeros(rows)))
    print('tail: %d locks over the head, %d in the tail, %d loose, and the band' % (sum('n' not in c for c in made)-how.get('wisps', 10)-many, n, how.get('wisps', 10)+many)); return made
