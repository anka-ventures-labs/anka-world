"""What somebody wears in a picture, in centimetres: python outfit.py NAME [top=GARMENT legs=GARMENT]

$ATUM_HUMANS/pictures/NAME/body.png shows them dressed, from the front, the side and the back. picture.py finds how the known
body stands in it, so every pixel has a place on the body: how high it is, how far along an arm. This tells the clothes apart by
colour, starting from the chest, the thighs and the feet, and reads what a tailor would: where a hem runs, how wide a leg is
at the knee, how far down the arm a sleeve ends. patterns.py is given the cut that comes out like that once it hangs.

With garments it puts what drape.py hung on that body into the pose of the picture and measures it in the same way, side by side.

Lengths along the body are good to about 1 cm. Widths say how loose something hangs, not its girth: compare them with the
body's own width in the same picture, which stands beside them. Writes $ATUM_HUMANS/NAME/outfit.json and work/outfit.png.
"""
import sys, json
from scan import *
from rig import *
import cv2
from scipy import ndimage as nd

VIEW = ('front', 'side', 'back')


class Scene:
    """The three views, with the posed body in them."""
    def __init__(s, NAME, picture='body'):
        s.name = NAME; kept, of = ROOT+NAME+f'/standing_{picture}.npz', ROOT+NAME+'/rest.npz'
        if os.path.exists(kept) and os.path.getmtime(kept) > os.path.getmtime(of): q = np.load(kept, allow_pickle=True); s.P, a, s.masks, s.cams = q['P'], q['a'], list(q['masks']), list(q['cams'])          # finding the pose takes longest and does not change with the clothes
        else:
            from picture import body
            s.P, a, s.masks, s.cams = body(NAME, settings(NAME)['picture'], picture, True); np.savez(kept, P=s.P, a=a, masks=np.array(s.masks), cams=np.array(s.cams, object))
        W = np.load(ROOT+NAME+'/person.npz', allow_pickle=True); q = ROOT+NAME+'/wrap.npz'
        if 'rest' in W and os.path.exists(q):          # head and neck were made after the body: what stands in the picture is the finished person
            import figure; Q = np.load(q); on = np.isin(W['part'], ['head', 'neck'])
            if 'low' in Q: hd = W['part'] == 'head'; p, x = s.P[hd], W['rest'][hd]; U, _, Vt = np.linalg.svd((p-p.mean(0)).T@(x-x.mean(0))); R = U@np.diag([1, 1, np.sign(np.linalg.det(U@Vt))])@Vt; s.P = s.P.copy(); s.P[on] += (Q['X']-figure.of(NAME)+[0, float(Q['low']), 0]-W['rest'])[on]@R.T          # it nods with them
        s.rgb = np.clip(a[..., ::-1]*255, 0, 255).astype(np.float32); s.lab = cv2.cvtColor(cv2.GaussianBlur(a, (0, 0), 1.2), cv2.COLOR_BGR2LAB); s.part = np.load(ROOT+NAME+'/person.npz', allow_pickle=True)['part']; s.px = s.cams[0]['size']/100
        r = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True); s.B, s.X = r['B'], r['X']
        # a joint in this pose: the mean of the skin round it, moved as that skin moved
        s.J = {}
        for n in ('LeftUpperArm', 'LeftLowerArm', 'LeftHand', 'RightUpperArm', 'RightLowerArm', 'RightHand', 'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot', 'RightLowerLeg', 'RightFoot', 'Neck', 'Hips', 'Chest', 'Spine'):
            j = r['J'][NAMES.index(n)]; d = np.linalg.norm(s.X-j, axis=1); k = np.argsort(d)[:160]; w = np.exp(-(d[k]/.06)**2)+1e-6; U, _, Vt = np.linalg.svd(((s.P[k]-np.average(s.P[k], axis=0, weights=w))*w[:, None]).T@(s.X[k]-np.average(s.X[k], axis=0, weights=w))); R = U@np.diag([1, 1, np.sign(np.linalg.det(U@Vt))])@Vt; s.J[n] = np.average(s.P[k], axis=0, weights=w)+R@(j-np.average(s.X[k], axis=0, weights=w))
    def at(s, p, i):
        """A point of the posed body, metres, as a pixel of view i."""
        c = s.cams[i]; p = np.asarray(p, float); X, Z = {'front': (p[..., 0], p[..., 2]), 'back': (-p[..., 0], -p[..., 2]), 'side': (p[..., 2], -p[..., 0])}[VIEW[i]]; k = c['far']/(c['far']-Z); return np.stack([c['shift'][0]+X*k*c['size'], c['shift'][1]-((p[..., 1]-c['eye'])*k+c['eye'])*c['size']], -1)
    def face_off(s):
        """How far the marks of the finished face are from where the picture of the body has them, centimetres: right and up from the front, ahead and up from the side; or None."""
        from picture import marks_on, face_seen, FROM
        want = face_seen(s.rgb[..., ::-1]/255, s.masks)
        if want is None: return None
        t, w = marks_on(np.load(ROOT+s.name+'/person.npz', allow_pickle=True)['F'].astype(int)); q = (s.P[t]*w[..., None]).sum(1); return [(s.at(q[k], i)-want[i])/s.px*[1, -1] for i, k in enumerate(FROM)]
    def height(s, y, i): return (s.cams[i]['shift'][1]-np.asarray(y, float))/s.cams[i]['size']*100          # cm over the soles, near the middle of the body
    def bare(s, i):
        """The body itself, filled in."""
        m = np.zeros(s.masks[i].shape, np.uint8); q = s.at(s.P, i); F = np.load(ROOT+s.name+'/person.npz', allow_pickle=True)['F'].astype(int)
        for t in q[F[~np.isin(s.part[F], ['arm', 'hand']).any(1)]].round().astype(np.int32): cv2.fillConvexPoly(m, t, 1)
        return m > 0


def wearing(s, garments):
    """The sewn garments (TOP and LEGS, as drape.py left them) on the body as it stands in the picture: their outlines in the three views, in the shape regions() gives."""
    move = []
    for j in range(s.B.shape[1]):          # how each bone went from the resting pose to this one
        w = s.B[:, j]; k = w > .05
        if k.sum() < 8: move.append(None); continue
        w = w[k]; a, b = np.average(s.X[k], axis=0, weights=w), np.average(s.P[k], axis=0, weights=w); U, _, Vt = np.linalg.svd(((s.P[k]-b)*w[:, None]).T@(s.X[k]-a)); R = U@np.diag([1, 1, np.sign(np.linalg.det(U@Vt))])@Vt; move.append((R, b-R@a))
    out = [{} for _ in range(3)]
    for part, name in garments.items():
        d = np.load(ROOT+s.name+f'/worn_hung_{name}.npz'); V, W, F = d['V'].astype(float), d['W'].astype(float), d['F'].astype(int); P, total = np.zeros_like(V), np.zeros(len(V))
        for j, m in enumerate(move):
            if m is not None: P += W[:, j:j+1]*(V@m[0].T+m[1]); total += W[:, j]
        P /= np.maximum(total, 1e-9)[:, None]
        for i in range(3):
            q = np.zeros(s.masks[i].shape, np.uint8); [cv2.fillConvexPoly(q, t, 1) for t in s.at(P, i)[F].round().astype(np.int32)]; out[i][part] = q > 0
    for o in out:
        if 'top' in o and 'legs' in o: o['legs'] &= ~o['top']
    return out


def regions(s, extra=()):
    """Which garment each pixel belongs to: by the nearest of the colours found at the chest, the thighs, the feet, on bare skin and in the wall."""
    J = s.J; mid = lambda a, b, k=.5: J[a]*(1-k)+J[b]*k; seeds = {'top': [mid('Chest', 'Neck', .2)+[x, 0, .1] for x in (-.07, .07)], 'legs': [mid(q+'LowerLeg', q+'Foot', .3) for q in ('Left', 'Right')]+[mid('LeftUpperLeg', 'LeftLowerLeg', .5)], 'feet': [J[q+'Foot']+[0, -.045, .10] for q in ('Left', 'Right')], 'skin': [mid(q+'LowerArm', q+'Hand', .6) for q in ('Left', 'Right')]}
    out = []
    for i in range(3):
        lab, m = s.lab, s.masks[i]; tone = {}
        for n, ps in seeds.items():
            got = []
            for p in ps: x, y = s.at(p, i).round().astype(int); q = np.zeros(m.shape, bool); q[max(y-7, 0):y+8, max(x-7, 0):x+8] = True; got.append(lab[q & m])
            got = np.vstack(got); tone[n] = [np.median(got, 0)]
            if len(got) > 50: c = cv2.kmeans(got.astype(np.float32), 2, None, (3, 20, .5), 2, cv2.KMEANS_PP_CENTERS)[2]; tone[n] += list(c)
        tone['wall'] = [np.median(np.vstack([lab[:40, :12].reshape(-1, 3), lab[:40, -12:].reshape(-1, 3)]), 0)]
        for n, c in extra: tone.setdefault(n, []).append(np.array(c, float))
        names = list(tone); d = np.stack([np.min([np.linalg.norm((lab-c)*[.6, 1.5, 1.5], axis=2) for c in tone[n]], 0) for n in names], -1); lab_ = d.argmin(-1); r = {}
        for k, n in enumerate(names):
            if n == 'wall': continue
            q = (lab_ == k) & cv2.dilate(m.astype(np.uint8), np.ones((3, 3))).astype(bool); q = nd.binary_opening(q, iterations=1); l, c = nd.label(q)
            if c: size = np.bincount(l.ravel()); size[0] = 0; q = size[l] > .06*size.max()
            r[n] = nd.binary_closing(q, iterations=3) & m
        out.append(r)
    return out


def across(m, y, x, half=2):
    """The run of true pixels through (x, y), averaged over a few rows: left and right end."""
    got = []
    for r in range(int(y)-half, int(y)+half+1):
        row = m[r]; c = int(round(x))
        if not row[c]:
            near = np.flatnonzero(row)
            if not len(near) or np.abs(near-c).min() > 12: continue
            c = near[np.abs(near-c).argmin()]
        a = c-np.argmin(row[:c+1][::-1])+1 if not row[:c+1].all() else 0; b = c+np.argmin(row[c:])-1 if not row[c:].all() else len(row)-1; got.append((a, b))
    return np.mean(got, 0) if got else (np.nan, np.nan)


def read(s, r):
    """Everything in one table, centimetres."""
    J, out = s.J, {}; col = lambda i, p: s.at(p, i)[0]; middle = J['Hips']; low = lambda m, x, w=3: float(np.nanmedian([np.nan]+[np.where(m[:, c])[0].max() for c in range(int(x)-w, int(x)+w+1) if m[:, c].any()])); high = lambda m, x, w=3: float(np.nanmedian([np.nan]+[np.where(m[:, c])[0].min() for c in range(int(x)-w, int(x)+w+1) if m[:, c].any()]))
    for i, v in ((0, 'front'), (2, 'back')):
        top, legs, bare = r[i]['top'], r[i]['legs'], s.bare(i); x = col(i, middle); o = {}
        trunk = top.copy(); a, b = sorted((s.at(J['LeftUpperArm'], i)[0], s.at(J['RightUpperArm'], i)[0])); trunk[:, :int(a)] = trunk[:, int(b):] = False; hem = low(trunk, x); o['hem, middle'] = s.height(hem, i); sides = [low(trunk, across(trunk, s.at(J['Hips']+[0, -.0, 0], i)[1]-4*s.px, x)[k]+(4 if k == 0 else -4)) for k in (0, 1)]; o['hem, sides'] = s.height(np.mean(sides), i)
        for n, p in (('chest', J['Chest']+[0, .02, 0]), ('waist', J['Spine']+[0, .03, 0]), ('seat', J['Hips'])):
            y = s.at(p, i)[1]; a, b = across(top, y, x); c, d = across(bare, y, x); o[f'{n}, width'] = (b-a)/s.px; o[f'{n}, body'] = (d-c)/s.px
        for q in ('Left', 'Right'):          # the sleeve: how far along the arm it reaches
            A, B, C = J[q+'UpperArm'], J[q+'LowerArm'], J[q+'Hand']; line = np.vstack([A+(B-A)*np.linspace(0, 1, 120)[:, None], B+(C-B)*np.linspace(0, 1, 120)[1:, None]]); long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]*100; px = s.at(line, i).round().astype(int); on = top[px[:, 1], px[:, 0]]; end = long[np.flatnonzero(on).max()]; o[f'sleeve {q}'] = float(end); o[f'elbow {q}'] = float(np.linalg.norm(B-A)*100)
        out[v] = o
        for q in ('Left', 'Right'):
            A, B, C = J.get(q+'UpperLeg', J['LeftUpperLeg']*[-1, 1, 1]), J[q+'LowerLeg'], J[q+'Foot']
            for n, p in (('thigh', A*.55+B*.45), ('knee', B), ('shin', B*.45+C*.55)):
                x_, y = s.at(p, i); a, b = across(legs, y, x_); c, d = across(bare, y, x_); o[f'{n} {q}, width'] = (b-a)/s.px; o[f'{n} {q}, body'] = (d-c)/s.px
            x_ = s.at(C, i)[0]; o[f'leg {q}, hem'] = s.height(low(legs, x_), i); o[f'shoe {q}, top'] = s.height(high(r[i]['feet'], x_), i)
    top, x = r[1]['top'], col(1, middle); y = s.at(J['Hips']+[0, .05, 0], 1)[1]; out['side'] = {'hem, front': s.height(low(top, across(top, y, x)[1]-5), 1), 'hem, back': s.height(low(top, across(top, y, x)[0]+5), 1)}
    c = r[1]['feet']; ys, xs = np.where(c); out['side'].update({'shoe, length': np.ptp(xs)/s.px, 'shoe, height': s.height(ys.min(), 1)-s.height(ys.max(), 1)})
    return out


def show(s, r, ours, to):
    c_ = []
    for i in range(3):
        c = s.rgb.copy()
        for n, k in (('top', (255, 60, 60)), ('legs', (60, 220, 60)), ('feet', (255, 200, 0))):
            e = r[i][n] ^ nd.binary_erosion(r[i][n], iterations=1); c[e] = (255, 255, 255) if ours else k
            if ours and n in ours[i]: e = ours[i][n] ^ nd.binary_erosion(ours[i][n], iterations=2); c[e] = k
        if not ours: [cv2.circle(c, tuple(int(q) for q in s.at(p, i)), 3, (255, 0, 255), -1) for p in s.J.values()]
        x = np.where(s.masks[i].any(0))[0]; c_.append(c[:, max(x.min()-10, 0):x.max()+10])
    Image.fromarray(np.clip(np.hstack(c_), 0, 255).astype(np.uint8)).save(ROOT+'work/'+to)


if __name__ == '__main__':
    NAME = sys.argv[1]; s = Scene(NAME); r = regions(s); t = read(s, r); ours = wearing(s, dict(a.split('=') for a in sys.argv[2:])) if len(sys.argv) > 2 else None
    if ours:
        o = [{**r[i], **ours[i]} for i in range(3)]; u = read(s, o); print('%-28s %8s %8s %8s' % ('centimetres', 'picture', 'sewn', 'apart'))
        for v in t: [print('%-28s %8.1f %8.1f %+8.1f' % (v+': '+k, t[v][k], u[v][k], u[v][k]-t[v][k])) for k in t[v] if np.isfinite(u[v].get(k, np.nan)) and not any(w in k for w in ('body', 'elbow', 'shoe')) and ('legs' if any(w in k for w in ('thigh', 'knee', 'shin', 'leg ')) else 'top') in ours[0]]
        for n in ours[0]: print(n, 'covers as the picture does:', ', '.join('%s %.0f %%' % (VIEW[i], 100*(ours[i][n] & r[i][n]).sum()/(ours[i][n] | r[i][n]).sum()) for i in range(3)))
    else: [(print(v), [print('   %-22s %6.1f' % q) for q in o.items()]) for v, o in t.items()]; json.dump(t, open(ROOT+NAME+'/outfit.json', 'w'), indent=1)
    show(s, r, ours, 'outfit.png')
