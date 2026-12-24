"""Everything else that hangs on the frame: seat, grab handles, lamps, badges, footrests, rear wheel with the motor beside it, springs, flap, stands."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from shapely import affinity

from body import ARCH_ED, BOX, DECK, FLANK, FLANK_ON, FRAME, INNER, LAMP, PED, SHIELD, SIGNAL, SILL, TURN, AX, AZ, PIX, SX, along, curved, fr, full, line, p1, s3, s5
from head import CUTS, FLANGE, brake_disc, cast_wheel, ring_, wheels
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
TOP = Q((2722, 1360), (2719, 1320), (2700, 1265), (2650, 1175), (2560, 1085), (2480, 1045), (2400, 1026), (2330, 1022), (2200, 1031), (2000, 1053), (1850, 1064), (1750, 1059), (1690, 1045), (1600, 1003), (1500, 965), (1470, 962), (1390, 980), (1200, 960), (900, 930), (745, 919), (700, 946), (672, 975))
LOWER = Q((2722, 1366), (2714, 1420), (2690, 1478), (2640, 1492), (2560, 1511), (2500, 1494), (2400, 1418), (2300, 1356), (2200, 1308), (2100, 1272), (1900, 1240), (1700, 1212), (1560, 1200), (1400, 1168), (1285, 1135), (1100, 1088), (900, 1040), (700, 1003), (672, 990))
Z0 = TOP[0, 2]
root = lambda z: np.sqrt(np.clip(np.asarray(z) - Z0, 0, None))
zs = Z0 + np.r_[np.linspace(0, .33, 28)[:-1] ** 2, np.linspace(.1089, TOP[-1, 2] - .04 - Z0, 44)[:-1], np.linspace(TOP[-1, 2] - .04 - Z0, TOP[-1, 2] - Z0, 12)]
at = lambda P: PchipInterpolator(np.maximum.accumulate(root(P[:, 2]) + np.arange(len(P)) * 1e-7), P[:, 1])(np.clip(root(zs), 0, root(P[-1, 2])))
hi, lo = at(TOP), at(LOWER)
hi[0] = lo[0] = (hi[0] + lo[0]) / 2
wide_ = A([(Z0, 0), (-.041, .0400), (-.030, .0660), (-.012, .0880), (.015, .1050), (.050, .1160), (.085, .1270), (.130, .1390), (.200, .1530), (.300, .1620), (.390, .1620), (.480, .1500), (.560, .1320), (.640, .1120), (.690, .0920), (.715, .0740), (TOP[-1, 2], .0420)])
w_ = PchipInterpolator(root(wide_[:, 0]), wide_[:, 1])(root(zs))
w_[0] = .0004
a = np.linspace(-np.pi / 2, np.pi / 2, 36)
rows = []
for z, h, l, w in zip(zs, hi, lo, w_):
    c, s = np.cos(a), np.sin(a)
    m = l + (h - l) * .42
    p = np.interp(z, [-.04, .10, .30, .45, .70], [2.3, 2.5, 2.7, 2.4, 2.3])
    y = np.where(s > 0, m + (h - m) * np.abs(s) ** (2 / p), m - (m - l) * np.abs(s) ** (2 / 6.0))
    lean_ = np.interp(z, [-.04, .1, .4, .7], [.10, .05, .03, .10])
    x = w * np.where(s > 0, np.abs(c) ** (2 / p), (1 - lean_ * np.abs(s)) * np.abs(c) ** (2 / 7.0))
    rows.append(np.c_[x, y, np.full(len(a), z)])
SEAT = np.stack(rows)
H.put("body", "seat", face(grid(SEAT), (3, 1.2, .3)), mirror=True)
fine = np.stack([np.stack([np.interp(np.linspace(0, len(a) - 1, 200), np.arange(len(a)), SEAT[i, :, k]) for k in range(3)], 1) for i in range(len(zs))])
fine = np.stack([np.stack([np.interp(np.linspace(0, len(zs) - 1, 420), np.arange(len(zs)), fine[:, j, k]) for k in range(3)], 1) for j in range(200)], 1)
out_n = grid(fine)[1]
out_n = out_n * np.where((out_n * (fine.reshape(-1, 3) - [0, .6, .3])).sum(1).mean() > 0, 1, -1)
space = cKDTree(fine.reshape(-1, 3))
cam = CAMS["t03"]
look = (out_n * (cam.place - fine.reshape(-1, 3))).sum(1) > 0
tree = cKDTree(cam.project(fine.reshape(-1, 3))[0][look])
for px in (((667, 432), (672, 410), (671, 385), (662, 362), (645, 339), (622, 322), (590, 318), (540, 321), (490, 325), (440, 322), (405, 312), (388, 298), (396, 283), (425, 274), (470, 271), (505, 273)),):
    i = tree.query(even(PIX(*px), 90), k=6)[1]
    P, Nn = fine.reshape(-1, 3)[look][i].mean(1), nrm(out_n[look][i].mean(1))
    P = gaussian_filter1d(P, 2.0, axis=0, mode="nearest")
    e = space.query(P)[1]
    P = P + Nn * ((fine.reshape(-1, 3)[e] - P) * Nn).sum(1)[:, None]
    side_ = nrm(np.cross(Nn, np.gradient(P, axis=0)))
    H.put("body", "groove", face(grid(np.stack([P + side_ * s + Nn * .0011 for s in (-.0011, .0011)], 1)), (3, 1, .3)), mirror=True)
    for s in (-.0042, .0042): H.put("body", "thread", face(grid(np.stack([P + side_ * (s + t) + Nn * .0016 for t in (-.0006, .0006)], 1)), (3, 1, .3)), mirror=True)
ok = (zs > .050) & (zs < .690)
base = sg.Polygon(np.vstack([np.c_[w_ * .95, zs][ok], np.c_[-w_ * .95, zs][ok][::-1]])).buffer(-.004)
H.put("body", "black", plate(base, lambda q, h: np.c_[q[:, 0], np.interp(q[:, 1], zs, lo) + np.reshape(h, -1) + .006, q[:, 1]], .022, .001, 1, .03))
# What closes the tail under the seat's end.
rear_top = np.vstack([p1[p1[:, 2] > .50]])
G = np.stack([np.stack([P * [s, 1, 1] - [0, .0090 * (1 - s**8), 0] for s in np.linspace(1, -1, 13)]) for P in rear_top[::6]])
H.put("body", "plastic", face(grid(G), (0, 3, .3)))
# The latch's dark block between the seat's nose and the box.
H.put("body", "groove", plate(sg.Polygon([(-.0040, .6170), (.0600, .6280), (.1200, .6700), (.1200, .5900), (.0040, .5900)]), lambda q, h: np.c_[.0850 + np.reshape(h, -1), q[:, 1], q[:, 0]], .1700, .003, 1, .05))

# ---------------------------------------------------------------- grab handles: one on each side, silver, drawing together behind
HA = A([(.4960, .7520, .1720), (.5200, .7640, .1780), (.5500, .7750, .1770), (.6000, .7860, .1610), (.6500, .7970, .1360), (.7000, .8070, .1030), (.7290, .8140, .0780)])
P = even(HA[:, [2, 1, 0]], 44)
k = np.linspace(0, 1, 44)
hv = np.interp(k, [0, .06, .25, .8, .95, 1], [.0020, .0060, .0165, .0150, .0110, .0040])
hw = np.interp(k, [0, .06, .25, .8, 1], [.0030, .0080, .0120, .0110, .0060])
H.put("body", "handle", bar(P, np.stack([oval(a_, b_, 20, 3.2) for a_, b_ in zip(hw, hv)]), up=(0, 1, .2)), mirror=True)
for z, y, x in ((.5250, .7420, .1620), (.6100, .7690, .1420)): H.put("body", "black", plate(sg.box(-.0180, -.0070, .0180, .0070).buffer(.002), lambda q, h: np.c_[x + .0100 + np.reshape(h, -1), y + q[:, 1] - q[:, 0] * .0, z + q[:, 0]], .0300, .002, 1), mirror=True)


# ---------------------------------------------------------------- lamps
def clear(skin, loop, finish, back="gloss", **k):
    glass, bowls = skin.lamp(loop.buffer(-.0014), .0014, .0070, **k)
    H.put("body", "lens", glass, mirror=True)
    H.put("body", finish, bowls, mirror=True)
    H.put("body", back, skin.cut(loop.buffer(.003), gap=0, inset=.0100, radius=.0005, depth=.001, cell=.02, step=.01), mirror=True)


clear(SHIELD, TURN, "turn-fr", pitch=(.0180, .0150), bowl=.8, h=.005)
clear(DECK, SIGNAL, "turn-rr", pitch=(.0140, .0110), bowl=.8, h=.004)
# The rear lamp between the flanks: red glass all over, two bright strips along the flanks and one tapering field in the middle.
area = full(LAMP).buffer(0)
L_ = lambda *uv: sg.Polygon([(u * LAMP.F.pu[-1], v * LAMP.F.pv[-1]) for u, v in uv]).buffer(0)
glass = LAMP.over(area).buffer(-.0010)
H.put("body", "cover", LAMP.slab(glass, .0010, .0002, 0, .02, 1))
H.put("body", "lens", LAMP.slab(glass, .0022, -.0072, .0010, .010, 1))
over_lens = lambda q, z: LAMP.spread(q, np.reshape(z, (-1, 1)) + .0072)
ed = LAMP.on(LAMP.S.eval(np.linspace(.02, .93, 60), np.full(60, .90)), n=60)
inn = LAMP.on(LAMP.S.eval(np.linspace(.05, .90, 60), np.full(60, .62)), n=60)
strip = panels.big(sg.Polygon(np.vstack([ed, inn[::-1]])).buffer(0).buffer(-.0008))
at_l = lambda q, z: LAMP.spread(q, np.reshape(z, (-1, 1)) + .0072)
H.put("body", "tail", reflector(strip, at_l, .0056, (.0120, .0100), bowl=.7, h=.005), mirror=True)
hf = LAMP.on(LAMP.S.eval(np.linspace(.12, .80, 40), np.interp(np.linspace(0, 1, 40), [0, .12, 1], [.22, .36, .20])), n=40)
mid_f = LAMP.over(sg.Polygon(np.vstack([[[hf[0, 0], 0]], hf, [[hf[-1, 0], 0]]])).buffer(0)).buffer(-.0006)
H.put("body", "brake", reflector(panels.big(mid_f), over_lens, .0058, (.0120, .0110), (1, 0), bowl=.9, h=.005))
edge_b = sg.LineString(np.vstack([[[hf[0, 0], 0]], hf, [[hf[-1, 0], 0]]])).buffer(.0014)
H.put("body", "groove", LAMP.slab(panels.big(LAMP.over(edge_b.intersection(area)).buffer(0)) if hasattr(LAMP.over(edge_b.intersection(area)), "geoms") else LAMP.over(edge_b.intersection(area)), .0010, -.0062, 0, .01, 1))
# Under it the housing closes over the flap.
G = np.stack([np.stack([A([s, y, z - 2.2 * s * s]) for s in np.linspace(-.0190, .0190, 9)]) for y, z in ((.5090, .9280), (.4990, .9230), (.4920, .8850))])
H.put("body", "cover", face(grid(G), (0, -.4, 3)))

# ---------------------------------------------------------------- badge plate on the shield, VENTO on the flanks, small badge over the rear lamp
def middle(*xy):
    q = fr(*[(max(x, .0004), y) for x, y in xy])
    q[A([x for x, _ in xy]) == 0, 1] = 0
    return SHIELD.over(sg.Polygon(q).buffer(0))


u_top = 0.0006
half = fr((.0560, .9060), (.0500, .8860), (.0430, .8640), (.0340, .8400), (.0310, .8370), (.0150, .8295), (.0004, .8225))
half = np.vstack([[[u_top, 0]], [[u_top, half[0, 1] + .001]], half, [[half[-1, 0], 0]]])
H.put("body", "gloss", SHIELD.slab(SHIELD.over(sg.Polygon(half).buffer(0)).buffer(-.002).buffer(.002), .0050, .0010, .0018, .008, 3))
H.put("body", "chrome", SHIELD.slab(middle((0, .8505), (.0060, .8560), (.0278, .8855), (.0262, .8880), (.0205, .8850), (.0040, .8690), (0, .8665)), .0030, -.0036, .0012, .006, 2))
H.put("body", "silver", SHIELD.slab(middle((0, .8345), (.0262, .8465), (.0258, .8485), (.0225, .8480), (0, .8372)), .0012, -.0036, .0004, .006, 1))
LETTER = {"V": [[(0, 1), (.42, 0), (.56, 0), (.98, 1)]], "E": [[(.92, 1), (.10, 1), (0, .86), (0, 0), (.86, 0)], [(0, .5), (.80, .5)]], "N": [[(0, 0), (0, 1), (.80, 1), (.90, .88), (.90, 0)]], "T": [[(0, 1), (1.0, 1)], [(.5, 1), (.5, 0)]], "O": [[(0, 0), (.86, 0), (.96, .14), (.96, 1), (.10, 1), (0, .86), (0, 0)]]}


def written(skin, text, p0_, p1_, high, left, finish):
    """A word from place p0_ to p1_ of its middle line, `high` metres, leaning forwards. Both on the right half; `left` makes the other side's, which reads forwards too."""
    p = skin.on(A([p0_, lerp(A(p0_), A(p1_), .5), p1_]), n=3)
    ex = p[2] - p[0]
    long_ = np.linalg.norm(ex)
    ex /= long_
    ey = A([-ex[1], ex[0]])
    if ey[1] < 0: ey = -ey
    widths = [max(u for l in LETTER[c] for u, _ in l) for c in text]
    k_, x = long_ / (sum(widths) + .34 * (len(text) - 1)), 0
    for c, w in zip(text, widths):
        g = shapely.unary_union([sg.LineString([(x + u + (v_ - .5) * .35 * high / k_, v_ * high / k_) for u, v_ in l]).buffer(.095, cap_style="flat", join_style="mitre") for l in LETTER[c]])
        poly = shapely.transform(g, lambda q: p[0] + (q[:, 0] * k_)[:, None] * ex + (q[:, 1] * k_ - high / 2)[:, None] * ey)
        for one in getattr(poly, "geoms", [poly]):
            m = skin.raised(sg.polygon.orient(one), .0024, .0004, .0006, .010, 1)
            H.put("body", finish, flip_(m) if left else m)
        x += w + .34


a_, b_ = [.143, .5020, .7160], [.088, .5210, .8350]
written(FLANK, "VENTO", a_, b_, .0200, True, "chrome")
written(FLANK, "VENTO", b_, a_, .0200, False, "chrome")
half = DECK.on(A([[x, np.interp(z, [.70, .80], [.70, .66]), z] for x, z in ((.0004, .7560), (.0030, .7520), (.0210, .7180), (.0195, .7165), (.0165, .7190), (.0004, .7420))]))
half[[0, -1], 1] = 0
H.put("body", "chrome", DECK.slab(DECK.over(sg.Polygon(half).buffer(0)), .0016, .0002, .0004, .008, 1))
u_ = float(DECK.on(A([[0, .672, .7750], [0, .671, .7760]]))[0, 0])
for p in word("VINFAST", .0085, .70, .16): H.put("body", "chrome", DECK.slab(affinity.translate(affinity.affine_transform(p, [0, -1, 1, 0, 0, 0]), u_, 0), .0012, .0002, .0003, .01, 1))

# ---------------------------------------------------------------- lock, screws, two stickers
lz = lambda y: np.interp(y, [.60, .64, .68, .72], [-.3205, -.3170, -.3120, -.3020])
lock = panels.rnd(sg.Polygon([(-.0340, .6400), (.0340, .6400), (.0360, .7060), (.0300, .7090), (-.0300, .7090), (-.0360, .7060)]), .004)
H.put("body", "black", plate(lock, lambda q, h: np.c_[q[:, 0], q[:, 1], lz(q[:, 1]) + .0090 + np.reshape(h, -1)], .0130, .0030, 2, .02))
H.put("body", "gloss", plate(panels.rnd(sg.box(-.0230, .6500, .0230, .6860), .006), lambda q, h: np.c_[q[:, 0], q[:, 1], lz(q[:, 1]) + .0102 + np.reshape(h, -1)], .0012, .0004, 1, .02))
H.put("body", "black", bar(A([[-.0170, .6900, -.3010], [-.0170, .6640, -.2950], [0, .6560, -.2930], [.0170, .6640, -.2950], [.0170, .6900, -.3010]]), oval(.0045, .0030, 8, 3), up=(0, 1, 0)))
for px in ((3475, 897), (3728, 1630)):
    c = INNER.seen("d_right", PIX(px, px))[0]
    H.put("body", "groove", INNER.raised(sg.Point(c).buffer(.0085, 5), .0006, .0002, 0, .01), mirror=True)
# What the stickers say is left out.
c = BOX.seen("t03", PIX((672, 482), (672, 510)))
for (cu, cv_), hu, hv_ in ((c[0], .0075, .0170), (c[1], .0170, .0160)):
    H.put("body", "label", BOX.raised(sg.box(cu - hu, cv_ - hv_, cu + hu, cv_ + hv_), .0009, .0002, 0, .006, 1))

# ---------------------------------------------------------------- footrests folded into their pockets, silver
H.put("body", "groove", SILL.cut(FRAME.buffer(.003), gap=0, inset=.0220, radius=.001, depth=.002, cell=.02, step=.01), mirror=True)
lever = panels.rnd(sg.Polygon(zy((1665, 2003), (1690, 1992), (1745, 2010), (1905, 2085), (1935, 2085), (2020, 2125), (2028, 2145), (1995, 2212), (1970, 2222), (1905, 2195), (1890, 2168), (1780, 2110), (1690, 2040))), .003)
sx = lambda q: np.interp(q[:, 0], [.20, .25, .30, .36], [.1960, .1990, .2010, .1990])
H.put("body", "handle", plate(lever, lay(lambda q: sx(q) + .0080), .0160, .0045, 3, .012), mirror=True)
H.put("body", "black", plate(panels.rnd(sg.Polygon(zy((1920, 2100), (2010, 2140), (1985, 2205), (1905, 2180))), .002), lay(lambda q: sx(q) - .0020), .0180, .001, 1, .03), mirror=True)

# ---------------------------------------------------------------- rear wheel
HUB = A([0, .2364, .6645])
at_h = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + HUB, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
cast_wheel(H.put, "wheel-r", HUB, .0420)
H.put("wheel-r", "rim", at_h(ring_([(.0420, .046), (.0425, -.046)], 40, False)))
H.put("wheel-r", "rubber", at_h(tyre(120, 70, 12, .088, OD=2 * .2364, around=104)))
CUT_R = [[(.08, .00), (.20, .35), (.42, .62), (.72, .72)], [(-.08, .50), (-.20, .85), (-.42, 1.12), (-.72, 1.22)], [(.62, .20), (.80, .38), (.96, .42)], [(-.62, .70), (-.80, .88), (-.96, .92)]]
H.put("wheel-r", "groove", at_h(grooves(120, 70, 12, CUT_R, 18, OD=2 * .2364, wide=.0050, turn=-1)))
brake_disc(H.put, "wheel-r", HUB, .0640, .0980, 30, .0400)

# ---------------------------------------------------------------- the arm: on its left the motor in a case of its own, on its right a cover. All of it rides with the wheel
arm_l = panels.rnd(sg.Polygon([(.2060, .1950), (.2250, .2150), (.2500, .2450), (.2750, .2690), (.3200, .2850), (.3700, .3010), (.4400, .3200), (.5480, .3370), (.5700, .3300), (.5900, .2500), (.5700, .1700), (.5480, .1640), (.4900, .1760), (.4300, .1830), (.3300, .1840), (.2110, .1800)]), .004)
xl = lambda q: np.interp(q[:, 0], [.20, .30, .45, .60], [.1000, .1080, .1150, .1200])
H.put("arm", "case", flip_(plate(arm_l, lay(lambda q: xl(q) + .0320), .0320, .0140, 4, .018)))
H.put("arm", "groove", flip_(plate(panels.big(sg.LineString([(.3630, .2350), (.4400, .2110), (.5220, .1800)]).buffer(.0014)), lay(lambda q: xl(q) + .0325), .0006, 0, 1, .01)))
M = A([0, .2505, .5670])
mot = panels.rnd(sg.Point(M[2], M[1]).buffer(.0880, 40).union(sg.Polygon([(.5470, .3340), (.5590, .3470), (.5900, .3420), (.5700, .3100)])).union(sg.Polygon([(.5470, .1660), (.5580, .1530), (.5850, .1580), (.5700, .1900)])), .004)
H.put("arm", "case", flip_(plate(mot, lay(.1540), .0420, .0080, 3, .030)))
H.put("arm", "case", lathe(M + [-.150, 0, 0], M + [-.200, 0, 0], [(0, .0640), (.0100, .0640), (.0170, .0600), (.0190, .0540), (.0180, .0480), (.0150, .0465), (.0150, .0440), (.0170, .0425), (.0190, .0400), (.0195, .0001)], 56))
v_ = sg.Polygon([(0, -.0140), (.0050, -.0060), (.0175, .0260), (.0140, .0240), (0, -.0020), (-.0140, .0240), (-.0175, .0260), (-.0050, -.0060)])
H.put("arm", "chrome", plate(v_, lambda q, h: np.c_[M[0] - .1712 - np.reshape(h, -1), M[1] + q[:, 1], M[2] + q[:, 0]], .0016, .0004, 1))
gear = panels.rnd(sg.Point(.6700, .2360).buffer(.0560, 32).union(sg.Polygon([(.6000, .1850), (.6700, .1750), (.7000, .2000), (.6900, .3000), (.6300, .3150)])), .006)
H.put("arm", "case", flip_(plate(gear, lay(.1280), .0560, .0100, 3, .030)))
for z_, y_, x_ in ((.5620, .3440, .1520), (.6320, .3200, .1520), (.6620, .2505, .1520), (.6310, .1825, .1520), (.5600, .1580, .1520), (.6850, .2780, .1270), (.6695, .1880, .1270), (.6950, .2150, .1270)):
    H.put("arm", "case", lathe([-x_ + .010, y_, z_], [-x_ - .010, y_, z_], [(0, .0095), (.0120, .0095), (.0125, .0060)], 14))
    H.put("arm", "metal", bolt([-x_ - .0015, y_, z_], [-1, 0, 0], .0062, .005))
H.put("arm", "metal", lathe([-.1000, .2230, .2360], [-.1400, .2230, .2360], [(0, .0200), (.0360, .0200), (.0375, .0150), (.0370, .0001)], 24))
cov = panels.rnd(sg.Polygon(zy((600, 2445), (640, 2432), (1000, 2365), (1035, 2345), (1060, 2325), (1130, 2305), (1270, 2285), (1500, 2292), (1590, 2284), (1640, 2262), (1780, 2335), (1900, 2408), (1980, 2500), (2042, 2600), (2045, 2625), (2020, 2638), (1700, 2665), (1570, 2673), (1500, 2655), (1430, 2632), (1200, 2612), (850, 2585), (690, 2566), (660, 2555), (605, 2475))), .004)
xr = lambda q: np.interp(q[:, 0], [.21, .30, .45, .60, .81], [.1200, .1340, .1400, .1380, .1180])
H.put("arm", "case", plate(cov, lay(lambda q: xr(q) + .0420), .0420, .0200, 5, .018))
H.put("arm", "groove", plate(panels.rnd(sg.Polygon([(.2190, .2150), (.2580, .2050), (.2700, .2300), (.2550, .2480), (.2400, .2480)]), .004), lay(lambda q: xr(q) + .0424), .0010, 0, 1, .02))
H.put("arm", "metal", tube([[-.120, *HUB[1:]], [.125, *HUB[1:]]], .0090, 8))
# What fills the gap between the body and the arm: the bracket that carries both.
H.put("body", "black", plate(panels.rnd(sg.Polygon([(.4500, .4150), (.3000, .3400), (.2000, .2700), (.1650, .1800), (.1850, .1560), (.2050, .1700), (.2600, .2500), (.3600, .3020), (.4900, .3400), (.5400, .3560), (.5000, .3800)]), .006), lambda q, h: np.c_[.0900 + np.reshape(h, -1), q[:, 1], q[:, 0]], .1800, .004, 1, .05))
# Springs with silver coils, on both sides.
a_, b_ = A([.1070, .4500, .6300]), A([.1240, .3360, .6640])
d = nrm(b_ - a_)
ln = np.linalg.norm(b_ - a_)
H.put("arm", "alloy", spring(a_ + d * .008, a_ + d * (ln - .030), 5.6, .0225, .0046, 14, 5), lathe(a_, b_, [(ln - .036, .0100), (ln - .034, .0235), (ln - .028, .0235), (ln - .026, .0150), (ln - .012, .0150), (ln - .010, .0001)], 18), mirror=True)
H.put("arm", "metal", tube([a_, b_], .0070, 10), bolt(b_ + [.012, 0, 0], [1, 0, 0], .0110, .008), mirror=True)
H.put("arm", "alloy", plate(panels.rnd(sg.Polygon([(.6480, .3600), (.6700, .3660), (.6900, .3000), (.6850, .2700), (.6600, .2700), (.6500, .3200)]), .004), lay(.1170), .0120, .003, 2, .03), mirror=True)
cal = melt([limb([[.0780, .3080, .7330], [.0780, .2800, .7700]], [(.0210, .0230), (.0210, .0220)], 2.6, up=(0, 0, 1)), limb([[.0800, .3150, .6900], [.0800, .3000, .7300]], [(.0080, .0140), (.0080, .0140)], 2.4)], .004)
H.put("arm", "black", skinned(cal, [.045, .24, .67], [.115, .35, .82], .0045, half=False))
H.put("arm", "metal", lathe([.0960, .3040, .7440], [.1060, .3040, .7440], [(0, .0170), (.0060, .0170), (.0070, .0150), (.0060, .0001)], 22), bolt([.0980, .3300, .7060], [1, 0, 0], .0090, .006))

# ---------------------------------------------------------------- flap and plate holder
top_f = limb([[0, .4970, .7950], [0, .4800, .8350]], [(.0580, .0160), (.0580, .0200)], 3.4)
flap = limb([[0, .4780, .8400], [0, .4300, .8660], [0, .3700, .9050], [0, .3160, .9460], [0, .2980, .9600]], [(.0580, .0200), (.0570, .0170), (.0540, .0120), (.0510, .0080), (.0480, .0060)], 3.8, up=(0, 0, 1))
H.put("body", "holder", skinned(melt([top_f, flap], .006), [0, .27, .76], [.075, .54, 1.0], CELL))
upw = nrm(A([0, .0400, -.0290]))
back = nrm(np.cross([1, 0, 0], upw))
back = back if back[2] > 0 else -back
MIDP = A([0, .3950, .9120])
flat_ = lambda c: (lambda q, h: A(c) + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * upw + (np.reshape(h, (-1, 1))) * back)
for s in (-.0400, .0400): H.put("body", "black", plate(sg.box(s - .0080, -.0060, s + .0080, .0180).buffer(.003), lambda q, h: flat_(MIDP)(q, h - .0085), .0200, .0030, 1))
H.put("body", "black", plate(sg.box(-.092, -.067, .092, .067).buffer(.004), lambda q, h: flat_(MIDP)(q, h - .004), .004, .001, 1))
rm = sg.box(-.0360, -.0100, .0360, .0100).buffer(.002)
up_r = lambda q, h: A([0, .4750, .8850]) + np.c_[q[:, 0], q[:, 1], np.reshape(h, -1) - .30 * q[:, 1]]
H.put("body", "reflector", plate(rm, up_r, .0100, .0020, 2))
H.put("body", "black", plate(rm.buffer(.003), lambda q, h: up_r(q, h - .0060), .0260, .002, 1))
g_a = np.radians(np.linspace(95, 172, 18))
G = np.stack([np.stack([A([.0740 * s, HUB[1] + (.2620 - .026 * abs(s) ** 4) * np.sin(t), HUB[2] + (.2620 - .026 * abs(s) ** 4) * np.cos(t)]) for s in np.linspace(-1, 1, 11)]) for t in g_a])
H.put("body", "black", face(grid(G), (0, .9, .2)))

# ---------------------------------------------------------------- stands
LEAN = 0.18
P0 = A([-.1400, .1500, -.0050])
toe = A([-.2280, .2280 * np.tan(LEAN), -.0450])
length = np.linalg.norm(toe - P0) - .0118
rest_way = nrm(A([-.03, .02, 1.0]))
free_way = nrm(toe - P0)
turn_axis, turn = nrm(np.cross(rest_way, free_way)), float(np.arccos(rest_way @ free_way))
S1 = P0 + rest_way * length
H.put("stand", "black", tube(line(P0 + [-.004, 0, 0], lerp(P0, S1, .55) + [-.004, -.004, 0], S1, n=12), .0085, 8), bar(np.stack([S1 + [-.002, .004, -.026], S1 + [0, 0, .012]]), oval(.004, .013, 8, 4), up=(0, 1, 0)), lathe(P0 + [.012, 0, 0], P0 + [-.012, 0, 0], [(0, .016), (.022, .016), (.024, .013)], 14))
H.put("stand", "metal", bolt(P0 + [-.012, 0, 0], [-1, 0, 0], .0095, .005), spring(P0 + [-.013, .018, .0], P0 + rest_way * .070 + [-.013, .010, 0], 12, .0062, .0014, 8, 4))
H.put("body", "black", plate(panels.rnd(sg.Polygon([(-.0300, .1800), (.0300, .1800), (.0220, .1400), (.0050, .1320), (-.0180, .1380)]), .003), lay(-.1130), .0260, .002, 1))
x = .1000
K0 = A([0, .1660, .3330])
legs = [K0 + [x, 0, 0], K0 + [x, -.010, .090], K0 + [x, -.030, .185], K0 + [x + .012, -.034, .203]]
H.put("body", "black", tube(line(*legs, n=12), .0110, 8), bar(A([legs[2] + [.010, .004, -.012], legs[3] + [.006, -.002, .022]]), oval(.012, .007, 8, 4), up=(1, 0, 0)), mirror=True)
H.put("body", "black", tube([legs[1] * [-1, 1, 1], legs[1]], .0095, 8), tube([K0 + [-.120, 0, 0], K0 + [.120, 0, 0]], .0115, 8))
H.put("body", "metal", bolt(K0 + [.118, 0, 0], [1, 0, 0], .0095, .005), mirror=True)
H.put("body", "metal", spring(K0 + [.112, -.002, .030], K0 + [.112, .004, .105], 11, .0080, .0018, 8, 4))
H.put("body", "black", tube(line(K0 + [-.108, -.012, .100], [-.150, .140, .455], [-.185, .160, .480], [-.192, .220, .500], [-.196, .262, .512], [-.222, .268, .514], n=20), .0068, 8))

# ---------------------------------------------------------------- what the eye meets through the openings
near_ = FLANK.on(A([[.13, .56, .70], [.13, .561, .70]]))[0, 0]
dark = FLANK.cut(FLANK_ON.buffer(-.012).intersection(sg.box(-1, -1, near_, 9)), gap=0, inset=.0145, radius=.0005, depth=.001, cell=.05, step=.03)
H.put("body", "black", (dark[0], -dark[1], dark[2][:, ::-1]), mirror=True)
H.put("body", "black", plate(sg.Polygon([(.1300, .3000), (.2300, .2600), (.4000, .4000), (.5600, .4250), (.6700, .4700), (.6700, .6300), (.1300, .6200)]), lambda q, h: np.c_[.1000 + np.reshape(h, -1), q[:, 1], q[:, 0]], .2000, .004, 1, .05))
# Behind the front wheel a black wall closes the body between shield, sills and belly.
A_ = even(np.vstack([[[.0900, .1520, -.3780]], [[.1250, .1600, -.3880]], ARCH_ED[::-1][::6]]), 44) + [-.003, 0, .004]
s_ = np.linspace(-1, 1, 15)
deep = np.interp(A_[:, 1], [.15, .24, .36, .50, .59], [.012, .035, .070, .120, .160])
G = np.stack([np.c_[A_[:, 0] * s, A_[:, 1] + (1 - s * s) * .01 * (A_[:, 1] > .5), A_[:, 2] + deep * (1 - np.abs(s) ** 3)] for s in s_], 1)
H.put("body", "black", face(grid(G), (0, .35, -2)))
across = lambda P: np.stack([P * [s, 1, 1] for s in np.linspace(-1, 1, 5)], 1)
under = np.c_[np.interp(np.linspace(-.375, .175, 24), [-.375, -.30, .10, .175], [.1050, .1250, .1270, .1250]), np.full(24, .1500), np.linspace(-.375, .175, 24)]
H.put("body", "black", face(grid(across(under)), (0, -3, 0)))
back_w = np.vstack([[[.1280, .1500, .1760]], [[.1580, .1720, .1780]], [[.1850, .2150, .2050]], [[.1900, .2700, .2500]], [[.1900, .3400, .3500]], [[.1880, .3800, .4300]]])
H.put("body", "black", face(grid(across(even(back_w, 14) + [-.0060, 0, -.0060])), (0, -.3, 3)))

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "rest.pkl", "wb"))
    json.dump(dict(stand=dict(pivot=P0.tolist(), axis=turn_axis.tolist(), angle=turn, foot=toe.tolist(), lean=LEAN), plate=dict(center=(MIDP + back * .003).tolist(), tilt=-float(np.arctan2(back[1], back[2]))), arm=[0, .2230, .2360], wheel=HUB.tolist()), open(WORK / "rest.json", "w"), indent=1)
    print(open(WORK / "rest.json").read().replace("\n", " "))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for name in ("head", "body"):
        for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): H.setdefault(k, []).extend(v)
    for v in asked("d_right", "t05"): sketch(H, v, WORK / f"r_{v}.jpg", crop=CROP.get(v))
