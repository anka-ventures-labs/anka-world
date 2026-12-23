"""Look at and measure clips before Godot sees them: python seeclips.py [measure] [sheet OUT.png] [CLIP ...]
and what the game makes of them: python seeclips.py film NAME [every] [columns], from stage.gd --headless.

`sheet` draws each clip on each body, six moments in a row. `measure` prints one
line for every clip and body whose numbers are out of line, and writes all of
them to work/clips.json: soles under the floor, sliding of a standing foot,
the jump where a loop closes, the fastest joint and the sharpest jolt, and how
deep the hands go into trunk and legs. This is the bare clip: the game's contacts
come after it.
"""
import sys
from bake import *
import igl
from rig import *
from PIL import ImageDraw
LIST = json.load(open(os.path.join(HERE, 'library.json'))); SETS = {body: s for s, body in LIST['sets'].items()}


def part(path):
    line, blob = open(path, 'rb').read().split(b'\n', 1); h = json.loads(line)
    return h, {r['name']: np.frombuffer(blob, r['type'], count=int(np.prod(r['shape'])), offset=r['at']).reshape(r['shape']) for r in h['arrays']}


def chain(h, a, J, t):
    """Global transforms of all bones at frames t, for joints J, without the carried way."""
    q = dict(zip(h['tracks'], a['q'].transpose(1, 0, 2))); T = len(t); R = np.zeros((T, len(NAMES), 3, 3)); P = np.zeros((T, len(NAMES), 3))
    for i, n in enumerate(NAMES):
        L = quat(q[n][t]) if n in q else np.tile(np.eye(3), (T, 1, 1)); p = PARENT[i]
        if p < 0: R[:, i] = L; P[:, i] = a['hips'][t]*J[0][1]
        else: R[:, i] = R[:, p]@L; P[:, i] = P[:, p]+R[:, p]@(J[i]-J[p])
    # skin between joints turns a share of the way, as the game does it
    def twist(M, d): v = np.stack([M[:, 2, 1]-M[:, 1, 2], M[:, 0, 2]-M[:, 2, 0], M[:, 1, 0]-M[:, 0, 1]], 1); w = np.sqrt(np.maximum(1+np.trace(M, axis1=1, axis2=2), 1e-9)); return 2*np.arctan2(v@d/(2*w), w/2)
    def about(d, x): K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]); return np.eye(3)+np.sin(x)[:, None, None]*K+(1-np.cos(x))[:, None, None]*K@K
    ix = NAMES.index
    for S in ('Left', 'Right'):
        for u, l in (('UpperArm', 'LowerArm'), ('UpperLeg', 'LowerLeg')):
            d = J[ix(S+l)]-J[ix(S+u)]; d /= np.linalg.norm(d); up = R[:, PARENT[ix(S+u)]]; x = twist(up.transpose(0, 2, 1)@R[:, ix(S+u)], d); x = (x+np.pi) % (2*np.pi)-np.pi
            for k, share in ((0, 1.), (1, .5)): b = ix(f'{S}{u}Twist{k}'); R[:, b] = R[:, ix(S+u)]@about(d, -x*share)
        d = J[ix(S+'Hand')]-J[ix(S+'LowerArm')]; d /= np.linalg.norm(d); x = twist(R[:, ix(S+'LowerArm')].transpose(0, 2, 1)@R[:, ix(S+'Hand')], d); x = (x+np.pi) % (2*np.pi)-np.pi
        for k, share in ((1, .4), (2, .8)): R[:, ix(f'{S}LowerArmTwist{k}')] = R[:, ix(S+'LowerArm')]@about(d, x*share)
    return R, P


def skinned(b, R, P, k=slice(None)):
    out = []
    for r, p in zip(R, P): M = np.concatenate([r, (p-np.einsum('jab,jb->ja', r, b['J']))[..., None]], 2); out.append(pose(b['X'][k], b['B'][k], M)[0])
    return out


def bodies():
    for name, key in LIST['bodies'].items(): r = np.load(ROOT+key+'/rest.npz', allow_pickle=True); yield name, {k: r[k] for k in ('X', 'F', 'B', 'J', 'part')}


def measure(todo):
    out = {}
    for name, b in bodies():
        ix = NAMES.index; lead = np.array(NAMES)[b['B'].argmax(1)]; foot = np.where(b['part'] == 'foot')[0]; foot = foot[b['X'][foot, 1] < .012]; hand = np.where(np.char.find(lead.astype(str), 'Hand') >= 0)[0]
        hand = np.r_[hand[::6], np.where([('Middle' in n or 'Index' in n) for n in lead])[0][::12]]; core = np.isin(b['part'], ['trunk', 'leg']); cf = b['F'][core[b['F']].all(1)]; side = np.array([n.startswith('Left') for n in lead[foot]])
        for n in todo:
            f = ROOT+f'library/raw/clip.{SETS[name]}.{n}.part'
            if not os.path.exists(f): continue
            h, a = part(f); T = h['frames']; fps = h['fps']; R, P = chain(h, a, b['J'], np.arange(T)); m = {}
            hop = max(T//90, 1); V = np.array(skinned(b, R[::hop], P[::hop], foot)); m['sole'] = float(V[..., 1].min()*1000)
            if h.get('stand'): m['slip'] = float(max(np.ptp(V[:, side][..., [0, 2]].mean(1), axis=0).max(), np.ptp(V[:, ~side][..., [0, 2]].mean(1), axis=0).max())*1000)
            tips = P[:, [ix(k) for k in ('Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftLowerArm', 'RightLowerArm')]]
            if h['loop']: m['seam'] = float(np.linalg.norm(tips[-1]-tips[0], axis=1).max()*1000); d = lambda i, j: tips[i]-tips[j]; m['jolt_seam'] = float(np.linalg.norm(d(1, 0)-d(-1, -2), axis=1).max()*fps)
            v = np.diff(tips, axis=0)*fps; m['fast'] = float(np.linalg.norm(v, axis=2).max()); m['jolt'] = float(np.linalg.norm(np.diff(v, axis=0), axis=2).max()) if T > 2 else 0.
            q = a['q'].transpose(1, 0, 2); w = 2*np.degrees(np.arccos(np.clip(np.abs((q[:, 1:]*q[:, :-1]).sum(2)), 0, 1)))*fps; i, j = np.unravel_index(w.argmax(), w.shape); m['spin'] = float(w.max()); m['spin_at'] = f"{h['tracks'][i]} {j/fps:.1f}s"
            ts = np.unique(np.linspace(0, T-1, 7).astype(int)); deep = 0
            for r, p in zip(R[ts], P[ts]):
                x = skinned(b, [r], [p])[0]; s, *_ = igl.signed_distance(x[hand], x, cf.astype(np.int64), sign_type=igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL); far = np.linalg.norm(x[hand]-x[core].mean(0), axis=1); deep = max(deep, float(-s[np.abs(s) < .08].min(initial=0)))
            m['hand_in'] = deep*1000; out[f'{name}.{n}'] = m
            go = bool(h.get('stride') or h.get('root')); bad = [k for k, lim in dict(slip=40, seam=8, jolt_seam=1.6 if go else .35, jolt=3.3 if go else 2.2, spin=1300, hand_in=25).items() if m.get(k, 0) > lim]+(['sole'] if m['sole'] < -45 and not h.get('climb') else [])
            if bad: print(name, n, ' '.join(f'{k} {m[k]:.0f}' if k != 'jolt_seam' and k != 'jolt' else f'{k} {m[k]:.2f}' for k in bad), m['spin_at'] if 'spin' in bad else '')
    json.dump(out, open('clips.json', 'w'), indent=1); print(len(out), 'measured')


def sheet(path, todo, count=6, size=(150, 210)):
    bs = list(bodies()); W = size[0]*count; o = Image.new('RGB', (2*W+10, (size[1]+14)*len(todo))); d = ImageDraw.Draw(o)
    skin = {n: np.where(np.isin(b['part'], ['head', 'neck', 'hand'])[:, None], [.85, .62, .5], np.where((b['part'] == 'arm')[:, None], [.75, .75, .8], np.where((b['part'] == 'trunk')[:, None], [.8, .8, .85], [.35, .45, .7]))) for n, b in bs}
    for r, n in enumerate(todo):
        for c, (name, b) in enumerate(bs):
            f = ROOT+f'library/raw/clip.{SETS[name]}.{n}.part'; h, a = part(f); t = np.linspace(0, h['frames']-1, count+1)[:-1 if h['loop'] else None].astype(int)[:count] if h['loop'] else np.linspace(0, h['frames']-1, count).astype(int); R, P = chain(h, a, b['J'], t); low = P[:, 0, 1].min() < .45*b['J'][0][1]
            x0 = c*(W+10); d.text((x0+4, r*(size[1]+14)+1), f"{n}  {(h['frames']-1)/h['fps']:.1f}s{' loop' if h['loop'] else ''} {h['source'][4:]}", fill=(255, 230, 120))
            for i, v in enumerate(skinned(b, R, P)):
                at = np.array([P[i, 0, 0], .62 if low else .88, P[i, 0, 2]]); im = gl.draw([(gl.mesh(v, b['F'], c=skin[name])), gl.mesh(FLOOR+at*[1, 0, 1], FLOORF, c=np.full((4, 3), .3))], .55, at, .75 if low else 1.02, size, .12); o.paste(im, (x0+i*size[0], r*(size[1]+14)+14))
    o.save(path)


def film(name, every=6, cols=12, half=1.0, start=0):
    """A strip of what stage.gd wrote down with --headless: contacts solved, bare bodies, props as they are."""
    d = json.load(open(name+'.json')); b = {n: x for n, x in bodies()}; n = len(d['people']); q = np.fromfile(name+'.bin', np.float32).reshape(-1, n, len(NAMES), 7).astype(float); ims = []; at = np.array(d['at'], float); way = np.array(d['from'], float)-at; way /= np.linalg.norm(way)
    for t in range(start, len(q), every):
        ms = []; to = at+(q[t, 0, 0, :3]*[1, 0, 1] if d['follow'] else 0)
        for i, who in enumerate(d['people']):
            x = b[who]; R = quat(q[t, i, :, 3:]); v = skinned(x, [R], [q[t, i, :, :3]])[0]; c = np.where(np.isin(x['part'], ['head', 'neck', 'hand'])[:, None], [.85, .62, .5], np.where((x['part'] == 'arm')[:, None], [.75, .75, .8], np.where((x['part'] == 'trunk')[:, None], [.8, .8, .85], [.35, .45, .7]))); ms.append(gl.mesh(v, x['F'], c=c))
        for s in d['solids'].values():
            m = s['at'].get(str(t))
            if m: m = np.array(m).reshape(4, 3); v = np.array(s['faces'])@m[:3]+m[3]; f = np.arange(len(v)).reshape(-1, 3)[:, ::-1]; ms.append(gl.mesh(v, f, c=np.full((len(v), 3), [.6, .45, .3])))
        lines = np.concatenate([FLOOR*.5+[i, 0, j] for i in np.round(to[0])+np.arange(-2, 3) for j in np.round(to[2])+np.arange(-2, 3) if (i+j) % 2 == 0]); ms.append(gl.mesh(lines, np.concatenate([FLOORF+4*k for k in range(len(lines)//4)]), c=np.full((len(lines), 3), .3)))
        im = gl.draw(ms, np.arctan2(way[0], way[2]), to, half, (190, 250), np.arcsin(way[1])); ImageDraw.Draw(im).text((3, 2), f'{t/d["fps"]:.1f}', fill=(255, 230, 120)); ims.append(im)
    gl.sheet(ims, name+'.png', cols)


def solved(name, plays):
    """Numbers for a film that went through many clips: `plays` is its list of cues. Bare soles, so with no shoes on."""
    d = json.load(open(name+'.json')); b = {n: x for n, x in bodies()}; q = np.fromfile(name+'.bin', np.float32).reshape(-1, len(d['people']), len(NAMES), 7).astype(float); ix = NAMES.index; fps = d['fps']
    for i, who in enumerate(d['people']):
        x = b[who]; lead = x['B'].argmax(1); foot = {S: np.where((x['part'] == 'foot') & (x['X'][:, 1] < .012) & (x['X'][:, 0]*sg > 0))[0] for S, sg in (('Left', 1), ('Right', -1))}; tips = [ix(n) for n in ('Hips', 'Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftLowerLeg', 'RightLowerLeg')]
        for k, cue in enumerate(plays):
            a = int(cue[0]*fps); z = int(plays[k+1][0]*fps) if k+1 < len(plays) else len(q); m = {}; p = q[max(a-2, 0):z, i][:, tips, :3]; v = np.diff(p, axis=0)*fps; j = np.linalg.norm(np.diff(v, axis=0), axis=2)
            m['jolt'] = float(j.max()); w = np.unravel_index(j.argmax(), j.shape); low = 9; each = []
            for S in foot:
                V = np.array(skinned(x, [quat(q[t, i, :, 3:]) for t in range(a, z)], q[a:z, i, :, :3], foot[S])); y = V[..., 1]; low = min(low, y.min()); on = (y[1:] < .015) & (y[:-1] < .015); g = np.linalg.norm((V[1:]-V[:-1])[..., [0, 2]], axis=2)*fps; each.append(np.where(on, g, np.inf).min(1))
            slip = np.min(each, 0); slip = slip[np.isfinite(slip)]; slip = float(np.quantile(slip, .95)) if len(slip) else 0.          # one foot at least should stand still
            bad = [f'jolt {m["jolt"]:.1f} {NAMES[tips[w[1]]]} at {w[0]/fps:.1f}s'] if m['jolt'] > 2.6 else []
            if low < -.012: bad.append(f'sole {low*1000:.0f}')
            if slip > .25: bad.append(f'slip {slip:.2f} m/s')
            if bad: print(who, cue[2], ', '.join(bad))


FLOOR = np.array([[-.8, 0, -.8], [.8, 0, -.8], [.8, 0, .8], [-.8, 0, .8]]); FLOORF = np.array([[0, 2, 1], [0, 3, 2]])
if __name__ == '__main__':
    args = sys.argv[1:]; todo = lambda left: left or [n for n in json.load(open(os.path.join(HERE, 'clips.json')))]
    if args[0] == 'film': film(args[1], *[int(x) for x in args[2:4]], *[float(x) for x in args[4:5]], *[int(x) for x in args[5:6]])
    elif args[0] == 'solved': solved(args[1], json.load(open(args[2])))
    elif args[0] == 'measure': measure(todo(args[1:]))
    else: sheet(args[1], todo(args[2:]))
