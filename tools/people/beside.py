"""Hair and skin of a drawn head against the pictures it was made from: python beside.py NAME drawn.png [COLUMNS]

drawn.png is a row of COLUMNS (6) fields of one size, the first three as face.png shows them: front, three quarters, right side,
in stage.gd's light "studio". Prints the middle colour of hair and skin in both, the hair of the picture as it would be in the light of the drawing, how dark and light the hair gets, and the
factor for `warm` under "groom" that would bring the hair there. If the skin is off too, it is the light: put that right first.
"""
import sys
import numpy as np
import hairmask
from scan import *


def read(img):
    """Middle colour of the hair, its dark and light end, middle colour of the skin. RGB, 0 to 255."""
    P = hairmask.classes(img); h = hairmask.hair(img, P) > .8; s = P[..., hairmask.FACE] > .9; Y = img[h]@np.array([.3, .59, .11]); return np.median(img[h], 0), np.quantile(Y, [.1, .9]), np.median(img[s], 0)


def under(drawn, taken):
    """How much more light this view gets than its picture did, told by the skin: hair is held against its picture in the same light. Without it a side that a lamp left dark was
    made up for with lighter hair, and from the front the hair was wrong."""
    return float(np.clip(np.dot(drawn, [.3, .59, .11])/max(np.dot(taken, [.3, .59, .11]), 1), .75, 1.3))


if __name__ == '__main__':
    from picture import panels
    NAME, drawn = sys.argv[1], np.asarray(Image.open(os.path.join(os.environ.get('PWD', '.'), sys.argv[2])).convert('RGB')).astype(np.float32); n = int(sys.argv[3]) if len(sys.argv) > 3 else 6; w = drawn.shape[1]//n; a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); all_ = []
    for i, view in enumerate(('front', 'three quarters', 'right')):
        (h0, y0, s0), (h1, y1, s1) = read(drawn[:, w*i:w*i+w]), read(a[:, cut[i]:cut[i+1], ::-1].astype(np.float32)); lamp = under(s0, s1); h1, y1 = h1*lamp, y1*lamp; all_.append(h1/np.maximum(h0, 1)); print('%-15s hair %s, picture %s; from dark to light %s, picture %s; skin %s, picture %s' % (view, h0.round(), h1.round(), y0.round(), y1.round(), s0.round(), s1.round()))
    print('warm times', np.mean(all_[:2], 0).round(2))
