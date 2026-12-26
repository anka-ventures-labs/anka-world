"""Teeth, gums, tongue and the hollow of the mouth. Made, not captured: the body model has only a
pocket of skin 6 mm behind the lips, and no scan with clear terms was found (README.md).

Sizes in mm. Teeth: width, crown height and depth from the tables in Wheeler's Dental Anatomy
(Nelson and Ash). Only the first upper and lower incisor could be checked, in search
results quoting that table; the others are remembered from it, not looked up. Upper incisor below the resting lip: 2.40 (women) and
2.09 (men), PMC7718042, table 2. Lower arch, canine to canine 28.0 and molar to molar 48.1:
doi 10.1186/s12903-021-01461-y. Overbite and overjet of 2.5 are the usual textbook middle.
Colours lie inside the range measured on natural teeth, L* 60 to 95, a* -2 to 10, b* 8 to 25
(JAKO201817968656835); the shade picked inside it is a choice.

The upper set hangs on the head. The lower set, the tongue and the floor of the mouth go with the
chin as one stiff piece, for every expression. Used by library.py, tested in tests/people_tools.py.
"""
import numpy as np, igl
from fit import nearest
from strands import rims

UPPER = ((8.5, 10.5, 7.), (6.5, 9., 6.), (7.5, 10., 8.), (7., 8.5, 9.), (7., 8.5, 9.), (10., 7.5, 11.))
LOWER = ((5., 9., 6.), (5.5, 9.5, 6.5), (7., 11., 7.5), (7., 8.5, 7.5), (7., 8., 8.), (11., 7.5, 10.5))
BITE, JET = 2.5, 2.5
PARTS = ('upper', 'lower', 'gum_upper', 'gum_lower', 'tongue', 'hollow')
TILE = {'front': (0, 0, .5, .5), 'side': (.5, 0, 1, .5), 'gum': (0, .5, .5, 1), 'tongue': (.5, .5, 1, .75), 'hollow': (.5, .75, 1, 1)}          # left, top, right, bottom of the picture


def pocket(X, F, jaw):
    """The faces that close the mouth of the body model: they reach from what stays to what goes with the jaw."""
    m = np.linalg.norm(jaw, axis=1); q = m[F]; c = X[F].mean(1); g = (q.min(1) < .35*m.max()) & (q.max(1) > .6*m.max()); front = X[F[g]][..., 2].max() if g.any() else 0
    return np.where(g & (c[:, 2] > front-.02))[0]


def within(P, X, F, rim=None):
    """How deep points lie under the skin, less than nothing outside it. By winding number: the pocket of the model is turned inside out, so the
    nearest normal lies there. rim: points of an open mouth; what is out in the open between the lips is no fault."""
    f, _, _, c = nearest(P, X, F); d = np.where(igl.winding_number(X, F.astype(np.int64), P) > .5, f, -f)
    return d if rim is None else np.where((d < 0) & (np.linalg.norm(c[:, None]-rim[None], axis=2).min(1) < .007), 1., d)


def around(X, T, share):
    """The edge of those faces in order, from the right corner over the upper lip and back along the lower."""
    e = rims(T); to = {}
    for a, b in e.tolist(): to.setdefault(a, []).append(b); to.setdefault(b, []).append(a)
    assert all(len(v) == 2 for v in to.values()), 'the opening is not one ring'
    s = min(to, key=lambda v: X[v, 0]); out = [s, max(to[s], key=lambda v: X[v, 1]-share[v]*.01)]
    while len(out) < len(to): out.append(next(v for v in to[out[-1]] if v != out[-2]))
    return np.array(out)


def stiff(A, B):
    """The turn and shift that best carries the points A to B."""
    a, b = A.mean(0), B.mean(0); u, _, v = np.linalg.svd((A-a).T@(B-b)); R = (v.T*[1, 1, np.sign(np.linalg.det(v.T@u.T))])@u.T; return lambda P: (P-a)@R.T+b


def arch(sizes, wide, deep, y, z, up, scale):
    """One row of teeth and its gum. wide, deep: half axes of the arch along the outer faces; y, z: edge and face of the first incisor; up: 1 for the upper row."""
    t = np.linspace(0, np.pi/2, 2000); line = np.c_[wide*np.sin(t), -deep*(1-np.cos(t))]; way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; at = lambda s: np.stack([np.interp(np.abs(s), way, line[:, i])*(np.sign(s) if i == 0 else 1) for i in (0, 1)], -1)
    def out(s): d = at(s+.05)-at(s-.05); n = np.stack([-d[..., 1], d[..., 0]], -1); return n/np.linalg.norm(n, axis=-1, keepdims=True)
    V, F, U, S, n, gum = [], [], [], [], 0, []
    for side in (-1, 1):
        s = 0.
        for k, (w, h, d) in enumerate(sizes):
            w, h, d = w*scale, h*scale, d*scale; mid = side*(s+w/2); s += w; front = k < 3; drop = (0, .9 if up > 0 else .3, 0 if k == 2 else .6, 1.0, 1.4, 1.8)[k]*scale          # the edges do not lie in one line
            u = np.array([-.5, -.2, .2, .5]) if front else np.array([-.5, 0, .5]); neck, round_ = (.72, 1.1) if front else (.80, 1.3)
            rows = ((-.12, neck, -.2, 0), (.42, .97, .75, 0), (.80, 1.02, .45, 0), (1., .95, 0., 0), (.97, .90, 0., 1.4)) if front else ((-.12, neck, -.2, 0), (.45, 1.02, .8, 0), (1., .84, -.6, 0), (.80, .8, 0, d*.42), (.95, .74, 0, d*.8))
            for i, (v, wide_, bulge, back) in enumerate(rows):
                a = u*w*wide_; o = out(mid*np.ones(1))[0]; p = at(mid); along = np.array([o[1], -o[0]]); point = (1-np.abs(u)*2*(.13 if k == 2 else (.035, .06)[k]))[:, None] if v > .9 and front else 1
                xz = p+along*a[:, None]+o*((bulge-back)-round_*(np.abs(u)*2)**2*.9)[:, None]*scale if back == 0 else p+along*a[:, None]-o*(back*scale if front else back)-o*(round_*.5*(np.abs(u)*2)**2)[:, None]*scale
                yy = y+up*(h+drop-h*v*np.ravel(point)*np.ones(len(u))); V.append(np.c_[xz[:, 0], yy, z+xz[:, 1]]); tile = TILE['front' if k < 2 else 'side']; U.append(np.c_[tile[0]+(u+.5)*(tile[2]-tile[0])*.96+.01, np.full(len(u), tile[1]+(.03+.9*np.clip(min(v, 1), 0, 1) if back == 0 else .97)*(tile[3]-tile[1]))])
                if i:
                    for j in range(len(u)-1): a_ = n+i*len(u)+j; F += [[a_-len(u), a_-len(u)+1, a_], [a_-len(u)+1, a_+1, a_]]
            n += len(rows)*len(u); S += [side*(k+1)]*(len(rows)*len(u)); gum.append((mid, y+up*(h*.90+drop), y+up*(h*.66+drop), side*s, d))
    gum.sort(); G, GF, GU = [], [], []; lines = []
    for k, (mid, high, low, edge, d) in enumerate(gum):          # up between two teeth, back over the neck of each
        if k == 0: lines.append((mid-(gum[1][0]-mid)*.55, high))
        else: lines.append(((mid+gum[k-1][0])/2, (low+gum[k-1][2])/2))
        lines.append((mid, high))
    lines.append((-lines[0][0], lines[0][1])); s_ = np.array([q[0] for q in lines]); e_ = np.array([q[1] for q in lines]); p, o = at(s_), out(s_)
    for i, (off, lift) in enumerate(((.15, 0.), (1.1, 1.6), (.6, 8.5))): xz = p+o*off*scale; G.append(np.c_[xz[:, 0], np.where(i == 0, e_, np.where(i == 1, e_*.4+up*.6*np.max(up*e_), np.max(up*e_)*up))+up*lift*scale, z+xz[:, 1]]); GU.append(np.c_[np.linspace(TILE['gum'][0]+.01, TILE['gum'][2]-.01, len(s_)), np.full(len(s_), TILE['gum'][1]+(.03+.45*i)*.5)])
    m = len(s_)
    for i in range(2):
        for j in range(m-1): a_ = i*m+j; GF += [[a_, a_+1, a_+m], [a_+1, a_+m+1, a_+m]]
    return (np.vstack(V), np.array(F), np.vstack(U), np.array(S)), (np.vstack(G), np.array(GF), np.vstack(GU))


def tongue(wide, long, y, z, high):
    """Lying behind the lower teeth, its tip just under their edges."""
    a, b = np.linspace(-1, 1, 7), np.linspace(0, 1, 7); u, v = np.meshgrid(a, b); w = wide*np.interp(b, [0, .12, .35, 1], [.42, .72, .95, 1])[:, None]
    top = np.interp(b, [0, .15, .55, 1], [-2.5, 0, high, high*.6])[:, None]; V = np.stack([u*w, y+top-(np.abs(u)**2.5)*5-.8*np.exp(-(u/.13)**2)*(b[:, None] > .1), z-v*long-(u**2)*3*(1-v)], 2).reshape(-1, 3); i = np.arange(49).reshape(7, 7)
    q = TILE['tongue']; return V, np.vstack([np.c_[i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel()], np.c_[i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()]]), np.c_[q[0]+(u.ravel()*.48+.5)*(q[2]-q[0]), q[1]+(v.ravel()*.94+.03)*(q[3]-q[1])]


def hollow(L, wide, share):
    """From the inner edge of the lips L (mm, in order) out behind them, round the teeth and to the throat. share: how far each point of the edge
    goes with the jaw. Returns also how far each point does, and how much it hangs on its own bit of lip."""
    n = len(L); lo = int(np.argmax(L[:, 0])); f = np.r_[np.linspace(np.pi, 0, lo+1), np.linspace(0, -np.pi, n-lo+1)[1:-1]]; c, s = np.cos(f), np.sin(f); mid = L.mean(0); back = L[:, 2].min(); low = np.clip(share, 0, 1); R = [L]
    R.append(np.c_[L[:, 0]+c*4, L[:, 1]+s*6, L[:, 2]-.8-np.abs(c)*1.5]); R.append(np.c_[mid[0]+c*wide*.86, mid[1]+np.where(s > 0, 13, 15)*s, back-1.4-13*np.abs(c)**1.5]); R.append(np.c_[mid[0]+c*wide*1.12, mid[1]+np.where(s > 0, 15, 17)*s, back-28-0*c]); R.append(np.c_[mid[0]+c*wide*.7, mid[1]+13*s, back-50+0*c]); V = np.vstack(R+[[mid[0], mid[1], back-56]]); F = []
    for k in range(4):
        for j in range(n): a, b = k*n+j, k*n+(j+1) % n; F += [[a, b, a+n], [b, b+n, a+n]]
    F += [[4*n+j, 4*n+(j+1) % n, 5*n] for j in range(n)]; q = TILE['hollow']; u = np.r_[np.tile(np.abs(np.linspace(-1, 1, n)), 5), .5]; v = np.r_[np.repeat([0, .2, .4, .75, .95], n), 1.]
    return V, np.array(F), np.c_[q[0]+(.02+.96*u)*(q[2]-q[0]), q[1]+(.02+.96*v)*(q[3]-q[1])], np.r_[np.tile(low, 5), .5], np.r_[np.repeat([1, 1, .5, 0, 0], n), 0.]


def build(X, F, moves, show=2.25, scale=1., clear=1.2):
    """The inside of one head. X, F: skin in metres, facing +Z, lips shut. moves: name -> move of X; 'jaw' opens the mouth.
    show: how far the upper teeth hang below the resting lip, mm. Returns the faces of F to leave out, and the parts
    {name: V, F, uv, shape {name: move}, depth 0 at the front to 1 at the back}."""
    gone = pocket(X, F, moves['jaw']); m = np.linalg.norm(moves['jaw'], axis=1); share = m/m.max(); ring = around(X, F[gone], share); L = X[ring]*1000; upper = share[ring] < .5; mid = np.array([L[:, 0].mean()*.5, 0, 0])
    chin = np.where((share > .7) & (X[:, 2] > X[ring][:, 2].min()-.03) & (np.abs(X[:, 0]-mid[0]/1000) < .02) & (X[:, 1] < L[:, 1].min()/1000-.012))[0]; go = {k: stiff(X[chin]*1000, (X+v)[chin]*1000) for k, v in moves.items()}
    centre = np.abs(L[:, 0]-L[:, 0].mean()) < 7; edge = L[upper & centre][:, 1].min()-show; face = L[:, 2].min()-2.0; keep = np.ones(len(F), bool); keep[gone] = False; whole = X*1000; best = None
    for back in np.arange(0, 9, .75):          # as far forward as the lips and cheeks allow, shut and open
        for thin in (1., .96, .92, .88):
            k = scale*thin; (a, aF, aU, aS), (g, gF, gU) = arch(UPPER, 29.5*k, 47*k, edge, face-back, 1, k); (b, bF, bU, bS), (h, hF, hU) = arch(LOWER, 26*k, 43*k, edge+BITE, face-back-JET-1.2, -1, k); t, tF, tU = tongue(17*k, 44*k, edge+BITE-4.5, face-back-JET-9*k, 6*k)
            for v in (a, g, b, h, t): v += mid
            room = min(within(v/1000, X, F).min() for v in (a, g, b, h))*1000; open_ = X+moves['jaw']; room = min(room, *(within(go['jaw'](v)/1000, open_, F, open_[ring]).min()*1000 for v in (b, h)))
            if best is None or room > best[0]+.05: best = (room, back, thin, a, aF, aU, g, gF, gU, b, bF, bU, h, hF, hU, t, tF, tU)
            if room > clear: break
        if room > clear: break
    room, back, thin, a, aF, aU, g, gF, gU, b, bF, bU, h, hF, hU, t, tF, tU = best; V, HF, HU, low, hangs = hollow(L, 31*scale*thin, share[ring]/share[ring].max()); n = len(ring); out = {}
    for name, v, f, uv, s in (('upper', a, aF, aU, 0.), ('lower', b, bF, bU, 1.), ('gum_upper', g, gF, gU, 0.), ('gum_lower', h, hF, hU, 1.), ('tongue', t, tF, tU, 1.), ('hollow', V, HF, HU, low)):
        c = v[f].mean(1); nrm = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); heart = np.array([L[:, 0].mean(), L[:, 1].mean(), L[:, 2].min()-24])
        if name == 'hollow': turn = (nrm*(heart-c)).sum(1) < 0
        elif name == 'tongue': turn = nrm[:, 1] < 0
        else: turn = (nrm*(c-np.c_[c[:, 0]*0+mid[0], c[:, 1], c[:, 2]*0+face-30])).sum(1) < 0
        if name in ('upper', 'lower'): flat = np.abs(nrm[:, 1]) > .6*np.linalg.norm(nrm, axis=1); turn = np.where(flat, nrm[:, 1]*(1 if name == 'lower' else -1) < 0, turn)
        f = np.where(turn[:, None], f[:, ::-1], f); shape = {q: (go[q](v)-v)*np.reshape(s, (-1, 1) if np.ndim(s) else ())/1000 for q in moves}
        if name == 'hollow':
            for q in moves: lip = np.vstack([np.tile(moves[q][ring], (5, 1)), moves[q][ring].mean(0)]); shape[q] += (lip-shape[q])*hangs[:, None]          # it is sewn to the lips, corners too
        out[name] = dict(V=v/1000, F=f, uv=uv, shape=shape, depth=np.clip((face-v[:, 2])/30, 0, 1))
    print('  mouth: %d triangles, %.1f mm under the skin at least, set back %.1f mm, %.2f of full size' % (sum(len(q['F']) for q in out.values()), room, back, scale*thin)); return gone, out


def picture(shade, gum=(176, 98, 96), size=512, seed=4):
    """The one small picture of it all, and its gloss. shade: L*, a*, b* of the middle of an incisor."""
    import cv2; rng = np.random.default_rng(seed); h = size//2; v, u = np.mgrid[0:h, 0:h]/(h-1.); noise = lambda s, a: cv2.GaussianBlur(rng.normal(size=(h, h)).astype(np.float32), (0, 0), s)*s*3.5*a; lab = lambda L, a, b: cv2.cvtColor(np.dstack([L, a, b]).astype(np.float32), cv2.COLOR_LAB2RGB)*255; out, gloss = np.zeros((size, size, 3), np.float32), np.zeros((size, size, 3), np.float32)
    for i, (dark, yellow) in enumerate(((0, 0), (3.5, 4))):          # yellower towards the neck, greyer and clearer at the edge, darker where two teeth meet
        y = np.clip(v/.93, 0, 1); side = np.exp(-(np.minimum(u, 1-u)/.05)**2); L = shade[0]-dark-7*np.clip(1-y/.35, 0, 1)-6*np.clip((y-.82)/.18, 0, 1)-11*side+noise(5, .8)+noise(1, .35)+1.2*np.sin(u*9+noise(9, .5)); b_ = shade[2]+yellow+7*np.clip(1-y/.4, 0, 1)-6*np.clip((y-.8)/.2, 0, 1); a_ = shade[1]+2.5*np.clip(1-y/.25, 0, 1)-1.5*np.clip((y-.8)/.2, 0, 1); out[:h, i*h:(i+1)*h] = lab(L, a_*np.ones_like(L), b_*np.ones_like(L)); gloss[:h, i*h:(i+1)*h] = (150, 0, 0)
    g = np.array(gum, np.float32)*(1.06-.30*v[..., None])*(1+noise(3, .03)+noise(1, .02))[..., None]; out[h:, :h] = g; gloss[h:, :h] = (105, 255, 0)
    q = h//2; w, t = np.mgrid[0:q, 0:h]; w, t = w/(q-1.), t/(h-1.); n = cv2.GaussianBlur(rng.normal(size=(q, h)).astype(np.float32), (0, 0), 1.1)*3          # redder than a tongue is: light in there has come off red walls already
    out[h:h+q, h:] = np.array([224, 92, 70], np.float32)*(1.05-.35*w[..., None])*(1+.055*n-.16*np.exp(-((t-.5)/.018)**2))[..., None]; gloss[h:h+q, h:] = (50, 255, 0); out[h+q:, h:] = np.array([148, 62, 56], np.float32)*(1-.82*np.clip(w*1.4, 0, 1))[..., None]; gloss[h+q:, h:] = (60, 255, 0)
    return out.clip(0, 255).astype(np.uint8), gloss.astype(np.uint8)
