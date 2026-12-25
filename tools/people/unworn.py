"""A face without the glasses painted onto it: python unworn.py NAME

What somebody wears on the face in face.png must not end up on the skin, and must not bend the fit. This finds it (what
hairmask.py's model calls neither hair, skin, cloth nor ground, among the points of the face), and lays there what other
pictures of the same person show who wear nothing: every field of hairline.* and angles.*, each also in a mirror. Points
of the face say where a place of one picture is in the other, the skin round about says how light it is there. What no
picture shows, such as the cheek under a lower rim, is painted over from beside it.

Writes $ATUM_HUMANS/NAME/face_bare.png, which picture.py takes instead of face.png wherever it is there, and work/unworn.png,
the two above each other. Run it before `fit`. Prints for each picture what lay where, and how far its points were off.
"""
import sys
import numpy as np
import cv2
from scipy.interpolate import RBFInterpolator


def worn(other, points, least=.35, grown=13, shade=6):
    """Where something is worn: `other` 0 to 1 for each pixel, near the points of the face, with its rim and the shade under it."""
    x0, y0 = points.min(0); x1, y1 = points.max(0); wide, tall = x1-x0, y1-y0; near = np.zeros(other.shape, bool)
    near[max(int(y0-.1*tall), 0):int(y1), max(int(x0-.35*wide), 0):int(x1+.35*wide)] = True
    m = ((other > least) & near).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 1e-4*other.size]).astype(np.uint8)
    k = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grown, grown))); return cv2.dilate(k, np.pad(np.ones((shade+1, 1), np.uint8), ((0, shade), (0, 0))), anchor=(0, shade)) > 0


OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


EYES = ([33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246], [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466])


def strands(hair, points, grown=11):
    """Hair that hangs over the face, inside its outline and above the nose: for the skin under it another picture is asked."""
    m = np.zeros(hair.shape, np.uint8); q = points[OVAL]; q = q.mean(0)+(q-q.mean(0))*[.97, .99]; cv2.fillPoly(m, [q.round().astype(np.int32)], 1); m[int(points[4, 1]):] = 0
    for e in EYES: cv2.fillConvexPoly(m, cv2.convexHull((points[e].mean(0)+(points[e]-points[e].mean(0))*[1.12, 1.7]).round().astype(np.int32)), 0)          # lashes are no strands
    on = ((hair > .35) & (m > 0)).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(on); on = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 4e-5*hair.size]).astype(np.uint8)
    return cv2.dilate(on, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grown, grown))) > 0


def lay(new, there, here, shape, near):
    """`new` drawn as it would lie in a picture of `shape` in which its points `there` are `here`. Returns the picture, where it has any, and how far off its points are after size and turn alone, in shares of the distance."""
    a, b = there-there.mean(0), here-here.mean(0); U, S, Vt = np.linalg.svd(b.T@a); R = U@np.diag([1, np.sign(np.linalg.det(U@Vt))])@Vt; k = S.sum()/(a**2).sum(); off = np.linalg.norm(k*a@R.T-b, axis=1).mean()/np.linalg.norm(b, axis=1).mean()
    y0, y1, x0, x1 = near; gy, gx = np.mgrid[y0:y1:4, x0:x1:4]; q = np.c_[gx.ravel(), gy.ravel()].astype(float); keep = np.unique(here.round(1), axis=0, return_index=True)[1]
    f = RBFInterpolator(here[keep], there[keep], kernel='thin_plate_spline', smoothing=30., neighbors=60)(q).reshape(*gx.shape, 2).astype(np.float32); m = cv2.resize(f, (x1-x0, y1-y0), interpolation=cv2.INTER_LINEAR);
    out, on = np.zeros((*shape, 3), np.float32), np.zeros(shape, np.float32); out[y0:y1, x0:x1] = cv2.remap(new, m[..., 0], m[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    h, w = new.shape[:2]; on[y0:y1, x0:x1] = (m[..., 0] > 5) & (m[..., 1] > 5) & (m[..., 0] < w-6) & (m[..., 1] < h-6); return out, on > 0, off


def filled(img, mask, pictures, soft=3.):
    """`img` with `mask` filled from `pictures`, a list of (picture, where it may be used), first come first served, each in the light of its surroundings, and painted over where none has anything. RGB or BGR, 0 to 255."""
    img = img.astype(np.float32); out, todo = img.copy(), mask.copy(); blur = lambda x, s: cv2.GaussianBlur(x.astype(np.float32), (0, 0), s); s = max(np.sqrt(mask.sum())/18, 4.); share = []
    for pic, may in pictures:
        pic = np.clip(pic, 0, 255)          # drawn over a sharp edge a picture goes below black, and has no logarithm
        both = (may & ~mask).astype(np.float32); d = np.log((pic+6)/(img+6)); both *= (np.abs(d).max(2) < .55); near_ = lambda x: blur(x, s)+.02*blur(x, 5*s); w = near_(both)+1e-5; tone = np.dstack([near_(d[..., c]*both) for c in range(3)])/w[..., None]; tone = np.clip(tone, tone.mean(2, keepdims=True)-.12, tone.mean(2, keepdims=True)+.12)          # hair in one and skin in the other says nothing about light
        here = todo & may; out[here] = ((pic+6)*np.exp(-tone)-6)[here]; todo &= ~here; share.append(here.sum()/max(mask.sum(), 1))
    if todo.any(): out = np.where(todo[..., None], cv2.inpaint(np.clip(out, 0, 255).astype(np.uint8), cv2.dilate(todo.astype(np.uint8), np.ones((3, 3))), 5, cv2.INPAINT_TELEA).astype(np.float32), out)
    k = np.clip(blur(mask, soft)*2, 0, 1)*mask; k = np.maximum(k, cv2.erode(mask.astype(np.uint8), np.ones((5, 5))))[..., None]; return np.clip(out*k+img*(1-k), 0, 255), share


def main(NAME):
    import hairmask; from scan import ROOT; from picture import landmarks, panels, sheet, field
    a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png', bare=False); L = landmarks(a, cut); every = []; pad = 150
    for name, rows, cols in (('hairline', 2, 3), ('angles', 2, 2)):
        if not sheet(NAME, name): continue
        for i in range(rows):
            for j in range(cols):
                q = field(sheet(NAME, name), rows, cols, i, j)[0]
                for flip in (False, True):
                    p = cv2.flip(q, 1) if flip else q; big = cv2.copyMakeBorder(p, pad, 2*pad, pad, pad, cv2.BORDER_CONSTANT, value=(170, 170, 170)); w = big.shape[1]; m = landmarks(np.hstack([big]*3), [0, w, 2*w, 3*w])[0]
                    if m is not None: every.append((f'{name} {i+1}.{j+1}'+(' mirrored' if flip else ''), p.astype(np.float32), m[:468]-pad))
    out = a.astype(np.float32); under = None
    for i in range(3):
        if L[i] is None: print('no face found in picture', i+1); continue
        img = a[:, cut[i]:cut[i+1]]; pts = L[i][:468]-[cut[i], 0]; P = hairmask.classes(img[..., ::-1].astype(np.float32)); mask = worn(P[..., hairmask.OTHER], pts)
        if not mask.any(): print('picture', i+1, 'nothing worn'); continue
        free = (~cv2.dilate(mask.astype(np.uint8), np.ones((5, 5))).astype(bool)).astype(np.float32); beside = lambda c: cv2.GaussianBlur(P[..., c]*free, (0, 0), 9)/(cv2.GaussianBlur(free, (0, 0), 9)+1e-4); hairy = beside(hairmask.HAIR) > .5          # under the arm of the glasses there is skin or hair, as beside it
        y, x = np.where(mask); r = 60; near = max(y.min()-r, 0), min(y.max()+r, img.shape[0]), max(x.min()-r, 0), min(x.max()+r, img.shape[1]); got = []
        for name, p, m in every:
            on = (m[:, 0] > 4) & (m[:, 1] > 4) & (m[:, 0] < p.shape[1]-5) & (m[:, 1] < p.shape[0]-5) & (np.abs(pts[:, 1]-y.mean()) < 1.6*np.ptp(y))          # points outside the picture are guessed, and far ones do not matter
            if on.sum() < 60: continue
            pic, may, off = lay(p, m[on], pts[on], img.shape[:2], near); Q = hairmask.classes(pic[..., ::-1])*may[..., None]; may &= np.where(hairy, Q[..., hairmask.HAIR] > .5, Q[..., hairmask.FACE] > .5); got.append((off, name, pic, may))
        got.sort(key=lambda g: g[0]); got = [g for g in got if g[0] < max(1.6*got[0][0], .06)][:3] if got else []; new, share = filled(img, mask, [(g[2], g[3]) for g in got]); out[:, cut[i]:cut[i+1]] = new
        print('picture', i+1, 'worn on %.1f %% of it, from' % (100*mask.mean()), ', '.join('%s %.0f %% (points off by %.1f %%)' % (g[1], 100*s, 100*g[0]) for g, s in zip(got, share)) or 'nothing', 'and painted over %.0f %%' % (100*(1-sum(share))))
    # a fringe stays in face_bare, as it belongs to the hair, but it is no skin: face_skin.png is for picture.py's `skin` alone
    under = out.copy()
    for i in range(2):
        if L[i] is None: continue
        img = out[:, cut[i]:cut[i+1]]; pts = L[i][:468]-[cut[i], 0]; h = hairmask.hair(img[..., ::-1]); mask = strands(h, pts)
        if mask.mean() < .002: print('picture', i+1, 'no hair over the face'); continue
        y, x = np.where(mask); near = max(y.min()-60, 0), min(y.max()+60, img.shape[0]), max(x.min()-60, 0), min(x.max()+60, img.shape[1]); got = []
        for name, p, m in every:
            on = (m[:, 0] > 4) & (m[:, 1] > 4) & (m[:, 0] < p.shape[1]-5) & (m[:, 1] < p.shape[0]-5) & (np.abs(pts[:, 1]-y.mean()) < 1.6*np.ptp(y))
            if on.sum() < 60: continue
            pic, may, off = lay(p, m[on], pts[on], img.shape[:2], near); Q = hairmask.classes(pic[..., ::-1]); may &= (Q[..., hairmask.FACE] > .6) & (hairmask.hair(pic[..., ::-1], Q) < .3); got.append((off-.04*(may & mask).sum()/mask.sum(), name, pic, may))
        got.sort(key=lambda g: g[0]); got = got[:3]; new, share = filled(img, mask, [(g[2], g[3]) for g in got]); under[:, cut[i]:cut[i+1]] = new
        print('picture', i+1, 'hair over %.1f %% of it, the skin under it from' % (100*mask.mean()), ', '.join('%s %.0f %%' % (g[1], 100*s) for g, s in zip(got, share)) or 'nothing', 'and painted over %.0f %%' % (100*(1-sum(share))))
    cv2.imwrite(ROOT+NAME+'/face_skin.png', np.clip(under, 0, 255).round().astype(np.uint8))
    cv2.imwrite(ROOT+NAME+'/face_bare.png', out.round().astype(np.uint8)); cv2.imwrite(ROOT+'work/unworn.png', np.vstack([a, out.round().astype(np.uint8), np.clip(under, 0, 255).round().astype(np.uint8)]))


if __name__ == '__main__': main(sys.argv[1])
