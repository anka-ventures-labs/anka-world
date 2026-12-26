"""How somebody holds themselves: python bearing.py NAME

Clips come from a few people, and with their steps everybody else gets their round back and their raised shoulders. In the pictures of the whole
body a person stands their own way. This reads it off the body as `fit` stood it into them: which way each part of the trunk, the neck and the
collarbones point. Writes NAME/bearing.json; library.py packs it, and actor.gd holds the person so, whatever clip plays on top of it.
"""
import json
import sys
import numpy as np

TIPS = {'Spine': 'Chest', 'Chest': 'UpperChest', 'UpperChest': 'Neck', 'Neck': 'Head', 'LeftShoulder': 'LeftUpperArm', 'RightShoulder': 'RightUpperArm'}


def carried(X, P, j, wide=.06, n=160):
    """Where a joint of the resting body X is in the posed one P: it goes with the skin round it."""
    d = np.linalg.norm(X-j, axis=1); k = np.argsort(d)[:n]; w = np.exp(-(d[k]/wide)**2)+1e-6; a, b = (np.average(q[k], axis=0, weights=w) for q in (X, P)); U, _, Vt = np.linalg.svd(((P[k]-b)*w[:, None]).T@(X[k]-a)); return b+U@np.diag([1, 1, np.sign(np.linalg.det(U@Vt))])@Vt@(j-a)


def likely(q, middle=6., share=.5):
    """Where no face was found the neck counts half: an outline alone shows little of how it leans. The other half is what is usual, in degrees forward. With a face it counts whole."""
    a = np.radians(share*np.degrees(np.arctan2(q['Neck'][2], q['Neck'][1]))+(1-share)*middle); return {**q, 'Neck': [0., round(float(np.cos(a)), 5), round(float(np.sin(a)), 5)]}


def ways(at):
    """joint -> place, and out of it bone -> direction, the same for left and right, the trunk upright from side to side."""
    out = {}
    for b, t in TIPS.items():
        v = np.array(at[t], float)-at[b]
        if b.startswith(('Left', 'Right')): o = ('Right' if b[0] == 'L' else 'Left')+b[4 if b[0] == 'L' else 5:]; v = (v/np.linalg.norm(v)+(np.array(at[TIPS[o]], float)-at[o])/np.linalg.norm(np.array(at[TIPS[o]], float)-at[o])*[-1, 1, 1])/2
        else: v = v*[0, 1, 1]
        out[b] = (v/np.linalg.norm(v)).round(5).tolist()
    return out


def looks(r):
    """Which way a face looks up or down: `r` turns the resting head as the picture of the face has it."""
    v = np.asarray(r, float)@[0, 0, 1.]; v = v*[0, 1, 1]; return (v/np.linalg.norm(v)).round(5).tolist()


if __name__ == '__main__':
    from outfit import Scene, ROOT, NAMES
    NAME = sys.argv[1]; s = Scene(NAME, 'suit'); J = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True)['J']; at = {n: carried(s.X, s.P, J[NAMES.index(n)]) for n in {*TIPS, *TIPS.values()}}; from picture import face_in; seen = face_in(s.rgb[..., ::-1]/255, s.masks[0]) is not None; q = likely(ways(at), share=1. if seen else .5); q['Head'] = looks(np.load(ROOT+NAME+'/face_fit.npz')['r0']); json.dump(q, open(ROOT+NAME+'/bearing.json', 'w')); rest = ways({n: J[NAMES.index(n)] for n in at})
    lean = lambda v: np.degrees(np.arctan2(v[2], v[1])); print(NAME, 'bearing, degrees forward (at rest):', ', '.join('%s %.0f (%.0f)' % (b, lean(q[b]), lean(rest[b])) for b in ('Spine', 'Chest', 'UpperChest', 'Neck')), '; collarbones rise %.0f (%.0f)' % tuple(np.degrees(np.arcsin(v['LeftShoulder'][1])) for v in (q, rest)))
