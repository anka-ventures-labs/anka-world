"""The figure somebody has in their pictures, on a body that has been fitted: python figure.py NAME [off]

The body model is the middle of thousands of people, and it draws everybody towards that middle: waists come out broad, hips narrow and
busts flat, for each of the first five women by the same one or two centimetres. No girth says so, because a girth does not know where it
is broad. Here the outline itself is read at every height, from the front, the back and the side, and the trunk and thighs are moved to it.
What stands out furthest moves most, so a breastbone stays between the breasts and a spine in its hollow.

Writes NAME/figure.npz and changes NAME/rest.npz and wrap.npz. Afterwards everything has to follow that rests on the body: shell, hair, skin,
supple, clothes. Runs again on its own result without adding to it. `off` takes it away. `figure` 0 under "picture" leaves it out of `fit`.
"""
import os
import sys
import numpy as np
from scipy import ndimage as nd

ease = lambda t: np.clip(t, 0, 1)**2*(3-2*np.clip(t, 0, 1))


def moved(X, on, hs, wide, front, back, power=(1.5, 2.)):
    """Points of a trunk (y up, z to the front, the middle at x = 0) moved so that at the heights `hs` it gets broader by `wide` on each side, stands out `front` further before
    and `back` further behind, all in metres. `on`: how much each point takes part, 0 to 1."""
    k = np.nonzero(on > 0)[0]; P = X[k]; y = P[:, 1]; b = np.clip(((y-hs[0])/(hs[1]-hs[0])).round().astype(int), 0, len(hs)-1); far = lambda v: (lambda m: nd.gaussian_filter1d(nd.maximum_filter1d(np.interp(np.arange(len(hs)), np.nonzero(m > -9)[0], m[m > -9]), 3), 1.5))(np.array([v[b == i].max() if (b == i).any() else -10. for i in range(len(hs))]))
    xo, zf, zb = far(np.abs(P[:, 0])), far(P[:, 2]), far(-P[:, 2]); at = lambda f: np.interp(y, hs, f); zf, zb, xo = at(zf), at(zb), at(xo); mid = (zf-zb)/2; half = np.maximum((zf+zb)/2, 1e-3); u = np.clip(np.abs(P[:, 0])/np.maximum(xo, 1e-3), 0, 1); v = np.clip((P[:, 2]-mid)/half, -1, 1)
    Y = X.copy(); Y[k, 0] += np.sign(P[:, 0])*at(wide)*u**power[0]*on[k]; Y[k, 2] += (at(front)*np.clip(v, 0, 1)**power[1]-at(back)*np.clip(-v, 0, 1)**power[1])*on[k]; return Y


def edges(m, s, i, hs, J, F, P, across):
    """How far a mask reaches from the middle, left and right of it, at each height, in metres. Below the fork through the thighs. NaN where nothing is seen."""
    q = []; fork = J['Hips'][1]-.07
    for h in hs:
        if i == 1: x = s.at(J['Spine']*(h > J['Hips'][1])+J['Hips']*(h <= J['Hips'][1]), 1)[0]; a, b = across(m, s.at([0, h, 0], 1)[1], x, 1); q.append(((a-x)/s.px/100, (b-x)/s.px/100)); continue
        t = np.clip((J['LeftUpperLeg'][1]-h)/(J['LeftUpperLeg'][1]-J['LeftLowerLeg'][1]), 0, 1); leg = J['LeftUpperLeg']*(1-t)+J['LeftLowerLeg']*t; y = s.at([0, h, 0], i)[1]; mid = s.at([J['Hips'][0], h, J['Hips'][2]], i)[0]; off = 0 if h > fork else abs(s.at([leg[0], h, leg[2]], i)[0]-mid); a = across(m, y, mid-off, 1)[0]; b = across(m, y, mid+off, 1)[1]; q.append(((a-mid)/s.px/100, (b-mid)/s.px/100))
    return np.array(q)


def shape(NAME, picture='suit', rounds=2, most=.045):
    import cv2; from outfit import Scene, across; from picture import hanging, cutouts
    from scan import ROOT
    off(NAME); s = Scene(NAME, picture); W = np.load(ROOT+NAME+'/person.npz', allow_pickle=True); F, part = W['F'].astype(int), W['part']; J, P0 = s.J, s.P.copy(); hair = hanging(*cutouts(ROOT+f'pictures/{NAME}/{picture}.png')); low, high = J['LeftLowerLeg'][1]+.06, J['Neck'][1]-.02; hs = np.arange(low, high, .005); mid = float(J['Hips'][0])
    pit = (J['LeftUpperArm'][1]+J['RightUpperArm'][1])/2; bust = (hs > J['Spine'][1]) & (hs < pit-.04); seen = (hs < pit-.05) & (hs > J['Hips'][1]-.05)
    def filled(P, i): m = np.zeros(s.masks[i].shape, np.uint8); [cv2.fillConvexPoly(m, t, 1) for t in s.at(P, i)[F].round().astype(np.int32)]; return m > 0
    want = [edges(m, s, i, hs, J, F, P0, across) for i, m in enumerate(s.masks)]; P = P0.copy(); total = np.zeros((3, len(hs)))
    on = np.where(np.isin(part, ['trunk', 'leg']), 1., 0.)*ease((P0[:, 1]-low)/.12)*ease((pit+.02-P0[:, 1])/.10)          # thighs down to the knee, up to the armpits
    for r in range(rounds):
        own = [edges(filled(P, i), s, i, hs, J, F, P0, across) for i in range(3)]; d = np.array([[(w[:, 1]-w[:, 0])-(o[:, 1]-o[:, 0])] for w, o in zip(want, own)])[:, 0]
        # from front and back only below where the arms leave the trunk
        joined = np.zeros(len(hs), bool)
        for q in (want[0], own[0], want[2], own[2]): w = q[:, 1]-q[:, 0]; j = np.nonzero(bust & (np.r_[0, np.diff(w)] > .025))[0]; joined |= hs > (hs[j.min()]-.01 if len(j) else pit-.04)
        for e in (0, 2):
            if hair[e] is not None: joined |= np.array([hair[e][int(np.clip(s.at([0, h, 0], e)[1], 0, hair[e].shape[0]-1))].any() for h in hs])
        wide = (d[0]+d[2])/4; wide = np.interp(hs, hs[~joined], wide[~joined]); front, back = want[1][:, 1]-own[1][:, 1], own[1][:, 0]-want[1][:, 0]
        if hair[1] is not None: h_ = np.array([hair[1][int(np.clip(s.at([0, h, 0], 1)[1], 0, hair[1].shape[0]-1))].any() for h in hs]); back = np.interp(hs, hs[~h_], back[~h_])
        side_ = ease((hs-J['Hips'][1]+.15)/.10); step = np.array([nd.gaussian_filter1d(nd.median_filter(q, 9), soft, mode='nearest') for q, soft in ((wide, 4.), (front*side_, 5.), (back*side_, 4.))]); step = np.clip(total+step, -most, most)-total;          # from the side a hand hangs before the thigh; and a body has no steps
        total += step
        if r == 0: first = [np.abs(q)[on_].mean()*1000 for q, on_ in ((wide, ~joined), (front, seen), (back, seen))]
        c = P.copy(); c[:, 0] -= mid; c = moved(c, on, hs, *step); c[:, 0] += mid; P = c
    own = [edges(filled(P, i), s, i, hs, J, F, P0, across) for i in range(3)]; w = ((want[0]-own[0])@[-1, 1]+(want[2]-own[2])@[-1, 1])/4; k = seen; print('off the outline in the mean, mm, each side / before / behind: was %.1f %.1f %.1f' % tuple(first), 'now %.1f %.1f %.1f' % (1000*np.abs(w[~joined]).mean(), 1000*np.abs(want[1]-own[1])[k, 1].mean(), 1000*np.abs(want[1]-own[1])[k, 0].mean())); print('moved by up to, mm: broader %.0f, narrower %.0f, before %.0f, behind %.0f' % (1000*total[0].max(), -1000*total[0].min(), 1000*np.abs(total[1]).max(), 1000*np.abs(total[2]).max()))
    D = P-P0; D = (D+D[twins(np.load(ROOT+NAME+'/rest.npz', allow_pickle=True)['X'])]*[-1, 1, 1])/2; np.savez(ROOT+NAME+'/figure.npz', D=D, hs=hs, by=total); add(NAME, D, 1)


def twins(X):
    """For each point the one on the other side."""
    from scipy.spatial import cKDTree; return cKDTree(X).query(X*[-1, 1, 1])[1]


def add(NAME, D, sign):
    from scan import ROOT
    for f in ('rest', 'wrap'):
        p = ROOT+NAME+f'/{f}.npz'; R = dict(np.load(p, allow_pickle=True))
        for k in ('X', 'X_true'):
            if k in R: R[k] = R[k]+sign*D
        (np.savez_compressed if f == 'rest' else np.savez)(p, **R)


def of(NAME):
    """What is added to the fitted body of NAME, or 0."""
    from scan import ROOT; p = ROOT+NAME+'/figure.npz'; return np.load(p)['D'] if os.path.exists(p) else 0.


def off(NAME):
    from scan import ROOT; p = ROOT+NAME+'/figure.npz'
    if os.path.exists(p): add(NAME, np.load(p)['D'], -1); os.remove(p)


if __name__ == '__main__':
    off(sys.argv[1]) if 'off' in sys.argv[2:] else shape(sys.argv[1])
