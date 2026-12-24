"""The painted body of the Evo Grand, the black panels under it and the dark mouldings inside: sheets over measured lines, and the panels cut from them."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
from shapely import affinity

from vehicles import panels
from vehicles.shapes import arc, even, face, grid, join, lerp, nrm
from vehicles.twowheel import Skin, loft, plate, walk

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
full = lambda s: sg.box(s.F.pu[0], s.F.pv[0], s.F.pu[-1], s.F.pv[-1])
smoothstep = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
drawn = lambda *p: side(PIX(*p))                 # places in the side drawing, on the middle plane
N = 241
T = np.linspace(0, 1, N)


def rail(*rows, n=N):
    """A line through places given as (share of the way, x, y, z)."""
    r = A(rows, float)
    return PchipInterpolator(r[:, 0], r[:, 1:])(np.linspace(0, 1, n))


def wide(P, *zx):
    """A line of the drawing with x given by a few places (z, x)."""
    P = np.array(P, float)
    q = A(sorted(zx), float)
    P[:, 0] = PchipInterpolator(q[:, 0], q[:, 1])(np.clip(P[:, 2], q[0, 0], q[-1, 0]))
    return P


seat, deck, box, mat, belly, arch, rim, panel = (LINE[k].copy() for k in ("seat", "deck", "box", "mat", "belly", "arch", "rim", "panel"))

# ================================================================ flank and tail
# Six lines from the seam beside the box back to the middle of the tail. The topmost is the edge under the seat and then the seam of the deck. The widest and the
# crest over it are inside the outlines that the pictures from the front left and from behind show. Between them the surface is smooth.
seat_ = seat[(seat[:, 2] > .085) & (seat[:, 2] < .50)][np.argsort(seat[(seat[:, 2] > .085) & (seat[:, 2] < .50)][:, 2])]
deck_ = deck[(deck[:, 2] > .585) & (deck[:, 2] < .880)][np.argsort(deck[(deck[:, 2] > .585) & (deck[:, 2] < .880)][:, 2])]
top_ = wide(line([.121, .6205, .0735], seat_, deck_, n=300), (.07, .121), (.12, .136), (.20, .156), (.30, .178), (.40, .191), (.50, .188), (.58, .168), (.665, .130), (.75, .104), (.83, .076), (.88, .044))
SH = [0, .08, .20, .34, .48, .60, .72, .82, .90, .95, 1]
F5 = walk(line(top_, [.022, .6038, .8866], [0, .6034, .8872]), list(zip(SH, [0, [.146, .654, .155], [.162, .676, .225], [.181, .695, .32], [.191, .713, .42], [.178, .732, .545], [.135, .7045, .65], [.102, .657, .757], [.070, .621, .843], [.044, .607, .879], 1])))
F0 = rail((0, .1140, .345, .045), (.08, .1700, .308, .130), (.20, .1900, .236, .238), (.34, .2030, .296, .318), (.48, .2010, .360, .440), (.60, .1800, .409, .560), (.72, .1440, .462, .690), (.82, .1080, .5035, .795), (.90, .0620, .5310, .875), (.95, .0360, .5405, .9010), (1, 0, .5425, .9052))
F1 = rail((0, .1340, .420, .055), (.08, .1900, .385, .145), (.20, .2110, .365, .235), (.34, .2260, .425, .335), (.48, .2210, .475, .450), (.60, .1990, .505, .565), (.72, .1610, .515, .690), (.82, .1220, .530, .795), (.90, .0760, .5480, .872), (.95, .0440, .5555, .8985), (1, 0, .5580, .9050))
F2 = rail((0, .1420, .490, .083), (.08, .1880, .480, .150), (.20, .2130, .475, .225), (.34, .2290, .515, .325), (.48, .2250, .550, .445), (.60, .2030, .562, .560), (.72, .1660, .563, .680), (.82, .1260, .563, .785), (.90, .0800, .5660, .865), (.95, .0460, .5720, .8945), (1, 0, .5740, .9035))
F3 = rail((0, .1435, .550, .109), (.08, .1780, .560, .160), (.20, .2020, .575, .225), (.34, .2180, .600, .320), (.48, .2150, .620, .440), (.60, .1950, .622, .555), (.72, .1590, .608, .675), (.82, .1210, .594, .775), (.90, .0780, .5860, .856), (.95, .0450, .5860, .8870), (1, 0, .5865, .8965))
F4 = rail((0, .1330, .595, .088), (.08, .1610, .620, .155), (.20, .1850, .640, .225), (.34, .2020, .664, .320), (.48, .2040, .682, .430), (.60, .1880, .686, .550), (.72, .1480, .660, .660), (.82, .1110, .628, .765), (.90, .0730, .6030, .849), (.95, .0430, .5970, .8815), (1, 0, .5960, .8920))
# Their front ends lie on the seam beside the box, which the side drawing shows and both photographs widen.
bq = box[np.argsort(box[:, 1])]
on_seam = lambda y: A([np.interp(y, bq[:, 1], bq[:, 0]) if y > bq[0, 1] else bq[0, 0], y, np.interp(y, bq[:, 1], bq[:, 2]) if y > bq[0, 1] else bq[0, 2] - (bq[0, 1] - y) * .42])
for F_ in (F0, F1, F2, F3, F4): F_ += (on_seam(F_[0, 1]) - F_[0]) * np.interp(T, [0, .13], [1, 0])[:, None]
BASE = loft([F0, F1, F2, F3, F4, F5], [0, .30, .52, .71, .86, 1], knots=(np.r_[0, .06, .12, .19, .27, .36, .45, .54, .63, .71, .78, .84, .89, .93, .965, 1], np.r_[0, .15, .30, .42, .53, .63, .72, .80, .88, 1]), fine=(400, 170), spline="round")
flat = Skin(BASE, CAMS)
# The bulge over the rear wheel: its edge is where the light turns, traced in the street photograph from the right, 7 mm proud.
edge_ = flat.seen("street1", PIX((96, 733), (130, 728), (180, 716), (250, 699), (330, 685), (420, 674), (520, 667), (620, 664), (680, 668), (730, 682), (768, 708), (792, 745), (806, 790)))
k = np.linspace(0, 1, len(edge_))
fold = Creased(BASE, [dict(line=edge_, high=np.interp(k, [0, .20, .40, .70, 1], [0, .0045, .0095, .0110, 0]), wide=(.034, .110), sharp=.012)])
up_side = fold.rise(edge_[6:7] + [[0, .02]])[0] > fold.rise(edge_[6:7] - [[0, .02]])[0]
if up_side: fold = Creased(BASE, [dict(line=edge_, high=np.interp(k, [0, .20, .40, .70, 1], [0, .0045, .0095, .0110, 0]), wide=(.110, .034), sharp=.012)])
FL = Pressed(BASE, fold.rise)
FLANK = Skin(FL, CAMS)
TOP_ED = FL.eval(T, np.ones(N))
FRONT_ED = FL.eval(np.zeros(N), T)

# ================================================================ shield
low_seam = line([.2070, .3625, -.3455], [.1960, .3630, -.3700], [.1700, .3590, -.4120], n=101)
prof = drawn((3462, 965), (3480, 975), (3620, 1112), (3760, 1272), (3850, 1410), (3950, 1567), (4010, 1668), (4060, 1762), (4092, 1830), (4105, 1880), (4104, 1908), (4098, 1917))
arch_ = arch[(arch[:, 1] > .3625) & (arch[:, 1] < .535)]
arch_ = np.vstack([[[.030, .5595, -.5975], [.060, .5580, -.5890], [.088, .5530, -.5740], [.110, .5440, -.5560]], arch_[np.argsort(-arch_[:, 1])]])
top_rim = rim[np.argsort(rim[:, 1])]
top_rim = top_rim[(top_rim[:, 1] > .372) & (top_rim[:, 1] < .885)]
S_RIM = line(low_seam[:1], top_rim, [.1480, .9000, -.3345], [.1300, .9100, -.3420], [.1050, .9170, -.3490], [.0640, .9225, -.3545])
HIGH = [0, .22, .42, .49, .67, .86, 1]          # shares at which the lines are at the seam, .45, .56, .60, .72, .85 m and at the top
S4 = walk(S_RIM, list(zip(HIGH, [0, [.219, .45, -.383], [.2185, .560, -.427], [.2160, .600, -.443], [.2045, .720, -.413], [.172, .850, -.356], 1])))
under = A([[0, .200, -.500], [0, .300, -.535], [0, .450, -.580], [0, .530, -.5955]])
S0 = walk(line(under, prof[::-1]), list(zip(HIGH, [0, [0, .45, -.580], [0, .560, -.5985], [0, .600, -.594], [0, .720, -.5265], [0, .850, -.432], 1])))
CORNER = .42
at_y = lambda P, y: np.stack([np.interp(y, P[np.argsort(P[:, 1]), 1], P[np.argsort(P[:, 1]), k]) for k in (0, 2)], -1)
# How pointed it is, seen from above, comes from the front edge of the lamps, which both drawings show.
lamp_side = drawn((3533, 1223), (3590, 1280), (3630, 1330), (3700, 1455), (3745, 1545), (3760, 1600))
lamp_front = A([(.1645, .826), (.1550, .810), (.1525, .790), (.1560, .740), (.1620, .710), (.1780, .679)])
ys = np.linspace(.70, .81, 24)
tx, tz = np.interp(ys, lamp_front[::-1, 1], lamp_front[::-1, 0]), np.interp(ys, lamp_side[::-1, 1], lamp_side[::-1, 2])
c0, r0 = at_y(prof, ys)[:, 1], at_y(top_rim, ys)
share_x, share_z = tx / r0[:, 0], (r0[:, 1] - tz) / (r0[:, 1] - c0)
powers = np.log(np.clip(share_z, .02, .98)) / np.log(1 - np.clip(share_x, .02, .98) ** 2)
POWER = float(np.median(powers))          # about 1: a parabola, round in the middle and steepest at the rim
ARCH_AT = .36
low_side = walk(line(low_seam[-1:], arch_[::-1]), [(0, 0), (.50, [.172, .45, -.475]), (1, 1)])
lowT = np.clip(T / CORNER, 0, 1)
ARCH_LOW = np.stack([np.interp(lowT, T, low_side[:, i]) for i in range(3)], 1)


def between(t, bulge, front=False):
    """A line of the shield, t of the way from the middle to the rim: over the nose on an arch across the middle, below it on a side wall with a little belly."""
    y = lerp(S0[:, 1], S4[:, 1], t)
    a = t
    b = (1 - a * a) ** POWER
    up = np.c_[S4[:, 0] * a, y, S4[:, 2] + (S0[:, 2] - S4[:, 2]) * b]
    if front: return up
    k = (t - ARCH_AT) / (1 - ARCH_AT)
    out = nrm(np.cross(np.gradient(S4, axis=0), S4 - ARCH_LOW))
    out = out * np.sign(out[:, :1])
    down = lerp(ARCH_LOW, S4, k) + out * bulge * np.sin(np.pi * np.clip(k, 0, 1)) * smoothstep(T / .14)[:, None]
    w = smoothstep((T - (CORNER - .035)) / .085)[:, None]
    return lerp(down, up, w)


L_ = [between(ARCH_AT, 0)] + [between(q, .010) for q in (.52, .68, .84)]
# Before the arch nothing of the sheet is used, but it has to run on straight, or the edge would curl.
w0 = smoothstep((T - .08) / .24)[:, None]
L_in, S0_ = lerp(lerp(L_[0] - (L_[1] - L_[0]), lerp(S0, L_[0], .5), w0), between(.18, 0, True), smoothstep((T - (CORNER - .035)) / .085)[:, None]), lerp(L_[0] - 2 * (L_[1] - L_[0]), S0, w0)
SH0 = loft([S0_, L_in, *L_, S4], [0, .18, ARCH_AT, .52, .68, .84, 1], knots=(np.r_[0, .1, .2, .29, .35, .39, .42, .45, .49, .55, .63, .71, .79, .85, .89, .92, .955, 1], np.r_[0, .10, .20, .30, .40, .50, .60, .70, .79, .87, .94, 1]), fine=(300, 120), spline="round", middle=True)
sh = Skin(SH0, CAMS)
# A soft edge from kink to kink, low over the nose, below which the front turns under.
SH_ = Creased(SH0, [dict(line=sh.on(line([.0005, .5700, -.6015], [.050, .5715, -.5950], [.100, .5770, -.5700], [.140, .5860, -.5420], [.180, .5995, -.4980], [.214, .6120, -.4480]), n=80), high=np.interp(np.linspace(0, 1, 80), [0, .4, .8, 1], [.0025, .0035, .0045, .0015]), wide=(.055, .040), sharp=.004)])
SHIELD = Skin(SH_, CAMS)
RIM_ED = SH0.eval(T, np.ones(N))
arch_flat = panels.smooth(sh.on(line(low_seam[-1:], arch_[::-1], [0, .5598, -.5985]), n=160), .020)
arch_flat[0, 0], arch_flat[-1, 1] = 0, 0
pu_, pv_ = sh.F.pu[-1], sh.F.pv[-1]
SHIELD_ON = sg.Polygon(np.vstack([arch_flat, [[pu_, 0], [pu_, pv_], [0, pv_]]])).buffer(0)
SEAM_ED = SH0.eval(np.zeros(N), sh.F.back(np.c_[np.zeros(N), np.linspace(arch_flat[0, 1], pv_, N)])[1])

# ================================================================ sill: painted from the front seam back to the black panel, then black under it
mat[:, 0] = np.minimum(mat[:, 0], np.interp(mat[:, 2], [-.345, -.26], [.2070, .2150]))
mat_low = mat[(mat[:, 1] < .362) & (mat[:, 2] < .118)]
mat_low = mat_low[np.argsort(mat_low[:, 2])]
belly_ = belly[np.argsort(belly[:, 2])]
B0 = walk(line(SEAM_ED[-1:], mat_low[mat_low[:, 2] > -.338], [.1990, .3420, .1230], [.2000, .3350, .1380], [.2020, .3335, .1700], [.2050, .3300, .2080]), [(0, 0), (.14, [.214, .315, -.265]), (.45, [.205, .331, -.06]), (.75, [.198, .345, .105]), (1, 1)])
B3 = walk(line([.1500, .1980, -.3480], belly_[(belly_[:, 2] > -.325) & (belly_[:, 2] < .215)], [.1940, .2772, .2277]), [(0, 0), (.14, [.178, .222, -.265]), (.45, [.194, .2355, -.06]), (.75, [.196, .250, .105]), (1, 1)])
swell = np.interp(T, [0, .08, .2, .8, 1], [0, .004, .008, .008, .004])[:, None] * A([1.0, 0, 0])
B1, B2 = lerp(B0, B3, .34) + swell, lerp(B0, B3, .70) + swell * .8
B4 = rail((0, .1400, .185, -.340), (.10, .1500, .163, -.285), (.20, .1660, .160, -.225), (.45, .1800, .163, -.060), (.75, .1860, .168, .110), (.90, .1880, .176, .190), (1, .1890, .2320, .2430))
B5 = rail((0, .1180, .178, -.325), (.10, .1300, .1515, -.268), (.20, .1450, .1490, -.215), (.45, .1560, .1500, -.060), (.75, .1600, .1510, .110), (.90, .1600, .1550, .182), (1, .1640, .1850, .2070))
B6 = B5 * [0, 1, 1] + [0, -.0008, 0]
FOOT = np.vstack([B5[:1], B4[:1]])
# The sheets run 8 cm on beyond their front edge, which is the lower end of the arch and is cut out of them.
ahead = lambda P, *q: np.vstack([line(*q, P[0], n=25)[:-1], P[np.linspace(0, N - 1, N - 24).round().astype(int)]])
F0_, F3_ = ([.1600, .3570, -.4300], [.1700, .3590, -.4120], [.1960, .3630, -.3700]), ([.1310, .2220, -.4200], [.1400, .2070, -.3850])
F0_l, F3_l = line(*F0_, B0[0], n=25), line(*F3_, B3[0], n=25)
mix = lambda t, k: [lerp(F0_l, F3_l, t)[i] + swell[0] + A([k, 0, 0]) for i in (0, 6, 12, 18)]
B1_, B2_ = ahead(B1, *mix(.34, 0)), ahead(B2, *mix(.70, 0))
B0_, B3_, B4_, B5_ = ahead(B0, *F0_), ahead(B3, *F3_), ahead(B4, [.1220, .2200, -.4150], [.1310, .2000, -.3800]), ahead(B5, [.1020, .2150, -.4000], [.1100, .1950, -.3650])
BAND = Skin(loft([B0_, B1_, B2_, B3_, B4_, B5_, B5_ * [0, 1, 1] + [0, -.0008, 0]], [0, .17, .34, .50, .68, .80, 1], knots=(np.r_[0, .04, .08, .105, .14, .17, .2, .3, .42, .55, .66, .75, .83, .91, 1], np.r_[0, .1, .2, .3, .4, .5, .6, .68, .75, .81, .88, 1]), fine=(300, 130), spline="round"), CAMS)
lower = arch[arch[:, 1] < .352][np.argsort(-arch[arch[:, 1] < .352][:, 1])]
lower = lower[lower[:, 1] > .205]
BAND_FRONT = line([.1700, .3590, -.4120], lower, B3[:1], FOOT[1:], FOOT[:1], FOOT[:1] * [.5, 1, 1], n=160)
cut_ = panels.smooth(BAND.on(BAND_FRONT, n=160), .004)
cut_[0, 1], cut_[-1, 1] = -.001, BAND.F.pv[-1] + .001
BEHIND = sg.Polygon(np.vstack([cut_, [[BAND.F.pu[-1], BAND.F.pv[-1] + .001], [BAND.F.pu[-1], -.001]]])).buffer(0)
v_b = panels.smooth(BAND.on(B3_, n=140), .02)
SILL_ON = panels.big(sg.Polygon(np.vstack([[[0, 0]], [[BAND.F.pu[-1], 0]], [[BAND.F.pu[-1], v_b[-1, 1]]], v_b[1:-1][::-1], [[0, v_b[0, 1]]]])).buffer(0).intersection(BEHIND))
BELLY_ON = panels.big(full(BAND).intersection(BEHIND).difference(SILL_ON.buffer(.0004)))

# ================================================================ what is paint on the flank, and what the black panel under it
on = lambda P, n=120: flat.on(P, n=n)
corner = [.2020, .3300, .2080]
pan = panel[(panel[:, 1] > .34) | (panel[:, 2] > .30)]
black_top = line(corner, pan[pan[:, 2] < .70], [.1420, .4840, .7230], n=300)
low_edge = line([.1890, .2470, .2500], [.2030, .3000, .2920], [.2030, .3420, .3750], [.1800, .4150, .5600], [.1420, .4840, .7300], n=200)
tl = LINE["tail_low"][np.argsort(LINE["tail_low"][:, 2])]
tail_low = line([.1420, .4840, .7300], wide(tl[tl[:, 2] > .74], (.72, .142), (.80, .108), (.86, .072), (.90, .036)), [.022, .5420, .9040], [0, .5425, .9052], n=160)
f_mat = line([.1160, .3700, .0390], [.1500, .3725, .0800], [.1880, .3760, .1300], [.1960, .3740, .1430], [.1990, .3660, .1450], [.2000, .3560, .1330], [.1990, .3440, .1240], [.2000, .3350, .1380], [.2020, .3335, .1700], corner, n=160)
pu, pv = flat.F.pu[-1], flat.F.pv[-1]
q_mat, q_top, q_tail = on(f_mat), on(black_top, 200), on(tail_low)
q_mat[0, 0], q_tail[-1, 0] = 0, pu + .0016          # both halves of the tail meet in the middle: no gap and no rounded edge there
PAINT_ON = panels.big(sg.Polygon(np.vstack([[[0, pv]], q_mat, q_top[1:], q_tail[1:], [[pu + .0016, pv]]])).buffer(0))
q_low = on(low_edge, 160)
BLACK_ON = panels.big(sg.Polygon(np.vstack([q_top, q_low[::-1], on(line([.1890, .2470, .2500], [.1940, .2772, .2277], corner), 40)])).buffer(0)).difference(PAINT_ON.buffer(.0004))
BLACK_ON = panels.big(BLACK_ON)

# ================================================================ deck of the tail, between the two seams
d0 = walk(line([0, .7480, .5750], [0, .7440, .6500], drawn((690, 1466), (665, 1500), (604, 1548), (450, 1650), (284, 1757), (240, 1792)), [0, .6034, .8872]), [(0, 0), (.30, [0, .742, .665]), (.55, [0, .705, .744]), (.80, [0, .640, .840]), (1, 1)])
e_ = TOP_ED[TOP_ED[:, 2] > .575]
d1 = walk(line(e_[e_[:, 0] > .004], [.004, .6034, .8872]), [(0, 0), (.30, [.126, .702, .665]), (.55, [.105, .664, .744]), (.80, [.071, .621, .843]), (1, 1)])
hump = np.interp(T, [0, .3, .7, 1], [.010, .012, .007, 0])[:, None] * A([.25, .8, .5])
DECK = Skin(loft([d0, lerp(d0, d1, .40) + hump * .9, lerp(d0, d1, .75) + hump, d1], [0, .40, .75, 1], knots=(np.r_[0, .12, .24, .36, .48, .60, .71, .81, .89, .95, 1], np.r_[0, .2, .4, .57, .75, .88, 1]), spline="round", middle=True), CAMS)

# ================================================================ painted box under the seat's nose
post = drawn((2512, 1832), (2500, 1900), (2513, 1960), (2510, 2050), (2520, 2150), (2545, 2270), (2600, 2432))
by = np.linspace(.357, .6185, N)
bq = line([.121, .6205, .0735], box[np.argsort(-box[:, 1])], [.1140, .3650, .0350])
bq = bq[np.argsort(bq[:, 1])]
bx = np.stack([np.interp(by, bq[:, 1], bq[:, k]) for k in range(3)], 1)
bz = np.interp(by, post[::-1, 1], post[::-1, 2])
row = lambda t, d: np.c_[bx[:, 0] * t, by, bz + (bx[:, 2] - bz) * d]
BOX = Skin(loft([row(0, 0), row(.34, .040), row(.64, .17), row(.86, .45), bx + [-.0006, 0, -.0004]], [0, .27, .53, .77, 1], knots=(9, np.r_[0, .14, .28, .42, .55, .68, .79, .9, 1]), spline="round", middle=True), CAMS)

# ================================================================ inside of the shield: a strip along the rim, the flat face behind it, and the post in the middle
iy = np.linspace(.322, .918, N)
JOINT_CUT = lambda P: P[:, 1] - (.8600 + (-.2440 - P[:, 2]) * (.0520 / .0950))
post_line = drawn((3170, 1100), (3185, 1140), (3230, 1270), (3290, 1420), (3345, 1560), (3390, 1720), (3401, 1850), (3385, 1980), (3340, 2200), (3290, 2380), (3262, 2480), (3245, 2508), (3215, 2560))
z_post = np.interp(iy, post_line[::-1, 1], post_line[::-1, 2])
outer = RIM_ED[np.argsort(RIM_ED[:, 1])]
o_ = np.stack([np.interp(iy, outer[:, 1], outer[:, k]) for k in range(3)], 1)
strip = o_ + np.c_[-.012 * np.ones(N), 0 * iy, .008 + 0 * iy]
wall = strip + np.c_[-.020 * np.ones(N), 0 * iy, .016 + 0 * iy]
strip[:, 0], wall[:, 0] = np.minimum(strip[:, 0], np.interp(iy, [.80, .87, .918], [.22, .150, .080])), np.minimum(wall[:, 0], np.interp(iy, [.80, .87, .918], [.20, .130, .068]))
half = np.interp(iy, [.32, .45, .60, .72, .85, .92], [.128, .098, .070, .058, .058, .058])
sharez = lambda t, x: np.c_[x, iy, lerp(z_post, wall[:, 2], t)]
IN = loft([np.c_[0 * iy, iy, z_post], sharez(.05, half * .55), sharez(.36, half), sharez(.80, half * 1.30), wall, strip, o_ + [-.0010, 0, .0004]], [0, .22, .42, .57, .84, .93, 1],
          knots=(np.r_[0, .06, .15, .3, .45, .6, .75, .88, 1], np.r_[0, .11, .22, .32, .42, .50, .57, .69, .80, .86, .93, 1]), middle=True)
INNER = Skin(IN, CAMS)
g_ = np.stack(np.meshgrid(IN.gu, IN.gv, indexing="ij"), -1).reshape(-1, 2)
over = JOINT_CUT(IN.eval(g_[:, 0], g_[:, 1])).reshape(len(IN.gu), len(IN.gv))
stop = A([np.interp(0, over[:, j], IN.gu) if over[-1, j] > 0 else 1.0 for j in range(len(IN.gv))])
INNER_ON = sg.Polygon(np.vstack([[[0, 0]], INNER.F.to(stop, IN.gv), [[0, INNER.F.pv[-1]]]])).buffer(0)

# ================================================================ rubber footboard: it slopes up from the paint, round to a sloping floor, and ends in a tongue on each side
hem = line(mat[np.argsort(mat[:, 2])][mat[np.argsort(mat[:, 2])][:, 1] < .362], [.1990, .3560, .1330], [.1980, .3660, .1450], [.1960, .3750, .1430], [.1880, .3765, .1300], [.1500, .3730, .0800], [.1160, .3705, .0390], bx[2] + [-.002, 0, -.001], n=360)
hem = hem[hem[:, 2] > -.343]
hem[:, 0] -= np.interp(hem[:, 2], [-.30, -.24], [.007, 0])          # where the sill rounds inwards the board keeps clear of it
floor_y = lambda z: np.interp(z, [-.352, -.300, -.261, -.045, .039, .145], [.352, .338, .3335, .3520, .3650, .3790])
half_floor = sg.Polygon(np.vstack([hem[:, [0, 2]] - [.0012, 0], [[0, -.024], [0, -.300], [.120, -.320], [hem[0, 0] - .030, -.352], [hem[0, 0] - .002, -.352]]])).buffer(0)
half_floor = panels.big(half_floor.buffer(-.0004)).simplify(.0004)
rim_line = sg.LineString(hem[:, [0, 2]])
rim_s, rim_h = arc(hem[:, [0, 2]]), hem[:, 1]


def floor_at(q, h):
    """The board's rim lies on the measured edge, and 22 mm inwards it has risen to the floor."""
    p = np.c_[np.abs(q[:, 0]), q[:, 1]]
    pts = shapely.points(p)
    d = shapely.distance(rim_line, pts)
    low = np.interp(shapely.line_locate_point(rim_line, pts), rim_s, rim_h)
    t = np.sin(np.clip(d / .022, 0, 1) * np.pi / 2)
    y = lerp(np.minimum(low, floor_y(p[:, 1])), floor_y(p[:, 1]), t)
    return np.c_[q[:, 0], y + np.reshape(h, -1), q[:, 1]]


mirrored = lambda g: panels.big(shapely.unary_union([g.buffer(8e-4), affinity.scale(g, -1, 1, origin=(0, 0)).buffer(8e-4)]).buffer(-8e-4))
FLOOR = plate(mirrored(half_floor), floor_at, .005, .0008, 1, .009)
# Moulded into it: a fan of low ribs on each side, and a border round them. Traced from the pictures of the cream one.
pad = sg.Polygon([(.034, -.250), (.150, -.270), (.176, -.215), (.170, -.020), (.120, .000), (.034, -.045)]).buffer(-.008).buffer(.008)
RIBS = [plate(panels.big(pad.difference(pad.buffer(-.0032))), lambda q, h: floor_at(q, h) + [0, .0016, 0], .003, .0006, 1, .015)]
for k in range(13):
    z0 = -.262 + .021 * k
    r = sg.LineString([(.020, z0 + .030), (.090, z0 + .008), (.190, z0 - .018)]).buffer(.0022, 2).intersection(pad.buffer(-.008))
    if not r.is_empty and panels.big(r).area > 1e-4: RIBS.append(plate(panels.big(r), lambda q, h: floor_at(q, h) + [0, .0014, 0], .003, .0005, 1, .02))


def seen_loop(skin, view, *px, left=False, r=0.0, closed=True):
    return skin.loop(panels.curve(skin.seen(view, PIX(*px), left), 40, .004, closed), r)


# ---------------------------------------------------------------- what is cut out: lamps, and the pockets of the footrests
TURN = SHIELD.loop(panels.curve(SHIELD.on(np.c_[lerp(A([.1645, .1600, .1540, .1525, .1545, .1575, .1620, .1700, .1780, .1850, .1908, .1908, .1850, .1780, .1710, .1660]), 0, 0), A([.8265, .8200, .8060, .7880, .7550, .7300, .7080, .6900, .6790, .6890, .7010, .7100, .7400, .7750, .8090, .8250]),
                                              A([-.3815, -.3860, -.3965, -.4100, -.4330, -.4450, -.4575, -.4670, -.4690, -.4600, -.4480, -.4440, -.4300, -.4130, -.3960, -.3835])], n=90), 60, .003, True), .0012)
SIGNAL = seen_loop(FLANK, "d_right", (405, 1785), (408, 1770), (450, 1748), (520, 1716), (600, 1686), (640, 1676), (670, 1674), (720, 1680), (775, 1688), (800, 1698), (808, 1704), (800, 1714), (770, 1724), (700, 1740), (600, 1764), (500, 1790), (455, 1799), (415, 1795), r=.0015)
POCKET = seen_loop(FLANK, "d_right", (1622, 2262), (1640, 2250), (1690, 2252), (1720, 2282), (1880, 2346), (1960, 2376), (1996, 2405), (2000, 2440), (1975, 2482), (1945, 2502), (1900, 2496), (1838, 2468), (1800, 2430), (1720, 2362), (1640, 2300), r=.003)

# The hollow in the belly's left side where the stand folds up, from the side drawing, in metres along and up.
BAY = [(-.050, .212), (.062, .2115), (.085, .206), (.160, .202), (.182, .193), (.189, .176), (.183, .166), (-.046, .166)]
bay_ = BAND.on(np.array([(np.interp(y, [.150, .165, .20, .26], [.158, .182, .191, .195]), y, z) for z, y in even(A(BAY + BAY[:1], float), 60)]))
BAY_ON = sg.Polygon(bay_).buffer(0).buffer(-.004).buffer(.004)

if __name__ == "__main__":
    import pickle
    print("shield power", round(POWER, 2), "from", np.nanmin(powers).round(2), "to", np.nanmax(powers).round(2), "areas dm2", round(PAINT_ON.area * 100, 1), round(BLACK_ON.area * 100, 1), round(SHIELD_ON.area * 100, 1), round(SILL_ON.area * 100, 1))
    for n, s_, ls in (("flank", BASE, (F0, F1, F2, F3, F4, F5)), ("shield", SH0, (S0, S4)), ("sill", BAND.S, (B0_, B3_, B4_, B5_))):
        print(n, "off its lines, mm:", [f"{np.median(d):.1f} to {d.max():.1f}" for d in (s_.foot(q[::4])[2] * 1000 for q in ls)])
    walls = []
    paint = lambda s, poly, **k: H.put("body", "paint", s.cut(poly, walls=walls, **{**dict(gap=.0008, radius=.0010, cell=.011, step=.006, depth=.004), **k}), mirror=True)
    paint(FLANK, PAINT_ON.difference(SIGNAL.buffer(-.001)), middle=True)
    paint(SHIELD, SHIELD_ON.difference(TURN.buffer(-.001)), middle=True, step=.005, radius=.0012, depth=.0015)
    paint(BAND, SILL_ON, cell=.013)
    paint(DECK, full(DECK), middle=True)
    paint(BOX, full(BOX), middle=True)
    H.put("body", "black", FLANK.cut(panels.big(BLACK_ON.difference(POCKET)), gap=.0008, radius=.0012, depth=.005, cell=.014, step=.006), *walls, mirror=True)
    under = lambda on: BAND.cut(panels.big(on), gap=.0004, radius=.0010, depth=.003, cell=.02, step=.009, middle=True)
    v, n, f = under(BELLY_ON.difference(BAY_ON))
    H.put("body", "black", under(BELLY_ON), (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))
    H.put("body", "mat", INNER.cut(INNER_ON, gap=.0006, radius=.0008, depth=.0015, middle=True, cell=.010), *RIBS, mirror=True)
    H.put("body", "mat", FLOOR)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for v in asked("street1", "cream"): sketch(H, v, WORK / f"s_{v}.jpg", crop=CROP.get(v))
