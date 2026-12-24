"""The painted body of the Evo200: sheets over measured lines, and the panels cut from them."""
from kit import *
import shapely
import shapely.geometry as sg

from vehicles import panels
from vehicles.shapes import even, face, grid, join, lerp, nrm
from vehicles.twowheel import Skin, loft, plate, walk

H = Heap()
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
PIX = lambda *p: A(p, float)
full = lambda s: sg.box(s.F.pu[0], s.F.pv[0], s.F.pu[-1], s.F.pv[-1])

# ---------------------------------------------------------------- the seam under the flank, dipping from the footboard
DIP = side(PIX((1746, 1912), (1743, 1935), (1731, 1955), (1712, 1973), (1684, 1981), (1600, 1977), (1507, 1971), (1400, 1967), (1301, 1965)), A([.2085, .2095, .2105, .212, .2135, .216, .2155, .211, .206]))

# ---------------------------------------------------------------- flank and tail
# Four lines leave the tip of the footboard and meet again round the tail: the lower edge, the widest line, the soft shoulder, and the edge under
# the seat. The widest is measured at the footrest's pocket only; elsewhere it is a bulge that the outlines from behind agree with.
arch, seam, box = LINE["arch"], LINE["seam_tail"], LINE["seam_box"]
seam = seam[seam[:, 0] > 0.004]
tail = side(PIX((324, 1453), (311, 1480), (297, 1507), (293, 1530), (296, 1552), (308, 1567)))
under = LINE["under_seat"][::-1]
F_LOW = line(DIP, arch[(arch[:, 2] > 0.34) & (arch[:, 0] > 0.06)], tail[-1])
F_TOP = line(box[::-1], under[(under[:, 2] > box[0, 2] + 0.02) & (under[:, 2] < 0.57)], seam[seam[:, 2] > 0.595], tail[0])
F_HAUNCH = line(MARK["mat_tipR"], LINE["haunch"], MARK["signal_endR"] + [0.004, 0.012, 0], [0.05, .586, .862], lerp(tail[0], tail[2], 0.35))
F_WIDE = line([.2125, .345, .05], MARK["pocket_lowR"], MARK["pocket_backR"], [.219, .470, .42], [.199, .520, .56], [.170, .548, .68], [.130, .557, .79], [.085, .556, .855], [.045, .553, .882], tail[3])
AT = [0, .22, .40, .60, .75, .88, 1]
marks = lambda *q: list(zip(AT, q))
f = [walk(F_LOW, marks(0, [.211, .312, .27], [.203, .385, .42], [.176, .455, .634], [.155, .489, .74], [.08, .523, .86], 1)),
     walk(F_WIDE, marks(0, [.226, .40, .26], [.219, .47, .42], [.178, .54, .65], [.143, .555, .76], [.07, .555, .87], 1)),
     walk(F_HAUNCH, marks(0, [.19, .54, .19], [.176, .628, .40], [.158, .625, .63], [.125, .61, .75], [.05, .586, .862], 1)),
     walk(F_TOP, marks(0, [.13, .636, .14], [.151, .694, .39], [.128, .69, .63], [.115, .65, .75], [.065, .595, .85], 1))]
FL = loft(f, [0, 0.40, 0.74, 1], knots=(np.r_[0, .08, .16, .24, .33, .44, .56, .68, .78, .86, .92, .96, 1], 7))
FLANK = Skin(FL, CAMS)
# What borders on the flank takes its edges as they came out, not as they were measured, or smoothing would open the seams.
TOP_ED, LOW_ED = FL.eval(np.linspace(0, 1, 400), np.ones(400)), FL.eval(np.linspace(0, 1, 400), np.zeros(400))

# ---------------------------------------------------------------- front shield
arch_f, rim, mat = LINE["wheel_arch"], LINE["rim"], LINE["mat"]
nose = side(PIX((2826, 1474), (2845, 1462), (2853, 1448), (2853, 1425), (2843, 1390), (2800, 1300), (2745, 1212), (2680, 1125), (2600, 1018), (2560, 975), (2450, 880), (2392, 829)))
strip = mat[(mat[:, 1] > 0.38) & (mat[:, 2] < -0.3)]
S_FRONT = line(MARK["seam_frontR"], arch_f[::-1][(arch_f[::-1][:, 1] > 0.37) & (arch_f[::-1][:, 0] > 0.02)], nose)
S_BACK = line(MARK["seam_matR"], strip, rim[::-1][(rim[::-1][:, 1] > 0.585) & (rim[::-1][:, 1] < 0.90)], [.150, .908, -.297], [.105, .928, -.278])
S_TURN = line([.1935, .359, -.383], [.1925, .45, -.425], [.189, .54, -.463], [.186, .60, -.477], MARK["turn_lowR"], MARK["turn_topR"], [.140, .895, -.312], [.096, .930, -.285])
S_IN = line([.181, .359, -.400], [.172, .47, -.466], [.125, .558, -.527], [.105, .60, -.558], [.103, .68, -.514], [.095, .829, -.405], [.075, .915, -.325], [.055, .934, -.303])
at = [0, .22, .40, .50, .66, .88, 1]
m = lambda *q: list(zip(at, q))
g = [walk(S_FRONT, m(0, [.165, .47, -.49], [0, .557, -.585], [0, .60, -.584], [0, .685, -.535], [0, .83, -.425], 1)), walk(S_IN, m(0, [.172, .47, -.466], [.125, .558, -.527], [.105, .60, -.558], [.103, .685, -.51], [.095, .829, -.405], 1)),
     walk(S_TURN, m(0, [.192, .47, -.434], [.188, .565, -.47], [.186, .60, -.477], [.175, .683, -.458], [.163, .829, -.356], 1)), walk(S_BACK, m(0, [.205, .47, -.38], [.21, .572, -.416], [.219, .61, -.425], [.22, .70, -.40], [.205, .835, -.335], 1))]
SH = loft(g, [0, 0.42, 0.80, 1], knots=(np.r_[0, .1, .2, .28, .34, .38, .42, .46, .5, .56, .66, .78, .89, 1], np.r_[0, .2, .42, .62, .76, .86, 1]))
SHIELD = Skin(SH, CAMS)


# ---------------------------------------------------------------- band under the footboard
mat_ = mat[mat[:, 2] > MARK["seam_matR"][2]][::-1]                # from the front back to the tip
belly = LINE["belly"][::-1]
B_TOP = line(MARK["seam_frontR"], MARK["seam_matR"], mat_[mat_[:, 2] < .030], LOW_ED[(LOW_ED[:, 2] < .285)])
B_LOW = line(MARK["belly_frontR"], belly[(belly[:, 2] > -.30) & (belly[:, 2] < .19)], MARK["belly_backR"])
at = [0, .12, .45, .70, .80, 1]
m = lambda *q: list(zip(at, q))
b_ = [walk(B_LOW, m(0, [.174, .228, -.26], [.187, .2245, -.10], [.187, .2245, .06], [.189, .2245, .13], 1)), walk(B_TOP, m(0, MARK["seam_matR"], [.192, .315, -.12], [.2075, .337, .04], [.2135, .302, .09], 1))]
swell = np.interp(np.linspace(0, 1, 241), [0, .1, .3, .75, 1], [.004, .006, .010, .008, .003])[:, None] * A([1.0, 0, 0])
BAND = Skin(loft([b_[0], lerp(*b_, .38) + swell, lerp(*b_, .72) + swell * .8, b_[1]], [0, .38, .72, 1], knots=(np.r_[0, .06, .12, .2, .3, .42, .54, .64, .70, .75, .80, .88, 1], 6)), CAMS)

# ---------------------------------------------------------------- box under the seat's nose
front_ = LINE["box_front"]
zf = lambda y: np.interp(y, front_[::-1, 1], front_[::-1, 2])
ys = np.linspace(.345, .60, 241)
b_ed = TOP_ED[(TOP_ED[:, 2] < .16) & (TOP_ED[:, 1] < .612)]
b_ed = b_ed[np.argsort(b_ed[:, 1])]
bx = np.stack([np.interp(ys, b_ed[:, 1], b_ed[:, k]) for k in range(3)], 1)
mid_ = np.c_[0 * ys, ys, zf(ys)]
wide_ = bx[:, 0]
depth_ = bx[:, 2] - mid_[:, 2]
e_ = lambda t, d: np.c_[wide_ * t, ys, mid_[:, 2] + depth_ * d]
BOX = Skin(loft([mid_, e_(.35, .03), e_(.68, .17), e_(.88, .47), bx], [0, .30, .58, .80, 1], knots=(8, np.r_[0, .2, .4, .55, .7, .82, .92, 1]), middle=True), CAMS)

# ---------------------------------------------------------------- deck of the tail, between the two seams
deck = side(PIX((785, 1207), (700, 1213), (640, 1224), (590, 1255), (500, 1321), (430, 1367), (360, 1416), (324, 1453)))
edge_ = line(TOP_ED[TOP_ED[:, 2] > .575])
at = [0, .30, .55, .80, 1]
m = lambda *q: list(zip(at, q))
d0 = walk(line(deck), m(0, side(PIX((640, 1224),))[0], side(PIX((500, 1321),))[0], side(PIX((400, 1388),))[0], 1))
d1 = walk(edge_, m(0, [.127, .69, .64], [.115, .645, .755], [.088, .607, .828], [.004, .58, .862]))
DECK = Skin(loft([d0, lerp(d0, d1, .5) + np.interp(np.linspace(0, 1, 241), [0, .3, .8, 1], [.002, .003, .003, 0])[:, None] * A([0, 1, .3]), d1], [0, .5, 1], knots=(np.r_[0, .1, .2, .27, .33, .39, .45, .51, .57, .62, .67, .72, .77, .82, .86, .90, .93, .96, .98, 1], 6), middle=True), CAMS)

# ---------------------------------------------------------------- the shield's inner side: a flat face, and the steering post standing out of it
vee, neck = LINE["vee"], LINE["neck"]
ys = np.linspace(.385, .926, 241)
back_ = SH.eval(np.linspace(0, 1, 300), np.ones(300))          # the edge of the shield as it came out
outer = np.vstack([vee, back_[back_[:, 1] > .585]])
outer = outer[np.argsort(outer[:, 1])]
o_ = np.stack([np.interp(ys, outer[:, 1], outer[:, k]) for k in range(3)], 1)
order = np.argsort(neck[:, 1])
c_ = np.c_[0 * ys, ys, np.interp(ys, neck[order, 1], neck[order, 2])]
c_[ys > .85, 2] = np.interp(ys[ys > .85], [.85, .926], [c_[np.searchsorted(ys, .85), 2], -.300])
key_x, key_z = MARK["key"][[0, 2]]
t = np.linspace(0, 1, 241)
post = lambda x, d: np.c_[np.minimum(x, o_[:, 0] * x / .20), ys, c_[:, 2] + (o_[:, 2] - c_[:, 2]) * d]
INNER = Skin(loft([c_, post(.045, .03), post(.080, .16), post(.115, .44), post(.155, .74), o_], [0, .20, .36, .52, .72, 1], knots=(10, np.r_[0, .15, .27, .36, .45, .55, .7, .85, 1]), middle=True), CAMS)

# ---------------------------------------------------------------- footboard and the black wedge up the shield
lip = .013
S_ = line(mat[mat[:, 2] < -.30][::-1][:1], n=2) if False else mat[mat[:, 2] <= MARK["seam_matR"][2] + .012][::-1]
wedge_out = S_[::-1] if S_[0, 1] < S_[-1, 1] else S_            # from the top down
KNEE_OUT, KNEE_IN = wedge_out[-1], A([0, .349, -.262])
v_ = vee if vee[0, 1] > vee[-1, 1] else vee[::-1]
w0 = walk(line(wedge_out, KNEE_IN + [.09, -.001, -.030], KNEE_IN), [(0, 0), (.55, KNEE_OUT), (1, 1)])
w1 = walk(line(v_), [(0, 0), (.55, [.125, .479, -.345]), (1, 1)])
wedge_mid = lerp(w0, w1, .5) + np.sin(np.pi * np.linspace(0, 1, 241))[:, None] * A([0, 0, .004])
WEDGE = Skin(loft([w0 + [-.001, 0, .001], wedge_mid, w1 + [0, -.002, .001]], [0, .5, 1], knots=(np.r_[0, .15, .3, .42, .5, .55, .6, .7, .85, 1], 5)), CAMS)
m_ = mat[mat[:, 2] > KNEE_OUT[2] - .002][::-1]
floor_z = lambda x, z: np.interp(z, [-.32, -.28, -.02, .10], [.350, .345, .356, .372])
hem = line(m_[m_[:, 2] < .066], MARK["mat_tipR"], box[-1] + [.004, .002, -.004], np.c_[BOX.S.P.reshape(*BOX.S.shape, 3)[3]][::-1] + [0, 0, -.001])
plan = sg.Polygon(np.vstack([hem[:, [0, 2]] - [.0015, 0], [[0, KNEE_IN[2] - .012], [.09, KNEE_IN[2] - .042]]])).buffer(0)
rim_y = lambda p: np.interp(p[:, 1], hem[:200][np.argsort(hem[:200, 2]), 2], hem[:200][np.argsort(hem[:200, 2]), 1])


def floor_at(q, h):
    """The board lies flat inside and its rim follows the measured edge."""
    side_ = np.where(q[:, 0] < 0, -1, 1)
    q = np.c_[np.abs(q[:, 0]), q[:, 1]] if len(q) else q
    ring = shapely.distance(shapely.points(q), sg.LineString(hem[:, [0, 2]]))
    t = np.clip(ring / .06, 0, 1)
    y = lerp(rim_y(q) + lip, floor_z(q[:, 0], q[:, 1]), t * t * (3 - 2 * t))
    return np.c_[q[:, 0] * side_, y + np.reshape(h, -1), q[:, 1]]


half_ = panels.big(plan).simplify(.0005)
from shapely import affinity
FLOOR = plate(panels.big(shapely.unary_union([half_.buffer(1e-5), affinity.scale(half_, -1, 1, origin=(0, 0)).buffer(1e-5)])), floor_at, .024, .003, 2, .02)
# What is moulded into it: two pads for each foot, a long rib round them, and ribs across the wedge. Traced by eye.
PADS = [plate(affinity.scale(sg.Point(x, z).buffer(.012, 6), 1, 2.1), lambda q, h: floor_at(q, h) + [0, .0022, 0], .003, .001, 1) for x, z in ((.145, -.20), (.150, -.02))]
RIB = plate(sg.LineString([(.075, -.262), (.112, -.235), (.122, -.12), (.120, .00), (.085, .012)]).buffer(.0022, 3), lambda q, h: floor_at(q, h) + [0, .0016, 0], .003, .0008, 1, .02)

# ---------------------------------------------------------------- belly
low_ = side(PIX((2388, 2076), (2365, 2110), (2330, 2142), (2290, 2168), (2250, 2188), (2190, 2203), (2130, 2211), (1700, 2211), (1360, 2211), (1337, 2195)), A([.150, .150, .150, .150, .150, .152, .155, .158, .155, .150]))
u0 = walk(belly * [1, 1, 1] + [-.003, .002, 0], [(0, 0), (.3, [.17, .23, -.25]), (1, 1)]) if False else walk(line(MARK["belly_frontR"] + [-.003, 0, 0], belly[(belly[:, 2] > -.30) & (belly[:, 2] < .20)] + [-.003, 0, 0], [.180, .2245, .238]), [(0, 0), (.22, [.17, .2255, -.24]), (1, 1)])
u1 = walk(line(low_), [(0, 0), (.22, side(PIX((2250, 2188),), .15)[0]), (1, 1)])
under_ = u1 * [0, 1, 1] + [0, -.002, 0] + np.interp(np.linspace(0, 1, 241), [0, .1, .25, 1], [.030, .006, 0, 0])[:, None] * A([0, 1, .0])
BELLY = Skin(loft([u0, lerp(u0, u1, .55) + [.007, 0, 0], u1 + [.002, .004, 0], u1 * [.90, 1, 1] + [0, -.001, 0], under_], [0, .24, .43, .50, 1], knots=(np.r_[0, .06, .12, .18, .25, .4, .6, .8, 1], np.r_[0, .12, .24, .34, .40, .45, .5, .6, .8, 1])), CAMS)

def seen_loop(skin, view, *px, left=False, r=0.0):
    return skin.loop(panels.curve(skin.seen(view, PIX(*px), left), 40, .004, True), r)


# ---------------------------------------------------------------- what is cut out of the paint
TURN = seen_loop(SHIELD, "right", (2461, 1009), (2495, 1040), (2535, 1090), (2570, 1140), (2600, 1190), (2622, 1232), (2631, 1258), (2632, 1272), (2605, 1262), (2575, 1235), (2545, 1185), (2510, 1110), (2480, 1050), r=.001)
SIGNAL = seen_loop(FLANK, "right", (657, 1392), (645, 1384), (610, 1377), (575, 1372), (552, 1374), (520, 1387), (470, 1410), (430, 1429), (408, 1441), (407, 1449), (418, 1456), (435, 1459), (460, 1455), (530, 1435), (600, 1414), (645, 1402), r=.001)
POCKET = seen_loop(FLANK, "right", (1256, 1762), (1265, 1754), (1285, 1754), (1340, 1768), (1420, 1790), (1500, 1812), (1540, 1828), (1550, 1842), (1548, 1862), (1535, 1890), (1520, 1905), (1500, 1910), (1465, 1905), (1410, 1885), (1340, 1845), (1290, 1805), (1262, 1778), r=.002)
LAMP = [(1296, 889), (1300, 872), (1315, 858), (1337, 842), (1352, 834), (1368, 835), (1382, 846), (1396, 868)], [(1296, 900), (1310, 918), (1345, 945), (1380, 970), (1400, 981), (1415, 984)]
half = DECK.seen("yellow", PIX(*LAMP[0][:5], *LAMP[1]), True)

if __name__ == "__main__":
    import pickle
    for n, s_, ls in (("flank", FL, f), ("shield", SH, g)):
        print(n, "off its lines, mm:", [f"{np.median(d):.1f} to {d.max():.1f}" for d in (s_.foot(q[::4])[2] * 1000 for q in ls)])
    walls = []
    paint = lambda s, poly, **k: H.put("body", "paint", s.cut(poly, walls=walls, **{**dict(gap=.0006, radius=.0010, cell=.014, step=.007, depth=.004), **k}), mirror=True)
    # Its turned-in edge along the deck would stand out of the deck, which meets it at an angle: left out there.
    v, n, f = FLANK.cut(full(FLANK).difference(SIGNAL.buffer(-.001)).difference(POCKET), walls=walls, gap=.0006, radius=.0010, cell=.014, step=.007, depth=.0012, middle=True)
    at = v[f].mean(1)
    u, w, away = DECK.S.foot(at)
    up = np.cross(DECK.S.eval(u + .004, w) - DECK.S.eval(u - .004, w), DECK.S.eval(u, np.minimum(w, .99) + .01) - DECK.S.eval(u, np.minimum(w, .99) - .01))
    up = nrm(up * np.sign(up[:, 1:2]))
    f = f[~((away < .0040) & (at[:, 2] > .58) & (at[:, 1] > .575) & ((nrm(n[f].mean(1)) * up).sum(1) < -.2))]
    H.put("body", "paint", (v, n, f), mirror=True)
    paint(SHIELD, full(SHIELD).difference(TURN.buffer(-.001)), middle=True, gap=.0006, radius=.0012, depth=.0015)
    paint(BAND, full(BAND))
    paint(BOX, full(BOX), middle=True, cell=.02)
    # Deck and flank meet at an angle: deep black walls of one would come out through the other.
    H.put("body", "paint", DECK.cut(full(DECK), walls=[], gap=.0006, radius=.0010, cell=.014, step=.007, depth=.0015, middle=True), mirror=True)
    paint(INNER, full(INNER), middle=True, gap=.0006, radius=.0008, depth=.0015)
    H.put("body", "mat", WEDGE.cut(full(WEDGE), gap=.001, radius=.002, depth=.012, cell=.02, middle=True), *PADS, RIB, mirror=True)
    H.put("body", "mat", FLOOR)
    H.put("body", "black", BELLY.cut(full(BELLY), gap=.001, radius=.002, depth=.006, cell=.03, step=.012, middle=True), *walls, mirror=True)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for v in asked("right", "quarter", "yellow", "green"): sketch(H, v, WORK / f"s_{v}.jpg", crop=dict(quarter=(600, 380, 1850, 1450), yellow=(420, 340, 1620, 1240), green=(380, 160, 1480, 1080), cover=(2300, 1650, 4200, 3150), left=(150, 700, 3250, 2150), right=(250, 750, 3350, 2250), white=(480, 200, 1600, 1100)).get(v))
