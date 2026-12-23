"""Bring one captured body into the shared rest pose. python rest.py KEY

Writes rest.npz: X, B (weights), J (bone positions) and M, the 3 x 4 moves
that carry a rest-pose point to where it was captured. Clothes and hair are
built in the rest pose with the same moves, see cloth.py and cards.py.
"""
import sys
from scan import *
import gl, torch
from mhr import MHR
from rig import *
KEY = sys.argv[1]; R = ROOT+KEY+'/'
W = dict(np.load(R+'wrap.npz', allow_pickle=True)); X, F, part = W['X'].astype(float), W['F'], W['part']
q = np.load('mhr/assets/lod1.npz')
B = np.zeros((len(X), 127)); np.add.at(B, (np.arange(len(X))[:, None], q['skin_indices'].astype(int)), q['skin_weights'].astype(float))
B = B/B.sum(1, keepdims=True)@FOLD

# the neutral pose at this person's lengths: every rotation is zero, lengths and widths stay
T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)
keep = np.array([any(k in n for k in ('scale', 'length', 'width')) for n in MHR_PARAMETERS])
model = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1)
with torch.no_grad():
    still, state = model(T(W['idc']), T(W['pose']*keep), T(W['ex']), False)
    posed, was = model(T(W['idc']), T(W['pose']), T(W['ex']), True)
still, state, posed, was = (a[0].numpy().astype(float) for a in (still, state, posed, was))
M = moves(state, was)[ON]
check, A = pose(still/100, B, M)
print('bones against MHR, mm: median %.2f, worst %.1f' % tuple(np.quantile(np.linalg.norm(check-posed/100, axis=1)*1000, [.5, 1])))
Xr = still/100+np.einsum('vab,vb->va', np.linalg.inv(A), X-posed/100)
J = state[ON, :3]/100

out = {}
E = np.load(R+'eyes.npz') if os.path.exists(R+'eyes.npz') else None
if E is not None:
    for s, name in (('l', 'LeftEye'), ('r', 'RightEye')):
        b = NAMES.index(name); w = np.zeros((1, len(NAMES))); w[0, b] = 1
        J[b] = unpose(E['c_'+s][None], w, M)[0][0]
        V, inv = unpose(E['V_'+s], np.repeat(w, len(E['V_'+s]), 0), M)
        out.update({f'eye_{s}/V': V, f'eye_{s}/F': E['F_'+s], f'eye_{s}/uv': E['uv_'+s], f'eye_{s}/N': turn(E['N_'+s], inv), f'eye_{s}/W': np.repeat(w, len(V), 0)})
    # the lids rest on the ball
    caps = np.load('data/mhr_eyes.npz')
    for s in 'lr':
        c = J[NAMES.index({'l': 'LeftEye', 'r': 'RightEye'}[s])]
        near = np.where(np.linalg.norm(Xr-c, axis=1) < .03)[0]; d = Xr[near]-c; r = np.linalg.norm(d, axis=1); low = .01245
        k = (r < low) & (d[:, 2] > 0); Xr[near[k]] = c+d[k]/r[k, None]*low

# the bare sole is y = 0; shoes say how much they lift
low = Xr[:, 1].min()
Xr[:, 1] -= low; J[:, 1] -= low
M[..., 3] += M[..., 1]*low
for k in out:
    if k.endswith('/V'): out[k][:, 1] -= low
tips = [state[ix(v), :3]/100-[0, low, 0] for v in TIPS.values()]
np.savez_compressed(R+'rest.npz', X=Xr, F=F, part=part, B=B, J=J, M=M, names=NAMES, parents=PARENT, tips=np.array(tips), tip_names=list(TIPS), **out)
print('height %.3f, hips %.3f' % (Xr[:, 1].max(), J[0, 1]))
back = pose(Xr, B, M)[0]
print('round trip mm', np.quantile(np.linalg.norm(back-X, axis=1)*1000, [.5, .99]).round(2))
