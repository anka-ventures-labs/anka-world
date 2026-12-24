"""Everything else that hangs on the frame: seat, rail, lamps, badges, footrests, motor wheel, covers, springs, plate holder, stands."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from shapely import affinity

from body import B6, BAND, FOOT, BAND_FRONT, BOX, DECK, FLANK, INNER, PAINT_ON, POCKET, SHIELD, SIGNAL, TURN, PIX, BAY_ON, arch_, full, line, seen_loop
from head import CUTS, FLANGE, WELL, ring_, rim_profile, wheels
from vehicles import panels, printed
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval
from vehicles.twowheel import bar, bolt, grooves, lathe, limb, melt, plate, reflector, skinned, spring, tube, tyre, word

H = Heap()
CELL = float(os.environ.get("CELL", 0.0042))
yz = lambda P: P[:, [2, 1]]
R = lambda px, x: side([px], x)[0]
Q = lambda *px, x=0.0: side(PIX(*px), x)

# ---------------------------------------------------------------- seat: sections along the bike, as high as the side drawing and as wide as the pictures say
TOP = np.vstack([Q((2663, 1625), (2655, 1580), (2620, 1515), (2580, 1447), (2540, 1398), (2500, 1370), (2450, 1352), (2400, 1348), (2200, 1362), (2000, 1377), (1800, 1384), (1690, 1380), (1640, 1364), (1600, 1345), (1520, 1330), (1150, 1298)), [[0, .807, .600], [0, .8135, .650], [0, .8130, .690], [0, .8060, .705], [0, .7900, .7170], [0, .7680, .7270]]])
LOWER = Q((2663, 1632), (2655, 1665), (2640, 1700), (2610, 1765), (2580, 1828), (2400, 1752), (2200, 1668), (2000, 1617), (1800, 1570), (1600, 1527), (1400, 1494), (1230, 1467), (1050, 1442), (710, 1397), (652, 1389), (650, 1375))
# Towards its round nose everything runs with the root of the way from there: so it closes without a point.
Z0 = TOP[0, 2]
root = lambda z: np.sqrt(np.clip(np.asarray(z) - Z0, 0, None))
zs = Z0 + np.r_[np.linspace(0, .30, 24)[:-1] ** 2, np.linspace(.09, TOP[-1, 2] - .05 - Z0, 42)[:-1], np.linspace(TOP[-1, 2] - .05 - Z0, TOP[-1, 2] - Z0, 14)]
at = lambda P: PchipInterpolator(np.maximum.accumulate(root(P[:, 2]) + np.arange(len(P)) * 1e-7), P[:, 1])(np.clip(root(zs), 0, root(P[-1, 2])))
hi, lo = at(TOP), at(LOWER)
hi[0] = lo[0] = (hi[0] + lo[0]) / 2
wide_ = A([(Z0, 0), (-.026, .046), (-.012, .076), (.010, .101), (.040, .118), (.0735, .1290), (.120, .1420), (.200, .1610), (.300, .1810), (.400, .1930), (.500, .1910), (.580, .1730), (.640, .1470), (.690, .1100), (.712, .0800), (.7275, .0150)])
w_ = PchipInterpolator(root(wide_[:, 0]), wide_[:, 1])(root(zs))
w_[0] = .0004
a = np.linspace(-np.pi / 2, np.pi / 2, 34)
rows = []
for z, h, l, w in zip(zs, hi, lo, w_):
    c, s = np.cos(a), np.sin(a)
    m = l + (h - l) * .40
    y = np.where(s > 0, m + (h - m) * np.abs(s) ** (2 / 2.35), m - (m - l) * np.abs(s) ** (2 / 6.0))
    lean = np.interp(z, [0, .1, .4, .7], [.10, .06, .03, .10])
    x = w * np.where(s > 0, np.abs(c) ** (2 / 2.35), (1 - lean * np.abs(s)) * np.abs(c) ** (2 / 7.0))
    rows.append(np.c_[x, y, np.full(len(a), z)])
SEAT = np.stack(rows)
H.put("body", "seat", face(grid(SEAT), (3, 1.2, .3)), mirror=True)
# Its seams, two threads beside each other: traced in the picture of the cream one and laid on the nearest place of the seat.
fine = np.stack([np.stack([np.interp(np.linspace(0, len(a) - 1, 200), np.arange(len(a)), SEAT[i, :, k]) for k in range(3)], 1) for i in range(len(zs))])
fine = np.stack([np.stack([np.interp(np.linspace(0, len(zs) - 1, 420), np.arange(len(zs)), fine[:, j, k]) for k in range(3)], 1) for j in range(200)], 1)
cam, eye_ = CAMS["cream"], CAMS["cream"].place * [-1, 1, 1]
see = cam.project(fine.reshape(-1, 3) * [-1, 1, 1])[0]
out_n = grid(fine)[1]
out_n = out_n * np.where((out_n * (fine.reshape(-1, 3) - [0, .6, .3])).sum(1).mean() > 0, 1, -1)
look = (out_n * (eye_ - fine.reshape(-1, 3))).sum(1) > 0
tree, space = cKDTree(see[look]), cKDTree(fine.reshape(-1, 3))


def on_seat(px, n=60):
    i = tree.query(even(PIX(*px), n), k=6)[1]
    P, N = fine.reshape(-1, 3)[look][i].mean(1), nrm(out_n[look][i].mean(1))
    P = gaussian_filter1d(P, 1.5, axis=0, mode="nearest")
    e = space.query(P)[1]                 # smoothing cuts corners: back out onto the seat
    return P + N * ((fine.reshape(-1, 3)[e] - P) * N).sum(1)[:, None], N


for px in (((840, 678), (820, 648), (800, 620), (794, 592), (802, 560), (820, 537), (842, 527), (880, 529), (960, 539), (1040, 542), (1096, 535), (1120, 526)), ((1152, 577), (1168, 557), (1184, 538), (1200, 529), (1248, 522), (1296, 511), (1318, 498))):
    P, N = on_seat(px)
    side_ = nrm(np.cross(N, np.gradient(P, axis=0)))
    H.put("body", "groove", face(grid(np.stack([P + side_ * s + N * .0011 for s in (-.0011, .0011)], 1)), (3, 1, .3)), mirror=True)
    for s in (-.0042, .0042): H.put("body", "thread", face(grid(np.stack([P + side_ * (s + t) + N * .0016 for t in (-.0006, .0006)], 1)), (3, 1, .3)), mirror=True)
ok = (zs > .072) & (zs < .715)
base = sg.Polygon(np.vstack([np.c_[w_ * .95, zs][ok], np.c_[-w_ * .95, zs][ok][::-1]])).buffer(-.004)
drop = lambda q, h: np.c_[q[:, 0], np.interp(q[:, 1], zs, lo) + np.reshape(h, -1) + .001, q[:, 1]]
H.put("body", "black", plate(base, drop, .022, .001, 1, .03))

# ---------------------------------------------------------------- grab rail: one tube from foot to foot, and two flat stays under its back
half = [R((1215, 1506), .150), R((1180, 1507), .156), R((1130, 1495), .164), R((1085, 1472), .169), R((1045, 1435), .172), R((1015, 1395), .173), R((985, 1355), .173), R((945, 1320), .172), R((900, 1293), .170), R((850, 1276), .165), R((740, 1252), .148), R((680, 1240), .130), R((645, 1233), .106), R((626, 1229), .070), R((622, 1229), 0)]
P = np.vstack([half, (A(half[:-1]) * [-1, 1, 1])[::-1]])
H.put("body", "chrome", tube(P, .0098, 12, steps=76))
H.put("body", "chrome", bar(A([R((622, 1240), .052), R((612, 1300), .054), R((616, 1360), .056), R((636, 1420), .057), R((668, 1458), .058), R((690, 1470), .058)]), oval(.0140, .0045, 10, 3), up=(0, 1, 1)), mirror=True)
H.put("body", "black", bolt(R((700, 1470), .058), [0, 1, .3], .008, .010), plate(sg.box(-.022, -.012, .022, .012).buffer(.004), lambda q, h: R((1195, 1512), .150) + np.c_[q[:, 1], np.reshape(h, -1) - .010, -q[:, 0]], .014, .003, 1), mirror=True)
H.put("body", "metal", bolt(R((1190, 1495), .152), [.1, 1, 0], .0065, .005), bolt(R((797, 1270), .1590) + [.009, 0, 0], [1, 0, 0], .0050, .002), mirror=True)


# ---------------------------------------------------------------- lamps
def clear(skin, loop, finish, **k):
    """A clear lens let into the paint, and the bowls under it."""
    glass, bowls = skin.lamp(loop.buffer(-.0016), .0016, .0070, **k)
    H.put("body", "lens", glass, mirror=True)
    H.put("body", finish, bowls, mirror=True)


clear(SHIELD, TURN, "turn-fr", pitch=(.0165, .030), bowl=.9, h=.005)
clear(FLANK, SIGNAL, "turn-rr", pitch=(.0055, .030), bowl=.8, h=.004)
H.put("body", "gloss", SHIELD.cut(TURN.buffer(.004), gap=0, inset=.0095, radius=.0005, depth=.001, cell=.03, step=.02), FLANK.cut(SIGNAL.buffer(.004), gap=0, inset=.0150, radius=.0005, depth=.001, cell=.02, step=.01), mirror=True)
# The tail lamp stands 11 mm out of the deck. Its ends come from the side drawing, its widths from the picture from behind.
mid_ = DECK.S.P.reshape(*DECK.S.shape, 3)[:, 0]
mid_y = lambda z: np.interp(z, mid_[:, 2], mid_[:, 1])
outline = [(.7420, 0), (.7425, .024), (.7470, .0385), (.7560, .0455), (.7700, .0465), (.8000, .0430), (.8300, .0375), (.8490, .0335), (.8600, .0280), (.8655, .0160), (.8670, 0)]
half = DECK.on(np.array([(x, mid_y(z) - 1.2 * x * x, z) for z, x in even(A(outline), 80)]))
half[[0, -1], 1] = 0
lamp = DECK.over(sg.Polygon(half).buffer(0)).buffer(.001)
H.put("body", "cover", DECK.slab(lamp.difference(lamp.buffer(-.0048)), .020, .0085, .0016, .008, 3))
inner_ = affinity.scale(lamp.buffer(-.0170), .92, .92).buffer(-.004).buffer(.004)
H.put("body", "lens", DECK.slab(lamp.buffer(-.0042), .0022, -.0084, .0010, .010, 1))
over_lens = lambda q, z: DECK.spread(q, np.reshape(z, (-1, 1)) + .0084)
H.put("body", "tail", reflector(lamp.buffer(-.0046).difference(inner_), over_lens, .0062, (.010, .010), (1, 0), bowl=.7, h=.005))
H.put("body", "brake", reflector(inner_, over_lens, .0066, (.012, .014), (1, 0), bowl=.9, h=.005))


# ---------------------------------------------------------------- plate at the shield's top with its three slots, badges, key, hook
def fr(*xy):
    """Places on the shield that the drawing from the front has at (x, y)."""
    p = A(xy, float)
    return SHIELD.seen("d_front", CAMS["d_front"].project(np.c_[p, np.full(len(p), -.5)])[0])


def middle(*xy):
    """A shape across the middle, from its right half."""
    q = fr(*[(max(x, .0004), y) for x, y in xy])
    q[A([x for x, _ in xy]) == 0, 1] = 0
    return SHIELD.over(sg.Polygon(q).buffer(0))


u_top = SHIELD.F.pu[-1] - .0008
half = fr((.0655, .9150), (.0610, .8980), (.0530, .8700), (.0465, .8500), (.0410, .8330), (.0350, .8210), (.0260, .8110), (.0140, .8055), (.0004, .8042))
half = np.vstack([[u_top, 0], [u_top, half[0, 1] + .001], half, [half[-1, 0], 0]])
nose = SHIELD.over(sg.Polygon(half).buffer(0)).buffer(-.003).buffer(.003)
H.put("body", "gloss", SHIELD.slab(nose, .010, .002, .0022, .010, 3))
for t, b, w in ((.8610, .8535, .0400), (.8475, .8405, .0350), (.8345, .8280, .0280)):
    H.put("body", "groove", SHIELD.slab(middle((0, t), (w * .6, t - .0022), (w, t - .0060), (w - .0040, b - .0060), (w * .5, b - .0018), (0, b)).buffer(-.0008).buffer(.0008), .0004, -.0084, 0, .02, 1))
u_word = fr((.0004, .8975))[0, 0]
# The name as a picture: letters of 1 cm break up from 2 m on as meshes.
NAME = (.0900, .0170)
H.setdefault(("body", "print"), []).append(printed.patch(lambda q, h: SHIELD.spread(np.c_[u_word + q[:, 1], -q[:, 0]], np.reshape(h, (-1, 1)) + .0084), NAME))
H.put("body", "chrome", SHIELD.slab(middle((0, .6145), (.0060, .6205), (.0465, .6900), (.0445, .6925), (.0365, .6885), (.0040, .6510), (0, .6490)), .0055, .0005, .0016, .008, 2))

# The lettering on the flank and its dots: outlines from VinFast's leaflet, laid where the pictures of either side show them.
LOGO = json.loads((MEASURED / "logo.json").read_text())
FIT = {False: dict(evo=(((43, 77), (361, 767.7)), ((34, 107.5), (343.6, 802.3)), ((122, 71.5), (469.5, 789.5)), ((129, 92), (478.6, 818)), ((120, 104), (460, 831)), ((156, 69.5), (521.8, 801)), ((160, 101), (521.8, 839.5)), ((229, 65.5), (613.6, 817)), ((218, 97.5), (603.6, 853.6))),
                   grand=(((217, 78), (608, 834)), ((297, 66.5), (720, 841)), ((226, 71), (617, 825.5)), ((288, 77), (708, 850))),
                   dots=(((250, 92.5), (329, 772)), ((264, 92), (310, 767.7)), ((278, 91.5), (291.4, 762.7)), ((293, 91.5), (272.7, 758.6)), ((307, 91), (255, 752.7)), ((241, 85.5), (340, 764.5)), ((256, 85.5), (321, 760)), ((270, 85), (302.3, 755.5)), ((283, 84.5), (283.6, 751)), ((298, 84.5), (266, 745)))),
       True: dict(evo=(((43, 77), (1172, 777.5)), ((34, 107.5), (1169.5, 810)), ((122, 71.5), (1226, 753.5)), ((129, 92), (1233.5, 771)), ((120, 104), (1229, 785)), ((156, 69.5), (1248, 743.5)), ((160, 101), (1256, 771)), ((229, 65.5), (1288, 723)), ((218, 97.5), (1290, 757))),
                  grand=(((217, 78), (1288, 734)), ((297, 66.5), (1332, 702)), ((226, 71), (1291, 725)), ((288, 77), (1326, 714))),
                  dots=(((229, 86), (1293.5, 739.5)), ((234, 93), (1298, 745)), ((228.5, 100), (1296, 753)), ((241, 85.5), (1301, 736)), ((256, 85.5), (1310, 732.5)), ((270, 85), (1317, 728.5)), ((283, 84.5), (1324.5, 724.5)), ((298, 84.5), (1332, 720)), ((312, 84), (1340, 716.5)), ((250, 92.5), (1307, 740)), ((264, 92), (1315, 736)), ((278, 91.5), (1323, 732)), ((245, 99.5), (1305, 748)), ((257, 103), (1312, 748.5)), ((311, 68), (1338, 701)), ((340, 67.5), (1352, 692.5))))}
for left, fits in FIT.items():
    M_ = {}
    for name, pairs in fits.items():
        q = A([p for p, _ in pairs], float)
        flat = FLANK.seen("cream" if left else "street1", PIX(*[p for _, p in pairs]), left)
        X, *_ = np.linalg.lstsq(np.c_[q, np.ones(len(q))], flat, rcond=None)
        M_[name] = X
        print("lettering", "left" if left else "right", name, "off mm", np.round(np.linalg.norm(np.c_[q, np.ones(len(q))] @ X - flat, axis=1) * 1000, 1))
    lay = lambda name, p: np.c_[A(p, float), np.ones(len(p))] @ M_[name]

    def put_on(finish, *meshes):
        for v, n, f in meshes: H.put("body", finish, (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]) if left else (v, n, f))

    for name, finish in (("evo", "decal"), ("grand", "gold")):
        shape = sg.Polygon()
        for ring in sorted((sg.Polygon(lay(name, r)).buffer(0) for r in LOGO[name] if len(r) > 3), key=lambda g: -g.area): shape = shape.symmetric_difference(ring)
        shape = shape.intersection(PAINT_ON.buffer(-.001))
        for g in getattr(shape, "geoms", [shape]):
            if g.area > 2e-6: put_on(finish, FLANK.raised(g.simplify(.00012), .0015, .0003, 0, .006, 1))
    P = lay("dots", [d[:2] for d in LOGO["dots"]])
    for (x, y, w), c in zip(LOGO["dots"], P):
        if x > 432 or not PAINT_ON.buffer(-.004).contains(sg.Point(c)): continue
        r = w * .00050
        q = c + r * A([(-1, -1), (1, -1), (1, 1), (-1, 1)])
        put_on("decal", FLANK.raised(sg.Polygon(q), .0008, .0002, 0, .05, 1))

on_inner = lambda *px: INNER.seen("street1", PIX(*px))
key = panels.rnd(sg.Polygon(on_inner((1335, 431), (1365, 429), (1376, 443), (1372, 465), (1352, 487), (1331, 479))).buffer(0), .004)
H.put("body", "chrome", INNER.raised(key, .005, .001, .0015, .01))
H.put("body", "black", INNER.raised(sg.Point(key.centroid.coords[0]).buffer(.0110, 6), .012, .001, .001, .01))
for p in ([.193, .538, -.407], [.169, .345, -.330], [.132, .868, -.337]):
    c = INNER.on(A([p, p]))[0]
    H.put("body", "groove", INNER.raised(sg.Point(c).buffer(.0085, 5), .0006, .0002, 0, .01), mirror=True)
seam = even(on_inner((1500, 676), (1466, 676), (1440, 696), (1330, 755), (1262, 798)), 40)
seam = np.vstack([seam, even(np.vstack([seam[-1], [seam[-1, 0] - .004, seam[-1, 1] * .85], [seam[-1, 0] - .005, .0005]]), 14)[1:]])
H.put("body", "groove", INNER.raised(sg.LineString(seam).buffer(.0010, 2, cap_style="flat"), .0003, .0002, 0, .03), mirror=True)
H.put("body", "black", bar(Q((3340, 1552), (3310, 1548), (3275, 1510), (3260, 1470), (3262, 1452), (3272, 1450)), oval(.007, .0035, 8, 3), up=(0, 0, 1)))
# The dark mouth of the latch between box and seat.
latch = sg.Polygon(BOX.on(np.array([(x, .5760 + .030 * (abs(x) / .040) ** 2.4, .045) for x in np.linspace(.0005, .040, 14)] + [(.040, .6170, .050), (.0005, .6170, .050)])))
H.put("body", "groove", BOX.slab(BOX.over(latch.buffer(0)), .0016, .0004, .0004, .01, 1))
# Two stickers on the box under the seat; what they say is left out.
for px in (((795, 734), (833, 736), (832, 780), (794, 777)), ((792, 784), (836, 788), (828, 834), (786, 829))):
    v, n, f = BOX.raised(sg.Polygon(BOX.seen("cream", PIX(*px), True)).buffer(0), .0011, .0002, 0, .006, 1)
    H.put("body", "label", (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))

# ---------------------------------------------------------------- footrests folded into their pockets
H.put("body", "groove", FLANK.cut(POCKET.buffer(.003), gap=0, inset=.020, radius=.001, depth=.002, cell=.02, step=.01), mirror=True)
rest = seen_loop(FLANK, "d_right", (1625, 2268), (1642, 2255), (1690, 2257), (1720, 2287), (1872, 2348), (1878, 2388), (1960, 2424), (1944, 2470), (1870, 2446), (1800, 2424), (1720, 2360), (1645, 2300), r=.0015)
H.put("body", "alloy", FLANK.raised(rest, .018, .015, .004, .008, 3), mirror=True)

# ---------------------------------------------------------------- the motor in the rear wheel
HUB = A([0, .2334, .6475])
wheel_at = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + HUB, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
for flip in (False, True):
    H.put("wheel-r", "rim", wheel_at(ring_([(.1385, .018), (.1375, .0335), (.134, .036), (.125, .0365), (.119, .0405), (.080, .046), (.045, .050), (.044, .0001)], 64, False), flip))
    for k in range(9):
        a_ = 2 * np.pi * k / 9 + .22
        rot = lambda q: np.c_[q[:, 0] * np.cos(a_) - q[:, 1] * np.sin(a_), q[:, 0] * np.sin(a_) + q[:, 1] * np.cos(a_)]
        for s in (-.0095, .0095): H.put("wheel-r", "rim", wheel_at(plate(sg.LineString([(.052, s * .8), (.122, s)]).buffer(.0022, 2), lambda q, h: np.c_[np.interp(q[:, 0], [.05, .12], [.0525, .0425]) + np.reshape(h, -1), rot(q)], .008, .0006, 1), flip))
    for k in range(12):
        a_ = np.radians(17.5 + 30 * k)
        H.put("wheel-r", "metal", wheel_at(bolt([.0365, .1283 * np.sin(a_), .1283 * np.cos(a_)], [1, 0, 0], .0042, .003), flip))
H.put("wheel-r", "rim", wheel_at(ring_(rim_profile(FLANGE, WELL, .0265), 96)))
H.put("wheel-r", "rubber", wheel_at(tyre(90, 90, 12, .057, OD=.4668, around=96)))
H.put("wheel-r", "groove", wheel_at(grooves(90, 90, 12, CUTS, 22, OD=.4668, wide=.0044, turn=-1)))

# ---------------------------------------------------------------- covers of the rear arm, which rides with the wheel; what lies under the black panel is a guess
o = Q((648, 2700), (650, 2760), (662, 2830), (694, 2885), (740, 2922), (795, 2940), (860, 2943), (1020, 2930), (1180, 2915), (1230, 2896), (1290, 2882), (1370, 2874), (1620, 2873), (1900, 2853), (1945, 2842), (1950, 2815), (1890, 2735), (1790, 2595), (1700, 2510), (1600, 2468), (1500, 2462), (1420, 2473), (1200, 2513), (1010, 2550), (900, 2573), (800, 2588), (735, 2610), (690, 2648), (660, 2680), x=.15)
cover = panels.rnd(sg.Polygon(even(np.vstack([yz(o), yz(o)[:1]]), 110)).buffer(0), .004)
out_x = lambda q: np.interp(q[:, 0], [.21, .28, .42, .60, .72], [.140, .152, .160, .163, .163])
slot = sg.LineString(yz(Q((832, 2743), (1095, 2713), x=.16)))
inside_ = wheels.inside_by(cover)
pressed = lambda q: -.0022 * np.clip(1 - np.abs(shapely.distance(slot, shapely.points(q)) - .0055) / .0022, 0, 1)
H.put("arm", "black", plate(cover.simplify(.0003), lambda q, h: np.c_[out_x(q) + np.reshape(h, -1), q[:, 1], q[:, 0]], .058, .018, 4, .030), mirror=True)
ring_slot = slot.buffer(.0078, 6).difference(slot.buffer(.0058, 6))
H.put("arm", "groove", plate(ring_slot, lambda q, h: np.c_[out_x(q) + .0002 + np.reshape(h, -1), q[:, 1], q[:, 0]], .0004, 0, 1, .02), mirror=True)
H.put("arm", "metal", bolt(R((1440, 2573), float(out_x(yz(Q((1440, 2573))))[0]) - .004), [1, 0, 0], .0085, .005), mirror=True)
H.put("arm", "groove", lathe(R((1440, 2573), .150), R((1440, 2573), .165), [(0, .0125), (.0110, .0125), (.0112, .0001)], 18), mirror=True)
H.put("arm", "metal", tube([[-.11, *HUB[1:]], [.11, *HUB[1:]]], .009, 8))
# Springs, from the frame down to the arm.
a, b = R((960, 2210), .124), R((900, 2560), .124)
d = nrm(b - a)
H.put("arm", "metal", spring(a + d * .012, b - d * .004, 7.0, .0215, .0040, 14, 5), mirror=True)
H.put("arm", "black", lathe(a, b, [(.0, .0001), (.0, .015), (.010, .023), (.014, .023), (.015, .008)], 14), lathe(b, a, [(-.03, .010), (0, .012), (.003, .023), (.006, .023), (.007, .011), (.045, .011), (.046, .001)], 14), mirror=True)
H.put("arm", "metal", tube([a, b], .0055, 8), mirror=True)

# ---------------------------------------------------------------- rear fender and plate holder
cap_ = limb(np.vstack([[0, .505, .700], Q((420, 2075), (330, 2055), (250, 2038), (205, 2030))]), [(.110, .014), (.098, .020), (.086, .022), (.070, .020), (.048, .013)], 3)
arm_ = limb(Q((350, 2110), (330, 2190), (270, 2300), (195, 2430), (120, 2560), (88, 2606)), [(.060, .030), (.058, .026), (.053, .021), (.050, .016), (.047, .010), (.044, .007)], 3.4, up=(0, 0, 1))
v, n, f = skinned(melt([cap_, arm_], .008), [0, .27, .66], [.13, .57, .96], CELL)
H.put("body", "holder", (v, n, f))
r_ = Q((262, 2182))[0]
H.put("body", "reflector", plate(sg.box(-.038, -.004, .038, .004).buffer(.0065), lambda q, h: r_ + np.c_[q[:, 0], q[:, 1], np.reshape(h, -1) - .004 - .10 * q[:, 1]], .010, .0025, 2))
H.put("body", "black", plate(sg.box(-.046, -.010, .046, .010).buffer(.004), lambda q, h: r_ + np.c_[q[:, 0], q[:, 1], np.reshape(h, -1) - .024 - .10 * q[:, 1]], .024, .003, 1))
for px in ((205, 2338),): H.put("body", "black", plate(sg.box(-.048, -.020, .048, .020), lambda q, h: Q(px)[0] + np.c_[q[:, 0], q[:, 1:2] * .85, np.reshape(h, (-1, 1)) - .52 * q[:, 1:2]] - [0, 0, .018], .026, .003, 1))
up = nrm(A([0, .0400, -.0245]))
back = nrm(np.cross([1, 0, 0], up))
back = back if back[2] > 0 else -back
MID = Q((112, 2430))[0]
H.put("body", "black", plate(sg.box(-.092, -.067, .092, .067).buffer(.004), lambda q, h: MID + np.c_[q[:, 0], 0 * q] + q[:, 1:2] * up + (np.reshape(h, (-1, 1)) - .004) * back, .004, .001, 1))

# ---------------------------------------------------------------- stands. The drawing has both in use, upright; how far the side stand is splayed is an estimate
LEAN = 0.18
P0 = side([(120.0, 0)], -.150, "d_left")[0] * 0 + A([-.145, .1860, .0060])
toe = A([-.2440, .2440 * np.tan(LEAN), -.0300])
length = np.linalg.norm(toe - P0) - .0118          # the foot is a plate, and its middle stands so much over the ground
rest_way = nrm(A([-.03, .02, 1.0]))
free_way = nrm(toe - P0)
turn_axis, turn = nrm(np.cross(rest_way, free_way)), float(np.arccos(rest_way @ free_way))
S1 = P0 + rest_way * length
bent = lerp(P0, S1, .55) + [-.004, -.006, 0]
H.put("stand", "black", tube(line(P0 + [-.004, 0, 0], bent, S1, n=14), .0085, 8), bar(np.stack([S1 + [-.002, .004, -.030], S1 + [0, 0, .012]]), oval(.004, .013, 8, 4), up=(0, 1, 0)), tube(line(lerp(P0, S1, .66) + [-.008, .006, 0], lerp(P0, S1, .85) + [-.032, .012, 0], S1 + [-.030, .010, .004], S1 + [0, .003, .010], n=14), .0035, 6), lathe(P0 + [.012, 0, 0], P0 + [-.012, 0, 0], [(0, .016), (.022, .016), (.024, .013)], 14))
H.put("stand", "metal", bolt(P0 + [-.012, 0, 0], [-1, 0, 0], .0095, .005), spring(P0 + [-.013, .024, .0], P0 + rest_way * .085 + [-.013, .010, 0], 14, .0062, .0014, 8, 4))
# The hollow on the left where it folds up, with the plate that carries it.
low_x = lambda y: np.interp(y, [.150, .165, .20, .26], [.158, .182, .191, .195])
v, n, f = BAND.cut(BAY_ON.buffer(.004), gap=0, inset=.026, radius=.0005, depth=.001, cell=.03, step=.02)
H.put("body", "groove", (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))
bracket = sg.Polygon([(-.042, .206), (.026, .208), (.032, .196), (.026, .172), (.006, .160), (-.022, .170), (-.040, .190)]).buffer(-.003).buffer(.003)
H.put("body", "metal", plate(bracket, lambda q, h: np.c_[-(low_x(q[:, 1]) - .024) - np.reshape(h, -1), q[:, 1], q[:, 0]], .022, .001, 1))
H.put("body", "metal", bolt([-low_x(.191) + .024, .191, .130], [-1, 0, 0], .0120, .004), mirror=False)
H.put("body", "groove", lathe(R((2202, 2876), .180), R((2202, 2876), .200), [(0, .0100), (low_x(.191) - .180 + .0010, .0100), (low_x(.191) - .180 + .0012, .0001)], 18))
x = .100
K0 = R((1838, 2880), 0)
legs = [K0 + [x, 0, 0], K0 + [x, -.020, .090], K0 + [x, -.038, .200], K0 + [x + .012, -.043, .218]]
H.put("body", "black", tube(line(*legs, n=12), .0110, 8), bar(A([legs[2] + [.010, .004, -.012], legs[3] + [.006, -.002, .022]]), oval(.012, .007, 8, 4), up=(1, 0, 0)), mirror=True)
H.put("body", "black", tube([legs[1] * [-1, 1, 1], legs[1]], .0095, 8), tube([K0 + [-.132, 0, 0], K0 + [.132, 0, 0]], .0115, 8))
H.put("body", "metal", bolt(K0 + [.130, 0, 0], [1, 0, 0], .0095, .005), mirror=True)
H.put("body", "metal", spring(K0 + [.118, -.002, .045], K0 + [.118, .006, .125], 11, .0085, .0018, 8, 4))
k_ = lambda px, x_: (lambda c, d: c.place + d * ((x_ - c.place[0]) / d[0]))(CAMS["cream"], CAMS["cream"].sight([px])[0])
H.put("body", "black", tube(line(K0 + [-.118, -.010, .080], k_((1217, 1027), -.150), k_((1222, 1000), -.178), k_((1240, 960), -.186), k_((1252, 953), -.188), k_((1276, 953), -.210), n=20), .0068, 8))

# ---------------------------------------------------------------- what the eye meets through the openings
near_ = FLANK.on(A([[0.1, .60, .70], [.1, .601, .70]]))[0, 0]          # not round the tail, where it would come out of the deck
dark = FLANK.cut(full(FLANK).buffer(-.004).intersection(sg.box(-1, -1, near_, 9)), gap=0, inset=.0145, radius=.0005, depth=.001, cell=.05, step=.03)
H.put("body", "black", (dark[0], -dark[1], dark[2][:, ::-1]), mirror=True)
# Behind the front wheel a black wall closes the body between shield, sills and belly.
A_ = even(np.vstack([FOOT, BAND_FRONT[::-1][BAND_FRONT[::-1][:, 1] > .200], arch_[::-1]]), 44) + [-.003, 0, .004]
s_ = np.linspace(-1, 1, 15)
deep = np.interp(A_[:, 1], [.18, .24, .36, .50, .57], [.010, .035, .075, .15, .19])
G = np.stack([np.c_[A_[:, 0] * s, A_[:, 1] + (1 - s * s) * .02 * (A_[:, 1] > .5), A_[:, 2] + deep * (1 - np.abs(s) ** 3)] for s in s_], 1)
H.put("body", "black", face(grid(G), (0, .35, -2)))
H.put("body", "black", skinned(limb([[.160, .3480, -.3850], [.1770, .3470, -.3200]], [(.014, .011), (.012, .011)], 3), [.14, .32, -.42], [.22, .38, -.29], .005, half=False), mirror=True)
# A dark floor in the joint under the cowl, as wide as the opening, or one looks into the shield beside the neck.
lid = sg.Polygon([(-.100, -.345), (-.095, -.322), (-.070, -.301), (-.052, -.267), (-.030, -.246), (0, -.2425), (.030, -.246), (.052, -.267), (.070, -.301), (.095, -.322), (.100, -.345)])
H.put("body", "groove", plate(lid, lambda q, h: np.c_[q[:, 0], .8670 + (-.2405 - q[:, 1]) * (.0450 / .0975) - .0065 + np.reshape(h, -1), q[:, 1]], .003, 0, 1, .03))
across = lambda P: np.stack([P * [s, 1, 1] for s in np.linspace(-1, 1, 5)], 1)
H.put("body", "black", face(grid(across(B6[::6])), (0, -3, 0)))
END_ = BAND.S.eval(np.ones(40), np.linspace(.03, 1, 40))
H.put("body", "black", face(grid(across(END_ + [-.001, 0, -.0005])), (0, .2, 3)))
H.put("body", "black", plate(sg.Polygon([(.10, .22), (.26, .225), (.33, .36), (.40, .42), (.40, .64), (.10, .55)]), lambda q, h: np.c_[.105 * np.ones(len(q)) + np.reshape(h, -1), q[:, 1], q[:, 0]], .21, .002, 1))

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "rest.pkl", "wb"))
    json.dump(dict(stand=dict(pivot=P0.tolist(), axis=turn_axis.tolist(), angle=turn, foot=toe.tolist(), lean=LEAN), plate=dict(center=(MID + back * .003).tolist(), tilt=-float(np.arctan2(back[1], back[2]))), arm=Q((1700, 2700))[0].tolist(), wheel=HUB.tolist()), open(WORK / "rest.json", "w"), indent=1)
    print(open(WORK / "rest.json").read().replace("\n", " "))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for name in ("head", "body"):
        for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): H.setdefault(k, []).extend(v)
    for v in asked("d_right", "cream"): sketch(H, v, WORK / f"r_{v}.jpg", crop=CROP.get(v))
