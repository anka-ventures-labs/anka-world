"""The shared body of a person: python shape.py NAME

person.py measured the body on every capture. This carries it to the shared
rest pose and puts today's head on it, moved as a whole with the head's bone,
so that hair, eyes, lashes and the face texture still fit. The neck runs
smoothly from one to the other.

Reads KEY/person.npz and KEY/rest.npz of the first capture (the body its
clothes and hair were built on, which stays as it is). Writes NAME/rest.npz, and
KEY/rest.npz and wrap.npz for the captures that have none, so that cloth.py can
work on them.
"""
import sys, shutil, subprocess
from scan import *
import torch, scipy.sparse as sp, scipy.sparse.linalg as sl
from mhr import MHR
from rig import *
NAME = sys.argv[1]; WHO = settings(NAME); first, *others = WHO['captures']; O = ROOT+NAME+'/'; os.makedirs(O, exist_ok=True)
for key in others:
    p = dict(np.load(ROOT+key+'/person.npz', allow_pickle=True)); np.savez(ROOT+key+'/wrap.npz', X=p['P'], **{k: p[k] for k in ('F', 'part', 'dom', 'state', 'rstate', 'pose', 'idc', 'ex')})
    subprocess.run([sys.executable, '-W', 'ignore', HERE+'/rest.py', key], check=True)
old = dict(np.load(ROOT+first+'/rest.npz', allow_pickle=True)); W = np.load(ROOT+first+'/person.npz', allow_pickle=True); T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)
keep = np.array([any(k in n for k in ('scale', 'length', 'width')) for n in MHR_PARAMETERS]); m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1)
with torch.no_grad(): still, state = m(T(W['idc']), T(W['pose']*keep), torch.zeros(1, 72), False)
X, J = still[0].numpy().astype(float)/100, state[0].numpy().astype(float)[ON, :3]/100; F, part = old['F'], old['part']; at = lambda j, n: j[NAMES.index(n)]
go = at(J, 'Head')-at(old['J'], 'Head'); D = old['X']+go-X
print('head: today\'s against the new fit, mm median %.2f, 95th %.2f' % tuple(1000*np.quantile(np.linalg.norm(D[part == 'head'], axis=1), [.5, .95])))
base, top = at(J, 'Neck')[1], at(J, 'Head')[1]; fixed = (part == 'head') | (np.isin(part, ['neck']) & (X[:, 1] > top-.005)); free = ~fixed & np.isin(part, ['neck', 'trunk']) & (X[:, 1] > base-.03); free |= (part == 'neck') & ~fixed
A = adjacency(F, len(X)); L = sp.identity(len(X))-sp.diags(1/np.asarray(A.sum(1)).ravel())@A; Q = (L.T@L).tocsc()
hold = np.where(free, 1e-9, 1e4); D[~fixed & ~free] = 0; D = sl.splu((sp.diags(hold)+Q).tocsc()).solve(hold[:, None]*np.where(free[:, None], 0, D)); X = X+D
for n in ('LeftEye', 'RightEye'): J[NAMES.index(n)] = at(old['J'], n)+go
tips = np.array([state[0].numpy()[ix(v), :3]/100 for v in TIPS.values()]); low = X[:, 1].min(); X[:, 1] -= low; J[:, 1] -= low; tips[:, 1] -= low; go = go-[0, low, 0]
eyes = {k: v+go if k.endswith('/V') else v for k, v in old.items() if k.startswith('eye_')}
np.savez_compressed(O+'rest.npz', X=X, F=F, part=part, B=old['B'], J=J, names=NAMES, parents=PARENT, tips=tips, tip_names=list(TIPS), **eyes)
for f in ('wrap.npz', 'head_raw.npz'): shutil.copy(ROOT+first+'/'+f, O+f)
os.makedirs(O+'out', exist_ok=True)
for f in os.listdir(ROOT+first+'/out'):          # skin, eyes and lashes; hair and clothes stay with the capture
    if f.startswith(('head_', 'eye_', 'lash_', 'body_')): shutil.copy(ROOT+first+'/out/'+f, O+'out/'+f)
v = lambda x: abs(np.einsum('ij,ij->i', x[F[:, 0]], np.cross(x[F[:, 1]], x[F[:, 2]])).sum()/6)*1000
print('%s: %.1f litres and %.3f m, was %.1f and %.3f' % (NAME, v(X), np.ptp(X[:, 1]), v(old['X']), np.ptp(old['X'][:, 1])))
if __name__ == '__main__':
    import gl
    a, b = (gl.mesh(x, F) for x in (old['X'], X)); gl.sheet([gl.draw([q], y, (0, .92, 0), .96, (620, 1000)) for y in (0, 1.57, 3.14) for q in (a, b)], f'shape_{NAME}.png')
