"""Everything else that hangs on the frame: seat, grab rail, rear lamp, engine, exhaust, chain case, pedals, swing arm with the rear wheel, springs, flap, stands and decals."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from body import BOX, DECK, FLANK, FLANK_ON, LEG, LOW, SHIELD, SHIELD_ON, TAIL, TUNNEL, at, full
from head import hub, rim_section
from vehicles import panels
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval
from vehicles.twowheel import Skin, ball, bar, bolt, grooves, guard, laced, lathe, limb, melt, plate, reflector, ribbed, skinned, spring, tube, turned, tyre

H = Heap()
CELL = float(os.environ.get("CELL", 0.0042))
Q = lambda *px, x=0.0: side(A(px, float), x)
zy = lambda *px, x=0.0: Q(*px, x=x)[:, [2, 1]]
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
lay = lambda x: (lambda q, h: np.c_[(x(q) if callable(x) else x) + np.reshape(h, -1), q[:, 1], q[:, 0]])          # outlines drawn as (z, y), their face at x, on the right
left = lambda m: (m[0] * [-1, 1, 1], m[1] * [-1, 1, 1], m[2][:, ::-1])
poly = lambda *p, r=.002: panels.rnd(sg.Polygon(np.vstack(p) if len(p) > 1 else p[0]).buffer(0), r)
RR = .2880
HUB = A([0, RR, .6120])
RIM_R = json.loads((MEASURED / "marks.json").read_text())["rim"]

# ---------------------------------------------------------------- seat: sections along the bike
TOP = Q((1713, 1066), (1711, 1035), (1700, 1000), (1682, 962), (1650, 925), (1600, 902), (1540, 895), (1450, 896), (1350, 892), (1250, 880), (1150, 860), (1050, 838), (1000, 830), (900, 820), (800, 813), (700, 806), (600, 797), (520, 786), (470, 790))
LOWER = Q((1714, 1072), (1660, 1080), (1500, 1081), (1350, 1070), (1250, 1052), (1150, 1022), (1000, 984), (900, 958), (785, 930), (640, 885), (520, 850), (470, 838), x=.08)
Z0 = TOP[0, 2] - .0005
root = lambda z: np.sqrt(np.clip(np.asarray(z) - Z0, 0, None))
END_ = TOP[-1, 2]
zs = Z0 + np.r_[np.linspace(0, .33, 28)[:-1] ** 2, np.linspace(.1089, END_ - .04 - Z0, 44)[:-1], np.linspace(END_ - .04 - Z0, END_ - Z0, 12)]
at_ = lambda P: PchipInterpolator(np.maximum.accumulate(root(P[:, 2]) + np.arange(len(P)) * 1e-7), P[:, 1])(np.clip(root(zs), 0, root(P[-1, 2])))
hi, lo = at_(TOP), at_(LOWER)
hi[0] = lo[0] = (hi[0] + lo[0]) / 2
wide_ = A([(Z0, 0), (Z0 + .004, .034), (Z0 + .012, .053), (Z0 + .030, .074), (.110, .092), (.160, .104), (.230, .113), (.320, .122), (.420, .128), (.520, .127), (.600, .118), (.660, .104), (.700, .088), (.730, .070), (END_, .040)])
w_ = PchipInterpolator(root(wide_[:, 0]), wide_[:, 1])(root(zs))
w_[0] = .0004
a = np.linspace(-np.pi / 2, np.pi / 2, 36)
rows = []
for z, h, l, w in zip(zs, hi, lo, w_):
    c, s = np.cos(a), np.sin(a)
    m = l + (h - l) * .45
    p = np.interp(z, [.05, .20, .40, .60, .75], [2.5, 2.7, 2.7, 2.5, 2.3])
    y = np.where(s > 0, m + (h - m) * np.abs(s) ** (2 / p), m - (m - l) * np.abs(s) ** (2 / 6.0))
    x = w * np.where(s > 0, np.abs(c) ** (2 / p), (1 - .04 * np.abs(s)) * np.abs(c) ** (2 / 7.0))
    rows.append(np.c_[x, y, np.full(len(a), z)])
SEAT = np.stack(rows)
H.put("body", "seat", face(grid(SEAT), (3, 1.2, .3)), mirror=True)
# One seam runs over the nose, where the cover is sewn.
k_ = int(np.argmin(np.abs(zs - .105)))
P = SEAT[k_] + [.0006, .0008, 0]
P = P[P[:, 1] > lo[k_] + .010]
H.put("body", "groove", face(grid(np.stack([P + [0, 0, s] for s in (-.0010, .0010)], 1)), (3, 1, 0)), mirror=True)
ok = (zs > .115) & (zs < .70)
H.put("body", "black", plate(sg.Polygon(np.vstack([np.c_[w_ * .90, zs][ok], np.c_[-w_ * .90, zs][ok][::-1]])).buffer(-.004), lambda q, h: np.c_[q[:, 0], np.interp(q[:, 1], zs, lo) + np.reshape(h, -1) + .006, q[:, 1]], .020, .001, 1, .03))

# ---------------------------------------------------------------- grab rail: from a foot beside the seat back and round behind it
half = at((783, 938, .134), (700, 893, .137), (620, 858, .138), (520, 812, .134), (440, 772, .118), (385, 745, .092), (345, 733, .046), (333, 731, 0))
half = even(half, 26, False)
P = np.vstack([half, (half * [-1, 1, 1])[-2::-1]])
k = np.minimum(np.arange(len(P)), np.arange(len(P))[::-1]) / 25
hv = np.interp(k, [0, .05, .25, .6, 1], [.0060, .0105, .0125, .0110, .0075])
hw = np.interp(k, [0, .05, .25, .6, 1], [.0040, .0080, .0105, .0125, .0145])
H.put("body", "mat", bar(P, np.stack([oval(a_, b_, 16, 2.8) for a_, b_ in zip(hw, hv)]), up=(0, 1, 0)))
for px in ((540, 893), (640, 918)): H.put("body", "black", plate(sg.box(-.0200, -.0100, .0200, .0100).buffer(.002), lambda q, h: np.c_[.1330 + np.reshape(h, -1), Q(px, x=.12)[0, 1] + q[:, 1] - q[:, 0] * -.22, Q(px, x=.12)[0, 2] + q[:, 0]], .0300, .002, 1), mirror=True)

# ---------------------------------------------------------------- rear lamp: red glass round the whole tail, a clear signal in each side
glass = TAIL.over(full(TAIL)).buffer(-.0006)          # shrunk after the halves are joined, else they do not meet and only one is built
assert glass.bounds[1] < -.1 and glass.bounds[3] > .1
H.put("body", "cover", TAIL.slab(glass, .0010, .0112, 0, .02, 1))
H.put("body", "lens", TAIL.slab(glass, .0022, -.0012, .0010, .010, 2))
SIG_PX = ((290, 902), (330, 893), (405, 926), (447, 975), (440, 992), (385, 985), (340, 962), (308, 925))
sig = panels.rnd(TAIL.loop(TAIL.seen("side", A(SIG_PX, float)), 0), .004)
under = lambda d: (lambda q, z: TAIL.spread(q, np.reshape(z, (-1, 1)) - d))
H.put("body", "turn-rr", reflector(sig.buffer(-.0014), under(.0010), .0062, (.0150, .0120), bowl=.8, h=.004), mirror=True)
H.put("body", "chrome", plate(sig.buffer(.0016).difference(sig.buffer(-.0010)), lambda q, h: TAIL.at(q, np.reshape(h, (-1, 1)) - .0008), .0050, .0006, 1, .01), mirror=True)
both = shapely.unary_union([sig.buffer(.0016), affinity.scale(sig.buffer(.0016), 1, -1, origin=(0, 0))])
u_ = lambda k: k * TAIL.F.pu[-1]
rest_ = glass.buffer(-.0008).difference(both)
brake = panels.big(rest_.intersection(sg.box(u_(.26), -.050, u_(.86), .050)))
H.put("body", "brake", reflector(brake, under(.0010), .0070, (.0120, .0120), (0, 1), bowl=.8, h=.005))
for g_ in getattr(rest_.difference(brake.buffer(.0004)), "geoms", [rest_.difference(brake.buffer(.0004))]):
    if g_.area > 2e-5: H.put("body", "tail", reflector(g_, under(.0010), .0070, (.0120, .0110), bowl=.8, h=.005))
H.put("body", "black", TAIL.cut(full(TAIL), gap=0, inset=.0150, radius=.0005, depth=.001, cell=.02, step=.01, middle=True), mirror=True)

# ---------------------------------------------------------------- flap and plate
c_ = Q((452, 1050), (400, 1100), (330, 1190), (250, 1310), (160, 1408), (60, 1506))
flap = limb(c_, [(.0560, .0300), (.0580, .0260), (.0600, .0170), (.0560, .0100), (.0440, .0065), (.0200, .0035)], 3.6, up=(0, 0, 1))
root_ = limb(Q((640, 1105), (540, 1105), (452, 1060)), [(.0660, .0180), (.0660, .0230), (.0600, .0250)], 3.4)
H.put("body", "mat", skinned(melt([root_, flap], .008), [0, .40, .56], [.085, .78, 1.05], CELL))
tl, bl = MARK["plate_top"], MARK["plate_low"]
MIDP = A([0, *(tl[1:] + bl[1:]) / 2]) + A([0, .0030, .0165])          # clear of the flap's upper edge
upw = nrm(A([0, *(tl - bl)[1:]]))
back = nrm(np.cross([1, 0, 0], upw))
back = back if back[2] > 0 else -back
flat_ = lambda c: (lambda q, h: A(c) + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * upw + np.reshape(h, (-1, 1)) * back)
H.put("body", "black", plate(sg.box(-.092, -.067, .092, .067).buffer(.004), lambda q, h: flat_(MIDP)(q, np.reshape(h, -1) - .004), .004, .001, 1), plate(sg.box(-.045, -.040, .045, .040).buffer(.004), lambda q, h: flat_(MIDP)(q, np.reshape(h, -1) - .0075), .0300, .003, 1))
R_AT = A([0, .6900, .8420])
H.put("body", "reflector", plate(sg.box(-.0300, -.0080, .0300, .0080).buffer(.002), lambda q, h: R_AT + np.c_[q[:, 0], q[:, 1], np.reshape(h, -1) - .35 * q[:, 1]], .0120, .0020, 2))

# ---------------------------------------------------------------- engine: crankcase lying under the frame, cylinder and head ahead of it
cover = poly(zy((1512, 1800), (1532, 1705), (1560, 1640), (1612, 1602), (1700, 1592), (1790, 1590), (1856, 1612), (1903, 1662), (1920, 1750), (1893, 1832), (1842, 1882), (1750, 1892), (1700, 1882), (1620, 1872), (1562, 1852), (1520, 1832), x=.14), r=.006)
c0 = zy((1800, 1712), x=.15)[0]
case_l = poly(np.c_[lerp(A(cover.exterior.coords)[:, 0], c0[0], 0), A(cover.exterior.coords)[:, 1]][:-1], r=.006)
H.put("body", "engine", plate(cover, lay(lambda q: .1300 + .0060 * np.clip(1 - np.hypot(q[:, 0] - c0[0], q[:, 1] - c0[1]) / .09, 0, 1)), .0500, .0085, 4, .016))
H.put("body", "engine", lathe([.1240, c0[1], c0[0]], [.17, c0[1], c0[0]], [(0, .0600), (.0130, .0600), (.0200, .0560), (.0225, .0480), (.0225, .0370), (.0205, .0350), (.0205, .0335), (.0250, .0315), (.0265, .0250), (.0265, .0001)], 56))
for i in range(8):
    t = 2 * np.pi * i / 8 + .2
    d_ = A([np.cos(t), np.sin(t)])
    H.put("body", "engine", plate(sg.Polygon([c0 + d_ * .0365 + A([-d_[1], d_[0]]) * .0045, c0 + d_ * .0365 - A([-d_[1], d_[0]]) * .0045, c0 + d_ * .0530]), lay(.1490), .0040, .0012, 1, .01))
body_ = melt([limb([[0, .305, .125], [0, .318, .010]], [(.1050, .0700), (.1050, .0720)], 5.0), limb([[0, .345, .100], [0, .392, .080]], [(.0700, .0300), (.0600, .0260)], 4.0, up=(0, 0, 1)), limb([[0, .225, .110], [0, .222, .000]], [(.0780, .0200), (.0780, .0200)], 4.0)], .006)
H.put("body", "engine", skinned(body_, [0, .19, -.10], [.125, .43, .215], CELL * 1.3))
# Cylinder with its fins, head and its round covers.
CY = lambda z: .322 + (0 - z) * .10
for z in np.linspace(-.066, -.122, 9): H.put("body", "engine", plate(sg.box(-.0560, -.0500, .0560, .0520).buffer(.006), lambda q, h: np.c_[q[:, 0], CY(z) + q[:, 1], z - np.reshape(h, -1)], .0026, .0006, 1, .05))
H.put("body", "engine", tube([[0, CY(-.055), -.055], [0, CY(-.13), -.13]], .0430, 20))
head_ = melt([limb([[0, CY(-.130), -.130], [0, CY(-.192), -.192]], [(.0560, .0480), (.0500, .0440)], 3.6), limb([[0, CY(-.165) + .035, -.165], [0, CY(-.165) + .068, -.172]], [(.0300, .0240), (.0290, .0220)], 2.4, up=(0, 0, 1)), limb([[0, CY(-.165) - .030, -.160], [0, CY(-.165) - .062, -.168]], [(.0280, .0230), (.0270, .0210)], 2.4, up=(0, 0, 1))], .004)
H.put("body", "head", skinned(head_, [0, .22, -.215], [.075, .47, -.115], CELL * 1.1))
for x_ in (.0540, -.0540): H.put("body", "head", lathe([x_, CY(-.16), -.160], [x_ * 1.2, CY(-.16), -.160], [(0, .0340), (.0080, .0340), (.0110, .0300), (.0115, .0001)], 32))
# Bolts of the right cover.
for px in ((1569, 1632), (1677, 1590), (1793, 1605), (1905, 1657), (1928, 1778), (1855, 1878), (1750, 1890), (1631, 1876), (1519, 1853), (1517, 1740)):
    p = zy(px, x=.133)[0]
    H.put("body", "metal", lathe([.1200, p[1], p[0]], [.14, p[1], p[0]], [(0, .0075), (.0130, .0075), (.0135, .0058), (.0170, .0056), (.0175, .0001)], 12))
p = zy((1660, 1732), x=.138)[0]
H.put("body", "metal", lathe([.1300, p[1], p[0]], [.15, p[1], p[0]], [(0, .0120), (.0070, .0118), (.0080, .0080), (.0110, .0078), (.0115, .0001)], 16))
p = zy((1610, 1605), x=.110)[0]
H.put("body", "black", lathe([.1000, p[1] + .004, p[0]], [.1000, p[1] + .1, p[0]], [(-.004, .0150), (.0060, .0150), (.0065, .0125), (.0150, .0125), (.0155, .0001)], 16))
# The left cover: a round one for the generator, and the sprocket's behind it. Through the camera from the left.
two = lambda x, *px: (lambda c, d: c.place + d * ((x - c.place[0]) / d[:, 0])[:, None])(CAMS["t2"], CAMS["t2"].sight(A(px, float)))[:, [2, 1]]
c1 = two(-.135, (419.6, 391))[0]
gen = poly(two(-.118, (391, 372), (395, 354), (412, 347), (428, 355), (446, 372), (451, 391), (449, 410), (438, 423), (419, 428), (400, 422), (389, 408), (386, 390)), r=.008)
H.put("body", "engine", left(plate(gen, lay(.1160), .0450, .0060, 3, .02)), lathe([-.1120, c1[1], c1[0]], [-.17, c1[1], c1[0]], [(0, .0560), (.0170, .0560), (.0235, .0520), (.0250, .0440), (.0250, .0250), (.0265, .0235), (.0265, .0001)], 48))
spk = poly(two(-.110, (446, 366), (470, 358), (499, 354), (498, 374), (488, 392), (482, 411), (462, 412), (450, 396)), r=.006)
H.put("body", "engine", left(plate(spk, lay(.1120), .0400, .0060, 3, .03)))
for px in ((412, 349), (400, 367), (428, 361), (391, 393), (393, 415), (450, 416)):
    p = two(-.118, px)[0]
    H.put("body", "metal", lathe([-.1080, p[1], p[0]], [-.13, p[1], p[0]], [(0, .0070), (.0110, .0070), (.0115, .0052), (.0145, .0050), (.0150, .0001)], 12))
# Carburettor and hoses, seen through the openings of the leg covers.
H.put("body", "alloy", skinned(melt([limb([[0, .430, -.120], [0, .470, -.080]], [(.0280, .0240), (.0260, .0240)], 2.4), limb([[0, .470, -.120], [0, .505, -.130]], [(.0220, .0220), (.0200, .0200)], 2.4, up=(0, 0, 1)), limb([[0, .432, -.160], [0, .408, -.180]], [(.0200, .0180), (.0200, .0180)], 2.4)], .003), [0, .38, -.21], [.045, .53, -.04], CELL * 1.2))
H.put("body", "black", tube(line([.030, .480, -.110], [.052, .500, -.150], [.050, .470, -.210], [.040, .420, -.230], n=20), .0045, 7), tube(line([-.030, .490, -.100], [-.050, .520, -.140], [-.040, .560, -.180], n=16), .0045, 7), tube(line([.034, .440, -.080], [.050, .420, -.060], [.050, .400, -.030], n=14), .0060, 8))

# ---------------------------------------------------------------- exhaust: from the head down, back under the engine and up into the silencer
pipe = line([.004, .262, -.176], [.006, .236, -.184], [.018, .206, -.176], *at((2085, 1920, .042), (2030, 1928, .056), (1850, 1928, .066), (1600, 1928, .078), (1500, 1926, .092), (1440, 1912, .112)), n=40)
H.put("body", "pipe", tube(pipe, np.interp(np.linspace(0, 1, 40), [0, .9, 1], [.0112, .0112, .0135]), 14))
MP = np.vstack([at((1440, 1912, .112), (1400, 1893, .124), (1340, 1868, .140)), [[.1660, .2620, .3000]], at((900, 1730, .186), (600, 1626, .200), (438, 1568, .205))])
MS = [(.0135, .0135), (.0230, .0230), (.0340, .0360), (.0420, .0440), (.0460, .0480), (.0460, .0490), (.0440, .0470)]
MSEC = np.stack([oval(a_, b_, 28, 2.5) for a_, b_ in MS])
H.put("body", "pipe", bar(MP, MSEC, up=(0, 1, 0)))
tail_ = nrm(MP[-1] - MP[-2])
H.put("body", "pipe", lathe(MP[-1] - tail_ * .002, MP[-1] + tail_, [(0, .0440), (.0060, .0420), (.0120, .0300), (.0125, .0170), (.0150, .0160), (.0150, .0120), (-.0100, .0120), (-.0100, .0001)], 32))
SM = [i for i in range(2, 7)]
H.put("body", "chrome", guard(MP[SM], MSEC[SM], ((np.pi - .12, np.pi + .10), (np.pi - 1.55, np.pi + .95)), out=.0065, thick=.0016, edge=.0050, n=26, share=(.0, .985), steps=40))
for px, x_ in (((584, 1597), .246), ((953, 1723), .238)):
    p = Q(px, x=x_)[0]
    H.put("body", "chrome", lathe(p - [.012, 0, 0], p + [1, 0, 0], [(0, .0165), (.0100, .0165), (.0115, .0140), (.0100, .0120), (.0100, .0085), (.0135, .0075), (.0140, .0001)], 24))
H.put("body", "frame", plate(poly(zy((820, 1580), (900, 1575), (930, 1640), (900, 1690), (840, 1650), x=.13), r=.004), lay(.1500), .0060, .001, 1))

# ---------------------------------------------------------------- pedals: kick starter, brake, gears, and the rubber rests
p0, p1, p2 = Q((1553, 1820), x=.136)[0], Q((1478, 1806), x=.150)[0], Q((1440, 1760), x=.165)[0]
arm_ = line(p0, p1, p2, Q((1408, 1690), x=.185)[0], Q((1378, 1604), x=.206)[0], n=26)
H.put("body", "frame", bar(arm_, np.stack([oval(a_, b_, 12, 2.6) for a_, b_ in zip(np.linspace(.0075, .0065, 26), np.linspace(.0110, .0085, 26))]), up=(1, 0, 0)), lathe(p0 - [.014, 0, 0], p0 + [1, 0, 0], [(0, .0165), (.0240, .0165), (.0250, .0150), (.0250, .0110)], 20))
H.put("body", "metal", lathe(p0 + [.0090, 0, 0], p0 + [1, 0, 0], [(0, .0105), (.0050, .0100), (.0052, .0001)], 18))
k0, k1 = Q((1372, 1594), x=.212)[0], Q((1500, 1555), x=.196)[0]
H.put("body", "alloy", ribbed(k0, k1, .0078, .0070, 12, .0016), lathe(k0 + [0, -.016, 0], k0 + [0, 1, 0], [(0, .0105), (.0230, .0105), (.0250, .0080)], 14))
# The rests of the rider on one bent bar under the engine.
rest_r, rest_l = MARK["peg_r"], MARK["peg_l"]
xr = A([.2050, rest_r[1] - .002, rest_r[2] + .004])
bar_ = line([0, .1870, .085], [.120, .1850, .082], [.150, .1900, .078], [.172, .2200, .070], [.186, .2620, .066], xr + [-.004, -.012, 0], n=30)
for s_ in (1, -1):
    k = A([s_, 1, 1])
    H.put("body", "frame", tube(bar_ * k, .0100, 10), lathe((xr + [-.014, 0, 0]) * k, (xr + [1, 0, 0]) * k, [(0, .0120), (.0120, .0120), (.0130, .0100)], 14))
    H.put("body", "rubber", ribbed((xr + [-.002, 0, 0]) * k, A([.2850, xr[1] + .004, xr[2] + .002]) * k, .0175, .0140, 9, .0020))
bp = line(*at((1400, 1915, .108), (1450, 1950, .122), (1510, 1972, .128), (1650, 1974, .130), (1790, 1982, .134), (1850, 1950, .150), (1905, 1880, .180), (1948, 1822, .196)), n=40)
H.put("body", "chrome", bar(bp, oval(.0085, .0100, 12, 2.4), up=(1, 0, 0)))
pad = Q((1945, 1806), x=.204)[0]
H.put("body", "chrome", plate(sg.box(-.0260, -.0190, .0260, .0190).buffer(.006), lambda q, h: pad + np.c_[q[:, 0], np.reshape(h, -1) + .10 * q[:, 1], q[:, 1]], .0100, .0040, 3, .02))
for k in np.linspace(-.024, .024, 9): H.put("body", "metal", tube([pad + [k, .0004, -.018], pad + [k, .0004, .018]], .0012, 5))
# Gears: a rocker with a pad at each end, on the left.
g0, g1, g2 = (A([x_, *two(x_, px)[0][::-1]]) for x_, px in ((-.176, (386, 404)), (-.150, (442, 414)), (-.176, (473, 383))))
H.put("body", "chrome", bar(line(g0 + [0, -.006, .004], lerp(g0, g1, .5) + [.006, -.010, 0], g1, lerp(g1, g2, .5) + [0, -.004, .004], g2 + [0, -.008, -.004], n=30), oval(.0055, .0085, 10, 2.6), up=(1, 0, 0)), lathe(g1 + [.030, 0, 0], g1 - [1, 0, 0], [(0, .0110), (.0360, .0110), (.0370, .0090)], 16))
for p in (g0, g2): H.put("body", "chrome", plate(sg.box(-.0190, -.0150, .0190, .0150).buffer(.005), lambda q, h: p + np.c_[q[:, 0], np.reshape(h, -1) + .15 * q[:, 1], q[:, 1]], .0080, .0032, 2, .02))
# Passenger's rests, folded, on their alloy brackets, which also hold the springs' feet.
bra = poly(zy((1168, 1420), (1140, 1400), (1115, 1490), (1010, 1506), (925, 1575), (905, 1590), (925, 1625), (1000, 1632), (1050, 1640), (1118, 1642), (1125, 1600), (1245, 1510), (1222, 1470), (1165, 1520), (1130, 1518), x=.115), r=.004)
H.put("body", "alloy", plate(bra, lay(lambda q: .1250 + .10 * np.clip(q[:, 0] - .33, 0, .2)), .0140, .0040, 3, .012), mirror=True)
e0, e1 = Q((1078, 1648), x=.152)[0], Q((968, 1494), x=.160)[0]
H.put("body", "rubber", ribbed(lerp(e0, e1, .08), e1, .0140, .0165, 7, .0018, up=(1, 0, 0)), mirror=True)
H.put("body", "metal", bar(np.stack([e0 + [-.012, -.004, .004], lerp(e0, e1, .12)]), oval(.0100, .0110, 10, 3), up=(1, 0, 0)), mirror=True)

# ---------------------------------------------------------------- rear wheel
at_h = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + HUB, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
H.put("wheel-r", "rim", at_h(turned(rim_section(.0235))))
hub(H.put, "wheel-r", at_h, .0480, .0755, .0690)
wires, ends = laced(.0690, RIM_R - .0200, .0420, 36, 2)
H.put("wheel-r", "spoke", at_h(wires), at_h(ends))
H.put("wheel-r", "rubber", at_h(tyre(80, 90, 17, .047, OD=2 * RR, around=108)))
CUT_R = [[(.05, .00), (.22, .16), (.40, .20)], [(-.05, .50), (-.22, .66), (-.40, .70)], [(.42, .46), (.64, .58), (.94, .62)], [(-.42, .96), (-.64, 1.08), (-.94, 1.12)]]
H.put("wheel-r", "groove", at_h(grooves(80, 90, 17, CUT_R, 38, OD=2 * RR, wide=.0042, turn=-1)))
H.put("wheel-r", "metal", at_h(lathe([-.0540, 0, 0], [-.0580, 0, 0], [(0, .0900), (.0040, .0900), (.0045, .0860), (.0045, .0500)], 48)))

# ---------------------------------------------------------------- swing arm, brake plate, chain case and springs: they ride with the wheel
PIV = Q((1452, 1723), x=.110)[0] * [0, 1, 1]
for s_ in (1, -1):
    H.put("arm", "frame", bar(np.stack([PIV + [s_ * .0840, 0, .004], PIV + [s_ * .0880, -.002, .14], HUB + [s_ * .0880, .004, -.12], HUB + [s_ * .0880, .002, .040]]), oval(.0090, .0170, 12, 4), up=(0, 1, 0)))
    H.put("arm", "metal", bolt(HUB + [s_ * .0960, 0, 0], [s_, 0, 0], .0125, .010), lathe(HUB + [s_ * .0900, 0, 0], HUB + [s_, 0, 0], [(0, .0165), (.0070, .0165), (.0080, .012)], 18), tube([HUB + [s_ * .0940, .001, .020], HUB + [s_ * .0940, .001, .058]], .0036, 7))
    H.put("body", "metal", bolt(PIV + [s_ * .1160, 0, 0], [s_, 0, 0], .0125, .009), lathe(PIV + [s_ * .1080, 0, 0], PIV + [s_, 0, 0], [(0, .0175), (.0080, .0175), (.0090, .013)], 20))
H.put("arm", "frame", tube([PIV + [-.0840, 0, .060], PIV + [.0840, 0, .060]], .0170, 14))
H.put("body", "frame", tube([PIV + [-.1090, 0, 0], PIV + [.1090, 0, 0]], .0110, 12))
fr_ = poly(zy((1400, 1700), (1452, 1682), (1500, 1720), (1505, 1900), (1440, 1945), (1392, 1900), x=.10), r=.006)
H.put("body", "frame", plate(fr_, lay(.1090), .0060, .0015, 1, .04), mirror=True)
H.put("arm", "metal", tube([HUB + [-.094, 0, 0], HUB + [.094, 0, 0]], .0070, 10))
H.put("arm", "hub", lathe(HUB + [.0460, 0, 0], HUB + [1, 0, 0], [(0, .0640), (.0060, .0640), (.0120, .0540), (.0220, .0380), (.0290, .0240), (.0330, .0220), (.0330, .0001)], 40))
o_c = Q((668, 1716), x=.085)[0]
low_ = Q((632, 1872), x=.090)[0]
H.put("arm", "metal", plate(sg.LineString([o_c[[2, 1]], low_[[2, 1]]]).buffer(.0080), lay(.0900), .0040, .0008, 1), lathe([.0600, *o_c[1:]], [1, *o_c[1:]], [(0, .0090), (.0320, .0090), (.0340, .0060)], 14), lathe(low_ - [.010, 0, 0], low_ + [1, 0, 0], [(0, .0085), (.0180, .0085), (.0190, .0060)], 14))
rod = line(low_ + [0, .001, .010], Q((780, 1845), x=.092)[0], Q((1130, 1815), x=.105)[0], Q((1400, 1880), x=.110)[0], n=20)
H.put("arm", "metal", tube(rod, .0026, 6), spring(low_ + [0, .0015, -.012], Q((775, 1846), x=.092)[0], 15, .0062, .0010, 8, 4))
s0, s1 = Q((788, 1890), x=.086)[0], Q((1150, 1850), x=.092)[0]
H.put("arm", "frame", bar(np.stack([s0, s1]), oval(.0040, .0085, 8, 4), up=(0, 1, 0)))
H.put("arm", "metal", bolt(s0 + [.004, 0, 0], [1, 0, 0], .0105, .008), lathe(s0 + [.0020, 0, 0], s0 + [1, 0, 0], [(0, .0150), (.0030, .0150), (.0035, .010)], 18))
CC = -.1050
ch = poly(two(CC, (441, 363), (500, 353), (520, 351), (560, 361), (600, 364), (640, 366), (664, 372), (680, 386), (685.5, 402), (683, 418), (672, 433), (656, 441), (636, 442.5), (620, 440), (560, 429), (520, 422), (484, 418), (464, 412), (448, 396)), r=.006)
H.put("arm", "mat", left(plate(ch, lay(.1120), .0560, .0075, 4, .018)))
mid_ = two(CC, (500, 388), (660, 398))
H.put("arm", "groove", left(plate(sg.LineString(mid_).buffer(.0008), lay(.1123), .0006, 0, 1)))
for y0 in (380, 384.5, 389): H.put("arm", "groove", left(plate(sg.LineString(two(CC, (612, y0 - 1), (631, y0 + 1))).buffer(.0014), lay(.1124), .0006, 0, 1)))
H.put("arm", "label", left(plate(sg.box(*two(CC, (560, 403))[0], *two(CC, (591, 391))[0]).buffer(.0005), lay(.1126), .0008, 0, 1)))
for px in ((520, 374), (653, 383.5), (517, 412), (633, 421)):
    p = two(CC, px)[0]
    H.put("arm", "metal", lathe([-.1080, p[1], p[0]], [-1, p[1], p[0]], [(0, .0070), (.0060, .0068), (.0065, .0040), (.0068, .0001)], 12))
# Springs, on both sides, black as on the bike of 2024.
a_, b_ = A([.1080, *Q((950, 1245), x=.108)[0, 1:]]), A([.1200, *MARK["axle_r"][1:]]) * 0 + A([.1190, .3370, .5970])
d = nrm(b_ - a_)
ln = np.linalg.norm(b_ - a_)
H.put("arm", "frame", spring(a_ + d * .012, a_ + d * .100, 6.4, .0240, .0044, 14, 6), spring(a_ + d * .100, a_ + d * (ln - .052), 4.6, .0240, .0044, 14, 6), lathe(a_, b_, [(0, .0130), (.0060, .0250), (.0120, .0250), (.0130, .0180), (.0900, .0170), (.0910, .0065)], 20), mirror=True)
H.put("arm", "chrome", tube([a_ + d * .08, b_ - d * .03], .0060, 10), mirror=True)
H.put("arm", "alloy", lathe(a_, b_, [(ln - .056, .0100), (ln - .054, .0250), (ln - .046, .0250), (ln - .044, .0165), (ln - .014, .0140), (ln - .010, .0001)], 20), mirror=True)
H.put("arm", "alloy", lathe(b_ - [.014, 0, 0], b_ + [1, 0, 0], [(0, .0140), (.0260, .0140), (.0270, .0110)], 18), mirror=True)
H.put("arm", "metal", bolt(b_ + [.0120, 0, 0], [1, 0, 0], .0105, .008), mirror=True)
H.put("body", "frame", tube([a_ + [-.040, .006, 0], a_ + [.010, .006, 0]], .0090, 10), mirror=True)

# ---------------------------------------------------------------- lock, screws, lettering, decals
K_ = TUNNEL.seen("side", A([(2262, 812), (2262, 772), (2262, 852)], float))
up_ = nrm(K_[1] - K_[2])
key = panels.rnd(sg.Polygon([K_[0] + up_ * v_ * .0245 + A([-up_[1], up_[0]]) * w * .0135 for v_, w in ((1, 1), (1, -1), (-1, -1), (-1, 1))]).buffer(0), .012)
H.put("body", "groove", TUNNEL.raised(key.buffer(.0030), .0016, 0, .0010, .01, 1))
H.put("body", "alloy", TUNNEL.raised(key, .0032, 0, .0008, .01, 2))
for k in (.45, -.45): H.put("body", "metal", TUNNEL.raised(sg.Point(K_[0] + up_ * k * .0245).buffer(.0072, 6), .0060, 0, .0012, .01, 2))
for skin, px, left_too in ((LEG, (2286, 1062), True), (LEG, (2097, 1850), True)):
    c = skin.seen("side", A([px, px], float))[0]
    H.put("body", "groove", skin.raised(sg.Point(c).buffer(.0085, 6), .0005, 0, 0, .01, 1), mirror=True)
    H.put("body", "metal", skin.raised(sg.Point(c).buffer(.0045, 5), .0014, 0, .0004, .01, 1), mirror=True)
# HONDA in broad letters with feet, drawn here after the photographs; it reads forwards on both sides.
FOOT = lambda x0, x1, y: sg.box(x0, y, x1, y + .16)
SER = {"H": [sg.box(.12, 0, .38, 1), sg.box(.82, 0, 1.08, 1), sg.box(.3, .42, .9, .58), FOOT(0, .5, 0), FOOT(0, .5, .84), FOOT(.70, 1.2, 0), FOOT(.70, 1.2, .84)],
       "O": [sg.Point(0, 0).buffer(.5, 12).difference(affinity.scale(sg.Point(0, 0).buffer(.5, 12), .54, .70))],
       "N": [sg.box(.12, 0, .30, 1), sg.box(.92, 0, 1.10, 1), sg.Polygon([(.10, 1), (.42, 1), (1.10, 0), (.80, 0)]), FOOT(0, .42, 0), FOOT(0, .40, .84), FOOT(.80, 1.22, .84)],
       "D": [sg.box(.12, 0, .38, 1), sg.Polygon([(.10, 0), (.62, 0), (.94, .12), (1.12, .34), (1.12, .66), (.94, .88), (.62, 1), (.10, 1)]).difference(sg.Polygon([(.38, .16), (.60, .16), (.80, .30), (.84, .40), (.84, .60), (.80, .70), (.60, .84), (.38, .84)])), FOOT(0, .4, 0), FOOT(0, .4, .84)],
       "A": [sg.Polygon([(.42, 1), (.74, 1), (1.18, 0), (.88, 0), (.50, .80), (.26, 0), (.08, 0)]), sg.box(.26, .24, .90, .40), FOOT(-.04, .42, 0), FOOT(.76, 1.28, 0)]}
SER["O"] = [affinity.translate(affinity.scale(SER["O"][0], 1.18, 1.0), .59, .5)]


def honda(skin, p0_, p1_, high, up_way, finish, out, up=.0008, spread=False):
    """HONDA from p0_ to p1_ along the feet of its letters, `up_way` being up, all in flat metres of a sheet."""
    wide, x, letters = {"H": 1.20, "O": 1.18, "N": 1.22, "D": 1.12, "A": 1.26}, 0.0, []
    for c in "HONDA":
        letters.append(affinity.translate(shapely.unary_union([g.buffer(1e-3) for g in SER[c]]), x, 0))
        x += wide[c] + .10
    ex = (p1_ - p0_) / (x - .10)
    e_ = nrm(ex)
    ey = nrm(up_way - (up_way @ e_) * e_) * high
    for g in letters:
        one = panels.big(shapely.transform(g, lambda q: p0_ + q[:, :1] * ex + q[:, 1:] * ey))
        H.put("body", finish, out((skin.slab if spread else skin.raised)(sg.polygon.orient(one), up, .0002, .0002, .010, 1)))


b_, f__ = LEG.on(A([MARK["honda_b"], MARK["honda_a"]]), n=2)
u0, u1 = LEG.seen("side", A([(2270, 1250), (2270, 1150)], float))
honda(LEG, b_, f__, .0165, u1 - u0, "mark", lambda m: m)
honda(LEG, f__, b_, .0165, u1 - u0, "mark", left)
# On the lid, across the middle, where v = 0 is the middle plane. Seen from the front the bike's right is on the left.
lu = float(SHIELD.seen("side", A([(2478, 716), (2479, 717)], float))[0, 0])
honda(SHIELD, A([lu, .0330]), A([lu, -.0330]), .0125, A([-1.0, 0]) * np.sign(SHIELD.on(A([[0, .84, -.46], [0, .841, -.46]]))[0, 0] - lu), "mark", lambda m: m, spread=True)

# WAVE and its alpha on the flanks: a light border, dark ground, brown fields, drawn after the large picture.
on_f = lambda *px: FLANK.seen("side", A(px, float))


def decal(finish, *shapes, up=.0009, text=False):
    """Shapes on both flanks. With `text` the left one's are turned end for end along the decal, so that it reads forwards there too: the word then begins in front."""
    mid, way_ = on_f((905, 1086))[0], nrm(on_f((1190, 1172))[0] - on_f((640, 985))[0])
    turned = lambda g: shapely.transform(g, lambda q: q - 2 * ((q - mid) @ way_)[:, None] * way_)
    for one in shapes:
        for g in getattr(one, "geoms", [one]):
            for shape, out in ((g, lambda m: m), (turned(g) if text else g, left)):
                shape = panels.big(shape.intersection(FLANK_ON.buffer(-.002)).buffer(0))
                if shape.area > 1e-6: H.put("body", finish, out(FLANK.raised(sg.polygon.orient(shape), up, .0001, 0, .008, 1)))


pg = lambda *px: sg.Polygon(on_f(*px)).buffer(0)
st = lambda w, *px: sg.LineString(on_f(*px)).buffer(w, cap_style="flat", join_style="mitre")
light = [pg((590, 944), (724, 991), (850, 993), (985, 1040), (1062, 1086), (1010, 1078), (905, 1030), (792, 1028), (700, 1000), (640, 975)),
         pg((1080, 1070), (1128, 1084), (1205, 1150), (1300, 1180), (1392, 1246), (1270, 1213), (1142, 1244), (1000, 1194), (838, 1138), (778, 1092), (742, 1060), (832, 1086), (1085, 1206), (1212, 1172), (1240, 1180), (1190, 1158), (1130, 1118))]
ground = pg((640, 984), (700, 1006), (792, 1036), (905, 1038), (1010, 1086), (1062, 1094), (1120, 1130), (1190, 1163), (1205, 1172), (1085, 1200), (850, 1088), (700, 1034))
decal("ink", ground)
decal("decal", *light)
decal("amber", pg((885, 1078), (925, 1080), (1000, 1088), (968, 1096), (930, 1104)), pg((1040, 1098), (1100, 1140), (1168, 1172), (1118, 1188), (1058, 1150)), up=.0012, text=True)
decal("amber", st(.0009, (690, 1000), (792, 1031), (903, 1033), (1000, 1078)), st(.0009, (1108, 1076), (1160, 1134), (1240, 1160), (1330, 1205)), up=.0012)
# Four slanting letters, outlined, then the alpha: a ribbon round a lozenge.
bold = .0014
decal("decal", st(bold, (628, 972), (640, 1002), (668, 988), (690, 1024), (708, 1000)), st(bold, (690, 1028), (735, 1006), (762, 1052)), st(bold, (738, 1018), (786, 1062), (800, 1028)), st(bold, (868, 1052), (812, 1034), (802, 1062), (866, 1078)), st(bold, (806, 1048), (850, 1060)), up=.0015, text=True)
decal("decal", st(.0021, (868, 1078), (922, 1062), (1022, 1066), (1068, 1104), (1096, 1120), (1062, 1142), (1006, 1146), (884, 1084)), st(.0019, (934, 1106), (972, 1099), (1026, 1130), (992, 1136), (930, 1106)), st(.0021, (1056, 1146), (1096, 1190), (1188, 1172), (1128, 1138), (1096, 1122)), up=.0015, text=True)

# ---------------------------------------------------------------- stands: the main one folded under the engine, the side stand on the left
K0 = Q((1300, 1945), x=.100)[0]
K1 = Q((1062, 2004), x=.112)[0]
H.put("body", "frame", tube(line(K0, lerp(K0, K1, .8), K1 + [.010, 0, 0], n=10), .0105, 8), bar(np.stack([K1 + [.006, .004, -.016], K1 + [.012, -.002, .022]]), oval(.010, .007, 8, 4), up=(1, 0, 0)), mirror=True)
H.put("body", "frame", tube([lerp(K0, K1, .35) * [-1, 1, 1], lerp(K0, K1, .35)], .0090, 8), tube([K0 * [-1, 1, 1], K0], .0110, 8), plate(poly(zy((1282, 1905), (1410, 1890), (1412, 1972), (1290, 1978), x=.10), r=.004), lay(.1040), .0050, .001, 1), plate(poly(zy((1282, 1905), (1410, 1890), (1412, 1972), (1290, 1978), x=.10), r=.004), lay(-.0990), .0050, .001, 1))
H.put("body", "metal", bolt(K0 + [.0040, 0, 0], [1, 0, 0], .0095, .006), spring(Q((1245, 1955), x=.114)[0], Q((1165, 1990), x=.116)[0], 10, .0075, .0016, 8, 4))
LEAN = 0.17
P0 = A([-.1250, .1560, .0900])
toe = A([-.2300, .2300 * np.tan(LEAN), .0150])
length = np.linalg.norm(toe - P0) - .010
rest_way = nrm(A([-.05, .05, 1.0]))
free_way = nrm(toe - P0)
turn_axis, turn = nrm(np.cross(rest_way, free_way)), float(np.arccos(rest_way @ free_way))
S1 = P0 + rest_way * length
H.put("stand", "frame", tube(line(P0 + [-.004, 0, 0], lerp(P0, S1, .55) + [-.004, -.004, 0], S1, n=12), .0080, 8), bar(np.stack([S1 + [-.002, .004, -.020], S1 + [0, 0, .016]]), oval(.004, .013, 8, 4), up=(0, 1, 0)), lathe(P0 + [.012, 0, 0], P0 + [-.012, 0, 0], [(0, .015), (.022, .015), (.024, .012)], 14))
H.put("stand", "metal", bolt(P0 + [-.012, 0, 0], [-1, 0, 0], .0090, .005), spring(P0 + [-.012, .016, 0], P0 + rest_way * .065 + [-.012, .010, 0], 12, .0060, .0013, 8, 4))
H.put("body", "frame", plate(sg.box(.070, .148, .110, .190).buffer(.003), lay(-.1000), .0230, .002, 1))

# The top of the body round the neck: from the tunnel's edge to the shield's.
v_ = np.linspace(0, 1, 25)
back_e = TUNNEL.S.eval(np.zeros(25), v_ * TUNNEL.S.tv[-1]) if hasattr(TUNNEL.S, "tv") else TUNNEL.S.eval(np.zeros(25), v_)
fore_e = SHIELD.S.eval(np.zeros(25), v_)
G = np.stack([lerp(back_e, fore_e, k) - [0, .0050 + .0040 * np.sin(np.pi * k), 0] for k in np.linspace(0, 1, 9)])
H.put("body", "mat", face(grid(G), (0, 3, 0)), mirror=True)

# ---------------------------------------------------------------- what the eye meets through the openings: frame tube, liners, inner fender
sp_ = Q((2215, 860), (2235, 960), (2140, 1100), (1960, 1290), (1800, 1360), (1560, 1330), (1300, 1230), (1000, 1090), (700, 960))
H.put("body", "frame", tube(line(sp_ - [0, .048, .040] * np.linspace(1, .6, len(sp_))[:, None] - [0, .010, 0], n=26), .0190, 12))
# The inside of the shield, which shows beyond the wheel.
m = SHIELD.cut(SHIELD_ON.buffer(-.004), gap=0, inset=.0050, radius=.0005, depth=.001, cell=.022, step=.014, middle=True)
H.put("body", "black", (m[0], -m[1], m[2][:, ::-1]), mirror=True)
for skin, on_, d in ((FLANK, FLANK_ON, .0100),):
    ahead_ = FLANK.on(A([[.12, .60, .200], [.12, .601, .200]]))[0, 0]          # further ahead the flank lies on the cover below and needs none
    m = skin.cut(panels.big(on_.buffer(-.010).intersection(sg.box(-9, -9, ahead_, 9))), gap=0, inset=d, radius=.0005, depth=.001, cell=.05, step=.03)
    H.put("body", "black", (m[0], -m[1], m[2][:, ::-1]), mirror=True)
g_a = np.radians(np.linspace(38, 176, 26))
rad_ = np.interp(np.degrees(g_a), [38, 60, 176], [.312, .318, .305])
G = np.stack([np.stack([A([.0560 * s, HUB[1] + (r - .022 * abs(s) ** 4) * np.sin(t), HUB[2] + (r - .022 * abs(s) ** 4) * -np.cos(t)]) for s in np.linspace(-1, 1, 11)]) for t, r in zip(g_a[g_a < np.radians(94)], rad_)])
H.put("body", "black", face(grid(G), (0, .9, .2)))
# Across between the leg shields hangs a dark sheet, else one looks through the bike from the front.
A_ = side(A([(2660, 1040), (2560, 1120), (2470, 1330), (2370, 1530)], float), 0.0)
A_ = even(A_ + [0, 0, .060], 14)
G = np.stack([A_ + [s * .136, 0, .03 * s * s] for s in np.linspace(-1, 1, 9)], 1)
H.put("body", "black", face(grid(G), (0, 0, -1)))
H.put("body", "black", plate(poly(zy((1190, 1080), (1480, 1200), (1540, 1290), (1400, 1310), (1150, 1240), (1000, 1100)), r=.004), lambda q, h: np.c_[.0720 + np.reshape(h, -1), q[:, 1], q[:, 0]], .1440, .004, 1, .05))

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "rest.pkl", "wb"))
    json.dump(dict(stand=dict(pivot=P0.tolist(), axis=turn_axis.tolist(), angle=turn, foot=toe.tolist(), lean=LEAN), plate=dict(center=(MIDP + back * .003).tolist(), tilt=-float(np.arctan2(back[1], back[2]))), arm=PIV.tolist(), wheel=HUB.tolist()), open(WORK / "rest.json", "w"), indent=1)
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for name in ("head", "body"):
        for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): H.setdefault(k, []).extend(v)
    for v in asked("side", "t5", "cat"): sketch(H, v, WORK / f"r_{v}.jpg", crop=CROP.get(v))
