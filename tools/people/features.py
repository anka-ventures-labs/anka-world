"""The features of a finished face beside those of the picture it was made from: python features.py NAME [drawn.png [COLUMNS]]

Finds the same 478 points on the front of face.png and on the front as the engine draws it, and measures both alike: how open
and how wide the eyes are, how high and thick the brows, how broad nose, mouth, cheeks and jaw, how full the lips, how long the
face. In millimetres, with the eyes the same distance apart in both. The fit looks at the bare head: lids, brows, light and skin
come after it, and what somebody sees is all of them together. A finder of faces is itself a millimetre out here and there.

Writes NAME/features.json and features.png: the picture, the drawing, and the points of the picture (green) on the drawing (red).
"""
import json, os, sys
import numpy as np

BROW = ((70, 63, 105, 66, 107), (46, 53, 52, 65, 55)), ((300, 293, 334, 296, 336), (276, 283, 282, 295, 285))
FINE = {'eyes, open': .6, 'eyes, wide': 1., 'eyes, outer corner up': .8, 'brows, over the eyes': 1.2, 'brows, rise outwards': 1.2, 'upper lip': .8, 'lower lip': .8, 'mouth, below the nose': 1., 'mouth, broad': 1.8, 'nose, long': 1.5, 'nose, broad': 1.5, 'chin, below the mouth': 1.8, 'chin, broad': 3., 'jaw, broad': 4., 'cheeks, broad': 4., 'face, long': 2.5}          # millimetres that one does not see, or that the finder of faces does not know


def upright(p):
    """Points of a face turned and sized until the middles of the eyes lie level, 63 mm apart. y goes up."""
    p = np.asarray(p, float)*[1, -1]; a, b = p[[33, 133]].mean(0), p[[263, 362]].mean(0); d = b-a; k = 63./np.linalg.norm(d); c, s = d/np.linalg.norm(d); return (p-(a+b)/2)@np.array([[c, -s], [s, c]])*k


def measured(p):
    """name -> millimetres, of 478 marks of a face seen from the front."""
    q = upright(p); far = lambda a, b: float(np.linalg.norm(q[a]-q[b])); both = lambda f: float(np.mean([f(0), f(1)])); mid = lambda *k: q[list(k)].mean(0)
    eye = ((159, 145, 33, 133), (386, 374, 263, 362)); high = lambda i: float(np.mean([q[k, 1] for k in BROW[i][0]]+[q[k, 1] for k in BROW[i][1]]))
    return {'eyes, open': both(lambda i: far(eye[i][0], eye[i][1])), 'eyes, wide': both(lambda i: far(eye[i][2], eye[i][3])), 'eyes, outer corner up': both(lambda i: float(q[eye[i][2], 1]-q[eye[i][3], 1])),
            'brows, over the eyes': both(high), 'brows, rise outwards': both(lambda i: float(q[BROW[i][0][1], 1]-q[BROW[i][0][4], 1])), 'nose, long': float(-q[2, 1]), 'nose, broad': far(129, 358), 'mouth, broad': far(61, 291), 'upper lip': far(0, 13), 'lower lip': far(14, 17),
            'mouth, below the nose': float(q[2, 1]-q[0, 1]), 'chin, below the mouth': float(q[17, 1]-q[152, 1]), 'cheeks, broad': far(234, 454), 'jaw, broad': far(172, 397), 'chin, broad': far(149, 378), 'face, long': float(-q[152, 1])}


def lids(was, picture, drawn):
    """How far down lids should rest (0 to 1 of a blink) that rest at `was` and are drawn `drawn` mm open instead of `picture`."""
    return round(float(np.clip(1-(1-was)*(1+(picture/max(drawn, 1.)-1)*.9), -.1, .35)), 3)


def judged(a, b):
    """(name, picture, drawn, off, fine?), the worst first. a: measured() of the picture, b: of the drawing."""
    r = [(k, a[k], b[k], b[k]-a[k], abs(b[k]-a[k]) <= FINE[k]) for k in a]; return sorted(r, key=lambda q: -abs(q[3])/FINE[q[0]])


if __name__ == '__main__':
    from picture import landmarks, panels
    from scan import ROOT
    from PIL import Image
    import cv2
    NAME = sys.argv[1]; f = sys.argv[2] if len(sys.argv) > 2 else ROOT+NAME+'/drawn/head.png'; n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); one = lambda i: (lambda i: landmarks(np.hstack([i]*3), [0, i.shape[1], 2*i.shape[1], 3*i.shape[1]])[0])(i)
    pic = a[:, cut[0]:cut[1]].astype(np.uint8).copy(); d = cv2.imread(f); d = d[:, :d.shape[1]//n].copy(); k = pic.shape[0]/d.shape[0]; d = cv2.resize(d, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC); P, D = one(pic), one(d)
    if P is None or D is None: raise SystemExit('no face found in '+('the picture' if P is None else 'the drawing'))
    rows = judged(measured(P), measured(D)); print('\n'.join('%s  %s: picture %.1f, drawn %.1f mm (%+.1f)' % ('fine' if ok else 'LOOK', k_, x, y, o) for k_, x, y, o, ok in rows)); json.dump({k_: [round(x, 2), round(y, 2)] for k_, x, y, _, _ in rows}, open(ROOT+NAME+'/features.json', 'w'), indent=1)
    # both upright, eyes at the same place, the one's points on the other
    def laid(img, p, w=560, h=700, s=4.):
        q = p*[1, -1.]; e = lambda i: q[i].mean(0); A, B = e([33, 133]), e([263, 362]); u = (B-A)/np.linalg.norm(B-A); m = s*63/np.linalg.norm(B-A); R = m*np.array([[u[0], -u[1]], [u[1], u[0]]]); c = (A+B)/2*[1, -1]; M = np.c_[R, [w/2, h*.42]-R@c]; return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_AREA), (p@R.T)+M[:, 2]
    (i0, q0), (i1, q1) = laid(pic, P), laid(d, D); o = i1.copy(); lines = [[33, 160, 159, 158, 133, 153, 145, 144, 33], [263, 387, 386, 385, 362, 380, 374, 373, 263], [70, 63, 105, 66, 107], [300, 293, 334, 296, 336], [61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91, 61], [129, 98, 2, 327, 358], [234, 132, 58, 172, 136, 149, 152, 378, 365, 397, 288, 361, 454]]
    for q, c in ((q1, (60, 60, 255)), (q0, (80, 230, 80))): [cv2.polylines(o, [q[l].round().astype(np.int32)], False, c, 1, cv2.LINE_AA) for l in lines]
    cv2.imwrite(ROOT+NAME+'/features.png', np.hstack([i0, i1, o]))
