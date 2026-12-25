"""The wall round the car as one surface, from the middle of the tail (u = 0) along the right side to the middle of the nose.

Every measured place becomes a reach: how far the wall stands from the car's spine, along a perimeter coordinate s and a height y.
Behind and ahead of the axles s turns round a point on the spine, between them it runs along the car. The pressed shapes of tail and
nose are given as profiles, sharp at their folds (numbers beside them say where they come from). Low polynomials take up what they miss,
and a thin plate the rest: whatever is left as a wave shows in the paint."""
from kit import *
from scipy.interpolate import CubicSpline, PchipInterpolator, RBFInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter
from scipy.spatial import cKDTree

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
# Smooth between two folds, sharp at them.
TAIL_PARTS = [[(.25, -.06), (.295, -.012), (.318, .000), (.336, .003)], [(.336, .003), (.350, -.040)], [(.350, -.040), (.40, -.037), (.436, -.029)], [(.436, -.029), (.456, .034)],
    [(.456, .034), (.50, .048), (.565, .055)], [(.565, .055), (.62, .040), (.668, .021)], [(.668, .021), (.70, .008), (.76, -.003), (.83, -.008), (.897, -.008)], [(.897, -.008), (.905, .034)],
    [(.905, .034), (.913, .043), (.928, .046), (.948, .038)], [(.948, .038), (.985, .009), (1.022, -.020)], [(1.022, -.020), (1.066, -.006)], [(1.066, -.006), (1.112, -.012)],
    [(1.112, -.012), (1.138, -.020), (1.158, -.042), (1.182, -.080), (1.209, -.135), (1.224, -.165), (1.250, -.225)]]      # this last one from the outline, 6 to 10 cm behind where it touches the corner


def bow(part):
    """One even bend from fold to fold, as near as it gets to the marks between them. A curve through all of them changes its bend every few centimetres, and paint shows that before it shows 4 mm."""
    q = A(part); (a, p), (b, r) = q[0], q[-1]; straight = lambda y: p + (r - p) * (y - a) / (b - a); k = (q[:, 0] - a) * (q[:, 0] - b); c = k @ (q[:, 1] - straight(q[:, 0])) / max(k @ k, 1e-12)
    return lambda y: straight(y) + c * (y - a) * (y - b)


_t = [(y, float(bow(q)(y))) for q in TAIL_PARTS for y in np.arange(q[0][0], q[-1][0], .002)] + [TAIL_PARTS[-1][-1]]
TAIL = A(_t)
NOSE = A([(.20, -.04), (.245, .004), (.258, .020), (.273, .024), (.300, .008), (.36, -.008), (.50, .000), (.65, .006), (.72, .000), (.78, -.03), (.90, -.10)])


_y = np.arange(.1, 1.4, .002)
_k = np.exp(-np.arange(-.05, .0501, .002) ** 2 / 2 / .016**2); _k /= _k.sum()
_blunt = lambda t: np.convolve(np.pad(np.interp(_y, *t.T), 25, mode="edge"), _k, "valid")
BLUNT, NOSE_BLUNT = _blunt(TAIL), _blunt(NOSE); _w = np.clip((_y - .30) / .06, 0, 1); NOSE_BLUNT = NOSE_BLUNT * _w + np.interp(_y, *NOSE.T) * (1 - _w)


# The black V stands level with the bar above it, over the hollow and into a notch of the ledge.
VEE = PchipInterpolator([.88, .95, .99, 1.07, 1.112, 1.30], [-.012, -.001, .008, -.004, -.012, -.012])


# Beside the painted insert the bumper's flank runs straight from the lip up to the belly.
FLANK = PchipInterpolator([.10, .25, .295, .336, .40, .456, .50], [-.06, -.06, -.012, .003, .018, .033, .046])


def pressed(s, y, sharp=False, vee=False):
    tail = VEE(y) if vee else np.interp(y, *TAIL.T) if sharp else np.interp(y, _y, BLUNT); nose = np.interp(y, _y, NOSE_BLUNT); a = s / TURN; b = (S3 - s) / TURN; tail = np.where(y < .50, tail + (FLANK(np.clip(y, .10, .50)) - tail) * soft(np.radians(37), np.radians(45), a), tail)
    up = 1 - (lambda t: soft(np.radians(44), np.radians(66), a) * t + soft(np.radians(40), np.radians(58), a) * (1 - t))(soft(.90, 1.02, y)); t = soft(1.11, 1.16, y); up = up * (1 - t) + (1 - soft(np.radians(56), np.radians(84), a)) * t      # beside the glass the tail leans forward as far as its corner
    low = 1 - soft(np.radians(54), np.radians(78), a); k = np.where(y < .60, low, np.where(y > .68, up, low + (up - low) * (y - .60) / .08))
    shelf = soft(.625, .57, y) * .060 * soft(np.radians(25), np.radians(42), a) * (1 - soft(np.radians(54), np.radians(76), a)) * soft(.25, .4, y) * soft(.80, .72, y)     # the bumper stands out further from the lamp's corner than in the middle
    return (tail * k + shelf) * (s < S1) + nose * (1 - soft(np.radians(35), np.radians(70), b)) * (s > S2)


L = LINES
def chain(*lines):
    q = to_wall(np.vstack(lines)); q = q[np.argsort(q[:, 0])]; k = np.r_[True, np.diff(q[:, 0]) > 1e-4]; return q[k, 0], q[k, 1]


TOP = chain([(0, 1.212, 1.82), (.35, 1.216, 1.80)], L["gate"][:1], [(.655, 1.232, 1.48)], L["belt"], L["hood_s"], L["hood_f"][L["hood_f"][:, 0] > .2], [(.10, .781, -2.09), (0, .777, -2.098)])
# The bonnet's two edges run past each other by 2 cm at its corner; where they did, the edge jumped and frayed everything cut along it.
_c = to_wall(L["hood_f"][:1])[0, 0]; _a, _b = to_wall(L["hood_s"]), to_wall(L["hood_f"][L["hood_f"][:, 0] > .2]); _a, _b = _a[_a[:, 0] < _c - .010], _b[_b[:, 0] > _c + .010]
_k = (TOP[0] < _a[:, 0].min()) | (TOP[0] > _b[:, 0].max()); _q = np.vstack([np.stack(TOP, 1)[_k], _a[:, :2], _b[:, :2]]); _q = _q[np.argsort(_q[:, 0])]; TOP = (_q[:, 0], _q[:, 1])
LOW = (A([0, .4, .8, 1.15, 1.45, S1 + .15, S1 + .4, S1 + .7, S2 - .4, S2 + .1, S3 - 1.15, S3 - .85, S3 - .6, S3 - .45, S3 - .3, S3]), A([.292, .291, .288, .282, .268, .252, .238, .232, .235, .235, .235, .238, .243, .247, .249, .250]))
top = lambda s: np.interp(s, *TOP)
low = lambda s: PchipInterpolator(*LOW)(s)
# The shape below the edge follows it without its corners, or each of them would run down the door as a wave.
_s = np.arange(-.6, S3 + .6, .004); _e = np.interp(np.where(_s < 0, -_s, np.where(_s > S3, 2 * S3 - _s, _s)), *TOP); _g = np.exp(-np.arange(-.3, .3001, .004) ** 2 / 2 / .075**2); _e = np.convolve(np.pad(_e, 75, mode="edge"), _g / _g.sum(), "valid")
edge_of = lambda s: np.interp(s, _s, _e)


# How far the door skin stands from the spine, by the depth below its upper edge: the gap between the doors, solved in eleven photographs.
DOOR = PchipInterpolator([0, .20, .26, .34, .42, .50, .567, .63, .69, .78, .92], [.885, .885, .884, .880, .875, .866, .859, .860, .871, .877, .862])
# Near 90 degrees both plans follow a straight line along the car, or the bend would start with a jolt that a reflection shows.
# Towards its upper edge the skin rolls in, by the same curve all along; how far is measured: 0.11 m at the doors, twice that beside the black panel.
ROLL = PchipInterpolator([-.05, 0, .06, .117, .188, .27, .4], [1.35, 1, .57, .25, .06, 0, 0])
_how = PchipInterpolator(np.r_[-1, TURN * np.radians([38, 48, 58, 72, 90]), S1 + .30, S1 + .65, S1 + 9], [0, 0, .12, .21, .225, .19, .135, .111, .111])
_h = _how(np.clip(_s, -1, 9)); HOW = lambda s: np.interp(s, _s, _hs)
_hs = np.convolve(np.pad(_h, 75, mode="edge"), _g / _g.sum(), "valid")


PLAN_TAIL = CubicSpline(TURN * np.radians([0, 20, 41, 55, 68, 75, 80, 85, 90]), [.80, .83, .93, .98, .935, .9135, .8987, .8884, .885], bc_type=((1, 0), (1, 0)))
PLAN_NOSE = CubicSpline(TURN * np.radians([0, 20, 35, 45, 55, 68, 75, 80, 85, 90]), [.88, .93, 1.0, .99, .95, .910, .893, .8783, .8683, .865], bc_type=((1, 0), (1, 0)))


def rough(s, y):
    """The wall without its pressings: only a start for the thin plate."""
    d = edge_of(s) - y; roll = HOW(s) * ROLL(np.clip(d, -.05, .4))
    end = (PLAN_TAIL(np.clip(s, 0, S1)) - roll) * (s < S1) + PLAN_NOSE(np.clip(S3 - s, 0, S1)) * (s > S2); mid = DOOR(np.clip(d, 0, .92)) - roll; f = .862 - .3 * np.maximum(.04 - (edge_of(s) - y), 0)
    k = soft(S1 + ZE + .55, S1 + ZE + 1.25, s); mid = mid * (1 - k) + f * k
    k = soft(S1 - .45, S1 + .25, s) * (1 - soft(S2 - .25, S2 + .35, s)); end = np.where((s >= S1) & (s <= S2), np.where(s < S1 + ZE, .885 - roll, .865), end)
    return end * (1 - k) + mid * k


# Lines that run level are measured well in height and badly in depth, because all photographs were taken from one height:
# only their ends and marks count. The others count along their whole length.
WHOLE = dict(belt=.5, clad=.25, sill=.2, arch_f=.25, arch_r=.4, door_a=.4, door_b=.4, door_c=.4, gap_q=.5, gap_f=.3, hood_s=.7, gate=1, tail_low=2, facet=1, lamp_o=1, lamp_b=.6, lamp_s=1, lampP_b=.4, bar_bq=1, bar_lv=.5, grille=.1)
MORE = dict(brR=1, brb=1, rfR=1, siR=1, soR=1, vf0=1, vf1=1, gcR=4, gbR=1, sfR=1, hpR=0, blkR=1, bfb=1, fpR=0, hf0R=.1, hf1R=.1, hr0R=.1, hr1R=.1, bar_rR=1, bar_fR=1)
# The tail's outline in the side view, as pixels of right.jpg from the glass down to the bumper's lower edge, and how far from the middle of the car the sight line touches it there. It is
# never the middle: the camera stood level with the rear doors, so the corner hides the middle. `python3 skins.py touch` says where it is on the finished wall and what is missed.
TOUCH = [(388, 895, .60), (371, 904, .59), (340, 920, .57), (314, 934, .56), (297, 946, .55), (288, 956, .55), (281, 959, .54), (273, 970, .55), (272, 976, .55), (275, 983, .55), (282, 996, .56), (289, 1012, .57), (289, 1016, .57), (275, 1032, .58),
    (262, 1043, .60), (243, 1062, .62), (240, 1071, .64), (239, 1084, .66), (251, 1110, .68), (260, 1124, .68), (264, 1144, .67), (271, 1163, .66), (271, 1172, .63), (268, 1182, .62), (253, 1207, .62), (247, 1224, .62), (247, 1242, .62), (248, 1248, .62),
    (238, 1268, .62), (224, 1292, .64), (223, 1316, .65), (225, 1344, .65), (242, 1379, .68)]
_c = CAMS["right"].place


def met(clicks):
    """The places in space of rows (pixel, pixel, distance from the middle of the car) on the outline in the side view."""
    q = A(clicks, float); d = CAMS["right"].sight(q[:, :2]); return _c + d * ((q[:, 2] - _c[0]) / d[:, 0])[:, None]


GRAZE = [tuple(q) for q in met(TOUCH)]
# Lower down and at the nose near x = .35 the same, noted as (x, y, z) with y, z where the sight line meets the middle of the car.
Z0 = [(.68, y, z) for y, z in ((.445, 2.250), (.361, 2.205), (.304, 2.170), (.259, 2.140))]
Z0 += [(.35, y, z) for y, z in ((.731, -2.133), (.689, -2.14), (.547, -2.142), (.427, -2.161), (.371, -2.162), (.30, -2.153), (.23, -2.192), (.201, -2.179))]
GRAZE += [tuple(_c + (A([0, y, z]) - _c) * (1 - x / _c[0])) for x, y, z in Z0]


def seen_right(q, edge, till, one=1):
    """A line that runs level, or up beside the glass, is measured badly in depth by the views from behind. The side view tells it: each place slides along the rear view's sight line until it lies on `edge` there.
    Places from `till`[1] on stay, those up to `till`[0] go all the way; the two are x, or with `one` = 2 heights from above."""
    edge = A(edge, float); edge = edge[np.argsort(edge[:, 1])]; c = CAMS["rear"].place; way = (q - c) / np.abs(q - c)[:, 2:]; t = np.linspace(-.02, .09, 111)
    far = np.stack([np.abs((lambda a: a[:, 0] - np.interp(a[:, 1], edge[:, 1], edge[:, 0]))(CAMS["right"].project(q - way * u)[0])) for u in t], 1)
    t = t[far.argmin(1)] * (soft(till[1], till[0], q[:, 0]) if one == 1 else soft(till[1], till[0], q[:, 1])); i = np.argsort(q[:, one - 1]); t[i] = gaussian_filter(t[i], 6, mode="nearest"); return q - way * t[:, None]


LINES["tail_low"] = seen_right(LINES["tail_low"], [(247, 1224), (248.2, 1246.5), (251.2, 1261.2), (258.5, 1272.9), (268.8, 1283.2), (280.6, 1290), (293.8, 1295.9), (304.1, 1297.1)], (.74, .80))
LINES["gate"] = seen_right(LINES["gate"], [(281, 959), (297, 946), (314, 934), (339, 920), (366, 907), (389, 897), (393, 895)], (1.16, 1.12), 2)


def places():
    P, w = [], []
    for n, k in WHOLE.items():
        q = LINES[n]; q = q[q[:, 2] > -1.79] if n == "arch_f" else q; P.append(q[::4]); w += [k] * len(q[::4])
    for n, k in MORE.items():
        if k: P.append(MARKS[n][None]); w.append(k)
    P.append(A(GRAZE)); w += [30] * len(GRAZE)      # the outline is read to a pixel, 1.6 mm; most lines here are 10 to 40 mm unsure in depth
    # Under the glass nothing is measured between the middle and the corner, and a thin plate bulges where it is left alone. Inferred: one even bow.
    q = A([(x, y, 2.035 + np.interp(y, *TAIL.T) * (1 - (x / X) ** 2) + (Z - 2.035) * (x / X) ** 2) for X, y, Z in GRAZE[:6] for x in (.15, .3, .45)]); P.append(q); w += [2] * len(q)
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
    P.append(A([(.872, y, z) for y in (.35, .55) for z in (-1.5, -1.3, -1.1)] + [(.888, y, z) for y in (.38, .56) for z in (1.15, 1.35)])); w += [.2] * 10
    # The middle of the tail and the nose, held to their profile.
    c = [(0, y, 2.035 + d) for y, d in TAIL[5::12]] + [(0, y, -2.13 - d) for y, d in NOSE[:-2]]; P.append(A(c)); w += [.5] * len(c)
    q = LINES["hood_f"][::8].copy(); q = q[q[:, 0] > .2]; P.append(q); w += [.5] * len(q); P.append(A([(0, .777, -2.098)])); w.append(1)
    return np.vstack(P), A(w, float)


hold2 = lambda w: np.sqrt(w)[:, None]
SMOOTH = float(os.environ.get('SMOOTH', .12))      # more misses the lines by more, less shows each of their errors in the paint: .05 gives 4.5 mm in the median, .15 5.5, 1 gives 8


def wall():
    P, w = places(); q = to_wall(P); d = q[:, 2] - rough(q[:, 0], q[:, 1]) - pressed(q[:, 0], q[:, 1])
    # Doors: a low polynomial first, so that no measured line leaves a wave in the reflections; then what it misses, held loosely.
    side = lambda s, y: soft(S1 - .60, S1 + .20, s) * (1 - soft(S1 + ZE + .60, S1 + ZE + 1.35, s))
    terms = lambda s, y: np.stack([(s - S1 - ZE) ** i * (edge_of(s) - y - .4) ** j for i in range(4) for j in range(4)], 1)
    k = side(q[:, 0], 0); on = k > .5; hold = lambda a: np.sqrt(a[on])[:, None]; coef = np.linalg.lstsq(np.vstack([terms(q[on, 0], q[on, 1]) * hold(w), 1e-3 * np.eye(16)]), np.r_[d[on] * hold(w)[:, 0], np.zeros(16)], rcond=None)[0]
    plain = lambda s, y: side(s, y) * (terms(s, y) @ coef); d = d - plain(q[:, 0], q[:, 1]); w = np.where(q[:, 1] > top(q[:, 0]) - .05, 3, w * (1 - .75 * k)); print("door sheet misses its lines by", round(np.median(np.abs(d[on])) * 1e3, 1), "mm")
    # Tail and nose likewise: even across the car, so only even powers.
    parts = [plain]
    for at, turn in ((0, 1), (S3, -1)):
        near = lambda s, a=at: 1 - soft(np.radians(28) * TURN, np.radians(74) * TURN, np.abs(s - a)); even = lambda s, y, a=at: np.stack([(s - a) ** (2 * i) * (y - .65) ** j for i in range(3) for j in range(5)], 1)
        k = near(q[:, 0]); on = (k > .3); c = np.linalg.lstsq(np.vstack([even(q[on, 0], q[on, 1]) * hold2(w[on]), 3e-2 * np.eye(15)]), np.r_[d[on] * np.sqrt(w[on]), np.zeros(15)], rcond=None)[0]
        f_ = lambda s, y, c=c, near=near, even=even: near(s) * (even(s, y) @ c); d = d - f_(q[:, 0], q[:, 1]); parts.append(f_); w = np.where(q[:, 1] > top(q[:, 0]) - .02, w, w * (1 - .8 * k)); print("tail" if at == 0 else "nose", "misses by", round(np.median(np.abs(d[on])) * 1e3, 1), "mm")
    plain = lambda s, y: sum(g(s, y) for g in parts)
    # Even on both sides of the centre plane.
    Q = np.vstack([q[:, :2], q[q[:, 0] < .5, :2] * [-1, 1], [2 * S3, 0] + q[q[:, 0] > S3 - .5, :2] * [-1, 1]]); D = np.r_[d, d[q[:, 0] < .5], d[q[:, 0] > S3 - .5]]; W = np.r_[w, w[q[:, 0] < .5], w[q[:, 0] > S3 - .5]]
    f = RBFInterpolator(Q, D, smoothing=SMOOTH / W, kernel="thin_plate_spline")
    # What the lines ask for beyond the shapes above is smooth, so it is worked out on a coarse grid.
    gs, gy = np.arange(-.24, S3 + .25, .02), np.arange(.10, 1.36, .02); T = spline_filter(f(np.stack(np.meshgrid(gs, gy, indexing="ij"), -1).reshape(-1, 2)).reshape(len(gs), len(gy)))
    rest = lambda s, y: map_coordinates(T, [(s - gs[0]) / .02, (y - gy[0]) / .02], order=3, mode="nearest", prefilter=False)
    whole = lambda s, y, vee: rough(s, y) + pressed(s, y, True, vee) + plain(s, y) + rest(s, y)
    return lambda s, y, vee=False: whole(np.where(s < 0, -s, np.where(s > S3, 2 * S3 - s, s)), y, vee)      # beyond the middle, its own reflection


class Wall:
    """The reach as a surface with the ways of a sheet.Sheet: u runs along the perimeter, v from the lower edge to the upper. Knots would
    ripple beside the tail's folds, so the reach is kept on a grid of 4 by 2.5 mm."""
    sign = 1

    def __init__(self, reach, nu=560, nv=260, ds=.004, dy=.0025):
        gs, gy = np.arange(-.20, S3 + .201, ds), np.arange(.16, 1.30, dy); G, Y = np.meshgrid(gs, gy, indexing="ij"); self.at, self.d = (gs[0], gy[0]), (ds, dy)
        plan = np.where(gs < S1, PLAN_TAIL(np.abs(np.minimum(gs, S1))), np.where(gs > S2, PLAN_NOSE(np.abs(S3 - np.maximum(gs, S2))), .885 - .02 * (gs - S1) / (S2 - S1)))[:, None]
        # Evened over 5 cm along the car, for every fold runs that way; and only what departs from the plan, or straight flanks would bend where they become corners.
        self.field = spline_filter(gaussian_filter(reach(G.ravel(), Y.ravel()).reshape(G.shape) - plan, (13, 1.0), mode="nearest") + plan)
        self.tu, self.tv = A([0, S3]), A([0, 1.0]); self.gu, self.gv = np.linspace(0, S3, nu), np.linspace(0, 1, nv); self.shape = (nu, nv); U, V = np.meshgrid(self.gu, self.gv, indexing="ij"); self.U, self.V = U.ravel(), V.ravel()
        self.grid()
        if ((self.P - [0, .7, 0]) * self.N).sum(1).mean() < 0: self.sign = -1; self.N = -self.N

    def eval(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float); b = low(u); y = b + (top(u) - b) * v
        return from_wall(u, y, map_coordinates(self.field, [(u - self.at[0]) / self.d[0], (y - self.at[1]) / self.d[1]], order=3, mode="nearest", prefilter=False))

    def frame(self, u, v):
        # Along the car at a level height, not along v's curved rows: their corners are the edges', not the skin's.
        u, v = np.asarray(u, float), np.asarray(v, float); hu, hv = 1e-3, 1.2e-3; lo, hi = np.maximum(u - hu, 0), np.minimum(u + hu, S3); a = (self.eval(hi, v) - self.eval(lo, v)) / (hi - lo)[:, None]
        lo, hi = np.maximum(v - hv, 0), np.minimum(v + hv, 1); b = (self.eval(u, hi) - self.eval(u, lo)) / (hi - lo)[:, None]; n = np.cross(a, b)
        # At the centre plane the skin crosses squarely.
        n[(u < 2e-3) | (u > S3 - 2e-3), 0] = 0; return a, b, self.sign * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)

    def grid(self): self.P = self.eval(self.U, self.V); self.N = self.frame(self.U, self.V)[2]; self.tree = cKDTree(self.P); return self.P, self.N

    def foot(self, X, it=6):
        X = np.asarray(X, float); i = self.tree.query(X)[1]; u, v = self.U[i].copy(), self.V[i].copy()
        for _ in range(it):
            r = X - self.eval(u, v); a, c, _n = self.frame(u, v); E, F, G = (a * a).sum(1), (a * c).sum(1), (c * c).sum(1); p, q = (r * a).sum(1), (r * c).sum(1); D = E * G - F * F + 1e-12
            u = np.clip(u + np.clip((G * p - F * q) / D, -.02, .02), 0, S3); v = np.clip(v + np.clip((E * q - F * p) / D, -.05, .05), 0, 1)
        return u, v, np.linalg.norm(X - self.eval(u, v), axis=1)


def band():
    reach = wall(); return Wall(reach), reach


def touch(S):
    """For each place of TOUCH where its sight line comes nearest to the wall, and how many millimetres it passes outside it there (less than 0: it runs through the wall)."""
    x = np.linspace(.15, .86, 143)
    for px, py, _ in TOUCH:
        p = met(np.c_[np.full(143, px), np.full(143, py), x]); q = to_wall(p); r = map_coordinates(S.field, [(q[:, 0] - S.at[0]) / S.d[0], (np.clip(q[:, 1], .17, 1.29) - S.at[1]) / S.d[1]], order=3, mode="nearest", prefilter=False)
        j = int(np.argmin(q[:, 2] - r)); print((px, py, round(float(x[j]), 2)), "height", round(float(p[j, 1]), 3), "off", round(float(q[j, 2] - r[j]) * 1e3, 1), "mm")


if __name__ == "__main__":
    import pickle
    S, reach = band()
    if "touch" in sys.argv: touch(S); raise SystemExit
    pickle.dump(S, open(WORK / "band.pkl", "wb"))
    P, w = places(); d = S.foot(P)[2]; print("places", len(P), "median mm", round(np.median(d) * 1e3, 1), "95%", round(np.percentile(d, 95) * 1e3, 1), "max", round(d.max() * 1e3, 1))
    i = np.argsort(-d)[:12]; print(np.c_[P[i], d[i] * 1e3].round(3).tolist())
    print("width", S.P[:, 0].max() * 2, "length", S.P[:, 2].min(), S.P[:, 2].max(), S.P[:, 2].max() - S.P[:, 2].min())
