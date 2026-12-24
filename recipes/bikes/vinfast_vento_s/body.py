"""The painted body of the Vento S, the mouldings under and inside it, and the plastic tail between the flanks: sheets over measured lines, and the panels cut from them.

Lines are given as (z, y, x) or (share of the way, x, y, z), metres. y and z were read in VinFast's side drawing, x in its drawing from the front (the shield) or in photographs from both sides."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from vehicles import panels
from vehicles.shapes import arc, even, face, fill, grid, join, lerp, nrm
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


def by_z(ts, *rows):
    """A line from places (z, y, x) at the shares `ts`."""
    r = A(rows, float)
    return rail(*[(t, x, y, z) for t, (z, y, x) in zip(ts, r)])


def along(*pts, n=N):
    return line(*[A(p, float) for p in pts], n=n)


def curved(p, n, step):
    return even(panels.curve(p, n, step), n, False)


def drawn_loop(skin, *px, r=.004, view="d_right", left=False):
    return panels.rnd(skin.loop(panels.curve(skin.seen(view, PIX(*px), left), 60, .003, True), 0), r)


# ================================================================ shield. Rows across it from the middle to the rim; how round it is seen from above follows from its lamps, which two drawings show
rz = side(((3500, 838), (3497, 870), (3513, 910), (3600, 1075), (3700, 1285), (3760, 1415), (3812, 1520), (3812, 1560), (3780, 1660), (3700, 1860), (3600, 2075), (3490, 2260), (3455, 2310)))
rz = rz[np.argsort(rz[:, 1])]
RZ = PchipInterpolator(rz[:, 1], rz[:, 2])
RIMZ = lambda y: RZ(np.clip(y, rz[0, 1], rz[-1, 1]))
RIMX = PchipInterpolator([.25, .286, .324, .400, .469, .550, .604, .625, .670, .730, .780, .843, .8595], [.194, .202, .208, .2160, .2215, .2250, .2265, .2235, .2180, .2085, .2000, .1880, .1800])
prof = side(((3625, 721), (3680, 722), (3738, 795), (3820, 880), (3900, 965), (3960, 1040), (4040, 1160), (4120, 1300), (4190, 1420), (4262, 1565)))
PZ = PchipInterpolator(prof[::-1, 1] + np.arange(len(prof)) * 1e-6, prof[::-1, 2])
ay = A([.170, .222, .305, .400, .457, .510, .545, .567, .583, .592])
AX = PchipInterpolator(ay, [.1450, .1580, .1660, .1660, .1610, .1510, .1330, .0900, .0360, .0040])
AZ = PchipInterpolator(ay, [-.3900, -.3900, -.4130, -.4640, -.5000, -.5340, -.5560, -.5850, -.6140, -.6270])
drop = PchipInterpolator([0, .12, .25, .338, .46, .579, .70, .80, .881, .95, 1], [0, .035, .100, .165, .255, .355, .475, .600, .734, .880, 1])
ARCH_ED = np.stack([[float(AX(y)), y, float(AZ(y))] for y in np.linspace(.592, .172, N)])
tt = np.linspace(0, 1, 41)
rows, levels = [], [.8595, .843, .815, .780, .740, .700, .665, .635, .607, .585, .560, .520, .469, .400, .330, .270, .210]
for yr in levels:
    xr, zr = float(RIMX(max(yr, .25))), float(RIMZ(yr))
    if yr > .60:
        off = .0550 * smoothstep((yr - .690) / .165) - .0130 * smoothstep((.660 - yr) / .053)
        yc = yr + off
        zc = float(PZ(np.clip(yc, prof[-1, 1], prof[0, 1])))
    else:          # below the nose the rows run on under it, through the edge of the wheel's arch
        off = np.interp(yr, [.27, .469, .520, .560, .585, .607], [0, -.004, -.012, -.022, -.023, -.013])
        yc = yr + off
        ye = yr + off * .6
        for _ in range(6):
            xe, ze = float(AX(np.clip(ye, .17, .592))), float(AZ(np.clip(ye, .17, .592)))
            d = float(drop(np.clip(xe / xr, 0, 1)))
            ye = yc + (yr - yc) * d
        zc = zr + (ze - zr) / max(1 - d, .12)
    d = drop(tt)
    rows.append(np.c_[tt * xr, yc + (yr - yc) * d, zc + (zr - zc) * d])
rows = np.stack(rows)
ts_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rows[:, 20], axis=0), axis=1))]
ts_ /= ts_[-1]
SH_L = [np.stack([PchipInterpolator(ts_, rows[:, j, k])(T) for k in range(3)], 1) for j in (0, 5, 10, 16, 22, 27, 32, 36, 40)]
SHIELD = Skin(loft(SH_L, [0, .125, .25, .4, .55, .675, .80, .90, 1], knots=(np.r_[0, .05, .11, .18, .26, .34, .42, .50, .58, .66, .74, .82, .9, 1], np.r_[0, .1, .2, .32, .45, .57, .68, .78, .87, .94, 1]), fine=(300, 130), spline="round", middle=True), CAMS)
fr = lambda *xy: SHIELD.seen("d_front", CAMS["d_front"].project(np.c_[A(xy, float), np.full(len(xy), -.5)])[0])
# Folds: a raised band in the middle, one over each lamp, and the edge from nose to rim.
f1_ = curved(fr((.0965, .8950), (.0750, .8000), (.0500, .7250), (.0400, .7100), (.0170, .6975)), 70, .006)
f2_ = curved(fr((.2030, .7370), (.1700, .7270), (.1300, .7080), (.0820, .6800), (.0630, .6600), (.0500, .6330)), 70, .006)
SHIELD = Skin(Creased(SHIELD.S, [
    dict(line=f1_, high=np.interp(np.linspace(0, 1, 70), [0, .1, .8, 1], [.0045, .0045, .0045, 0]), wide=(.014, .050), sharp=.0065),
    dict(line=f2_, high=np.interp(np.linspace(0, 1, 70), [0, .15, .8, 1], [0, .0045, .0045, 0]), wide=(.013, .040), sharp=.0060)]), CAMS)
TURN = panels.rnd(SHIELD.loop(panels.curve(fr((.1910, .6740), (.1700, .6715), (.1300, .6610), (.0930, .6480), (.0820, .6370), (.0740, .6200), (.0790, .6140), (.1290, .6060), (.1450, .6090), (.1800, .6270), (.1890, .6370), (.1940, .6660)), 70, .003, True), 0), .003)
SEAM = along([float(RIMX(.3240)), .3240, float(RIMZ(.3240))], [.1900, .3150, -.3740], [float(AX(.3040)), .3040, float(AZ(.3040))], n=40)
top_e = SHIELD.S.eval(np.zeros(60), np.linspace(0, 1, 60))
rim_e = np.stack([[float(RIMX(y)), y, float(RIMZ(y))] for y in np.linspace(.8595, .3240, 200)])
q = np.vstack([SHIELD.on(ARCH_ED[ARCH_ED[:, 1] > .3040], n=160), SHIELD.on(SEAM[::-1], n=40)[1:], SHIELD.on(rim_e[::-1], n=200)[1:], SHIELD.on(top_e[::-1], n=60)[1:]])
q[0, 1] = 0
SHIELD_ON = panels.big(sg.Polygon(np.vstack([q, [[0, 0]], [[q[0, 0], 0]]])).buffer(0))

# ================================================================ sill: from the seam up to the footrest, then along the belly
BOARD = side(((3455, 2310), (3425, 2360), (3385, 2386), (3300, 2391), (3000, 2384), (2800, 2360), (2600, 2312), (2470, 2262), (2300, 2193), (2130, 2130), (1900, 2045), (1760, 1990), (1668, 1953), (1645, 1960)))[:, [2, 1]]
bz, by = BOARD[:, 0], BOARD[:, 1]
SX = PchipInterpolator([-.40, -.335, -.297, -.077, .113, .223, .300, .356, .441, .50], [.200, .2070, .2050, .1990, .1960, .2010, .2070, .2090, .1900, .180])
zs_ = np.interp(T, [0, 1], [-.4400, .4600])
top_y = np.interp(zs_, np.r_[-.44, bz, .4600], np.r_[.420, by, .4350])
s0 = np.c_[SX(np.clip(zs_, -.40, .5)), top_y, zs_]
low_y = np.interp(zs_, [-.44, .15, .25, .32, .46], [.1690, .1690, .2000, .2500, .3300])
low_x = np.interp(zs_, [-.44, -.38, -.30, .10, .20, .32, .46], [.1000, .1380, .1560, .1580, .1600, .1700, .1750])
s3 = np.c_[low_x, low_y, zs_]
s1 = lerp(s0, s3, .34) + np.c_[np.interp(zs_, [-.44, -.36, -.2, .3, .46], [.002, .008, .016, .010, .004]), 0 * T, 0 * T]
s2 = lerp(s0, s3, .74) + np.c_[np.interp(zs_, [-.44, -.36, -.2, .3, .46], [.006, .012, .022, .010, .004]), 0 * T, 0 * T]
s4 = s3 * [.80, 1, 1] + [0, -.0170, 0]
s5 = s3 * [0, 1, 1] + [0, -.0190, 0]
SILL = Skin(loft([s0, s1, s2, s3, s4, s5], [0, .24, .52, .72, .80, 1], knots=(np.r_[0, .05, .1, .15, .2, .28, .4, .52, .62, .7, .78, .86, .93, 1], np.r_[0, .1, .2, .3, .4, .5, .58, .65, .72, .78, .85, 1]), fine=(360, 150), spline="round"), CAMS)
def on_sill(*px, x=None, n=60):
    p = even(side(PIX(*px)), n)
    p[:, 0] = np.interp(p[:, 1], [.168, .20, .30], [.150, .185, .200])
    for _ in range(4):
        u, v, d = SILL.S.foot(p)
        p[:, 0] = SILL.S.eval(u, v)[:, 0]
    return SILL.on(p, n=n)
arch_low = np.stack([[float(AX(y)), y, float(AZ(y))] for y in np.linspace(.304, .180, 40)])
edge_top = SILL.on(np.c_[SX(even(BOARD, 200)[:, 0]), even(BOARD, 200)[:, ::-1]], n=200)
q = np.vstack([SILL.on(SEAM[::-1], n=40), edge_top[1:], on_sill((1640, 1965), (1430, 2125), (1700, 2262), (1960, 2400), (2020, 2470), (2080, 2570), (2110, 2660), (2125, 2700), n=120)[1:]])
bottom = on_sill((2125, 2700), (2400, 2692), (3000, 2690), (3560, 2694), (3625, 2680), n=100)
SILL_ON = panels.big(sg.Polygon(np.vstack([q, bottom[1:], SILL.on(arch_low[::-1], n=40)])).buffer(0))
sv = float(np.median(on_sill((3000, 2690), (2400, 2692))[:, 1]))
u_, w_ = float(SILL.on(arch_low[-1:].repeat(2, 0) + [[0, 0, 0], [0, 0, .001]])[0, 0]), float(on_sill((2120, 2690), (2122, 2692))[0, 0])
BELLY_ON = panels.big(sg.box(u_ + .002, sv - .010, w_ - .002, SILL.F.pv[-1]).difference(SILL_ON.buffer(.0004)).buffer(-.002).buffer(.002))
FRAME = panels.rnd(sg.Polygon(on_sill((1662, 1975), (1700, 1985), (1900, 2060), (2058, 2130), (2012, 2235), (1990, 2242), (1750, 2130), (1572, 2036), (1662, 1975), n=100)).buffer(0), .004)
RIB_ON = panels.big(sg.Polygon(np.vstack([edge_top[60:], on_sill((1640, 1965), (1560, 2032), (1575, 2036), (1662, 1982), (1720, 1996), (1900, 2066), (2130, 2152), (2300, 2222), (2480, 2292), (2700, 2352), n=140)])).buffer(0))          # the moulding that runs up from the footboard over the footrest
SILL_ON = panels.big(SILL_ON.difference(FRAME.buffer(.0004)).difference(RIB_ON.buffer(.0004)))

# ================================================================ flank
f4 = by_z([0, .045, .10, .17, .24, .325, .42, .525, .635, .665, .775, .85, .885, .945, .98, 1], (.0440, .6195, .0880), (.0790, .6490, .1120), (.1210, .6720, .1300), (.1665, .6910, .1430), (.2273, .7060, .1520), (.3030, .7180, .1590), (.3940, .7295, .1600), (.4930, .7212, .1480), (.5920, .7072, .1230), (.6220, .6935, .1170), (.7210, .6738, .1100), (.7890, .6567, .0920), (.8200, .6340, .0780), (.8730, .5790, .0500), (.9110, .5390, .0300), (.9265, .5160, .0200))
f0 = by_z([0, .11, .22, .30, .39, .50, .60, .70, .82, .92, 1], (.1000, .3500, .1720), (.2000, .3780, .1860), (.3000, .3900, .1950), (.3700, .3920, .1960), (.4500, .3860, .1850), (.5700, .4065, .1560), (.6500, .4250, .1290), (.7200, .4460, .0990), (.8050, .4710, .0600), (.8740, .4915, .0350), (.9265, .5090, .0185))
f1 = by_z([0, .10, .21, .30, .39, .50, .60, .70, .82, .92, 1], (.0850, .4500, .1700), (.1800, .4600, .1770), (.2900, .4650, .1950), (.3700, .4620, .2030), (.4500, .4600, .2020), (.5600, .4680, .1850), (.6500, .4780, .1580), (.7300, .4870, .1230), (.8150, .5000, .0780), (.8820, .5090, .0420), (.9270, .5115, .0195))
f2 = by_z([0, .12, .23, .33, .43, .54, .63, .72, .82, .92, 1], (.0600, .5450, .1600), (.1860, .5450, .1800), (.3000, .5400, .2050), (.4000, .5350, .2170), (.5000, .5350, .2200), (.6000, .5400, .2100), (.6700, .5450, .1880), (.7400, .5480, .1500), (.8150, .5450, .1020), (.8850, .5350, .0560), (.9275, .5140, .0205))
f3 = by_z([0, .08, .17, .27, .38, .50, .60, .69, .79, .88, .95, 1], (.0460, .5980, .1240), (.1200, .6240, .1600), (.2000, .6430, .1800), (.3000, .6550, .1950), (.4100, .6600, .2010), (.5300, .6570, .1960), (.6300, .6470, .1800), (.7100, .6340, .1530), (.7800, .6160, .1190), (.8450, .5850, .0800), (.8950, .5480, .0440), (.9270, .5150, .0205))
FLANK = Skin(loft([f0, f1, f2, f3, f4], [0, .24, .52, .80, 1], knots=(np.r_[0, .05, .1, .16, .23, .3, .38, .46, .54, .62, .69, .76, .82, .88, .93, .97, 1], np.r_[0, .1, .2, .3, .42, .54, .66, .76, .84, .92, 1]), fine=(420, 150), spline="round"), CAMS)
# Its creases: one under the seat back to the lamp's lower end, and one from the notch down to the footrest, under which the panel falls back.
c1 = curved(FLANK.seen("b_left", PIX((588, 384), (640, 358), (700, 350), (850, 350), (940, 357), (1000, 370), (1030, 390), (1062, 420), (1086, 443)), True), 130, .010)
c2 = curved(FLANK.seen("b_left", PIX((664, 418), (720, 447), (780, 482), (832, 512)), True), 70, .006)
FLANK = Skin(Creased(FLANK.S, [dict(line=c1, high=np.interp(np.linspace(0, 1, 130), [0, .15, .9, 1], [.0010, .0045, .0040, .0005]), wide=(.045, .035), sharp=.0030),
                               dict(line=c2, high=np.interp(np.linspace(0, 1, 70), [0, .2, .8, 1], [.0020, .0060, .0050, .0010]), wide=(.050, .030), sharp=.0030)]), CAMS)
def on_flank(*px, n=60):
    p = even(side(PIX(*px)), n)
    p[:, 0] = .19
    for _ in range(4):
        u, v, d = FLANK.S.foot(p)
        p[:, 0] = FLANK.S.eval(u, v)[:, 0]
    return FLANK.on(p, n=n)
bq = even(BOARD[(BOARD[:, 0] > .1130) & (BOARD[:, 0] < .3560)], 70)
front_ = on_flank((2466, 1487), (2462, 1520), (2440, 1535), (2330, 1570), (2180, 1620), (2130, 1650), (2112, 1690), (2125, 1735), (2200, 1930), (2296, 2190), n=130)
low_ = np.vstack([FLANK.on(np.c_[SX(bq[:, 0]), bq[:, ::-1]], n=70), on_flank((1640, 1968), (1445, 2118), n=40)[1:], on_flank((1440, 2110), (1380, 2085), (1290, 2072), (1100, 2063), (1000, 2040), (900, 2010), (700, 1960), (480, 1900), (300, 1845), (200, 1815), (166, 1800), n=140)])
pu, pv = FLANK.F.pu[-1], FLANK.F.pv[-1]
front_[0, 1] = pv
FLANK_ON = panels.big(sg.Polygon(np.vstack([front_, low_, [[pu, 0]], [[pu, pv]]])).buffer(0))
TOP_ED = FLANK.S.eval(T, np.ones(N))

# ================================================================ plastic between the flanks: a deck, the lamp behind it, and the foot of the grab handles
e_ = TOP_ED[TOP_ED[:, 2] > .592]
deck_e, lamp_e = e_[e_[:, 2] < .8240], e_[e_[:, 2] >= .8200]
g0 = walk(along([0, .7330, .6630], [0, .7190, .6800], [0, .7000, .7200], [0, .6700, .7800], [0, .6480, .8230]), [(0, 0), (.5, [0, .700, .720]), (1, 1)])
g1 = walk(line(deck_e), [(0, 0), (.5, [.1100, .6738, .7210]), (1, 1)])
DECK = Skin(loft([g0, lerp(g0, g1, .5) + A([0, .0020, .0010]), lerp(g0, g1, .85) + A([.0020, .0050, .0010]) * np.sin(np.pi * np.clip(T, 0, 1))[:, None], g1], [0, .5, .85, 1], knots=(np.r_[0, .15, .3, .45, .6, .75, .9, 1], np.r_[0, .2, .4, .55, .7, .8, .9, 1]), middle=True), CAMS)
h0 = walk(along([0, .6480, .8230], [0, .5960, .8740], [0, .5590, .9100], [0, .5380, .9220], [0, .5080, .9270]), [(0, 0), (.4, [0, .5960, .8740]), (1, 1)])
h1 = walk(line(lamp_e), [(0, 0), (.4, [.0500, .5790, .8730]), (1, 1)])
LAMP = Skin(loft([h0, lerp(h0, h1, .5) + A([0, .0040, .0040]) * np.sin(np.pi * np.clip(T * 1.05, 0, 1))[:, None], lerp(h0, h1, .85) + A([.002, .0050, .0040]) * np.sin(np.pi * np.clip(T * 1.05, 0, 1))[:, None], h1], [0, .5, .85, 1], knots=(np.r_[0, .15, .3, .45, .6, .75, .9, 1], np.r_[0, .2, .4, .55, .7, .8, .9, 1]), middle=True), CAMS)
SIGNAL = panels.rnd(sg.Polygon(DECK.on(np.vstack([line(deck_e[deck_e[:, 2] < .800] + [-.0015, 0, 0], n=60), line(deck_e[(deck_e[:, 2] > .612) & (deck_e[:, 2] < .800)][::-1] + [-.0230, .0060, 0], n=50)]), n=110)).buffer(0), .003)
p0 = rail((0, .1590, .7285, .3900), (.25, .1470, .7205, .4950), (.48, .1220, .7065, .5920), (.62, .0960, .7120, .6250), (.80, .0560, .7270, .6550), (1, 0, .7330, .6640))
p1 = rail((0, .1500, .7440, .3900), (.25, .1500, .7560, .4950), (.48, .1380, .7760, .5920), (.66, .1240, .7950, .6800), (.80, .0920, .8000, .7230), (1, 0, .8010, .7280))
PED = Skin(loft([p0, lerp(p0, p1, .30) + rail((0, -.004, 0, 0), (.48, -.0100, 0, -.004), (.8, -.0060, 0, -.0160), (1, 0, 0, -.0160)), lerp(p0, p1, .70) + rail((0, -.002, 0, 0), (.48, -.0060, 0, -.002), (.8, -.0040, 0, -.0100), (1, 0, 0, -.0110)), p1], [0, .30, .70, 1], knots=(np.r_[0, .12, .25, .37, .48, .57, .66, .74, .82, .91, 1], np.r_[0, .15, .3, .5, .7, .85, 1]), spline="round"), CAMS)

# ================================================================ box under the seat, with six ribs on each side
post = side(((2622, 1505), (2628, 1560), (2628, 1600), (2600, 1645), (2578, 1700), (2570, 1790), (2582, 1950), (2602, 2080), (2640, 2262)))
yb = np.linspace(.3340, .6280, N)          # its upper edge lies inside the seat's base
o_ = np.argsort(post[:, 1])
zb = np.interp(yb, post[o_, 1], post[o_, 2])
x2 = np.interp(yb, [.334, .40, .50, .58, .612, .628], [.1180, .1130, .1080, .1080, .1040, .0800])
x3 = np.interp(yb, [.334, .40, .50, .58, .612, .628], [.1640, .1580, .1520, .1420, .1180, .0820])
x4 = np.interp(yb, [.334, .40, .50, .548, .60, .612, .628], [.1780, .1720, .1700, .1700, .1500, .1220, .0840])
BOX = Skin(loft([np.c_[0 * yb, yb, zb], np.c_[x2 * .60, yb, zb + .0040], np.c_[x2, yb, zb + .0220], np.c_[x3, yb, np.maximum(zb + .062, .055)], np.c_[x4, yb, np.full(N, .1250)], np.c_[x4 + .004, yb, np.full(N, .2200)]], [0, .20, .36, .54, .75, 1], knots=(np.r_[0, .12, .25, .38, .5, .62, .74, .84, .92, 1], np.r_[0, .1, .2, .28, .36, .45, .54, .65, .75, .87, 1]), fine=(220, 200), spline="round", middle=True), CAMS)
RIBS = []
for y0, y1, y2, y3, z1, z2 in zip((1702, 1782, 1860, 1935, 2010, 2088), (1764, 1842, 1918, 1992, 2066, 2140), (1800, 1878, 1952, 2024, 2098, 2170), (1742, 1820, 1896, 1970, 2042, 2120), (2114, 2146, 2176, 2206, 2234, 2262), (2384, 2394, 2404, 2414, 2424, 2434)):
    k_ = (y3 - y0) * .385
    RIBS.append(panels.rnd(sg.Polygon(BOX.seen("d_right", PIX((z1, y0), (z2, y1), (z2 + 6, y2), (z1 + k_, y3)))).buffer(0), .0025))

# ================================================================ inside of the shield: the post in the middle, a door on each side, and the moulding below that runs into the footboard
iy = np.linspace(.3000, .9080, N)
post_ = side(((3268, 905), (3305, 1010), (3350, 1130), (3400, 1270), (3440, 1400), (3455, 1500), (3455, 1600), (3435, 1740), (3405, 1880), (3365, 2030), (3320, 2160), (3290, 2235), (3262, 2310)))
o_ = np.argsort(post_[:, 1])
pz = np.interp(iy, post_[o_, 1], post_[o_, 2])
top_z = -.2560 - (iy - .8470) * (.1240 / .0620)
ox = RIMX(np.clip(iy, .25, .8595)) - .0030 - np.clip(iy - .8595, 0, 1) * 1.6
oz = RIMZ(np.clip(iy, .32, .8595)) + .0040 - np.clip(iy - .8595, 0, 1) * .9
hx = np.interp(iy, [.30, .40, .55, .70, .85, .91], [.0600, .0520, .0480, .0500, .0620, .0660])
fz = pz - np.interp(iy, [.30, .40, .60, .75, .91], [.018, .030, .040, .040, .030])
at_ = lambda t: np.c_[lerp(hx + .012, ox - .020, t), iy, lerp(fz, oz + .014, t)]
INNER = Skin(loft([np.c_[0 * iy, iy, pz], np.c_[hx * .75, iy, pz - .0020], np.c_[hx, iy, pz - .012], at_(0), at_(.5) + [0, 0, .003], at_(1), np.c_[ox - .006, iy, oz + .0015], np.c_[ox, iy, oz]], [0, .15, .20, .33, .62, .90, .97, 1],
                   knots=(np.r_[0, .05, .12, .22, .34, .46, .58, .70, .82, .92, 1], np.r_[0, .08, .15, .18, .20, .27, .33, .45, .62, .78, .90, .935, .97, 1]), fine=(240, 180), middle=True), CAMS)
JOINT_CUT = lambda P: P[:, 1] - (.8460 + (-.2560 - P[:, 2]) * (.0600 / .1230))
g_ = np.stack(np.meshgrid(INNER.S.gu, INNER.S.gv, indexing="ij"), -1).reshape(-1, 2)
over = JOINT_CUT(INNER.S.eval(g_[:, 0], g_[:, 1])).reshape(len(INNER.S.gu), len(INNER.S.gv))
stop = A([np.interp(0, over[:, j], INNER.S.gu) if over[-1, j] > 0 else 1.0 for j in range(len(INNER.S.gv))])
INNER_ON = sg.Polygon(np.vstack([[[0, 0]], INNER.F.to(stop, INNER.S.gv), [[0, INNER.F.pv[-1]]]])).buffer(0)
DOOR = drawn_loop(INNER, (3402, 1050), (3405, 1035), (3440, 1000), (3452, 998), (3475, 1020), (3560, 1230), (3630, 1420), (3628, 1455), (3600, 1535), (3525, 1588), (3512, 1585), (3500, 1540), (3492, 1420), r=.004)
split = INNER.seen("d_right", PIX((3808, 1532), (3770, 1545), (3700, 1625), (3560, 1880), (3440, 2100), (3380, 2180), (3330, 2222), (3292, 2235)))
split = panels.curve(split, 80, .004)
LOWER = sg.Polygon(np.vstack([[[split[0, 0] , INNER.F.pv[-1] + .01]], split, [[split[-1, 0] - .001, -.01]], [[-.01, -.01]], [[-.01, INNER.F.pv[-1] + .01]]])).buffer(0)
LOWER_ON = panels.big(INNER_ON.intersection(LOWER))
UPPER_ON = panels.big(INNER_ON.difference(LOWER.buffer(.0004)).difference(DOOR.buffer(.0004)))

# ================================================================ footboard
hz = np.linspace(-.3250, .1150, 160)
hem = np.c_[SX(hz) - .0040, hz]
half_floor = panels.big(sg.Polygon(np.vstack([hem, [[0, .1150], [0, -.3250]]])).buffer(0))
fy = lambda z: np.interp(z, [-.325, -.27, -.18, -.08, .02, .06, .115], [.3120, .3150, .3170, .3230, .3350, .3440, .3620])
rim_y = lambda z: np.interp(z, BOARD[:, 0], BOARD[:, 1])
mirrored = lambda g: panels.big(shapely.unary_union([g.buffer(8e-4), affinity.scale(g, -1, 1, origin=(0, 0)).buffer(8e-4)]).buffer(-8e-4))
def floor_at(q, h):
    """The board lies between the sills; towards its rims it comes down to their edge."""
    d = np.clip((SX(np.clip(q[:, 1], -.4, .5)) - .0040 - np.abs(q[:, 0])) / .034, 0, 1)
    y = lerp(np.minimum(rim_y(q[:, 1]) + .001, fy(q[:, 1])), fy(q[:, 1]), np.sin(d * np.pi / 2))
    return np.c_[q[:, 0], y + np.reshape(h, -1), q[:, 1]]
FLOOR = plate(mirrored(half_floor), floor_at, .010, .0020, 2, .012)
pads = []
for z0, x1 in ((-.235, .165), (-.170, .172), (-.105, .172), (-.040, .165)):
    q_ = sg.LineString([(.020, z0 + .024), (.090, z0 + .014), (x1, z0 - .010)]).buffer(.0130, 4, cap_style="round")
    pads.append(plate(panels.big(q_), lambda q, h: floor_at(q, h) + [0, .0012, 0], .0030, .0010, 1, .02))

if __name__ == "__main__":
    import pickle
    print("areas dm2", {n: round(g.area * 100, 1) for n, g in dict(shield=SHIELD_ON, sill=SILL_ON, belly=BELLY_ON, frame=FRAME, rib=RIB_ON, flank=FLANK_ON, turn=TURN, signal=SIGNAL, door=DOOR, lower=LOWER_ON).items()})
    walls = []
    paint = lambda s, poly, fin="paint", **k: H.put("body", fin, s.cut(poly, walls=walls, **{**dict(gap=.0007, radius=.0010, cell=.010, step=.006, depth=.003), **k}), mirror=True)
    paint(SHIELD, SHIELD_ON.difference(TURN.buffer(-.001)), middle=True, step=.005, radius=.0012, depth=.0015, cell=.0080, along=(f1_, f2_))
    paint(SILL, SILL_ON, "sill")
    paint(FLANK, FLANK_ON, depth=.0020, cell=.0095, along=(c1, c2))
    H.put("body", "black", SILL.cut(BELLY_ON, gap=.0004, radius=.0010, depth=.003, cell=.02, step=.009), *walls, mirror=True)
    H.put("body", "plastic", PED.cut(full(PED), gap=0, radius=.0004, depth=.001, cell=.010, step=.006, middle=True), DECK.cut(full(DECK).difference(SIGNAL.buffer(-.0008)), gap=.0004, radius=.0008, depth=.0015, cell=.010, step=.006, middle=True), mirror=True)
    H.put("body", "mat", BOX.cut(full(BOX), gap=.0004, radius=.0010, depth=.002, cell=.0110, step=.006, middle=True), *[BOX.raised(q, .0065, .0020, .0022, .010, 2) for q in RIBS], INNER.cut(LOWER_ON, gap=.0004, radius=.0008, depth=.0015, middle=True, cell=.009), SILL.cut(RIB_ON, gap=.0004, radius=.0010, depth=.002, cell=.010, step=.006), *pads, mirror=True)
    H.put("body", "sill", INNER.cut(UPPER_ON, gap=.0004, radius=.0008, depth=.0015, middle=True, cell=.010), INNER.cut(DOOR, gap=.0008, radius=.0010, depth=.0015, cell=.012), mirror=True)
    H.put("body", "mat", FLOOR)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for v in asked("t03", "t05"): sketch(H, v, WORK / f"s_{v}.jpg", crop=CROP.get(v))
