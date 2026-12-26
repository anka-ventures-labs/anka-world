"""Cloth for the sewn garments, drawn on the flat pattern: python fabric.py [NAME ...]

A pattern lies flat and in centimetres, so a weave, a seam, a row of stitches, a
pocket or a button can be drawn at the size it has. The cloth itself is photographed
(fetch_cloth.py). Seams, stitches, buttons and pockets are drawn, at usual sizes from memory:
stand-ins. Nothing carries light. Writes $ATUM_HUMANS/hung/NAME.jpg, NAME_plain.jpg (grey, for
dyes) and NAME_relief.png.
"""
import sys
from scan import *
import cv2
SIZE = 4096; LUMA = np.array([.2126, .7152, .0722], np.float32)
smooth = lambda t: (lambda t: t*t*(3-2*t))(np.clip(t, 0, 1))


class Sheet:
    """One garment's picture: `L` how light, `H` how high in centimetres, `tint` colours laid over the cloth's own."""
    def __init__(s, name):
        d = np.load(ROOT+f'patterns/{name}.npz', allow_pickle=True); s.d, s.first = d, str(d['bodies'][0]); s.names = [str(n) for n in d['names']]; s.px = SIZE/float(d['side']); s.uv, s.flat, s.of = d['uv'], d[f'flat/{s.first}'], d['panel_of']
        s.L = np.ones((SIZE, SIZE), np.float32); s.weave = np.ones((SIZE, SIZE, 3), np.float32); s.H = np.zeros((SIZE, SIZE), np.float32); s.tint = np.zeros((SIZE, SIZE, 4), np.float32); s.rng = np.random.default_rng(11); s.mask = np.zeros((SIZE, SIZE), np.uint8); s.panel = {}
        en = [str(n) for n in d['edge_names']]; s.rows = {n: d['edges'][d['edge'] == i] for i, n in enumerate(en)}; ends = {}
        for n, v in s.rows.items(): ends[frozenset(v.tolist())] = n
        s.with_ = {n: None for n in en}
        for i in np.unique(d['seam']):
            q = d['seams'][d['seam'] == i]; a, b = ends.get(frozenset(q[:, 0].tolist())), ends.get(frozenset(q[:, 1].tolist()))
            if a and b: s.with_[a], s.with_[b] = b, a
        for i, n in enumerate(s.names):
            k = np.where(s.of == i)[0]; T = d['T'][d['panel'] == i]; p = s.pix(s.uv[k]); lo = np.maximum(np.floor(p.min(0)).astype(int)-24, 0); hi = np.minimum(np.ceil(p.max(0)).astype(int)+24, SIZE); m = np.zeros((hi[1]-lo[1], hi[0]-lo[0]), np.uint8)
            for t in T: cv2.fillConvexPoly(m, np.round((s.pix(s.uv[t])-lo)*16).astype(np.int32), 1, cv2.LINE_8, 4)
            y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]].astype(np.float32); o = s.flat[k[0]]-s.uv[k[0]]*float(d['side']); s.panel[n] = dict(m=m > 0, wide=cv2.dilate(m, np.ones((17, 17))) > 0, at=(slice(lo[1], hi[1]), slice(lo[0], hi[0])), lo=lo, x=(x+.5)/s.px+o[0], y=(SIZE-y-.5)/s.px+o[1], k=k); s.mask[s.panel[n]['at']] |= m
    def pix(s, uv): return np.stack([uv[:, 0]*SIZE, (1-uv[:, 1])*SIZE], 1)
    def edges(s, panel, to=None, free=False):
        """Edges of a panel that are sewn to panels whose name holds `to`, or that are sewn to nothing."""
        return [n for n in s.rows if n.split('/')[0] == panel and (s.with_[n] is None or s.with_[n].split('/')[0] != panel) and ((s.with_[n] is None) if free else s.with_[n] is not None and (to is None or to in s.with_[n]))]
    def field(s, panel, edges):
        """For every texel of a panel how far it is from these edges and how far along them, in centimetres."""
        q = s.panel[panel]; m = np.ones(q['m'].shape, np.uint8); along = np.zeros(q['m'].shape, np.float32); total = 0.
        for n in edges:
            p = s.pix(s.uv[s.rows[n]])-q['lo']; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.arange(0, l[-1], .5); u = np.stack([np.interp(t, l, p[:, i]) for i in (0, 1)], 1); c = np.clip(np.round(u).astype(int), 0, np.array(m.shape[::-1])-1); m[c[:, 1], c[:, 0]] = 0; along[c[:, 1], c[:, 0]] = total+t/s.px; total += l[-1]/s.px
        if m.all(): return np.full(m.shape, 99., np.float32), along
        d, lab = cv2.distanceTransformWithLabels(m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); of = np.zeros(lab.max()+1, np.float32); of[lab[m == 0]] = along[m == 0]; a = of[lab]; flat = cv2.GaussianBlur(a, (0, 0), 3.); return d/s.px, np.where(np.abs(flat-a) < .3, flat, a)          # the nearest dot of a line jumps, a rib must not
    def lift(s, panel, h, where=None): q = s.panel[panel]; s.H[q['at']] += np.where(q['wide'] if where is None else q['wide'] & where, h, 0).astype(np.float32)
    def shade(s, panel, k): q = s.panel[panel]; s.L[q['at']] *= np.where(q['wide'], k, 1).astype(np.float32)
    def paint(s, panel, a, color):
        q = s.panel[panel]; a = np.where(q['wide'], a, 0).astype(np.float32)[..., None]; t = s.tint[q['at']]; t[..., :3] = t[..., :3]*(1-a)+np.array(color, np.float32)*a; t[..., 3:] = np.maximum(t[..., 3:], a)
    def seam(s, panel, edges, deep=.035, fold=.018):
        """Where two pieces meet: a narrow groove, and the seam's allowance under the cloth beside it."""
        if edges: d, _ = s.field(panel, edges); s.lift(panel, -deep*np.exp(-(d/.09)**2)+fold*smooth((.95-d)/.18)); s.shade(panel, 1-.22*np.exp(-(d/.075)**2))
    def stitches(s, panel, d, along, at, thread=None, long=.30, thick=.045):
        """A row of stitches at this distance from a line: they pull the cloth down between them."""
        thick = thick*getattr(s, 'thread', 1.) if thread is not None else thick; on = np.exp(-((d-at)/thick)**2); beat = smooth((np.cos(2*np.pi*along/long)+.55)/.5); s.lift(panel, on*(beat*.018-.012)); s.shade(panel, 1-.10*np.exp(-((d-at)/(thick*2.2))**2))
        if thread is not None: s.paint(panel, on*beat*.92, thread)
        else: s.shade(panel, 1+.05*on*beat)
    def box(s, panel, cx, cy, w, h, point=0., round_=.25):
        """A patch: how far each texel is inside its outline (below zero), with a pointed lower edge if wanted."""
        q = s.panel[panel]; x, y = q['x']-cx, q['y']-cy; low = -h/2-point*np.clip(1-np.abs(x)/(w/2), 0, 1); a = np.maximum(np.abs(x)-w/2+round_, np.maximum(y-h/2, low-y)+round_); b = np.stack([np.abs(x)-w/2+round_, np.maximum(y-h/2, low-y)+round_]); return np.where(a > 0, np.hypot(*np.maximum(b, 0)), a)-round_
    def button(s, panel, dist, size=.55, color=(235, 232, 224)):
        """dist: from the middle of the button."""
        rim = smooth((size-dist)/.05); s.lift(panel, rim*.11+.04*np.exp(-((dist-size*.82)/.07)**2)); s.paint(panel, rim, color); s.shade(panel, 1-.35*np.exp(-(np.maximum(dist-size, 0)/.09)**2)*(dist > size))
    def noise(s, step, seed=0): r = np.random.default_rng(seed); n = max(4, int(SIZE/step)); a = cv2.GaussianBlur(r.normal(size=(n, n)).astype(np.float32), (0, 0), 1.); return cv2.resize(a/a.std(), (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)
    def grid(s): y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)/s.px; return x, y
    def save(s, name, color, plain=.62):
        out = ROOT+'hung/'; os.makedirs(out, exist_ok=True); from bake import fill
        m = (s.mask > 0).astype(np.float32); L = fill(s.L, m); a = s.tint[..., 3:]; C = np.clip(L[..., None]*s.weave*np.array(color, np.float32), 0, 255); C = C*(1-a)+s.tint[..., :3]*np.clip(L[..., None], 0, 1.15)*a; G = np.clip(L*(s.weave@LUMA)*255*plain, 0, 255)
        gx, gy = cv2.Sobel(s.H, cv2.CV_32F, 1, 0, scale=1/8)*s.px, cv2.Sobel(s.H, cv2.CV_32F, 0, 1, scale=1/8)*s.px; n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); n[m == 0] = (0, 0, 1)
        Image.fromarray(C.clip(0, 255).round().astype(np.uint8)).save(out+name+'.jpg', quality=95, subsampling=0); Image.fromarray(G.round().astype(np.uint8)).convert('RGB').save(out+name+'_plain.jpg', quality=95, subsampling=0); Image.fromarray(np.dstack([(n[..., :2]*127+128).clip(0, 255).round().astype(np.uint8), np.full((SIZE, SIZE), 255, np.uint8)])).save(out+name+'_relief.png'); print(name, 'drawn at %.0f texels a centimetre' % s.px)


# --- cloths ------------------------------------------------------------------
REAL = {  # picture, threads across it (counted in its spectrum), threads to a centimetre, height of the weave in cm, how much of its light and dark is kept
    'jersey': ('acg_fabric_070', 288, 14., .010, 1.),          # a knit for sports. Wales to a centimetre: estimated
    'nylon': ('acg_fabric_070', 288, 22., .004, .8),           # the same, finer, for a smooth shell: a stand-in
    'poplin': ('st_fabric_104', 259, 30., .008, .5),           # a scanned plain weave. Threads to a centimetre: estimated
    'twill': ('acg_fabric_077', 438, 42., .010, .55),          # a photographed 3/1 twill. 108 ends to an inch is a usual chino: not confirmed
    'denim': ('acg_fabric_069', 463, 23.4, .016, 1.)}          # photographed denim. 55 to 64 ends to an inch for 14 ounces (cottonworks.com, denim basics)


def tiled(a, width, px, shape):
    """A picture that repeats, `width` centimetres wide, over a sheet of px texels to a centimetre. Made smaller by the mean, so fine threads become grey and not a false pattern."""
    n = max(8, int(round(width*px))); small = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA); small = small[..., None] if small.ndim == 2 else small; y, x = np.arange(shape[0]) % n, np.arange(shape[1]) % n; return small[y][:, x]


def real(s, kind):
    """Cloth out of a photograph: its threads, its streaks and the colour of its threads against each other. Slow light and dark is taken out, or one would see where it repeats."""
    name, threads, dense, high, keep = REAL[kind]; at = ROOT+f'cloth/{name}_'; C = np.asarray(Image.open(at+'basecolor.png').convert('RGB')).astype(np.float32)+1; H = np.asarray(Image.open(at+'height.png')).astype(np.float32); H = H[..., 0] if H.ndim == 3 else H; wide = threads/dense; n = C.shape[0]; C = C if kind == 'denim' else np.repeat((C@LUMA)[..., None], 3, 2)          # only denim has threads of two colours
    even = lambda a: a/np.dstack([cv2.resize(cv2.GaussianBlur(np.tile(cv2.resize(q, (256, 256), interpolation=cv2.INTER_AREA), (3, 3)), (0, 0), 256*1.0/wide)[256:512, 256:512], (n, n)) for q in cv2.split(a)])
    s.weave *= np.clip(tiled(even(C), wide, s.px, s.L.shape), .3, 3)**keep; h = (H-H.mean())/max(np.quantile(H, .98)-np.quantile(H, .02), 1e-6); s.H += tiled(h, wide, s.px, s.L.shape)[..., 0]*high


def jersey(s): real(s, 'jersey')
def poplin(s): real(s, 'poplin')
def twill(s): real(s, 'twill')
def nylon(s): real(s, 'nylon')
def denim(s): real(s, 'denim')
def ribbed(s, panel, along, period=.42, deep=.05, where=None):
    w = np.cos(2*np.pi*along/period); on = 1. if where is None else where; s.lift(panel, deep*np.sign(w)*np.abs(w)**.6*on); s.shade(panel, 1+(.10*np.sign(w)*np.abs(w)**.6-.06)*on)


# --- garments ----------------------------------------------------------------
def tops(s):
    for n in s.names:
        if not n.startswith('fall'): s.seam(n, [e for e in s.edges(n) if s.with_[e].split('/')[0].split('_', 1)[-1] != n.split('_', 1)[-1] or 'torso' not in n])
def hem(s, n, edges, high, rows=(0., .22), thread=None):
    d, a = s.field(n, edges); s.lift(n, .03*smooth((high+.1-d)/.12)); [s.stitches(n, d, a, high-r, thread, .32) for r in rows]


def neck_and_hem(s, n):
    """The free edges of a front or back: the neckline and the bottom."""
    free = s.edges(n, free=True); high = lambda e: s.flat[s.rows[e]][:, 1].mean(); mid = (s.panel[n]['y'][s.panel[n]['m']].min()+s.panel[n]['y'][s.panel[n]['m']].max())/2; return [e for e in free if high(e) > mid], [e for e in free if high(e) <= mid]


def crew(s, how):
    jersey(s); tops(s)
    for n in s.names:
        if 'torso' in n:
            neck, low = neck_and_hem(s, n); hem(s, n, low, 2.2); d, a = s.field(n, neck); band = smooth((1.9-d)/.08); ribbed(s, n, a, .24, .02, band); s.lift(n, .05*band-.05*np.exp(-((d-1.95)/.07)**2)); s.shade(n, 1-.25*np.exp(-((d-1.95)/.07)**2)); s.stitches(n, d, a, 2.35, None, .28)
        if 'sleeve' in n: hem(s, n, s.edges(n, free=True), 2.0)


def oxford(s, how):
    poplin(s); tops(s)
    for n in s.names:
        q = s.panel[n]
        if 'ftorso' in n:
            _, low = neck_and_hem(s, n); hem(s, n, low, .7, (0.,)); d, a = s.field(n, s.edges(n, 'ftorso')); right = n.startswith('right'); s.lift(n, .05*smooth((1.65-d)/.06)); s.stitches(n, d, a, 1.35); s.shade(n, 1-.20*np.exp(-((d-1.68)/.05)**2)*(1. if right else .5))
            top = q['y'][q['m']].max(); from_top = top-q['y']; first = 13.
            for k in range(8): s.button(n, np.hypot(d, from_top-first-k*8.6), .55, (238, 236, 230)) if first+k*8.6 < np.ptp(q['y'][q['m']])-6 else None
            if not right:          # a pocket on the heart's side
                mid = q['x'][q['m']].mean(); b = s.box(n, mid+np.sign(mid)*1., top-24., 11.2, 12.6, 1.6); s.lift(n, .045*smooth(-b/.05)); s.shade(n, 1-.22*np.exp(-(b/.06)**2)); s.stitches(n, -b, q['x']+q['y'], .22)
        if 'btorso' in n: _, low = neck_and_hem(s, n); hem(s, n, low, .7, (0.,)); top = q['y'][q['m']].max(); line = np.abs(q['y']-(top-10.5)); s.lift(n, -.03*np.exp(-(line/.08)**2)); s.shade(n, 1-.20*np.exp(-(line/.06)**2)); s.stitches(n, line, q['x'], .20)
        if 'cuff' in n:
            d, a = s.field(n, s.edges(n)+s.edges(n, free=True)); s.lift(n, .05); s.stitches(n, d, a, .55)
            if n.endswith('_b'): s.button(n, np.hypot(q['x']-q['x'][q['m']].min()-2., q['y']-q['y'][q['m']].mean()), .5, (238, 236, 230))
        if n.startswith('fall'): b, x = -q['y'], np.abs(q['x']); m = q['m'].astype(np.uint8); d = cv2.distanceTransform(m, cv2.DIST_L2, 5)/s.px; s.stitches(n, np.where(b > 1.2, d, 9), q['x']+q['y'], .55)


def turned(s, n, colour, stripe=None, thread=None):
    """The strip that is turned up: it shows the inside of the cloth, its fold below and its edge above, and the side seam pressed open with the edges of the bolt."""
    q = s.panel[n]; x, y = q['x'], q['y']; low, high = y[q['m']].min(), y[q['m']].max(); s.lift(n, .05*smooth((high-y)/.1)); s.shade(n, 1-.30*np.exp(-((high-y)/.10)**2)); s.shade(n, 1+.05*np.exp(-((y-low)/.25)**2))
    if colour is not None: s.paint(n, np.ones(x.shape), colour); s.shade(n, .82+.30*np.clip(s.weave[q['at']].mean(2), .4, 1.6)); s.rag = getattr(s, 'rag', [])+[n]
    if stripe is not None:
        wide = np.ptp(x[q['m']]); d = np.abs(x-x[q['m']].min()-wide/2)
        s.paint(n, smooth((.62-d)/.05), (70, 82, 100)); s.shade(n, 1-.35*np.exp(-(d/.06)**2)); [s.paint(n, np.exp(-((d-k)/.07)**2), stripe) for k in (.62,)]; s.lift(n, .05*smooth((.75-d)/.08))


def button_down(s, how):
    """An oxford shirt with a buttoned collar, everything where `finish` in wardrobe.json says, in centimetres: down from the seam of the collar in front or behind, and out from the middle."""
    poplin(s); tops(s); f = how['finish']; pearl = (238, 236, 232); seam_ = lambda n: s.flat[np.concatenate([s.rows[e] for e in s.edges(n, 'collar')])][:, 1].min()
    y, x = s.grid()[::-1]; s.weave *= (1+.012*s.noise(9., 3)+.03*s.noise(2.2, 4))[..., None].clip(.8, 1.2)          # threads of an oxford are uneven
    for n in s.names:
        q = s.panel[n]; m = q['m']
        if 'ftorso' in n:
            _, low = neck_and_hem(s, n); hem(s, n, low, .6, (0.,)); d, a = s.field(n, s.edges(n, 'ftorso')); left = n.startswith('left'); half = f['placket']/2; top = seam_(n); down = top-q['y']; s.lift(n, .055*smooth((half-d)/.06)); s.shade(n, 1-(.30 if left else .16)*np.exp(-((d-half-.03)/.055)**2)); s.stitches(n, d, a, half-.55, None, .26)
            for k in f['buttons']:
                if k < how.get('open', 0) and left: b = np.maximum(np.abs(d-.9)-.6, np.abs(down-k)-.02); s.shade(n, 1-.45*np.exp(-(np.maximum(b, 0)/.05)**2)); continue          # worn open: the button on one side, its hole on the other
                d0 = .8 if k < how.get('open', 0) else 0.; s.button(n, np.hypot(d-d0, down-k), .52, pearl); [s.shade(n, 1-.55*np.exp(-(np.hypot(d-d0-u, down-k-v)/.07)**2)) for u, v in ((.0, .13), (.0, -.13), (.13, 0.))]
            if left and 'pocket' in f:
                cx, t, w, h, point = f['pocket']; sg = np.sign(q['x'][m].mean()); X = np.abs(q['x']); b = s.box(n, sg*cx, top-t-h/2, w, h, point); s.lift(n, .05*smooth(-b/.05)); s.shade(n, 1-.30*np.exp(-(b/.055)**2)); s.stitches(n, np.where(b < .3, -b, 9), q['x']+q['y'], .18, None, .24); line = down-t-2.4-point*.8*np.clip(1-np.abs(X-cx)/(w/2), 0, 1); s.shade(n, np.where(b < 0, 1-.18*np.exp(-(line/.05)**2), 1)); s.stitches(n, np.where(b < -.1, np.abs(line), 9), q['x'], .0, None, .24)
        if 'btorso' in n:
            _, low = neck_and_hem(s, n); hem(s, n, low, .6, (0.,)); top = seam_(n); down = top-q['y']; line = down-f['yoke']; s.lift(n, .03*smooth(-line/.06)); s.shade(n, 1-.30*np.exp(-(line/.055)**2)); s.stitches(n, np.where(line < 0, -line, 9), q['x'], .2, None, .24); d = np.abs(q['x']-q['x'][m][np.abs(q['x'][m]).argmin()]); fade = smooth((f['yoke']+f['pleat'][1]-down)/f['pleat'][1])*(line > 0); half = f['pleat'][0]/2; s.lift(n, .12*smooth((half-d)/.10)*fade); s.shade(n, 1-.34*np.exp(-((d-half-.06)/.12)**2)*fade)
            loop = np.maximum(d-half+.35, np.abs(line-.35)-.42); s.lift(n, .08*smooth(-loop/.06)); s.shade(n, 1-.26*np.exp(-(loop/.05)**2))
        if 'sleeve' in n and s.edges(n, free=True): pass
        if n.startswith('fall'):          # the leaf: a stitched edge, and the button that holds its point down
            d = cv2.distanceTransform(q['m'].astype(np.uint8), cv2.DIST_L2, 5)/s.px; b, u = -q['y'], np.abs(q['x']); s.stitches(n, np.where(b > 1., d, 9), q['x']+q['y'], .5, None, .24); s.lift(n, .03*smooth((.55-d)/.1)); wide = u[m].max(); deep = b[(u > wide-2.4) & m].max(); s.button(n, np.hypot(u-wide+1.35, b-deep+1.25), .42, pearl)
        if n.startswith('turn_'): turned(s, n, None)


def selvedge(s, how):
    s.thread = 1.7; trousers(s, how, (206, 146, 82), True)
    for n in s.names:
        if n.startswith('turn_'): turned(s, n, how['inside'], (178, 118, 78))


def bomber(s, how):
    nylon(s); tops(s)
    for n in s.names:
        q = s.panel[n]
        if 'cuff' in n or n.startswith('wb_') or 'collar' in n: s.H[q['at']] = np.where(q['wide'], 0, s.H[q['at']]); ribbed(s, n, q['x'] if not 'collar' in n else s.field(n, s.edges(n, 'torso'))[1]); s.seam(n, s.edges(n, 'torso')+s.edges(n, 'sleeve'))
        if 'torso' in n or 'sleeve' in n:
            for to in ('wb_', 'cuff', 'collar'):
                e = s.edges(n, to)
                if e: d, a = s.field(n, e); s.stitches(n, d, a, .35)
        if 'ftorso' in n:
            d, a = s.field(n, s.edges(n, 'ftorso')); tooth = smooth((np.cos(2*np.pi*a/.30+(0 if n.startswith('right') else np.pi))+.2)/.3); s.lift(n, .06*smooth((.42-d)/.05)*tooth-.05*np.exp(-((d-.62)/.1)**2)+.05*smooth((d-.75)/.12)*smooth((2.6-d)/.2)); s.paint(n, smooth((.75-d)/.06), (26, 27, 30)); s.paint(n, smooth((.42-d)/.05)*tooth, (150, 150, 152)); s.stitches(n, d, a, 1.35)
            far = np.ptp(q['x'][q['m']]); side = q['x'][q['m']]; out = side.max() if abs(side.max()) > abs(side.min()) else side.min(); sg = -np.sign(out); low = q['y'][q['m']].min(); cx, cy = out+sg*8.2, low+14.; ang = np.radians(24)*sg; u = (q['x']-cx)*np.cos(ang)+(q['y']-cy)*np.sin(ang); v = -(q['x']-cx)*np.sin(ang)+(q['y']-cy)*np.cos(ang); b = np.maximum(np.abs(u)-1.15, np.abs(v)-7.6); s.lift(n, .07*smooth(-b/.12)); s.shade(n, 1-.30*np.exp(-(b/.07)**2)); s.stitches(n, np.abs(b), u+v, .22); s.shade(n, 1-.45*np.exp(-(((u*sg)+.98)/.07)**2)*(np.abs(v) < 7.2))


def trousers(s, how, thread, jeans):
    (denim if jeans else twill)(s)
    for n in s.names:
        if n.startswith('turn_'): continue
        q = s.panel[n]; m = q['m']; e = s.edges(n); s.seam(n, e)
        if n.startswith('wb_'):
            d, a = s.field(n, e+s.edges(n, free=True)); s.lift(n, .06); s.stitches(n, d, a, .28, thread); cx = (q['x'][m].min()+q['x'][m].max())/2; w = np.ptp(q['x'][m]); cy = q['y'][m].mean(); h = np.ptp(q['y'][m])
            if n == 'wb_front': line = np.abs(q['x']-cx-1.9); s.lift(n, .03*smooth((cx+1.9-q['x'])/.06)); s.shade(n, 1-.30*np.exp(-(line/.05)**2)); s.button(n, np.hypot(q['x']-cx, q['y']-cy), .85 if jeans else .75, (150, 128, 96) if jeans else tuple(np.array(how['color'])*.62))
            for f in ((-.31, .31) if n == 'wb_front' else (0., -.36, .36)):
                b = s.box(n, cx+f*w, cy, 1.15, h+3, 0, .1); s.lift(n, .10*smooth(-b/.06)); s.shade(n, 1-.28*np.exp(-(b/.07)**2)); [s.stitches(n, np.abs(q['x']-cx-f*w-k), q['y'], 0., thread) for k in (-.33, .33)]
        if n.startswith('pant'):
            top = q['y'][m].max(); sg = 1. if n.endswith('_r') else -1.; hemline = s.edges(n, free=True); hem(s, n, hemline, 1.4 if jeans else 3.2, (0.,), thread if jeans else None); d, a = s.field(n, hemline); s.shade(n, 1-.10*np.exp(-(d/.10)**2)+(.10*np.exp(-(d/.18)**2) if jeans else 0))
            other = 'pant_'+('b' if '_f_' in n else 'f'); both = s.edges(n, other); mean = lambda c: s.flat[s.rows[c]][:, 1].max(); outer = [c for c in both if mean(c) > top-9]; inner = [c for c in both if c not in outer]; centre = s.edges(n, n[:-1]); do, ao = s.field(n, outer); dc, ac = s.field(n, centre); di, ai = s.field(n, inner)
            if jeans: [s.stitches(n, di, ai, k, thread) for k in (.18, .82)]; s.stitches(n, np.where(top-q['y'] < 19, do, 9), ao, .2, thread)
            [s.stitches(n, np.where(top-q['y'] > (17 if '_f_' in n else 0), dc, 9), ac, k, thread if jeans else None) for k in ((.2, .8) if jeans else (.2,))]
            down = top-q['y']
            if '_f_' in n:
                if n == 'pant_f_l':          # the fly: a curved row beside the opening
                    J = np.where(down < 13.5, np.abs(dc-3.6), np.hypot(dc, np.maximum(down-13.5, 0))-3.6); s.stitches(n, np.abs(np.where((down < 17.4) & (dc < 4.2), J, 9)), down, 0., thread if jeans else None); s.stitches(n, np.abs(np.where((down < 16.8) & (dc < 3.6), J+.55, 9)), down, 0., thread) if jeans else None
                s.shade(n, 1-.30*np.exp(-(dc/.09)**2)*(down < 17))
                if jeans:          # a curved pocket and the little one in it
                    c = np.hypot(do/10.6, down/7.4); ring = (c-1)*7.6; s.lift(n, .05*smooth(ring/.06)*(ring < 1.6)); s.shade(n, 1-.38*np.exp(-(ring/.07)**2)); [s.stitches(n, ring, do-down, k, thread) for k in (.22, .85)]; inside = ring < -.1
                    if n == 'pant_f_r': b = np.maximum(np.abs(do-5.2)-3.1, 4.2-down); s.shade(n, np.where(inside, 1-.22*np.exp(-(b/.06)**2), 1)); s.stitches(n, np.where(inside, np.abs(b), 9), do+down, .2, thread)
                    for u, v in ((10.4, .8), (.9, 7.2)): s.button(n, np.hypot(do-u, down-v), .33, (176, 118, 74))
                else: line = (do-4.3+down*.235)/np.hypot(1, .235); on = (down < 17.8) & (down > .2); s.lift(n, .035*smooth(line/.05)*on*(line < 1.2)); s.shade(n, np.where(on, 1-.36*np.exp(-(line/.065)**2), 1)); s.stitches(n, np.where(on & (line > 0), line, 9), down, .6)
            else:
                cx = do-(do+dc)/2
                if jeans:
                    yoke = down-(4.2+3.4*(1-np.clip(do/np.maximum(do+dc, 1), 0, 1))); s.lift(n, -.03*np.exp(-(yoke/.07)**2)+.02*smooth(-yoke/.08)); s.shade(n, 1-.28*np.exp(-(yoke/.06)**2)); [s.stitches(n, -yoke, do, k, thread) for k in (.18, .80)]
                    x0, y0 = cx, top-17.6; near_ = m & (np.abs(q['y']-y0) < .5); cx = q['x']-q['x'][near_][np.abs(cx[near_]).argmin()]; b = s.pocket(q['y']-y0, cx, 14.6, 14.8, 2.4); s.lift(n, .07*smooth(-b/.06)); s.shade(n, 1-.32*np.exp(-(b/.07)**2)); [s.stitches(n, -b, cx+q['y'], k, thread) for k in (.18, .82)]; s.stitches(n, np.where(b < 0, np.abs(q['y']-(y0+7.4-1.5)), 9), cx, 0., thread)
                else: b = np.maximum(np.abs(cx)-6.6, np.abs(down-8.8)-.62); s.lift(n, .04*smooth(-b/.06)); s.shade(n, 1-.35*np.exp(-(b/.06)**2)); s.shade(n, 1-.55*np.exp(-((down-9.35)/.05)**2)*(np.abs(cx) < 6.5)); s.stitches(n, np.abs(b), cx+down, .18); s.button(n, np.hypot(cx, down-10.4), .5, tuple(np.array(how['color'])*.62))
            if jeans:          # worn a little: lighter where the thigh and the seat rub
                length = np.ptp(q['y'][m]); mid = np.exp(-(((do-di)/np.maximum(do+di, 1))/.55)**2); wear = mid*np.exp(-((down-length*.36)/(length*.20))**2)*(1. if '_f_' in n else .55)+(.45*mid*np.exp(-((down-22)/9)**2) if '_b_' in n else 0); s.shade(n, 1+.34*wear)


Sheet.pocket = staticmethod(lambda y, x, w, h, point: np.maximum(np.abs(x)-w/2, np.maximum(y-h/2, -h/2-point*np.clip(1-np.abs(x)/(w/2), 0, 1)-y)))
MAKE = {'button_down': button_down, 'selvedge': selvedge, 'crew': crew, 'oxford': oxford, 'bomber': bomber, 'jeans': lambda s, h: trousers(s, h, (196, 138, 74), True), 'chinos': lambda s, h: trousers(s, h, None, False)}

if __name__ == '__main__':
    LIST = json.load(open(os.path.join(HERE, 'wardrobe.json')))['garments']
    for name in sys.argv[1:] or LIST: how = LIST[name]; s = Sheet(name); MAKE[how['look']](s, how); s.save(name, how['color'], how.get('plain', .62))
