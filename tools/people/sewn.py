"""Things made on the shared body instead of captured: python sewn.py

A tank top or a tucked T-shirt is a piece of the shared body mesh: cut along
curves once, on one body, then the same corners and shares of edges on every
other. How far it stands off the skin, with its folds, is measured: it is the
stand-off of the shirt that person really wore in a capture (`folds`). The
knit is a made texture. Glasses, cap, watch and bag are in wear.py.

Writes KEY/worn_sewn_NAME.npz, sewn/NAME.jpg and _relief.png.
"""
import sys
from bake import *
import xatlas
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from cloth import cut, rims
from fit import clear, nearest, clearance, finer, harmonic
from rig import *
OUT = ROOT+'sewn/'; LIST = json.load(open(os.path.join(HERE, 'library.json')))
body = lambda key: (lambda r: {k: r[k] for k in ('X', 'F', 'part', 'B', 'J')})(np.load(ROOT+key+'/rest.npz', allow_pickle=True))
at = lambda b, n: b['J'][NAMES.index(n)]


def outline(b, name):
    """Below zero where the garment is, on the vertices of one body."""
    X, B = b['X'], b['B']; x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]; lead = lambda *w: B[:, [i for i, n in enumerate(NAMES) if any(k in n for k in w)]].sum(1)
    neck, sh, hip = at(b, 'Neck'), at(b, 'LeftUpperArm'), at(b, 'LeftUpperLeg'); front = np.clip((z-neck[2])/.03+.5, 0, 1); size = sh[0]/.17
    trunk = np.clip(lead('Hips', 'Spine', 'Chest', 'Shoulder', 'UpperLeg', 'UpperArm', 'Neck'), 0, 1); f = np.where(trunk > .5, -1., 1.); f = np.maximum(f, hip[1]-.092-y)        # tucked in: well below any waistband, above where the legs part
    arm = lead('UpperArm'); a, deep, back, top = {'tank': (.076*size, .098, .05, neck[1]+.02), 'tee': (.080*size, .062, .022, neck[1]+.022), 'snug': (.088*size, .088, .034, neck[1]+.018)}[name]
    d = deep*front+back*(1-front); f = np.maximum(f, np.where(y > top, a-x, (1-np.hypot(x/a, np.minimum(y-top, 0)/d))*np.minimum(a, d)))      # the neckline
    if name == 'tank':
        pit = sh[1]-.085; wide = np.interp(y, [pit-.035, pit, pit+.05, sh[1]], [.4, .152*size, .126*size, .122*size]); f = np.maximum(np.maximum(f, x-wide), (arm-.30)*.2)            # the armholes
    else:
        s = at(b, 'LeftLowerArm')-sh; s = s/np.linalg.norm(s); along = (np.stack([x, y, z], 1)-sh)@s; f = np.where(arm > .25, np.maximum(f, along-.165), f); f = np.where(lead('LowerArm', 'Hand') > .3, 1, f)
    return f


def sew(name, how):
    owner = LIST['bodies'][next(iter(LIST['bodies']))]; b = body(owner); F = b['F']; f = outline(b, name); A = adjacency(F, len(f)); D = np.asarray(A.sum(1)).ravel()
    for _ in range(4): f = .5*f+.5*(A@f)/D
    # keep which edges were cut and where, so that every body gets the same pattern
    V, T = cut(b['X'], F, f)
    _, fi, w, _ = nearest(V, b['X'], F); corner = F[fi]; c = connected(T, len(V)); big = np.bincount(c[T[:, 0]]).argmax(); T = T[c[T[:, 0]] == big]; u, i = np.unique(T, return_inverse=True); V, corner, w, T = V[u], corner[u], w[u], i.reshape(-1, 3)
    halves = lambda a, u: np.vstack([a, (a[u[:, 0]]+a[u[:, 1]])/2]); V, T, U = finer(V, T)
    vm, ix, uv = xatlas.parametrize(V.astype(np.float32), T.astype(np.uint32)); T2 = ix.astype(np.int64); first = True
    for who, key in whom(LIST['bodies']).items():
        b = body(key); X, N = b['X'], normals(b['X'], F); at_ = lambda a: halves(np.einsum('vkj,vk->vj', a[corner], w), U); S_, n_ = at_(X), at_(N); n_ /= np.linalg.norm(n_, axis=1, keepdims=True); h, seen = clearance(S_, n_, *(lambda d: (d['V'], d['F']))(np.load(ROOT+key+f"/worn_{how['folds'][who]}.npz")))
        # close at the neck and the arms, as worn elsewhere, and flat again inside the trousers
        hem = at(b, 'LeftUpperLeg')[1]; A0 = adjacency(T, len(S_)); h = harmonic(A0, np.where(seen, h, how['off']), seen); open_ = np.unique(rims(T)); up = open_[S_[open_, 1] > hem+.05]; close = np.clip(cKDTree(S_[up]).query(S_)[0]/.045, 0, 1); close = close*close*(3-2*close); low = np.clip((S_[:, 1]-hem+.03)/.07, 0, 1)
        h = how['off']+(np.maximum(h-how['off'], 0)*how.get('ease', 1.)).clip(0, how.get('most', .03))*close*low
        for g in LIST['garments'].values():         # and never thicker than there is room for inside the wearer's own trousers
            t_ = ROOT+key+f"/worn_{g['from']}_{g['name']}.npz"
            if g['slot'] == 'legs' and g['from'] in settings(key).get('captures', []) and os.path.exists(t_): d_ = np.load(t_); room, there = clearance(S_, n_, d_['V'], d_['F']); h = np.where(there, np.minimum(h, np.maximum(room-.004, .001)), h)
        Dg = np.maximum(np.asarray(A0.sum(1)).ravel(), 1)
        for _ in range(25): h = np.minimum(h, .4*h+.6*(A0@h)/Dg)
        P0 = S_+n_*h[:, None]; A = adjacency(T, len(P0)); D = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]; e = rims(T); er = np.unique(e); P = P0.copy()
        for _ in range(how['taut']):               # cloth spans the hollows
            q = (A@P)/D; q[er] = P[er]; P = .5*P+.5*q
        r_ = [np.zeros((len(P), 3)), np.zeros(len(P))]; [np.add.at(r_[0], e[:, i], P[e[:, 1-i]]) for i in (0, 1)]; [np.add.at(r_[1], e[:, i], 1) for i in (0, 1)]
        for _ in range(14): q = r_[0]/np.maximum(r_[1], 1)[:, None]; P[er] = .5*P[er]+.5*q[er]; r_[0][:] = 0; [np.add.at(r_[0], e[:, i], P[e[:, 1-i]]) for i in (0, 1)]
        P, left = clear(P, T, X, F, how['off']*.8); W = at_(b['B']); W /= W.sum(1, keepdims=True); N2 = normals(P, T)
        hide = f < 0; rim = cKDTree(P[er]).query(X)[0]
        np.savez_compressed(ROOT+key+f'/worn_sewn_{name}.npz', V=P[vm], N=N2[vm], W=W[vm], F=T2, uv=uv, cover=hide, rim=rim); print(name, key, 'triangles', len(T), 'hides', int(hide.sum()), 'left inside mm %.1f' % (left*1000))
        if first: first = False; knit(name, how, P[vm], N2[vm], T2, uv, np.vstack([P[e[:, 0]]*(1-k)+P[e[:, 1]]*k for k in np.linspace(0, 1, 12)]))


def connected(T, n):
    return connected_components(adjacency(T, n), False)[1]


def knit(name, how, V, N, T, uv, rim, size=4096):
    """Fine ribs running up and down, a flat binding with a seam along every edge."""
    os.makedirs(OUT, exist_ok=True); tg = tangents(V, N, T, uv, T); P, Nn, Tt, m = layout(V, N, tg[:, :3], T, uv, T, size); ex = layout(V, N, np.repeat(tg[:, 3:], 3, 1), T, uv, T, size)[2]; i = np.where(m); p = P[i]; d = cKDTree(rim).query(p, workers=-1)[0]*1000; rng = np.random.default_rng(3)
    way = np.arctan2(p[:, 0], p[:, 2]-np.median(V[:, 2])); ribs = how['ribs']*way+.25*np.sin(p[:, 1]*31); band = np.clip((how['band']-d)/.6, 0, 1); seam = np.exp(-((d-how['band'])/.55)**2)
    slope = np.cos(ribs)*how['deep']*(1-band)                       # of the rib, round the body
    up = np.array([0, 1., 0]); n = Nn[i]; n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; round_ = np.cross(up, n); round_ /= np.linalg.norm(round_, axis=1, keepdims=True)+1e-9; t = Tt[i]; t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9; bt = np.cross(n, t)*np.sign(ex[i][:, 1])[:, None]
    fine = cv2.GaussianBlur(rng.normal(size=(size, size)).astype(np.float32), (0, 0), .9); fine /= fine.std(); wear = cv2.GaussianBlur(rng.normal(size=(size//8, size//8)).astype(np.float32), (0, 0), 6); wear = cv2.resize(wear/wear.std(), (size, size))
    r = np.zeros((size, size, 2), np.float32); r[i] = np.stack([(round_*t).sum(1)*slope, (round_*bt).sum(1)*slope], 1); r += np.dstack([fine, np.roll(fine, 97, 0)])*.05
    L = np.zeros((size, size), np.float32); L[i] = (.80+.10*np.sin(ribs)*(1-band))*(1-.16*seam); L = L*(1+.02*fine+.015*wear); C = np.dstack([L*k*255 for k in how['color']])
    C = fill(C, m.astype(np.float32)); Image.fromarray(C.clip(0, 255).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS).save(OUT+name+'.jpg', quality=95, subsampling=0)
    Image.fromarray(np.dstack([(r*127+128).clip(0, 255).round().astype(np.uint8), np.full((size, size), 255, np.uint8)])).resize((2048, 2048), Image.LANCZOS).save(OUT+name+'_relief.png')


if __name__ == '__main__':
    todo = sys.argv[1:]
    for name, g in LIST['garments'].items():
        if g['from'] == 'sewn' and g['name'] != 'bag' and (not todo or name in todo): sew(g['name'], g)
