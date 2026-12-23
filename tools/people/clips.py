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
from rig import *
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
    r = np.load(ROOT+json.load(open(os.path.join(HERE, 'library.json')))['bodies']['mara']+'/rest.npz', allow_pickle=True); return r['J'], dict(zip([str(t) for t in r['tip_names']], r['tips']))


J, TIP = rest(); at = lambda n: J[NAMES.index(n)]


def retarget(c, how):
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
            if to and c.names.get(to) in c.P0: a = arc(pre.apply(at(to)-at(n)), c.P0[c.names[to]]-c.P0[s])*pre
            if n.endswith('Hand') and c.names.get(n[:-4]+'LittleProximal') in c.P0:       # and the palm faces the same way
                x = unit(c.P0[c.names[to]]-c.P0[s]); u = a.apply(at(n[:-4]+'IndexProximal')-at(n[:-4]+'LittleProximal')); v = c.P0[c.names[n[:-4]+'IndexProximal']]-c.P0[c.names[n[:-4]+'LittleProximal']]
                u, v = u-x*(u@x), v-x*(v@x); a = Ro.from_rotvec(x*np.arctan2(np.cross(u, v)@x, u@v))*a
            A[n] = a; G[n] = U*c.R[s]*c.R0[s].inv()*a
        else: G[n] = G[p] if p else Ro.identity(T); A[n] = A.get(p, Ro.identity())
    half = Ro.concatenate([Slerp([0, 1], Ro.concatenate([G['Hips'][t], G['Spine'][t]]))(.5) for t in range(T)]); G['Spine0'] = half
    if 'LeftIndexProximal' not in c.names:                    # no fingers captured: a loose hand
        for S, sg in (('Left', -1), ('Right', 1)):
            for F, _, parts in FINGERS[1:]:
                for k, b in zip(parts, (18, 28, 16)): q = S+F+k; f = unit(np.cross(at(S+'MiddleProximal')-at(S+'Hand'), (at(S+'IndexProximal')-at(S+'LittleProximal'))*sg)); ax = unit(np.cross(at(S+'MiddleProximal')-at(S+'Hand'), f)); up = NAMES[PARENT[NAMES.index(q)]]; G[q] = G[up]*Ro.from_rotvec(ax*np.radians(b)*1.)
    leg = lambda P, h, k, f: np.linalg.norm(P(k)-P(h))+np.linalg.norm(P(f)-P(k)); src = lambda n: c.P0[c.names[n]]
    ratio = leg(at, 'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot')/leg(src, 'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot')
    mid = (c.P[c.names['LeftUpperLeg']]+c.P[c.names['RightUpperLeg']])/2; hips = U.apply(mid*ratio)-G['Hips'].apply((at('LeftUpperLeg')+at('RightUpperLeg'))/2-at('Hips'))
    return G, hips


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


def make(name, how, box):
    kind, file = how['from'].split(':'); a, b = how.get('cut', (0, None)); c = {'box': Box, 'cmu': Bvh}[kind](file.replace('?', box), a, b); G, hips = retarget(c, how); T = len(hips)
    if how.get('stride'):            # straight ahead is where the walk goes, not where the hips look
        go = hips[-1]-hips[0]; U = Ro.from_euler('Y', -np.arctan2(go[0], go[2])); G = {k: U*v for k, v in G.items()}; hips = U.apply(hips)
    if how.get('smooth'): hips = gaussian_filter1d(hips, how['smooth'], axis=0, mode='nearest')
    P = forward(G, hips); s = soles(G, P); low = s[..., 1].min(1); floor = np.quantile(low, .5 if how.get('loop') else .2) if 'floor' not in how else np.median(low[how['floor'][0]:how['floor'][1]]); hips[:, 1] -= floor; s[..., 1] -= floor
    v = np.linalg.norm(np.gradient(s, axis=0)*c.fps, axis=2); still = (s[..., 1] < .03); info = dict(loop=bool(how.get('loop')), fps=c.fps, frames=T, source=how['from'].replace('?', box))
    if how.get('stride'):            # the capture walks through the room; the game moves the walker instead
        go = (hips[-1]-hips[0])*[1, 0, 1]; info['stride'] = float(np.linalg.norm(go)); info['speed'] = info['stride']*c.fps/(T-1); hips = hips-go*np.linspace(0, 1, T)[:, None]
    if not how.get('travel'):
        mid = hips[:, [0, 2]].mean(0) if how.get('loop') else hips[0, [0, 2]]; hips[:, 0] -= mid[0]; hips[:, 2] -= mid[1]
    if how.get('marks') == 'jump':          # the game moves the jumper, so take the flight out and say where it was
        up = np.maximum(s[..., 1].min(1), 0); hips[:, 1] -= np.where(up > .02, up, 0); air = np.where(up > .02)[0]; go = (hips[-1]-hips[0])*[1, 0, 1]
        hips = hips-np.interp(np.arange(T), [air[0], air[-1]], [0, 1])[:, None]*go; sink = int(np.argmin(hips[:air[0], 1])); a, b = max(sink-22, 0), min(air[-1]+26, T-1)
        info['marks'] = [round((x-a)/(b-a), 4) for x in (a, air[0], air[-1], b)]; info['sink'] = round((sink-a)/(b-a), 4); info['rise'] = float(up.max()); hips, T = hips[a:b+1], b-a+1; G = {k: v[a:b+1] for k, v in G.items()}; still = still[a:b+1]; info['frames'] = T
    if how.get('marks') == 'sip':           # when the hand leaves, reaches the mouth, leaves it and is down again
        y = gaussian_filter1d((P['RightHand']-P['RightUpperArm'])[:, 1], 3); lo, hi = np.quantile(y, .1), np.quantile(y, .97); up = np.where(y > lo+.85*(hi-lo))[0]; end = up[np.argmax(np.diff(np.r_[up, 10**6]) > 1)]
        a = np.where(y[:up[0]] < lo+.12*(hi-lo))[0][-1]; b = end+np.argmax(y[end:] < lo+.15*(hi-lo)); info['marks'] = [round(x/(T-1), 4) for x in (a, up[0], end, b)]
    keep = [n for n in NAMES if n in c.names or n in ('Spine0',) or n[:-len('Proximal')].endswith(('Index', 'Middle', 'Ring', 'Little')) or n.endswith(('Intermediate', 'Distal'))]
    L = {n: (G[NAMES[PARENT[NAMES.index(n)]]].inv()*G[n] if n != 'Hips' else G[n]).as_quat() for n in keep}
    if how.get('loop'):       # ease the end into the start where the capture does not quite close
        k = min(how.get('ease', 6), T//4); w = np.linspace(0, 1, k+1)[1:, None]
        for q in L.values(): z = q[-k:]*np.sign((q[-k:]*q[:1]).sum(1))[:, None]*(1-w)+q[:1]*w; q[-k:] = z/np.linalg.norm(z, axis=1, keepdims=True)
        hips[-k:] = hips[-k:]*(1-w)+hips[:1]*w
    for q in L.values():
        for t in range(1, T):
            if q[t]@q[t-1] < 0: q[t] *= -1
    H = at('Hips')[1]; pelvis = hips[:, 1].min(), hips[:, 1].max(); wide = np.ptp(np.unwrap(np.arctan2(*G['Hips'].apply([0, 0, 1])[:, [0, 2]].T)))
    print(name, T, 'frames', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in info.items() if k in ('speed', 'stride', 'marks', 'rise')}, 'hips %.2f to %.2f m, turns %.0f deg' % (*pelvis, np.degrees(wide)))
    write(f'clip.{box}.{name}', dict(kind='clip', name=name, set=box, tracks=keep, **info), dict(q=np.stack([L[n] for n in keep], 1).astype(np.float32), hips=(hips/H).astype(np.float32), down=still.astype(np.uint8)))


if __name__ == '__main__':
    for name, how in json.load(open(os.path.join(HERE, 'clips.json'))).items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        for box in how.get('sets', ('f', 'm')): make(name, how, box)
