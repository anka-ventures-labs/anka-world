"""One body for one person from every capture of them: python person.py NAME [quick|warm]

A capture in loose clothes only bounds the body. NAME.json lists the
captures of the person and what is known about them (height, weight). Here one
identity and one set of bone lengths is fitted to all captures at once, each in
its own pose: bare skin is matched, cloth stays outside, the volume agrees with
the weight and the head keeps the shape it already has (hair, eyes and the face
texture were made on it).

Writes for each capture KEY/person.npz: P (posed body), pose, idc, ex, state,
rstate, rest, part, like body.py.
"""
import sys, time
from scan import *; import torch; from scipy.spatial import cKDTree; from mhr import MHR
NAME = sys.argv[1]; WHO = settings(NAME); KEYS = WHO['captures']; QUICK, WARM = 'quick' in sys.argv, 'warm' in sys.argv
torch.manual_seed(0); rng = np.random.default_rng(1); T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)
rig = np.load('mhr/assets/rig.npz'); JN = [str(x) for x in rig['joint_names']]; PN = [str(x) for x in rig['parameter_names']][:204]
m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); F = m.character_torch.mesh.faces.numpy(); Ft = torch.as_tensor(F.astype(np.int64))
first = np.load(ROOT+KEYS[0]+'/body3.npz', allow_pickle=True); part = first['part']; dom = first['dom']
LONG = np.array(['scale' in k or 'length' in k or 'width' in k for k in PN]); FLEX = np.array(['flexible' in k for k in PN]); BODY = LONG | FLEX       # one set for the person
FINGER = np.array([any(q in k for q in ('thumb', 'index', 'middle', 'ring', 'pinky')) for k in PN])
prior = np.where(LONG, 8., .15); prior[FLEX] = 20.; prior[FINGER & ~LONG] = .6; prior[:6] = 0; prior[[i for i, k in enumerate(PN) if ('uparm_r' in k or 'upleg_r' in k or 'elbow' in k or 'knee' in k) and not LONG[i]]] = .02; prior = T(prior)
lim = rig['limit_parameter_index']; keep = lim < 204; lo, hi, li = T(rig['limit_min'][keep]), T(rig['limit_max'][keep]), torch.as_tensor(lim[keep].astype(np.int64))


def vn(p):
    a = p[Ft]; q = torch.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0], dim=1); o = torch.zeros_like(p)
    for i in range(3): o = o.index_add(0, Ft[:, i], q)
    return o/(o.norm(dim=1, keepdim=True)+1e-9)


def volume(p):
    a = p[Ft]; return (a[:, 0]*torch.cross(a[:, 1], a[:, 2], dim=1)).sum().abs()/6/1000       # litres


class Capture:
    """The scan's points, by what they are, and where on the body each kind may lie."""
    def __init__(s, key):
        s.key, s.mk = key, settings(key); v, f, _, _ = load(key, s.mk['stem']); s.n = normals(v, f); lab = np.load(ROOT+key+'/'+('labels2.npy' if os.path.exists(ROOT+key+'/labels2.npy') and 'labels' not in s.mk else 'labels.npy')); s.v = v*100.; y = v[:, 1]
        fc = s.mk['face']; face = (lab == 0) & (y > fc['low']) & (v[:, 2] > fc['back']); neck = (lab == 0) & (y > s.mk['chest']) & ~face
        bare = 'labels' in s.mk          # arms (and legs) show
        def pick(k, c): i = np.where(k)[0]; return rng.choice(i, min(c, len(i)), replace=False)
        s.sets = dict(face=pick(face, 4000), neck=pick(neck, 2500), skin=pick((lab == 0) & ~face & ~neck, 9000 if bare else 2500), top=pick(lab == 2, 9000), legs=pick(lab == 3, 7000), shoe=pick(lab == 4, 2000))
        ok = dict(face=['head'], neck=['neck', 'trunk'], skin=['hand', 'arm', 'leg', 'foot'] if bare else ['hand'], top=['trunk', 'arm', 'neck'], legs=['trunk', 'leg'], shoe=['foot'])
        s.on = {k: np.where(np.isin(part, p))[0] for k, p in ok.items()}; s.jid = [JN.index(k) for k in s.mk['joints']]; s.jt = T([s.mk['joints'][k] for k in s.mk['joints']])*100
        b = ROOT+key+'/body3.npz'; s.known = os.path.exists(b)
        if WARM: b = ROOT+key+'/person.npz'
        q = np.load(b, allow_pickle=True) if s.known or WARM else None
        s.pose = torch.tensor(np.where(BODY, 0, q['pose']) if q is not None else np.zeros((1, 204)), dtype=torch.float32, requires_grad=True); s.ex = torch.tensor(q['ex'] if q is not None else first['ex'], dtype=torch.float32, requires_grad=not s.known)
        s.ix = {}; s.at = {k: T(s.v[i]) for k, i in s.sets.items()}; s.sn = {k: s.n[i] for k, i in s.sets.items()}
    def near(s, P, N):
        """Nearest body point that faces the same way."""
        for k, i in s.sets.items():
            if len(i) == 0: continue
            on = s.on[k]; d, j = cKDTree(np.c_[P[on], N[on]*3]).query(np.c_[s.v[i], s.sn[k]*3], workers=2); s.ix[k] = on[j]


caps = [Capture(k) for k in KEYS]; was = np.load(ROOT+KEYS[0]+'/person.npz', allow_pickle=True) if WARM else first; idc = torch.tensor(was['idc'], requires_grad=True); size = torch.tensor(np.where(BODY, was['pose'], 0).astype(np.float32), requires_grad=True); Bt = T(BODY*1.)
hd = torch.as_tensor(np.where(part == 'head')[0]); foot = torch.as_tensor(np.where(part == 'foot')[0]); hj = JN.index('c_head')
with torch.no_grad(): r0, s0 = m(T(first['idc']), T(first['pose'])*Bt, torch.zeros(1, 72), False); head0 = r0[0, hd]-s0[0, hj, :3]; start = r0[0].numpy().copy(); print('before: %.1f litres, height %.1f cm' % (float(volume(r0[0])), np.ptp(start[:, 1])))
G = {'face': 6, 'neck': 3, 'skin': 8, 'top': 3, 'legs': 3, 'shoe': .3}


def fit(steps, lr, ps, wt, near=8, only=None):
    o = torch.optim.Adam(ps, lr=lr); sch = torch.optim.lr_scheduler.CosineAnnealingLR(o, steps, lr*.03); t0 = time.time()
    for k in range(steps):
        L = 0
        for c in only or caps:
            full = c.pose*(1-Bt)+size*Bt; p, s = m(idc, full, c.ex, wt['skin'] > 0); p, j = p[0], s[0, :, :3]
            L = L+((j[c.jid]-c.jt)**2).sum(1).clamp(max=400).mean()*wt['joint']*(0 if c.known else 1)+(prior*(full[0]*(1-Bt))**2).sum()*wt['prior']+20*(torch.relu(full[0][li]-hi)**2+torch.relu(lo-full[0][li])**2).sum()
            if not c.known: L = L+(c.ex**2).sum()*.05
            if wt['skin'] > 0:
                L = L+(torch.relu(c.mk.get('sole', 1.8)-p[foot, 1])**2).mean()*4         # nobody stands below the sole
                N = vn(p)
                if k % near == 0: c.near(p.detach().numpy(), N.detach().numpy())
                for q, i in c.ix.items():
                    a = c.at[q]; d = ((a-p[i])*N[i]).sum(1); far = (a-p[i]).norm(dim=1)
                    if q in ('face', 'neck', 'skin'): L = L+G[q]*wt['skin']*(torch.nn.functional.huber_loss(d, d*0, delta=.8)+.04*(far.clamp(max=6)**2).mean())
                    elif q == 'shoe': L = L+G[q]*wt['skin']*((d-1.2)**2).clamp(max=20).mean()
                    else:           # cloth lies outside; how closely it follows is told per capture
                        gap, pull = c.mk.get('cloth', {}).get(q, [.35, .3]); L = L+G[q]*wt['skin']*((torch.relu(gap-d)**2).clamp(max=60).mean()*3+(torch.relu(d-gap).clamp(max=5)*pull).mean())
        p, s = m(idc, size*Bt, torch.zeros(1, 72), False); p, s = p[0], s[0]; vol = volume(p); tall = p[:, 1].max()-p[:, 1].min(); h = p[hd]-s[hj, :3]-head0
        L = L+wt['vol']*((vol-WHO['weight']/WHO['density'])/WHO['weight']*100)**2*.05+wt['vol']*(tall-WHO['height'])**2*.15+(idc**2).sum()*wt['id']+(prior*(size[0]*Bt)**2).sum()*wt['size']+wt['head']*(h**2).sum(1).mean()*20
        o.zero_grad(); L.backward(); o.step(); sch.step()
    print('loss %.2f  %.1f litres, %.1f cm, head within %.2f mm (median)' % (float(L), float(vol), float(tall), 10*float(h.norm(dim=1).median())), round(time.time()-t0), 's', flush=True)


n = .3 if QUICK else 1; new = [c for c in caps if not c.known]; W = dict(joint=1., prior=1., skin=0., vol=0., id=.01, size=.2, head=1.)
if not WARM: fit(int(250*n), .06, [c.pose for c in new], W, only=new)
if not WARM: fit(int(120*n), .03, [c.pose for c in new], {**W, 'joint': .3, 'skin': .5}, only=new)
if not WARM: fit(int(200*n), .015, [idc, size]+[c.pose for c in caps]+[c.ex for c in new], {**W, 'joint': .01, 'prior': .4, 'skin': 1., 'vol': 1., 'size': .05})
fit(int(260*n), .008, [idc, size]+[c.pose for c in caps]+[c.ex for c in new], {**W, 'joint': 0, 'prior': .3, 'skin': 1., 'vol': 1., 'size': .03, 'id': .004})
import gl
with torch.no_grad():
    rest, rs = m(idc, size*Bt, torch.zeros(1, 72), False)
    for c in caps:
        full = c.pose*(1-Bt)+size*Bt; p, s = m(idc, full, c.ex, True); P = p[0].numpy(); N = vn(p[0]).numpy(); c.near(P, N)
        print(c.key, '  '.join('%s %.1f/%.1f/%.1f' % (q, *(10*np.quantile(((c.v[c.sets[q]]-P[i])*N[i]).sum(1), [.05, .5, .95]))) for q, i in c.ix.items()), ' (mm outside the body: 5th, middle, 95th)')
        np.savez(ROOT+c.key+'/person.npz', P=P/100, F=F, part=part, dom=dom, pose=full.numpy(), idc=idc.numpy(), ex=c.ex.numpy(), state=s[0].numpy(), rstate=rs[0].numpy(), rest=rest[0].numpy()/100)
        v, f, _, _ = load(c.key, c.mk['stem']); lab = np.load(ROOT+c.key+'/labels.npy'); a = gl.mesh(v, f, c=np.array([[.9, .65, .5], [.4, .25, .15], [.85, .85, .9], [.3, .45, .8], [.4, .8, .5], [1, 0, 1]])[lab]); b = gl.mesh(P/100, F); mid = (v.min(0)+v.max(0))/2
        gl.sheet([gl.draw([x], y, (mid[0], .92, mid[2]), .96, (520, 1000)) for y in (0, 1.57, 3.14) for x in (a, b)], f'person_{c.key}.png')
