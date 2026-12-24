"""The painted body of the Theon S, its long covers over the rear arm, the gloss black middle with the lamps, and the black mouldings: sheets over measured lines, and the panels cut from them.

Lines are given as (share of the way, x, y, z), metres. y and z were read in VinFast's side drawing, x in its drawing from the front (the shield) or in the photographs, above all the one straight from behind."""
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
drawn = lambda *p: side(PIX(*p))
N = 241
T = np.linspace(0, 1, N)


def rail(*rows, n=N):
    r = A(rows, float)
    return PchipInterpolator(r[:, 0], r[:, 1:])(np.linspace(0, 1, n))


def along(*pts, n=N):
    """A line through places (x, y, z), evenly walked."""
    return line(*[A(p, float) for p in pts], n=n)


def on_poly(skin, *pts, n=160, r=0.0, smooth=.006):
    """An outline on a sheet through places in space."""
    q = skin.on(along(*pts, pts[0], n=n), n=n)
    p = sg.Polygon(panels.smooth(q, smooth) if smooth else q).buffer(0)
    return panels.rnd(p, r) if r else p


# ================================================================ shield. Rows run from the rim to the front: over the upper face, round the fold above the turn lamp, and down the side
rim_y = [.290, .340, .398, .452, .500, .550, .605, .650, .690, .7115, .745, .800, .870, .9346]
rim_x = [.200, .207, .2150, .2240, .2320, .2385, .2425, .2440, .2435, .2404, .2330, .2135, .1875, .1555]
rz = side(((3592, 800), (3650, 930), (3740, 1130), (3812, 1290), (3838, 1345), (3780, 1500), (3640, 1800), (3530, 2050), (3420, 2290), (3365, 2385)))
rz = rz[np.argsort(rz[:, 1])]
RIMX, RIMZ = PchipInterpolator(rim_y, rim_x), PchipInterpolator(rz[:, 1], rz[:, 2])
R_ = lambda y: A([float(RIMX(y)), y, float(RIMZ(np.clip(y, rz[0, 1], rz[-1, 1])))])
# Its edge along the strip of light: x from the front drawing, z from the lower of the two curves in the side drawing.
sy = A([.672, .683, .700, .720, .745, .770, .820, .870, .900, .925, .9345])
SX = PchipInterpolator(sy, [.0260, .0450, .0660, .0810, .0900, .0970, .1050, .1130, .1190, .1300, .1500])
SZ = PchipInterpolator(sy, [-.6860, -.6720, -.6540, -.6330, -.6120, -.5920, -.5500, -.5100, -.4800, -.4470, -.4140])
S_ = lambda y: A([float(SX(y)), y, float(SZ(y))])
# The edge of the wheel arch, behind the lip: from the front drawing, below it from VinFast's picture from the front.
ay = A([.200, .250, .296, .348, .404, .495, .562, .6151, .650, .666])
AX = PchipInterpolator(ay, [.140, .150, .157, .163, .167, .1685, .1690, .1690, .1650, .1640])
AZ = PchipInterpolator(ay, [-.335, -.363, -.392, -.428, -.463, -.521, -.563, -.5965, -.6214, -.632])
E_ = lambda y: A([float(AX(y)), y, float(AZ(y))])
rows = []
for yr, ys, b in ((.9346, .9345, 0), (.905, .915, .002), (.865, .872, .004), (.825, .822, .005), (.785, .772, .006), (.752, .728, .006), (.727, .697, .004)):
    a_, c_ = R_(yr), S_(ys)
    mid = [lerp(a_, c_, t) + A([.45, .30, -.85]) * b * np.sin(np.pi * t) for t in (.25, .5, .75)]
    rows.append(along(a_, *mid, c_, n=41))
rows.append(along(R_(.7125), [.2250, .7050, -.5450], [.1800, .6905, -.6140], [.1200, .6870, -.6520], [.0600, .6810, -.6760], S_(.673), n=41))
rows.append(along(R_(.7010), [.2280, .6930, -.5380], [.1790, .6755, -.6180], [.1200, .6720, -.6560], [.0600, .6680, -.6800], [.0250, .6610, -.6890], n=41))
for yr, ye in ((.684, .655), (.650, .622), (.600, .575), (.520, .500), (.430, .415), (.350, .340), (.290, .270)):
    a_, c_ = R_(yr), E_(ye)
    out = nrm(c_ - a_)
    rows.append(along(a_, lerp(a_, c_, .5) + [.0030, 0, -.0015], c_, c_ + out * .06, c_ + out * .11, n=41))
rows = np.stack([even(r, 41, False) for r in rows])
LINES = [np.stack([np.interp(T, np.linspace(0, 1, 41), r[:, k]) for k in range(3)], 1) for r in rows]
sh_ = np.r_[0, np.cumsum([np.linalg.norm(LINES[i + 1][60:181] - LINES[i][60:181], axis=1).mean() for i in range(len(LINES) - 1)])]
sh_ /= sh_[-1]
SHIELD = Skin(loft(LINES, sh_, knots=(np.r_[0, .07, .15, .25, .35, .45, .55, .65, .75, .85, .93, 1], np.unique(np.r_[sh_, lerp(sh_[:-1], sh_[1:], .5)])), fine=(220, 300), spline="akima"), CAMS)
fold_v = SHIELD.F.back(SHIELD.on(LINES[8][::4], n=50))
STRIP_ED = np.stack([S_(y) for y in np.linspace(.9345, .673, N)])
ARCH_ED = np.stack([E_(y) for y in np.linspace(.655, .285, N)])
lip = along([.1640, .6660, -.6320], [.1500, .6700, -.6440], [.1200, .6705, -.6555], [.0600, .6665, -.6795], [.0270, .6640, -.6885], n=60)
front_ed = line(STRIP_ED, lip[::-1], ARCH_ED, n=420)
rim_ed = np.stack([R_(y) for y in np.linspace(.300, .9346, 200)])
SEAM_LOW = along(R_(.300), [.1800, .2860, -.3560], E_(.272), n=40)
def outline(skin, *parts, n=700):
    q = np.vstack([skin.on(p, n=max(40, len(p))) for p in parts])
    return panels.big(sg.Polygon(q).buffer(0))
SHIELD_ON = outline(SHIELD, front_ed, SEAM_LOW[::-1], rim_ed)

# ================================================================ the middle between the strips of light, gloss black
C0 = side(((3510, 712), (3600, 742), (3690, 782), (3780, 836), (3850, 893), (3920, 962), (4000, 1050), (4080, 1148), (4160, 1258), (4230, 1365), (4275, 1440), (4290, 1462)))
yy = np.linspace(0, 1, N)
c0 = walk(C0, [(0, 0), (.25, C0[4]), (.5, C0[6]), (.75, C0[8]), (1, 1)])
Iy = A([.668, .690, .7125, .730, .755, .800, .880, .915, .935, .950, .958])
IX = PchipInterpolator(Iy, [.0120, .0270, .0450, .0570, .0655, .0735, .0830, .0890, .1000, .1170, .1260])
IZ = PchipInterpolator(Iy, [-.6925, -.6780, -.6620, -.6490, -.6290, -.5900, -.5180, -.4780, -.4480, -.4200, -.4000])
c1 = np.stack([A([float(IX(y)), y, float(IZ(y))]) for y in np.linspace(.958, .668, N)])
c2 = np.vstack([along([.1390, .9590, -.3900], [.1520, .9345, -.4080], n=25)[:-1], STRIP_ED[np.linspace(0, N - 1, N - 24).round().astype(int)]])
MID = Skin(loft([c0, lerp(c0, c1, .55) + A([0, .004, -.005]) * np.sin(np.pi * T)[:, None], c1, lerp(c1, c2, .5) + A([0, .002, -.003]), c2 + [0, -.0010, .0015]], [0, .42, .72, .86, 1], knots=(np.r_[0, .08, .16, .25, .35, .45, .55, .65, .75, .84, .92, 1], np.r_[0, .15, .3, .42, .55, .66, .72, .79, .86, .93, 1]), fine=(300, 160), middle=True), CAMS)
# The hollow round the two lamps: like a keyhole upside down.
HOL = [(.0004, .9170), (.0260, .9150), (.0350, .9000), (.0400, .8700), (.0340, .8480), (.0360, .8300), (.0410, .8050), (.0390, .7800), (.0280, .7560), (.0004, .7440)]
mz = lambda y: np.interp(y, c0[::-1, 1], c0[::-1, 2])
q_ = panels.curve(A(HOL), 90, .006)
hol_ = MID.on(np.c_[q_[:, 0], q_[:, 1], mz(q_[:, 1])], n=90)
hol_[[0, -1], 1] = 0
HOLE_ON = MID.over(sg.Polygon(hol_).buffer(0))
MID_IN = -.0300
strip_in = np.stack([A([float(IX(y)), y, float(IZ(y))]) for y in np.linspace(.9500, .6860, N)])
strip_out = np.stack([A([float(SX(y)) - .0025, y, float(SZ(y))]) for y in np.linspace(.9290, .6780, N)])
STRIP_ON = panels.rnd(outline(MID, strip_in + [.0035, 0, 0], strip_out[::-1]), .0012)
MID_ON = full(MID).difference(STRIP_ON.buffer(.0012)).difference(HOLE_ON)

# ================================================================ flank from the seat's nose to the tail, and the tail's own plate
top_ = rail((0, .1700, .6010, .0170), (.09, .1780, .6290, .0850), (.20, .1850, .6730, .1900), (.32, .1870, .7150, .3000), (.46, .1800, .7640, .4400), (.58, .1650, .8000, .5500), (.69, .1480, .8310, .6550), (.77, .1300, .8500, .7300), (.84, .1050, .8590, .7950), (.90, .0780, .8450, .8420), (.95, .0520, .8060, .8850), (1, .0230, .7660, .9270))
f0 = rail((0, .1920, .4950, .0100), (.09, .2050, .4560, .1050), (.17, .2100, .4500, .1800), (.27, .2110, .4780, .2700), (.34, .2060, .4820, .3380), (.39, .2020, .5550, .3750), (.46, .1930, .6050, .4500), (.57, .1780, .6640, .5650), (.65, .1660, .7000, .6450), (.75, .1450, .7370, .7350), (.83, .1260, .7480, .8000), (.90, .0960, .7420, .8620), (.96, .0550, .7350, .9140), (1, .0230, .7340, .9300))
# The crease where the light turns: it runs along over the lower edge and comes down before the footrest.
CREASE = [(.2640, .4760), (.2720, .5070), (.2900, .5450), (.3150, .5760), (.3540, .6030), (.4500, .6470), (.5700, .7000), (.6400, .7330), (.7300, .7670), (.8000, .7850), (.8600, .7750), (.9000, .7600), (.9300, .7520)]
f1 = rail((0, .1880, .5450, .0150), (.09, .2030, .5300, .0980), (.17, .2100, .5330, .1800), (.25, .2140, .5500, .2560), (.34, .2130, .5880, .3380), (.46, .2030, .6470, .4500), (.57, .1910, .7000, .5700), (.65, .1820, .7330, .6400), (.75, .1630, .7670, .7300), (.83, .1420, .7850, .8000), (.90, .1110, .7750, .8600), (.955, .0720, .7600, .9000), (1, .0290, .7520, .9300))
f2 = rail((0, .1840, .5730, .0150), (.09, .2010, .5800, .0950), (.20, .2090, .6050, .2000), (.33, .2070, .6550, .3200), (.46, .1960, .7080, .4500), (.60, .1760, .7680, .5950), (.75, .1500, .8130, .7300), (.83, .1300, .8230, .8000), (.90, .0980, .8080, .8560), (.955, .0600, .7830, .9020), (1, .0270, .7600, .9290))
FLANK = Skin(loft([f0, f1, f2, top_], [0, .27, .62, 1], knots=(np.r_[0, .06, .12, .19, .26, .33, .38, .43, .5, .58, .65, .72, .78, .84, .89, .93, .965, 1], np.r_[0, .12, .22, .32, .45, .6, .75, .88, 1]), fine=(420, 150), spline="round"), CAMS)
cx = lambda z: np.interp(z, f1[:, 2], f1[:, 0])
FLANK = Skin(Creased(FLANK.S, [dict(line=FLANK.on(np.stack([A([cx(z), y, z]) for z, y in panels.curve(A(CREASE), 140, .012)]), n=140), high=np.interp(np.linspace(0, 1, 140), [0, .18, .9, 1], [0, .0050, .0045, .0010]), wide=(.022, .050), sharp=.0030)]), CAMS)
front_e = along([.1700, .6000, .0165], [.1800, .5850, .0130], [.1880, .5620, .0105], [.1910, .5460, .0140], [.1960, .5340, .0230], [.2100, .4585, .1505], n=80)
foot_e = along([.2100, .4585, .1505], [.2120, .4990, .2680], [.2060, .4990, .3360], n=50)
LOW = [(.3360, .4990), (.3440, .5300), (.3640, .5680), (.4000, .6000), (.4500, .6240), (.5000, .6480), (.5600, .6760), (.6400, .7120), (.7300, .7510), (.8000, .7660), (.8600, .7570), (.9000, .7500), (.9280, .7490)]
low_x = lambda z: np.interp(z, f1[:, 2], f1[:, 0]) - .0070
low_e = np.stack([A([low_x(z), y, z]) for z, y in even(A(LOW), 140)])
top_e = FLANK.S.eval(T, np.ones(N))
FLANK_ON = panels.big(sg.Polygon(np.vstack([FLANK.on(front_e, n=80)[:-1], FLANK.on(foot_e, n=50)[:-1], FLANK.on(low_e, n=140), [[FLANK.F.pu[-1], FLANK.F.pv[-1]]], [[0, FLANK.F.pv[-1]]]])).buffer(0))

# The tail's plate with lamp and badge, between the flanks' last 15 cm.
e_ = top_e[top_e[:, 2] > .7900]
d0 = walk(along([0, .8870, .7900], [0, .8860, .8400], [0, .8620, .8560], [0, .8300, .8790], [0, .7950, .9110], [0, .7680, .9320]), [(0, 0), (.25, [0, .8860, .8400]), (.6, [0, .8300, .8790]), (1, 1)])
d1 = walk(line(e_), [(0, 0), (.25, [.092, .855, .820]), (.6, [.058, .818, .874]), (1, 1)])
TAIL = Skin(loft([d0, lerp(d0, d1, .5) + A([0, .008, .003]) * np.sin(np.pi * np.clip(T * 1.1, 0, 1))[:, None], lerp(d0, d1, .85) + A([.002, .004, .002]) * np.sin(np.pi * T)[:, None], d1], [0, .5, .85, 1], knots=(np.r_[0, .12, .24, .36, .5, .64, .78, .9, 1], np.r_[0, .25, .5, .7, .85, 1]), middle=True), CAMS)

# ================================================================ the long cover from the footboard to the rear axle, in two pieces
SP_T = [(-.2650, .1870, .1790), (-.1500, .2370, .2110), (.0450, .3200, .2250), (.1150, .3430, .2270), (.2500, .3950, .2330), (.3400, .4230, .2350), (.4100, .4300, .2340), (.4700, .4250, .2300), (.5500, .3990, .2170), (.6500, .3560, .1980), (.7300, .3240, .1830), (.7560, .3080, .1780), (.7650, .2900, .1760)]
SP_B = [(-.2700, .1810, .1740), (-.1500, .1840, .1770), (.0400, .1880, .1800), (.1000, .2020, .1830), (.2300, .2390, .1930), (.3300, .2580, .2020), (.4100, .2700, .2070), (.4650, .2770, .2070), (.5300, .2740, .2010), (.6200, .2570, .1890), (.7100, .2350, .1780), (.7450, .2310, .1740), (.7640, .2620, .1735)]
t_ = [0, .11, .30, .37, .50, .585, .65, .71, .79, .885, .96, .985, 1]
line_of = lambda R: rail(*[(t, x, y, z) for t, (z, y, x) in zip(t_, R)])
s0, s3 = line_of(SP_T), line_of(SP_B)
out_ = np.interp(T, [0, .1, .5, .9, 1], [.004, .010, .012, .009, .003])[:, None] * A([1.0, 0, 0])
SPEAR = Skin(loft([s0 + [-.012, .0015, 0], s0, lerp(s0, s3, .35) + out_, lerp(s0, s3, .72) + out_ * .8, s3, s3 + [-.014, -.002, 0]], [0, .07, .36, .68, .93, 1], knots=(np.r_[0, .05, .11, .2, .3, .37, .44, .52, .6, .68, .76, .84, .91, .96, 1], np.r_[0, .035, .07, .16, .26, .36, .5, .68, .81, .93, .965, 1]), fine=(420, 140), spline="round"), CAMS)
joint_ = [(.4080, .4400), (.3980, .4300), (.4150, .3750), (.4400, .3240), (.4650, .2780), (.4660, .2650)]
def cross(skin, pts, n=60):
    """A line across a sheet, whose places along and up the side drawing gives."""
    q = even(A(pts), n)
    x = np.interp(q[:, 0], [p[0] for p in SP_T], [p[2] for p in SP_T])
    return skin.on(np.c_[x, q[:, 1], q[:, 0]], n=n)
j_ = cross(SPEAR, joint_)
j_[0, 1], j_[-1, 1] = 0, SPEAR.F.pv[-1]
pu, pv = SPEAR.F.pu[-1], SPEAR.F.pv[-1]
FORE_ON = panels.big(sg.Polygon(np.vstack([j_, [[0, pv], [0, 0]]])).buffer(0).buffer(-.0012))
AFT_ON = panels.big(sg.Polygon(np.vstack([j_, [[pu, pv], [pu, 0]]])).buffer(0).buffer(-.0012))

# ================================================================ black plastic: sill beside the footboard, belly, and the box under the seat
b0 = along([.2050, .3020, -.3400], [.2080, .2920, -.3150], [.2140, .2920, -.2600], [.2220, .3080, -.1000], [.2260, .3220, .0450], [.2270, .3300, .1300], n=N)
b1 = rail((0, .1640, .2800, -.3790), (.10, .1950, .2600, -.3380), (.30, .2130, .2560, -.2500), (.60, .2120, .2720, -.0900), (1, .2100, .2900, .1200))
b2 = rail((0, .1500, .2380, -.3580), (.10, .1760, .2250, -.3260), (.30, .1980, .2210, -.2450), (.60, .1920, .2280, -.0900), (1, .1880, .2400, .1200))
b3 = rail((0, .1440, .2000, -.3330), (.10, .1580, .1900, -.3030), (.30, .1760, .1880, -.2400), (.60, .1680, .1910, -.0900), (1, .1660, .2000, .1200))
b4 = rail((0, .1300, .1830, -.3000), (.10, .1380, .1760, -.2800), (.30, .1500, .1730, -.2300), (.60, .1560, .1740, -.0900), (1, .1560, .1800, .1200))
b5 = b4 * [0, 1, 1] + [0, -.0060, 0]
SILL = Skin(loft([b0, b1, b2, b3, b4, b5], [0, .19, .38, .56, .70, 1], knots=(np.r_[0, .05, .1, .18, .3, .45, .6, .8, 1], np.r_[0, .1, .19, .28, .38, .47, .56, .63, .70, .8, 1]), fine=(240, 160), spline="round"), CAMS)
grooves_ = [[(.0100, .3060), (-.0600, .3000), (-.1450, .2920), (-.1650, .2820), (-.1900, .2520), (-.2150, .2150)], [(-.1650, .2890), (-.2400, .2830), (-.2650, .2720), (-.2850, .2500), (-.3230, .2030)]]
sx = lambda z, y: float(np.interp(y, [.19, .23, .27, .32], [.176, .205, .216, .218]))
STEPS = [dict(line=SILL.on(A([[sx(z, y), y, z] for z, y in even(A(g), 60)]), n=60), high=np.interp(np.linspace(0, 1, 60), [0, .15, .9, 1], [0, .0060, .0060, 0]), wide=(.0030, .040), sharp=.0010) for g in grooves_]
SILL = Skin(Creased(SILL.S, STEPS), CAMS)

post = side(((2708, 1625), (2708, 1720), (2738, 1757), (2741, 1822), (2700, 1905), (2665, 2010), (2642, 2100), (2640, 2160), (2650, 2235), (2672, 2282), (2700, 2292)))
by = np.linspace(.3180, .5960, N)
o_ = np.argsort(post[:, 1])
bz = np.interp(by, post[o_, 1], post[o_, 2])
half = np.interp(by, [.318, .36, .42, .50, .54, .596], [.105, .092, .090, .100, .112, .112])
x3 = np.interp(by, [.318, .36, .42, .46, .52, .596], [.164, .166, .172, .182, .180, .160])
x4 = np.interp(by, [.318, .36, .42, .46, .52, .596], [.186, .206, .208, .206, .196, .172])
BOX = Skin(loft([np.c_[0 * by, by, bz], np.c_[half * .62, by, bz + .0025], np.c_[half, by, bz + .0200], np.c_[x3, by, bz + .0800], np.c_[x4, by, np.full(N, .1300)], np.c_[x4 + .003, by, np.full(N, .3000)]], [0, .16, .29, .46, .64, 1], knots=(np.r_[0, .1, .2, .3, .42, .54, .66, .78, .88, 1], np.r_[0, .08, .16, .23, .29, .37, .46, .55, .64, .8, 1]), fine=(200, 200), spline="round", middle=True), CAMS)
# Three steps swing up its side like lamellae.
arcs = [((905, 806), (878, 850), (861, 900), (866, 940), (884, 958)), ((922, 800), (898, 850), (891, 900), (899, 940), (915, 958)), ((935, 800), (912, 850), (905, 900), (913, 940), (930, 960))]
BOX = Skin(Creased(BOX.S, [dict(line=even(panels.curve(BOX.seen("n006", PIX(*a)), 60, .004), 60, False), high=np.interp(np.linspace(0, 1, 60), [0, .2, .85, 1], [0, .0095, .0095, 0]), wide=w, sharp=.0030) for a, w in zip(arcs, ((.0070, .0300), (.0070, .0190), (.0070, .0300)))]), CAMS)
BOX_ON = full(BOX)

# ================================================================ inside of the shield: post in the middle, a door on each side, a pocket below it
iy = np.linspace(.3000, .9680, N)
post_ = A([(-.2750, .9280), (-.2900, .8000), (-.3020, .7400), (-.3030, .7000), (-.2970, .6200), (-.2800, .5300), (-.2550, .4200), (-.2400, .3500), (-.2300, .3150), (-.2240, .3000)])[::-1]
pz = np.interp(iy, post_[:, 1], post_[:, 0])
pz[iy > .928] = -.2750 - (iy[iy > .928] - .928) * .16
ry = np.clip(iy, .3000, .9346)
ox = PchipInterpolator(rim_y, rim_x)(ry) - .0030 - np.clip(iy - .9346, 0, 1) * .25
oz = RIMZ(np.clip(ry, rz[0, 1], rz[-1, 1])) + .0040 + np.clip(iy - .9346, 0, 1) * .3
hx = np.interp(iy, [.30, .36, .50, .70, .97], [.066, .060, .056, .056, .060])
fold_z = pz - np.interp(iy, [.30, .40, .60, .75, .97], [.018, .030, .042, .050, .052])
fx = hx + .010
at = lambda t: np.c_[lerp(fx, ox - .022, t), iy, lerp(fold_z, oz + .012, t)]
INNER = Skin(loft([np.c_[0 * iy, iy, pz], np.c_[hx * .8, iy, pz - .0015], np.c_[hx, iy, pz - .010], at(0), at(.5) + [0, 0, .003], at(1), np.c_[ox - .006, iy, oz + .0015], np.c_[ox, iy, oz]], [0, .15, .20, .33, .62, .90, .97, 1],
                   knots=(np.r_[0, .05, .12, .22, .34, .46, .58, .70, .82, .92, 1], np.r_[0, .08, .15, .18, .20, .27, .33, .45, .62, .78, .90, .935, .97, 1]), fine=(240, 220), middle=True), CAMS)
def drawn_loop(skin, *px, r=.006, view="d_right"):
    return panels.rnd(skin.loop(panels.curve(skin.seen(view, PIX(*px)), 60, .004, True), 0), r)
DOOR = drawn_loop(INNER, (3452, 900), (3462, 880), (3525, 870), (3550, 885), (3600, 1010), (3700, 1260), (3712, 1330), (3690, 1395), (3660, 1420), (3445, 1536), (3440, 1510), (3490, 1270), (3498, 1180), (3490, 1080), r=.004)
HOLLOW = drawn_loop(INNER, (3420, 1650), (3450, 1620), (3590, 1532), (3640, 1522), (3662, 1550), (3655, 1610), (3420, 2160), (3345, 2300), (3330, 2330), (3240, 2330), (3232, 2310), (3260, 2200), (3400, 1690), r=.010)
hol = HOLLOW.buffer(-.004)
def sink(p):
    q = shapely.points(np.c_[p[:, 0], np.abs(p[:, 1])])
    d = np.where(shapely.contains(hol, q), shapely.distance(hol.boundary, q), 0)
    return -.0140 * smoothstep(d / .026)
INNER = Skin(Pressed(INNER.S, sink), CAMS)
JOINT_CUT = lambda P: P[:, 1] - (.9280 + (-.2750 - P[:, 2]) * (.0400 / .0900))
g_ = np.stack(np.meshgrid(INNER.S.gu, INNER.S.gv, indexing="ij"), -1).reshape(-1, 2)
over = JOINT_CUT(INNER.S.eval(g_[:, 0], g_[:, 1])).reshape(len(INNER.S.gu), len(INNER.S.gv))
stop = A([np.interp(0, over[:, j], INNER.S.gu) if over[-1, j] > 0 else 1.0 for j in range(len(INNER.S.gv))])
INNER_ON = sg.Polygon(np.vstack([[[0, 0]], INNER.F.to(stop, INNER.S.gv), [[0, INNER.F.pv[-1]]]])).buffer(0)

# ================================================================ footboard
hem = line([.2030, -.3300], [.2070, -.3150], [.2130, -.2600], [.2210, -.1000], [.2250, .0450], [.2230, .0600], [.1950, .0750], n=240)
half_floor = panels.big(sg.Polygon(np.vstack([hem, [[0, .0750], [0, -.3300]]])).buffer(0))
floor_y = lambda z: np.interp(z, [-.330, -.300, .045, .080], [.3010, .3010, .3300, .3330])
mirrored = lambda g: panels.big(shapely.unary_union([g.buffer(8e-4), affinity.scale(g, -1, 1, origin=(0, 0)).buffer(8e-4)]).buffer(-8e-4))
floor_at = lambda q, h: np.c_[q[:, 0], floor_y(q[:, 1]) + np.reshape(h, -1), q[:, 1]]
FLOOR = plate(mirrored(half_floor), floor_at, .014, .0040, 3, .02)
raised_ = []          # its raised tread: wide waves that run on from the sill's steps, on both sides
for z0 in (-.235, -.150, -.065):
    q = sg.LineString([(.206, z0 - .040), (.170, z0 - .012), (.120, z0 + .020), (.060, z0 + .030)]).buffer(.0165, 4, cap_style="round").intersection(half_floor.buffer(-.016))
    raised_.append(plate(panels.big(q), lambda q, h: floor_at(q, h) + [0, .0050, 0], .0060, .0022, 2, .02))


def seen_loop(skin, view, *px, left=False, r=0.0, closed=True):
    return skin.loop(panels.curve(skin.seen(view, PIX(*px), left), 40, .004, closed), r)


# ---------------------------------------------------------------- what is cut out: turn lamps
TURN = drawn_loop(SHIELD, (3845, 1475), (3860, 1458), (4000, 1477), (4085, 1489), (4075, 1520), (4040, 1577), (3900, 1561), (3872, 1545), (3852, 1505), r=.002)
SIGNAL = drawn_loop(FLANK, (905, 1062), (800, 1090), (700, 1064), (620, 1052), (540, 1062), (470, 1088), (418, 1088), (470, 1035), (530, 1000), (600, 980), (680, 984), (780, 1008), (880, 1036), r=.0015)

if __name__ == "__main__":
    import pickle
    print("areas dm2", {n: round(g.area * 100, 1) for n, g in dict(shield=SHIELD_ON, flank=FLANK_ON, fore=FORE_ON, aft=AFT_ON, strip=STRIP_ON, turn=TURN, signal=SIGNAL, door=DOOR).items()})
    walls = []
    paint = lambda s, poly, **k: H.put("body" if k.pop("part", 0) == 0 else "arm", "paint", s.cut(poly, walls=walls, **{**dict(gap=.0007, radius=.0010, cell=.010, step=.006, depth=.003), **k}), mirror=True)
    paint(SHIELD, SHIELD_ON.difference(TURN.buffer(-.001)), step=.005, radius=.0012, depth=.0015)
    paint(FLANK, FLANK_ON.difference(SIGNAL.buffer(-.001)))
    paint(TAIL, full(TAIL), middle=True, depth=.0015)
    paint(SPEAR, FORE_ON, radius=.0016, depth=.0040)
    H.put("arm", "paint", SPEAR.cut(AFT_ON, walls=walls, gap=.0004, radius=.0016, depth=.0040, cell=.010, step=.006), mirror=True)
    H.put("body", "panel", MID.cut(MID_ON, gap=.0004, radius=.0010, depth=.002, middle=True, cell=.0085, step=.005), mirror=True)
    # The hollow's wall, and its floor 3 cm down.
    e = even(A(HOLE_ON.exterior.coords), 240)
    e = e[(e[:, 1] > .0004) & (e[:, 0] > 0)]
    e = np.roll(e, -int(np.argmax(np.linalg.norm(np.diff(e, axis=0, append=e[:1]), axis=1))) - 1, axis=0)
    inn = np.c_[np.gradient(e[:, 1]), -np.gradient(e[:, 0])]
    inn /= np.linalg.norm(inn, axis=1)[:, None]
    if not HOLE_ON.contains(sg.Point(e[len(e) // 2] + inn[len(e) // 2] * .004)): inn = -inn
    W = np.stack([MID.spread(e + inn * d, np.full((len(e), 1), h)) for d, h in ((-.0008, .0002), (.0006, -.0006), (.0014, -.0030), (.0030, -.0150), (.0040, MID_IN))], 1)
    v, n, f = face(grid(W), (0, .82, -.52))
    out_ = nrm(A([0, .82, -.52]))
    mid_w = W.mean((0, 1))
    n = n * np.where(((mid_w - v) * n).sum(1) < 0, -1, 1)[:, None]          # it looks into the hollow
    H.put("body", "panel", (v, n, f), mirror=True)
    H.put("body", "panel", MID.cut(HOLE_ON.buffer(.002), gap=0, inset=-MID_IN - .0004, radius=.0004, depth=.0005, middle=True, cell=.012, step=.008), mirror=True)
    H.put("body", "mat", SILL.cut(full(SILL), gap=.0004, radius=.0010, depth=.002, cell=.008, step=.006, middle=True), BOX.cut(BOX_ON, gap=.0004, radius=.0010, depth=.002, cell=.0055, step=.006, middle=True), INNER.cut(INNER_ON.difference(DOOR), gap=.0005, radius=.0008, depth=.0015, middle=True, cell=.008), *raised_, mirror=True)
    H.put("body", "panel", INNER.cut(DOOR, gap=.0010, radius=.0012, depth=.0015, cell=.012), mirror=True)
    H.put("body", "mat", FLOOR)
    H.put("body", "black", *walls, mirror=True)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for v in asked("n006", "n007"): sketch(H, v, WORK / f"s_{v}.jpg", crop=CROP.get(v))
