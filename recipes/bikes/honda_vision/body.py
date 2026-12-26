"""The panels of the Vision: shield with its lamps and side wings, what lies behind it, sills, flanks and tail, the mats of floor and box.

Lines are pixels (px, py) of the picture from the right (t6), each with x, the distance from the middle, which pairs of pictures gave. What looks to the side is a sheet over the side
plane whose x runs smoothly through such places (`field`); what wraps round the scooter is a loft from the middle outwards."""
from kit import *
import shapely
import shapely.geometry as sg
import shapely.ops
from scipy.interpolate import PchipInterpolator, RBFInterpolator

from vehicles import panels
from vehicles.shapes import even, face, grid, lerp, nrm
from vehicles.twowheel import Skin, loft, plate

H = Heap()
N = 241
T = np.linspace(0, 1, N)
full = lambda s: sg.box(s.F.pu[0], s.F.pv[0], s.F.pu[-1], s.F.pv[-1])


def at(*rows):
    """Places from (px, py, x)."""
    r = A(rows, float)
    return side(r[:, :2], r[:, 2])


def run(ts, P, n=N):
    """A line through places at the shares `ts`."""
    return PchipInterpolator(ts, P)(np.linspace(0, 1, n))


def field(places, z, y, knots=(16, 9), smooth=1e-7, lines=9):
    """A sheet over the side plane between z[0]..z[1] and y[0]..y[1], x running through `places` [(x, y, z)]."""
    P = A(places, float)
    f = RBFInterpolator(P[:, [2, 1]], P[:, 0], kernel="cubic", smoothing=smooth)
    zs = np.linspace(*z, N)
    return Skin(loft([np.c_[f(np.c_[zs, np.full(N, h)]), np.full(N, h), zs] for h in np.linspace(*y, lines)], np.linspace(0, 1, lines), knots=knots, fine=(260, 130), spline="round"), CAMS)


def drawn(skin, px, r=.003, ang=55, view="t6", left=False):
    """An outline seen in a picture, laid on a sheet."""
    return panels.rnd(skin.loop(panels.curve(skin.seen(view, A(px, float), left), ang, .003, True), 0), r)


# ================================================================ shield: rows across it from the middle to the rim. Its rim runs down the edge of the hood, jumps out at a shelf and goes on down the wing
RIM_PX = ((1509, 458, .150), (1560, 464, .163), (1604, 494, .178), (1644, 536, .190), (1668, 580, .192), (1672, 606, .184), (1625, 628, .186), (1578, 640, .194), (1564, 660, .203), (1564, 740, .206), (1570, 830, .200), (1578, 930, .193), (1584, 1030, .189), (1584, 1086, .186), (1586, 1130, .160), (1588, 1165, .100))
RIM = at(*RIM_PX)
RIM[-1] = [.0985, .1990, -.3180]
o_ = np.argsort(RIM[:, 1])
RIMX, RIMZ = (PchipInterpolator(RIM[o_, 1], RIM[o_, k]) for k in (0, 2))
ARCH = at((1790, 706, 0), (1768, 711, .060), (1745, 716, .108), (1727, 727, .142), (1709, 749, .162), (1693, 797, .168), (1660, 870, .168), (1642, 934, .162), (1626, 1028, .145), (1612, 1110, .118), (1597, 1168, .0985))
ARCH[-1] = [.0980, .1985, -.3300]
arch_s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ARCH, axis=0), axis=1))]
ARCH_AT = PchipInterpolator(arch_s, ARCH)
MID = side(((1572, 424), (1590, 424), (1622, 431), (1667, 456), (1714, 498), (1750, 530), (1788, 568), (1825, 620), (1845, 662), (1848, 681), (1836, 695), (1812, 703)))
PZ = PchipInterpolator(MID[1:][::-1, 1] + np.arange(len(MID) - 1) * 1e-6, MID[1:][::-1, 2])
# How far back a row across has come at each share of its width. Twelve measured places lie on this one line: nearly flat to nine tenths, then round the edge.
drop = PchipInterpolator([0, .08, .20, .40, .55, .66, .77, .87, .93, .97, 1], [0, .010, .060, .150, .245, .310, .390, .475, .565, .730, 1])
tt = np.linspace(0, 1, 81)
yr_ = A([RIM[0, 1], .900, .880, .855, .830, .805, .788, .774, .762, .748, .735, .720, .700, .675, .640, .595, .540, .480, .420, .360, .300, .262, .230, .1995])
mid_y = PchipInterpolator(yr_[:13][::-1], [MID[-1, 1], MID[-2, 1], MID[-3, 1], .706, .722, .742, .765, .790, .812, .838, .868, .900, MID[1, 1]])
low_y = np.linspace(.600, .200, 14)
dense_s = np.linspace(arch_s[4], arch_s[-1], 400)
row_s = PchipInterpolator(np.r_[low_y[::-1], .640, .660, .678, .692], np.r_[[dense_s[np.abs(ARCH_AT(dense_s)[:, 1] - y).argmin()] for y in low_y[::-1]], arch_s[3], arch_s[2], arch_s[1], 0])
soft_ = lambda w: np.where(w <= 1, w, 1 + .5 * (1 - np.exp(-2 * np.maximum(w - 1, 0))))
rows = []
for yr in yr_:
    rim = A([float(RIMX(yr)), yr, float(RIMZ(yr))])
    e = A([0, float(mid_y(yr)), float(PZ(np.clip(mid_y(yr), MID[-1, 1], MID[1, 1])))]) if yr >= .700 else ARCH_AT(float(row_s(yr)))
    w = (1 - drop(tt)) / max(1 - float(drop(np.clip(e[0] / rim[0], 0, .97))), 1e-3)
    q = rim + (e - rim) * soft_(w)[:, None]
    rows.append(np.c_[tt * rim[0], q[:, 1:]])
rows = np.stack(rows)
ts_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rows[:, 52], axis=0), axis=1))]
ts_ /= ts_[-1]
COLS = (0, 8, 16, 26, 36, 46, 56, 64, 70, 74, 77, 79, 80)
SHIELD = Skin(loft([np.stack([PchipInterpolator(ts_, rows[:, j, k])(T) for k in range(3)], 1) for j in COLS], tt[list(COLS)], knots=(np.linspace(0, 1, 24), np.r_[0, .06, .13, .22, .32, .43, .54, .65, .75, .83, .89, .93, .965, 1]), fine=(340, 170), spline="round", middle=True), CAMS)
c7 = lambda *p: A([(480 + x / 1.1, 50 + y / 1.1) for x, y in p])          # read on a picture enlarged 1.1 times
fold = even(panels.curve(SHIELD.seen("t7", c7((1250, 683), (1200, 676), (1150, 670), (1100, 655), (1075, 632))), 70, .008), 60, False)
SHIELD = Skin(Creased(SHIELD.S, [dict(line=fold, high=np.interp(np.linspace(0, 1, 60), [0, .25, .8, 1], [.001, .0050, .0060, .002]), wide=(.022, .030), sharp=.004)]), CAMS)
rim_e = np.stack([[float(RIMX(y)), y, float(RIMZ(y))] for y in np.linspace(RIM[0, 1], RIM[-1, 1], 420)])
arch_e = ARCH_AT(np.linspace(0, arch_s[-1], 260))
q = np.vstack([[[0, 0]], SHIELD.on(rim_e, n=420), SHIELD.on(arch_e[::-1], n=260)])
q[-1, 1] = 0
SHIELD_ON = panels.big(sg.Polygon(q).buffer(0).intersection(full(SHIELD)))
seam = panels.curve(SHIELD.seen("t7", c7((1250, 683), (1246, 690), (1210, 706), (1165, 735), (1140, 760), (1120, 775))), 70, .004)
LENS = panels.rnd(SHIELD.loop(panels.curve(SHIELD.seen("t7", c7((1047, 477), (1062, 479), (1120, 512), (1192, 548), (1205, 566), (1245, 612), (1290, 668), (1313, 703), (1306, 709), (1283, 703), (1232, 680), (1188, 648), (1142, 600), (1102, 552), (1068, 510))), 60, .003, True), 0), .003)

# ================================================================ behind the shield: from the steering column to the rim, the lower part a dark mat
SP = side(((1461, 497), (1478, 550), (1500, 612), (1522, 645), (1534, 684), (1520, 760), (1490, 902), (1462, 990), (1440, 1050)))
yi = np.linspace(.300, .898, N)
o_ = np.argsort(SP[:, 1])
spz = PchipInterpolator(SP[o_, 1], SP[o_, 2])(np.clip(yi, SP[o_[0], 1], SP[o_[-1], 1]))
rs_ = SHIELD.S.eval(*SHIELD.F.back(SHIELD.on(rim_e, n=420)))          # where the shield's rim really came to lie
o_ = np.argsort(rs_[:, 1])
rx, rz = np.interp(yi, rs_[o_, 1], rs_[o_, 0]) - .0012, np.interp(yi, rs_[o_, 1], rs_[o_, 2]) + .0014
cx = np.interp(yi, [.30, .45, .60, .68, .74, .80, .88], [.060, .058, .052, .050, .052, .056, .070])
dish = np.interp(yi, [.30, .60, .70, .78, .84, .90], [.000, .003, .008, .012, .010, .004])          # above, a hollow on each side for the lock and small things
mix = lambda t, d: np.c_[lerp(cx, rx, t), yi, lerp(spz - .020, rz, t) - dish * d]
INNER = Skin(loft([np.c_[0 * yi, yi, spz], np.c_[cx * .72, yi, spz - .004], np.c_[cx, yi, spz - .020], mix(.22, .8), mix(.5, 1), mix(.78, .7), mix(.95, .1), np.c_[rx, yi, rz]], [0, .20, .30, .44, .62, .82, .95, 1],
                   knots=(np.r_[0, .08, .16, .24, .32, .40, .48, .55, .61, .66, .70, .73, .76, .79, .83, .88, .94, 1], np.r_[0, .10, .19, .25, .31, .40, .52, .64, .76, .87, .95, 1]), fine=(240, 180), spline="round", middle=True), CAMS)
c5 = lambda *p: A([(330 + x / 1.05, 70 + y / 1.05) for x, y in p])
ms = panels.curve(INNER.seen("t5", c5((1165, 634), (1195, 640), (1222, 688), (1250, 765), (1284, 850), (1318, 925), (1330, 950))), 80, .004)
MAT_ON = panels.big(sg.Polygon(np.vstack([[[ms[0, 0], -.01]], ms, [[ms[-1, 0], INNER.F.pv[-1] + .01], [-.01, INNER.F.pv[-1] + .01], [-.01, -.01]]])).buffer(0).intersection(full(INNER)))
UPPER_ON = panels.big(full(INNER).difference(MAT_ON.buffer(.0004)))

# ================================================================ sill and flank: one painted body with a seam across
PLACES = np.vstack([[MARK["notch"], MARK["mat_low"], MARK["red_low"], MARK["grey_low"], [.120, .204, -.300], [.128, .204, -.200], [.150, .206, -.050], [.157, .213, .085], [.190, .291, .136], [.209, .410, .260], [.197, .371, .117], [.176, .513, .218], [.133, .674, .218], [.208, .622, .348],
                     [.207, .473, .350], [.194, .300, -.150], [.196, .310, 0], [.186, .250, -.200], [.186, .250, -.050], [.180, .250, .080], [.150, .752, .780], [.040, .800, .900], [.118, .765, .640], [.145, .745, .480], [.070, .740, .860], [.140, .700, .740], [.196, .450, .190]]])
SILL = FLANK = field(PLACES, (.930, -.330), (.196, .830), knots=(20, 13), smooth=1e-5, lines=16)          # one sheet for both, so that they meet without a step
c6 = lambda *p: A([(230 + x / .95, 60 + y / .95) for x, y in p])
EDGE = c6((1286, 977), (1200, 968), (1100, 955), (1000, 942), (945, 925), (890, 885))          # where the mats meet the paint
POCKET = c6((890, 885), (835, 848), (800, 803), (781, 765), (779, 752), (792, 730), (830, 706), (862, 692))
SEAT_ = c6((862, 690), (838, 652), (800, 612), (745, 582), (690, 560), (600, 531), (450, 503), (300, 478), (200, 462), (115, 459))
TAIL_ = c6((112, 462), (165, 490), (250, 520), (330, 560), (410, 606), (452, 628))
LOWER = c6((452, 628), (500, 664), (560, 698), (605, 742), (650, 800), (700, 868), (736, 930), (757, 952), (830, 1002), (868, 1040), (905, 1054))
BOTTOM = c6((905, 1054), (1000, 1057), (1150, 1059), (1250, 1057), (1287, 1049))
SEAM_ = c6((722, 905), (735, 862), (800, 880), (870, 899), (893, 892))
whole_ = drawn(FLANK, np.vstack([POCKET, SEAT_[1:], TAIL_[1:], LOWER[1:], BOTTOM[1:], EDGE[:-1]]), .002)
seam_px = FLANK.seen("t6", c6((700, 930), (722, 895), (735, 862), (800, 880), (870, 896), (890, 886), (915, 870)))
seam_l = sg.LineString(even(seam_px, 60, False))
halves = sorted(shapely.ops.split(whole_, seam_l).geoms, key=lambda g: -FLANK.S.eval(*FLANK.F.back(A(g.representative_point().coords)))[0, 1])
FLANK_ON, SILL_ON = max((g for g in halves[:-1]), key=lambda g: g.area), halves[-1]
rib = even(panels.curve(FLANK.seen("t6", c6((655, 652), (720, 655), (790, 672), (858, 692))), 70, .008), 60, False)
rib2 = even(panels.curve(FLANK.seen("t6", c6((655, 655), (680, 720), (730, 800), (790, 860), (850, 890))), 70, .008), 60, False)
tail_l = even(panels.curve(FLANK.seen("t6", c6((150, 478), (260, 505), (360, 545), (440, 600))), 70, .008), 60, False)
FLANK = Skin(Creased(FLANK.S, [dict(line=rib, high=np.interp(np.linspace(0, 1, 60), [0, .2, .8, 1], [0, .0045, .0055, .003]), wide=(.040, .050), sharp=.006), dict(line=rib2, high=np.interp(np.linspace(0, 1, 60), [0, .2, .8, 1], [0, .0050, .0040, .001]), wide=(.045, .030), sharp=.006),
                               dict(line=tail_l, high=np.interp(np.linspace(0, 1, 60), [0, .2, .8, 1], [.001, .0035, .0035, 0]), wide=(.018, .030), sharp=.004)]), CAMS)
sill_l = even(panels.curve(SILL.seen("t6", c6((1200, 1000), (1100, 1010), (980, 985), (900, 975), (865, 975))), 70, .008), 60, False)
SILL = Skin(Creased(SILL.S, [dict(line=sill_l, high=np.interp(np.linspace(0, 1, 60), [0, .3, .8, 1], [0, .0040, .0050, .002]), wide=(.030, .035), sharp=.005)]), CAMS)
VENT = drawn(SILL, c6((862, 976), (880, 984), (930, 1044), (922, 1046), (885, 1018)), .002)

# ================================================================ box under the seat and its sides, dark
bx = side(c6((968, 655), (950, 672), (953, 720), (958, 800), (966, 880), (975, 905), (1000, 925)))
yb = np.linspace(.3330, .6240, N)
o_ = np.argsort(bx[:, 1])
zb = np.interp(yb, bx[o_, 1], bx[o_, 2])
xs_ = np.interp(yb, [.333, .40, .50, .58, .624], [.186, .182, .168, .140, .124])
zs_ = np.interp(yb, [.333, .372, .42, .50, .56, .60, .624], [.060, .120, .195, .240, .215, .200, .210])
xk = np.interp(yb, [.333, .45, .624], [.105, .100, .096])
BOX = Skin(loft([np.c_[0 * yb, yb, zb], np.c_[xk * .55, yb, zb + .004], np.c_[xk, yb, zb + .030], np.c_[lerp(xk, xs_, .50), yb, lerp(zb + .030, zs_, .42)], np.c_[lerp(xk, xs_, .86), yb, lerp(zb + .030, zs_, .80)], np.c_[xs_ - .0015, yb, zs_ + .012]], [0, .20, .38, .60, .82, 1],
                knots=(np.r_[0, .12, .25, .38, .5, .62, .74, .84, .92, 1], np.r_[0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1]), fine=(200, 200), spline="round", middle=True), CAMS)

# ================================================================ floor
EDGE3 = SILL.S.eval(*SILL.F.back(SILL.seen("t6", EDGE)))
hz = np.linspace(EDGE3[0, 2] - .004, .115, 160)
ex_, ey_ = (PchipInterpolator(EDGE3[:, 2], EDGE3[:, k]) for k in (0, 1))
hem = np.c_[ex_(np.clip(hz, EDGE3[0, 2], EDGE3[-1, 2])) - .0030, hz]
half_floor = panels.big(sg.Polygon(np.vstack([hem, [[0, hz[-1]], [0, hz[0]]]])).buffer(0))
FY = side(((1440, 1046), (1350, 1034), (1260, 1008)))
fy = lambda z: np.interp(z, FY[:, 2], FY[:, 1])
mirrored = lambda g: panels.big(shapely.unary_union([g.buffer(8e-4), shapely.affinity.scale(g, -1, 1, origin=(0, 0)).buffer(8e-4)]).buffer(-8e-4))


def floor_at(q, h):
    """The board lies between the sills; towards its rims it comes down to their edge."""
    z = np.clip(q[:, 1], EDGE3[0, 2], EDGE3[-1, 2])
    d = np.clip((ex_(z) - .0030 - np.abs(q[:, 0])) / .030, 0, 1)
    y = lerp(np.minimum(ey_(z) + .001, fy(q[:, 1])), fy(q[:, 1]), np.sin(d * np.pi / 2))
    return np.c_[q[:, 0], y - .0015 + np.reshape(h, -1), q[:, 1]]


if __name__ == "__main__":
    import pickle
    print("areas dm2", {n: round(g.area * 100, 1) for n, g in dict(shield=SHIELD_ON, lens=LENS, sill=SILL_ON, flank=FLANK_ON, vent=VENT, mat=MAT_ON, upper=UPPER_ON).items()})
    walls = []
    cut = lambda s, poly, **k: s.cut(poly, walls=walls, **{**dict(gap=.0008, radius=.0010, cell=.010, step=.006, depth=.003), **k})
    H.put("body", "paint", cut(SHIELD, SHIELD_ON.difference(LENS.buffer(-.0010)), middle=True, step=.005, cell=.0085, along=(fold,)), cut(SILL, panels.big(SILL_ON.difference(VENT)), along=(sill_l,)), cut(FLANK, FLANK_ON, along=(rib, rib2, tail_l), depth=.004), INNER.cut(UPPER_ON, gap=.0006, radius=.0008, depth=.002, cell=.010, middle=True), mirror=True)
    H.put("body", "mat", INNER.cut(MAT_ON, gap=.0006, radius=.0008, depth=.002, cell=.011, middle=True), BOX.cut(full(BOX), gap=.0004, radius=.001, depth=.002, cell=.011, middle=True), mirror=True)
    H.put("body", "mat", plate(mirrored(half_floor), floor_at, .010, .0020, 2, .012))
    H.put("body", "groove", SHIELD.raised(seam_ := panels.big(sg.LineString(seam).buffer(.0009)), .0004, .0001, 0, .008, 1), mirror=True)
    H.put("body", "black", *walls, mirror=True)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for v in asked("t6", "t7", "t1"): sketch(H, v, WORK / f"s_{v}.jpg", crop=CROP.get(v))
