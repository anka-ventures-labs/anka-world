"""A body against a sheet of design targets: python targets.py NAME ID [cast.json]

Reads the numbers of $ATUM_HUMANS/pictures/cast.json, measures NAME/rest.npz the way the sheet defines them, and prints
target, body and difference. The body stands barefoot without hair.
"""
import json, sys
import numpy as np
from scipy.spatial import cKDTree
import tape
from scan import ROOT
from rig import NAMES

_fork = None


def sheet(ID, path=None):
    return next(c for c in json.load(open(path or ROOT+'pictures/cast.json'))['characters'] if c['id'] == ID)['targets']


def wanted(how, path=None):
    """The sheet of somebody, but for what NAME.json says `instead`: where pictures and sheet disagree, the pictures are who they are. It may also ask for what no sheet has, `shoulder_joints_cm`, how far the joints of the upper arms are apart, and `forearm_cm`, its thickest girth."""
    return {**sheet(how['sheet'], path), **how.get('instead', {})}


def fork():
    """The point between the legs, the same on every body: found once on the shared mesh as it stands with its legs apart. On a body whose thighs touch, the lowest point of the middle is somewhere else."""
    global _fork
    if _fork is None: q = np.load('mhr/assets/lod1.npz')['base_shape']/100.; low = q[:, 1].min(); m = np.where((np.abs(q[:, 0]) < .003) & (q[:, 1]-low > .5) & (q[:, 1]-low < 1.1))[0]; _fork = int(m[q[m, 1].argmin()])
    return _fork


def lines(X, F, part, J):
    """Where each tape of the sheet goes: name -> edges and how far along each. X stands on y = 0."""
    at = lambda n: J[NAMES.index(n)]; up = np.array([0, 1., 0]); has = lambda *p: np.isin(part, p)[F].all(1); size = lambda l: float(tape.girth(X, l)); flat = lambda f, y: tape.outline(X, f, np.array([0, y, 0]), up)
    best = lambda f, ys, pick: pick([l for l in (flat(f, y) for y in ys) if l], key=size); trunk, low = F[has('trunk')], F[has('trunk', 'leg')]; fork_ = float(X[fork(), 1]); arm = at('LeftUpperArm')[1]
    side = X[F][..., 0]; leg = F[has('leg', 'trunk') & (side > .002).all(1)]; shin = F[has('leg', 'foot') & (side > 0).all(1)]; hips = at('Hips')[1]
    out = {'chest_cm': best(trunk, np.linspace(arm-.14, arm-.075, 10), max)}; ch = out['chest_cm']; y = float((X[ch[0][:, 0], 1]).mean())
    out['rib_cm'] = flat(trunk, y-.075); out['waist_cm'] = best(trunk, np.linspace(hips+.04, y-.10, 24), min); out['hip_cm'] = best(low, np.linspace(fork_+.02, hips+.03, 16), max); out['thigh_cm'] = best(leg, np.linspace(fork_-.06, fork_-.02, 5), max)
    foot, knee = at('LeftFoot')[1], at('LeftLowerLeg')[1]; out['calf_cm'] = best(shin, np.linspace(foot+.12, knee-.05, 18), max); out['ankle_cm'] = best(shin, np.linspace(foot+.02, foot+.14, 12), min)
    n, h = at('Neck'), at('Head'); w = (h-n)/np.linalg.norm(h-n); out['neck_cm'] = min((l for l in (tape.outline(X, F[has('neck', 'trunk', 'head') & (np.abs(side) < .095).all(1)], n+(h-n)*k, w) for k in np.linspace(.35, .75, 7)) if l), key=size)
    along = lambda a, b, ks, pick: (lambda w: pick((l for l in (tape.outline(X, F[has('arm', 'hand') & (side > .1).all(1)], a+(b-a)*k, w) for k in ks) if l), key=size))((b-a)/np.linalg.norm(b-a))
    out['forearm_cm'] = along(at('LeftLowerArm'), at('LeftHand'), np.linspace(.12, .40, 7), max); out['biceps_cm'] = along(at('LeftUpperArm'), at('LeftLowerArm'), np.linspace(.42, .72, 8), max); out['wrist_cm'] = along(at('LeftLowerArm'), at('LeftHand'), np.linspace(.86, .97, 6), min)
    skull = F[has('head')]; eye = (at('LeftEye')[1]+at('RightEye')[1])/2; ear = X[(part == 'head') & (np.abs(X[:, 0]) > np.abs(X[part == 'head'][:, 0]).max()-.012)]; keep = ~np.isin(np.arange(len(X)), np.where((np.abs(X[:, 0]) > .066) & (np.abs(X[:, 1]-ear[:, 1].mean()) < .045) & (np.abs(X[:, 2]-ear[:, 2].mean()) < .035))[0]); out['head_cm'] = best(skull[keep[skull].all(1)], np.linspace(eye+.022, eye+.05, 8), max)
    return out, fork_


def read(X, F, part, J, tips):
    ln, fork = lines(X, F, part, J); at = lambda n: J[NAMES.index(n)]; got = {k: float(tape.girth(X, l))*100 for k, l in ln.items()}; far = lambda *n: sum(np.linalg.norm(at(a)-at(b)) for a, b in zip(n, n[1:]))*100; z = X[(part == 'foot') & (X[:, 0] > 0), 2]
    got.update(height_cm=np.ptp(X[:, 1])*100, inseam_cm=fork*100, foot_cm=np.ptp(z)*100, arm_cm=far('LeftUpperArm', 'LeftLowerArm', 'LeftHand')+1.5, ipd_mm=np.linalg.norm(at('LeftEye')-at('RightEye'))*1000,
               hand_cm=far('LeftHand', 'LeftMiddleProximal', 'LeftMiddleIntermediate', 'LeftMiddleDistal')+np.linalg.norm(at('LeftMiddleDistal')-tips['LeftMiddle'])*100, mass_kg=abs(np.einsum('ij,ij->i', X[F[:, 0]], np.cross(X[F[:, 1]], X[F[:, 2]])).sum())/6*1000); return got


if __name__ == '__main__':
    R = np.load(ROOT+sys.argv[1]+'/rest.npz', allow_pickle=True); want = sheet(sys.argv[2], *sys.argv[3:]); take = lambda X: read(X.astype(float), R['F'].astype(np.int64), R['part'], R['J'].astype(float), dict(zip(R['tip_names'], R['tips'])))
    body = take(R['X_true'] if 'X_true' in R else R['X']); drawn = take(R['X'])          # supple.py moves the points of the rest pose so that arms hang and hips bend rightly
    print('%-12s %8s %8s %8s   %s' % ('', 'target', 'body', 'off by', 'as drawn at rest, after supple.py' if 'X_true' in R else ''))
    j = R['J']; print('shoulder joints %.1f cm apart' % (100*np.linalg.norm(j[NAMES.index('LeftUpperArm')]-j[NAMES.index('RightUpperArm')])))
    for k, v in want.items():
        if k in body: print('%-12s %8.1f %8.1f %+8.1f   %s' % (k, v, body[k], body[k]-v, '%+.1f' % (drawn[k]-v) if 'X_true' in R else ''))
        elif k != 'age_years': print('%-12s %8.1f   not measured' % (k, v))
