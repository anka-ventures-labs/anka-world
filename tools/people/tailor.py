"""The top of a pair of trousers, made: a long shirt hid it from the scanner, and a shirt that is tucked in shows it.

Waistband, fly, button, belt loops, slanted front pockets and welted back pockets at the sizes such trousers have.
Nothing here is captured. Everything is drawn in metres on the garment in the rest pose, as a height map with a
little shade, and only from the waistband down to where the captured cloth begins to carry its own.
"""
import numpy as np, cv2
BAND = .037


def line(x, y, pts):
    """Distance to a polyline."""
    out = np.full(x.shape, 9., np.float32)
    for (a, b), (c, d) in zip(pts, pts[1:]):
        l = (c-a)**2+(d-b)**2; t = np.clip(((x-a)*(c-a)+(y-b)*(d-b))/l, 0, 1); out = np.minimum(out, np.hypot(x-a-t*(c-a), y-b-t*(d-b)))
    return out


def trousers(C, r, P, m, top, mid, rng):
    """C colour, r slope along u and v, P where each texel lies, m which are cloth, `top` the height of the upper edge,
    `mid` (x, z) of the waist. Returns the new colour, slope and how high the edge lies over every point."""
    x, z = P[..., 0]-mid[0], P[..., 2]-mid[1]; t = top-P[..., 1]; front = z > 0; a = np.arctan2(x, z); at = m & (t < .24) & (t > -.03); wide = {}
    ring = at & (np.abs(t-.018) < .012); R = np.median(np.hypot(x, z)[ring]) if ring.any() else .15; u = np.where(front, x, np.sign(x)*(np.pi*R-np.abs(x)))          # along the front, or round from the back
    bump = lambda d, w: np.exp(-(d/w)**2); lip = lambda d, w: 1/(1+np.exp(np.clip(-d/w, -30, 30)))
    h = np.zeros(t.shape, np.float32); shade = h.copy(); thread = h.copy(); dash = lambda s: (np.sin(s*2*np.pi/.0032) > -.35)*1.
    band = at & (t < BAND+.01)
    h += .0011*lip(BAND-t, .0005)*at; shade -= .30*bump(t-BAND-.0008, .0011)*at; shade -= .10*bump(t-BAND-.003, .004)*at          # the band lies on the cloth
    for k in (BAND-.0022, .0024): thread += bump(t-k, .00045)*dash(np.where(front, x, u))*at
    # the fly: its edge on the middle line, a J of stitches beside it, a button above
    f = at & front; J = [(.031, BAND), (.031, .125), (.026, .145), (.014, .160), (.001, .166)]
    d = line(x, t, J); thread += bump(d, .0005)*f*dash(t+x); h -= .0003*bump(d, .0014)*f; edge = f & (t > BAND-.002) & (t < .170); h += .0009*lip(x, .0006)*edge*(x < .02)*np.clip((.170-t)/.01, 0, 1); shade -= .28*bump(x+.0008, .0010)*edge
    d = np.hypot(x-.008, t-BAND/2); b = f & (d < .010); h += .0016*lip(.0072-d, .0004)*f; shade += b*(.10*(d < .0068)-.22*bump(d-.0082, .0011)); shade -= .5*f*sum(bump(np.hypot(x-.008-i, t-BAND/2-j), .0008) for i in (-.0014, .0014) for j in (-.0014, .0014)); d = np.where(f & (x < 0) & (x > -.02), np.abs(t-BAND/2), 9)
    # loops: narrow straps over the band
    for side, k in [(True, .088), (True, -.088), (False, .0), (False, .098), (False, -.098)]:
        s = (x-k) if side else (np.sign(x)*(np.pi*R-np.abs(a)*R)*0+x-k); on = at & (front == side); e = np.minimum(.0052-np.abs(s), np.minimum(t+.0005, .049-t)); h += .0016*lip(e, .0004)*on; shade -= .26*bump(e+.0008, .0010)*on; thread += (bump(np.abs(s)-.0032, .0004)*dash(t)*(e > .0008)+bump(t-.0455, .0006)*(np.abs(s) < .0042))*on
    # slanted front pockets, welted ones at the back
    for q in (-1, 1):
        L = [(q*.108, BAND), (q*.128, .10), (q*.142, .175)]; d = line(x, t, L); on = at & front; n = np.interp(t, [BAND, .10, .175], [.108, .128, .142]); inside = (q*x-n); h += .0009*lip(-inside, .0006)*on*(t > BAND)*(t < .175)*(np.abs(inside) < .02)*(1-np.clip(np.abs(inside)/.02, 0, 1)); shade -= .30*bump(d-.0004, .0011)*on; thread += bump(d-.006, .0005)*(inside < 0)*dash(t)*on*(t < .172)
        on = at & ~front; s, v = x-q*.078, t-.098; e = np.minimum(.066-np.abs(s), .0055-np.abs(v)); h += .0008*lip(e, .0004)*on; shade -= .24*bump(e+.0007, .0010)*on; shade -= .30*bump(v, .0006)*(np.abs(s) < .064)*on
    k = np.clip((.235-t)/.03, 0, 1)*at; h *= k; shade *= k; thread *= k
    C = C*(1+shade[..., None]).clip(.3, 1.3); C = C*(1-.16*thread[..., None])
    # slope from height, in metres along both ways of the picture
    du, dv = np.linalg.norm(np.gradient(P, axis=1), axis=2), np.linalg.norm(np.gradient(P, axis=0), axis=2); ok = at & (du > 1e-7) & (dv > 1e-7) & (du < .004) & (dv < .004); inner = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for i, (g, l, s) in enumerate(((np.gradient(h, axis=1), du, -1), (np.gradient(h, axis=0), dv, 1))): r[..., i] = np.where(ok & inner, np.clip(r[..., i]+s*g/np.maximum(l, 1e-7), -.7, .7), r[..., i])
    return C, r
