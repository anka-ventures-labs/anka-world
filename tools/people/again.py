"""The same person, captured again in the same clothes: python again.py KEY

KEY.json names the capture whose body is already fitted under `again`. Shape and
lengths stay as they are there, only the pose is found: joints read off a
picture first, then bare skin is matched while cloth stays outside. Writes
wrap.npz like the longer chain does, for rest.py. cloth.py then takes from this
capture what the first one did not see (`more` in the settings of a garment).
"""
import sys, time
from scan import *
import torch
from scipy.spatial import cKDTree
from mhr import MHR
KEY = sys.argv[1]; mk = settings(KEY); R = ROOT+KEY+'/'; b = dict(np.load(ROOT+mk['again']+'/wrap.npz', allow_pickle=True)); part, dom = b['part'], b['dom']
T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32); rng = np.random.default_rng(1)
rig = np.load('mhr/assets/rig.npz'); JN = [str(x) for x in rig['joint_names']]; PN = [str(x) for x in rig['parameter_names']][:204]
m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); F = m.character_torch.mesh.faces.numpy(); Ft = torch.as_tensor(F.astype(np.int64))
size = np.array([any(q in k for q in ('scale', 'length', 'width', 'flexible')) for k in PN]); finger = np.array([any(q in k for q in ('thumb', 'index', 'middle', 'ring', 'pinky')) for k in PN])
stiff = np.where(finger, .6, .15); stiff[[i for i, k in enumerate(PN) if 'uparm_r' in k or 'elbow' in k or 'upleg_r' in k or 'knee' in k]] = .02; stiff[:6] = 0; core = np.array([not any(q in k for q in ('arm', 'elbow', 'wrist', 'clav')) and not finger[i] for i, k in enumerate(PN)]); core[:6] = False; stiff[core] = 8.;  stiff = T(np.where(size, 0, stiff))
lim = rig['limit_parameter_index']; k = lim < 204; lo, hi, li = T(rig['limit_min'][k]), T(rig['limit_max'][k]), torch.as_tensor(lim[k].astype(np.int64))
idc, was = T(b['idc']), T(b['pose']); home = was[0]*T(core*1.)         # trunk and legs stay near the way the person stood before;
free = T(~size*1.); pose = torch.tensor(b['pose'].astype(np.float32), requires_grad=True); ex = T(b['ex'])         # her face is not asked for
v, f, _, _ = load(KEY, mk['stem']); n = normals(v, f); lab = np.load(R+'labels2.npy'); v = v*100.; y = v[:, 1]/100; fc = mk['face']; head = y > fc['low']
jid = [JN.index(q) for q in mk['joints']]; jt = T(list(mk['joints'].values()))*100
wrist = np.array([mk['joints'][q] for q in ('l_wrist', 'r_wrist')])*100; reach = np.min([np.linalg.norm(v-w, axis=1) for w in wrist], 0); neck = (lab == 0) & ~head & (reach > 28) & (y > mk['chest'])
def pick(k, c): i = np.where(k)[0]; return rng.choice(i, min(c, len(i)), replace=False)
sets = {'face': (pick((lab == 0) & head & (v[:, 2]/100 > fc['back']) & (reach > 25), 4000), ['head'], 5), 'neck': (pick(neck, 2000), ['neck', 'trunk'], 3), 'skin': (pick((lab == 0) & (reach < 26) & (reach > (4 if mk.get('holds') else 0)), 4000), ['hand', 'arm'], 6),
        'top': (pick(lab == 2, 9000), ['trunk', 'arm', 'neck'], 2.5), 'legs': (pick(lab == 3, 7000), ['trunk', 'leg'], 3), 'shoe': (pick(lab == 4, 2000), ['foot'], .3)}
on = {q: np.where(np.isin(part, p))[0] for q, (_, p, _) in sets.items()}


def vn(p):
    a = p[Ft]; q = torch.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0], dim=1); o = torch.zeros_like(p)
    for i in range(3): o = o.index_add(0, Ft[:, i], q)
    return o/(o.norm(dim=1, keepdim=True)+1e-9)


def near(P, N): return {q: on[q][cKDTree(np.c_[P[on[q]], N[on[q]]*3]).query(np.c_[v[i], n[i]*3], workers=2)[1]] for q, (i, _, _) in sets.items() if len(i)}


def fit(steps, lr, joint, prior, skin):
    o = torch.optim.Adam([pose], lr=lr); sch = torch.optim.lr_scheduler.CosineAnnealingLR(o, steps, lr*.03); t0 = time.time()
    for k in range(steps):
        full = pose*free+was*(1-free); p, s = m(idc, full, ex, skin > 0); p, j = p[0], s[0, :, :3]
        L = joint*((j[jid]-jt)**2).sum(1).mean()+prior*(stiff*(full[0]-home)**2).sum()+20*(torch.relu(full[0][li]-hi)**2+torch.relu(lo-full[0][li])**2).sum()
        if skin:
            N = vn(p)
            if k % 8 == 0: ix = near(p.detach().numpy(), N.detach().numpy())
            for q, i in ix.items():
                a = T(v[sets[q][0]]); d = ((a-p[i])*N[i]).sum(1); far = (a-p[i]).norm(dim=1); w = skin*sets[q][2]
                if q in ('face', 'neck', 'skin'): L = L+w*(torch.nn.functional.huber_loss(d, d*0, delta=.8)+.04*(far.clamp(max=6)**2).mean())
                elif q == 'shoe': L = L+w*((d-1.2)**2).clamp(max=20).mean()
                else: gap, pull = (.35, .3) if q == 'legs' else (.4, .08); L = L+w*((torch.relu(gap-d)**2).clamp(max=60).mean()*3+(torch.relu(d-gap).clamp(max=5)*pull).mean())
        o.zero_grad(); L.backward(); o.step(); sch.step()
    print('loss %.2f  joints %.1f cm' % (float(L), float((j[jid]-jt).norm(dim=1).mean())), round(time.time()-t0), 's', flush=True)


fit(300, .06, 1., 1., 0); fit(120, .03, .3, .8, .5); fit(240, .012, .01, .35, 1.)
import gl
with torch.no_grad():
    full = pose*free+was*(1-free); p, s = m(idc, full, ex, True); _, rs = m(idc, was*(1-free), ex*0, False); P, N = p[0].numpy(), vn(p[0]).numpy()
for q, i in near(P, N).items(): print(q, 'mm outside the body: 5th %.1f, middle %.1f, 95th %.1f' % tuple(10*np.quantile(((v[sets[q][0]]-P[i])*N[i]).sum(1), [.05, .5, .95])))
np.savez(R+'wrap.npz', X=P/100, F=F, part=part, dom=dom, pose=full.numpy(), idc=idc.numpy(), ex=ex.numpy(), state=s[0].numpy(), rstate=rs[0].numpy())
a = gl.mesh(v/100, f, c=np.array([[1, .7, .5], [.45, .2, .1], [.9, .9, .95], [.2, .4, .8], [.2, .8, .4], [1, 0, 1]])[lab]); c = gl.mesh(P/100, F)
gl.sheet([gl.draw([x], w, ((v[:, 0].min()+v[:, 0].max())/200, 1.15, .03), .52, (600, 640)) for w in (0, 1.57, 3.14, -1.57) for x in (a, c)], f'{KEY}-again.png', 4)
