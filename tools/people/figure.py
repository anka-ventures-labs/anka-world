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


def ridges(X, part, least=.004):
    """How often the front of a trunk stands out between waist and collarbone: once, at the chest. A second ridge under it is a fault of the making, however right every tape is."""
    from scipy.signal import find_peaks
    P = X[(part == 'trunk') & (np.abs(X[:, 0]) < .13)]; low, high = np.quantile(X[part == 'trunk'][:, 1], [.02, .98]); hs = np.arange(low+.50*(high-low), low+.92*(high-low), .006); z = nd.gaussian_filter1d(np.array([P[np.abs(P[:, 1]-h) < .014][:, 2].max(initial=-9.) for h in hs]), 1.5, mode='nearest')
    return len(find_peaks(np.r_[z.min()-.1, z, z.min()-.1], prominence=least)[0])


def beside_hands(hs, want, own, pit, jump=.018, much=.030):
    """At which heights a picture shows hips and a hand that hangs against them as one: there its breadth leaps from one height to the next and stays far off the body's own. A little is taken away above and below."""
    out = np.zeros(len(hs), bool)
    for w, o in zip(want, own):
        far = (np.abs(w-o) > much) & (hs < pit-.10)
        for i in np.flatnonzero(np.abs(np.r_[0, np.diff(w)]) > jump):
            if hs[i] > pit-.10: continue
            for way in (1, -1):
                j = i if way > 0 else i-1
                while 0 <= j < len(hs) and far[j]: out[j] = True; j += way
    return nd.binary_dilation(out, iterations=3) if out.any() else out


def outside(P, on, hs, bone, reach, by):
    """Points of an arm (x outwards from the middle of the body, y up) moved so that at the heights `hs` it reaches `by` further out: the skin on its outer side, all of it at the
    outline and none at the bone. `bone`, `reach`: how far out the bone and the outline lie at those heights."""
    k = np.nonzero(on > 0)[0]; y = P[k, 1]; at = lambda f: np.interp(y, hs, f); b = at(bone); w = np.clip((P[k, 0]-b)/np.maximum(at(reach)-b, .012), 0, 1); Y = P.copy(); Y[k, 0] += at(by)*(w*w*(3-2*w))*on[k]; return Y


def arms(s, P, F, part, J, filled, rounds=2, most=.025):
    """Shoulder and upper arm of the posed body as far out as in the pictures from front and back: what is added to P, the same on both sides. The joints were
    right and the flesh over them was not: women came out with a man's shoulder muscle, a centimetre on each side."""
    from outfit import across
    P0 = P.copy(); hs = np.arange((J['LeftLowerArm'][1]+J['RightLowerArm'][1])/2+.01, (J['LeftUpperArm'][1]+J['RightUpperArm'][1])/2+.045, .005); top = hs[-1]; said = []
    for r in range(rounds):
        own = [filled(P, i) for i in (0, 2)]; ds, lines = [], []
        for side, sg in (('Left', np.sign(J['LeftUpperArm'][0]-J['Hips'][0])), ('Right', np.sign(J['RightUpperArm'][0]-J['Hips'][0]))):
            a, b = J[side+'UpperArm'], J[side+'LowerArm']; t = np.clip((a[1]-hs)/(a[1]-b[1]), 0, 1); bone = a[None]*(1-t[:, None])+b[None]*t[:, None]; bone[:, 1] = hs; d, reach = [], []
            for m_own, i in zip(own, (0, 2)):
                out = 1 if sg*(1 if i == 0 else -1) > 0 else 0
                for q in range(len(hs)):
                    x, y = s.at(bone[q], i); w, o = across(s.masks[i], y, x, 1)[out], across(m_own, y, x, 1)[out]; way = 1 if out else -1; d.append((w-o)*way/s.px/100); reach.append((o-x)*way/s.px/100)
            ds.append(np.nanmean(np.reshape(d, (2, -1)), 0)); lines.append((sg, bone[:, 0]*sg, bone[:, 0]*sg+np.nanmean(np.reshape(reach, (2, -1)), 0)))
        by = np.nanmean(ds, 0); by = np.where(np.isfinite(by), by, 0.); said.append(1000*np.abs(by).mean()); by = nd.gaussian_filter1d(nd.median_filter(by, 9), 4., mode='nearest')*ease((hs-hs[0])/.05)*ease((top-hs)/.03); by = np.clip(by, -most, most)
        for sg, bone, reach in lines: on = ((np.isin(part, ['arm', 'trunk'])) & (P0[:, 0]*sg > bone.min()-.01) & (P0[:, 1] > hs[0]) & (P0[:, 1] < top))*1.; Q = P*[sg, 1, 1]; P = outside(Q, on, hs, bone, reach, by)*[sg, 1, 1]
    s.arms_off = said[-1]; print('shoulders and upper arms off the outline, mm: '+', then '.join('%.1f' % q for q in said)); return P-P0


def shape(NAME, picture='suit', rounds=2, most=.045):
    import cv2; from outfit import Scene, across; from picture import hanging, cutouts
    from scan import ROOT
    off(NAME); s = Scene(NAME, picture); W = np.load(ROOT+NAME+'/person.npz', allow_pickle=True); F, part = W['F'].astype(int), W['part']; J, P0 = s.J, s.P.copy(); hair = hanging(*cutouts(ROOT+f'pictures/{NAME}/{picture}.png')); low, high = J['LeftLowerLeg'][1]+.06, J['Neck'][1]-.02; hs = np.arange(low, high, .005); mid = float(J['Hips'][0])
    pit = (J['LeftUpperArm'][1]+J['RightUpperArm'][1])/2; bust = (hs > J['Spine'][1]) & (hs < pit-.04); seen = (hs < pit-.05) & (hs > J['Hips'][1]-.05)
    armless = F[~np.isin(part, ['arm', 'hand'])[F].any(1)]
    def filled(P, i, F_=F): m = np.zeros(s.masks[i].shape, np.uint8); [cv2.fillConvexPoly(m, t, 1) for t in s.at(P, i)[F_].round().astype(np.int32)]; return m > 0
    want = [edges(m, s, i, hs, J, F, P0, across) for i, m in enumerate(s.masks)]; P = P0.copy(); total = np.zeros((3, len(hs)))
    on = np.where(np.isin(part, ['trunk', 'leg']), 1., 0.)*ease((P0[:, 1]-low)/.12)*ease((pit+.02-P0[:, 1])/.10)          # thighs down to the knee, up to the armpits
    for r in range(rounds):
        own = [edges(filled(P, i, F if i == 1 else armless), s, i, hs, J, F, P0, across) for i in range(3)]; d = np.array([[(w[:, 1]-w[:, 0])-(o[:, 1]-o[:, 0])] for w, o in zip(want, own)])[:, 0]
        # from front and back only below where the arms leave the trunk
        joined = np.zeros(len(hs), bool)
        for q in (want[0], own[0], want[2], own[2]): w = q[:, 1]-q[:, 0]; j = np.nonzero(bust & (np.r_[0, np.diff(w)] > .025))[0]; joined |= hs > (hs[j.min()]-.01 if len(j) else pit-.04)
        for e in (0, 2):
            if hair[e] is not None: joined |= np.array([hair[e][int(np.clip(s.at([0, h, 0], e)[1], 0, hair[e].shape[0]-1))].any() for h in hs])
        joined |= beside_hands(hs, [q[:, 1]-q[:, 0] for q in (want[0], want[2])], [q[:, 1]-q[:, 0] for q in (own[0], own[2])], pit)          # a hand against a hip is no hip
        wide = (d[0]+d[2])/4; wide = np.interp(hs, hs[~joined], wide[~joined]); front, back = want[1][:, 1]-own[1][:, 1], own[1][:, 0]-want[1][:, 0]
        if hair[1] is not None: h_ = np.array([hair[1][int(np.clip(s.at([0, h, 0], 1)[1], 0, hair[1].shape[0]-1))].any() for h in hs]); back = np.interp(hs, hs[~h_], back[~h_])
        arm_ = by_an_arm(own[1], edges(filled(P, 1, armless), s, 1, hs, J, F, P0, across)); back = np.interp(hs, hs[~arm_], back[~arm_]) if (~arm_).any() else back*0          # an elbow behind a back is no back
        side_ = ease((hs-J['Hips'][1]+.15)/.10); step = np.array([nd.gaussian_filter1d(nd.median_filter(q, 9), soft, mode='nearest') for q, soft in ((wide, 4.), (front*side_, 5.), (back*side_, 4.))]); step = np.clip(total+step, -most, most)-total;          # from the side a hand hangs before the thigh; and a body has no steps
        total += step
        if r == 0: first = [np.abs(q)[on_].mean()*1000 for q, on_ in ((wide, ~joined), (front, seen), (back, seen))]
        c = P.copy(); c[:, 0] -= mid; c = moved(c, on, hs, *step); c[:, 0] += mid; P = c
    own = [edges(filled(P, i, F if i == 1 else armless), s, i, hs, J, F, P0, across) for i in range(3)]; w = ((want[0]-own[0])@[-1, 1]+(want[2]-own[2])@[-1, 1])/4; k = seen; k_seen = seen & ~by_an_arm(own[1], edges(filled(P, 1, armless), s, 1, hs, J, F, P0, across)); k_seen = k_seen if k_seen.sum() > 10 else seen; print('off the outline in the mean, mm, each side / before / behind: was %.1f %.1f %.1f' % tuple(first), 'now %.1f %.1f %.1f' % (1000*np.abs(w[~joined]).mean(), 1000*np.abs(want[1]-own[1])[k, 1].mean(), 1000*np.abs(want[1]-own[1])[k_seen, 0].mean())); print('moved by up to, mm: broader %.0f, narrower %.0f, before %.0f, behind %.0f' % (1000*total[0].max(), -1000*total[0].min(), 1000*np.abs(total[1]).max(), 1000*np.abs(total[2]).max()))
    rest = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True); two = twins(rest['X']); even = lambda D: (D+D[two]*[-1, 1, 1])/2; D = even(P-P0); Ja, names = rest['J'], [str(q) for q in rest['names']]; A = even(arms(s, P0+D, F, part, J, filled)); T = A.copy()
    for side in ('Left', 'Right'):          # the arm hangs otherwise in the rest pose: what is added turns with it
        a, b = J[side+'LowerArm']-J[side+'UpperArm'], Ja[names.index(side+'LowerArm')]-Ja[names.index(side+'UpperArm')]; a, b = a/np.linalg.norm(a), b/np.linalg.norm(b); v, c = np.cross(a, b), float(a@b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); R = np.eye(3)+K+K@K/(1+c); k = (part == 'arm') & (np.sign(rest['X'][:, 0]) == np.sign(Ja[names.index(side+'UpperArm')][0])); T[k] = A[k]@R.T
    np.savez(ROOT+NAME+'/figure.npz', D=D+T, posed=D+A, hs=hs, by=total); add(NAME, D+T, 1); from scan import noted; noted(NAME, arms_off_the_outline=s.arms_off, trunk_off_the_outline=np.mean([1000*np.abs(w[~joined]).mean(), 1000*np.abs(want[1]-own[1])[k_seen, 1].mean(), 1000*np.abs(want[1]-own[1])[k_seen, 0].mean()]))


def by_an_arm(whole, trunk, least=.003, wide=3):
    """Heights at which an arm and not the back is the edge from the side. `whole`, `trunk`: for each height where the outline begins and ends, with the arms and without."""
    return nd.binary_dilation(trunk[:, 0]-whole[:, 0] > least, iterations=wide)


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
    """What is added to the fitted body of NAME as it stands in the picture, or 0."""
    from scan import ROOT; p = ROOT+NAME+'/figure.npz'
    if not os.path.exists(p): return 0.
    q = np.load(p); return q['posed'] if 'posed' in q else q['D']


def off(NAME):
    from scan import ROOT; p = ROOT+NAME+'/figure.npz'
    if os.path.exists(p): add(NAME, np.load(p)['D'], -1); os.remove(p)


if __name__ == '__main__':
    off(sys.argv[1]) if 'off' in sys.argv[2:] else shape(sys.argv[1])
