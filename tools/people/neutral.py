"""The body everybody begins from: nobody. python neutral.py lead,grant nell,bea (men, women)

Three bodies out of the open body model alone: `base`, its mean shape, for what is the same on everybody; and `base_f` and
`base_m`, its likeliest woman and man with the average measures of a pack's sheets. The mean lies between men and women: a
woman fitted from it kept a man's chest. They stand as the people made from pictures do on average, with a ball for each
eye, and `base` has the places of the 478 points of a face. `fit` starts here, so nothing of any captured person is in who comes out.

Writes person.npz, rest.npz and head_raw.npz of each, and base/mhr_marks.npz and body.npz.
"""
import sys, shutil
from scan import *
import torch
from mhr import MHR
from rig import *


def weights():
    """How the body model itself hangs its skin on the bones: supple.py tunes them to a person, once."""
    q = np.load('mhr/assets/lod1.npz'); B = np.zeros((18439, 127)); np.add.at(B, (np.arange(len(B))[:, None], q['skin_indices'].astype(int)), q['skin_weights'].astype(float)); return B/B.sum(1, keepdims=True)@FOLD


SEX, KEYS = {'f': 2., 'm': -1.5}, ('chest_cm', 'rib_cm', 'waist_cm', 'hip_cm', 'thigh_cm', 'calf_cm', 'ankle_cm', 'neck_cm', 'biceps_cm', 'wrist_cm')          # number 1 of the model's shape goes from a man's body to a woman's, about -3 to 3; number 0 is weight


def middle(postures):
    """The posture halfway between several."""
    return np.median(np.stack(postures), 0).astype(np.float32)


def likely(m, F, part, sheets, sex):
    """Shape and bone lengths of the likeliest woman or man with the average measures of `sheets`. Tapes alone do not say whose body it
    is: a slim man meets a woman's. So that number is given, and of all bodies that meet the tapes the one with the smallest others is taken."""
    import targets; t = {k: float(np.mean([q[k] for q in sheets])) for k in KEYS+('height_cm', 'inseam_cm', 'arm_cm', 'shoulder_cm')}; long = torch.tensor([any(k in n for k in ('scale', 'length', 'width')) for n in MHR_PARAMETERS]).float()
    at = torch.zeros(1, 45); at[0, 1] = sex; idc, s = at.clone().requires_grad_(True), torch.zeros(1, 204, requires_grad=True); names = list(MHR_PARAMETERS); twin = [names.index(q) if (q := n.replace('l_', 'r_', 1) if n.startswith('l_') else n.replace('r_', 'l_', 1) if n.startswith('r_') else n.replace('scale_l_', 'scale_r_') if 'scale_l_' in n else n.replace('scale_r_', 'scale_l_')) in names else i for i, n in enumerate(names)]
    o = torch.optim.Adam([{'params': [idc], 'lr': .06}, {'params': [s], 'lr': .005}])
    for k in range(200):
        q = s*long; q = (q+q[:, twin])/2; p, j = m(idc, q, torch.zeros(1, 72), False); p, j = p[0]/100, j[0, ON, :3]/100; low = p[:, 1].min(); d = torch.stack([low*0, low, low*0]); p, j = p-d, j-d
        if k % 50 == 0:
            with torch.no_grad(): tapes = targets.lines(p.numpy().astype(float), F, part, j.numpy().astype(float))[0]; fork = targets.fork()
        far = lambda *n: sum((j[NAMES.index(a)]-j[NAMES.index(b)]).norm() for a, b in zip(n, n[1:]))*100; g = {n: targets.tape.girth(p, tapes[n])*100 for n in KEYS if n in tapes}
        L = sum((g[n]-t[n])**2 for n in g)/4+(p[:, 1].max()*100-t['height_cm'])**2+(p[fork, 1]*100-t['inseam_cm'])**2+(far('LeftUpperArm', 'LeftLowerArm', 'LeftHand')+1.5-t['arm_cm'])**2+(far('LeftUpperArm', 'RightUpperArm')+2.-t['shoulder_cm'])**2+((idc-at)**2*(1+50*(torch.arange(45) == 1))).sum()+40*(q**2).sum(); o.zero_grad(); L.backward(); o.step()
    print('likeliest', {-1: 'man', 1: 'woman'}[int(np.sign(sex))], 'off by cm:', {n[:-3]: round(float(v)-t[n], 1) for n, v in g.items()}); return idc.detach().numpy(), q.detach().numpy()


def begun(name, m, idc, scales, posture, some, r):
    """Writes ROOT/name: person.npz as fit() leaves one, and rest.npz. `some` and `r` are anybody's, for the mesh and the ball of an eye."""
    O = ROOT+name+'/'; os.makedirs(O, exist_ok=True); T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32); none = torch.zeros(1, 72); pose = np.where(long_(), scales, posture).astype(np.float32); F, part = some['F'], some['part']
    with torch.no_grad(): p, st = m(T(idc), T(pose), none, False); rest, rs = m(T(idc), T(scales), none, False)
    P, X = p[0].numpy()/100, rest[0].numpy().astype(float)/100; np.savez(O+'person.npz', P=P, F=F, part=part, pose=pose, posture=pose, idc=idc, ex=np.zeros((1, 72), np.float32), state=st[0].numpy(), rstate=rs[0].numpy(), rest=X, size=some['size'], neck=some['neck'])
    J = rs[0].numpy().astype(float)[ON, :3]/100; tips = np.array([rs[0].numpy()[ix(v), :3]/100 for v in TIPS.values()]); low = X[:, 1].min(); eyes = {k: v for k, v in r.items() if k.startswith('eye_')}
    for q in (X, J, tips): q[:, 1] -= low
    for s, n in (('l', 'LeftEye'), ('r', 'RightEye')): eyes[f'eye_{s}/V'] = eyes[f'eye_{s}/V']+J[NAMES.index(n)]-r['J'][NAMES.index(n)]
    np.savez_compressed(O+'rest.npz', X=X, F=F, part=part, B=weights(), J=J, names=NAMES, parents=PARENT, tips=tips, tip_names=list(TIPS), **eyes); return P


def long_(): return np.array([any(k in n for k in ('scale', 'length', 'width')) for n in MHR_PARAMETERS])


if __name__ == '__main__':
    who = {'m': sys.argv[1].split(','), 'f': sys.argv[2].split(',')}; own = {n: dict(np.load(ROOT+n+'/person.npz', allow_pickle=True)) for q in who.values() for n in q}; some = next(iter(own.values())); r = dict(np.load(ROOT+who['m'][0]+'/rest.npz', allow_pickle=True)); m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1)
    cast = {c['id'].split('-', 1)[-1].lower(): c['targets'] for c in json.load(open(ROOT+'pictures/cast.json'))['characters']}; none = np.zeros((1, 204), np.float32)
    P = begun('base', m, np.zeros((1, 45), np.float32), none, middle([p['posture'] for p in own.values()]), some, r); F, part = some['F'].astype(np.int64), some['part']; O = ROOT+'base/'; np.savez(O+'body.npz', P=P, F=F, part=part)
    for box, names in who.items(): idc, scales = likely(m, F, part, [cast[n] for n in names], SEX[box]); begun('base_'+box, m, idc, scales, middle([own[n]['posture'] for n in names]), some, r)
    for box in ('', '_m', '_f'): shutil.copy(ROOT+who['m'][0]+'/head_raw.npz', ROOT+'base'+box+'/head_raw.npz')
    import marks, gl, igl
    B = marks.find([gl.mesh(P, F, c=np.tile([.87, .68, .58], (len(P), 1)), lit=.7)], P, F, P[part == 'head'].mean(0)+[0, -.01, 0], save='o2.png'); ok = ~np.isnan(B[:, 0]); _, fi, c = igl.point_mesh_squared_distance(B[ok].astype(float), P.astype(float), F)[:3]; np.savez(O+'mhr_marks.npz', ok=ok, face=fi, point=c); print('base: %d of 478 points of the face' % ok.sum())
