"""The wall round the car as one sheet, from the middle of the tail (u = 0) along the right side to the middle of the nose.

Every measured place becomes a reach: how far the wall stands from the car's spine, along a perimeter coordinate s and a height y.
Behind and ahead of the axles s turns round a point on the spine, between them it runs along the car. The pressed shapes of tail
and nose are given as profiles (numbers beside them say where they come from); a thin plate then takes up what they miss."""
from kit import *
from scipy.interpolate import PchipInterpolator, RBFInterpolator
from vehicles.sheet import Sheet

ZE, TURN = 1.25, .95
S1 = TURN * np.pi / 2; S2 = S1 + 2 * ZE; S3 = S2 + S1


def to_wall(P):
    """(s, y, reach) of places on the right half."""
    P = np.atleast_2d(P); x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; r = np.where(np.abs(z) > ZE, np.hypot(x, np.abs(z) - ZE), x)
    t = np.arctan2(x, np.maximum(np.abs(z) - ZE, 0)) * TURN
    return np.c_[np.where(z > ZE, t, np.where(z < -ZE, S3 - t, S1 + ZE - z)), y, r]


def from_wall(s, y, r):
    t = np.where(s < S1, s, S3 - s) / TURN; mid = (s >= S1) & (s <= S2)
    return np.stack([np.where(mid, r, r * np.sin(t)), y, np.where(mid, ZE - (s - S1), np.where(s < S1, 1, -1) * (ZE + r * np.cos(t)))], -1)


soft = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# The tail's middle section, as distance behind z = 2.035: marks (badge, plate, sensors, reflector) and the outline in the side view.
TAIL = A([(.25, -.06), (.295, -.012), (.315, .000), (.336, .003), (.350, -.040), (.435, -.030), (.458, .034), (.57, .055), (.62, .040), (.668, .021), (.76, -.004), (.893, -.010), (.907, .044), (.945, .040), (1.022, -.020), (1.064, -.007), (1.074, -.004), (1.112, -.010), (1.121, -.024), (1.165, -.105), (1.215, -.225)])
NOSE = A([(.20, -.04), (.245, .004), (.258, .020), (.273, .024), (.300, .008), (.36, -.008), (.50, .000), (.65, .006), (.72, .000), (.78, -.03), (.90, -.10)])


_y = np.arange(.1, 1.4, .002)
_k = np.exp(-np.arange(-.05, .0501, .002) ** 2 / 2 / .016**2); _k /= _k.sum()
_blunt = lambda t: np.convolve(np.pad(np.interp(_y, *t.T), 25, mode="edge"), _k, "valid")
BLUNT, NOSE_BLUNT = _blunt(TAIL), _blunt(NOSE); _w = np.clip((_y - .30) / .06, 0, 1); NOSE_BLUNT = NOSE_BLUNT * _w + np.interp(_y, *NOSE.T) * (1 - _w)


def crisp(s, y):
    """What the sheet, with its smooth knots, leaves out of the tail's folds: body.py presses it in."""
    return (pressed(s, y, True) - pressed(s, y)) * soft(0, .035, top(s) - y)


def pressed(s, y, sharp=False):
    tail = np.interp(y, *TAIL.T) if sharp else np.interp(y, _y, BLUNT); nose = np.interp(y, _y, NOSE_BLUNT); a = s / TURN; b = (S3 - s) / TURN
    up = 1 - soft(np.radians(44), np.radians(64), a); low = 1 - soft(np.radians(48), np.radians(70), a); k = np.where(y < .60, low, np.where(y > .68, up, low + (up - low) * (y - .60) / .08))
    shelf = soft(.625, .57, y) * .042 * soft(np.radians(25), np.radians(40), a) * (1 - soft(np.radians(48), np.radians(62), a)) * soft(.25, .4, y) * soft(.80, .72, y)     # the bumper stands out further from the lamp's corner than in the middle
    # The quarter panel rolls in to the black panel's edge, 0.2 m over its last hand's breadth (its upper edge and the gap beside the rear door are measured).
    roll = np.interp(top(s) - y, [-.02, 0, .04, .08, .13, .20], [-.25, -.215, -.125, -.060, -.015, 0]) * soft(np.radians(42), np.radians(55), a) * (1 - soft(np.radians(80), np.radians(95), a) * .9)
    return (tail * k + shelf + roll) * (s < S1) + nose * (1 - soft(np.radians(35), np.radians(70), b)) * (s > S2)


L = LINES
def chain(*lines):
    q = to_wall(np.vstack(lines)); q = q[np.argsort(q[:, 0])]; k = np.r_[True, np.diff(q[:, 0]) > 1e-4]; return q[k, 0], q[k, 1]


TOP = chain([(0, 1.212, 1.82), (.35, 1.216, 1.80)], L["gate"][:1], [(.655, 1.232, 1.48)], L["belt"], L["hood_s"], L["hood_f"][L["hood_f"][:, 0] > .2], [(.10, .781, -2.09), (0, .777, -2.098)])
LOW = (A([0, .5, .9, 1.25, S1 + .3, S1 + .5, S2 - .4, S2 + .1, S3 - 1.15, S3 - .85, S3 - .6, S3 - .3, S3]), A([.24, .24, .235, .24, .21, .205, .205, .20, .20, .20, .20, .205, .205]))
top = lambda s: np.interp(s, *TOP)
low = lambda s: PchipInterpolator(*LOW)(s)


# How far the door skin stands from the spine, by the depth below its upper edge: the gap between the doors, solved in eleven photographs.
DOOR = PchipInterpolator([-.05, 0, .06, .117, .188, .261, .34, .42, .50, .567, .63, .69, .78, .92], [.74, .774, .822, .857, .878, .883, .880, .875, .866, .859, .860, .871, .877, .862])


def rough(s, y):
    """The wall without its pressings: only a start for the thin plate."""
    end = np.interp(s, TURN * np.radians([0, 20, 41, 55, 70, 90]), [.80, .83, .93, .98, .92, .885]) * (s < S1) + np.interp(S3 - s, TURN * np.radians([0, 20, 35, 45, 55, 70, 90]), [.88, .93, 1.0, .99, .95, .89, .865]) * (s > S2)
    mid = DOOR(np.clip(top(s) - y, -.05, .92)); f = .862 - .3 * np.maximum(.04 - (top(s) - y), 0)
    k = soft(S1 + ZE + .85, S1 + ZE + 1.15, s); mid = mid * (1 - k) + f * k
    k = soft(S1 - .25, S1 + .15, s) * (1 - soft(S2 - .15, S2 + .25, s)); end = np.where((s >= S1) & (s <= S2), np.where(s < S1 + ZE, .885, .865), end)
    return end * (1 - k) + mid * k


# Lines that run level are measured well in height and badly in depth, because all photographs were taken from one height:
# only their ends and marks count. The others count along their whole length.
WHOLE = dict(belt=.5, clad=.25, sill=.2, arch_f=.4, arch_r=.4, door_a=.4, door_b=.4, door_c=.4, gap_q=.5, gap_f=.5, hood_s=1, gate=1, tail_low=2, facet=1, lamp_o=1, lamp_b=.6, lamp_s=1, lampP_b=.4, bar_bq=1, bar_lv=.5, grille=.1)
MORE = dict(brR=1, brb=1, rfR=1, siR=1, soR=1, vf0=1, vf1=1, gcR=4, gbR=1, sfR=1, hpR=0, blkR=1, bfb=1, fpR=0, hf0R=.1, hf1R=.1, hr0R=.1, hr1R=.1, bar_rR=1, bar_fR=1)
# Places read off the outline in the side view, where the sight line grazes the tail's corner near x = .62 and the nose near x = .35: (x, y, z).
Z0 = [(.62, y, z) for y, z in ((1.10, 2.155), (1.061, 2.162), (1.014, 2.128), (.959, 2.181), (.924, 2.218), (.890, 2.224))]
Z0 += [(.68, y, z) for y, z in ((.508, 2.250), (.445, 2.250), (.361, 2.205), (.304, 2.170), (.259, 2.140))]
Z0 += [(.35, y, z) for y, z in ((.731, -2.133), (.689, -2.14), (.547, -2.142), (.427, -2.161), (.371, -2.162), (.30, -2.153), (.23, -2.192), (.201, -2.179))]
_c = CAMS["right"].place
GRAZE = [tuple(_c + (A([0, y, z]) - _c) * (1 - x / _c[0])) for x, y, z in Z0]      # y, z: where the sight line meets the middle of the car

def places():
    P, w = [], []
    for n, k in WHOLE.items():
        q = LINES[n]; q = q[q[:, 2] > -1.79] if n == "arch_f" else q; P.append(q[::4]); w += [k] * len(q[::4])
    for n, k in MORE.items():
        if k: P.append(MARKS[n][None]); w.append(k)
    P.append(A(GRAZE)); w += [1] * len(GRAZE)
    # The quarter panel's upper edge beside the black panel, and its shoulder and the bumper's flank as the rear view shows them against the background.
    q = A([(.678, 1.238, 1.32), (.660, 1.234, 1.46), (.640, 1.228, 1.62)]); P.append(q); w += [2] * 3
    for p, z in (([(1020, 750), (1100, 800), (1170, 845)], 1.52), ([(1215, 960), (1240, 1030), (1270, 1130), (1285, 1250)], 1.40), ([(1290, 1660), (1270, 1820), (1230, 1950), (1180, 2060)], 1.80)):
        c = CAMS["rear"]; d = c.sight(A(p, float) * 861.4 / 1560 + [1450, 420]); q = c.place + d * ((z - c.place[2]) / d[:, 2])[:, None]; P.append(q); w += [1] * len(q)
    # Between the measured gaps a door is all but straight along the car (its reflections run level): a guess, with 6 mm of belly, tied to the handles' ends.
    a, b, c = L["door_a"], L["door_b"], np.vstack([L["door_c"], [(.892, .75, 1.20), (.884, .60, 1.20), (.884, .45, 1.20)]])
    for f, g, ts in ((a, b, (.33, .66)), (b, c, (.35, .7))):
        for t in ts:
            for y in np.arange(.36, 1.08, .06):
                e, h = [A([np.interp(y, q[::-1, 1] if q[0, 1] > q[-1, 1] else q[:, 1], q[::-1, i] if q[0, 1] > q[-1, 1] else q[:, i]) for i in (0, 2)]) for q in (f, g)]; m = e * (1 - t) + h * t; P.append(A([(m[0] + .006, y, m[1])])); w.append(.2)
    P.append(A([(.872, y, z) for y in (.35, .55) for z in (-1.5, -1.3, -1.1)] + [(.888, y, z) for y in (.38, .56) for z in (1.15, 1.35, 1.52)])); w += [.2] * 12
    # The middle of the tail and the nose, held to their profile.
    c = [(0, y, 2.035 + d) for y, d in TAIL[1:]] + [(0, y, -2.13 - d) for y, d in NOSE[:-2]]; P.append(A(c)); w += [.5] * len(c)
    q = LINES["hood_f"][::8].copy(); q = q[q[:, 0] > .2]; P.append(q); w += [.5] * len(q); P.append(A([(0, .777, -2.098)])); w.append(1)
    return np.vstack(P), A(w, float)


SMOOTH = float(os.environ.get('SMOOTH', .05))


def wall():
    P, w = places(); q = to_wall(P); d = q[:, 2] - rough(q[:, 0], q[:, 1]) - pressed(q[:, 0], q[:, 1])
    # Doors: a low polynomial first, so that no measured line leaves a wave in the reflections; then what it misses, held loosely.
    side = lambda s, y: soft(S1 - .35, S1 + .05, s) * (1 - soft(S1 + ZE + .85, S1 + ZE + 1.15, s))
    terms = lambda s, y: np.stack([(s - S1 - ZE) ** i * (top(s) - y - .4) ** j for i in range(4) for j in range(4)], 1)
    k = side(q[:, 0], 0); on = k > .5; hold = lambda a: np.sqrt(a[on])[:, None]; coef = np.linalg.lstsq(np.vstack([terms(q[on, 0], q[on, 1]) * hold(w), 1e-3 * np.eye(16)]), np.r_[d[on] * hold(w)[:, 0], np.zeros(16)], rcond=None)[0]
    plain = lambda s, y: side(s, y) * (terms(s, y) @ coef); d = d - plain(q[:, 0], q[:, 1]); w = np.where(q[:, 1] > top(q[:, 0]) - .05, 2, w * (1 - .75 * k)); print("door sheet misses its lines by", round(np.median(np.abs(d[on])) * 1e3, 1), "mm")
    # Even on both sides of the centre plane.
    Q = np.vstack([q[:, :2], q[q[:, 0] < .5, :2] * [-1, 1], [2 * S3, 0] + q[q[:, 0] > S3 - .5, :2] * [-1, 1]]); D = np.r_[d, d[q[:, 0] < .5], d[q[:, 0] > S3 - .5]]; W = np.r_[w, w[q[:, 0] < .5], w[q[:, 0] > S3 - .5]]
    f = RBFInterpolator(Q, D, smoothing=SMOOTH / W, kernel="thin_plate_spline")
    return lambda s, y: rough(s, y) + pressed(s, y) + plain(s, y) + f(np.c_[s, y])


def rows():
    """Where the sheet's knots lie across: v is the share of the height, close together where the tail and the nose are folded."""
    y = [.295, .307, .318, .334, .347, .36, .40, .436, .45, .465, .51, .57, .62, .668, .72, .80, .87, .888, .902, .915, .945, .98, 1.022, 1.055, 1.07, 1.09, 1.112, 1.125, 1.165, 1.212]
    return (A(y) - y[0]) / (y[-1] - y[0])


def band():
    reach = wall()

    def init(u, v):
        t, b = top(u), low(u); y = b + (t - b) * v; return from_wall(u, y, reach(u, y))

    bu = np.r_[np.linspace(0, .5, 7), np.linspace(.5, 1.5, 15)[1:], np.linspace(1.5, S2, 16)[1:], np.linspace(S2, S3 - .3, 16)[1:], np.linspace(S3 - .3, S3, 5)[1:]]
    S = Sheet(bu, rows(), init, 420, 230)
    # Both ends cross the centre plane squarely, so that no crease shows where the halves meet.
    C = S.C.reshape(S.nu, S.nv, 3)
    for on, beside in ((0, 1), (-1, -2)): C[beside, :, 1:] = C[on, :, 1:] = (C[on, :, 1:] + C[beside, :, 1:]) / 2; C[on, :, 0] = 0
    S.C = C.reshape(-1, 3); S.grid()
    if ((S.P - [0, .7, 0]) * S.N).sum(1).mean() < 0: S.sign = -1; S.grid()
    return S, reach


if __name__ == "__main__":
    import pickle
    S, reach = band(); del S.g, S.F; pickle.dump(S, open(WORK / "band.pkl", "wb"))
    P, w = places(); d = S.foot(P)[2]; print("places", len(P), "median mm", round(np.median(d) * 1e3, 1), "95%", round(np.percentile(d, 95) * 1e3, 1), "max", round(d.max() * 1e3, 1))
    i = np.argsort(-d)[:12]; print(np.c_[P[i], d[i] * 1e3].round(3).tolist())
    print("width", S.P[:, 0].max() * 2, "length", S.P[:, 2].min(), S.P[:, 2].max(), S.P[:, 2].max() - S.P[:, 2].min())
