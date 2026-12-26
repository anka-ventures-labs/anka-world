"""What is read off a picture or a skin with nothing but numbers: where a chin is on a profile, how uneven a neck is. No body model and no network, so that every one of these is
tested wherever numpy and OpenCV are. picture.py uses them all."""
import cv2
import numpy as np


def profile_of(mask, eyes, chin):
    """Nose and chin of a mask seen from the side, facing to the right: (x, y) of what stands out furthest between eyes and mouth, and of the chin. Hair never lies there. `eyes` and
    `chin` are the rows they lie in."""
    out = []; e = lambda y: (lambda k: k.max() if len(k) else -1)(np.flatnonzero(mask[y])); tall = chin-eyes
    for lo, hi in ((.18, .62), (.86, 1.0)): rows = np.arange(int(eyes+lo*tall), int(eyes+hi*tall)+1); x = np.array([e(y) for y in rows]); k = np.flatnonzero(x >= x.max()-.5); out.append([float(x.max()), float(rows[k].mean())])
    return np.array(out)


MARKS = [33, 263, 4, 152, 199]          # outer corners of the eyes, tip of the nose, under the chin, and before it: what a profile shows furthest out is a centimetre from where a chin ends below
FROM = ([0, 1, 2, 3], [2, 4])          # which of them the front shows, and which the side


def turned(q, v):
    """Points turned by a quaternion x, y, z, w, in numpy or in torch."""
    x, y, z, w = q; a, b, c = v[..., 0], v[..., 1], v[..., 2]; r, s, t = 2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a); new = (a+w*r+y*t-z*s, b+w*s+z*r-x*t, c+w*t+x*s-y*r)
    if isinstance(v, np.ndarray): return np.stack(new, -1)
    import torch; return torch.stack(new, -1)


def strands_on(rgb, P, m, brows):
    """How much of a forehead dark, thin and long marks take up, in hundredths."""
    n = max(min(m.shape)//1024, 1); q, p, on = rgb[::n, ::n].astype(np.float32), P[::n, ::n], m[::n, ::n].astype(bool); y = p[..., 1]-brows; on = on & (y > .008) & (y < .055) & (np.abs(p[..., 0]) < .045) & (p[..., 2] > 0)
    if on.sum() < 500: return 0.
    mm = .001/max(float(np.median(np.linalg.norm(np.diff(p, axis=1), axis=2)[on[:, 1:] & on[:, :-1]])), 1e-7); Y = cv2.GaussianBlur(q@np.array([.3, .59, .11], np.float32), (0, 0), max(.15*mm, .6)); r = max(int(1.7*mm), 1); hat = (cv2.morphologyEx(Y, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)))-Y)/np.maximum(Y, 1)
    k, lab, st, _ = cv2.connectedComponentsWithStats(((hat > .08) & on).astype(np.uint8), connectivity=8); long_ = np.hypot(st[:, cv2.CC_STAT_WIDTH], st[:, cv2.CC_STAT_HEIGHT]) > 4*mm; long_[0] = False; return 100*float((long_[lab] & on).sum()/on.sum())


def neck_and_behind(P, N, m, eyes, chin, ear, ear_size=(.040, .024)):
    """0 to 1: the underside of a jaw, the neck, and the cheek behind the face as far up as the eyes, but not an ear. Heights in metres; `ear`: height and depth of its middle."""
    s = lambda q: (lambda t: t*t*(3-2*t))(np.clip(q, 0, 1)); y = P[..., 1]; round_ = np.abs(np.arctan2(P[..., 0], P[..., 2]-ear[1]+.004)); e = ((y-ear[0])/ear_size[0])**2+((P[..., 2]-ear[1])/ear_size[1])**2
    front = float(P[..., 2][m & (np.abs(y-chin-.004) < .004)].max()); back = s((front-.022-P[..., 2])/.02); w = np.maximum.reduce([s((chin+.004-y)/.014), np.maximum(s((-N[..., 1]-.25)/.3)*s((eyes-.060-y)/.02), s((chin+.034-y)/.02))*back, s((round_-1.05)/.35)*s((eyes-.006-y)/.02)]); return (w*np.where((np.abs(P[..., 0]) > .058) & (y > chin), s((e-1)/.5), 1)*m).astype(np.float32)


def shade_on(rgb, w):
    """How uneven the broad tone of a neck is, in hundredths of it: a tenth of it is darker and a tenth lighter by this much."""
    n = max(w.shape[0]//512, 1); q, v = cv2.blur(rgb.astype(np.float32), (4*n+1, 4*n+1))[::n, ::n]@np.array([.3, .59, .11], np.float32), cv2.erode(w[::n, ::n], np.ones((9, 9))) > .9
    return 100*float(np.subtract(*np.quantile(q[v], [.9, .1]))/2/np.median(q[v])) if v.sum() > 200 else float('nan')


def one_light(rgb, P, w, keep=.18, wide=.011):
    """Neck and jaw without the shade and the loose hair that lay on them in the pictures: painted into skin they stay where they are when the light goes round. The broad tone
    becomes one, of which `keep` stays as it was; pores and small spots stay."""
    S = w.shape[0]; n = max(S//1024, 1); q, v = rgb[::n, ::n].astype(np.float32), w[::n, ::n]; on = P[::n, ::n, 1] != 0; mm = np.linalg.norm(np.diff(P[::n, ::n], axis=1), axis=2)[on[:, 1:] & on[:, :-1]]; r = wide/max(float(np.median(mm)), 1e-6); Y = q@np.array([.3, .59, .11], np.float32); k = v > .6
    if k.sum() < 500: return rgb
    lo, hi = np.quantile(Y[k], [.68, .92]); tone = np.median(q[k & (Y >= lo) & (Y <= hi)], 0); mask = (Y > 1).astype(np.float32); soft = cv2.GaussianBlur(q*mask[..., None], (0, 0), r)/np.maximum(cv2.GaussianBlur(mask, (0, 0), r), 1e-3)[..., None]
    goal = np.exp(keep*np.log(np.maximum(soft, 1))+(1-keep)*np.log(tone)).astype(np.float32); out = rgb.astype(np.float32).copy(); near = max(.0016/wide*r*n, 1)
    for c in range(3):          # one colour at a time: four of these pictures at once are gigabytes
        x = rgb[..., c].astype(np.float32); fine = np.clip(x/np.maximum(cv2.GaussianBlur(x, (0, 0), near), 1), .93, 1.05); out[..., c] += w*(cv2.resize(goal[..., c], (w.shape[1], S), interpolation=cv2.INTER_CUBIC)*fine-x)
    return out


def chin_of(line, eyes, chin):
    """The front of the chin on a profile that looks to the right, pixels, or None. `eyes`, `chin`: the rows of both in the picture from the front, and from them no more than how long the face is:
    the head may lie higher or lower in the other picture, so heights are counted from the tip of its own nose, which is three tenths of the way down."""
    long = chin-eyes; c = line[(line[:, 1] > eyes) & (line[:, 1] < eyes+.70*long)]
    if not len(c): return None
    top = c[c[:, 0].argmax(), 1]-.30*long; c = line[(line[:, 1] > top+.86*long) & (line[:, 1] < top+long)]; return c[c[:, 0].argmax()] if len(c) else None


def on_the_nape(P, cloth, neck, wide=.0016, below=.028, beside=.062):
    """1 where cloth lies on the nape, above the collar of any shirt, and a little round it: from `below` the joint of the neck upwards and `beside` it, metres. The rest of what is worn stays:
    nobody is bare under their clothes."""
    near = (np.abs(P[..., 0]-neck[0]) < beside) & (P[..., 1] > neck[1]-below) & (P[..., 2] < neck[2]+.01); return cv2.dilate((cloth & near).astype(np.uint8), np.ones((15, 15), np.uint8))*near
