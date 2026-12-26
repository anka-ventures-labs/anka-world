"""The painted body of the Klara S and the dark mouldings inside it: sheets over measured lines, and the panels cut from them."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from vehicles import panels
from vehicles.shapes import arc, even, face, grid, join, lerp, nrm
from vehicles.twowheel import Skin, loft, plate, walk

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
full = lambda s: sg.box(s.F.pu[0], s.F.pv[0], s.F.pu[-1], s.F.pv[-1])
smoothstep = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
N = 241
T = np.linspace(0, 1, N)
of_z = lambda P: (lambda q: lambda z: np.stack([np.interp(z, q[:, 2], q[:, i]) for i in (0, 1)], -1))(P[np.argsort(P[:, 2])])


def rail(*rows, n=N):
    """A line through places given as (share of the way, x, y, z)."""
    r = A(rows, float)
    return PchipInterpolator(r[:, 0], r[:, 1:])(np.linspace(0, 1, n))


# ================================================================ flank and tail
# Six lines run from the front edge beside the footboard back to the middle of the tail. The lowest and the topmost are seams that the drawing and five
# photographs show. Between them the edge of the side lid is measured, and the outline from behind says how far the body stands out over it. The rest is
# smooth. "Share" is the way along: 0 at the front, .72 where the tail turns, 1 in the middle plane.
LID = LINE["lid"][:-1]
low, seam, top, lamp, edge_f = LINE["f_low"], LINE["f_seam"], LINE["f_top"], LINE["lamp_edge"], LINE["f_front"]
low = low[low[:, 2] < .86]
z_at = lambda share: PchipInterpolator([0, .10, .30, .50, .66, .80, .90, 1], [.13, .22, .40, .60, .77, .88, .915, .927])(share)
lowest = line(seam, low, [.100, .463, .892], MARK["tail_seam_low"], [.040, .4784, .9262], [0, .4784, .9272])
upmost = line(edge_f[-1:], top[(top[:, 2] > .10) & (top[:, 2] < .42)], [.1480, .6655, .482], lamp, [.068, .5825, .8580], [.035, .5830, .8605], [0, .5835, .8615])
SHARES = [0, .10, .30, .50, .66, .80, .90, 1]
F0 = walk(lowest, list(zip(SHARES, [0, [.226, .30, .21], [.223, .27, .40], [.21, .344, .60], [.162, .41, .77], [.112, .457, .88], MARK["tail_seam_low"], 1])))
F5 = walk(upmost, list(zip(SHARES, [0, [.135, .66, .19], [.143, .674, .38], [.143, .646, .60], [.122, .608, .765], [.096, .588, .835], MARK["tail_seam_low"] * 0 + [.068, .5825, .8580], 1])))
fx = lambda y: float(np.interp(y, edge_f[:, 1], edge_f[:, 0]))
F1 = rail((0, fx(.352), .352, .152), (.10, .2350, .350, .205), (.18, .2540, .343, .285), (.30, .2575, .345, .395), (.42, .2405, .365, .510), (.50, .2235, .387, .585), (.60, .1945, .424, .690), (.70, .1640, .462, .795), (.80, .1280, .490, .878), (.85, .1090, .4975, .905), (.90, .0790, .5010, .9225), (.94, .049, .5015, .9270), (1, 0, .5015, .9285))
F2 = rail((0, fx(.440), .440, .118), (.10, .2260, .447, .195), (.18, .2510, .450, .275), (.30, .2525, .450, .395), (.42, .2360, .455, .505), (.50, .2185, .465, .590), (.60, .1935, .480, .695), (.70, .1640, .498, .795), (.80, .1320, .515, .877), (.85, .1130, .5205, .899), (.90, .0820, .5240, .9130), (.94, .051, .5250, .9170), (1, 0, .5255, .9185))
F3 = rail((0, fx(.537), .537, .085), (.10, .2060, .560, .175), (.18, .2310, .572, .260), (.30, .2310, .575, .390), (.42, .2190, .572, .500), (.50, .2055, .565, .590), (.60, .1870, .557, .695), (.70, .1610, .553, .790), (.80, .1300, .551, .868), (.85, .1095, .550, .885), (.90, .0780, .5490, .8955), (.94, .049, .5490, .8985), (1, 0, .5490, .8995))
F4 = rail((0, fx(.583), .583, .081), (.10, .1740, .632, .160), (.18, .1950, .642, .235), (.30, .2020, .641, .385), (.42, .1950, .634, .495), (.50, .1845, .623, .592), (.60, .1680, .603, .690), (.70, .1460, .586, .780), (.80, .1160, .574, .848), (.85, .0990, .570, .864), (.90, .0725, .5675, .8745), (.94, .045, .5675, .8775), (1, 0, .5675, .8790))
FLAT_FLANK = loft([F0, F1, F2, F3, F4, F5], [0, .16, .42, .72, .90, 1], knots=(np.r_[0, .05, .1, .16, .23, .30, .38, .46, .54, .62, .69, .75, .80, .84, .88, .92, .96, 1], np.r_[0, .08, .16, .28, .42, .57, .72, .82, .90, 1]), fine=(420, 170), spline="round")
BASE_FLANK = FLAT_FLANK
PIX = lambda *p: A(p, float)
ridge = Skin(BASE_FLANK).on(F1, n=160)
k = np.linspace(0, 1, 160)
fold_ = Creased(BASE_FLANK, [dict(line=ridge, high=np.interp(k, [0, .66, .80, .90, 1], [0, 0, .0045, .0060, .0060]), wide=(.040, .024), sharp=.0015),
                              # Two folds in front of the lid and over it, seen by the light in three pictures: from the front edge to the frame's corner, and under the seat's edge.
                              dict(line=Skin(BASE_FLANK).on(line([.1530, .5720, .0850], [.1900, .5640, .150], [.2280, .5530, .2300]), n=80), high=np.interp(np.linspace(0, 1, 80), [0, .25, 1], [.0010, .0070, .0085]), wide=(.060, .060), sharp=.002),
                              dict(line=Skin(BASE_FLANK, CAMS).seen("display", PIX((1190, 566), (1214, 571), (1256, 582.5), (1330, 584.5), (1400, 585.6), (1489, 586.7), (1560, 583)), True), high=A([0, .0030, .0036, .0036, .0034, .0025, 0]), wide=(.045, .035), sharp=.004)])
FLAT_FLANK = Pressed(BASE_FLANK, fold_.rise)
base = Skin(FLAT_FLANK, CAMS)
LID_ON = sg.Polygon(base.on(line(LID, LID[:1], n=260))).buffer(0)
LID_ON = panels.rnd(panels.big(LID_ON), .012).simplify(.0003)
WIDE = .016         # the slanted frame round the lid, from the cover picture of the manual: 10 mm at the rear and the top to 25 mm at the front
DEEP = .0125


def crest():
    """The outer edge of the frame: the lid's outline moved out by the frame's width there, and rounded."""
    q = panels.even(A(LID_ON.exterior.coords)[:-1], .002)
    q = q if panels.area(q) > 0 else q[::-1]
    way = np.roll(q, -4, 0) - np.roll(q, 4, 0)
    out = np.c_[way[:, 1], -way[:, 0]] / np.linalg.norm(way, axis=1)[:, None]
    c = q - A(LID_ON.centroid.coords[0])
    wide = WIDE + .007 * np.clip(-c[:, 0] / .25, -1, 1) - .004 * np.clip(c[:, 1] / .10, -1, 1)
    from scipy.ndimage import gaussian_filter1d
    return panels.rnd(panels.big(sg.Polygon(q + out * gaussian_filter1d(wide, 12, mode="wrap")[:, None]).buffer(0)), .006).simplify(.0002)


CREST = crest()


def frame(p):
    """How far the flank is pressed in round its lid: an even slope from the crest down to the gap."""
    at = shapely.points(p)
    a, b = shapely.distance(LID_ON, at), shapely.distance(CREST.exterior, at)
    return -DEEP * np.where(shapely.contains_xy(LID_ON, p[:, 0], p[:, 1]), 1, np.where(shapely.contains_xy(CREST, p[:, 0], p[:, 1]), b / np.maximum(a + b, 1e-9), 0))


FL = Pressed(BASE_FLANK, lambda p: fold_.rise(p) + frame(p))
FLANK = Skin(FL, CAMS)
FLANK.F = base.F
TOP_ED, LOW_ED = FLAT_FLANK.eval(T, np.ones(N)), FLAT_FLANK.eval(T, np.zeros(N))
FRONT_ED = FLAT_FLANK.eval(np.zeros(N), T)
# The lid: 2.5 mm of gap, then a pillow that stands a little over the crest of its frame.
LID_SKIN = Skin(Pressed(BASE_FLANK, lambda p: (lambda d: -.0070 + .0095 * (1 - np.exp(-d / .009)) + .0030 * smoothstep(d / .07))(np.where(shapely.contains_xy(LID_ON, p[:, 0], p[:, 1]), shapely.distance(LID_ON.exterior, shapely.points(p)), 0))), CAMS)
LID_SKIN.F = base.F

# ================================================================ shield
rim, arch, low_seam = LINE["rim"], LINE["arch"], LINE["seam_low"].copy()
# Three lines meet at its lower corner and disagree there by 2 cm. The outline from the front decides: 205 mm.
low_seam[:, 0] = np.interp(np.linspace(0, 1, len(low_seam)), [0, 1], [.2050, low_seam[-1, 0]])
prof = side(ink("d_right", (3650, 1345), (3985, 1700), (4110, 1900), (4205, 2113)))
prof = np.vstack([[0, .9190, -.3790], prof[(prof[:, 1] < .908) & (prof[:, 1] > .6215)], [0, .6185, -.6165]])
# Near the middle the edge runs level, so that the side view says nothing about how far out a place on it lies: there it follows the plan of the nose above it.
arch = np.vstack([[[.030, .6172, -.6140], [.060, .6150, -.6063], [.085, .6105, -.5968], [.108, .6030, -.5860]], arch[arch[:, 1] < .588]])
top_rim = rim[rim[:, 1] > .60][::-1]
S_RIM = line(low_seam[:1], rim[::-1][rim[::-1][:, 1] < .895], [.112, .9120, -.3722], [.094, .9165, -.3735], [.062, .9180, -.3740])
at_y = lambda P, y: np.stack([np.interp(y, P[np.argsort(P[:, 1]), 1], P[np.argsort(P[:, 1]), k]) for k in (0, 2)], -1)
# The sheet runs on inwards below the nose, over the wheel, and is cut there along the arch. So its lines run level all the way: the middle plane, one that
# follows the arch and then goes up beside the middle, and the rim.
HIGH = [0, .20, .40, .46, .66, .86, 1]                          # shares of the way at which the lines are at the seam, .44, .60, .62, .755, .868 m and at the top
S4 = walk(S_RIM, list(zip(HIGH, [0, [.226, .44, -.396], [.235, .600, -.431], [.235, .620, -.430], [.224, .755, -.402], [.19, .868, -.360], 1])))
under = A([[0, .200, -.500], [0, .300, -.548], [0, .440, -.590], [0, .540, -.610], [0, .600, -.6165]])
S0 = walk(line(under, prof[::-1]), list(zip(HIGH, [0, [0, .44, -.590], [0, .600, -.6165], [0, .6200, -.6170], [0, .755, -.548], [0, .868, -.433], 1])))
NOSE, CORNER = .46, .40
# The edge of the lamps lies on the shield, and both drawings show it: how pointed the shield is, seen from above, comes from there.
trim_side = side(ink("d_right", (3680, 1716), (4020, 1830), (4163, 2078)))
trim_front = front(ink("d_front", (1060, 2632), (1500, 2830), (1654, 3199)), 0, "d_front")
ys = np.linspace(.635, .765, 24)
tx, tz = np.interp(ys, trim_front[::-1, 1], np.abs(trim_front[::-1, 0])), np.interp(ys, trim_side[::-1, 1], trim_side[::-1, 2])
c0, r0 = at_y(prof, ys)[:, 1], at_y(top_rim, ys)
share_x, share_z = tx / r0[:, 0], (r0[:, 1] - tz) / (r0[:, 1] - c0)
from scipy.optimize import brentq
powers = A([brentq(lambda p: a**p + b**p - 1, .8, 6) if 0 < b < 1 and a < 1 else np.nan for a, b in zip(share_x, np.maximum(share_z, .01))])
POWER = float(np.nanmedian(powers[6:18]))


ARCH_AT = .36
low_side = walk(line(low_seam[-1:], arch[::-1][arch[::-1][:, 1] < .605]), [(0, 0), (.50, [.186, .44, -.455]), (1, 1)])
lowT = np.clip(T / CORNER, 0, 1)
ARCH_LOW = np.stack([np.interp(lowT, T, low_side[:, i]) for i in range(3)], 1)


def between(t, bulge):
    """A line of the shield, t of the way from the middle to the rim: over the nose on an arch across the middle, below it on a side wall with a little belly."""
    y = lerp(S0[:, 1], S4[:, 1], t)
    a = np.sin(t * np.pi / 2) ** (2 / POWER)
    k = (np.hypot(a, .12) - .12) / (np.hypot(1, .12) - .12)              # no point in the middle
    b = (1 - k**POWER) ** (1 / POWER)
    up = np.c_[S4[:, 0] * a, y, S4[:, 2] + (S0[:, 2] - S4[:, 2]) * b]
    k = (t - ARCH_AT) / (1 - ARCH_AT)
    out = nrm(np.cross(np.gradient(S4, axis=0), S4 - ARCH_LOW))
    out = out * np.sign(out[:, :1])
    down = lerp(ARCH_LOW, S4, k) + out * bulge * np.sin(np.pi * np.clip(k, 0, 1)) * smoothstep(T / .14)[:, None]
    w = smoothstep((T - (CORNER - .035)) / .085)[:, None]
    return lerp(down, up, w)


a_of = lambda x: float(np.arcsin(x ** (POWER / 2)) * 2 / np.pi)
L_ = [between(ARCH_AT, 0)] + [between(q, .012) for q in (.52, .68, .84)]
L_in = lerp(S0, L_[0], .5) + (nrm(np.cross(np.gradient(L_[0], axis=0), L_[0] - S0)) * np.interp(T, [0, .40, .46, 1], [0, .004, .010, .008])[:, None]) * [np.sign(1), 1, 1]
up_in = between(.18, 0)
L_in = lerp(lerp(S0, L_[0], .5), up_in, smoothstep((T - .36) / .10)[:, None])
SH0 = loft([S0, L_in, *L_, S4], [0, .18, ARCH_AT, .52, .68, .84, 1],
           knots=(np.r_[0, .1, .2, .28, .34, .38, .41, .44, .48, .54, .62, .70, .79, .87, .93, 1], np.r_[0, .10, .20, .30, .40, .50, .60, .70, .79, .87, .94, 1]), fine=(300, 120), spline="round", middle=True)
sh = Skin(SH0, CAMS)
# Two folds run down from the corners of the dark plate and fade above the lamps.
fold = sh.on(line([.088, .905, -.385], [.080, .85, -.44], [.072, .78, -.51], [.066, .72, -.55]), n=80)
SH = Creased(SH0, [dict(line=fold, high=np.interp(np.linspace(0, 1, len(fold)), [0, .3, 1], [.0062, .0062, 0]), wide=(.045, .045), sharp=.004),
                    # And one from the nose back to the rim, where the side turns under.
                    dict(line=sh.on(line([.095, .6200, -.5930], [.140, .6170, -.5650], [.195, .6080, -.485], [.232, .6030, -.435]), n=60), high=np.interp(np.linspace(0, 1, 60), [0, .2, .8, 1], [.0015, .0045, .0035, .0010]), wide=(.050, .040), sharp=.003)])
SHIELD = Skin(SH, CAMS)
RIM_ED = SH0.eval(T, np.ones(N))
arch_flat = sh.on(line(low_seam[-1:], arch[::-1], [0, .6180, -.6168]), n=160)
arch_flat = panels.smooth(arch_flat, .020)
arch_flat[0, 0], arch_flat[-1, 1] = 0, 0
pu_, pv_ = sh.F.pu[-1], sh.F.pv[-1]
SHIELD_ON = sg.Polygon(np.vstack([arch_flat, [[pu_, 0], [pu_, pv_], [0, pv_]]])).buffer(0)
SEAM_ED = SH0.eval(np.zeros(N), sh.F.back(np.c_[np.zeros(N), np.linspace(arch_flat[0, 1], pv_, N)])[1])

# ================================================================ lower body, from the front seam back to the arm
mat = LINE["mat"].copy()
mat[:, 0] = np.minimum(mat[:, 0], np.interp(mat[:, 2], [-.323, -.24], [.2050, .2160]))
mat_low = mat[(mat[:, 1] < .318)]
t_hi, t_lo = LINE["trim_top"][::-1], LINE["trim_low"][::-1]
B0 = walk(line(SEAM_ED[-1:], mat_low[mat_low[:, 2] > -.315], LOW_ED[(LOW_ED[:, 2] > .160) & (LOW_ED[:, 2] < .375)], [.2225, .258, .372]), [(0, 0), (.12, [.215, .256, -.25]), (.45, [.212, .28, -.02]), (.72, [.203, .315, .15]), (1, 1)])
seam_pt = lambda t: tuple(SEAM_ED[::-1][int(round(t * (N - 1)))])
B1 = rail((0, *seam_pt(.36)), (.12, .2050, .222, -.255), (.30, .2110, .220, -.12), (.45, .2130, .222, -.02), (.72, .2205, .240, .150), (.86, .2220, .240, .26), (1, .2215, .232, .368))
B2 = rail((0, *seam_pt(.72)), (.06, .1780, .205, -.310), (.12, .1860, .182, -.255), (.30, .1965, .178, -.12), (.45, .2000, .180, -.02), (.72, .2050, .190, .150), (.86, .2060, .195, .26), (1, .2050, .200, .364))
B3 = rail((0, *seam_pt(1.0)), (.06, .1400, .172, -.325), (.12, .1560, .150, -.262), (.30, .1720, .1475, -.12), (.45, .1790, .148, -.02), (.72, .1840, .152, .150), (.86, .1880, .155, .26), (1, .1900, .157, .352))
B4 = rail((0, .1500, .225, -.363), (.06, .1080, .156, -.312), (.12, .1250, .1385, -.262), (.30, .1420, .1365, -.12), (.45, .1500, .1375, -.02), (.72, .1550, .141, .150), (.86, .1600, .143, .26), (1, .1600, .145, .345))
B5 = B4 * [0, 1, 1] + [0, -.0008, 0]
BAND = Skin(loft([B0, B1, B2, B3, B4, B5], [0, .20, .40, .60, .74, 1], knots=(np.r_[0, .03, .06, .09, .13, .2, .3, .42, .55, .68, .8, .9, 1], np.r_[0, .1, .2, .3, .4, .5, .6, .67, .74, .85, 1]), fine=(300, 130), spline="round"), CAMS)
BAND_FRONT = BAND.S.eval(np.zeros(N), T)

# ================================================================ inside of the shield: a strip along the rim, the flat face behind it, and the post in the middle
post_line = side(ink("d_right", (3222, 1508), (3290, 1690), (3425, 1950), (3440, 2090), (3300, 2800), (3262, 2925), (3230, 3040)))
# Above it is cut off along the joint with the cowl, which slants: .857 m in the middle behind, .914 at the rim.
iy = np.linspace(.262, .915, N)
JOINT_CUT = lambda P: P[:, 1] - (.8545 + (-.2325 - P[:, 2]) * (.0615 / .1200))
z_post = np.interp(iy, post_line[::-1, 1], post_line[::-1, 2])
z_post = np.where(iy > .858, np.interp(iy, [.858, .915], [np.interp(.858, post_line[::-1, 1], post_line[::-1, 2]), -.262]), z_post)
outer = np.vstack([RIM_ED[RIM_ED[:, 1] > .255]])
outer = outer[np.argsort(outer[:, 1])]
o_ = np.stack([np.interp(iy, outer[:, 1], outer[:, k]) for k in range(3)], 1)
strip = o_ + np.c_[-.030 * np.ones(N), 0 * iy, .020 + 0 * iy]                 # the strip along the rim turns the edge, 30 mm wide
strip[:, 0] = np.minimum(strip[:, 0], np.interp(iy, [.80, .87, .915], [.21, .165, .085]))
wall = strip + np.c_[-.014 * np.ones(N), 0 * iy, -.006 + 0 * iy]               # and the face lies a little lower
half = np.interp(iy, [.30, .45, .60, .68, .75, .90], [.115, .082, .050, .043, .042, .046])  # the post: from 23 cm at the footboard to 9 where the box lid lies beside it
sharez = lambda t, x: np.c_[x, iy, lerp(z_post, wall[:, 2], t)]
IN = loft([np.c_[0 * iy, iy, z_post], sharez(.05, half * .55), sharez(.40, half), sharez(.86, half * 1.22), wall, strip, o_ + [-.0010, 0, .0004]], [0, .22, .42, .56, .80, .87, 1],
          knots=(np.r_[0, .06, .15, .3, .45, .6, .75, .88, 1], np.r_[0, .11, .22, .32, .42, .49, .56, .68, .80, .835, .87, .93, 1]), middle=True)
INNER = Skin(IN, CAMS)

g_ = np.stack(np.meshgrid(IN.gu, IN.gv, indexing="ij"), -1).reshape(-1, 2)
over = JOINT_CUT(IN.eval(g_[:, 0], g_[:, 1])).reshape(len(IN.gu), len(IN.gv))
stop = A([np.interp(0, over[:, j], IN.gu) if over[-1, j] > 0 else 1.0 for j in range(len(IN.gv))])
edge_ = INNER.F.to(stop, IN.gv)
INNER_ON = sg.Polygon(np.vstack([[[0, 0]], edge_, [[0, INNER.F.pv[-1]]]])).buffer(0)

# ================================================================ the box under the seat's nose
box_front = side(ink("d_right", (2690, 2320), (2640, 2440), (2548, 2825)))
by = np.linspace(.336, .588, N)
ed = FRONT_ED[np.argsort(FRONT_ED[:, 1])]
bx = np.stack([np.interp(by, ed[:, 1], ed[:, k]) for k in range(3)], 1)
bz = np.interp(by, box_front[::-1, 1], box_front[::-1, 2])
row = lambda t, d: np.c_[bx[:, 0] * t, by, bz + (bx[:, 2] - bz) * d]
BOX = Skin(loft([row(0, 0), row(.35, .045), row(.66, .19), row(.88, .50), bx + [-.0008, 0, -.0006]], [0, .28, .55, .79, 1], knots=(8, np.r_[0, .14, .28, .42, .55, .68, .79, .9, 1]), middle=True), CAMS)

# ================================================================ footboard: a wall up from the paint, a rounded edge, and the sloping floor
mat_edge = np.vstack([B0[B0[:, 2] < .10], mat[(mat[:, 2] > .10) & (mat[:, 1] < .352)]])
mat_edge = mat_edge[mat_edge[:, 2] > -.318]
E0 = walk(line(mat_edge), [(0, 0), (.80, [.207, .299, .115]), (1, 1)])
brink = side(ink("d_right", (3352, 2985), (3230, 2992), (2300, 2842), (2262, 2806)))
E2 = np.c_[E0[:, 0] - .009, np.interp(E0[:, 2], brink[::-1, 2][np.argsort(brink[::-1, 2])], brink[::-1, 1][np.argsort(brink[::-1, 2])]) + .001, E0[:, 2]]
E2[:, 1] = np.maximum(E2[:, 1], E0[:, 1] + .002)
E1 = lerp(E0, E2, .55) + np.c_[.0045 * np.ones(N), 0 * T, 0 * T]
floor_y = lambda z: np.interp(z, [-.33, -.26, -.214, .05, .16], [.286, .281, .285, .331, .352])
E3 = np.c_[E2[:, 0] - .016, np.maximum(floor_y(E2[:, 2]), E2[:, 1] - .004), E2[:, 2]]
SILL = Skin(loft([E0 + [-.0006, 0, 0], E1, E2, E3], [0, .42, .80, 1], knots=(np.r_[0, .1, .2, .4, .6, .75, .82, .88, .94, 1], np.r_[0, .2, .42, .6, .72, .8, .88, 1])), CAMS)
IN_ED = SILL.S.eval(T, np.ones(N))


def floor_at(q, h):
    x = np.abs(q[:, 0])
    return np.c_[q[:, 0], floor_y(q[:, 1]) + np.reshape(h, -1) + .0015 * np.exp(-((x - .19) / .02) ** 2), q[:, 1]]


hem = IN_ED[(IN_ED[:, 2] > -.33) & (IN_ED[:, 2] < .16)]
half_floor = sg.Polygon(np.vstack([hem[:, [0, 2]], [[.12, hem[-1, 2]], [0, .10], [0, -.300], [.12, -.305], [hem[0, 0], hem[0, 2]]]])).buffer(0)
mirrored = lambda g: panels.big(shapely.unary_union([g.buffer(1e-5), affinity.scale(g, -1, 1, origin=(0, 0)).buffer(1e-5)]))
FLOOR = plate(mirrored(half_floor).simplify(.0005), floor_at, .020, .001, 1, .02)
# Moulded into it: a mat of small studs on each side, five long ribs between them, and two round studs. Traced from the pictures of the red ones.
PADS = []
for x0, x1 in ((.104, .166),):
    pad = sg.Polygon([(x0, -.205), (x1, -.215), (x1 + .006, .035), (x0, .045)]).buffer(-.004).buffer(.004)
    PADS.append(plate(pad, lambda q, h: floor_at(q, h) + [0, .0016, 0], .003, .0008, 1, .02))
RIBS = [plate(sg.LineString([(x, -.195 + .012 * (i % 2)), (x, .020)]).buffer(.0042, 4), lambda q, h: floor_at(q, h) + [0, .0048, 0], .007, .0018, 2, .02) for i, x in enumerate((.022, .047, .072))]
STUD = plate(sg.Point(.135, .062).buffer(.013, 10), lambda q, h: floor_at(q, h) + [0, .0022, 0], .004, .0008, 1)


def seen_loop(skin, view, *px, left=False, r=0.0, closed=True):
    return skin.loop(panels.curve(skin.seen(view, PIX(*px), left), 40, .004, closed), r)


# ---------------------------------------------------------------- what is cut out of the paint


def on_shield(outline_front):
    """An outline of the drawing from the front, laid on the shield's right half."""
    return SHIELD.loop(SHIELD.seen("d_front", outline_front))


TRIM_PX = PIX((1060, 2628), (1180, 2660), (1320, 2712), (1440, 2768), (1500, 2805), (1530, 2845), (1560, 2905), (1600, 3010), (1640, 3130), (1660, 3195), (1628, 3190), (1585, 3090), (1530, 2970), (1490, 2888), (1455, 2862), (1400, 2830), (1250, 2755), (1130, 2700), (1064, 2672))
LENS_PX = PIX((1064, 2676), (1130, 2705), (1250, 2760), (1400, 2835), (1448, 2868), (1420, 2900), (1390, 2922), (1370, 2920), (1280, 2875), (1160, 2815), (1076, 2772), (1066, 2755), (1062, 2715))
TRIM, LENS = (on_shield(q) for q in (TRIM_PX, LENS_PX))
TURN = panels.big(shapely.unary_union([TRIM.buffer(.0006), LENS.buffer(.0006)]).buffer(.0008).buffer(-.0008))
POCKET = seen_loop(base, "d_right", (1640, 2850), (1650, 2828), (1690, 2816), (1800, 2820), (1920, 2830), (2020, 2832), (2050, 2842), (2052, 2866), (2040, 2905), (2025, 2935), (1990, 2948), (1950, 2946), (1860, 2928), (1760, 2912), (1700, 2898), (1665, 2878), r=.002)
STRIP = seen_loop(BAND, "d_right", (1748, 3078), (1900, 3088), (2200, 3111), (2595, 3142), (2614, 3150), (2610, 3165), (2580, 3208), (2555, 3220), (2400, 3214), (2030, 3195), (1975, 3198), (1935, 3212), (1812, 3318), (1700, 3323), (1668, 3323), (1668, 3078), r=.0012)

if __name__ == "__main__":
    import pickle
    print("shield power", round(POWER, 2))
    for n, s_, ls in (("flank", FLAT_FLANK, (F0, F1, F2, F3, F4, F5)), ("shield", SH0, (S0, S4)), ("band", BAND.S, (B0, B1, B2, B3, B4))):
        print(n, "off its lines, mm:", [f"{np.median(d):.1f} to {d.max():.1f}" for d in (s_.foot(q[::4])[2] * 1000 for q in ls)])
    walls = []
    paint = lambda s, poly, **k: H.put("body", "paint", s.cut(poly, walls=walls, **{**dict(gap=.0008, radius=.0010, cell=.014, step=.007, depth=.004), **k}), mirror=True)
    paint(base, full(FLANK).difference(CREST.buffer(-.0010)).difference(POCKET), middle=True, cell=.010, step=.005, gap=.0004, radius=.0014)
    paint(FLANK, CREST.difference(LID_ON.buffer(.0008)), cell=.006, step=.005, gap=0, radius=.0006, depth=.004)
    paint(LID_SKIN, LID_ON, gap=.0022, radius=.0022, depth=.006, cell=.009, step=.005)
    paint(SHIELD, SHIELD_ON.difference(TURN.buffer(-.001)), middle=True, cell=.011, step=.005, radius=.0012, depth=.0015)
    # Painted down to where it turns under; the underside, and the front between the sides, are black.
    v_b = float(np.interp(.74, BAND.S.gv, BAND.F.pv))
    paint(BAND, sg.box(BAND.F.pu[0], BAND.F.pv[0], BAND.F.pu[-1], v_b), cell=.013)
    H.put("body", "black", BAND.cut(sg.box(BAND.F.pu[0], v_b, BAND.F.pu[-1], BAND.F.pv[-1]), gap=0, radius=.0005, depth=.001, cell=.03, step=.012, inset=.0012, middle=True), mirror=True)
    H.put("body", "silver", BAND.raised(STRIP.buffer(-.0006), .0032, .0008, .0014, .010), mirror=True)
    H.put("body", "mat", INNER.cut(INNER_ON, gap=.0006, radius=.0008, depth=.0015, middle=True, cell=.010), BOX.cut(full(BOX), gap=.0008, radius=.001, depth=.004, cell=.02, middle=True), SILL.cut(full(SILL), gap=.0008, radius=.0010, depth=.004, cell=.016), *PADS, *RIBS, STUD, mirror=True)
    H.put("body", "mat", FLOOR)
    # Where the footboard meets the inside of the shield, the same moulding fills the corner.
    H.put("body", "mat", plate(sg.Polygon([(-.350, .322), (-.324, .300), (-.292, .272), (-.285, .256), (-.318, .262), (-.345, .290)]).buffer(.0015), lambda q, h: np.c_[np.interp(q[:, 1], [.262, .30, .345], [.1960, .2000, .2030]) + np.reshape(h, -1), q[:, 1], q[:, 0]], .030, .004, 2), mirror=True)
    H.put("body", "black", *walls, mirror=True)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for v in asked("d_right", "display", "red_right", "autocar"): sketch(H, v, WORK / f"s_{v}.jpg", crop=CROP.get(v))
