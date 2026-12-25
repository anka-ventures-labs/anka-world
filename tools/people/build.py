"""How somebody is built in their pictures, and how their body is: python build.py NAME [suit|swim]

targets.py holds a body to the girths of the sheet. This holds it to the pictures, in the same pose and through the same
camera: how broad it is across the shoulders at each height, how thick neck, arms and legs are, how large the face is. A
sheet says nothing about where the shoulders are broad, and it is what one sees first. Centimetres, from the front and from the side.
"""
import sys
from outfit import *


def thick(m, p, q, t, px, most=22.):
    """How thick a limb from p to q is across, at the share t of its length: pixels of a mask turned into centimetres."""
    c = p*(1-t)+q*t; w = (q-p)/np.linalg.norm(q-p); n = np.array([-w[1], w[0]]); out = 0.
    for sg in (1, -1):
        for l in np.arange(0, most*px, .25):
            x, y = (c+sg*n*l).round().astype(int)
            if not (0 <= y < m.shape[0] and 0 <= x < m.shape[1]) or not m[y, x]: break
        out += l
    return out/px


def row(m, y, x):
    """The run of pixels through (x, y): its width in pixels."""
    a, b = across(m, y, x, 1); return b-a


def compare(s):
    """name -> (picture, body)."""
    J, i, px = s.J, 0, s.px; F = np.load(ROOT+s.name+'/person.npz', allow_pickle=True)['F'].astype(int); own = np.zeros(s.masks[0].shape, np.uint8); [cv2.fillConvexPoly(own, t, 1) for t in s.at(s.P, i)[F].round().astype(np.int32)]; both = (s.masks[0], own > 0); at = lambda n: s.at(J[n], i); out = {}
    sh = (at('LeftUpperArm')[1]+at('RightUpperArm')[1])/2; mid = at('Neck')[0]; neck = at('Neck')[1]
    import hairmask; y0, y1 = int(neck-32*px), int(neck+6*px); bare = both[0].copy(); x0, x1 = int(mid-19*px), int(mid+19*px); bare[y0:y1, x0:x1] &= hairmask.hair(cv2.resize(s.rgb[y0:y1, x0:x1], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))[::3, ::3][:y1-y0, :x1-x0] < .5          # hair at the nape shows beside a neck and is none of it
    ys = range(int(neck-15*px), int(neck-2*px)); free = [y for y in ys if row(both[0], y, mid) < row(bare, y, mid)+.6*px]          # where hair touches the neck nobody sees how broad it is
    out['neck, narrowest'] = [min(row(m, y, mid) for y in free)/px for m in (bare, both[1])] if len(free) > .25*len(ys) else [np.nan, min(row(both[1], y, mid) for y in ys)/px]
    for d in (-3, 0, 4, 8): out['across, %+d cm from the joints' % -d] = [row(m, sh+d*px, mid)/px for m in both]
    for n, a, b, t in (('upper arm', 'UpperArm', 'LowerArm', .66), ('above the elbow', 'UpperArm', 'LowerArm', .85), ('forearm', 'LowerArm', 'Hand', .3), ('wrist', 'LowerArm', 'Hand', .9)): out[n] = [np.mean([thick(m, at(q+a), at(q+b), t, px) for q in ('Left', 'Right')]) for m in both]
    for n, y in (('waist', J['Spine'][1]+.03), ('seat', J['Hips'][1])): out[n] = [row(m, s.at([0, y, 0], i)[1], mid)/px for m in both]
    for n, t in (('calf', .28),): out[n] = [np.mean([thick(m, at(q+'LowerLeg'), at(q+'Foot'), t, px) for q in ('Left', 'Right')]) for m in both]
    # from the side: how deep, and how far the front stands out before the line from the chest to the thigh, which is what one sees as a belly
    i = 1; own = np.zeros(s.masks[1].shape, np.uint8); [cv2.fillConvexPoly(own, t, 1) for t in s.at(s.P, i)[F].round().astype(np.int32)]; side = (s.masks[1], own > 0); y = lambda h: s.at([0, h, 0], i)[1]; x = s.at(J['Spine'], i)[0]; hi, lo = J['Chest'][1]+.04, J['Hips'][1]-.02
    for n, h in (('deep at the chest', hi), ('deep at the waist', J['Spine'][1]+.03), ('deep at the navel', J['Hips'][1]*.45+J['Spine'][1]*.55), ('deep at the seat', lo)): out[n] = [row(m, y(h), x)/px for m in side]
    rows = np.linspace(y(hi), y(lo), 40); front = [np.array([across(m, r, x, 1)[1] for r in rows]) for m in side]; back = [np.array([across(m, r, x, 1)[0] for r in rows]) for m in side]; line = lambda f: f[0]+(f[-1]-f[0])*np.linspace(0, 1, len(f))
    out['belly before chest and hip'] = [float((f-line(f)).max())/px for f in front]; out['hollow of the back'] = [float((b-line(b)).max())/px for b in back]
    return out


if __name__ == '__main__':
    NAME = sys.argv[1]; s = Scene(NAME, sys.argv[2] if len(sys.argv) > 2 else 'suit'); print('%-28s %8s %8s %8s' % ('', 'picture', 'body', 'apart')); [print('%-28s %8.1f %8.1f %+8.1f' % (k, a, b, b-a)) for k, (a, b) in compare(s).items()]
