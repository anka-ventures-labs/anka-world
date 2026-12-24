"""What turns with the bar: cowl with its five-sided headlamp, dash, switches, grips, levers, mirrors, and below it mudguard, fork, brake and front wheel.

All places are read in the drawings, seen from the side (y, z) and from the front (x, y)."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from vehicles import panels, wheels
from vehicles.shapes import even, face, fill, grid, join, lerp, nrm, oval
from vehicles.crease import Creased
from vehicles.twowheel import Skin, bar, bolt, grooves, lathe, limb, loft, melt, plate, reflector, skinned, tube, tyre, walk, word

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
drawn = lambda *p: side(PIX(*p))
CELL = float(os.environ.get("CELL", 0.0034))

# ---------------------------------------------------------------- the axis everything here turns about: square to the joint of cowl and body, through its middle. The fork legs lie at the same 26 degrees
RF = .2333
AXLE = A([0, RF, -.6645])
RAKE = np.radians(26)
JOINT = A([[-.2550, .8475], [-.3760, .9070]])                   # z, y of its two ends
UP = A([0, np.cos(RAKE), np.sin(RAKE)])
AT = A([0, *JOINT.mean(0)[::-1]])

# ---------------------------------------------------------------- cowl
soft_max = lambda a, b, k: -(np.minimum(-a, -b) - k * np.log1p(np.exp(-np.abs(a - b) / k)))


def gauge(poly, r=.004):
    """Distance to a prism with this outline of corners (any two coordinates), edges rounded by about r."""
    P = np.asarray(poly, float)
    P = P if panels.area(P) > 0 else P[::-1]
    d = np.roll(P, -1, 0) - P
    n = np.c_[d[:, 1], -d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
    c = (n * P).sum(1)

    def f(q):
        e = q[..., None, 0] * n[:, 0] + q[..., None, 1] * n[:, 1] - c
        m = e.max(-1)
        return m + r * np.log(np.exp((e - m[..., None]) / r).sum(-1))

    return f



PENT = gauge(PIX((0, 1.0850), (.045, 1.0835), (.0610, 1.0780), (.0740, 1.0530), (.0850, 1.0260), (.0905, 1.0030), (.0880, .9900), (.0750, .9750), (.0400, .9540), (.0130, .9380), (0, .9350), (-.0130, .9380), (-.0400, .9540), (-.0750, .9750), (-.0880, .9900), (-.0905, 1.0030), (-.0850, 1.0260), (-.0740, 1.0530), (-.0610, 1.0780), (-.045, 1.0835)), .004)
WING = gauge(PIX((-.2350, 1.0400), (-.2620, 1.0640), (-.3000, 1.0810), (-.3150, 1.0800), (-.3400, 1.0760), (-.3700, 1.0600), (-.3850, 1.0300), (-.3830, .9900), (-.3600, .9680), (-.3000, .9645), (-.2350, .9690), (-.2150, .9850), (-.2120, 1.0150)), .005)
REAR = gauge(PIX((-.2550, .8475), (-.2030, .9400), (-.1965, .9560), (-.1960, .9800), (-.2050, 1.0150), (-.2160, 1.0300), (-.3200, 1.0700), (-.3700, 1.0000), (-.3720, .9250), (-.3760, .9070)), .005)
joint_n = nrm(A([0, JOINT[0, 0] - JOINT[1, 0], JOINT[1, 1] - JOINT[0, 1]]))
END_X = .2190
PG = A([(0, 1.0755), (.040, 1.0745), (.0520, 1.0700), (.0625, 1.0480), (.0720, 1.0220), (.0760, 1.0010), (.0735, .9905), (.0620, .9795), (.0350, .9625), (.0100, .9490), (0, .9470)])
ring_of = lambda q: np.vstack([q, (q * [-1, 1])[-2:0:-1]])
WELL_ = gauge(ring_of(PG), .003)          # the well behind the headlamp's glass
well = lambda p: np.maximum(WELL_(p[..., :2]) + .0020, p[..., 2] + .3830)
FACE = nrm(A([0, 1.0840 - .9360, 0]) + A([0, 0, 1]) * (-.4290 + .4700)) 
face_n = nrm(np.cross([1.0, 0, 0], FACE))
face_n = face_n if face_n[2] < 0 else -face_n
FP = A([0, 1.0100, -.4330])


def flesh(p):
    ax, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    # The lamp's housing: five-sided, a little wider towards the back.
    k = 1 + .16 * np.clip((z + .4300) / .10, 0, 1)
    a = np.maximum(PENT(np.stack([p[..., 0] / k, 1.0110 + (y - 1.0110) / (1 + .10 * np.clip((z + .43) / .10, 0, 1))], -1)), z + .2600)
    # The bar across, whose back rises towards the middle.
    crown = np.interp(ax, [0, .05, .10, .17, .195, .2235], [.0220, .0205, .0140, -.0070, -.0160, -.0330])
    q = np.stack([z, y - crown * np.clip((y - .985) / .070, 0, 1.3)], -1)
    b = WING(q)
    w = np.interp(y, [.84, .907, .945, .975, 1.03], [.0580, .0670, .0820, .1150, .1350])
    c = soft_max(REAR(np.stack([z, y], -1)), ax - w, .006)
    k = .0080
    m = np.minimum(np.minimum(a, b), c)
    return m - k * np.log(np.exp(-(a - m) / k) + np.exp(-(b - m) / k) + np.exp(-(c - m) / k))


HOLE = gauge(PIX((-.2560, 1.0360), (-.3000, 1.0300), (-.3300, 1.0160), (-.3420, .9990), (-.3340, .9820), (-.3000, .9730), (-.2580, .9750), (-.2440, 1.0050)), .003)
hollow = lambda p: np.maximum(HOLE(np.stack([p[..., 2], p[..., 1]], -1)), .1850 - np.abs(p[..., 0]))
D0, D1 = A([0, 1.0890, -.2880]), A([0, 1.0290, -.2160])          # the slant that carries the dash
dash_n = nrm(np.cross([1.0, 0, 0], D1 - D0))
dash_n = dash_n if dash_n[1] > 0 else -dash_n


def cowl(p):
    d = flesh(p)
    d = soft_max(d, (p - D0) @ dash_n - .0060 - .25 * np.maximum(np.abs(p[..., 0]) - .10, 0), .005)
    d = soft_max(d, -(p - AT) @ joint_n + .0015, .0012)
    d = soft_max(d, np.abs(p[..., 0]) - END_X, .0018)
    d = soft_max(d, (p - FP) @ face_n - .0010, .0010)
    d = soft_max(d, -well(p), .0010)
    return soft_max(d, -hollow(p), .0014)


def split(p):
    """How far behind the joint of its painted front and its rear half a place lies."""
    y = p[..., 1]
    return p[..., 2] - np.interp(y, [.8850, .9250, .9660, 1.0000, 1.0300, 1.0600, 1.0950], [-.3310, -.3160, -.3020, -.2760, -.2700, -.2820, -.3000])


def block(p):
    """How far inside the silver switch block a place of the rear half lies."""
    return np.abs(p[..., 0]) - np.interp(p[..., 1], [.965, .985, 1.010, 1.040, 1.070], [.1480, .1380, .1330, .1500, .1750])


FINE = CELL * .72          # the seams of the cowl run aslant through the cells, and coarse ones make saws of them
LO, HI = [0, .835, -.485], [.228, 1.108, -.185]
H.put("bar", "paint", skinned(lambda p: soft_max(cowl(p), split(p) + .0009, .0022), LO, HI, FINE))
H.put("bar", "sill", skinned(lambda p: soft_max(soft_max(cowl(p) + .0004, -split(p), .0022), block(p) + .0005, .0022), LO, HI, FINE))
v, n, f = skinned(lambda p: soft_max(soft_max(cowl(p), -split(p), .0022), -block(p) + .0005, .0022), [.12, .94, -.31], [.228, 1.09, -.185], FINE, half=False)
H.put("bar", "silver", (v, n, f), mirror=True)
H.put("bar", "groove", skinned(lambda p: cowl(p) + .0024, LO, HI, CELL * 2.2))
# A dark collar in the joint between cowl and body, which nobody sees through.
H.put("bar", "groove", skinned(lambda p: np.maximum(np.maximum(REAR(np.stack([p[..., 2], p[..., 1]], -1)) + .0045, np.abs(p[..., 0]) - .0600), np.abs((p - AT) @ joint_n) - .0085), [0, .82, -.40], [.08, .94, -.23], CELL * 1.6))


def meet_from(at, d, field=cowl):
    """Where a straight way from outside enters the cowl, and which way the cowl faces there."""
    at, d = A(at, float), nrm(A(d, float))
    t = np.linspace(0, .3, 1200)
    k = int(np.argmax(field(at + t[:, None] * d) < 0))
    p = at + t[k] * d
    return p, nrm(A([field(p[None] + q)[0] - field(p[None] - q)[0] for q in np.eye(3) * 6e-4]))


# ---------------------------------------------------------------- headlamp: a five-sided frame, a black step, clear glass before mirrors, and the projector
PF = A([(0, 1.0862), (.045, 1.0848), (.0625, 1.0790), (.0755, 1.0530), (.0865, 1.0260), (.0922, 1.0030), (.0895, .9890), (.0760, .9735), (.0400, .9520), (.0130, .9360), (0, .9335)])
up_f = nrm(np.cross(face_n, [1.0, 0, 0]))
up_f = up_f if up_f[1] > 0 else -up_f
s_ = up_f[1]
flat = lambda q: np.c_[q[:, 0], (q[:, 1] - FP[1]) / s_]
frame_ = sg.Polygon(flat(ring_of(PF))).buffer(-.002).buffer(.002)
glass_ = sg.Polygon(flat(ring_of(PG))).buffer(-.003).buffer(.003)
on_face = lambda up: (lambda q, h: FP + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * up_f + (np.reshape(h, (-1, 1)) + up) * face_n)
H.put("bar", "rim", plate(frame_.difference(glass_), on_face(.0165), .0205, .0050, 4, .02))
H.put("bar", "gloss", plate(glass_.buffer(.0010).difference(glass_.buffer(-.0050)), on_face(.0110), .0170, .0010, 1, .02))
bow = lambda q: .0105 * np.clip(1 - (q[:, 0] / .080) ** 2 - (q[:, 1] / .085) ** 2, 0, 1)
H.put("bar", "lens", plate(glass_.buffer(-.0045), lambda q, h: on_face(.0080)(q, np.reshape(h, -1) + bow(q)), .0022, .0006, 1, .008))
eye_ = sg.box(-.0215, -.0130, .0215, .0130).buffer(.004)
proj = lambda q: q + [0, .0010]
inner_ = glass_.buffer(-.0055).difference(affinity.translate(eye_.buffer(.0040), 0, -.002))
H.put("bar", "drl", reflector(inner_, lambda q, z: on_face(.0040)(q, np.reshape(z, -1) - .010 - .16 * np.maximum(.050 - np.hypot(q[:, 0], q[:, 1]), 0)), .0060, (.0170, .0140), (1, 0), bowl=.8, h=.005))
H.put("bar", "gloss", plate(glass_.buffer(.0020), on_face(-.0340), .0030, 0, 1))
H.put("bar", "satin", plate(affinity.translate(eye_.buffer(.0045).difference(eye_), 0, -.002), on_face(-.0070), .0150, .0015, 2))
H.put("bar", "beam", plate(affinity.translate(eye_, 0, -.002), lambda q, h: on_face(-.0080)(q, np.reshape(h, -1) - 6 * (q**2).sum(1)), .0130, .0015, 2, .006))
p, n_ = meet_from([.1560, 1.0390, -.60], [0, 0, 1])
H.put("bar", "groove", bolt(p, n_, .0068, .0008, 16), mirror=True)

# ---------------------------------------------------------------- dash, in the slant
oy = nrm(D0 - D1)
C_ = lerp(D0, D1, .50) + dash_n * .0060
on_dash = lambda up: (lambda q, h: C_ + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * oy + (np.reshape(h, (-1, 1)) + up) * dash_n)
glass = panels.rnd(sg.Polygon([(-.080, -.030), (-.068, -.041), (.068, -.041), (.080, -.030), (.080, .028), (.066, .041), (-.066, .041), (-.080, .028)]), .006)
H.put("bar", "gloss", plate(panels.rnd(sg.Polygon([(-.118, -.020), (-.085, -.044), (.085, -.044), (.118, -.020), (.100, .030), (.060, .0450), (-.060, .0450), (-.100, .030)]), .008), on_dash(.0012), .0072, .0016, 2, .02))
H.put("bar", "screen", plate(glass.buffer(-.0080), on_dash(.0028), .0012, .0003, 1, .02))

# ---------------------------------------------------------------- bar ends, right side; the left is their mirror image
END, IN = A([.3400, .9870, -.2250]), A([.1980, 1.0100, -.2600])
way = nrm(END - IN)
g = lambda *r: lathe(IN, END, r, 24)
L = np.linalg.norm(END - IN)
H.put("bar", "black", g((-.030, .012), (.004, .0265), (.012, .0275), (.018, .0262), (.026, .0200), (.030, .0182), (.032, .0160)), mirror=True)
H.put("bar", "rubber", g((.030, .0172), (.0315, .0186), (.044, .0186), (.0455, .0168), (L - .030, .0166), (L - .028, .0190), (L - .0225, .0192), (L - .0205, .0168)), mirror=True)
e1 = nrm(np.cross(way, [0, 1, 0]))
e2 = np.cross(way, e1)
for k in range(8):
    a = 2 * np.pi * (k + .5) / 8
    d_ = e1 * np.cos(a) + e2 * np.sin(a)
    H.put("bar", "rubber", tube([IN + way * .054 + d_ * .0163, IN + way * (L - .036) + d_ * .0163], .0014, 5), mirror=True)
H.put("bar", "black", g((L - .022, .0165), (L - .018, .0182), (L - .003, .0180), (L, .0160), (L, .0080), (L - .004, .0072), (L - .004, .0001)), mirror=True)
BALL = A([.3380, .9720, -.3290])
bow_ = line([.190, 1.0040, -.3050], [.215, 1.0020, -.3180], [.250, .9980, -.3290], [.300, .9820, -.3330], BALL, n=18)
r = np.interp(np.linspace(0, 1, 18), [0, .2, .8, 1], [.0085, .0068, .0056, .0046])
H.put("bar", "alloy", bar(bow_, oval(1, 1, 10)[None] * np.stack([r * .62, r], 1)[:, None, :], up=(0, 1, 0)), lathe(BALL - [.009, 0, 0], BALL + [.009, 0, 0], [(0, .0002), (.0012, .0045), (.0045, .0080), (.009, .0090), (.0135, .0080), (.0168, .0045), (.018, .0002)], 14), mirror=True)
# Three keys in each block.
for x, y, w, h in ((.1850, 1.0350, .0110, .0145), (.1760, 1.0060, .0140, .0070), (.1760, .9830, .0140, .0060)):
    p, n_ = meet_from([x, y + .010, -.10], [0, -.10, -1])
    ex = nrm(A([1.0, 0, 0]) - n_ * n_[0])
    ey = np.cross(n_, ex)
    q_ = sg.box(-w, -h, w, h).buffer(.0015)
    H.put("bar", "gloss", plate(q_, lambda q, h_: p + q[:, :1] * ex + q[:, 1:] * ey + (np.reshape(h_, (-1, 1)) + .002) * n_, .0050, .0010, 2, .02), plate(affinity.scale(q_, .55, .60), lambda q, h_: p + q[:, :1] * ex + q[:, 1:] * ey + (np.reshape(h_, (-1, 1)) + .0048) * n_, .0048, .0014, 2, .02), mirror=True)

# ---------------------------------------------------------------- mirrors: wedge-shaped, on a bent stalk
px_ = A([(60, 220), (75, 180), (100, 150), (130, 135), (560, 78), (605, 82), (650, 120), (690, 180), (750, 360), (748, 420), (720, 455), (660, 465), (520, 470), (300, 450), (180, 420), (130, 380), (100, 340)], float)
MO = np.c_[(1845 - px_[:, 0]), 0 * px_[:, 0]] * .0002261 + np.c_[0 * px_[:, 0], 1.1010 - (px_[:, 1] - 580) * .0002261]
mc = MO.mean(0)
mir = panels.rnd(sg.Polygon(MO - mc), .006)
Mz = lambda q: -.2960 - (q[:, 1]) * .10
tilt = lambda q, h: np.c_[q[:, 0] + mc[0], q[:, 1] + mc[1], Mz(q) + np.reshape(h, -1)]
H.put("bar", "black", plate(mir, tilt, .012, .0035, 3, .02), mirror=True)
H.put("bar", "mirror", plate(mir.buffer(-.0045), lambda q, h: tilt(q, np.reshape(h, -1) + .0120), .0008, .0002, 1, .03), mirror=True)
S_ = np.linspace(0, 1, 9)
co = A(mir.simplify(.0006).exterior.coords)[:-1]
co = even(np.vstack([co, co[:1]]), 41)[:-1]
dome = np.stack([np.c_[co * (1 - .62 * t**2.2), 0 * co[:, 0]] + [.004 * t, -.004 * t, 0] for t in S_], 0)
dome = np.stack([tilt(d[:, :2], np.full(len(d), -.046 * np.sin(t * np.pi / 2) ** 1.0)) for d, t in zip(dome, S_)], 0)
dome = np.concatenate([dome, dome[:, :1]], 1)
H.put("bar", "black", face(grid(dome), (0, .1, -1)), mirror=True)
cap = plate(sg.Polygon(dome[-1][:-1, :2]).buffer(0), lambda q, h: np.c_[q, dome[-1][:, 2].mean() - np.reshape(h, -1) + 0 * q[:, 0]], .0012, .0004, 1, .02)
H.put("bar", "black", cap, mirror=True)
foot = A([.1890, 1.0480, -.3030])
H.put("bar", "black", lathe(foot, foot + [0, .1, -.004], [(-.010, .0170), (.012, .0172), (.030, .0125), (.0440, .0085), (.0450, .0055)], 18), mirror=True)
H.put("bar", "black", tube(line(foot + [0, .040, -.002], [.1880, 1.1000, -.3080], [.1920, 1.1130, -.3100], [.2010, 1.1240, -.3120], [.2130, 1.1310, -.3130], [.2560, 1.1450, -.3120], n=26), .0052, 10), tube([[.2480, 1.1430, -.3130], [.2660, 1.1500, -.3080]], [.0070, .0110], 10), mirror=True)

# ---------------------------------------------------------------- mudguard, which rides with the wheel
crown = side(((3920, 1690), (4040, 1655), (4145, 1640), (4300, 1655), (4450, 1700), (4600, 1770), (4700, 1835), (4790, 1910), (4800, 1918)))


def rail(*rows, n=241):
    r_ = A(rows, float)
    return PchipInterpolator(r_[:, 0], r_[:, 1:])(np.linspace(0, 1, n))


ts = [0, .14, .30, .47, .64, .80, .93, 1]
R0 = walk(line(crown), [(0, 0), (.14, [0, .5640, -.5560]), (.30, [0, .5674, -.6050]), (.47, [0, .5560, -.6700]), (.64, [0, .5330, -.7300]), (.80, [0, .5030, -.7840]), (.93, [0, .4720, -.8250]), (1, 1)])
R1 = rail(*[(t, *q) for t, q in zip(ts, ((.0620, .5230, -.5020), (.0680, .5330, -.5500), (.0700, .5330, -.6050), (.0680, .5250, -.6700), (.0620, .5070, -.7300), (.0520, .4850, -.7820), (.0320, .4650, -.8220), (.0060, .4610, -.8350)))])
R2 = rail(*[(t, *q) for t, q in zip(ts, ((.0900, .4950, -.5060), (.0960, .5040, -.5500), (.0970, .5050, -.6050), (.0920, .5010, -.6700), (.0830, .4890, -.7280), (.0690, .4730, -.7760), (.0440, .4600, -.8130), (.0100, .4600, -.8340)))])
R3 = rail(*[(t, *q) for t, q in zip(ts, ((.0990, .4350, -.5180), (.1040, .4480, -.5520), (.1040, .4660, -.6060), (.0970, .4790, -.6700), (.0870, .4760, -.7270), (.0730, .4660, -.7730), (.0480, .4570, -.8090), (.0115, .4590, -.8330)))])
R4 = rail(*[(t, *q) for t, q in zip(ts, ((.0990, .3795, -.5420), (.1030, .3870, -.5780), (.1030, .4220, -.6250), (.0970, .4500, -.6700), (.0870, .4585, -.7200), (.0730, .4585, -.7680), (.0480, .4545, -.8050), (.0120, .4585, -.8325)))])
GUARD = Skin(loft([R0, R1, R2, R3, R4], [0, .34, .56, .78, 1], knots=(np.r_[0, .07, .15, .25, .36, .47, .58, .69, .79, .88, .95, 1], np.r_[0, .12, .24, .34, .45, .56, .67, .78, .89, 1]), middle=True, fine=(260, 130), spline="round"), CAMS)
GUARD = Skin(Creased(GUARD.S, [dict(line=GUARD.on(line(R1[6:-6]), n=90), high=np.interp(np.linspace(0, 1, 90), [0, .2, .8, 1], [.0010, .0030, .0030, 0]), wide=(.030, .030), sharp=.0040)]), CAMS)
whole = sg.box(0, 0, GUARD.F.pu[-1], GUARD.F.pv[-1])
H.put("fork", "paint", GUARD.cut(whole, gap=0.0, radius=.0015, depth=.005, middle=True, cell=.008, step=.005), mirror=True)
v, n, f = GUARD.cut(whole, gap=.007, radius=.0005, depth=.0005, middle=True, cell=.02, step=.012, inset=.0070)
H.put("fork", "black", (v, -n, f[:, ::-1]), mirror=True)

# Behind the wheel a black tongue, which hangs on the mudguard.
g_a = np.radians(np.linspace(37, 74, 14))
arc_ = np.c_[0 * g_a, AXLE[1] + .2640 * np.sin(g_a), AXLE[2] + .2640 * np.cos(g_a)]
half = np.interp(np.degrees(g_a), [37, 41, 74], [.030, .046, .060])
xs = np.linspace(-1, 1, 11)
back_of = nrm(arc_ - AXLE)
sheet_ = np.stack([arc_ + np.c_[half * s, 0 * g_a, 0 * g_a] - back_of * (.018 * abs(s) ** 4) for s in xs], 1)
H.put("fork", "black", face(grid(sheet_), (0, .9, 3)))
v, n, f = face(grid(sheet_ - back_of[:, None] * .003), (0, .9, 3))
H.put("fork", "black", (v, -n, f[:, ::-1]))

# ---------------------------------------------------------------- fork
TAN = np.tan(RAKE)
leg = lambda y, x=.0850: A([x, y, -.6645 + (y - RF) * TAN])
P = np.stack([leg(y) for y in (.2040, .2130, .2450, .2900, .3500, .4200, .4600)])
sec = np.stack([oval(a_, b_, 18, p_) for a_, b_, p_ in ((.0125, .0165, 2.8), (.0155, .0200, 2.8), (.0165, .0200, 2.8), (.0165, .0185, 2.5), (.0165, .0180, 2.2), (.0165, .0180, 2.1), (.0165, .0180, 2.1))])
H.put("fork", "alloy", bar(P, sec, up=(0, 0, 1)), mirror=True)
H.put("fork", "metal", bolt([.0990, *AXLE[1:]], [1, 0, 0], .0110, .010), lathe([.095, *AXLE[1:]], [.102, *AXLE[1:]], [(0, .0160), (.004, .0160), (.0045, .010)], 20), mirror=True)
H.put("fork", "metal", tube([[-.094, *AXLE[1:]], [.094, *AXLE[1:]]], .0080, 10))
H.put("fork", "chrome", tube([leg(.43), leg(.600)], .0130, 14), mirror=True)
on_axis = lambda y: AT + UP * ((y - AT[1]) / UP[1])
H.put("bar", "black", tube([on_axis(.560), on_axis(.880)], .019, 14), bar(np.stack([leg(.560) * [k, 1, 1] for k in (-1.25, -.6, 0, .6, 1.25)]), oval(.030, .013, 12, 3.5), up=(0, 1, 0)))

# ---------------------------------------------------------------- brake, on the right leg
wheel_at = lambda m, x=0.0, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + AXLE + [x, 0, 0], m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
cal = melt([limb([[.0830, .2620, -.5780], [.0830, .2120, -.5780]], [(.0190, .0230), (.0190, .0230)], 2.8, up=(0, 0, 1)), limb([[.0800, .2370, -.5700], [.0800, .2370, -.5350]], [(.0150, .0200), (.0120, .0130)], 2.6)], .004)
H.put("fork", "black", skinned(cal, [.050, .175, -.61], [.112, .30, -.510], .0042, half=False), lathe([.0990, .2370, -.5780], [.1085, .2370, -.5780], [(0, .0200), (.0065, .0200), (.0080, .0185), (.0085, .0160), (.0060, .0001)], 28))
br = panels.rnd(sg.Polygon([(-.6400, .3300), (-.5900, .3250), (-.5640, .2900), (-.5500, .2700), (-.5550, .2050), (-.5900, .2000), (-.6280, .2280)]), .003)
H.put("fork", "metal", plate(br, lambda q, h: np.c_[.0750 + np.reshape(h, -1), q[:, 1], q[:, 0]], .007, .0010, 1))
for y, z, r_ in ((.3110, -.5880, .0100), (.2690, -.6090, .0085), (.2100, -.5950, .0085), (.2330, -.6170, .0080)): H.put("fork", "metal", bolt([.0770, y, z], [1, 0, 0], r_, .006))
hose = line([.0850, .2620, -.5330], [.0860, .2850, -.5180], [.0870, .3100, -.5230], [.0880, .3400, -.5380], [.0880, .3650, -.5350], [.0860, .3850, -.5180], [.0800, .4400, -.4900], [.0600, .5200, -.4550], n=34)
H.put("fork", "black", tube(hose, .0050, 8), tube(line([.0880, .3560, -.5390], [.0870, .3780, -.5260]), .0080, 10))
H.put("fork", "metal", plate(sg.box(-.018, -.007, .018, .007).buffer(.003), lambda q, h: np.c_[.0870 + np.reshape(h, -1), .3700 + q[:, 1] + q[:, 0] * .35, -.5480 + q[:, 0]], .008, .001, 1))


# ---------------------------------------------------------------- wheels: five spokes, each of two bars that lean apart, from the drawing
def ring_(prof, k=80, inward=True): return wheels.orient(wheels.lathe(prof, k), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]] * (-1 if inward else 1))


def rim_profile(flange, inner, w):
    """From the flange, whose radius shows beside the tyre, over the step to the well, and the same on the other side."""
    half = [(flange - .001, w + .0005), (flange - .0015, w + .0030), (flange - .0045, w + .0034), (flange - .0065, w + .0010), (flange - .0110, w - .0010), (flange - .0125, w - .0040), (flange - .0165, w - .0050), (inner + .0025, w - .0095), (inner, w - .0150), (inner - .0005, 0)]
    return half + [(r_, -x) for r_, x in half[-2::-1]]


FLANGE, WELL = .1655, .1400
_t = lambda g_, k: affinity.rotate(g_, 72 * k, origin=(0, 0))
arm_ = sg.Polygon([(-.0200, -.030), (.0200, -.030), (.0250, -.1430), (-.0250, -.1430)])          # the first one straight down
SLOT = sg.Polygon([(-.0022, -.0480), (.0022, -.0480), (.0120, -.1340), (-.0120, -.1340)]).buffer(.0015)
SPOKES = shapely.unary_union([_t(arm_, k) for k in range(5)] + [sg.Point(0, 0).buffer(.0400, 40), sg.Point(0, 0).buffer(.1440, 100).difference(sg.Point(0, 0).buffer(.1375, 100))])
SPOKES = SPOKES.buffer(-.0015).buffer(.0045).buffer(-.0030).difference(shapely.unary_union([_t(SLOT, k) for k in range(5)])).difference(sg.Point(0, 0).buffer(.0190, 28))
_in = wheels.inside_by(SPOKES)
_rise = lambda q: np.interp(np.hypot(*q.T), [.02, .040, .060, .100, .130, .144], [.0320, .0310, .0250, .0190, .0170, .0180]) - .0055 * np.exp(-np.maximum(_in(q), 0) / .0030)


def cast_wheel(put, part, centre, hub):
    """The cast wheel, as the drawing from the right has it."""
    def place(m, flip=False):
        v_, n_, f_ = m
        k = A([-1.0 if flip else 1.0, 1, -1.0])
        g_ = f_ if np.prod(k) > 0 else f_[:, ::-1]
        return v_[:, [0, 2, 1]] * k + centre, n_[:, [0, 2, 1]] * k, g_
    for flip in (False, True):
        put(part, "rim", place(wheels.relief(SPOKES, _rise, cell=.0062, step=.0055, wall=.015, draft=.05), flip))
    at_ = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + centre, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
    put(part, "rim", at_(ring_(rim_profile(FLANGE, WELL, hub), 96)))


cast_wheel(H.put, "wheel-f", AXLE, .0265)
H.put("wheel-f", "rim", wheel_at(ring_([(.0400, .031), (.0405, -.031)], 40, False)))
for flip in (False, True): H.put("wheel-f", "metal", wheel_at(ring_([(.0260, .034), (.0190, .037), (.0130, .070), (.0120, .070)], 28, False), 0, flip))
H.put("wheel-f", "rubber", wheel_at(tyre(90, 90, 12, .057, OD=2 * RF, around=104)))
CUTS = [[(.10, .00), (.24, .16), (.40, .20)], [(-.10, .50), (-.24, .66), (-.40, .70)], [(.42, .42), (.62, .56), (.90, .60)], [(-.42, .92), (-.62, 1.06), (-.90, 1.10)]]
H.put("wheel-f", "groove", wheel_at(grooves(90, 90, 12, CUTS, 34, OD=2 * RF, wide=.0040, turn=-1)))


def brake_disc(put, part, centre, x, R_, holes=30, inner=.040):
    d_ = sg.Point(0, 0).buffer(R_, 72).difference(sg.Point(0, 0).buffer(inner, 40)).difference(shapely.unary_union([sg.Point(np.cos(a_) * (inner + .014), np.sin(a_) * (inner + .014)).buffer(.0110, 8) for a_ in np.linspace(0, 2 * np.pi, 5, endpoint=False) + .3])).simplify(.0002)
    s = np.sign(x)
    put(part, "disc", plate(d_, lambda q, h: centre + np.c_[x + s * np.reshape(h, -1), q[:, 0], q[:, 1]], .0040, .0005, 1), plate(d_, lambda q, h: centre + np.c_[x - s * (.0002 + np.reshape(h, -1)), q[:, 0], q[:, 1]], .0001, 0, 1))
    for k in range(holes):
        a_ = 2 * np.pi * k / holes
        c_ = A([np.cos(a_), np.sin(a_)]) * (R_ * A([.94, .82, .70]))[k % 3]
        m = plate(sg.Point(*c_).buffer(.0034, 3), lambda q, h: centre + np.c_[np.full(len(q), x + s * .0005), q[:, 0], q[:, 1]], .00001, 0, 1)
        put(part, "bore", face(m, (s * 9, *centre[1:])))
    for k in range(5):
        a_ = 2 * np.pi * k / 5 + .93
        put(part, "metal", bolt(centre + [x + s * .003, np.cos(a_) * (inner + .012), np.sin(a_) * (inner + .012)], [s, 0, 0], .0068, .005))


brake_disc(H.put, "wheel-f", AXLE, .0560, .1010, 36, .0400)
teeth = shapely.unary_union([affinity.rotate(sg.box(.0335, -.0011, .0465, .0011), 360 * k / 48, origin=(0, 0)) for k in range(48)] + [sg.Point(0, 0).buffer(.0350, 48), sg.Point(0, 0).buffer(.0500, 48).difference(sg.Point(0, 0).buffer(.0455, 48))]).difference(sg.Point(0, 0).buffer(.0260, 32)).simplify(.0001)
H.put("wheel-f", "alloy", plate(panels.big(teeth), lambda q, h: AXLE + np.c_[.0640 + np.reshape(h, -1), q[:, 0], q[:, 1]], .0020, 0, 1))
H.put("wheel-f", "rim", wheel_at(ring_([(.048, .0525), (.048, .034), (.035, .032)], 40, False)))
VALVE = AXLE + [0, *(A([-np.cos(np.radians(33)), -np.sin(np.radians(33))]) * .138)]
H.put("wheel-f", "black", tube([VALVE, VALVE + (AXLE - VALVE) * .19 + [-.012, 0, 0]], [.0045, .0036], 8))

if __name__ == "__main__":
    import pickle
    pickle.dump(dict(H), open(WORK / "head.pkl", "wb"))
    trail = float(-AXLE[2] + (AT[2] - AT[1] * UP[2] / UP[1])) * -1
    json.dump(dict(at=AT.tolist(), up=UP.tolist(), rake=90 - float(np.degrees(RAKE)), trail=trail, grip=END.tolist(), bar=IN.tolist(), axle=AXLE.tolist()), open(WORK / "axis.json", "w"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    print("axis through", AT.round(4), "rake", round(float(np.degrees(RAKE)), 1), "trail", round(trail, 4))
    for v in asked("d_right", "d_front"): sketch(H, v, WORK / f"h_{v}.jpg", wide=800, crop=dict(CROP, d_right=(3000, 0, 5024, 3280), t03=(560, 60, 1340, 990)).get(v))
