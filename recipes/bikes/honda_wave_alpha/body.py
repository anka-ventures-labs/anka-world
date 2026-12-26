"""The panels of the Wave Alpha: leg shield with its lid, the covers behind it, the tunnel over the frame, flanks, tail and the box under the seat.

Lines are pixels (px, py) of the large picture from the right, each with x, the distance from the middle, which pairs of pictures gave. What looks to the side is a sheet over the side
plane whose x runs smoothly through such places (`field`); what wraps round the bike is a loft from the middle outwards."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator, RBFInterpolator

from vehicles import panels
from vehicles.shapes import even, face, grid, lerp, nrm
from vehicles.twowheel import Skin, loft, plate

H = Heap()
N = 241
T = np.linspace(0, 1, N)
full = lambda s: sg.box(s.F.pu[0], s.F.pv[0], s.F.pu[-1], s.F.pv[-1])
smoothstep = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))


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
    f = RBFInterpolator(P[:, [2, 1]], P[:, 0], kernel="thin_plate_spline", smoothing=smooth)
    zs = np.linspace(*z, N)
    return Skin(loft([np.c_[f(np.c_[zs, np.full(N, h)]), np.full(N, h), zs] for h in np.linspace(*y, lines)], np.linspace(0, 1, lines), knots=knots, fine=(260, 130), spline="round"), CAMS)


def drawn(skin, px, r=.003, ang=55, view="side", left=False):
    """An outline seen in a picture, laid on a sheet."""
    return panels.rnd(skin.loop(panels.curve(skin.seen(view, A(px, float), left), ang, .003, True), 0), r)


# ================================================================ leg shield: rows across it from the middle to the rim
RIM_PX = ((2312, 722, .150), (2350, 780, .154), (2400, 830, .160), (2432, 872, .169), (2440, 920, .180), (2437, 960, .188), (2430, 1010, .196), (2407, 1070, .198), (2381, 1140, .198), (2355, 1249, .195), (2308, 1386, .188), (2273, 1491, .183),
          (2245, 1555, .184), (2168, 1630, .191), (2155, 1665, .186), (2145, 1760, .165), (2137, 1870, .135), (2160, 1930, .108), (2175, 1957, .0975))
RIM = at(*RIM_PX)
o_ = np.argsort(RIM[:, 1])
RIMX, RIMZ = (PchipInterpolator(RIM[o_, 1], RIM[o_, k]) for k in (0, 2))
ARCH = at((2650, 1024, .078), (2624, 1016, .112), (2608, 1076, .138), (2587, 1134, .149), (2487, 1323, .152), (2392, 1513, .140), (2297, 1707, .120), (2230, 1845, .106), (2175, 1957, .0975))
ARCH = np.vstack([side([(2700, 1030)], 0.0), ARCH])
arch_s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ARCH, axis=0), axis=1))]
ARCH_AT = PchipInterpolator(arch_s, ARCH)
MID = side(((2462, 682), (2500, 712), (2560, 770), (2640, 852), (2690, 920), (2735, 998), (2722, 1027)))
PZ = PchipInterpolator(MID[::-1, 1], MID[::-1, 2])
drop = PchipInterpolator([0, .06, .14, .25, .40, .55, .75, .90, 1], [0, .030, .120, .270, .455, .610, .800, .925, 1])
tt = np.linspace(0, 1, 41)
# Which place of the wheel's arch belongs to a row. Along its top the arch runs level, so by its length and not by its height.
low_y = np.linspace(.600, RIM[-1, 1] + .004, 12)
dense_s = np.linspace(arch_s[3], arch_s[-1], 400)
row_s = PchipInterpolator(np.r_[low_y[::-1], .612, .640, .665, .690, .712], np.r_[[dense_s[np.abs(ARCH_AT(dense_s)[:, 1] - y).argmin()] for y in low_y[::-1]], arch_s[4], arch_s[3], arch_s[2], arch_s[1], 0])
mid_y = PchipInterpolator([.712, .722, .738, .765, .795, .825, .850, .8705], [MID[-1, 1] - .0005, MID[-1, 1], MID[-2, 1], .775, .815, .852, .876, MID[0, 1]])
soft_ = lambda w: np.where(w <= 1, w, 1 + .5 * (1 - np.exp(-2 * np.maximum(w - 1, 0))))
rows = []
for yr in np.r_[.8705, .850, .825, .795, .765, .738, .722, .712, .701, .690, .665, .640, .612, .570, .520, .470, .420, .370, .320, .270, .230, RIM[-1, 1] + .004]:
    rim = A([float(RIMX(yr)), yr, float(RIMZ(yr))])
    if yr >= .712: e = A([0, float(mid_y(yr)), float(PZ(np.clip(mid_y(yr), MID[-1, 1], MID[0, 1])))]) if yr > .712 else ARCH[0]
    else: e = ARCH_AT(float(row_s(yr)))
    # From the rim through the arch's edge, and level beyond it, where nothing is left of the sheet.
    w = (1 - drop(tt)) / max(1 - float(drop(np.clip(e[0] / rim[0], 0, .97))), 1e-3)
    q = rim + (e - rim) * soft_(w)[:, None]
    rows.append(np.c_[tt * rim[0], q[:, 1:]])
rows = np.stack(rows)
ts_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rows[:, 24], axis=0), axis=1))]
ts_ /= ts_[-1]
y_low = RIM[-1, 1] + .004
COLS = (0, 4, 8, 13, 18, 24, 30, 35, 38, 40)
SHIELD = Skin(loft([np.stack([PchipInterpolator(ts_, rows[:, j, k])(T) for k in range(3)], 1) for j in COLS], tt[list(COLS)], knots=(np.linspace(0, 1, 17), np.r_[0, .06, .13, .22, .32, .43, .54, .65, .76, .86, .94, 1]), fine=(300, 140), spline="round", middle=True), CAMS)
belt = even(panels.curve(SHIELD.seen("side", A(((2452, 872), (2540, 888), (2620, 922), (2700, 968), (2722, 984)), float)), 70, .008), 70, False)
crest = even(panels.curve(SHIELD.seen("cat", A(((1100, 1222), (1140, 1240), (1170, 1262), (1215, 1320), (1255, 1385)), float)), 70, .008), 60, False)
SHIELD = Skin(Creased(SHIELD.S, [dict(line=belt, high=np.interp(np.linspace(0, 1, 70), [0, .3, .9, 1], [0, .0045, .0045, .002]), wide=(.040, .045), sharp=.005),
                                 dict(line=crest, high=np.interp(np.linspace(0, 1, 60), [0, .2, .9, 1], [.001, .0035, .0035, .001]), wide=(.020, .035), sharp=.005)]), CAMS)
rim_e = np.stack([[float(RIMX(y)), y, float(RIMZ(y))] for y in np.linspace(.8705, y_low, 260)])
arch_e = ARCH_AT(np.linspace(0, arch_s[-1], 260))
q = np.vstack([[[0, 0]], SHIELD.on(rim_e, n=260), SHIELD.on(arch_e[::-1], n=260)])
q[-1, 1] = 0
SHIELD_ON = panels.big(sg.Polygon(q).buffer(0).intersection(full(SHIELD)))
seam = SHIELD.seen("side", A(((2318, 729), (2400, 762), (2500, 803), (2560, 838), (2640, 893), (2680, 932), (2712, 982), (2704, 1012), (2694, 1040)), float))
seam = panels.curve(seam, 70, .004)
LID_ON = panels.big(sg.Polygon(np.vstack([[[-.01, -.01]], [[-.01, seam[0, 1] + .004]], seam, [[seam[-1, 0] + .01, seam[-1, 1]], [seam[-1, 0] + .01, -.01]]])).buffer(0).intersection(SHIELD_ON))
WING_ON = panels.big(SHIELD_ON.difference(LID_ON.buffer(.0002)))

# ================================================================ covers behind the shield: the tunnel from the steering head over the frame to the box
SP = (0, .12, .24, .34, .42, .52, .68, .80, .88, .94, 1)
spine = run(SP, side(((2170, 800), (2200, 870), (2228, 945), (2203, 1012), (2160, 1055), (2100, 1115), (1985, 1237), (1910, 1310), (1800, 1322), (1700, 1284), (1626, 1250))))
outer = run(SP, at((2316, 728, .143), (2392, 838, .150), (2427, 940, .170), (2417, 988, .176), (2312, 1000, .118), (2200, 1080, .081), (2010, 1240, .073), (1800, 1403, .077), (1720, 1378, .084), (1630, 1335, .084), (1540, 1290, .086)))
part = lambda x, d: np.c_[outer[:, 0] * x, lerp(spine, outer, d)[:, 1:]]
TUNNEL = Skin(loft([spine, part(.22, .012), part(.42, .08), part(.62, .27), part(.82, .60), outer], [0, .18, .36, .56, .78, 1], knots=(np.r_[0, .06, .12, .18, .24, .30, .36, .43, .52, .60, .68, .76, .84, .92, 1], np.r_[0, .12, .24, .36, .48, .62, .78, .9, 1]),
                   fine=(300, 110), spline="round", middle=True), CAMS)
LEG = field(np.vstack([at((1800, 1403, .077), (2010, 1240, .074), (2200, 1080, .081), (2312, 1000, .112), (2417, 988, .170), (2380, 1120, .175), (2300, 1390, .163), (2255, 1540, .158)),
                       [MARK["screw"], MARK["honda_a"], MARK["honda_b"], [.085, .553, -.132], [.072, .482, -.085], [.137, .458, -.253], [.113, .432, -.197], [.113, .234, -.132], [.0935, .186, -.198], [.110, .330, -.130], [.150, .330, -.190], [.118, .230, -.180]]]), (.030, -.345), (.175, .745), knots=(16, 14), smooth=3e-6)
LEG_PX = ((2430, 984), (2330, 989), (2290, 1008), (2200, 1080), (2010, 1240), (1797, 1403), (1880, 1484), (2005, 1577), (2042, 1655), (2062, 1872), (2175, 1957), (2156, 1870), (2173, 1672), (2190, 1645), (2270, 1556), (2300, 1470), (2340, 1330), (2385, 1190), (2415, 1090))
LEG_ON = drawn(LEG, LEG_PX, .002)
OPEN = drawn(LEG, ((1972, 1424), (2013, 1330), (2055, 1294), (2103, 1313), (2192, 1392), (2276, 1474), (2166, 1500), (2060, 1466)), .006)
# Along its upper edge and below the opening the cover stands out in a band, which mirrors light.
band = even(panels.curve(LEG.seen("side", A(((2415, 1030), (2330, 1040), (2230, 1112), (2030, 1278), (1850, 1398)), float)), 60, .008), 80, False)
lip = even(panels.curve(LEG.seen("side", A(((1850, 1420), (1990, 1468), (2166, 1512), (2280, 1478)), float)), 70, .004), 60, False)
LEG = Skin(Creased(LEG.S, [dict(line=band, high=np.interp(np.linspace(0, 1, 80), [0, .2, .9, 1], [.001, .0060, .0040, .001]), wide=(.030, .022), sharp=.004), dict(line=lip, high=.0045, wide=(.016, .016), sharp=.004)]), CAMS)
LOW = field(np.vstack([[MARK["wedge"], MARK["panel_tip"], [.103, .524, .218], [.113, .443, .326], [.113, .234, -.132], [.100, .560, .470], [.108, .500, .400]],
                       at((1400, 1620, .117), (1640, 1560, .121), (1860, 1600, .118), (2010, 1590, .108), (1200, 1290, .100), (1500, 1450, .117), (1750, 1450, .108), (1960, 1720, .114), (1700, 1345, .083), (1000, 1290, .092))]), (.500, -.145), (.215, .600), knots=(16, 12), smooth=2e-6)
LOW_ON = drawn(LOW, ((985, 1285), (1050, 1266), (1180, 1282), (1430, 1366), (1600, 1356), (1650, 1340), (1720, 1376), (1797, 1408), (1878, 1489), (2002, 1581), (2038, 1657), (2058, 1874), (2045, 1880), (1990, 1780), (1950, 1700), (1900, 1625), (1860, 1602), (1760, 1572), (1660, 1545), (1600, 1552), (1500, 1592), (1400, 1620), (1310, 1560), (1200, 1478), (1050, 1330)), .003)

# ================================================================ flanks and tail
FLANK = field(np.vstack([[MARK["panel_tip"], [.101, .700, .352], [.103, .524, .218], [.102, .585, .480], [.128, .745, .572], [.150, .625, .430], [.146, .600, .340], [.124, .660, .240], [.118, .580, .180], [.147, .670, .540], [.112, .620, .600], [.124, .720, .660], [.096, .660, .690],
                          [.108, .725, .751], [.100, .770, .720], [.078, .790, .800], [.045, .808, .860], [.112, .560, .340], [.100, .730, .420], [.080, .690, .745]]]), (.905, .090), (.490, .840), knots=(18, 11), smooth=2e-6)
FLANK_PX = ((1632, 1343), (1590, 1357), (1430, 1360), (1180, 1277), (1050, 1261), (985, 1280), (900, 1240), (840, 1212), (660, 1143), (480, 1062), (424, 1036), (470, 1012), (481, 985), (437, 921), (330, 868), (262, 836), (300, 826), (460, 872), (620, 920), (800, 965), (1000, 1002), (1140, 1020), (1190, 1035), (1240, 1092), (1400, 1182))
FLANK_ON = drawn(FLANK, FLANK_PX, .002)
# The rear lamp wraps round the tail: from the middle line of its glass to its front edge on the flank.
c_ = run((0, .2, .5, .8, .9, 1), side(((240, 822), (256, 866), (288, 922), (322, 972), (336, 996), (352, 1014))))
e_ = run((0, .2, .5, .8, .9, 1), at((262, 838, .022), (330, 872, .066), (437, 926, .101), (478, 985, .110), (468, 1008, .106), (424, 1030, .096)))
m_ = lambda k, b: np.c_[e_[:, 0] * k, lerp(c_, e_, b)[:, 1:]]
TAIL = Skin(loft([c_, m_(.30, .05), m_(.62, .24), m_(.86, .60), e_], [0, .26, .52, .77, 1], knots=(np.r_[0, .15, .3, .45, .6, .75, .87, 1], np.r_[0, .2, .4, .58, .72, .86, 1]), fine=(160, 100), spline="round", middle=True), CAMS)
# The deck between the flanks, under the grab rail.
d0 = side(((236, 806), (300, 812), (460, 838), (560, 858), (700, 885)))
d1 = at((250, 822, .016), (300, 828, .046), (460, 872, .094), (580, 910, .116), (720, 946, .126))
d0, d1 = run((0, .15, .5, .75, 1), d0), run((0, .15, .5, .75, 1), d1)
DECK = Skin(loft([d0, np.c_[d1[:, 0] * .5, lerp(d0, d1, .10)[:, 1:]], np.c_[d1[:, 0] * .85, lerp(d0, d1, .45)[:, 1:]], d1], [0, .48, .82, 1], knots=(np.r_[0, .15, .3, .5, .7, .85, 1], np.r_[0, .25, .5, .7, .85, 1]), spline="round", middle=True), CAMS)

# ================================================================ box under the seat
yb = np.linspace(.5600, .7000, N)
f_ = side(((1622, 1262), (1622, 1245), (1640, 1200), (1690, 1138), (1704, 1100), (1698, 1060), (1698, 1010)))
o_ = np.argsort(f_[:, 1])
zb = np.interp(yb, f_[o_, 1], f_[o_, 2])
xb = np.interp(yb, [.56, .60, .65, .70], [.086, .088, .092, .096])
BOX = Skin(loft([np.c_[0 * yb, yb, zb], np.c_[xb * .42, yb, zb + .008], np.c_[xb * .72, yb, zb + .034], np.c_[xb * .94, yb, zb + .085], np.c_[xb + .004, yb, np.full(N, .260)], np.c_[xb + .006, yb, np.full(N, .400)]], [0, .16, .30, .44, .72, 1], knots=(np.r_[0, .15, .3, .45, .6, .75, .9, 1], np.r_[0, .08, .16, .23, .3, .37, .44, .58, .72, .86, 1]), fine=(140, 160), spline="round", middle=True), CAMS)

if __name__ == "__main__":
    import pickle
    print("areas dm2", {n: round(g.area * 100, 1) for n, g in dict(shield=SHIELD_ON, lid=LID_ON, wing=WING_ON, leg=LEG_ON, open=OPEN, low=LOW_ON, flank=FLANK_ON).items()})
    walls = []
    cut = lambda s, poly, **k: s.cut(poly, walls=walls, **{**dict(gap=.0008, radius=.0010, cell=.010, step=.006, depth=.003), **k})
    H.put("body", "paint", cut(SHIELD, LID_ON, middle=True, step=.005, cell=.009, along=(belt, crest)), cut(SHIELD, WING_ON, step=.005, cell=.009, along=(belt, crest)), cut(FLANK, FLANK_ON, depth=.004), DECK.cut(full(DECK), gap=.0004, radius=.0008, depth=.002, cell=.012, middle=True), mirror=True)
    H.put("body", "mat", TUNNEL.cut(full(TUNNEL), gap=.0004, radius=.0010, depth=.004, cell=.010, middle=True), LEG.cut(panels.big(LEG_ON.difference(OPEN)), gap=.0010, radius=.0012, depth=.004, cell=.009, step=.005, along=(band, lip)),
          LOW.cut(LOW_ON, gap=.0008, radius=.0014, depth=.006, cell=.011), BOX.cut(full(BOX), gap=.0004, radius=.001, depth=.002, cell=.011, middle=True), mirror=True)
    H.put("body", "black", *walls, mirror=True)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for v in asked("side", "cat", "t5"): sketch(H, v, WORK / f"s_{v}.jpg", crop=CROP.get(v))
