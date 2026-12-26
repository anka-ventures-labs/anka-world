"""Long hair, lock by lock: what groom.py does with hair that hangs and does not need for short hair.

steady   A push sideways that a picture asks for, made smooth along the lock: a lock of hair bends, it has no corners.
ends     The last centimetres of a lock: they turn in, and neighbours come together in tufts.
strands  The picture of one lock: hairs close together from side to side, nearly to the end, and there in tufts.
thinned  Rows of a ribbon where it bends and few where it runs straight, all locks together within a number of triangles.
landed   A lock that comes down on a shoulder ends there.
spanned  Hair over an ear.
Skin     What a lock lies on: nothing goes through it, and hair before the ear lies on the temple and does not float.

Metres. Needs numpy, opencv and libigl.
"""
import numpy as np, cv2

ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))


def along(p):
    """How far along its way each point of a lock is."""
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def steady(p, d, over):
    """The push `d` of each point of the lock `p`, evened out over that many metres of its length."""
    s = along(p); w = np.gradient(s)*np.exp(-.5*((s[:, None]-s[None])/over)**2); return (w/w.sum(1, keepdims=True))@d


def spanned(p, ear, room):
    """Hair over an ear runs across it as over a low hill, and does not follow its folds. `ear` are points of it, `room` how far off its rim."""
    x, y, z = np.sign(ear[:, 0].mean()), ear[:, 1], ear[:, 2]; far, foot = (ear[:, 0]*x).max(), (ear[:, 0]*x).min(); y0, z0 = (y.max()+y.min())/2, (z.max()+z.min())/2; ry, rz = np.ptp(y)*.80, np.ptp(z)*.95
    low = min(foot-.08, 0); hill = low+(far+room-low)*np.exp(-.7*np.minimum(((p[:, 1]-y0)/ry)**2+((p[:, 2]-z0)/rz)**2, 40)**1.5); return np.c_[np.where(p[:, 0]*x > 0, x*np.maximum(p[:, 0]*x, hill), p[:, 0]), p[:, 1:]]


def landed(p, skin, below, rest):
    """A lock that comes down on a shoulder ends there, `rest` metres on, and does not creep over the chest. Its points spread anew over what is left, and which of the old
    rows they are nearest to. `below` is the height under which that is looked for."""
    s = along(p); on = (skin.under(p)[0] < .0125) & (p[:, 1] < below) & (np.gradient(p[:, 1]) > -.75*np.gradient(s)); i = np.flatnonzero(on)
    if not len(i): return p, np.arange(len(p))
    x = np.linspace(0, min(s[i[0]]+rest, s[-1]), len(p)); return np.stack([np.interp(x, s, p[:, j]) for j in range(3)], 1), np.abs(s[None]-x[:, None]).argmin(1)


def ends(s, side, out, size, over, turn, to):
    """How far the last `over` metres of a lock leave their way: in towards the neck and round to `turn` (-1 to 1) by `size`,
    and `to` metres aside, where the middle of the tuft is. Nothing before that. `out` points away from the head."""
    e = np.clip((s-(s[-1]-over))/over, 0, 1); a = 2.*e; return (size*(1-np.cos(a))*.6*e)[:, None]*-out+(size*turn*np.sin(a)*e)[:, None]*side+(to*ease(e))[:, None]*side


def strands(rng, wide, tall, count, thick, root=.06, last=.30, tufts=3, uneven=.20, streaks=.18):
    """Cover and tone, `tall` by `wide`. `count` hairs `thick` pixels across lie side by side with next to nothing between them. In the `last` part of the
    length they draw together into `tufts` and end one by one. `uneven` is how one hair differs from the next, `streaks` how one part of the lock does."""
    y = np.linspace(0, 1, tall); x = np.arange(wide)[None]+.5; a = np.zeros((tall, wide), np.float32); tone = np.ones((tall, wide), np.float32)
    mid = (np.arange(tufts)+rng.uniform(.25, .75, tufts))/tufts*wide; length = rng.uniform(.93, 1., tufts); sway = np.interp(y, np.linspace(0, 1, 5), rng.normal(0, wide*.02, 5)); sway -= sway[0]
    band = np.exp(np.interp(np.arange(count), np.linspace(0, count-1, 7), rng.normal(0, streaks, 7)))
    for i in rng.permutation(count):
        x0 = (.05+.90*(i+rng.uniform(.0, 1.))/count)*wide; j = np.abs(mid-x0).argmin(); rim = abs(2*x0/wide-1); end = (length[j]-.14*rng.random()**2)*(1-.12*rim**3); pull = ease((y-(1-last))/last)*rng.uniform(.35, .85)
        c = x0+(mid[j]-x0)*pull+sway+np.interp(y, np.linspace(0, 1, 4), rng.normal(0, wide*(.010+.022*rim**2), 4)); w = thick*rng.uniform(.7, 1.3)*(1-.55*rim**2)*np.clip((end-y)/.13, 0, 1)**.6*np.clip((y-rng.random()*root)/.04, 0, 1)
        on = np.clip(w[:, None]/2+.5-np.abs(x-c[:, None]), 0, 1)*np.minimum(1, w/.6)[:, None]; own = band[i]*np.exp(rng.normal(0, uneven)); tone = tone*(1-on)+own*on; a = np.maximum(a, on)
    return a, tone


def thinned(ways, total, seen=None, least=5, bends=14.):
    """Which rows of each ribbon to keep so that all together have `total` triangles: for every way (rows, 3) the numbers of its rows, first and last among them.
    A stretch counts for its length times `bends` (what a metre is worth, in radians) and for how far it turns, and each way for how much it is `seen`."""
    paid = []
    for p in ways:
        d = np.diff(p, axis=0); l = np.linalg.norm(d, axis=1)+1e-12; d = d/l[:, None]; turn = np.arccos(np.clip((d[1:]*d[:-1]).sum(1), -1, 1)); each = np.r_[turn[:1], (turn[1:]+turn[:-1])/2, turn[-1:]] if len(turn) else np.zeros(1); paid.append(np.r_[0, np.cumsum(np.hypot(each, l*bends))])
    worth = np.array([q[-1] for q in paid])*(1 if seen is None else np.asarray(seen)); most = np.array([len(q)-1 for q in paid]); lo, hi = 0., total/max(worth.sum(), 1e-9)*50
    count = lambda k: np.clip(np.floor(worth*k), np.minimum(least, most), most).astype(int)
    for _ in range(60): k = (lo+hi)/2; lo, hi = (k, hi) if 2*count(k).sum() <= total else (lo, k)
    out = []
    for q, n in zip(paid, count(lo)):
        i = np.interp(np.linspace(0, q[-1], n+1), q, np.arange(len(q))).round().astype(int)
        for j in range(1, n+1): i[j] = max(i[j], i[j-1]+1)          # every row once
        i[-1] = len(q)-1
        for j in range(n-1, -1, -1): i[j] = min(i[j], i[j+1]-1)
        out.append(i)
    return out


class Skin:
    """A body that hair lies on."""
    def __init__(k, X, F):
        import igl
        k.X, k.F = np.asarray(X, float), np.asarray(F, np.int64); n = np.cross(k.X[k.F[:, 1]]-k.X[k.F[:, 0]], k.X[k.F[:, 2]]-k.X[k.F[:, 0]]); k.N = n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12); k.tree = igl.AABB(); k.tree.init(k.X, k.F)

    def under(k, p):
        """For each point its height over the skin (less than nothing inside), the place under it and which way is out there."""
        d, f, c = k.tree.squared_distance(k.X, k.F, np.asarray(p, float)); n = k.N[f]; v = p-c; h = np.sign((v*n).sum(1)+1e-12)*np.sqrt(d); near = np.abs(h)[:, None]; way = np.where(near > .002, v/np.where(near > 1e-9, h[:, None], 1), n); return h, c, way/(np.linalg.norm(way, axis=1, keepdims=True)+1e-12)

    def laid(k, p, least, most=None, much=1.):
        """Points no nearer to the skin than `least`, and where `much` is 1 no farther than `most`."""
        h, c, n = k.under(p); to = h if most is None else h-np.maximum(h-most, 0)*much; to = np.maximum(to, least); return p+n*(to-h)[:, None]
