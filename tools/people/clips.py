"""Captured motion onto the shared skeleton: python clips.py

Sources: Microsoft Rocketbox clips (MIT), read by godot/clips.gd into
motion/raw, and CMU captures as BVH. Every bone turns as the captured one did
relative to a neutral pose known for both: the avatar's bind for Rocketbox, the
zero pose for BVH. All bodies rest with unturned bones, so one clip serves
everybody. Hips are stored in hip heights; Skeleton3D.motion_scale puts the
wearer's own height back. Twist bones are left to the runtime.

clips.json names the clips. Writes library/raw/clip.SET.NAME.part.
"""
import sys, struct
from scan import *
from scipy.spatial.transform import Rotation as Ro, Slerp
from scipy.ndimage import gaussian_filter1d
from scipy.signal import medfilt
from rig import *
from loops import *
from library import write
M = ROOT+'motion/'
SIDES = (('Left', 'L', 'l'), ('Right', 'R', 'r'))
FINGERS = (('Thumb', 0, ('Metacarpal', 'Proximal', 'Distal')), ('Index', 1, ('Proximal', 'Intermediate', 'Distal')), ('Middle', 2, ('Proximal', 'Intermediate', 'Distal')),
           ('Ring', 3, ('Proximal', 'Intermediate', 'Distal')), ('Little', 4, ('Proximal', 'Intermediate', 'Distal')))
BOX = {'Hips': 'Pelvis', 'Spine': 'Spine', 'Chest': 'Spine1', 'UpperChest': 'Spine2', 'Neck': 'Neck', 'Head': 'Head'}
CMU = {'Hips': 'Hips', 'Spine': 'LowerBack', 'Chest': 'Spine', 'UpperChest': 'Spine1', 'Neck': 'Neck1', 'Head': 'Head'}
for S, c, _ in SIDES:
    BOX.update({S+a: f'{c} {b}' for a, b in (('Shoulder', 'Clavicle'), ('UpperArm', 'UpperArm'), ('LowerArm', 'Forearm'), ('Hand', 'Hand'), ('UpperLeg', 'Thigh'), ('LowerLeg', 'Calf'), ('Foot', 'Foot'), ('Toes', 'Toe0'))})
    CMU.update({S+a: S+b for a, b in (('Shoulder', 'Shoulder'), ('UpperArm', 'Arm'), ('LowerArm', 'ForeArm'), ('Hand', 'Hand'), ('UpperLeg', 'UpLeg'), ('LowerLeg', 'Leg'), ('Foot', 'Foot'), ('Toes', 'ToeBase'))})
    for F, n, parts in FINGERS: BOX.update({S+F+p: f'{c} Finger{n}{k}' for p, k in zip(parts, ('', '1', '2'))})
# the bone a limb points at: it fixes how the two neutral poses differ
NEXT = {S+a: S+b for S, _, _ in SIDES for a, b in (('Shoulder', 'UpperArm'), ('UpperArm', 'LowerArm'), ('LowerArm', 'Hand'), ('Hand', 'MiddleProximal'), ('UpperLeg', 'LowerLeg'), ('LowerLeg', 'Foot'))}
NEXT.update({S+F+a: S+F+b for S, _, _ in SIDES for F, _, p in FINGERS for a, b in zip(p, p[1:])})
unit = lambda a: a/np.linalg.norm(a)


def arc(a, b):
    a, b = unit(a), unit(b); v = np.cross(a, b); return Ro.from_rotvec(v/(np.linalg.norm(v)+1e-12)*np.arctan2(np.linalg.norm(v), a@b))


def bind(path):
    """Neutral pose of the avatar the Rocketbox clips were made for."""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n])['nodes']; par = {c: i for i, x in enumerate(j) for c in x.get('children', [])}
    def g(i):
        x = j[i]; m = np.eye(4); m[:3, :3] = Ro.from_quat(x.get('rotation', [0, 0, 0, 1])).as_matrix(); m[:3, 3] = x.get('translation', [0, 0, 0]); return g(par[i])@m if i in par else m
    out = {x['name'].replace('Bip01 ', ''): g(i) for i, x in enumerate(j) if x.get('name', '').startswith('Bip01')}
    return {k: m[:3, 3] for k, m in out.items()}, {k: Ro.from_matrix(m[:3, :3]) for k, m in out.items()}


class Box:
    names = BOX
    P0, R0 = bind(M+'avatar/rocketbox.glb')
    def __init__(s, file, a=0, b=None):
        d = json.load(open(M+f'raw/{file}.json')); x = np.fromfile(M+f'raw/{file}.bin', np.float32).reshape(d['frames']+1, len(d['bones']), 7)[1:].astype(float); sl = slice(a, b); s.fps = d['fps']
        s.P = {n.replace('Bip01 ', ''): x[sl, i, :3] for i, n in enumerate(d['bones'])}; s.R = {n.replace('Bip01 ', ''): Ro.from_quat(x[sl, i, 3:]) for i, n in enumerate(d['bones'])}


class Bvh:
    names = CMU
    def __init__(s, file, a=0, b=None):
        L = open(M+f'cmu/{file}.bvh').read().split('\n'); name, par, off, ch, st, i = [], [], [], [], [], 0
        while not L[i].startswith('MOTION'):
            t = L[i].split()
            if t and t[0] in ('ROOT', 'JOINT'): name.append(t[1]); par.append(st[-1] if st else -1); st.append(len(name)-1); off.append(None); ch.append(None)
            elif t and t[0] == 'End': st.append(-2)
            elif t and t[0] == 'OFFSET' and st[-1] != -2: off[st[-1]] = np.array([float(x) for x in t[1:]])
            elif t and t[0] == 'CHANNELS': ch[st[-1]] = t[2:]
            elif t and t[0] == '}': st.pop()
            i += 1
        step = float(L[i+2].split()[-1]); D = np.array([[float(x) for x in l.split()] for l in L[i+3:] if l.strip()])[a:b]; hop = round(1/30/step); D = D[::hop]; s.fps = 1/(step*hop)
        k, G, W, Z = 0, [], [], []; scale = .0254/.45          # CMU writes lengths in units of 0.45 inch
        for j, c in enumerate(ch):
            d = D[:, k:k+len(c)]; k += len(c); p = d[:, :3] if len(c) == 6 else np.zeros((len(D), 3)); d = d[:, -3:]; r = Ro.from_euler(''.join(x[0] for x in c[-3:]).upper(), d, degrees=True)
            if par[j] < 0: G.append(r); W.append(p*scale); Z.append(off[j]*scale)
            else: G.append(G[par[j]]*r); W.append(W[par[j]]+G[par[j]].apply(off[j]*scale)); Z.append(Z[par[j]]+off[j]*scale)
        s.P, s.R, s.P0, s.R0 = dict(zip(name, W)), dict(zip(name, G)), dict(zip(name, Z)), {n: Ro.identity() for n in name}


def rest():
    r = np.load(ROOT+'base/rest.npz', allow_pickle=True); return r['J'], dict(zip([str(t) for t in r['tip_names']], r['tips']))


J, TIP = rest(); at = lambda n: J[NAMES.index(n)]


TRUNK = ('Spine', 'Chest', 'UpperChest', 'Neck')
def tilt(q, hips):
    """Sagittal tilt of a bone from its rest, radians forward, seen across the hips."""
    x = hips.apply([1., 0, 0]); x[:, 1] = 0; x /= np.linalg.norm(x, axis=1, keepdims=True); u = q.apply([0, 1., 0]); return np.arctan2((u*np.cross(x, [0, 1., 0])).sum(1), u[:, 1])


def line(s, x):
    """Lean of the line from between the hip joints to the chest, radians forward."""
    x = unit(x*[1, 0, 1]); d = s[NAMES.index('UpperChest')]-(s[NAMES.index('LeftUpperLeg')]+s[NAMES.index('RightUpperLeg')])/2; return float(np.arctan2(d@np.cross(x, [0, 1., 0]), d[1]))


def bearing(source, box, _known={}):
    """How this person stands, against how the avatar stands: radians forward per bone of the back.

    A clip hung on the two rests alone makes everybody stand like the avatar on
    whatever slouch the body model happens to rest in: her neck came out 16
    degrees and her chest 5 further forward than in her own capture. So
    standing is matched to standing: the middle of how the people made from pictures
    stand (neutral.py), against the mean of the performer's neutral idle: a set that many people move by must not carry one man's stoop. The head's own direction is
    left as captured, so gaze and nods stay. Another rig has no neutral of the
    same person, so only the neck, the same in all of them, is taken from it."""
    if (source, box) not in _known:
        stands = []
        for k in ('base_'+box,):
            p = ROOT+k+'/person.npz'; w = np.load(p if os.path.exists(p) else ROOT+k+'/body3.npz', allow_pickle=True); q = Ro.from_matrix(moves(w['rstate'], w['state'])[ON][:, :3, :3]); v = {n: float(tilt(q[[NAMES.index(n)]], q[[0]])[0]) for n in ('Hips',)+TRUNK}
            s = w['state'][ON][:, :3]/100; x = s[NAMES.index('LeftUpperLeg')]-s[NAMES.index('RightUpperLeg')]; v['line'] = line(s, x)
            if abs(v['UpperChest']) < np.radians(12): stands.append(v)
        c = Box(('f' if source == 'cmu' else source)+'_idle_neutral_01'); idle = {n: float(tilt(c.R[BOX[n]]*c.R0[BOX[n]].inv(), c.R['Pelvis']*c.R0['Pelvis'].inv()).mean()) for n in TRUNK}
        _known[source, box] = {n: np.mean([v[n] for v in stands])-idle[n] if stands and (source != 'cmu' or n == 'Neck') else 0. for n in TRUNK}
        if stands and source != 'cmu':          # the two spines divide the bend differently, so the lower back takes what is missing to lean as captured
            want = np.mean([v['line'] for v in stands]); d = _known[source, box]
            def now(more): G, h = retarget(c, {'loop': True}, {**d, 'Spine': d['Spine']+more, 'Chest': d['Chest']+more}); P = forward(G, h); s = np.stack([P[n].mean(0) for n in NAMES]); return line(s, s[NAMES.index('LeftUpperLeg')]-s[NAMES.index('RightUpperLeg')])
            a = now(0.); more = (want-a)/(now(.05)-a)*.05; d['Spine'] += more; d['Chest'] += more
    return _known[source, box]


def retarget(c, how, stance={}):
    """Global turn of every bone, then turns relative to the parent, and the hips."""
    T = len(next(iter(c.P.values()))); G = {}; A = {}
    # face +z at the start (or on average, for a cycle)
    h = (c.R[c.names['Hips']]*c.R0[c.names['Hips']].inv()).apply([0, 0, 1]); w = slice(None) if how.get('loop') else slice(0, 5); yaw = np.arctan2(h[w, 0].mean(), h[w, 2].mean()); U = Ro.from_euler('Y', -yaw+np.radians(how.get('yaw', 0)))
    for i, n in enumerate(NAMES):
        p = NAMES[PARENT[i]] if PARENT[i] >= 0 else None; s = c.names.get(n)
        if s in c.R:
            pre = Ro.identity(); side = n[:4] == 'Left' or n[:5] == 'Right'
            if side and not n.endswith(('Hand', 'Arm', 'Leg', 'Foot', 'Toes', 'Shoulder')) and p in A: pre = A[p]       # fingers sit in the hand's frame
            to = NEXT.get(n); a = pre
            # a collarbone only turns as the captured one does: pointed the avatar's way, it stood 4 cm too far out against both scans
            if to and c.names.get(to) in c.P0 and not n.endswith('Shoulder'): a = arc(pre.apply(at(to)-at(n)), c.P0[c.names[to]]-c.P0[s])*pre
            if n.endswith('Hand') and c.names.get(n[:-4]+'LittleProximal') in c.P0:       # and the palm faces the same way
                x = unit(c.P0[c.names[to]]-c.P0[s]); u = a.apply(at(n[:-4]+'IndexProximal')-at(n[:-4]+'LittleProximal')); v = c.P0[c.names[n[:-4]+'IndexProximal']]-c.P0[c.names[n[:-4]+'LittleProximal']]
                u, v = u-x*(u@x), v-x*(v@x); a = Ro.from_rotvec(x*np.arctan2(np.cross(u, v)@x, u@v))*a
            if n.endswith('Shoulder') and 'LeftIndexProximal' not in c.names: a = pre      # that rig's collar bone starts high on the neck, so its line says nothing
            if n.endswith('Hand') and c.names.get(to) not in c.P0: a = A[p]        # no fingers to aim it by: straight on from the forearm
            if stance.get(n): a = Ro.from_euler('x', stance[n])*a
            A[n] = a; G[n] = U*c.R[s]*c.R0[s].inv()*a
        else: G[n] = G[p] if p else Ro.identity(T); A[n] = A.get(p, Ro.identity())
    half = Ro.concatenate([Slerp([0, 1], Ro.concatenate([G['Hips'][t], G['Spine'][t]]))(.5) for t in range(T)]); G['Spine0'] = half
    if 'LeftIndexProximal' not in c.names:                    # no fingers captured: a loose hand
        for S in ('Left', 'Right'):         # one marker or two on a wrist: more noise than wrist, so only a part of its bend is kept
            bent = (G[S+'LowerArm'].inv()*G[S+'Hand']).as_rotvec(); G[S+'Hand'] = G[S+'LowerArm']*Ro.from_rotvec(bent*.35)
        for S, sg in (('Left', -1), ('Right', 1)):
            for F, _, parts in FINGERS[1:]:
                for k, b in zip(parts, np.array((18, 28, 16))*how.get('curl', 1)): q = S+F+k; f = unit(np.cross(at(S+'MiddleProximal')-at(S+'Hand'), (at(S+'IndexProximal')-at(S+'LittleProximal'))*sg)); ax = unit(np.cross(at(S+'MiddleProximal')-at(S+'Hand'), f)); up = NAMES[PARENT[NAMES.index(q)]]; G[q] = G[up]*Ro.from_rotvec(ax*np.radians(b)*1.)
    leg = lambda P, h, k, f: np.linalg.norm(P(k)-P(h))+np.linalg.norm(P(f)-P(k)); src = lambda n: c.P0[c.names[n]]
    ratio = leg(at, 'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot')/leg(src, 'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot')
    mid = (c.P[c.names['LeftUpperLeg']]+c.P[c.names['RightUpperLeg']])/2; hips = U.apply(mid*ratio)-G['Hips'].apply((at('LeftUpperLeg')+at('RightUpperLeg'))/2-at('Hips'))
    return G, hips


def level(G, hips):
    """The shoulders of somebody who just stands, level on average. The performers stood with one 10 mm up. The head and what is below the chest stay."""
    P = forward(G, hips); d = P['LeftUpperArm']-P['RightUpperArm']; x = d*[1, 0, 1]; up = float(np.arctan2(d[:, 1], np.linalg.norm(x, axis=1)).mean()); ahead = np.cross(x/np.linalg.norm(x, axis=1, keepdims=True), [0, 1., 0]); arms = [n for n in NAMES if any(k in n for k in ('Shoulder', 'Arm', 'Hand', 'Index', 'Middle', 'Ring', 'Little', 'Thumb'))]
    out = dict(G)
    for n, much in [('Chest', .4), ('UpperChest', 1.)]+[(n, 1.) for n in arms]: out[n] = Ro.from_rotvec(ahead*(-up*much))*G[n]
    P = forward(out, hips); d = P['LeftUpperArm']-P['RightUpperArm']; print('shoulders %.0f mm apart in height, now %.0f' % (np.linalg.norm(d, axis=1).mean()*np.sin(up)*1000, d[:, 1].mean()*1000), end='; '); return out


def gaze(G, most):
    """The head no further down than `most` degrees on average: somebody recorded on a stair looked at their feet all the way. The neck takes
    a third of it. Every nod and glance about that average stays, and what is below the neck is not touched."""
    down = float(np.degrees(tilt(G['Head'], G['Hips']).mean())); up = np.radians(max(down-most, 0.)); out = dict(G); x = G['Hips'].apply([1., 0, 0]); x[:, 1] = 0; x /= np.linalg.norm(x, axis=1, keepdims=True)
    for n, much in (('Neck', 1/3), ('Head', 1.)): out[n] = Ro.from_rotvec(-x*up*much)*G[n]
    return out


def forward(G, hips):
    P = {'Hips': hips}
    for i, n in enumerate(NAMES[1:], 1): p = NAMES[PARENT[i]]; P[n] = P[p]+G[p].apply(J[i]-J[PARENT[i]])
    return P


def soles(G, P):
    """Heel and ball of the bare foot, per side: (T, 4, 3), and which touch the ground."""
    out = []
    for S in ('Left', 'Right'):
        f, t = at(S+'Foot'), at(S+'Toes'); out += [P[S+'Foot']+G[S+'Foot'].apply(np.array([f[0], 0, f[2]-.035])-f), P[S+'Toes']+G[S+'Foot'].apply(np.array([t[0], 0, t[2]])-t)]
    return np.stack(out, 1)


def carried(G, hips, fps, how, whole=False):
    """The way a clip goes over the ground, apart from its pose: x, z and turn of a point under the hips, smoothed."""
    k = how.get('root_smooth', 5); d = G['Hips'].apply([0, 0, 1]); yaw = np.unwrap(np.arctan2(d[:, 0], d[:, 2])); T = len(yaw)
    if how.get('root') == 'way': yaw = np.zeros(T)              # walks on in one direction, whatever the hips do
    if how.get('root') == 'ends':                # up from the floor: from where the capture began to where it ends, evenly
        w = smooth(np.linspace(0, 1, T)); end = np.arctan2(d[-9:, 0].mean(), d[-9:, 2].mean()); yaw = end*w; xz = hips[-1, [0, 2]]*w[:, None]
        U = Ro.from_euler('Y', -yaw[:, None]); return np.c_[xz, yaw], {n: U*q for n, q in G.items()}, U.apply(hips-np.stack([xz[:, 0], np.zeros(T), xz[:, 1]], 1))
    U = Ro.from_euler('Y', -gaussian_filter1d(yaw, k, mode='nearest')[0]); G = {n: U*q for n, q in G.items()}; hips = U.apply(hips)          # begins facing ahead
    yaw = gaussian_filter1d(yaw-yaw[0], k, mode='nearest'); yaw -= yaw[0]; xz = gaussian_filter1d(hips[:, [0, 2]], k, axis=0, mode='nearest'); xz -= xz[0]
    U = Ro.from_euler('Y', -yaw[:, None]); at_ = np.stack([xz[:, 0], np.zeros(T), xz[:, 1]], 1); return np.c_[xz, yaw], {n: U*q for n, q in G.items()}, U.apply(hips-at_)


def grounded(G, hips):
    """How far to lower each frame so that whoever sits or lies on the ground does so with the skin, not the skeleton."""
    r = np.load(ROOT+'base/rest.npz', allow_pickle=True); k = np.where(r['part'] == 'trunk')[0][::8]; P = forward(G, hips); y = np.zeros((len(hips), len(k)))
    for i, n in enumerate(NAMES):
        w = r['B'][k, i]
        if w.max() > .01: at_ = r['X'][k]-J[i]; y += w*(P[n][:, 1][:, None]+(G[n].as_matrix()[:, 1]@at_.T))
    # three quarters of the way: clothes lie between, and elbows and heels of a bare body would go through
    return gaussian_filter1d(.75*np.clip(y.min(1), -.12, .12)*smooth(np.clip((.45-hips[:, 1])/.2, 0, 1)), 4, mode='nearest')


def seated(G, on, box):
    """The upper body of a capture made standing, on the still hips and legs of a sitter."""
    g = Box(json.load(open(os.path.join(HERE, 'clips.json')))[on]['from'].split(':')[1].replace('?', box), 0, 60); B, hips = retarget(g, {}, bearing(box, box)); T = len(next(iter(G.values()))); low = ['Hips']+[n for n in NAMES if 'Leg' in n or 'Foot' in n or 'Toes' in n]
    out = {n: Ro.from_quat(np.tile(B[n][30].as_quat(), (T, 1))) if n in low else q for n, q in G.items()}; half = Ro.concatenate([Slerp([0, 1], Ro.concatenate([out['Hips'][t], out['Spine'][t]]))(.5) for t in range(T)]); out['Spine0'] = half
    return out, np.tile(hips[30], (T, 1))


def make(name, how, box):
    source = how['from'][box] if isinstance(how['from'], dict) else how['from']; kind, file = source.split(':'); c = {'box': Box, 'cmu': Bvh}[kind](file.replace('?', box), 0 if kind == 'box' else 1); T = len(next(iter(c.P.values())))
    a, b = how.get('cut', (0, 1e9)); a, b = int((a+how.get('trim', 0))*c.fps), int(min(b*c.fps, T-1)-how.get('trim', 0)*c.fps); whole = how.get('whole')            # seconds
    if not whole: c.P = {k: v[a:b+1] for k, v in c.P.items()}; c.R = {k: v[a:b+1] for k, v in c.R.items()}
    G, hips = retarget(c, how, bearing('cmu' if kind == 'cmu' else file.replace('?', box)[0], box)); seam = 0.
    if whole:            # keeps the place and heading that the capture began with
        hips = hips-hips[0]*[1, 0, 1]; height = np.quantile(soles(G, forward(G, hips))[:int(c.fps)][..., 1].min(1), .5); hips[:, 1] -= height; hips = hips[a:b+1]; G = {k: v[a:b+1] for k, v in G.items()}
    T = len(hips)
    raw = dict(G)
    if how.get('spikes', kind == 'cmu'):         # markers that jumped
        for n, q in G.items():
            r = q.as_quat(); r *= np.sign(np.cumprod(np.r_[1, np.where((r[1:]*r[:-1]).sum(1) < 0, -1, 1)]))[:, None]; m = medfilt(r, (5, 1)); G[n] = Ro.from_quat(gaussian_filter1d(m, 1.2, axis=0, mode='nearest'))
        hips = gaussian_filter1d(hips, 1.2, axis=0, mode='nearest')
    if kind == 'box':            # a finger that flips over for a frame or two
        for n, q in G.items():
            if n.endswith(('Proximal', 'Intermediate', 'Distal')):
                p = NAMES[PARENT[NAMES.index(n)]]; r = (raw[p].inv()*q).as_quat(); r *= np.sign(r[:, 3:]+1e-12); G[n] = G[p]*Ro.from_quat(medfilt(r, (7, 1)))
    if how.get('smooth'): hips = gaussian_filter1d(hips, how['smooth'], axis=0, mode='nearest')
    if how.get('find'):              # a loop out of a long capture, its end blended into what came before its start
        lo, hi = how['find']; k = int(how.get('ease', 12)); still_ = hips-hips*[1, bool(how.get('climb')), 1]*bool(how.get('stride')); P = forward(G, still_); seam, a, b = window(np.stack([P[n] for n in ('Head', 'LeftHand', 'RightHand', 'LeftLowerArm', 'RightLowerArm', 'LeftFoot', 'RightFoot', 'LeftLowerLeg', 'RightLowerLeg', 'Hips')], 1), hips, c.fps, lo, hi, k, how.get('least', .5 if how.get('stride') else 0), how.get('climb', 0)); d = b-a; w = smooth(np.linspace(0, 1, k+1))[1:]; go = hips[b]-hips[a]
        near = {n: (G[NAMES[PARENT[i]]].inv()*G[n] if i else G[n]) for i, n in enumerate(NAMES)}; out = {}         # blended joint by joint, or fingers come off a turning hand
        for i, n in enumerate(NAMES):
            r = near[n].as_quat(); old, new = r[b-k+1:b+1], r[a-k+1:a+1]; new = new*np.sign((old*new).sum(1)+1e-12)[:, None]; r = Ro.from_quat(np.r_[r[a:b-k+1], old*(1-w[:, None])+new*w[:, None]]); out[n] = out[NAMES[PARENT[i]]]*r if i else r
        G = out
        hips = np.r_[hips[a:b-k+1], hips[b-k+1:b+1]*(1-w[:, None])+(hips[a-k+1:a+1]+go*([1, bool(how.get('climb')), 1] if how.get('stride') else [0, 0, 0]))*w[:, None]]; T = len(hips)
    if how.get('stride') or how.get('back') or how.get('side'):            # straight ahead is where the walk goes, not where the hips look
        go = hips[-1]-hips[0]; way = np.arctan2(go[0], go[2])-(np.pi if how.get('back') else np.pi/2*how['side'] if how.get('side') else 0); U = Ro.from_euler('Y', -way); G = {k: U*v for k, v in G.items()}; hips = U.apply(hips)
    if how.get('on'):
        G, hips = seated(G, how['on'], box)
    if how.get('level'): G = level(G, hips)
    if 'gaze' in how: G = gaze(G, how['gaze'])
    P = forward(G, hips); s = soles(G, P)
    if how.get('climb'): slope = (hips[-1]-hips[0])[1]*np.linspace(0, 1, T); hips[:, 1] -= slope; s[..., 1] -= slope[:, None]
    low = s[..., 1].min(1); v0 = np.linalg.norm(np.gradient(s, axis=0)*c.fps, axis=2)
    floor = np.quantile(low, .5 if how.get('loop') and not how.get('stride') and not how.get('back') else .2) if 'floor' not in how else np.median(low[how['floor'][0]:how['floor'][1]])
    if how.get('climb'): bear = v0 < np.quantile(v0, .35); floor = np.median(s[..., 1][bear])       # the stairs' own line goes through the standing feet
    if whole: floor = 0.
    hips[:, 1] -= floor; s[..., 1] -= floor
    if whole or how.get('lies'): sink = grounded(G, hips); hips[:, 1] -= sink; s[..., 1] -= sink[:, None]
    v = np.linalg.norm(np.gradient(s, axis=0)*c.fps, axis=2); still = (s[..., 1] < .045) & (v0 < .6) if how.get('stride') or how.get('root') else s[..., 1] < .03; info = dict(loop=bool(how.get('loop')), fps=c.fps, frames=T, source=source.replace('?', box)); root = None
    if how.get('climb'): still = v0 < .35; info['climb'] = float(slope[-1])
    if how.get('stride') or how.get('back') or how.get('side'):            # the capture walks through the room; the game moves the walker instead
        go = (hips[-1]-hips[0])*[1, 0, 1]; info['stride'] = float(np.linalg.norm(go)); info['speed'] = info['stride']*c.fps/(T-1); hips = hips-go*np.linspace(0, 1, T)[:, None]
        if how.get('back'): info['way'] = [0, -1]
        if how.get('side'): info['way'] = [how['side'], 0]
    if how.get('root'): root, G, hips = carried(G, hips, c.fps, how); info['turns'] = float(root[-1, 2]); info['goes'] = [float(x) for x in root[-1, :2]]
    if not how.get('travel') and not whole and root is None:
        mid = hips[:, [0, 2]].mean(0) if how.get('loop') else hips[0, [0, 2]]; hips[:, 0] -= mid[0]; hips[:, 2] -= mid[1]
    elif root is not None and not whole: hips[:, [0, 2]] -= hips[0, [0, 2]]
    if how.get('marks') == 'jump':          # the game moves the jumper, so take the flight out and say where it was
        up = np.maximum(s[..., 1].min(1), 0); hips[:, 1] -= np.where(up > .02, up, 0); air = np.where(up > .02)[0]; go = (hips[-1]-hips[0])*[1, 0, 1]
        hips = hips-np.interp(np.arange(T), [air[0], air[-1]], [0, 1])[:, None]*go; sink = int(np.argmin(hips[:air[0], 1])); a, b = max(sink-22, 0), min(air[-1]+26, T-1)
        info['marks'] = [round((x-a)/(b-a), 4) for x in (a, air[0], air[-1], b)]; info['sink'] = round((sink-a)/(b-a), 4); info['rise'] = float(up.max()); hips, T = hips[a:b+1], b-a+1; G = {k: v[a:b+1] for k, v in G.items()}; still = still[a:b+1]; info['frames'] = T
    if how.get('marks') == 'sip':           # when the hand leaves, reaches the mouth, leaves it and is down again
        y = gaussian_filter1d((P['RightHand']-P['RightUpperArm'])[:, 1], 3); lo, hi = np.quantile(y, .1), np.quantile(y, .97); up = np.where(y > lo+.85*(hi-lo))[0]; end = up[np.argmax(np.diff(np.r_[up, 10**6]) > 1)]
        a = np.where(y[:up[0]] < lo+.12*(hi-lo))[0][-1]; b = end+np.argmax(y[end:] < lo+.15*(hi-lo)); info['marks'] = [round(x/(T-1), 4) for x in (a, up[0], end, b)]
    keep = [n for n in NAMES if n in c.names or n in ('Spine0',) or n[:-len('Proximal')].endswith(('Index', 'Middle', 'Ring', 'Little')) or n.endswith(('Intermediate', 'Distal'))]
    L = {n: (G[NAMES[PARENT[NAMES.index(n)]]].inv()*G[n] if n != 'Hips' else G[n]).as_quat() for n in keep}
    if how.get('loop'):       # share what is left between end and start out over the last frames, so that nothing slows down
        k = min(how.get('ease', 6), T//3); w = smooth(np.linspace(0, 1, k+1))[1:]
        L = {n: close(q, k) for n, q in L.items()}
        hips[-k:] += (hips[0]-hips[-1])*w[:, None]
    for q in L.values():
        for t in range(1, T):
            if q[t]@q[t-1] < 0: q[t] *= -1
    stand = not (info.get('stride') or how.get('root')) and float(np.ptp(s[..., [0, 2]], axis=0).max()) < .05 and float(s[..., 1].max()) < .045 and T > 1
    if how.get('stand', stand) and not how.get('seat'):            # and where: ankle x, z and turn of each foot, in hip heights
        P = forward(G, hips); info['stand'] = True; info['feet'] = [round(float(x), 4) for S in ('Left', 'Right') for x in (*np.median(P[S+'Foot'][:, [0, 2]], axis=0)/at('Hips')[1], np.median(np.arctan2(*G[S+'Foot'].apply([0, 0, 1])[:, [0, 2]].T)))]
    for key in ('group', 'seat', 'prop'):
        if key in how: info[key] = how[key]
    H = at('Hips')[1]; pelvis = hips[:, 1].min(), hips[:, 1].max(); wide = np.ptp(np.unwrap(np.arctan2(*G['Hips'].apply([0, 0, 1])[:, [0, 2]].T)))
    print(name, T, 'frames', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in info.items() if k in ('speed', 'stride', 'marks', 'rise', 'turns', 'goes', 'climb', 'stand')}, 'seam %.0f mm' % (seam*1000), 'hips %.2f to %.2f m, turns %.0f deg' % (*pelvis, np.degrees(wide)))
    write(f'clip.{box}.{name}', dict(kind='clip', name=name, set=box, tracks=keep, **info), dict(q=np.stack([L[n] for n in keep], 1).astype(np.float32), hips=(hips/H).astype(np.float32), down=still.astype(np.uint8), **({'root': np.c_[root[:, 0]/H, root[:, 1]/H, root[:, 2]].astype(np.float32)} if root is not None else {})))


def job(x):
    import contextlib, io
    say = io.StringIO()
    with contextlib.redirect_stdout(say):
        try: make(*x)
        except Exception as e: print(x[0], x[2], 'FAILED', type(e).__name__, e)
    return x[2]+' '+' '.join(say.getvalue().split('\n')[:1])


if __name__ == '__main__':
    from multiprocessing import Pool
    only = [a for a in sys.argv[1:] if a in ('f', 'm')]; named = [a for a in sys.argv[1:] if a not in only]          # python clips.py [m] [NAME ...]
    work = [(name, how, box) for name, how in json.load(open(os.path.join(HERE, 'clips.json'))).items() if not named or name in named for box in how.get('sets', ('f', 'm')) if not only or box in only]
    with Pool(3) as p:
        for said in p.imap(job, work): print(said, flush=True)
