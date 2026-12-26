"""What kind of hair somebody has, read off their pictures: python style.py NAME [show]

groom.py has about thirty numbers for a head of hair, and for the first seven people a human set them by eye. This measures in face.png
and suit.png how far hair falls, how it bends, whether it is tied, falls over the ears, the brow or the shoulders, where it parts and how
light it is, takes the settings of the nearest of the kinds in STYLES, which are those the seven ended with, and puts the measured numbers in.

What NAME.json already says stays as it is. `show` prints the measures and writes nothing.
"""
import json
import os
import sys
import numpy as np
import cv2
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__)); LUM = np.array([.3, .59, .11], np.float32)


def strands(img, on, metre):
    """How the hairs of a picture run: angle (0 to pi, pi/2 is straight down), and how sure, at pixels of about a millimetre."""
    k = 900/metre; g = cv2.resize(img@LUM, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).astype(np.float32); m = cv2.resize(on.astype(np.float32), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_AREA) > .8; g = g-cv2.GaussianBlur(g, (0, 0), 6)
    x, y = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); b = lambda q: cv2.GaussianBlur(q, (0, 0), 2.2); a, c, d = b(x*x), b(y*y), b(x*y); sure = np.hypot(a-c, 2*d)/(a+c+1e-3); return .5*np.arctan2(2*d, a-c)+np.pi/2, sure*cv2.erode(m.astype(np.uint8), np.ones((7, 7))), 900.


def bends(angle, sure, px, over=(.006, .024)):
    """How much hairs turn, in degrees, within each of these distances along themselves: straight hair little, waves over the longer one, ringlets already over the shorter."""
    out = []; dx, dy = np.cos(angle), np.sin(angle); h, w = angle.shape; ys, xs = np.nonzero(sure > .5); pick = np.random.default_rng(1).permutation(len(ys))[:20000]; ys, xs = ys[pick], xs[pick]
    for d in over:
        x2, y2 = (xs+dx[ys, xs]*d*px).round().astype(int), (ys+dy[ys, xs]*d*px).round().astype(int); ok = (x2 >= 0) & (y2 >= 0) & (x2 < w) & (y2 < h); ok[ok] &= sure[y2[ok], x2[ok]] > .5; q = np.abs((angle[y2[ok], x2[ok]]-angle[ys[ok], xs[ok]]+np.pi/2) % np.pi-np.pi/2); out.append(float(np.degrees(np.median(q))) if ok.sum() > 200 else np.nan)
    return out


def measure(NAME, targets):
    """Name -> number. Lengths in metres, below the eyes positive."""
    import hairmask; from picture import panels, landmarks; from scan import ROOT; from PIL import Image
    p = ROOT+f'pictures/{NAME}/'; a, cut, _ = panels(p+'face.png'); face = [a[:, cut[i]:cut[i+1], ::-1].astype(np.float32) for i in range(3)]; marks = landmarks(a, cut); m0 = np.asarray(marks[0])[:, :2]-[cut[0], 0]; metre = float(np.linalg.norm(m0[468]-m0[473]))/targets['eyes']; eye = float((m0[468, 1]+m0[473, 1])/2); mid = float((m0[468, 0]+m0[473, 0])/2)
    hair = [hairmask.hair(f) > .5 for f in face]; solid = [cv2.morphologyEx(h.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(.012*metre)|1,)*2)) > 0 for h in hair]; low = lambda h: (np.nonzero(h.sum(1) > .012*metre)[0].max()-eye)/metre; out = {}
    out['falls'] = float(max(low(solid[0]), low(solid[2]))); part = [hairmask.classes(f) for f in face]; skin = part[2][..., hairmask.BODY]+part[2][..., hairmask.FACE] > .5; side = solid[2]; row = lambda d: int(np.clip(eye+d*metre, 0, side.shape[0]-1))
    # tied: at the height of the jaw there is a neck behind the ear and not hair, though hair goes further down
    r = slice(row(.065), row(.105)); x = [(lambda q: q.min() if len(q) else np.nan)(np.nonzero(l)[0]) for l in skin[r]]; back = np.nanmedian(x) if np.isfinite(x).any() else np.nan; front = np.nanmedian([(lambda q: q.max() if len(q) else np.nan)(np.nonzero(l)[0]) for l in skin[r]]); out['neck_seen'] = float((front-back)/metre)
    # how far it falls on each side of the front picture, and where: a plait over one shoulder
    for s_, n in ((-1, 'right'), (1, 'left')):
        q = solid[0].copy(); x_ = np.arange(q.shape[1]); q[:, (x_-mid)*s_ < .025*metre] = False; y_ = np.nonzero(q.sum(1) > .012*metre)[0]; out['falls_'+n] = float((y_.max()-eye)/metre) if len(y_) else 0.; at = q[max(int(y_.max()-.05*metre), 0):y_.max()+1] if len(y_) else q[:0]; w_ = at.sum(1); out['x_'+n] = float(np.median((at*(x_-mid)).sum(1)[w_ > 0]/w_[w_ > 0])/metre) if (w_ > 0).any() else 0.; out['wide_'+n] = float(np.median(w_[w_ > 0])/metre) if (w_ > 0).any() else 0.
    # and in the picture of the whole body, where nothing is cut off: the height over the ground at which hair ends in front
    p_ = p+'body.png'; out['ends_at'] = 0.
    if os.path.exists(p_):
        q = np.asarray(Image.open(p_).convert('RGB')).astype(np.float32); q = q[:, :q.shape[1]//3]; m = np.abs(q-np.median(q[:40, :40].reshape(-1, 3), 0)).sum(2) > 40; y_ = np.nonzero(m.sum(1) > 6)[0]; a_, b_ = y_[0], y_[-1]; h_ = hairmask.hair(cv2.resize(q[max(a_-8, 0):a_+int(.42*(b_-a_))], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)) > .5; h_ = cv2.morphologyEx(h_.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); r_ = np.nonzero(h_.sum(1) > 5)[0]; out['ends_at'] = float(targets['tall']*(1-(r_.max()/2-8)/(b_-a_))) if len(r_) else 0.
    out['on_the_chest'] = float(targets['tall']*(1-.117/1.70)-out['ends_at']) if out['ends_at'] else 0.
    # over the brow, before the shoulders, beside the face
    y, x = np.mgrid[0:hair[0].shape[0], 0:hair[0].shape[1]]; brow = (y > eye-.055*metre) & (y < eye-.018*metre); out['fringe_right'], out['fringe_left'] = (float((hair[0] & brow & (np.sign(x-mid) == s) & (np.abs(x-mid) < .055*metre)).sum()/max((brow & (np.sign(x-mid) == s) & (np.abs(x-mid) < .055*metre)).sum(), 1)) for s in (-1, 1))
    top = float((eye-np.nonzero(solid[0].sum(1) > .02*metre)[0].min())/metre); out['over_eyes'] = top; wide = solid[0][int(eye-.02*metre)]; out['wide'] = float(np.ptp(np.nonzero(wide)[0])/metre) if wide.any() else 0.
    s = [bends(*strands(f, h, metre)) for f, h in zip((face[0], face[2]), (hair[0], hair[2]))]; out['bends_short'], out['bends_long'] = (float(np.nanmean([q[i] for q in s])) for i in (0, 1))
    # colour: the light of the hair, and its dark
    c = np.vstack([f[h] for f, h in zip(face, hair)]); L = c@LUM; out['light'] = float(np.median(L)); out['dark_colour'] = [int(v) for v in np.median(c[L < np.quantile(L, .12)], 0)]; out['spread'] = float((np.quantile(L, .9)-np.quantile(L, .1))/np.median(L))
    # freckles: small dark spots on both cheeks and the nose
    q = face[0]@LUM; near = (np.abs(x-mid) < .05*metre) & (y > eye+.018*metre) & (y < eye+.045*metre) & (part[0][..., hairmask.FACE] > .8); d = cv2.morphologyEx(cv2.GaussianBlur(q, (0, 0), 1), cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(.004*metre)|1,)*2))/np.maximum(q, 1); out['spots'] = float((d[near] > .05).mean()) if near.any() else 0.
    # the end of hair: a cut one lies at one height, a grown one does not
    b = solid[2]; cols = np.nonzero(b.any(0))[0]; ends = np.array([np.nonzero(b[:, q])[0].max() for q in cols]); ends = ends[ends > eye+.05*metre]; out['ends_uneven'] = float(np.std(ends[ends > np.quantile(ends, .4)])/metre) if len(ends) > 10 else 0.
    # parting: where hairs in the front picture turn from leaning one way to the other, just above the hairline
    ang, sure, px = strands(face[0], hair[0], metre); k = px/metre; lean = np.cos(ang)*np.sign(np.sin(ang)); hl = [np.nonzero(~hair[0][:int(eye-.02*metre), int(mid+d*metre)])[0] for d in np.arange(-.05, .051, .005)]; best = 0.
    t = np.arange(-.045, .0451, .003); v = []
    for d in t:
        col = int((mid+d*metre)*k); h = hair[0][:int(eye), int(mid+d*metre)]; e = np.nonzero(h)[0]; e = e.max() if len(e) else eye-.07*metre; box = slice(int((e-.030*metre)*k), int((e-.004*metre)*k)), slice(max(col-3, 0), col+4); w = sure[box]; v.append((lean[box]*w).sum()/max(w.sum(), 1e-6) if w.size else 0.)
    v = nd.gaussian_filter1d(np.array(v), 1.2); jump = np.array([np.mean(v[i:i+6])-np.mean(v[max(i-6, 0):i]) if 2 < i < len(v)-2 else 0 for i in range(len(v))]); out['parting'], out['parts'] = float(t[np.abs(jump).argmax()]), float(np.abs(jump).max()); return out


HAIR = {'width': .009, 'guides': 900, 'tone': [1, 1, 1], 'least': .018, 'smooth': 3, 'whole': 1}          # hair.py, the same for everybody so far
LONG = {'hangs': 1, 'sides_flat': 0, 'together': .024, 'triangles': 46000}
STYLES = {          # what groom.py was given for the first seven. Whoever comes next gets the kind that is nearest, and their own numbers in it
    'short': {'groom': {'long': 1.2, 'locks': 670}},
    'ringlets': {'groom': {'rows': 17, 'ringlets': 1250, 'turns': 2.1, 'fill': .9, 'ramp': .012, 'broad': 1.}},
    'loose': {'groom': {**LONG, 'long': 1.3, 'locks': 200, 'rows': 80, 'fringe': 0, 'before': 1., 'single': 45, 'line': 210, 'broad': 1.35, 'thick': .045, 'hanging': 480, 'layered': .3, 'streaks': .45}},
    'curly': {'groom': {**LONG, 'together': .007, 'triangles': 80000, 'long': 1.3, 'locks': 200, 'rows': 80, 'fringe': 0, 'before': 1., 'single': 45, 'line': 210, 'broad': .62, 'thick': .075, 'hanging': 950, 'layered': .5, 'streaks': .45}},
    'sleek': {'groom': {**LONG, 'long': 1., 'locks': 0, 'rows': 36, 'single': 0, 'line': 150, 'broad': 1.35, 'thick': .03, 'hanging': 460, 'layered': .06, 'streaks': .1, 'parted': 1, 'tucked': 1, 'cut': .004, 'turned': .02, 'ends': [.975, 1.], 'taper': .05, 'beside': .8, 'before': 1.2, 'rise': .009, 'lower': .018}},
    'long': {'groom': {**LONG, 'long': 1.4, 'locks': 0, 'rows': 110, 'triangles': 100000, 'single': 45, 'line': 230, 'broad': 1.1, 'thick': .05, 'hanging': 760, 'layered': .6, 'streaks': .5, 'parted': 1, 'shoulders': 1, 'layers': .14, 'cut': .018, 'lower': .03, 'beside': 1.15, 'before': 1., 'rise': .009, 'tucked': 1}},
    'tied': {'groom': {'long': 1., 'locks': 0, 'rows': 40, 'single': 40, 'line': 260, 'broad': 1.2, 'together': .03, 'sides_flat': 0, 'hanging': 300, 'triangles': 46000, 'streaks': .7, 'tail': 1, 'combed': 460, 'wide': 1., 'rise': .02, 'framing': 16, 'wisps': 12}, 'picture': {'apart': ['back', 'back, turned', 'above'], 'tight': .022}}}

STYLES['braid'] = {'groom': {**STYLES['tied']['groom'], 'framing': 10, 'wisps': 8, 'streaks': .3}, 'picture': STYLES['tied']['picture']}

def kind(m):
    """Which of STYLES hair is that measures like this."""
    if m['falls'] < .115 and m['bends_long'] >= 11: return 'ringlets' if m['bends_short'] > 12 else 'short'
    if m['falls'] > .15 and m['neck_seen'] > .128: return 'braid' if abs(m.get('falls_left', 0)-m.get('falls_right', 0)) > .09 and m.get('on_the_chest', 0) > .27 else 'tied'          # hair goes further down than the jaw, and there is a neck to be seen behind the ear; where it lies on one side of the chest it is a plait
    if m['bends_long'] < 11: return 'sleek'
    if m['bends_short'] > 7.4: return 'curly'
    return 'long' if m['falls'] > .23 else 'loose'


def suggest(m, stature):
    """The measures of somebody's hair -> kind, and the parts of NAME.json that follow from them."""
    k = kind(m); groom = {**STYLES[k]['groom']}; picture = {'fringe': 'none', 'clean': 1, **STYLES[k].get('picture', {})}; eyes = stature-.117*stature/1.70; long_ = k in ('loose', 'curly', 'sleek', 'long')
    # a wave as a sine: how far it turns over 24 mm says how high it is for its length
    t = m['bends_long']; high = float(np.interp(t, [5, 9, 15, 19, 26], [0, .0012, .0095, .0110, .0115])); length = float(np.interp(t, [9, 15, 19, 26], [.09, .108, .085, .062]))
    groom['wave'] = {'short': [round(float(np.interp(t, [19.7, 26.8], [.0034, .008])), 4), .051, round(float(np.interp(t, [19.7, 26.8], [0, .35])), 2)], 'ringlets': [.0052, .012, 1.], 'loose': [round(high, 4), round(length, 3), -.4], 'curly': [.0122, round(float(np.interp(m['bends_short'], [7.4, 12], [.047, .030])), 3), 1.], 'sleek': [round(high, 4), .09, 0], 'long': [round(high, 4), round(length, 3), .3], 'tied': [.0075, .135, .3], 'braid': [.004, .12, .2]}[k]
    if k == 'braid': s = 1 if m['falls_left'] > m['falls_right'] else -1; n = 'left' if s > 0 else 'right'; groom['braid'] = {'side': s, 'x': round(float(np.clip(abs(m['x_'+n]), .06, .13)), 3), 'wide': round(float(np.clip(m['wide_'+n], .028, .055)), 3), 'end': round(m['ends_at'] or eyes-.38, 2)}
    if k == 'sleek':          # blunt or turned under, swept back from the face or falling beside it
        t = float(np.interp(m['bends_long'], [5.4, 8.9], [0, 1])); groom.update(turned=round(.02*t, 3), cut=round(.0015+.0025*t, 4), lower=round(.004+.014*t, 3))
        if max(m['fringe_right'], m['fringe_left']) < .10: groom.update(beside=1.2, before=.2)
    # over which brow it falls: the skin there is taken from the other half of the face
    a, b = m['fringe_right'], m['fringe_left']
    if max(a, b) > .25 and min(a, b) < .25: picture['fringe'] = 'left' if a > b else 'right'
    if k in ('loose', 'curly') and max(a, b) > .5: groom['fringe'] = 1.
    if long_: d = m['falls']; picture.update(reach=round(min(np.arctan2(d, .06)/(np.pi/2)+.03, .92), 2), off=round(min(np.hypot(d, .08)-.055, .27), 2), apart=['back'], even_hair=.4)
    # hair falls away from its parting. Where the picture of the parting and the fringe do not agree the fringe is right
    x = m['parting']; x = abs(x) if a-b > .15 else -abs(x) if b-a > .15 and k not in ('tied', 'braid') else x; x = 0. if abs(x) < .012 or k in ('ringlets', 'tied', 'braid') else x; e = eyes
    if m['light'] > 80: picture['roots'] = round(float(np.interp(m['light'], [80, 115], [.86, .5])), 2)
    if m['spots'] > .075 and k not in ('tied', 'braid'): picture['freckles'] = .8
    hair = {**HAIR, 'low': round(eyes-m['falls']-(.03 if k in ('short', 'ringlets') else .05), 2), 'scalp': [int(min(v*1.43, 200)) for v in m['dark_colour']]}; return k, {'hair': hair, 'groom': groom, 'parting': [[round(x, 3), round(e+.130, 3), .08], [round(x*.6, 3), round(e+.148, 3), -.02]], 'picture': picture}


def merged(old, new):
    """The settings with what they lack out of `new`."""
    return {**new, **{k: merged(v, new[k]) if isinstance(v, dict) and isinstance(new.get(k), dict) else v for k, v in old.items()}}


if __name__ == '__main__':
    from scan import ROOT, settings
    import targets as tg
    NAME = sys.argv[1]; os.chdir(ROOT+'work'); how = settings(NAME)['picture']; m = measure(NAME, {'eyes': tg.wanted(how)['ipd_mm']/1000, 'tall': how['stature']}); k, new = suggest(m, how['stature']); print(NAME, 'has', k, 'hair', {q: round(v, 3) if isinstance(v, float) else v for q, v in m.items()})
    if 'show' in sys.argv[2:]: print(json.dumps(new)); raise SystemExit
    f = os.path.join(HERE, NAME+'.json'); d = json.load(open(f)); d = merged(d, new) if 'groom' in d else {**merged(d, {'picture': new['picture']}), **{q: new[q] for q in ('hair', 'groom', 'parting')}}; json.dump(d, open(f, 'w'), indent=1)
