"""tools/people/fit.py on made-up bodies: a sleeve moves from a thin arm to a
thick one, keeps its folds, ends up outside the skin and takes the right bones.
Needs numpy, scipy and libigl. No scan and no body model."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'people'))
from fit import clear, follow, nearest, transfer
from trimath import normals


def limb(radius, length, rows=48, around=40, start=0.):
    """A tube along y with its outside outwards."""
    y = np.linspace(start, start+length, rows); a = np.linspace(0, 2*np.pi, around, endpoint=False)
    r = radius(y) if callable(radius) else np.full(rows, radius)
    V = np.stack([np.outer(r, np.sin(a)), np.repeat(y[:, None], around, 1), np.outer(r, np.cos(a))], 2).reshape(-1, 3)
    i = np.arange(rows*around).reshape(rows, around); j = np.roll(i, -1, 1)
    F = np.vstack([np.c_[i[:-1].ravel(), j[:-1].ravel(), i[1:].ravel()], np.c_[j[:-1].ravel(), j[1:].ravel(), i[1:].ravel()]])
    out = normals(V, F)[:, [0, 2]]*V[:, [0, 2]]
    return V, F if out.sum() > 0 else F[:, ::-1]


for thick, bend in ((.065, 0.), (.04, .012)):          # a stouter wearer and one with a bulge
    slim, F = limb(.045, .6)
    wearer, _ = limb(lambda y: thick+bend*np.sin(np.pi*y/.6)**2, .6)
    joint = np.clip((slim[:, 1]-.25)/.1, 0, 1); W = np.c_[1-joint, joint]       # two bones, the joint in the middle
    sleeve, SF = limb(lambda y: .052+.004*np.sin(y*90), .4, 60, 44, .1)
    SW, sure = transfer(sleeve, SF, slim, F, W)
    assert sure.mean() > .95, sure.mean()
    want = np.clip((sleeve[:, 1]-.25)/.1, 0, 1)
    assert np.abs(SW[:, 1]-want).max() < .12, np.abs(SW[:, 1]-want).max()
    moved = follow(sleeve, W, SW, slim, wearer)
    fitted, left = clear(moved, SF, wearer, F, .003)
    d, _, _, c = nearest(fitted, wearer, F)
    radius = np.linalg.norm(fitted[:, [0, 2]], axis=1); skin = np.linalg.norm(c[:, [0, 2]], axis=1)
    assert left < 1e-4 and (radius-skin).min() > .002, (left, (radius-skin).min())
    assert (radius-skin).max() < .016, (radius-skin).max()
    fold = radius.reshape(60, 44).mean(1)-skin.reshape(60, 44).mean(1)
    assert np.ptp(fold) > .005, np.ptp(fold)                                    # the folds are still there
    # cloth pushed into the body comes out again
    sunk, left = clear(fitted-normals(fitted, SF)*.012, SF, wearer, F, .003)
    d, _, _, c = nearest(sunk, wearer, F)
    assert (np.linalg.norm(sunk[:, [0, 2]], axis=1)-np.linalg.norm(c[:, [0, 2]], axis=1)).min() > .002
print('PEOPLE TOOLS OK')
