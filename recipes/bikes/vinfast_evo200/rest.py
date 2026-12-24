"""Everything else that hangs on the frame: seat, rail, lamps, badges, footrests, motor wheel, covers, springs, plate holder, stands."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from shapely import affinity

from body import BELLY, BOX, DECK, FLANK, INNER, POCKET, SHIELD, SIGNAL, TURN, PIX, arch_f, full, line, seen_loop
from head import CUTS, ring_, rim_profile, wheels
from vehicles import panels, printed
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval
from vehicles.twowheel import bar, bolt, grooves, lathe, limb, melt, plate, reflector, skinned, spring, tube, tyre, word

H = Heap()
CELL = float(os.environ.get("CELL", 0.0042))
yz = lambda P: P[:, [2, 1]]

# ---------------------------------------------------------------- seat: sections along the bike, as high as the side picture and as wide as the others say
TOP = side(PIX((1839, 1386), (1832, 1360), (1815, 1318), (1800, 1282), (1770, 1228), (1740, 1185), (1712, 1160), (1680, 1143), (1640, 1133), (1600, 1129), (1500, 1131), (1400, 1123), (1250, 1098), (1145, 1068), (1000, 1055), (900, 1037), (760, 1014), (700, 1011), (670, 1022), (648, 1042), (636, 1075), (631, 1110)))
LOWER = side(PIX((1839, 1392), (1828, 1430), (1800, 1446), (1760, 1436), (1500, 1343), (1200, 1277), (960, 1232), (700, 1192), (650, 1180), (633, 1160), (631, 1130)), A([0, .03, .06, .08, .125, .15, .152, .13, .10, .06, .03]))
zs = np.r_[np.linspace(TOP[0, 2], TOP[0, 2] + .05, 14)[:-1], np.linspace(TOP[0, 2] + .05, TOP[-1, 2] - .04, 44)[:-1], np.linspace(TOP[-1, 2] - .04, TOP[-1, 2], 14)]
from scipy.interpolate import PchipInterpolator
at = lambda P: PchipInterpolator(np.maximum.accumulate(P[:, 2] + np.arange(len(P)) * 1e-7), P[:, 1])(np.clip(zs, P[0, 2], P[-1, 2]))
hi, lo = at(TOP), at(LOWER)
hi = hi - np.interp(zs, [.15, .30, .60, .66], [0, .004, .005, 0])
WIDE = PchipInterpolator([-.01, .004, .02, .05, .10, .20, .32, .42, .52, .60, .645, .668, .682], [.012, .040, .062, .086, .108, .128, .141, .146, .140, .123, .099, .064, .012])
w_ = WIDE(zs)


def seat_side(k, z, y):
    """How far out the seat's side is at a height: a round shoulder over a side that leans in below."""
    pass


a = np.linspace(-np.pi / 2, np.pi / 2, 34)
rows = []
for z, h, l, w in zip(zs, hi, lo, w_):
    c, s = np.cos(a), np.sin(a)
    m, r = l + (h - l) * .46, (h - l)
    y = np.where(s > 0, m + (h - m) * np.abs(s) ** (2 / 2.25), m - (m - l) * np.abs(s) ** (2 / 6.0))
    x = w * np.where(s > 0, np.abs(c) ** (2 / 2.25), (1 - .13 * np.abs(s)) * np.abs(c) ** (2 / 7.0))
    rows.append(np.c_[x, y, np.full(len(a), z)])
SEAT = np.stack(rows)
H.put("body", "seat", face(grid(SEAT), (3, 1.2, .3)), mirror=True)
# Its seams, two threads beside each other: traced in the side picture and laid on the nearest place of the seat.
from scipy.spatial import cKDTree
fine = np.stack([np.stack([np.interp(np.linspace(0, len(a) - 1, 200), np.arange(len(a)), SEAT[i, :, k]) for k in range(3)], 1) for i in range(len(zs))])
fine = np.stack([np.stack([np.interp(np.linspace(0, len(zs) - 1, 420), np.arange(len(zs)), fine[:, j, k]) for k in range(3)], 1) for j in range(200)], 1)
cam = CAMS["right"]
see, dep = cam.project(fine.reshape(-1, 3))
out_n = grid(fine)[1]
out_n = out_n * np.where((out_n * (fine.reshape(-1, 3) - [0, .6, .3])).sum(1).mean() > 0, 1, -1)
look = (out_n * (cam.place - fine.reshape(-1, 3))).sum(1) > 0
tree = cKDTree(see[look])


def on_seat(px, n=60):
    p = even(PIX(*px), n)
    i = tree.query(p, k=6)[1]
    P, N = fine.reshape(-1, 3)[look][i].mean(1), nrm(out_n[look][i].mean(1))
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(P, 1.5, axis=0, mode="nearest"), N


for px in (((1118, 1082), (1180, 1125), (1260, 1150), (1400, 1160), (1540, 1150), (1640, 1148), (1712, 1180), (1780, 1268), (1815, 1370), (1800, 1436)), ((688, 1022), (830, 1055), (960, 1090), (1060, 1120), (1120, 1170), (1160, 1222), (1190, 1268))):
    P, N = on_seat(px)
    side_ = nrm(np.cross(N, np.gradient(P, axis=0)))
    H.put("body", "groove", face(grid(np.stack([P + side_ * s + N * .0005 for s in (-.0011, .0011)], 1)), (3, 1, .3)), mirror=True)
    for s in (-.0042, .0042): H.put("body", "thread", face(grid(np.stack([P + side_ * (s + t) + N * .0007 for t in (-.0006, .0006)], 1)), (3, 1, .3)), mirror=True)
ok = (zs > .040) & (zs < .635)
base = sg.Polygon(np.vstack([np.c_[w_ * .93, zs][ok], np.c_[-w_ * .93, zs][ok][::-1]])).buffer(-.004)
drop = lambda q, h: np.c_[q[:, 0], np.interp(q[:, 1], zs, lo) + np.reshape(h, -1) + .001, q[:, 1]]
H.put("body", "black", plate(base, drop, .034, .001, 1, .03))

# ---------------------------------------------------------------- grab rail
R = lambda px, x: side([px], x)[0]
half = [R((915, 1264), .136), R((880, 1236), .144), R((840, 1190), .1475), R((795, 1147), .1475), R((740, 1122), .1435), R((680, 1108), .134), R((610, 1096), .117), R((560, 1086), .096), R((524, 1076), .066), R((512, 1070), .040), R((510, 1069), 0)]
P = np.vstack([half, (A(half[:-1]) * [-1, 1, 1])[::-1]])
H.put("body", "chrome", tube(P, .0098, 12, steps=70))
for s in (1,):
    H.put("body", "chrome", bar(A([R((556, 1098), .052), R((570, 1140), .056), R((595, 1185), .060), R((625, 1218), .062), R((660, 1226), .063)]), oval(.0125, .0035, 10, 3), up=(0, 1, 1)), mirror=True)
    H.put("body", "black", bolt(R((663, 1220), .063), [0, 1, .3], .006, .006), bolt(R((915, 1262), .136) + [.004, .004, 0], [.4, 1, 0], .006, .006), mirror=True)

# ---------------------------------------------------------------- lamps
def clear(skin, loop, finish, **k):
    """A clear lens let into the paint, and the bowls under it."""
    glass, bowls = skin.lamp(loop.buffer(-.0016), .0022, .0050, **k)
    H.put("body", "lens", glass, mirror=True)
    H.put("body", finish, bowls, mirror=True)


clear(SHIELD, TURN, "turn-fr", pitch=(.016, .030), bowl=.8, h=.006)
clear(FLANK, SIGNAL, "turn-rr", pitch=(.016, .020), bowl=.8, h=.006)
H.put("body", "gloss", SHIELD.cut(TURN.buffer(.004), gap=0, inset=.007, radius=.0005, depth=.001, cell=.03, step=.02), FLANK.cut(SIGNAL.buffer(.004), gap=0, inset=.007, radius=.0005, depth=.001, cell=.03, step=.02), mirror=True)
# Bars in the front lamp, and ribs in the rear one, a little under the lens.
tb = A(affinity.rotate(TURN, 0).exterior.coords)
# The tail lamp stands out of the deck. Its half widths are measured at its four corners, its ends in the side picture.
along = DECK.on(np.c_[0 * np.linspace(0, 1, 40), np.interp(np.linspace(0, 1, 40), [0, 1], [.70, .60]), np.linspace(.66, .862, 40)])[:, 0]
u_at = lambda z: np.interp(z, DECK.S.P.reshape(*DECK.S.shape, 3)[:, 0, 2], DECK.F.pu)
outline = [(.7155, 0), (.7165, .026), (.7205, .042), (.7290, .0530), (.7420, .0568), (.7600, .0548), (.7850, .0490), (.8100, .0425), (.8300, .0368), (.8400, .0315), (.8460, .0225), (.8485, .0110), (.8490, 0)]
# The flat map is not as wide as the tail where it narrows, so the outline goes on by its places in space.
mid_y = lambda z: np.interp(z, DECK.S.P.reshape(*DECK.S.shape, 3)[:, 0, 2], DECK.S.P.reshape(*DECK.S.shape, 3)[:, 0, 1])
half = DECK.on(np.array([(x, mid_y(z) - 1.2 * x * x, z) for z, x in even(A(outline), 80)]))
half[[0, -1], 1] = 0
lamp = DECK.over(sg.Polygon(half).buffer(0)).buffer(.001)
# The deck goes on under this lamp, so its bowls stay above the paint.
H.put("body", "cover", DECK.slab(lamp.difference(lamp.buffer(-.0050)), .020, .0115, .0022, .008, 3))
inner_ = affinity.translate(lamp.buffer(-.0230), .008, 0)
H.put("body", "lens", DECK.slab(lamp.buffer(-.0046), .0022, -.0056, .0010, .010, 1))
over_lens = lambda q, z: DECK.spread(q, np.reshape(z, (-1, 1)) + .0056)
H.put("body", "cover", DECK.slab(lamp.buffer(-.0010), .0010, .0002, 0, .02, 1))          # so that no paint shines through between the rows of bowls
H.put("body", "tail", reflector(lamp.buffer(-.0050).difference(inner_), over_lens, .0042, (.010, .010), (1, 0), bowl=.7, h=.005))
H.put("body", "brake", reflector(inner_, over_lens, .0044, (.012, .014), (1, 0), bowl=.9, h=.005))
H.put("body", "reflector", plate(sg.box(-.045, -.010, .045, .010).buffer(.003), lambda q, h: np.c_[q[:, 0], .4535 + q[:, 1], .872 - .10 * q[:, 1] + np.reshape(h, -1)], .008, .0015, 2))

# ---------------------------------------------------------------- nose plate, badges, key, hook
half = SHIELD.seen("quarter", PIX((1098, 478), (1090, 482), (1075, 505), (1046, 545), (1020, 583), (1000, 603), (980, 617), (962, 626)), True)
half = np.vstack([[SHIELD.F.pu[-1] - .001, 0], [SHIELD.F.pu[-1] - .001, half[0, 1]], half, [half[-1, 0] - .0015, 0]])
nose = SHIELD.over(sg.Polygon(half).buffer(0)).buffer(-.004).buffer(.004)
H.put("body", "gloss", SHIELD.slab(nose, .010, .002, .0022, .010, 3))
rim_ = nose.difference(nose.buffer(-.0045))
rim_ = max(rim_.geoms, key=lambda g: g.area) if hasattr(rim_, "geoms") else rim_
u0, u1 = nose.bounds[0], nose.bounds[2]
for i in range(3):
    c = u0 + .014 + .010 * i
    H.put("body", "groove", SHIELD.slab(sg.LineString([(c + .010 * (t / .02) ** 2, t) for t in np.linspace(-.016 - .004 * i, .016 + .004 * i, 9)]).buffer(.0011), .0004, -.0084, 0, .02, 1))
# The name as a picture: letters of 1 cm break up from 2 m on as meshes.
NAME = (.0760, .0150)
H.setdefault(("body", "print"), []).append(printed.patch(lambda q, h: SHIELD.spread(np.c_[u1 - .034 + q[:, 1], -q[:, 0]], np.reshape(h, (-1, 1)) + .0084), NAME))
half = np.vstack([SHIELD.on(MARK["badge_low"][None].repeat(2, 0) + [[0, 0, 0], [0, .001, 0]])[:1] * [1, 0], SHIELD.seen("quarter", PIX((953.5, 779), (936, 785)), True), SHIELD.on(A([[0, .653, -.549], [0, .654, -.548]]))[:1] * [1, 0]])
H.put("body", "chrome", SHIELD.slab(SHIELD.over(sg.Polygon(half).buffer(0)), .0055, .0005, .0016, .008, 2))
flat = lambda *px: FLANK.seen("right", PIX(*px))
badge = [((525, 1548), (478, 1533), (463, 1552), (497, 1563)), ((474, 1543), (500, 1551)), ((525, 1548), (520, 1572), (556, 1561), (613, 1576), (603, 1597), (553, 1583), (560, 1564)), ((612, 1587), (645, 1596), (641, 1605), (606, 1597), (601, 1606), (637, 1614)),
         ((655, 1600), (682, 1607), (675, 1623), (649, 1615), (655, 1600)), ((692, 1611), (716, 1617), (709, 1633), (685, 1626), (692, 1611))]
strokes = [sg.LineString(flat(*b)).buffer(.0017 if i < 3 else .0013, cap_style="flat", join_style="mitre") for i, b in enumerate(badge)]
text = shapely.unary_union(strokes[:3]), *strokes[3:]
way = nrm(np.diff(flat((463, 1552), (709, 1633)), axis=0)[0])
c = flat((590, 1583))[0]
M_ = np.eye(2) - 2 * np.outer(way, way)
for p in text:
    m = FLANK.raised(p, .0022, .0, .0005, .02, 1)
    H.put("body", "alloy", m)
    # On the left it must read forwards again: turned about its own middle, then across.
    q = affinity.affine_transform(p, [M_[0, 0], M_[0, 1], M_[1, 0], M_[1, 1], *(c - M_ @ c)])
    v, n, f = FLANK.raised(q, .0022, .0, .0005, .02, 1)
    H.put("body", "alloy", (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))
for p in word("VINFAST", .0085, .85, .19): H.put("body", "chrome", DECK.slab(affinity.translate(affinity.affine_transform(p, [0, -1, 1, 0, 0, 0]), u_at(.700), 0), .0016, 0, .0003, .01, 1))
k = seen_loop(INNER, "right", (2342, 1087), (2368, 1076), (2383, 1085), (2383, 1130), (2372, 1165), (2357, 1172), (2342, 1150), r=.002)
H.put("body", "metal", INNER.raised(k, .005, .001, .0015, .01))
H.put("body", "black", INNER.raised(sg.Point(k.centroid.coords[0]).buffer(.0085, 6), .007, .001, .001, .01))
H.put("body", "black", bar(side(PIX((2325, 1236), (2305, 1231), (2287, 1212), (2276, 1185), (2278, 1168), (2285, 1163))), oval(.007, .0035, 8, 3), up=(0, 0, 1)))

# ---------------------------------------------------------------- footrests folded into their pockets
H.put("body", "black", FLANK.cut(POCKET.buffer(.003), gap=0, inset=.020, radius=.001, depth=.002, cell=.02, step=.01), mirror=True)
rest = seen_loop(FLANK, "right", (1283, 1764), (1325, 1778), (1451, 1815), (1456, 1848), (1523, 1864), (1516, 1890), (1451, 1876), (1376, 1848), (1292, 1797), r=.0015)
H.put("body", "alloy", FLANK.raised(rest, .018, .013, .004, .008, 3), mirror=True)

# ---------------------------------------------------------------- the motor in the rear wheel
HUB = A([0, .2334, .64])
wheel_at = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + HUB, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
for flip in (False, True):
    H.put("wheel-r", "rim", wheel_at(ring_([(.1375, .018), (.1365, .0335), (.133, .036), (.124, .0365), (.118, .0405), (.080, .046), (.045, .050), (.044, .0001)], 64, False), flip))
    for k in range(10):
        a_ = 2 * np.pi * k / 10
        rot = lambda q: np.c_[q[:, 0] * np.cos(a_) - q[:, 1] * np.sin(a_), q[:, 0] * np.sin(a_) + q[:, 1] * np.cos(a_)]
        for s in (-.0075, .0075): H.put("wheel-r", "rim", wheel_at(plate(sg.LineString([(.052, s * .8), (.119, s)]).buffer(.0020, 2), lambda q, h: np.c_[np.interp(q[:, 0], [.05, .12], [.0525, .0425]) + np.reshape(h, -1), rot(q)], .008, .0006, 1), flip))
        c = A([np.cos(a_ + .31), np.sin(a_ + .31)]) * .1275
        H.put("wheel-r", "metal", wheel_at(bolt([.0365, *c], [1, 0, 0], .0042, .003), flip))
H.put("wheel-r", "rim", wheel_at(ring_(rim_profile())))
H.put("wheel-r", "rubber", wheel_at(tyre(90, 90, 12, .057, around=88)))
H.put("wheel-r", "groove", wheel_at(grooves(90, 90, 12, CUTS, 20, turn=-1)))

# ---------------------------------------------------------------- covers of the rear arm, which rides with the wheel
o = side(PIX((547, 2063), (566, 2003), (618, 1959), (679, 1940), (757, 1929), (887, 1900), (1017, 1873), (1095, 1866), (1164, 1873), (1225, 1899), (1277, 1946), (1337, 2007), (1372, 2050), (1355, 2107), (1311, 2117), (1129, 2126), (1069, 2107), (973, 2102), (895, 2128), (835, 2163), (774, 2206), (705, 2219), (635, 2202), (583, 2159), (553, 2115)), .15)
cover = panels.rnd(sg.Polygon(even(np.vstack([yz(o), yz(o)[:1]]), 90)).buffer(0), .004)
out_x = lambda q: np.interp(q[:, 0], [.26, .32, .55, .64, .70], [.150, .158, .1575, .1585, .1585])
H.put("arm", "black", plate(cover.simplify(.0004), lambda q, h: np.c_[out_x(q) + np.reshape(h, -1), q[:, 1], q[:, 0]], .062, .016, 4, .030), mirror=True)
cap = A([.1585, .2334, .64])
H.put("arm", "alloy", lathe(cap, cap + [1, 0, 0], [(-.004, .0600), (.004, .0598), (.0078, .0570), (.0085, .0520), (.0080, .0385), (.0058, .0355), (.0058, .0285), (.0078, .0265), (.0080, .0001)], 40), mirror=True)
v_ = sg.Polygon([(0, -.017), (.0145, .014), (.0105, .0135), (0, -.010), (-.0105, .0135), (-.0145, .014)])
H.put("arm", "metal", plate(v_, lambda q, h: np.c_[np.full(len(q), cap[0] + .0092) + np.reshape(h, -1), .2334 + q[:, 1], .64 - q[:, 0]], .0014, .0004, 1), mirror=True)
H.put("arm", "groove", lathe(cap + [-.003, 0, 0], cap + [1, 0, 0], [(0, .0612), (.0012, .0612), (.0012, .0590)], 40), mirror=True)
for y0 in (0, .011, .022):
    q = side(PIX((900, 2010 + y0 * 900), (1110, 2090 + y0 * 500)), .158)
    H.put("arm", "groove", tube(np.c_[out_x(yz(q)) + .0002, q[:, 1:]], .0012, 5), mirror=True)
H.put("arm", "metal", tube([[-.10, .2334, .64], [.10, .2334, .64]], .009, 8))
# Springs, from the frame down to the arm.
a, b = R((783, 1735), .112), R((735, 1935), .112)
d = nrm(b - a)
H.put("arm", "black", spring(a + d * .012, b - d * .004, 6.5, .0205, .0040, 14, 5), lathe(a, b, [(.0, .0001), (.0, .015), (.010, .022), (.014, .022), (.015, .008)], 14), lathe(b, a, [(-.03, .010), (0, .012), (.003, .022), (.006, .022), (.007, .011), (.045, .011), (.046, .001)], 14), mirror=True)
H.put("arm", "metal", tube([a, b], .0055, 8), mirror=True)

# ---------------------------------------------------------------- rear fender and plate holder
Q = lambda *px, x=0.0: side(PIX(*px), x)
cap_ = limb(np.vstack([[0, .515, .70], Q((420, 1610))[0], Q((330, 1612))[0], Q((292, 1606))[0]]), [(.090, .014), (.092, .018), (.078, .020), (.050, .016)], 3)
arm_ = limb(Q((365, 1640), (360, 1720), (332, 1810), (292, 1900), (263, 1968)), [(.052, .028), (.050, .023), (.046, .019), (.040, .015), (.034, .009)], 3.2, up=(1, 0, 0)[::-1])
v, n, f = skinned(melt([cap_, arm_], .008), [0, .26, .66], [.11, .56, .95], CELL)
H.put("body", "holder", (v, n, f))
MID = np.mean([MARK[f"plate_{w}_{c}"] for w in ("white", "yellow", "green") for c in ("TL", "TR", "BL", "BR")], 0) * [0, 1, 1]
hi_, lo_ = (np.mean([MARK[f"plate_{w}_{c}{s}"] for w in ("white", "yellow", "green") for s in "LR"], 0) for c in "TB")
up = nrm((hi_ - lo_) * [0, 1, 1])
back = nrm(np.cross([1, 0, 0], up))
back = back if back[2] > 0 else -back
H.put("body", "black", plate(sg.box(-.092, -.067, .092, .067).buffer(.004), lambda q, h: MID + np.c_[q[:, 0], 0 * q] + q[:, 1:2] * up + (np.reshape(h, (-1, 1)) - .004) * back, .004, .001, 1), tube([MID - back * .012, Q((300, 1850))[0]], .02, 8))

# ---------------------------------------------------------------- stands
sys.path.insert(0, str(HERE))
LEAN = 0.14
c = CAMS["yellow"]
hub_px, toe_px = A([873, 860 + 715 / 3.947]) * 0 + [741.4, 1041.2], A([648, 1184.0])
P0 = side([(1690, 2014)], -.150, "left")[0]
d, upward = c.sight([toe_px])[0], A([np.sin(LEAN), np.cos(LEAN), 0])
toe = c.place + d * (-(c.place @ upward) / (d @ upward))
length = np.linalg.norm(toe - P0) - .010          # the foot is a plate, and its middle stands so much over the ground
rest_way = nrm(A([-.03, .02, 1.0]))
free_way = nrm(toe - P0)
turn_axis, turn = nrm(np.cross(rest_way, free_way)), float(np.arccos(rest_way @ free_way))
S1 = P0 + rest_way * length
bent = lerp(P0, S1, .55) + [-.004, -.006, 0]
H.put("stand", "black", tube(line(P0 + [-.004, 0, 0], bent, S1, n=14), .0085, 8), bar(np.stack([S1 + [-.002, .004, -.030], S1 + [0, 0, .012]]), oval(.004, .013, 8, 4), up=(0, 1, 0)), tube(line(lerp(P0, S1, .66) + [-.008, .006, 0], lerp(P0, S1, .85) + [-.032, .012, 0], S1 + [-.030, .010, .004], S1 + [0, .003, .010], n=14), .0035, 6), lathe(P0 + [.012, 0, 0], P0 + [-.012, 0, 0], [(0, .016), (.022, .016), (.024, .013)], 14))
H.put("stand", "metal", bolt(P0 + [-.012, 0, 0], [-1, 0, 0], .0095, .005), spring(P0 + [-.013, .024, .0], P0 + rest_way * .085 + [-.013, .010, 0], 14, .0062, .0014, 8, 4))
bay = sg.Polygon(yz(side(PIX((1622, 2050), (1640, 1960), (1690, 1938), (1760, 1948), (1840, 1968), (2085, 1970), (2060, 2040), (1990, 2062), (1650, 2062)), -.15, "left"))).buffer(-.002).buffer(.002)
H.put("body", "groove", plate(bay, lambda q, h: np.c_[-(np.interp(q[:, 1], [.16, .225, .26], [.168, .187, .192]) + .0012) - np.reshape(h, -1), q[:, 1], q[:, 0]], .0005, 0, 1, .02))
x = .105
legs = [Q((1352, 2143), x=x)[0], Q((1150, 2172), x=x)[0], Q((935, 2212), x=x)[0], Q((915, 2240), x=x + .01)[0]]
H.put("body", "black", tube(line(*legs, n=12), .010, 8), bar(A([Q((960, 2215), x=x + .012)[0], Q((905, 2250), x=x + .012)[0]]), oval(.012, .007, 8, 4), up=(1, 0, 0)), mirror=True)
H.put("body", "black", tube([Q((1150, 2172), x=-x)[0], Q((1150, 2172), x=x)[0]], .009, 8), tube([Q((1352, 2143), x=-.13)[0], Q((1352, 2143), x=.13)[0]], .011, 8))
H.put("body", "metal", bolt(Q((1352, 2143), x=.128)[0], [1, 0, 0], .0095, .005), spring(Q((1175, 2150), x=.118)[0], Q((1270, 2125), x=.118)[0], 11, .0085, .0018, 8, 4), mirror=True)
k_ = lambda px, x_: side([px], x_, "left")[0]
H.put("body", "black", tube(line(k_((2400, 2085), -.115), k_((2425, 2010), -.150), k_((2480, 1915), -.182), k_((2496, 1895), -.186), k_((2500, 1893), -.225), n=18), .0068, 8))

# ---------------------------------------------------------------- what the eye meets through the openings
near_ = FLANK.on(A([[0.1, .60, .70], [.1, .601, .70]]))[0, 0]          # not round the tail, where it would come out of the deck
dark = FLANK.cut(full(FLANK).buffer(-.004).intersection(sg.box(-1, -1, near_, 9)), gap=0, inset=.014, radius=.0005, depth=.001, cell=.05, step=.03)
H.put("body", "black", (dark[0], -dark[1], dark[2][:, ::-1]), mirror=True)
A_ = even(np.vstack([MARK["belly_frontR"], arch_f[::-1]]), 40) + [-.004, 0, .004]
s_ = np.linspace(-1, 1, 15)
deep = np.interp(A_[:, 1], [.24, .36, .50, .57], [.02, .075, .15, .19])
G = np.stack([np.c_[A_[:, 0] * s, A_[:, 1] + (1 - s * s) * .02 * (A_[:, 1] > .5), A_[:, 2] + deep * (1 - np.abs(s) ** 3)] for s in s_], 1)
H.put("body", "black", face(grid(G), (0, .35, -2)))
G = np.stack([np.c_[A_[:1, 0] * s, A_[:1, 1], A_[:1, 2] + deep[0] * (1 - np.abs(s) ** 3)] for s in s_], 1)[0]
low = BELLY.S.P.reshape(*BELLY.S.shape, 3)[0]
low = even(np.vstack([low[:, :], (low * [-1, 1, 1])[::-1]]), 15)
H.put("body", "black", face(grid(np.stack([G[::-1], low])), (0, .1, -2)))
bulk = [plate(sg.Polygon([(.10, .23), (.26, .235), (.33, .36), (.40, .42), (.40, .64), (.10, .57)]), lambda q, h: np.c_[.105 * np.ones(len(q)) + np.reshape(h, -1), q[:, 1], q[:, 0]], .21, .002, 1)]
H.put("body", "black", *bulk)

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "rest.pkl", "wb"))
    json.dump(dict(stand=dict(pivot=P0.tolist(), axis=turn_axis.tolist(), angle=turn, foot=toe.tolist(), lean=LEAN), plate=dict(center=(MID + back * .003).tolist(), tilt=-float(np.arctan2(back[1], back[2]))), arm=side(PIX((1330, 2040),), 0)[0].tolist()), open(WORK / "rest.json", "w"), indent=1)
    print(open(WORK / "rest.json").read().replace("\n", " "))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for name in ("head", "body"):
        for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): H.setdefault(k, []).extend(v)
    for v in asked("right", "quarter", "yellow", "green"): sketch(H, v, WORK / f"s_{v}.jpg", crop=dict(quarter=(550, 0, 1850, 1780), yellow=(420, 40, 1620, 1420), green=(380, 160, 1480, 1380), cover=(2300, 1450, 4300, 3350), left=(100, 100, 3300, 2400), right=(100, 100, 3500, 2500), white=(480, 100, 1600, 1400)).get(v))
