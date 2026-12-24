"""Skinning that agrees with the body model: python supple.py NAME

MHR corrects the skin for every pose (a shoulder flattens when the arm hangs,
a buttock fills when the hip bends). A game skins plainly, which was up to
35 mm wrong. Here the weights, at most four bones each, and to a lesser degree
the rest place of each point are chosen so that plain skinning comes closest to
the corrected body over the poses people are seen in, most of all with the
arms hanging. Head, hands and feet stay as they are.

Changes X and B in NAME/rest.npz, and keeps what was there as X_true and B_true.
"""
import sys
from scan import *
import torch
from mhr import MHR
from rig import *
from fit import simplex, blend_weights
NAME = sys.argv[1]; WHO = settings(NAME); T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32); PN = list(MHR_PARAMETERS); at = PN.index
R = dict(np.load(ROOT+NAME+'/rest.npz', allow_pickle=True)); X0, B0 = R.get('X_true', R['X']), R.get('B_true', R['B']); F, part, J = R['F'], R['part'], R['J']
W = np.load(ROOT+WHO.get('captures', [NAME])[0]+'/person.npz', allow_pickle=True); keep = np.array([any(k in n for k in ('scale', 'length', 'width')) for n in PN]); m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); base = (W['pose']*keep)[0]
rng = np.random.default_rng(4)


def poses(n):
    """Everyday poses in the model's own numbers: (parameter, value) for both sides, and how much each counts."""
    P, w = [], []
    for k in range(n):
        p = base.copy(); hang = k % 5 < 3; put = lambda name, v: p.__setitem__(at(name), v)
        for s in 'lr':
            up = rng.uniform(-.95, -.55) if hang else rng.uniform(-.8, .9)
            put(f'{s}_uparm_ry', up); put(f'{s}_uparm_rz', rng.normal(0, .25 if hang else .6)); put(f'{s}_uparm_twist', rng.normal(0, .3)); put(f'{s}_clavicle_ry', rng.normal(-.03 if hang else max(up, 0)*.25, .06)); put(f'{s}_clavicle_rz', rng.normal(0, .07))
            put(f'{s}_lowarm_twist', rng.normal(0, .4))
            sit = k % 4 == 3; put(f'{s}_upleg_rz', rng.normal(0, .3)); put(f'{s}_upleg_ry', rng.normal(0, .08)); BEND[s] and put(BEND[s][0], rng.uniform(1.1, 1.7)*BEND[s][1] if sit else rng.uniform(0, .5)*BEND[s][1])
            HIP[s] and put(HIP[s][0], rng.uniform(1.2, 1.6)*HIP[s][1] if sit else rng.normal(0, .3))
            ELBOW[s] and put(ELBOW[s][0], (rng.uniform(.05, .5) if hang else rng.uniform(.2, 1.9))*ELBOW[s][1])
        for q in ('spine_lean0', 'spine_lean1', 'spine_bend0', 'spine_bend1', 'spine_twist0', 'spine_twist1'): put(q, rng.normal(0, .08))
        P.append(p); w.append(1.5 if hang else 1.)
    return np.array(P), np.array(w)


def run(p, fix=True):
    with torch.no_grad(): x, s = m(T(np.tile(W['idc'], (len(p), 1))), T(p), torch.zeros(len(p), 72), fix)
    return x.numpy().astype(float)/100, s.numpy().astype(float)


# which parameter bends what, and which way: found by trying, not by name
rest, s0 = run(base[None], False); s0 = s0[0]; go = lambda n, v, joint: (lambda p: run(p[None], False)[1][0][MHR_NAMES.index(joint), :3]-s0[MHR_NAMES.index(joint), :3])(np.where(np.arange(204) == at(n), base+v, base))
BEND, HIP, ELBOW = {}, {}, {}
for s in 'lr':
    names = [n for n in PN if n.startswith(s+'_') and not any(q in n for q in ('scale', 'length', 'width'))]
    best = lambda cand, joint, want: max(((n, sg, float(go(n, .5*sg, joint)@want)) for n in cand for sg in (1, -1)), key=lambda x: x[2])
    knee = best([n for n in names if 'knee' in n or 'lowleg' in n], s+'_foot', np.array([0, .3, -1.])); hip = best([n for n in names if 'upleg' in n], s+'_lowleg', np.array([0, .3, 1.])); elbow = best([n for n in names if 'elbow' in n], s+'_wrist', np.array([0, .3, 1.]))
    BEND[s], HIP[s], ELBOW[s] = knee[:2] if knee[2] > 1 else None, hip[:2] if hip[2] > 1 else None, elbow[:2] if elbow[2] > 1 else None
print('knee', BEND, 'hip', HIP, 'elbow', ELBOW)

P, count = poses(90); X, S = [], []
for i in range(0, len(P), 15): x, s = run(P[i:i+15]); X.append(x); S.append(s)
X, S = np.concatenate(X), np.concatenate(S); M = np.stack([moves(s0, s)[ON] for s in S])        # poses, bones, 3, 4: from the model's own rest
# the shared body stands on the floor and has the captured neck: the same correction goes onto it as an offset
off = X0-rest[0]; drop = np.array([0, J[0, 1]-s0[ON[0], 1]/100, 0]); free = np.where(np.isin(part, ['trunk', 'arm', 'leg']) | ((part == 'neck') & (X0[:, 1] < J[NAMES.index('Neck')][1]+.04)))[0]
Xm = rest[0]; A = adjacency(F, len(Xm)); near = B0.copy()
for _ in range(4): near = .5*near+.5*(A@near)/np.asarray(A.sum(1))
C = np.argsort(-near[free], 1)[:, :7]; n = len(free); Q = X[:, free]        # target


def error(x, B): return np.linalg.norm(np.einsum('kvab,vb->kva', np.einsum('vj,kjab->kvab', B[free], M), np.c_[x[free], np.ones(n)])-Q, axis=2)*1000


def whole(C, w): B = B0.copy(); B[free] = 0; np.put_along_axis(z := np.zeros((n, B.shape[1])), C, w, 1); B[free] = z; return B


def even(B, k=1):
    for _ in range(k): z = .6*B+.4*(A@B)/np.asarray(A.sum(1)); B = np.where(np.isin(np.arange(len(B)), free)[:, None], z, B)
    return B


x = Xm.copy(); e0 = error(x, B0); w = np.take_along_axis(B0[free], C, 1); w = simplex(w); lam = float(os.environ.get('LAM', .02))
for turn_ in range(3):
    B = even(whole(C, blend_weights(x[free], M, Q, C, w, count))); C = np.argsort(-B[free], 1)[:, :7]; w = simplex(np.take_along_axis(B[free], C, 1))
    K = np.einsum('vj,kjab->kvab', B[free], M); Rk, tk = K[..., :3], K[..., 3]; c = (count/count.sum())[:, None, None]
    H = (np.einsum('kvba,kvbc->kvac', Rk, Rk)*c[..., None]).sum(0)+np.eye(3)*lam; g = (np.einsum('kvba,kvb->kva', Rk, Q-tk)*c).sum(0)+lam*Xm[free]; d = np.linalg.solve(H, g[..., None])[..., 0]-Xm[free]; D = np.zeros_like(Xm); D[free] = d
    for _ in range(2): D = np.where(np.isin(np.arange(len(D)), free)[:, None], .5*D+.5*(A@D)/np.asarray(A.sum(1)), D)
    x = Xm+D
C = np.argsort(-B[free], 1)[:, :4]; w = np.take_along_axis(B[free], C, 1); w /= w.sum(1, keepdims=True); w = blend_weights(x[free], M, Q, C, w, count, 200); B = whole(C, w); e1 = error(x, B); hang = np.arange(len(P)) % 5 < 3
for who, k in (('arms', part[free] == 'arm'), ('trunk', part[free] == 'trunk'), ('legs', part[free] == 'leg'), ('shoulders, arms hanging', None)):
    if k is None: k = np.isin(part[free], ['arm', 'trunk']) & (Xm[free][:, 1] > J[NAMES.index('UpperChest')][1]) & (np.abs(Xm[free][:, 0]) > .08); e0, e1 = e0[hang], e1[hang]
    print(NAME, who, 'mm off the corrected body, median / 95th / worst: before %.1f / %.1f / %.1f, now %.1f / %.1f / %.1f' % (*np.quantile(e0[:, k], [.5, .95, 1]), *np.quantile(e1[:, k], [.5, .95, 1])))
print('rest points moved mm, median %.1f, worst %.1f' % tuple(1000*np.quantile(np.linalg.norm(D[free], axis=1), [.5, 1])))
np.savez_compressed(ROOT+NAME+'/rest.npz', **{**R, 'X': X0+D, 'B': B, 'X_true': X0, 'B_true': B0})
