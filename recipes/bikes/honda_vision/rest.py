"""Everything else that hangs on the frame: seat, carrier, lamps, tail, flap, engine with its case, exhaust, rear wheel, spring, rests, stands, lettering and stripes."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator, RBFInterpolator
from shapely import affinity

from body import ARCH_AT, BOX, FLANK, FLANK_ON, INNER, LENS, SHIELD, SHIELD_ON, SILL, SILL_ON, VENT, arch_s, at, c5, c6, c7, full
from head import cast_wheel, spokes, two
from vehicles import panels
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval
from vehicles.twowheel import Skin, bar, bolt, grooves, guard, lathe, limb, loft, melt, plate, reflector, ribbed, skinned, spring, tube, turned, tyre

H = Heap()
CELL = float(os.environ.get("CELL", 0.0042))
Q = lambda *px, x=0.0: side(A(px, float), x)
S6 = lambda *p, x=0.0: side(c6(*p), x)          # read on the picture from the right as it was ruled
zy = lambda *px, x=0.0: Q(*px, x=x)[:, [2, 1]]
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
lay = lambda x: (lambda q, h: np.c_[(x(q) if callable(x) else x) + np.reshape(h, -1), q[:, 1], q[:, 0]])          # outlines drawn as (z, y), their face at x, on the right
left = lambda m: (m[0] * [-1, 1, 1], m[1] * [-1, 1, 1], m[2][:, ::-1])
poly = lambda P, r=.002: panels.rnd(sg.Polygon(P).buffer(0), r)
RR = .2588
HUB = A([0, RR, .6385])

# ---------------------------------------------------------------- seat
TOP = S6((991, 655), (996, 612), (985, 560), (962, 521), (935, 493), (900, 480), (850, 478), (780, 481), (700, 477), (640, 470), (560, 450), (480, 440), (400, 434), (300, 425), (240, 424))
LOWER = S6((992, 658), (940, 654), (880, 645), (842, 640), (810, 622), (760, 592), (700, 574), (600, 547), (500, 522), (420, 507), (330, 490), (240, 476), x=.125)
Z0 = TOP[:, 2].min() - .0005
START = TOP[0, 2]
i0 = int(TOP[:, 2].argmin())
back_ = TOP[i0:]
root = lambda z: np.sqrt(np.clip(np.asarray(z) - Z0, 0, None))
END_ = TOP[-1, 2]
zs = Z0 + np.r_[np.linspace(0, .33, 28)[:-1] ** 2, np.linspace(.1089, END_ - .04 - Z0, 44)[:-1], np.linspace(END_ - .04 - Z0, END_ - Z0, 12)]
on_z = lambda P: PchipInterpolator(np.maximum.accumulate(root(P[:, 2]) + np.arange(len(P)) * 1e-7), P[:, 1])(np.clip(root(zs), 0, root(P[-1, 2])))
hi = on_z(back_)
lo_ = np.vstack([TOP[: i0 + 1][::-1], LOWER[1:]])          # below its foremost place the seat's nose falls back a little to its lower edge
lo = on_z(lo_[np.r_[True, np.diff(np.maximum.accumulate(lo_[:, 2])) > 1e-6]])
hi[0] = lo[0] = (hi[0] + lo[0]) / 2
wide_ = A([(Z0, 0), (Z0 + .004, .050), (Z0 + .012, .076), (Z0 + .030, .098), (.080, .113), (.140, .124), (.200, .131), (.280, .138), (.360, .142), (.460, .140), (.540, .132), (.620, .118), (.680, .100), (.730, .078), (END_, .050)])
w_ = PchipInterpolator(root(wide_[:, 0]), wide_[:, 1])(root(zs))
w_[0] = .0004
a = np.linspace(-np.pi / 2, np.pi / 2, 36)
rows = []
for z, h, l, w in zip(zs, hi, lo, w_):
    c, s = np.cos(a), np.sin(a)
    m = l + (h - l) * .45
    p = np.interp(z, [-.05, .10, .35, .55, .75], [2.5, 2.7, 2.8, 2.6, 2.4])
    y = np.where(s > 0, m + (h - m) * np.abs(s) ** (2 / p), m - (m - l) * np.abs(s) ** (2 / 6.0))
    x = w * np.where(s > 0, np.abs(c) ** (2 / p), (1 - .03 * np.abs(s)) * np.abs(c) ** (2 / 7.0))
    rows.append(np.c_[x, y, np.full(len(a), z)])
SEAT = np.stack(rows)
H.put("body", "seat", face(grid(SEAT), (3, 1.2, .3)), mirror=True)
# The red seam of its rear half: over the seat behind the rider and back along its shoulders.
j_ = np.linspace(0, len(a) - 1, 60)
zq = np.r_[np.linspace(.262, .300, 10)[:-1], np.linspace(.300, .640, 30)]
aq = np.r_[np.linspace(12, 60, 10)[:-1], np.linspace(60, 62, 30)]
idx = np.interp(zq, zs, np.arange(len(zs)))
jdx = np.interp(np.radians(aq), a, np.arange(len(a)))
read = lambda i, j: lerp(lerp(SEAT[np.floor(i).astype(int), np.floor(j).astype(int)], SEAT[np.minimum(np.floor(i).astype(int) + 1, len(zs) - 1), np.floor(j).astype(int)], (i % 1)[:, None]), lerp(SEAT[np.floor(i).astype(int), np.minimum(np.floor(j).astype(int) + 1, len(a) - 1)], SEAT[np.minimum(np.floor(i).astype(int) + 1, len(zs) - 1), np.minimum(np.floor(j).astype(int) + 1, len(a) - 1)], (i % 1)[:, None]), (j % 1)[:, None])
P = even(read(idx, jdx), 80, False)
N_ = nrm(P - A([0, .70, 0]) * [1, 1, 0] - P * [0, 0, 1])
sd = nrm(np.cross(N_, np.gradient(P, axis=0)))
H.put("body", "red", face(grid(np.stack([P + sd * s + N_ * .0014 for s in (-.0010, .0010)], 1)), (3, 1, .3)), mirror=True)
ok = (zs > .01) & (zs < .70)
H.put("body", "black", plate(sg.Polygon(np.vstack([np.c_[w_ * .94, zs][ok], np.c_[-w_ * .94, zs][ok][::-1]])).buffer(-.004), lambda q, h: np.c_[q[:, 0], np.interp(q[:, 1], zs, lo) + np.reshape(h, -1) + .004, q[:, 1]], .022, .001, 1, .03))

# ---------------------------------------------------------------- carrier: a flat wing from both sides of the seat round behind it
half = A([(.1360, .7820, .5700), (.1400, .7980, .6400), (.1380, .8150, .7150), (.1240, .8310, .7850), (.1020, .8450, .8500), (.0740, .8560, .9050), (.0460, .8620, .9330), (.0200, .8640, .9400), (0, .8640, .9410)])
half = even(half, 30, False)
P = np.vstack([half, (half * [-1, 1, 1])[-2::-1]])
k = np.minimum(np.arange(len(P)), np.arange(len(P))[::-1]) / 29
hv, hw = np.interp(k, [0, .08, .3, .7, 1], [.0030, .0085, .0105, .0085, .0075]), np.interp(k, [0, .08, .3, .7, 1], [.0060, .0170, .0230, .0230, .0230])
H.put("body", "mat", bar(P, np.stack([oval(a_, b_, 16, 3.0) for a_, b_ in zip(hw, hv)]), up=(0, 1, 0)))
cross = panels.rnd(sg.Polygon([(-.118, .800), (.118, .800), (.106, .872), (.062, .905), (-.062, .905), (-.106, .872)]), .010)
H.put("body", "mat", plate(cross, lambda q, h: np.c_[q[:, 0], np.interp(q[:, 1], [.80, .91], [.8240, .8480]) + np.reshape(h, -1), q[:, 1]], .0100, .0030, 2, .03))
for z_, y_, x_ in ((.6500, .7960, .1330), (.7500, .8180, .1120)): H.put("body", "mat", bar(A([[x_, y_ - .0240, z_ - .006], [x_ + .006, y_ + .0100, z_ + .006]]), oval(.0080, .0300, 12, 3.4), up=(1, 0, 0)), mirror=True)
# The painted deck between the flanks, under the carrier.
top_l = FLANK.S.eval(*FLANK.F.back(FLANK.seen("t6", c6((560, 520), (450, 503), (300, 478), (200, 462), (120, 459)))))
top_l = even(top_l, 30, False)
G = np.stack([top_l * [s, 1, 1] + [0, .010 * (1 - s * s), 0] for s in np.linspace(1, -1, 17)], 1)
H.put("body", "paint", face(grid(G), (0, 3, .3)))

# ---------------------------------------------------------------- rear lamp: red in the middle, a clear signal on each side; seen from behind
R4 = lambda *p: A([(740 + x / 1.25, 60 + y / 1.25) for x, y in p])
rear_ = S6((110, 460), (140, 494), (180, 540), (222, 583), (262, 604))          # the lamp's outline from the side is its middle line
back_f = RBFInterpolator(np.vstack([np.c_[0 * rear_[:, 1], rear_[:, 1]], A([(.086, .770), (.160, .752), (.100, .700), (.080, .805), (.175, .720), (.150, .790), (.120, .800)])]), np.r_[rear_[:, 2] - .004, A([.853, .775, .815, .880, .752, .785, .830])], smoothing=2e-5)
xs_ = np.linspace(0, .176, 12)
ys_ = np.linspace(.820, .682, 120)
TAIL = Skin(loft([np.c_[np.full(120, x), ys_, back_f(np.c_[np.full(120, x), ys_])] for x in xs_], np.linspace(0, 1, 12), knots=(9, 12), middle=True, fine=(120, 120), spline="round"), CAMS)
draw4 = lambda *p, r=.003: panels.rnd(panels.big(sg.Polygon(TAIL.seen("t4", R4(*p)))).buffer(0), r)
mid4 = lambda *p: (lambda q: TAIL.over(sg.Polygon(np.vstack([[q[0, 0], 0], q, [q[-1, 0], 0]])).buffer(0)))(TAIL.seen("t4", R4(*p)))
red = mid4((562, 634), (640, 640), (675, 647), (692, 684), (655, 752), (562, 752)).buffer(-.0005)
sig = draw4((697, 688), (724, 676), (788, 714), (760, 752), (700, 772), (662, 752), (682, 716))
H.put("body", "lens", TAIL.slab(red, .0022, 0, .0010, .010, 2), *(TAIL.raised(sig, .0022, 0, .0010, .008, 2),))
H.put("body", "lens", left(TAIL.raised(sig, .0022, 0, .0010, .008, 2)))
under = lambda d: (lambda q, z: TAIL.spread(q, np.reshape(z, (-1, 1)) - d))
b0, b1 = red.bounds[0], red.bounds[2]
low_ = red.intersection(sg.box(*sorted((lerp(b0, b1, .30), b1))[:1], -9, *sorted((lerp(b0, b1, .30), b1))[1:], 9))
H.put("body", "brake", reflector(panels.big(low_), under(.0010), .0080, (.0120, .0120), (0, 1), bowl=.8, h=.005))
H.put("body", "tail", reflector(panels.big(red.difference(low_.buffer(.0006))), under(.0010), .0080, (.0120, .0120), (0, 1), bowl=.8, h=.005))
glow_r = sg.Point(*TAIL.seen("t4", R4((700, 722), (700, 723)))[0]).buffer(.026, 24)
H.put("body", "turn-rr", reflector(panels.big(sig.buffer(-.0010).intersection(glow_r)), under(.0010), .0070, (.0150, .0120), bowl=.8, h=.004), mirror=True)
rest_r = sig.buffer(-.0010).difference(glow_r.buffer(.0004))
for g_ in getattr(rest_r, "geoms", [rest_r]):
    if g_.area > 3e-5: H.put("body", "satin", reflector(g_, under(.0010), .0070, (.0150, .0120), bowl=.8, h=.004), mirror=True)
H.put("body", "groove", TAIL.slab(red.buffer(.0035).difference(red.buffer(-.0004)), .0060, .0045, .0008, .012, 1))
H.put("body", "groove", TAIL.raised(sig.buffer(.0030).difference(sig.buffer(-.0004)), .0060, .0045, .0008, .012, 1), mirror=True)
skirt = TAIL.seen("t4", R4((562, 630), (640, 636), (700, 668), (793, 712), (742, 846), (700, 806), (562, 806)))
skirt[[0, -1], 1] = 0
H.put("body", "mat", TAIL.cut(panels.big(sg.Polygon(np.vstack([[skirt[0, 0], 0], skirt, [skirt[-1, 0], 0]])).buffer(0)), gap=0, inset=.0125, radius=.0005, depth=.001, cell=.02, step=.01, middle=True), mirror=True)
# Black under the lamps, from the tail forwards between the flanks.
dark = FLANK.loop(panels.curve(FLANK.seen("t6", c6((172, 494), (250, 520), (330, 560), (410, 606), (453, 630), (425, 640), (380, 628), (330, 612), (262, 592), (215, 570), (185, 530))), 60, .004, True), .002)
H.put("body", "mat", FLANK.cut(dark, gap=.0004, inset=.0030, radius=.0010, depth=.006, cell=.012, step=.006), mirror=True)

# ---------------------------------------------------------------- lamp holder, flap, plate
wing = limb(S6((262, 596), (190, 588), (110, 598)), [(.0900, .0130), (.0820, .0150), (.0640, .0090)], 3.6)
arm_ = limb(S6((440, 640), (360, 632), (285, 618), (235, 622), (190, 670)), [(.0860, .0120), (.0880, .0170), (.0880, .0260), (.0840, .0300), (.0700, .0200)], 3.6)
flap = limb(S6((225, 630), (175, 700), (115, 795), (70, 855), (36, 903)), [(.0760, .0160), (.0660, .0105), (.0560, .0070), (.0500, .0055), (.0420, .0040)], 3.8, up=(0, 0, 1))
H.put("body", "mat", skinned(melt([wing, arm_], .006), [0, .56, .52], [.105, .74, 1.0], CELL), skinned(flap, [0, .28, .70], [.092, .68, 1.08], CELL))
tl, bl = MARK["plate_top"], MARK["plate_low"]
upw = nrm(A([0, *(tl - bl)[1:]]))
back = nrm(np.cross([1, 0, 0], upw))
back = back if back[2] > 0 else -back
MIDP = A([0, *(tl[1:] + bl[1:]) / 2]) + back * .0110
flat_ = lambda c: (lambda q, h: A(c) + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * upw + np.reshape(h, (-1, 1)) * back)
H.put("body", "black", plate(sg.box(-.092, -.067, .092, .067).buffer(.004), lambda q, h: flat_(MIDP)(q, np.reshape(h, -1) - .004), .004, .001, 1), plate(sg.box(-.045, -.040, .045, .040).buffer(.004), lambda q, h: flat_(MIDP)(q, np.reshape(h, -1) - .0075), .0300, .003, 1))
rm = sg.box(-.0460, -.0165, .0460, .0165).buffer(.002)
R_AT = A([0, .6100, .8860])
H.put("body", "black", plate(rm.buffer(.004), lambda q, h: R_AT + np.c_[q[:, 0], q[:, 1], np.reshape(h, -1) - .12 * q[:, 1] - .0030], .0500, .002, 1))
H.put("body", "reflector", plate(rm, lambda q, h: R_AT + np.c_[q[:, 0], q[:, 1], np.reshape(h, -1) - .12 * q[:, 1]], .0040, .0014, 2))

# ---------------------------------------------------------------- left of the rear wheel: the long case over belt and gears, the air filter's box, the silver gear housing. They ride with the wheel
XL = lambda q: np.interp(q[:, 0], [.20, .30, .45, .60, .70], [.1880, .1960, .1900, .1620, .1450])
case = poly(two(-.16, (1345, 1036), (1400, 1020), (1475, 1018), (1560, 1032), (1640, 1040), (1700, 1058), (1740, 1085), (1758, 1112), (1750, 1140), (1725, 1165), (1690, 1185), (1640, 1197), (1560, 1195), (1500, 1181), (1440, 1165), (1400, 1155), (1362, 1132), (1338, 1105), (1332, 1068)), .008)
H.put("arm", "mat", left(plate(case, lay(XL), .0800, .0130, 5, .016)))
ridge = [(1470, 1021), (1520, 1054), (1570, 1052), (1700, 1080), (1738, 1100), (1700, 1130), (1560, 1140), (1420, 1148)]
H.put("arm", "groove", left(plate(panels.big(sg.LineString(even(two(-.16, *ridge), 60, False)).buffer(.0010)), lay(lambda q: XL(q) + .0005), .0010, 0, 1, .01)))
crest = poly(two(-.16, (1530, 1097), (1590, 1078), (1695, 1103), (1672, 1120), (1560, 1118)), .003)
H.put("arm", "groove", left(plate(crest.buffer(.0022).difference(crest), lay(lambda q: XL(q) + .0006), .0010, 0, 1, .01)))
H.put("arm", "mat", left(plate(crest, lay(lambda q: XL(q) + .0022), .0040, .0012, 2, .012)))
for px in ((1434, 1038), (1365, 1093), (1433, 1124), (1703, 1114), (1575, 1100)):
    p = two(-.165, px)[0]
    xb = float(XL(A([p]))[0])
    H.put("arm", "groove", lathe([-xb + .010, p[1], p[0]], [-1, p[1], p[0]], [(0, .0105), (.0105, .0105), (.0106, .0080), (.0080, .0078), (.0080, .0001)], 18))
box_ = poly(two(-.147, (1452, 922), (1480, 893), (1560, 868), (1690, 843), (1704, 856), (1731, 1000), (1715, 1004), (1480, 981), (1442, 966)), .008)
H.put("arm", "mat", left(plate(box_, lay(lambda q: .1470 + .16 * np.clip(.56 - q[:, 0], 0, .16)), .1050, .0120, 4, .02)))
frame_ = poly(two(-.147, (1475, 958), (1512, 912), (1560, 902), (1688, 900), (1700, 910), (1704, 982), (1560, 978)), .004)
H.put("arm", "groove", left(plate(frame_.buffer(.0010).difference(frame_.buffer(-.0004)), lay(lambda q: .1474 + .16 * np.clip(.56 - q[:, 0], 0, .16)), .0010, 0, 1, .02)))
tag = sg.box(*two(-.152, (1633, 974))[0], *two(-.152, (1697, 957))[0]) if two(-.152, (1633, 974))[0][0] < two(-.152, (1697, 957))[0][0] else None
H.put("arm", "chrome", left(plate(panels.rnd(tag.buffer(0), .0015), lay(.1525), .0020, .0006, 1)))
for px in ((1573, 870), (1690, 862)):
    p = two(-.152, px)[0]
    H.put("arm", "black", lathe([-.140, p[1], p[0]], [-1, p[1], p[0]], [(0, .0110), (.0190, .0110), (.0200, .0070), (.0200, .0001)], 18))
gear = poly(two(-.105, (1690, 1010), (1735, 985), (1752, 1040), (1790, 1050), (1815, 1078), (1820, 1112), (1802, 1160), (1765, 1180), (1700, 1196), (1650, 1190), (1660, 1100)), .006)
H.put("arm", "case", left(plate(gear, lay(.1180), .0620, .0080, 3, .025)))
belly = poly(two(-.120, (1322, 1130), (1400, 1152), (1500, 1178), (1650, 1190), (1702, 1194), (1690, 1204), (1560, 1206), (1420, 1194), (1345, 1180), (1322, 1165)), .004)
H.put("arm", "case", left(plate(belly, lay(.1350), .1900, .0060, 2, .03)))
for px, x_ in (((1492, 1007), .150), ((1565, 1014), .148), ((1650, 1009), .146), ((1669, 1023), .146), ((1474, 989), .150), ((1748, 1066), .124), ((1778, 1064), .122), ((1800, 1112), .122), ((1780, 1128), .122), ((1766, 1157), .122), ((1740, 1156), .122), ((1405, 1158), .140), ((1493, 1171), .140), ((1552, 1177), .140), ((1642, 1189), .138), ((1346, 1172), .138)):
    p = two(-x_, px)[0]
    H.put("arm", "metal", lathe([-x_ + .020, p[1], p[0]], [-1, p[1], p[0]], [(0, .0068), (.0220, .0068), (.0225, .0050), (.0270, .0048), (.0275, .0001)], 10))
H.put("arm", "black", left(plate(poly(two(-.140, (1455, 985), (1720, 1004), (1700, 1040), (1560, 1032), (1455, 1020)), .004), lay(.1360), .0700, .003, 1, .03)))
# The brake's lever and its cable, below the housing.
lv = two(-.122, (1785, 1130), (1796, 1196))
H.put("arm", "metal", left(plate(sg.LineString(lv).buffer(.0075), lay(.1260), .0040, .0008, 1)), lathe([-.118, lv[1, 1], lv[1, 0]], [-1, lv[1, 1], lv[1, 0]], [(0, .0090), (.0160, .0090), (.0170, .0060)], 14))
cab = [A([-.124, *two(-.124, px)[0][::-1]]) for px in ((1790, 1194), (1745, 1192), (1700, 1190), (1600, 1196), (1480, 1188), (1380, 1160), (1310, 1105))]
H.put("arm", "metal", tube(line(*cab[:2], n=4), .0022, 6))
H.put("arm", "black", tube(line(*cab[1:], n=30), .0048, 7))

# ---------------------------------------------------------------- right: fan behind its honeycomb, dark covers, the silencer under a dark shield
f0 = zy((963, 1072), x=.146)[0]
fan = lambda *r, n=48: lathe([.0900, f0[1], f0[0]], [1, f0[1], f0[0]], r, n)
H.put("arm", "mat", fan((0, .0740), (.0420, .0740), (.0520, .0700), (.0580, .0640), (.0580, .0560), (.0500, .0540), (.0420, .0530), (.0420, .0001)))
hexes = [(i * .0130 + (j % 2) * .0065, j * .0098) for i in range(-5, 6) for j in range(-6, 7)]
disc_ = sg.Point(0, 0).buffer(.0540, 40)
comb = disc_.difference(shapely.unary_union([sg.Polygon([(x + .0062 * np.sin(t), y + .0056 * np.cos(t)) for t in np.radians(range(0, 360, 60))]) for x, y in hexes]))
H.put("arm", "black", plate(panels.big(comb), lambda q, h: np.c_[.1420 + np.reshape(h, -1), f0[1] + q[:, 1], f0[0] + q[:, 0]], .0060, .0008, 1))
H.put("arm", "mat", plate(poly(zy((866, 1140), (880, 1128), (1040, 1127), (1063, 1138), (1058, 1156), (1000, 1172), (950, 1180), (905, 1174), (872, 1160), x=.150), .005), lay(.1560), .0500, .0080, 4, .02))
H.put("arm", "black", plate(poly(zy((880, 1010), (930, 985), (1010, 1005), (1062, 1070), (1062, 1130), (880, 1130), (860, 1070), x=.120), .006), lay(.1180), .2100, .006, 2, .05))
MP = np.vstack([Q((868, 1146), x=.142), Q((835, 1128), x=.146), Q((770, 1100), x=.150), Q((680, 1070), x=.152), Q((575, 1034), x=.152), Q((492, 1006), x=.149)])
MS = [(.0170, .0180), (.0300, .0350), (.0440, .0520), (.0500, .0560), (.0500, .0560), (.0480, .0530)]
MSEC = np.stack([oval(a_, b_, 28, 2.6) for a_, b_ in MS])
H.put("arm", "pipe", bar(MP, MSEC, up=(0, 1, 0)))
tail_ = nrm(MP[-1] - MP[-2])
H.put("arm", "pipe", lathe(MP[-1] - tail_ * .002 - [.004, .004, 0], MP[-1] + tail_ - [.004, .004, 0], [(0, .0400), (.0050, .0380), (.0100, .0260), (.0105, .0160), (.0160, .0150), (.0160, .0110), (-.0100, .0110), (-.0100, .0001)], 30))
H.put("arm", "mat", guard(MP[1:], MSEC[1:], ((np.pi - 1.1, np.pi + .8), (np.pi - 1.75, np.pi + .9)), out=.0100, thick=.0020, edge=.0070, n=26, share=(.0, 1.0), steps=36))
for px in ((591, 1028), (761, 1095)):
    p = Q(px, x=.206)[0]
    H.put("arm", "metal", lathe(p - [.012, 0, 0], p + [1, 0, 0], [(0, .0120), (.0110, .0120), (.0120, .0095), (.0120, .0060), (.0150, .0055), (.0155, .0001)], 18))
H.put("arm", "pipe", tube(line(MP[0], Q((905, 1165), x=.128)[0], Q((980, 1185), x=.090)[0], Q((1050, 1160), x=.040)[0], n=22), .0130, 12))
# Swing arm on the right and the dark fender over the wheel.
H.put("arm", "black", plate(poly(zy((640, 1100), (700, 1022), (800, 1006), (872, 996), (902, 1018), (890, 1046), (800, 1056), (700, 1100), (650, 1120), x=.100), .006), lay(.1060), .0300, .0060, 3, .02))
H.put("arm", "alloy", plate(poly(zy((706, 1018), (752, 1003), (800, 1004), (752, 1024), x=.112), .002), lay(.1120), .0100, .002, 1), plate(poly(zy((876, 945), (895, 942), (925, 985), (900, 1010), x=.120), .003), lay(.1220), .0100, .0025, 2))
for px in ((770, 1004), (845, 984), (893, 952), (866, 1012)):
    p = zy(px, x=.120)[0]
    H.put("arm", "metal", lathe([.105, p[1], p[0]], [1, p[1], p[0]], [(0, .0075), (.0190, .0075), (.0200, .0055), (.0230, .0052), (.0235, .0001)], 12))
hug = poly(zy((652, 826), (690, 822), (790, 846), (850, 866), (905, 905), (890, 960), (850, 984), (772, 978), (758, 948), (692, 880), x=.075), .005)
H.put("arm", "mat", plate(hug, lay(.0820), .0300, .0070, 3, .02))
g_a = np.radians(np.linspace(18, 82, 22))
rad_ = np.interp(np.degrees(g_a), [18, 50, 82], [.292, .286, .283])
G = np.stack([np.stack([A([.0760 * s, HUB[1] + (r - .018 * abs(s) ** 4) * np.sin(t), HUB[2] - (r - .018 * abs(s) ** 4) * np.cos(t)]) for s in np.linspace(-1, 1, 11)]) for t, r in zip(g_a, rad_)])
H.put("arm", "mat", face(grid(G), (0, .9, -.3)))

# ---------------------------------------------------------------- rear wheel
at_h = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + HUB, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
SPOKES_R = spokes(.1630, [.030, .070, .100, .130, .145, .160, .168], [324, 317, 311, 308, 304.5, 303, 302.5], [.036, .036, .0350, .0290, .0285, .0290, .0310], .0500)
cast_wheel(H.put, "wheel-r", HUB, SPOKES_R, ([.02, .050, .080, .110, .163], [.0420, .0400, .0220, .0190, .0210]), .1895, .1640, .0290)
H.put("wheel-r", "rim", at_h(turned([(.0150, .0600), (.0280, .0600), (.0420, .0420), (.0600, .0300), (.0600, -.0560), (.0150, -.0560)], 48)))
H.put("wheel-r", "rubber", at_h(tyre(90, 90, 14, .058, OD=2 * RR, around=104)))
CUT_R = [[(.05, .00), (.20, .20), (.40, .28)], [(-.05, .50), (-.20, .70), (-.40, .78)], [(.46, .10), (.66, .30), (.72, .10)], [(-.46, .60), (-.66, .80), (-.72, .60)], [(.74, .45), (.95, .60)], [(-.74, .95), (-.95, 1.10)]]
H.put("wheel-r", "groove", at_h(grooves(90, 90, 14, CUT_R, 22, OD=2 * RR, wide=.0046, turn=-1)))
H.put("arm", "metal", bolt(HUB + [.0980, 0, 0], [1, 0, 0], .0120, .010), tube([HUB + [-.110, 0, 0], HUB + [.098, 0, 0]], .0080, 10))

# ---------------------------------------------------------------- the one spring, on the left, red
a_, b_ = A([-.0860, .6280, .5620]), A([-.1010, .3420, .6360])
d = nrm(b_ - a_)
ln = np.linalg.norm(b_ - a_)
H.put("arm", "red", spring(a_ + d * .040, a_ + d * .130, 6.2, .0225, .0046, 14, 6), spring(a_ + d * .130, a_ + d * (ln - .030), 7.4, .0225, .0046, 14, 6))
H.put("arm", "black", lathe(a_, b_, [(-.010, .0250), (.0380, .0270), (.0400, .0180), (.1300, .0170), (.1310, .0065)], 20), tube([a_ + d * .12, b_ - d * .02], .0062, 10))
H.put("arm", "alloy", lathe(a_, b_, [(ln - .034, .0100), (ln - .032, .0240), (ln - .024, .0240), (ln - .022, .0150), (ln - .004, .0140), (ln, .0001)], 20), lathe(b_ + [.016, 0, 0], b_ - [1, 0, 0], [(0, .0150), (.0320, .0150), (.0330, .0110)], 18))
H.put("arm", "metal", bolt(b_ - [.0170, 0, 0], [-1, 0, 0], .0100, .007))

# ---------------------------------------------------------------- passenger's rests, silver, folded against the body
rest_ = poly(S6((650, 797), (662, 796), (692, 836), (736, 884), (722, 891), (698, 872), (672, 838), x=.213)[:, [2, 1]], .003)
H.put("body", "silver", plate(rest_, lay(lambda q: .2180 + .05 * np.clip(.42 - q[:, 1], -.06, .06)), .0170, .0050, 3, .012), mirror=True)
r0, r1 = S6((744, 862), x=.205)[0], S6((728, 888), x=.205)[0]
H.put("body", "black", plate(poly(S6((735, 855), (752, 866), (742, 890), (722, 892), (700, 870), x=.200)[:, [2, 1]], .002), lay(.2060), .0260, .002, 1), mirror=True)
H.put("body", "metal", bolt([.2065, *S6((738, 880), x=.206)[0, 1:]], [1, 0, 0], .0065, .004), mirror=True)

# ---------------------------------------------------------------- badge, lamps in the shield, lock, hook, vents, stickers
t0_ = lambda *p: A([(740 + x / 1.25, 60 + y / 1.25) for x, y in p])
sh = lambda *p: SHIELD.seen("t0", t0_(*p))
q = sh((548, 455), (470, 463), (480, 512), (502, 560), (513, 581), (548, 583))
q[[0, -1], 1] = 0
badge = SHIELD.over(sg.Polygon(q).buffer(0).intersection(sg.box(.0035, -1, 9, 9))).buffer(-.002).buffer(.002)
H.put("body", "gloss", SHIELD.slab(badge, .0050, .0014, .0016, .008, 3))
glass_, _ = SHIELD.lamp(LENS.buffer(-.0014), .0014, .0070)
H.put("body", "lens", glass_, mirror=True)
split = SHIELD.seen("t0", t0_((398, 540), (415, 600), (418, 680), (400, 724)))
cutter = sg.Polygon(np.vstack([split, sh((330, 740), (280, 640), (300, 500))])).buffer(0)
inner_ = LENS.buffer(-.0030)
amber, mesh = panels.big(inner_.intersection(cutter)), panels.big(inner_.difference(cutter.buffer(.0016)))
deep = lambda d: (lambda q, z: SHIELD.at(q, np.reshape(z, (-1, 1)) - d))
# Clear, with amber only round the bulb.
glow = sg.Point(*SHIELD.seen("t7", c7((1134, 571), (1134, 572)))[0]).buffer(.030, 24)
H.put("body", "turn-fr", reflector(panels.big(amber.intersection(glow)), deep(.0010), .0100, (.0170, .0140), bowl=.8, h=.005), mirror=True)
clear_ = amber.difference(glow.buffer(.0004))
for g_ in getattr(clear_, "geoms", [clear_]):
    if g_.area > 5e-5: H.put("body", "satin", reflector(g_, deep(.0010), .0100, (.0170, .0140), bowl=.8, h=.005), mirror=True)
H.put("body", "satin", reflector(mesh, deep(.0014), .0080, (.0105, .0105), bowl=.8, h=.0050), mirror=True)
H.put("body", "groove", SHIELD.cut(LENS.buffer(.003), gap=0, inset=.0130, radius=.0005, depth=.001, cell=.02, step=.01), mirror=True)
key = INNER.loop(INNER.seen("t5", c5((1215, 480), (1278, 480), (1280, 545), (1222, 552), (1210, 525))), .003)
H.put("body", "gloss", INNER.raised(key, .0040, .0010, .0010, .008, 2))
kc = INNER.seen("t5", c5((1236, 503), (1236, 504)))[0]
H.put("body", "black", INNER.raised(sg.Point(kc).buffer(.0165, 16), .0170, 0, .0030, .008, 2))
hk = A([0, *Q((1488, 600))[0, 1:]])
H.put("body", "black", plate(panels.rnd(sg.box(-.0210, -.0300, .0210, .0320), .008), lambda q, h: np.c_[q[:, 0], hk[1] + q[:, 1], hk[2] - .42 * q[:, 1] + np.reshape(h, -1) + .0150], .0200, .0050, 3, .02), bar(A([[-.0130, hk[1] + .0100, hk[2] + .012], [-.0130, hk[1] - .0120, hk[2] + .034], [0, hk[1] - .0200, hk[2] + .040], [.0130, hk[1] - .0120, hk[2] + .034], [.0130, hk[1] + .0100, hk[2] + .012]]), oval(.0050, .0035, 8, 3), up=(0, 1, 0)))
H.put("body", "black", SILL.cut(VENT.buffer(.003), gap=0, inset=.0120, radius=.0005, depth=.001, cell=.02, step=.01), mirror=True)
for px in (((1112, 805), (1165, 805), (1163, 850), (1112, 852)),):
    lab = BOX.loop(BOX.seen("t7", c7(*[(x - 305, y + 35) for x, y in px])), 0)
    if lab.area > 1e-4: H.put("body", "label", BOX.raised(lab, .0009, .0002, 0, .008, 1))

# ---------------------------------------------------------------- lettering and stripes
LET = {"H": [[(0, 0), (0, 1)], [(.90, 0), (.90, 1)], [(0, .5), (.90, .5)]], "D": [[(0, 0), (0, 1), (.70, 1), (.94, .78), (.94, .22), (.70, 0), (0, 0)]], "A": [[(0, 0), (.42, 1), (.58, 1), (1.0, 0)], [(.18, .32), (.82, .32)]], "V": [[(0, 1), (.42, 0), (.56, 0), (.98, 1)]], "I": [[(.10, 0), (.10, 1)]], "S": [[(.92, 1), (.10, 1), (0, .86), (0, .62), (.10, .5), (.82, .5), (.92, .38), (.92, .14), (.82, 0), (0, 0)]], "O": [[(.10, 0), (.86, 0), (.96, .14), (.96, .86), (.86, 1), (.10, 1), (0, .86), (0, .14), (.10, 0)]], "N": [[(0, 0), (0, 1), (.90, 0), (.90, 1)]],
       "P": [[(0, 0), (0, 1), (.82, 1), (.92, .86), (.92, .58), (.82, .44), (0, .44)]], "R": [[(0, 0), (0, 1), (.82, 1), (.92, .86), (.92, .58), (.82, .44), (0, .44)], [(.42, .44), (.94, 0)]], "T": [[(0, 1), (1.0, 1)], [(.5, 1), (.5, 0)]]}


def written(skin, text, p0_, p1_, high, up_way, finish, out, up=.0018, stroke=.095, lean=.35, across=False):
    """A word from flat place p0_ to p1_ along its feet, `up_way` being up."""
    ex = p1_ - p0_
    long_ = np.linalg.norm(ex)
    ex = ex / long_
    ey = nrm(up_way - (up_way @ ex) * ex)
    widths = [max(u for l in LET[c] for u, _ in l) for c in text]
    k_, x = long_ / (sum(widths) + .34 * (len(text) - 1)), 0
    for c, w in zip(text, widths):
        g = shapely.unary_union([sg.LineString([(x + u + (v_ - .5) * lean * high / k_, v_ * high / k_) for u, v_ in l]).buffer(stroke, cap_style="flat", join_style="mitre") for l in LET[c]])
        one = panels.big(shapely.transform(g, lambda q: p0_ + q[:, :1] * k_ * ex + q[:, 1:] * k_ * ey))
        H.put("body", finish, out((skin.slab if across else skin.raised)(sg.polygon.orient(one), up, .0002 if not across else -.0050, .0002, .010, 1)))
        x += w + .34


hu = float(sh((548, 484), (548, 485))[0, 0])
written(SHIELD, "HONDA", A([hu, .0330]), A([hu, -.0330]), .0095, A([sh((548, 465), (548, 466))[0, 0] - hu, 0]), "red", lambda m: m, lean=0, stroke=.11, across=True)
FL, SH = lambda *p: FLANK.seen("t6", c6(*p)), lambda *p: SHIELD.seen("t6", c6(*p))
grey = FLANK.loop(FL((415, 526), (502, 548), (552, 673), (460, 634)), 0)
red_ = FLANK.loop(FL((399, 521), (408, 522), (449, 621), (440, 620)), 0)
for g_, fin in ((grey, "stripe"), (red_, "red")): H.put("body", fin, FLANK.raised(panels.big(g_.intersection(FLANK_ON.buffer(-.002))), .0013, .0001, .0002, .007, 1), mirror=True)
v0, v1, vu = FL((432, 517), (600, 555), (440, 480))
written(FLANK, "VISION", v0, v1, .0105, vu - v0, "red", lambda m: m)
written(FLANK, "VISION", v1, v0, .0105, vu - v0, "red", left)
band = SHIELD.loop(SH((1302, 581), (1450, 612), (1424, 636), (1312, 609)), 0)
band2 = SHIELD.loop(SH((1313, 616), (1420, 637), (1414, 643), (1318, 620)), 0)
for g_, fin in ((band, "stripe"), (band2, "red")): H.put("body", fin, SHIELD.raised(panels.big(g_.intersection(SHIELD_ON.buffer(-.002))), .0013, .0001, .0002, .007, 1), mirror=True)
s0, s1, su = SH((1318, 578), (1412, 598), (1330, 540))
written(SHIELD, "SPORT", s0, s1, .0110, su - s0, "mark", lambda m: m)
written(SHIELD, "SPORT", s1, s0, .0110, su - s0, "mark", left)

# ---------------------------------------------------------------- stands: the main one folded under the engine, the side stand on the left
K0 = A([.1000, .1700, .3500])
x_ = .0950
m0, m1 = A([.0950, *zy((1010, 1195), x=.095)[0][::-1]]), A([.1080, *zy((742, 1232), x=.108)[0][::-1]])
H.put("body", "black", tube(line(m0, lerp(m0, m1, .8), m1, n=10), .0105, 8), bar(np.stack([m1 + [-.004, .004, -.016], m1 + [.006, -.004, .022]]), oval(.012, .007, 8, 4), up=(1, 0, 0)), mirror=True)
H.put("body", "black", tube([lerp(m0, m1, .35) * [-1, 1, 1], lerp(m0, m1, .35)], .0090, 8), tube([m0 * [-1, 1, 1], m0], .0110, 8))
kick = [A([x, *two(x, px)[0][::-1]]) for x, px in ((-.150, (1525, 1214)), (-.180, (1556, 1218)), (-.205, (1590, 1190)), (-.218, (1612, 1150)), (-.222, (1640, 1114)))]
H.put("body", "black", bar(line(*kick, n=20), np.stack([oval(a_, b_, 8, 3) for a_, b_ in zip(np.linspace(.0070, .0120, 20), np.linspace(.0090, .0060, 20))]), up=(1, 0, 0)))
LEAN = 0.18
P0 = A([-.1400, *two(-.140, (1095, 1147))[0][::-1]])
toe = A([-.2400, .2400 * np.tan(LEAN), float(P0[2]) - .045])
length = np.linalg.norm(toe - P0) - .0110
rest_way = nrm(A([-.03, .02, 1.0]))
free_way = nrm(toe - P0)
turn_axis, turn = nrm(np.cross(rest_way, free_way)), float(np.arccos(rest_way @ free_way))
S1 = P0 + rest_way * length
H.put("stand", "black", tube(line(P0 + [-.004, 0, 0], lerp(P0, S1, .55) + [-.004, -.004, 0], S1, n=12), .0080, 8), bar(np.stack([S1 + [-.002, .004, -.022], S1 + [0, 0, .014]]), oval(.004, .013, 8, 4), up=(0, 1, 0)), lathe(P0 + [.012, 0, 0], P0 + [-.012, 0, 0], [(0, .015), (.022, .015), (.024, .012)], 14))
H.put("stand", "metal", bolt(P0 + [-.012, 0, 0], [-1, 0, 0], .0090, .005), spring(P0 + [-.012, .016, 0], P0 + rest_way * .070 + [-.012, .012, 0], 12, .0066, .0014, 8, 4))
H.put("body", "black", plate(poly(two(-.12, (1040, 1165), (1090, 1115), (1130, 1118), (1125, 1170)), .003), lambda q, h: np.c_[-.1130 - np.reshape(h, -1) - .0230, q[:, 1], q[:, 0]], .0230, .002, 1, .03))

# ---------------------------------------------------------------- what the eye meets through the openings
for skin, on_, dd in ((FLANK, FLANK_ON, .0120), (SILL, SILL_ON, .0100)):
    m = skin.cut(panels.big(on_.buffer(-.012)), gap=0, inset=dd, radius=.0005, depth=.001, cell=.05, step=.03)
    H.put("body", "black", (m[0], -m[1], m[2][:, ::-1]), mirror=True)
m = SHIELD.cut(SHIELD_ON.buffer(-.004), gap=0, inset=.0110, radius=.0005, depth=.001, cell=.024, step=.014, middle=True)
H.put("body", "black", (m[0], -m[1], m[2][:, ::-1]), mirror=True)
# The black wall behind the front wheel, between the wings of the shield, and the belly.
A_ = ARCH_AT(np.linspace(arch_s[2], arch_s[-1], 40)) + [-.004, 0, .010]
deep_ = np.interp(A_[:, 1], [.20, .30, .45, .60, .70], [.012, .030, .070, .120, .100])
G = np.stack([np.c_[A_[:, 0] * s, A_[:, 1], A_[:, 2] + deep_ * (1 - abs(s) ** 3)] for s in np.linspace(-1, 1, 15)], 1)
H.put("body", "black", face(grid(G), (0, .35, -2)))
z_b = np.linspace(-.322, .110, 20)
xb_ = np.interp(z_b, [-.322, -.28, .06, .11], [.0920, .1180, .1380, .1400])
G = np.stack([np.c_[xb_ * s, np.full(20, .2030) - .004 * (1 - s * s), z_b] for s in np.linspace(-1, 1, 7)], 1)
H.put("body", "black", face(grid(G), (0, -3, 0)))
H.put("body", "black", plate(poly(S6((900, 690), (780, 620), (560, 560), (430, 545), (430, 600), (560, 690), (690, 840), (790, 910), (900, 900))[:, [2, 1]], .004), lambda q, h: np.c_[.0850 + np.reshape(h, -1), q[:, 1], q[:, 0]], .1700, .004, 1, .05))
# The top of the body round the neck.
v_ = np.linspace(0, 1, 25)
back_e, fore_e = INNER.S.eval(np.ones(25), v_), SHIELD.S.eval(np.zeros(25), v_)
back_e = back_e if back_e[0, 1] > .8 else INNER.S.eval(np.zeros(25), v_)
G = np.stack([lerp(back_e, fore_e, k) - [0, .0050 + .0060 * np.sin(np.pi * k), 0] for k in np.linspace(0, 1, 9)])
H.put("body", "paint", face(grid(G), (0, 3, 0)), mirror=True)

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "rest.pkl", "wb"))
    json.dump(dict(stand=dict(pivot=P0.tolist(), axis=turn_axis.tolist(), angle=turn, foot=toe.tolist(), lean=LEAN), plate=dict(center=(MIDP + back * .003).tolist(), tilt=-float(np.arctan2(back[1], back[2]))), arm=[0, float(two(0, (1345, 1160))[0][1]), float(two(0, (1345, 1160))[0][0])], wheel=HUB.tolist()), open(WORK / "rest.json", "w"), indent=1)
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for name in ("head", "body"):
        for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): H.setdefault(k, []).extend(v)
    for v in asked("t6", "t2", "t5"): sketch(H, v, WORK / f"r_{v}.jpg", crop=CROP.get(v))
