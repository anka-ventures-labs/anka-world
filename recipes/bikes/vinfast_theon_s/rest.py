"""Everything else that hangs on the frame: seat, carrier, lamps, badges, footrests, rear wheel with its chain and brake, springs, fenders, stands."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from shapely import affinity

from body import ARCH_ED, DOOR, FLANK, FLANK_ON, INNER, LOW, MID, SHIELD, SIGNAL, STRIP_ON, TAIL, TURN, PIX, S_, along, b4, line, low_x, seen_loop
from head import CUTS, brake_disc, cast_wheel, ring_, wheels
from vehicles import panels
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval
from vehicles.twowheel import Skin, bar, bolt, grooves, lathe, limb, loft, melt, plate, reflector, skinned, spring, tube, tyre, word

H = Heap()
CELL = float(os.environ.get("CELL", 0.0042))
R = lambda px, x: side([px], x)[0]
Q = lambda *px, x=0.0: side(PIX(*px), x)
zy = lambda *px: Q(*px)[:, [2, 1]]
flip_ = lambda m: (m[0] * [-1, 1, 1], m[1] * [-1, 1, 1], m[2][:, ::-1])
lay = lambda x: (lambda q, h: np.c_[(x(q) if callable(x) else x) + np.reshape(h, -1), q[:, 1], q[:, 0]])          # outlines drawn as (z, y), stood up at x

# ---------------------------------------------------------------- seat: sections along the bike, as high as the side drawing and as wide as the pictures say
TOP = Q((2770, 1597), (2735, 1530), (2700, 1460), (2650, 1355), (2600, 1258), (2555, 1212), (2500, 1186), (2430, 1177), (2200, 1170), (2000, 1160), (1900, 1145), (1830, 1115), (1760, 1060), (1710, 1005), (1670, 983), (1630, 978), (1400, 942), (1000, 888), (885, 872), (866, 880), (850, 900))
LOWER = Q((2770, 1602), (2740, 1608), (2700, 1615), (2640, 1612), (2535, 1583), (2300, 1493), (1800, 1306), (1300, 1132), (1000, 1035), (900, 1003), (850, 985))
Z0 = TOP[0, 2]
root = lambda z: np.sqrt(np.clip(np.asarray(z) - Z0, 0, None))
zs = Z0 + np.r_[np.linspace(0, .33, 28)[:-1] ** 2, np.linspace(.1089, TOP[-1, 2] - .04 - Z0, 44)[:-1], np.linspace(TOP[-1, 2] - .04 - Z0, TOP[-1, 2] - Z0, 12)]
at = lambda P: PchipInterpolator(np.maximum.accumulate(root(P[:, 2]) + np.arange(len(P)) * 1e-7), P[:, 1])(np.clip(root(zs), 0, root(P[-1, 2])))
hi, lo = at(TOP), at(LOWER)
wide_ = A([(Z0, .0620), (-.072, .0760), (-.050, .0990), (-.020, .1210), (.0170, .1420), (.060, .1590), (.130, .1700), (.220, .1770), (.300, .1770), (.360, .1700), (.450, .1580), (.550, .1430), (.620, .1290), (.670, .1130), (TOP[-1, 2], .0980)])
w_ = PchipInterpolator(wide_[:, 0], wide_[:, 1])(zs)
a = np.linspace(-np.pi / 2, np.pi / 2, 36)
rows = []
for z, h, l, w in zip(zs, hi, lo, w_):
    c, s = np.cos(a), np.sin(a)
    m = l + (h - l) * .42
    p = np.interp(z, [-.08, .30, .42, .70], [4.4, 4.0, 2.8, 2.6])
    y = np.where(s > 0, m + (h - m) * np.abs(s) ** (2 / p), m - (m - l) * np.abs(s) ** (2 / 7.0))
    lean_ = np.interp(z, [-.08, .1, .4, .7], [.02, .03, .03, .08])
    up_ = np.interp(z, [-.08, .3, .45, .7], [.16, .18, .10, .10])
    x = w * np.where(s > 0, (1 - up_ * np.abs(s) ** 2) * np.abs(c) ** (2 / p), (1 - lean_ * np.abs(s)) * np.abs(c) ** (2 / 7.0))
    rows.append(np.c_[x, y, np.full(len(a), z)])
SEAT = np.stack(rows)
H.put("body", "seat", face(grid(SEAT), (3, 1.2, .3)), face(grid(np.stack([SEAT[0], np.c_[0 * SEAT[0, :, 0], SEAT[0, :, 1:]]])), (0, .1, -3)), mirror=True)
fine = np.stack([np.stack([np.interp(np.linspace(0, len(a) - 1, 200), np.arange(len(a)), SEAT[i, :, k]) for k in range(3)], 1) for i in range(len(zs))])
fine = np.stack([np.stack([np.interp(np.linspace(0, len(zs) - 1, 420), np.arange(len(zs)), fine[:, j, k]) for k in range(3)], 1) for j in range(200)], 1)
out_n = grid(fine)[1]
out_n = out_n * np.where((out_n * (fine.reshape(-1, 3) - [0, .6, .3])).sum(1).mean() > 0, 1, -1)
space = cKDTree(fine.reshape(-1, 3))
cam = CAMS["n007"]
look = (out_n * (cam.place - fine.reshape(-1, 3))).sum(1) > 0
tree = cKDTree(cam.project(fine.reshape(-1, 3))[0][look])
for px in (((808, 682), (806, 650), (797, 595), (784, 558), (762, 542), (700, 541), (640, 537), (600, 527), (572, 508), (565, 490), (575, 474), (605, 466), (640, 463)),):
    i = tree.query(even(PIX(*px), 90), k=6)[1]
    P, Nn = fine.reshape(-1, 3)[look][i].mean(1), nrm(out_n[look][i].mean(1))
    P = gaussian_filter1d(P, 2.0, axis=0, mode="nearest")
    e = space.query(P)[1]
    P = P + Nn * ((fine.reshape(-1, 3)[e] - P) * Nn).sum(1)[:, None]
    side_ = nrm(np.cross(Nn, np.gradient(P, axis=0)))
    H.put("body", "groove", face(grid(np.stack([P + side_ * s + Nn * .0011 for s in (-.0011, .0011)], 1)), (3, 1, .3)), mirror=True)
    for s in (-.0042, .0042): H.put("body", "thread", face(grid(np.stack([P + side_ * (s + t) + Nn * .0016 for t in (-.0006, .0006)], 1)), (3, 1, .3)), mirror=True)
ok = (zs > .020) & (zs < .690)
base = sg.Polygon(np.vstack([np.c_[w_ * .95, zs][ok], np.c_[-w_ * .95, zs][ok][::-1]])).buffer(-.004)
H.put("body", "black", plate(base, lambda q, h: np.c_[q[:, 0], np.interp(q[:, 1], zs, lo) + np.reshape(h, -1) + .001, q[:, 1]], .018, .001, 1, .03))
# The lid between seat and tail lamp, under the carrier, gloss black.
LID = [(z, y, x) for z, y, x in ((.640, .838, .120), (.700, .8560, .1270), (.770, .8740, .1150), (.820, .8790, .0880), (.8400, .8820, .0680))]
G = np.stack([np.stack([A([x * s, y + .010 * (1 - s * s), z]) for s in np.linspace(-1, 1, 13)]) for z, y, x in LID])
H.put("body", "panel", face(grid(G), (0, 3, .5)))

# ---------------------------------------------------------------- carrier: a flat hoop from flank to flank, with a grid behind the seat
half = [(.2160, .7960, .4850), (.2205, .8060, .5050), (.2210, .8200, .5300), (.2130, .8420, .5680), (.2010, .8580, .6100), (.1870, .8740, .6700), (.1690, .8890, .7350), (.1450, .9040, .7980), (.1160, .9180, .8530), (.0890, .9290, .8960), (.0660, .9360, .9240), (.0500, .9385, .9340), (0, .9390, .9360)]
hoop = line(*half, n=46)
hoop = np.vstack([hoop, (hoop[:-1] * [-1, 1, 1])[::-1]])
k = np.linspace(0, 1, len(hoop))
hv = np.interp(np.abs(k - .5) * 2, [0, .55, .80, .93, 1], [.0085, .0115, .0140, .0120, .0045])
hw = np.interp(np.abs(k - .5) * 2, [0, .3, .8, 1], [.0130, .0085, .0085, .0060])
H.put("body", "panel", bar(hoop, np.stack([oval(a_, b_, 14, 4.0) for a_, b_ in zip(hw, hv)]), up=(0, 1, .2)))
cross = line([-.1420, .9020, .7950], [-.110, .8980, .7780], [0, .8960, .7700], [.110, .8980, .7780], [.1420, .9020, .7950], n=24)
H.put("body", "panel", bar(cross, oval(.0120, .0070, 12, 3.5), up=(0, 1, 0)))
for x0, x1 in ((.0420, .0320), (.0980, .0740)): H.put("body", "panel", bar(line([x0, .8965, .7740], [x1, .9320, .9280 if x0 < .05 else .9160], n=8), oval(.0095, .0060, 12, 3.5), up=(0, 1, 0)), mirror=True)
H.put("body", "panel", plate(panels.rnd(sg.Polygon([(-.060, .735), (.060, .735), (.034, .800), (-.034, .800)]), .008), lambda q, h: np.c_[q[:, 0], .8870 + (q[:, 1] - .735) * .18 + np.reshape(h, -1), q[:, 1]], .010, .003, 2))
H.put("body", "black", tube([[.0900, .860, .760], [.0900, .898, .775]], .0085, 10), mirror=True)


# ---------------------------------------------------------------- lamps
def clear(skin, loop, finish, back="gloss", **k):
    glass, bowls = skin.lamp(loop.buffer(-.0014), .0014, .0070, **k)
    H.put("body", "lens", glass, mirror=True)
    H.put("body", finish, bowls, mirror=True)
    H.put("body", back, skin.cut(loop.buffer(.003), gap=0, inset=.0100, radius=.0005, depth=.001, cell=.02, step=.01), mirror=True)


clear(SHIELD, TURN, "turn-fr", pitch=(.0070, .0150), bowl=.8, h=.004)
clear(FLANK, SIGNAL, "turn-rr", pitch=(.0140, .0100), bowl=.8, h=.004)
clear(MID, STRIP_ON, "drl", pitch=(.0110, .0300), bowl=.7, h=.004)
# Two projectors above each other, each in a hood with a flat top.
circle = sg.Point(0, 0).buffer(.0295, 24).intersection(sg.box(-1, -1, 1, .0225))
for y, z in ((.8790, -.5245), (.8040, -.5830)):
    here = lambda q, h, y=y, z=z: np.c_[-q[:, 0], y + q[:, 1], z - np.reshape(h, -1)]
    H.put("body", "panel", plate(circle.buffer(.0050).difference(circle), lambda q, h: here(q, h - .10 * (.0290 - q[:, 1])), .055, .0020, 2))
    H.put("body", "gloss", plate(circle.buffer(.0020), lambda q, h: here(q, h - .030), .004, 0, 1))
    H.put("body", "satin", plate(circle.buffer(-.0004).difference(circle.buffer(-.0045)), lambda q, h: here(q, h - .016), .012, .0015, 2))
    H.put("body", "beam", plate(circle.buffer(-.0050), lambda q, h: here(q, h - .017 + 9.0 * (.0006 - (q**2).sum(1))), .012, .0015, 2, .005))
    H.put("body", "lens", plate(circle.buffer(-.0010), lambda q, h: here(q, h - .010 + 8.0 * (.0008 - (q**2).sum(1))), .0020, .0006, 1, .006))
# A brow over each of them.
for poly in ([(-.3950, .9520), (-.4780, .9255), (-.5240, .9145), (-.5245, .9065), (-.4800, .8950), (-.4000, .9300)], [(-.5250, .8640), (-.5830, .8420), (-.5835, .8335), (-.5400, .8300), (-.5200, .8450)]):
    H.put("body", "panel", plate(panels.rnd(sg.Polygon(poly), .0015), lay(.0330), .0660, .0050, 3, .012))

# The tail lamp: red glass over red mirrors, between the flanks.
dz = lambda y: np.interp(y, [.7700, .7950, .8300, .8620, .8700, .8860], [.9320, .9110, .8790, .8560, .8520, .8420])
def on_tail(*xy, n=70):
    q = even(A(xy, float), n)
    return TAIL.on(np.c_[q[:, 0], q[:, 1], dz(q[:, 1]) - 1.2 * q[:, 0] ** 2], n=n)
half = on_tail((.0004, .8745), (.0600, .8740), (.0680, .8700), (.0640, .8480), (.0420, .8230), (.0120, .8020), (.0004, .7990))
half[[0, -1], 1] = 0
lamp_ = TAIL.over(sg.Polygon(half).buffer(0)).buffer(.001)
H.put("body", "gloss", TAIL.slab(lamp_.buffer(.0040).difference(lamp_.buffer(-.0004)), .010, .0040, .0016, .008, 3))
H.put("body", "groove", TAIL.slab(lamp_, .0012, .0004, 0, .02, 1))
H.put("body", "lens", TAIL.slab(lamp_.buffer(-.0004), .0022, -.0064, .0010, .010, 1))
over_lens = lambda q, z: TAIL.spread(q, np.reshape(z, (-1, 1)) + .0064)
half = on_tail((.0004, .8800), (.0800, .8800), (.0800, .8480), (.0004, .8480), n=60)
half[[0, -1], 1] = 0          # else the two halves do not meet, and only one is built
bright = lamp_.intersection(TAIL.over(sg.Polygon(half).buffer(0)).buffer(.001))
assert bright.geom_type == "Polygon"
H.put("body", "tail", reflector(panels.big(bright.buffer(-.0008)), over_lens, .0052, (.012, .010), (0, 1), bowl=.7, h=.005))
H.put("body", "brake", reflector(panels.big(lamp_.buffer(-.0008).difference(bright)), over_lens, .0054, (.010, .012), (0, 1), bowl=.9, h=.005))
half = on_tail((.0004, .7690), (.0080, .7720), (.0350, .8075), (.0338, .8095), (.0305, .8080), (.0170, .7925), (.0004, .7790), n=50)
half[[0, -1], 1] = 0
H.put("body", "chrome", TAIL.slab(TAIL.over(sg.Polygon(half).buffer(0)), .0040, .0005, .0014, .008, 2))

# Below the badge the plate goes on straight down to the edge of the flanks.
G = np.stack([np.stack([A([s, y, z - .8 * s * s]) for s in np.linspace(-.0240, .0240, 9)]) for y, z in ((.7690, .9318), (.7600, .9330), (.7510, .9325), (.7480, .9290))])
H.put("body", "paint", face(grid(G), (0, .2, 3)))

# ---------------------------------------------------------------- lettering on the flank: THEON and a green S
LETTER = {"T": [[(0, 1), (1.0, 1)], [(.5, 1), (.5, 0)]], "H": [[(0, 0), (0, 1)], [(.8, 0), (.8, 1)], [(0, .5), (.8, .5)]], "E": [[(.8, 1), (0, 1), (0, 0), (.8, 0)], [(0, .5), (.7, .5)]], "O": [[(.12, 0), (.72, 0), (.84, .15), (.84, .85), (.72, 1), (.12, 1), (0, .85), (0, .15), (.12, 0)]],
          "N": [[(0, 0), (0, 1), (.8, 0), (.8, 1)]], "S": [[(.80, 1), (.12, 1), (0, .88), (0, .62), (.12, .5), (.72, .5), (.84, .38), (.84, .12), (.72, 0), (0, 0)]]}
def written(skin, view, a, b, high, left):
    """The word from pixel a to pixel b of its middle line, `high` metres, leaning forwards."""
    p = skin.seen(view, PIX(a, b, b), left)[:2]
    ex = p[1] - p[0]
    long_ = np.linalg.norm(ex)
    ex /= long_
    ey = A([-ex[1], ex[0]]) * (-1 if left else 1)
    if (ey @ [0, 1]) < 0: ey = -ey
    widths, x = [1.0, .8, .8, .84, .8, .84], 0
    unit = 1.0
    total = sum(widths) + .42 * 5
    k = long_ / total
    for i, (c, w) in enumerate(zip("THEONS", widths)):
        g = shapely.unary_union([sg.LineString([(x + u + (v - .5) * .55 * high / k * .5, v) for u, v in l]).buffer(.105, cap_style="flat", join_style="mitre") for l in LETTER[c]])
        xy = lambda q: p[0] + ((q[:, 0] * k)[:, None] * ex + ((q[:, 1] - .5) * high)[:, None] * ey)
        poly = shapely.transform(g, xy)
        for one in getattr(poly, "geoms", [poly]):
            m = skin.raised(one if one.exterior.is_ccw else sg.polygon.orient(one), .0022, .0004, .0004, .010, 1)
            H.put("body", "green" if c == "S" else "chrome", flip_(m) if left else m)
        x += w + .42
written(FLANK, "n006", (357, 560), (517, 617), .0190, False)
written(FLANK, "n009", (985, 447), (1141, 383), .0190, True)

# ---------------------------------------------------------------- lock, latch and screws inside the shield
lock = panels.rnd(sg.box(-.0330, -.0320, .0330, .0320), .005)
lz = lambda y: np.interp(y, [.70, .74, .80, .85], [-.3030, -.3020, -.2900, -.2840])
H.put("body", "black", plate(lock, lambda q, h: np.c_[q[:, 0], .7725 + q[:, 1], lz(.7725 + q[:, 1]) + .008 + np.reshape(h, -1)], .012, .0025, 2, .02))
H.put("body", "gloss", plate(lock.buffer(-.0075), lambda q, h: np.c_[q[:, 0], .7725 + q[:, 1], lz(.7725 + q[:, 1]) + .0090 + np.reshape(h, -1)], .0012, .0004, 1, .02))
H.put("body", "metal", lathe([.004, .7740, -.292], [.004, .7750, -.280], [(-.004, .0130), (.0075, .0130), (.0090, .0115), (.0084, .0001)], 24))
H.put("body", "groove", plate(sg.box(-.0012, -.0070, .0012, .0070), lambda q, h: np.c_[.004 + q[:, 0], .7745 + q[:, 1], np.full(len(q), -.2826) + np.reshape(h, -1)], .0006, 0, 1))
for px in ((3765, 1342), (3598, 1806), (3462, 1482)):
    c = INNER.seen("d_right", PIX(px, px))[0]
    H.put("body", "groove", INNER.raised(sg.Point(c).buffer(.0085, 5), .0006, .0002, 0, .01), mirror=True)
latch = [q for q in ((3476, 930), (3520, 925), (3545, 985), (3496, 1000))]
v, n, f = INNER.raised(panels.rnd(sg.Polygon(INNER.seen("d_right", PIX(*latch))).buffer(0), .003), .0040, .0010, .0012, .01)
H.put("body", "black", flip_((v, n, f)))

# ---------------------------------------------------------------- footrests, folded back, silver
# The drawing has the lever covered; its place is from two photographs.
rest = panels.rnd(sg.Polygon([(.3660, .5780), (.3410, .5770), (.3140, .5650), (.2900, .5260), (.2720, .4620), (.2770, .4530), (.3330, .4460), (.3410, .4650), (.3550, .5280)]), .005)
H.put("body", "alloy", plate(rest, lay(lambda q: .2440 + .04 * (q[:, 1] - .45)), .020, .006, 3, .02), mirror=True)
H.put("body", "black", plate(panels.rnd(sg.Polygon([(.3420, .5000), (.2720, .4990), (.2600, .4700), (.2600, .4340), (.3450, .4300), (.3850, .5150), (.3950, .5750), (.3700, .5720)]), .004), lay(.2160), .060, .003, 1, .03), mirror=True)

# ---------------------------------------------------------------- black band under the flank, the box behind it, the fender
low_ = even(A(LOW), 60)
ZB = low_[:, 0]
bot = PchipInterpolator([.3360, .3450, .3700, .4000, .5500, .6400, .7330, .8000, .8600, .9000, .9300], [.4900, .5000, .5280, .5430, .6200, .6770, .7280, .7280, .6980, .6500, .6150])(ZB)
xb = low_x(ZB)
G = np.stack([np.c_[xb - .004, low_[:, 1] + .012, ZB], np.c_[xb - .0070, low_[:, 1] - .002, ZB], np.c_[xb - .0100, lerp(low_[:, 1], bot, .5), ZB], np.c_[xb - .0150, bot + .003, ZB], np.c_[xb - .0200, bot, ZB], np.c_[np.minimum(xb - .03, .095), bot + .004, ZB]], 1)[:-8]
H.put("body", "black", face(grid(G), (1, -.3, 0)), mirror=True)
# The latch's dark block between the seat's nose and the box.
H.put("body", "groove", plate(sg.Polygon([(-.0540, .6030), (-.0200, .6010), (.0100, .6070), (.1000, .6420), (.1000, .5600), (-.0520, .5600)]), lambda q, h: np.c_[.1020 + np.reshape(h, -1), q[:, 1], q[:, 0]], .2040, .003, 1, .05))
# The dark box between the flanks: battery, wiring, all that nobody sees well.
H.put("body", "black", plate(sg.Polygon([(.055, .330), (.180, .300), (.300, .400), (.400, .560), (.560, .640), (.730, .745), (.780, .800), (.620, .800), (.300, .690), (.055, .585)]), lambda q, h: np.c_[.1050 + np.reshape(h, -1), q[:, 1], q[:, 0]], .2100, .004, 1, .04))
inner_g = np.radians(np.linspace(107, 172, 18))
HUB = A([0, .2964, .6750])
G = np.stack([np.stack([A([.0800 * s, HUB[1] + (.3240 - .030 * abs(s) ** 4) * np.sin(t), HUB[2] + (.3240 - .030 * abs(s) ** 4) * np.cos(t)]) for s in np.linspace(-1, 1, 11)]) for t in inner_g])
H.put("body", "black", face(grid(G), (0, .9, .2)))
cap_ = limb([[0, .7560, .7900], [0, .7480, .8500], [0, .7150, .8980]], [(.1040, .0200), (.0910, .0240), (.0640, .0240)], 3.2)
arm_ = limb([[0, .7340, .8980], [0, .6960, .9290], [0, .6360, .9730], [0, .5760, 1.0090], [0, .5240, 1.0290]], [(.0680, .0240), (.0680, .0190), (.0650, .0140), (.0580, .0095), (.0520, .0050)], 3.6, up=(0, 0, 1))
H.put("body", "holder", skinned(melt([cap_, arm_], .008), [0, .50, .74], [.14, .80, 1.05], CELL))
back = nrm(A([0, .55, .835]))
upw = nrm(A([0, .835, -.55]))
flat_ = lambda c: (lambda q, h: A(c) + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * upw + (np.reshape(h, (-1, 1))) * back)
hood_ = limb([[0, .7200, .9150], [0, .7170, .9520], [0, .7120, .9800]], [(.0400, .0200), (.0370, .0190), (.0300, .0130)], 2.6)
H.put("body", "holder", skinned(hood_, [0, .67, .90], [.05, .75, 1.01], CELL))
rm = sg.box(-.0400, -.0125, .0400, .0125).buffer(-.003).buffer(.003)
up_r = lambda q, h: A([0, .6750, .9760]) + np.c_[q[:, 0], q[:, 1], np.reshape(h, -1) - .20 * q[:, 1]]
H.put("body", "black", plate(rm.buffer(.0045), lambda q, h: up_r(q, h - .0010), .0280, .003, 1), mirror=False)
H.put("body", "reflector", plate(rm, lambda q, h: up_r(q, h + .003), .0040, .0010, 1))
MIDP = A([0, .5971, 1.0137])          # the plate begins where the reflector ends
H.put("body", "black", plate(sg.box(-.0500, .018, .0500, .052).buffer(.004), lambda q, h: flat_(MIDP)(q, h - .030), .0280, .0030, 1), plate(sg.box(-.092, -.067, .092, .067).buffer(.004), lambda q, h: flat_(MIDP)(q, h - .004), .004, .001, 1))

# ---------------------------------------------------------------- rear wheel, chain on its left, brake on its right
cast_wheel(H.put, "wheel-r", HUB, .0360)
at_h = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + HUB, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
H.put("wheel-r", "rim", at_h(ring_([(.0460, .045), (.0465, -.045)], 40, False)))
H.put("wheel-r", "rubber", at_h(tyre(120, 80, 16, .078, OD=2 * .2964, around=112)))
H.put("wheel-r", "groove", at_h(grooves(120, 80, 16, CUTS, 18, OD=2 * .2964, wide=.0046, turn=-1)))
brake_disc(H.put, "wheel-r", HUB, .0640, .1080, 30, .0420)
SPR = .1050
holes = shapely.unary_union([affinity.rotate(sg.Polygon([(.052, -.016), (.082, -.024), (.082, .024), (.052, .016)]).buffer(-.004).buffer(.004), 72 * k, origin=(0, 0)) for k in range(5)])
teeth = shapely.unary_union([sg.Point(0, 0).buffer(SPR - .003, 80)] + [affinity.rotate(sg.Polygon([(SPR - .006, -.0032), (SPR + .0035, -.0014), (SPR + .0035, .0014), (SPR - .006, .0032)]), 360 * k / 44, origin=(0, 0)) for k in range(44)]).difference(holes).difference(sg.Point(0, 0).buffer(.030, 24)).simplify(.0001)
CHX = -.0980
H.put("wheel-r", "alloy", plate(panels.big(teeth), lambda q, h: HUB + np.c_[CHX - np.reshape(h, -1), q[:, 0], q[:, 1]], .0050, .0006, 1), plate(panels.big(teeth), lambda q, h: HUB + np.c_[CHX + .0002 + np.reshape(h, -1), q[:, 0], q[:, 1]], .0001, 0, 1))
H.put("wheel-r", "alloy", at_h(ring_([(.0500, .040), (.0480, .0960), (.0300, .0980), (.0290, .1000)], 32, False), True))
# The chain as one band with dark links on it.
drive = A([.2180, .2270])
rr, rf_ = SPR + .001, .0300
hub2 = HUB[[2, 1]]
d_ = drive - hub2
ang, off = np.arctan2(d_[1], d_[0]), np.arccos((rr - rf_) / np.linalg.norm(d_))
aa = np.linspace(ang + off, ang - off + 2 * np.pi, 60)
bb = np.linspace(ang - off, ang + off, 16)
loop = np.vstack([hub2 + rr * np.c_[np.cos(aa), np.sin(aa)], drive + rf_ * np.c_[np.cos(bb), np.sin(bb)]])
band = sg.LinearRing(loop).buffer(.0058)
H.put("arm", "metal", plate(band.simplify(.0002), lay(CHX + .0060), .0120, .0010, 1, .02))
ring_pts = even(np.vstack([loop, loop[:1]]), 119)[:-1]
for q in ring_pts[::2]:
    if q[0] > .36: H.put("arm", "groove", flip_(plate(sg.Point(*q).buffer(.0026, 2), lay(-CHX + .0064), .0003, 0, 1)))

# ---------------------------------------------------------------- arm, casing of the motor, springs, calliper
beam = lambda x, *p, w, h: bar(line(*[A([x, y, z]) for z, y in p], n=14), oval(w, h, 12, 3.5), up=(0, 1, 0))
for s in (-1, 1): H.put("arm", "black", beam(.1280 * s, (.1900, .2350), (.4200, .2700), (.7000, .2960), w=.0140, h=.0240))
H.put("arm", "black", beam(-.1080, (.3650, .4300), (.4500, .4430), (.5800, .4400), (.7000, .4080), (.7550, .3950), w=.0170, h=.0065))
H.put("arm", "metal", tube([[-.140, *HUB[1:]], [.140, *HUB[1:]]], .0090, 10), bolt([.1400, *HUB[1:]], [1, 0, 0], .0130, .010), bolt([-.1400, *HUB[1:]], [-1, 0, 0], .0130, .010))
case = panels.rnd(sg.Polygon([(.2180, .4000), (.2350, .4420), (.2650, .4600), (.3300, .4650), (.3850, .4500), (.4150, .4150), (.4100, .3300), (.3300, .2300), (.2200, .2000), (.1700, .2300), (.1800, .3400)]), .010)
H.put("body", "alloy", plate(case, lay(.1680), .0480, .0160, 3, .03), mirror=True)
for z_, y_ in ((.2440, .4380), (.2950, .4580), (.3560, .4520), (.4000, .4220)): H.put("body", "metal", lathe([.160, y_ - .006, z_], [.170, y_ - .006, z_], [(0, .0085), (.0100, .0085), (.0104, .0060)], 14), bolt([.1690, y_ - .006, z_], [1, 0, 0], .0050, .003), mirror=True)
a_, b_ = A([.1560, .6650, .5940]), A([.1560, .3660, .6380])
d = nrm(b_ - a_)
ln = np.linalg.norm(b_ - a_)
H.put("arm", "black", spring(a_ + d * .010, a_ + d * (ln - .092), 11.0, .0235, .0042, 14, 5), lathe(a_, b_, [(0, .0001), (0, .018), (.008, .0245), (.012, .0245), (.013, .010)], 16), lathe(a_, b_, [(ln - .096, .0120), (ln - .095, .0250), (ln - .090, .0250), (ln - .088, .0190)], 18), mirror=True)
H.put("arm", "chrome", tube([a_, a_ + d * .150], .0065, 10), mirror=True)
H.put("arm", "alloy", lathe(a_, b_, [(.1450, .0070), (.1460, .0165), (ln - .088, .0165), (ln - .080, .0185), (ln - .020, .0185), (ln - .012, .0130), (ln, .0110), (ln + .004, .0001)], 18), mirror=True)
H.put("arm", "metal", bolt(b_ + [.014, .004, 0], [1, 0, 0], .0100, .008), mirror=True)
H.put("body", "black", plate(panels.rnd(sg.Polygon([(.6370, .7080), (.6100, .7030), (.5450, .6630), (.5430, .6590), (.6400, .6760)]), .003), lay(.1800), .0520, .004, 2, .02), mirror=True)
cal = melt([limb([[.0760, .3900, .7280], [.0760, .3560, .7560]], [(.0220, .0240), (.0220, .0240)], 2.6, up=(0, 0, 1)), limb([[.0800, .3650, .7000], [.0800, .3850, .7350]], [(.0080, .0140), (.0080, .0140)], 2.4)], .004)
H.put("arm", "alloy", skinned(cal, [.045, .32, .67], [.115, .43, .80], .0045, half=False), bolt([.1000, .3560, .7490], [1, 0, 0], .0110, .006), bolt([.1000, .3760, .7050], [1, 0, 0], .0090, .006))

# ---------------------------------------------------------------- the rear hugger and the hoops that carry it: they ride with the wheel
oc = side(((435, 1700), (330, 1800), (230, 1910), (160, 2030), (110, 2150), (85, 2260), (75, 2380), (78, 2480), (92, 2570)))
oc = even(oc, 40)
t = np.linspace(0, 1, 40)
hw_ = np.interp(t, [0, .06, .25, .5, .8, .95, 1], [.0300, .0480, .0740, .0830, .0760, .0600, .0400])
dp = np.interp(t, [0, .1, .3, .55, .8, 1], [.004, .034, .078, .066, .040, .006])
inw = nrm(HUB - oc * [0, 1, 1])
ss = np.linspace(-1, 1, 17)
G = np.stack([oc * [0, 1, 1] + np.c_[hw_ * np.sin(s * np.pi / 2) ** 1, 0 * t, 0 * t] + inw * (dp * abs(s) ** 3.2)[:, None] for s in ss], 1)
H.put("arm", "black", face(grid(G), (0, .35, 3)))
v, n, f = face(grid(G + inw[:, None] * .0045), (0, .35, 3))
H.put("arm", "black", (v, -n, f[:, ::-1]))
ho = sg.Polygon(zy((285, 1988), (210, 2112), (560, 2420), (640, 2490), (680, 2512), (715, 2500), (705, 2330), (690, 2240), (675, 2205), (640, 2165), (450, 2070)))
hh = sg.Polygon(zy((335, 2100), (420, 2095), (640, 2205), (652, 2225), (640, 2240), (530, 2315), (490, 2315), (305, 2170)))
hoop_ = panels.rnd(ho, .004).difference(panels.rnd(hh, .006))
hx = lambda q: np.interp(q[:, 0], [.7400, .8000, .8600, .9200, .9600], [.1660, .1600, .1420, .1020, .0740])
H.put("arm", "black", plate(hoop_, lambda q, h: np.c_[hx(q) + .0160 + np.reshape(h, -1), q[:, 1], q[:, 0]], .0160, .0045, 3, .014), mirror=True)
for px in ((590, 2322), (667, 2448)):
    p = R(px, 0)
    H.put("arm", "groove", lathe([.150, *p[1:]], [.180, *p[1:]], [(0, .0100), (float(hx(p[None, [2, 1]])[0]) + .0170 - .150, .0100), (float(hx(p[None, [2, 1]])[0]) + .0172 - .150, .0001)], 18), mirror=True)

# ---------------------------------------------------------------- belly and stands
H.put("body", "black", plate(panels.rnd(sg.Polygon([(-.2400, .1540), (.1500, .1580), (.1700, .1650), (.1750, .2000), (-.2600, .1900), (-.2750, .1700)]), .004), lay(.1150), .2300, .004, 1, .05))
LEAN = 0.17
P0 = A([-.1360, .2020, .0100])
toe = A([-.2420, .2420 * np.tan(LEAN), -.0400])
length = np.linalg.norm(toe - P0) - .0118
rest_way = nrm(A([-.03, .02, 1.0]))
free_way = nrm(toe - P0)
turn_axis, turn = nrm(np.cross(rest_way, free_way)), float(np.arccos(rest_way @ free_way))
S1 = P0 + rest_way * length
bent = lerp(P0, S1, .55) + [-.004, -.006, 0]
H.put("stand", "black", tube(line(P0 + [-.004, 0, 0], bent, S1, n=14), .0090, 8), bar(np.stack([S1 + [-.002, .004, -.030], S1 + [0, 0, .012]]), oval(.004, .013, 8, 4), up=(0, 1, 0)), tube(line(lerp(P0, S1, .66) + [-.008, .006, 0], lerp(P0, S1, .85) + [-.032, .012, 0], S1 + [-.030, .010, .004], S1 + [0, .003, .010], n=14), .0035, 6), lathe(P0 + [.012, 0, 0], P0 + [-.012, 0, 0], [(0, .016), (.022, .016), (.024, .013)], 14))
H.put("stand", "metal", bolt(P0 + [-.012, 0, 0], [-1, 0, 0], .0095, .005), spring(P0 + [-.013, .022, .0], P0 + rest_way * .085 + [-.013, .010, 0], 14, .0062, .0014, 8, 4))
H.put("body", "black", plate(panels.rnd(sg.Polygon([(-.0150, .2250), (.0350, .2250), (.0300, .1900), (.0100, .1840), (-.0050, .1900)]), .004), lay(-.1090), .0260, .002, 1))
x = .1000
K0 = A([0, .1960, .3010])
legs = [K0 + [x, 0, 0], K0 + [x, -.012, .100], K0 + [x, -.026, .235], K0 + [x + .014, -.030, .255]]
H.put("body", "black", tube(line(*legs, n=12), .0115, 8), bar(A([legs[2] + [.012, .004, -.012], legs[3] + [.008, -.002, .024]]), oval(.012, .007, 8, 4), up=(1, 0, 0)), mirror=True)
H.put("body", "black", tube([legs[1] * [-1, 1, 1], legs[1]], .0100, 8), tube([K0 + [-.128, 0, 0], K0 + [.128, 0, 0]], .0125, 8))
H.put("body", "metal", bolt(K0 + [.126, 0, 0], [1, 0, 0], .0110, .005), spring(K0 + [.118, .004, .030], K0 + [.118, .010, .120], 11, .0085, .0018, 8, 4), mirror=True)
H.put("body", "alloy", lathe([.100, .2270, .2180], [.150, .2270, .2180], [(0, .0360), (.020, .0360), (.024, .0300), (.024, .0180), (.032, .0170), (.033, .0001)], 24), mirror=True)
k_ = lambda px, x_: (lambda c, d: c.place + d * ((x_ - c.place[0]) / d[0]))(CAMS["side_black"], CAMS["side_black"].sight([px])[0])
H.put("body", "black", tube(line(K0 + [-.112, -.018, .120], [-.150, .190, .440], [-.190, .230, .452], [-.236, .300, .440], [-.246, .345, .428], [-.270, .352, .424], n=20), .0072, 8))

# ---------------------------------------------------------------- what the eye meets through the openings: a black wall behind the front wheel
ed = np.vstack([b4[:1], [[.1440, .2000, -.3330]], [[.1500, .2380, -.3580]], ARCH_ED[::-1][::6]])
A_ = even(ed, 44) + [-.003, 0, .004]
s_ = np.linspace(-1, 1, 15)
deep = np.interp(A_[:, 1], [.18, .24, .36, .50, .66], [.010, .030, .065, .110, .150])
G = np.stack([np.c_[A_[:, 0] * s, A_[:, 1] + (1 - s * s) * .03 * (A_[:, 1] > .6), A_[:, 2] + deep * (1 - np.abs(s) ** 3)] for s in s_], 1)
H.put("body", "black", face(grid(G), (0, .35, -2)))
roof = even(np.vstack([ARCH_ED[:1], [[.1500, .6700, -.6440], [.1200, .6705, -.6555], [.0600, .6665, -.6795], [.0100, .6630, -.6900]]]), 14) + [0, -.0010, .0030]
near_, far_ = roof, np.c_[roof[:, 0], np.full(14, .7000), np.full(14, -.5000)]
H.put("body", "black", face(grid(np.stack([near_, lerp(near_, far_, .5) + [0, .004, 0], far_], 1)), (0, -2, 0)), mirror=True)
across = lambda P: np.stack([P * [s, 1, 1] for s in np.linspace(-1, 1, 5)], 1)
H.put("body", "black", face(grid(across(b4[::6] + [0, -.0040, 0])), (0, -3, 0)))

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "rest.pkl", "wb"))
    json.dump(dict(stand=dict(pivot=P0.tolist(), axis=turn_axis.tolist(), angle=turn, foot=toe.tolist(), lean=LEAN), plate=dict(center=(MIDP + back * .003).tolist(), tilt=-float(np.arctan2(back[1], back[2]))), arm=[0, .2270, .2180], wheel=HUB.tolist()), open(WORK / "rest.json", "w"), indent=1)
    print(open(WORK / "rest.json").read().replace("\n", " "))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for name in ("head", "body"):
        for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): H.setdefault(k, []).extend(v)
    for v in asked("d_right", "n006"): sketch(H, v, WORK / f"r_{v}.jpg", crop=CROP.get(v))
