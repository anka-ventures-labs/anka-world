"""What turns with the bar: cowl in two halves, headlamp, dash, switches, grips, levers, mirrors, and below it mudguard, fork, brake and front wheel.

All places are read in the drawings, seen from the side (y, z) and from the front (x, y). The one from the rider's place looks down by 19 degrees: `eye` undoes that."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from vehicles import panels, wheels
from vehicles.crease import Creased
from vehicles.shapes import even, face, fill, grid, join, lerp, nrm, oval
from vehicles.twowheel import Skin, bar, bolt, grooves, lathe, limb, loft, melt, plate, reflector, skinned, tube, tyre, walk, word

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
drawn = lambda *p: side(PIX(*p))
CELL = float(os.environ.get("CELL", 0.0034))

# ---------------------------------------------------------------- the axis everything here turns about
# Square to the joint of cowl and body, through its middle, and along the fork legs: both say 25 degrees.
RF = .2334
AXLE = A([0, RF, -.6475])
RAKE = np.radians(25)
JOINT = A([[-.2405, .8670], [-.3380, .9120]])                   # z, y of its two ends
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


LAMP = A([0, 1.0375, -.385])


def pod(p):
    """The round helmet behind the lamp. It widens and its crown rises to 1.129 m where the dash begins."""
    t = np.clip((p[..., 2] + .388) / .080, 0, 1.4)
    r, up = lerp(.0772, .0885, np.sin(np.minimum(t, 1) * np.pi / 2)), lerp(1.0375, 1.0405, np.minimum(t, 1))
    return np.hypot(p[..., 0] * lerp(1.0, .96, np.minimum(t, 1)), p[..., 1] - up) - r


WING_IN = gauge(PIX((-.250, 1.0800), (-.310, 1.0760), (-.337, 1.0520), (-.348, 1.0120), (-.337, .9840), (-.300, .9715), (-.218, .9715), (-.197, .9830), (-.190, 1.0080), (-.204, 1.0380)), .006)
WING_OUT = gauge(PIX((-.250, 1.0520), (-.296, 1.0440), (-.324, 1.0290), (-.331, 1.0060), (-.321, .9850), (-.292, .9740), (-.222, .9740), (-.202, .9840), (-.194, 1.0090), (-.208, 1.0370)), .0035)


def wing(p):
    t = np.clip((np.abs(p[..., 0]) - .10) / .11, 0, 1.2)
    q = np.stack([p[..., 2], p[..., 1]], -1)
    return lerp(WING_IN(q), WING_OUT(q), t)


NECK = gauge(PIX((0, -.347), (.036, -.343), (.056, -.325), (.0635, -.290), (.0620, -.250), (.050, -.222), (.030, -.211), (0, -.208), (-.030, -.211), (-.050, -.222), (-.0620, -.250), (-.0635, -.290), (-.056, -.325), (-.036, -.343)), .006)


def neck(p):
    y = p[..., 1]
    k = np.interp(y, [.862, .88, .92, .96], [.90, .95, 1.03, 1.16])
    return np.maximum(NECK(np.stack([p[..., 0] / k, p[..., 2] - (y - .925) * .44], -1)), y - .99)


joint_n = nrm(A([0, JOINT[0, 0] - JOINT[1, 0], JOINT[1, 1] - JOINT[0, 1]]))
SLOPE = A([[0, 1.1020, -.2900], [0, 1.0370, -.2050]])            # the slant that carries the dash
slant = nrm(np.cross([1, 0, 0], SLOPE[1] - SLOPE[0]))
slant = slant if slant[1] > 0 else -slant
BACK = A([[0, .9900, -.1900], [0, .9350, -.2080], [0, .8670, -.2405]])
back_n = [nrm(A([0, a[2] - b[2], b[1] - a[1]]) * -1) for a, b in zip(BACK[:-1], BACK[1:])]
back_n = [q if q[2] > 0 else -q for q in back_n]


def flesh(p):
    a, b, c = pod(p), wing(p), neck(p)
    k = .0095
    m = np.minimum(np.minimum(a, b), c)
    return m - k * np.log(np.exp(-(a - m) / k) + np.exp(-(b - m) / k) + np.exp(-(c - m) / (k * 2.2)))


HOLE = gauge(PIX((-.268, 1.0330), (-.300, 1.0290), (-.3220, 1.0230), (-.3240, 1.0040), (-.3100, .9950), (-.275, .9950), (-.262, 1.0050)), .003)
hollow = lambda p: np.maximum(HOLE(np.stack([p[..., 2], p[..., 1]], -1)), .168 - np.abs(p[..., 0]))
END_X = .2125


def cowl(p):
    ax = np.abs(p[..., 0])
    d = flesh(p)
    # Over the dash a visor stands forward of the slant; at its sides the slant runs out into the wings.
    d = soft_max(d, (p - SLOPE[0]) @ slant - .0030 - .22 * np.maximum(ax - .085, 0), .005)
    for a, n in zip(BACK, back_n): d = soft_max(d, (p - a) @ n - .0010, .007)
    d = soft_max(d, -(p - AT) @ joint_n + .0015, .0012)
    d = soft_max(d, ax - END_X - .10 * np.clip(p[..., 1] - 1.03, -.02, .05), .0016)
    d = soft_max(d, -(p[..., 2] + .3855), .0010)
    return soft_max(d, -hollow(p), .0014)


def split(p):
    """How far behind the joint of its painted front and its rear half a place lies. It follows the visor over the dash."""
    y = p[..., 1]
    return p[..., 2] - np.where(y > 1.055, -.2535 - (y - 1.055) * .92, np.where(y < .977, -.2535 - (.977 - y) * .32, -.2535))


def block(p):
    """How far inside the silver switch block a place of the rear half lies: beyond a curve from the wing's top to its bottom."""
    y = p[..., 1]
    return np.abs(p[..., 0]) - np.interp(y, [.965, .985, 1.010, 1.040, 1.070], [.160, .146, .1385, .150, .170])


GAP = .0009
LO, HI = [0, .85, -.392], [.222, 1.140, -.180]
H.put("bar", "paint", skinned(lambda p: soft_max(cowl(p), split(p) + GAP, .0009), LO, HI, CELL))
H.put("bar", "black", skinned(lambda p: soft_max(soft_max(cowl(p) + .0004, -split(p) + GAP * 0, .0009), block(p) + GAP / 2, .0009), LO, HI, CELL * 1.1))
v, n, f = skinned(lambda p: soft_max(soft_max(cowl(p), -split(p), .0009), -block(p) + GAP / 2, .0009), [.12, .95, -.30], [.222, 1.08, -.18], CELL, half=False)
H.put("bar", "silver", (v, n, f), mirror=True)
# A dark collar in the joint between cowl and body, which nobody sees through.
H.put("bar", "groove", skinned(lambda p: np.maximum(neck(p) + .0045, np.abs((p - AT) @ joint_n) - .0085), [0, .84, -.37], [.08, .94, -.20], CELL * 1.6))
# Dark behind the joints.
H.put("bar", "groove", skinned(lambda p: cowl(p) + .0022, LO, HI, CELL * 2.2))


def eye(x, y, z):
    """A place of the drawing from the rider's place, which looks down on it, at the depth z."""
    return A([x, (y + .0206 + .3195 * z) / .946, z])


def meet_from(at, d, field=cowl):
    """Where a straight way from outside enters the cowl, and which way the cowl faces there."""
    at, d = A(at, float), nrm(A(d, float))
    t = np.linspace(0, .3, 1200)
    k = int(np.argmax(field(at + t[:, None] * d) < 0))
    p = at + t[k] * d
    return p, nrm(A([field(p[None] + q)[0] - field(p[None] - q)[0] for q in np.eye(3) * 6e-4]))


LOOK = nrm(A([0, -.3195, -.946]))


def on_back(poly, thick, up, r=.0012):
    """Laid on the cowl's back along the rider's sight, `poly` as his drawing has it."""
    c = A(poly.centroid.coords[0])
    p, n_ = meet_from(eye(*c, -.16) - LOOK * .04, LOOK)
    ex = nrm(A([1.0, 0, 0]) - n_ * n_[0])
    ey = np.cross(n_, ex)
    k = 1 / max(ey @ [0, .946, -.3195], .3)
    return plate(poly, lambda q, h: p + (q - c)[:, :1] * ex + (q - c)[:, 1:] * k * ey + (np.reshape(h, (-1, 1)) + up) * n_, thick, r, 2, .02)


# ---------------------------------------------------------------- headlamp: a bright ring, a dark step, the ring of the day light, and the projector in the middle
turned = lambda prof, k=72: lathe(LAMP, LAMP + [0, 0, -1], prof, k)
H.put("bar", "satin", turned([(-.003, .0758), (.0005, .0778), (.004, .0782), (.014, .0774), (.0205, .0752), (.0238, .0722), (.0245, .0690), (.0238, .0655), (.0215, .0632), (.0150, .0622)]))
H.put("bar", "gloss", turned([(.0165, .0630), (.0100, .0610), (.0085, .0575), (.0085, .0530)], 56), turned([(.0085, .0372), (.004, .0350), (.0, .0290), (-.004, .0001)], 44))
H.put("bar", "drl", turned([(.0085, .0532), (.0125, .0522), (.0145, .0480), (.0145, .0425), (.0125, .0380), (.0085, .0370)], 56))
eye_ = sg.box(-.0155, -.0095, .0155, .0095).buffer(.006, quad_segs=6)
H.put("bar", "satin", plate(eye_.buffer(.0035).difference(eye_), lambda q, h: LAMP + np.c_[-q[:, 0], q[:, 1], -(np.reshape(h, -1) + .0080)], .010, .0008, 1))
for lo, hi in ((.0012, .0155), (-.0155, -.0012)):
    H.put("bar", "beam", plate(eye_.buffer(-.0006).intersection(sg.box(-.03, lo, .03, hi)), lambda q, h: LAMP + np.c_[-q[:, 0], q[:, 1], -(np.reshape(h, -1) + .0085 - 9 * (q**2).sum(1))], .010, .0015, 2, .006))
H.put("bar", "lens", turned([(.0165 + .0285 * np.sqrt(max(1 - r**2, 0)), max(.0626 * r, .0001)) for r in np.sin(np.linspace(np.pi / 2, 0, 13))], 56))

# ---------------------------------------------------------------- dash, in the slant
ox, oy = A([1.0, 0, 0]), nrm(SLOPE[0] - SLOPE[1])
C = lerp(SLOPE[1], SLOPE[0], .52)
on_dash = lambda up: (lambda q, h: C + q[:, :1] * ox + q[:, 1:2] * oy + (np.reshape(h, (-1, 1)) + up) * slant)
ring_of = lambda half: np.vstack([half, (half * [-1, 1])[-2:0:-1]])
up_dash = lambda y: (y - 1.0265) / (1.1150 - 1.0265) * .1040 - .0520
half = A([(x, up_dash(y)) for x, y in ((0, 1.1150), (.028, 1.1125), (.048, 1.1060), (.064, 1.0975), (.0720, 1.0900), (.0725, 1.0830), (.0660, 1.0690), (.0540, 1.0480), (.0440, 1.0340), (.0350, 1.0275), (.0260, 1.0265), (0, 1.0265))])
glass = sg.Polygon(ring_of(half)).buffer(-.004).buffer(.004)
H.put("bar", "satin", plate(glass.buffer(.0058), on_dash(.0058), .014, .0022, 3, .012))
H.put("bar", "gloss", plate(glass, on_dash(.0062), .003, .0007, 1, .012))
H.put("bar", "screen", plate(glass.buffer(-.0130), on_dash(.0071), .0014, .0003, 1, .015))
for p in word("VINFAST", .0042, .55, .17): H.put("bar", "alloy", plate(affinity.translate(p, 0, -.0455), on_dash(.0069), .0006, .0001, 1))

# ---------------------------------------------------------------- bar ends, right side; the left is their mirror image
END, IN = A([.3365, 1.0180, -.2151]), A([.2050, 1.0248, -.2470])
way = nrm(END - IN)
g = lambda *r: lathe(IN, END, r, 24)
L = np.linalg.norm(END - IN)
H.put("bar", "black", g((-.020, .012), (.002, .0265), (.008, .0275), (.013, .0262), (.020, .0205), (.026, .0182), (.028, .0160)), mirror=True)
H.put("bar", "rubber", g((.026, .0172), (.0275, .0184), (.040, .0184), (.0415, .0168), (L - .030, .0166), (L - .028, .0186), (L - .0225, .0188), (L - .0205, .0168)), mirror=True)
e1 = nrm(np.cross(way, [0, 1, 0]))
e2 = np.cross(way, e1)
for k in range(8):
    a = 2 * np.pi * (k + .5) / 8
    d_ = e1 * np.cos(a) + e2 * np.sin(a)
    H.put("bar", "rubber", tube([IN + way * .050 + d_ * .0163, IN + way * (L - .036) + d_ * .0163], .0014, 5), mirror=True)
H.put("bar", "black", g((L - .022, .0165), (L - .018, .0182), (L - .003, .0180), (L, .0160), (L, .0080), (L - .004, .0072), (L - .004, .0001)), mirror=True)
BALL = A([.3310, 1.0000, -.3074])
bow_ = line([.178, 1.0130, -.2880], [.205, 1.0110, -.3000], [.250, 1.0075, -.3120], [.295, 1.0040, -.3130], BALL, n=18)
r = np.interp(np.linspace(0, 1, 18), [0, .2, .8, 1], [.0085, .0068, .0056, .0046])
H.put("bar", "alloy", bar(bow_, oval(1, 1, 10)[None] * np.stack([r * .62, r], 1)[:, None, :], up=(0, 1, 0)), lathe(BALL - [.009, 0, 0], BALL + [.009, 0, 0], [(0, .0002), (.0012, .0045), (.0045, .0080), (.009, .0090), (.0135, .0080), (.0168, .0045), (.018, .0002)], 14), mirror=True)
H.put("bar", "metal", skinned(limb([[.160, 1.0140, -.283], [.196, 1.0130, -.292]], [(.014, .012), (.011, .009)], 3), [.145, .99, -.31], [.21, 1.035, -.26], .0045, half=False), mirror=True)
# Three switches in each block, and screws below the dash.
for poly in (PIX((.1700, 1.0400), (.1720, 1.0510), (.2000, 1.0455), (.1975, 1.0345)), PIX((.1560, 1.0020), (.1560, 1.0170), (.1910, 1.0170), (.1910, 1.0020)), PIX((.1650, .9770), (.1590, .9900), (.1920, .9910), (.1920, .9770))):
    q = sg.Polygon(poly).buffer(.001)
    H.put("bar", "gloss", on_back(q, .006, .0012), mirror=True)
    H.put("bar", "black", on_back(affinity.scale(q, .60, .62), .006, .0038, .0014), mirror=True)
p, n_ = meet_from([.30, .9135, -.2585], [-1, 0, 0])
H.put("bar", "groove", bolt(p, n_, .0085, .0008, 16), mirror=True)
H.put("bar", "metal", bolt(p, n_, .0050, .0016, 12), mirror=True)
p, n_ = meet_from([.1160, 1.0350, -.60], [0, 0, 1])
H.put("bar", "gloss", bolt(p, n_, .0060, .0010, 16), mirror=False)
H.put("bar", "black", plate(sg.box(-.005, -.003, .005, .003).buffer(.0015), lambda q, h: np.c_[q[:, 0], .9540 - np.reshape(h, -1), -.3685 + q[:, 1]], .012, .0008, 1))

# ---------------------------------------------------------------- mirrors: round, on a straight stalk
MC, MR = A([.3330, 1.2195, -.2680]), .0555
out = nrm(A([0, .14, 1.0]))
H.put("bar", "black", lathe(MC, MC + out, [(-.0405, .0002), (-.0395, .010), (-.0350, .0235), (-.0255, .0385), (-.0140, .0490), (-.0040, .0543), (.0010, .0555), (.0040, .0552), (.0046, .0540), (.0040, .0526)], 44), mirror=True)
H.put("bar", "mirror", lathe(MC, MC + out, [(.0036, .0530), (.0038, .025), (.0038, .0001)], 40), mirror=True)
foot, head_ = A([.1580, 1.0560, -.2985]), A([.1575, 1.0975, -.3025])
H.put("bar", "black", lathe(foot, head_, [(-.010, .0160), (.004, .0160), (.030, .0112), (.0405, .0090), (.0415, .0060)], 18), mirror=True)
H.put("bar", "black", tube(line(head_ - [0, .006, 0], [.1570, 1.1040, -.3030], [.1590, 1.1110, -.3032], [.1640, 1.1165, -.3034], [.1720, 1.1215, -.3035], [.2950, 1.1925, -.3040], [.3080, 1.2000, -.3020], n=30), .0050, 10), mirror=True)
H.put("bar", "black", tube([[.2870, 1.1880, -.3030], [.3120, 1.2060, -.2985]], [.0085, .0125], 12), mirror=True)

# ---------------------------------------------------------------- mudguard, which rides with the wheel
crown = drawn((4685, 2230), (4640, 2160), (4622, 2145), (4500, 2085), (4400, 2040), (4270, 1990), (4150, 1955), (4060, 1938), (3980, 1938), (3900, 1955), (3850, 1985))
at = [0, .10, .30, .55, .78, .92, 1]
R0 = walk(line(crown), [(0, 0), (.10, [0, .4700, -.802]), (.30, [0, .5110, -.719]), (.55, [0, .5410, -.625]), (.78, [0, .5510, -.553]), (.92, [0, .5430, -.520]), (1, 1)])


def rail(*rows, n=241):
    r = A(rows, float)
    return PchipInterpolator(r[:, 0], r[:, 1:])(np.linspace(0, 1, n))


R1 = rail((0, .0230, .4385, -.8230), (.10, .0350, .4660, -.8000), (.30, .0440, .5030, -.7180), (.55, .0530, .5300, -.6240), (.78, .0680, .5380, -.5520), (.92, .0760, .5310, -.5190), (1, .0780, .5180, -.5000))
R2 = rail((0, .0390, .4370, -.8200), (.10, .0590, .4550, -.7960), (.30, .0700, .4830, -.7150), (.55, .0830, .5010, -.6220), (.78, .0980, .5020, -.5540), (.92, .1030, .4930, -.5230), (1, .1040, .4830, -.5040))
R3 = rail((0, .0425, .4355, -.8190), (.10, .0660, .4480, -.7940), (.30, .0770, .4640, -.7140), (.55, .0910, .4700, -.6230), (.78, .1060, .4560, -.5640), (.92, .1090, .4480, -.5360), (1, .1095, .4440, -.5180))
R4 = rail((0, .0430, .4340, -.8185), (.10, .0665, .4405, -.7930), (.30, .0780, .4480, -.7130), (.55, .0930, .4470, -.6240), (.70, .1040, .4330, -.5840), (.80, .1100, .4190, -.5580), (.90, .1115, .4135, -.5420), (1, .1115, .4170, -.5310))
FIT = dict(knots=(np.r_[0, .06, .13, .22, .33, .45, .56, .66, .75, .83, .91, 1], np.r_[0, .14, .26, .38, .48, .56, .64, .76, .88, 1]), middle=True, fine=(260, 130), spline="round")
GUARD = Skin(loft([R0, R1, R2, R3, R4], [0, .28, .60, .80, 1], **FIT), CAMS)
GUARD = Skin(Creased(GUARD.S, [dict(line=GUARD.on(line(R2[10:-10]), n=90), high=np.interp(np.linspace(0, 1, 90), [0, .2, .8, 1], [0, .0015, .0022, .0010]), wide=(.040, .040), sharp=.006)]), CAMS)
whole = sg.box(0, 0, GUARD.F.pu[-1], GUARD.F.pv[-1])
H.put("fork", "paint", GUARD.cut(whole, gap=0.0, radius=.0015, depth=.005, middle=True, cell=.007, step=.005), mirror=True)
v, n, f = GUARD.cut(whole, gap=0.007, radius=.0005, depth=.0005, middle=True, cell=.02, step=.012, inset=.0070)
H.put("fork", "black", (v, -n, f[:, ::-1]), mirror=True)
# Behind the wheel a painted tongue goes down to 0.32 m, with sides that turn round the tyre.
a = np.radians(np.linspace(17, 92, 28))
rad = np.interp(np.degrees(a), [17, 55, 92], [.274, .268, .286])
arc_ = np.c_[0 * a, AXLE[1] + rad * np.sin(a), AXLE[2] + rad * np.cos(a)]
half = np.interp(np.degrees(a), [17, 22, 45, 92], [.030, .048, .066, .074])
back_of = nrm(arc_ - AXLE)
xs = np.linspace(-1, 1, 17)
sheet_ = np.stack([arc_ * [0, 1, 1] + np.c_[half * s, 0 * a, 0 * a] - back_of * (.034 * abs(s) ** 4) for s in xs], 1)
H.put("fork", "paint", face(grid(sheet_), (0, .9, 3)))
v, n, f = face(grid(sheet_ - back_of[:, None] * .003), (0, .9, 3))
H.put("fork", "black", (v, -n, f[:, ::-1]))

# ---------------------------------------------------------------- fork
TAN = np.tan(RAKE)
leg = lambda y, x=.0770: A([x, y, -.6500 + (y - RF) * TAN])
P = np.stack([leg(y) for y in (.2020, .2110, .2400, .2900, .3500, .4200, .4600)])
sec = np.stack([oval(a_, b_, 18, p_) for a_, b_, p_ in ((.0120, .0165, 2.6), (.0150, .0190, 2.6), (.0165, .0200, 2.8), (.0165, .0195, 2.5), (.0165, .0190, 2.2), (.0165, .0190, 2.1), (.0165, .0190, 2.1))])
H.put("fork", "alloy", bar(P, sec, up=(0, 0, 1)), mirror=True)
H.put("fork", "metal", bolt([.0905, *AXLE[1:]], [1, 0, 0], .0110, .010), lathe([.087, *AXLE[1:]], [.093, *AXLE[1:]], [(0, .0160), (.004, .0160), (.0045, .010)], 20), mirror=True)
H.put("fork", "metal", tube([[-.085, *AXLE[1:]], [.085, *AXLE[1:]]], .0080, 10))
H.put("fork", "chrome", tube([leg(.43), leg(.600)], .0130, 14), mirror=True)
on_axis = lambda y: AT + UP * ((y - AT[1]) / UP[1])
H.put("bar", "black", tube([on_axis(.585), on_axis(.885)], .019, 14), bar(np.stack([leg(.575) * [k, 1, 1] for k in (-1.25, -.6, 0, .6, 1.25)]), oval(.030, .013, 12, 3.5), up=(0, 1, 0)))

# ---------------------------------------------------------------- brake, on the left leg
wheel_at = lambda m, x=0.0, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + AXLE + [x, 0, 0], m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
cal = melt([limb([[-.0790, .2560, -.5770], [-.0790, .2100, -.5770]], [(.0190, .0230), (.0190, .0230)], 2.8, up=(0, 0, 1)), limb([[-.0790, .2330, -.5700], [-.0790, .2330, -.5380]], [(.0150, .0170), (.0120, .0110)], 2.6)], .004)
H.put("fork", "black", skinned(cal, [-.108, .175, -.61], [-.05, .29, -.515], .0042, half=False), lathe([-.0960, .2334, -.5770], [-.1045, .2334, -.5770], [(0, .0215), (.0065, .0215), (.0080, .0200), (.0085, .0175), (.0060, .0001)], 28))
bracket = sg.Polygon([(-.602, .280), (-.590, .288), (-.565, .284), (-.548, .262), (-.556, .205), (-.575, .188), (-.605, .200), (-.628, .213), (-.618, .235)]).buffer(.002)
H.put("fork", "black", plate(bracket, lambda q, h: np.c_[-.0680 - np.reshape(h, -1), q[:, 1], q[:, 0]], .007, .0010, 1))
for y, z, r_, x in ((.2740, -.5930, .0090, -.0750), (.2770, -.5650, .0100, -.0760), (.2075, -.6000, .0080, -.0750), (.2190, -.6190, .0085, -.0750)): H.put("fork", "metal", bolt([x, y, z], [-1, 0, 0], r_, .006))
hose = line([-.0800, .2560, -.5320], [-.0810, .2700, -.5180], [-.0800, .2900, -.5150], [-.0790, .3150, -.5240], [-.0790, .3400, -.5290], [-.0800, .3620, -.5200], [-.0800, .3900, -.5080], [-.0780, .4400, -.4920], [-.0600, .5200, -.4600], n=34)
H.put("fork", "black", tube(hose, .0052, 8), tube(line([-.080, .350, -.5260], [-.080, .372, -.5170]), .0088, 10))
H.put("fork", "metal", plate(sg.Polygon([(-.572, .384), (-.572, .372), (-.545, .360), (-.538, .374)]), lambda q, h: np.c_[-.0745 - np.reshape(h, -1), q[:, 1], q[:, 0]], .008, .001, 1))


# ---------------------------------------------------------------- front wheel: five spokes that part like a Y, from the drawing
def ring_(prof, k=80, inward=True): return wheels.orient(wheels.lathe(prof, k), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]] * (-1 if inward else 1))


def rim_profile(flange, inner, w):
    """From the flange, whose radius shows beside the tyre, over the step to the well, and the same on the other side."""
    half = [(flange - .001, w + .0005), (flange - .0015, w + .0030), (flange - .0045, w + .0034), (flange - .0065, w + .0010), (flange - .0110, w - .0010), (flange - .0125, w - .0040), (flange - .0165, w - .0050), (inner + .0025, w - .0095), (inner, w - .0150), (inner - .0005, 0)]
    return half + [(r, -x) for r, x in half[-2::-1]]


FLANGE, WELL = .1660, .1430
turn_ = lambda q, k: affinity.rotate(q, 180 + 72 * k, origin=(0, 0))          # drawn as (outwards, across), the first one straight down
spoke = sg.Polygon([(.030, -.0290), (.050, -.0225), (.070, -.0200), (.090, -.0205), (.105, -.0245), (.120, -.0345), (.137, -.0465), (.146, -.0480), (.146, .0480), (.137, .0465), (.120, .0345), (.105, .0245), (.090, .0205), (.070, .0200), (.050, .0225), (.030, .0290)])
fork_ = sg.Polygon([(.1080, 0), (.1255, -.0235), (.1330, -.0275), (.1385, -.0235), (.1395, 0), (.1385, .0235), (.1330, .0275), (.1255, .0235)]).buffer(-.003).buffer(.003)
S5 = shapely.unary_union([turn_(spoke, k) for k in range(5)] + [sg.Point(0, 0).buffer(.0420, 40), sg.Point(0, 0).buffer(.1470, 96).difference(sg.Point(0, 0).buffer(.1405, 96))])
S5 = S5.buffer(-.0015).buffer(.0045).buffer(-.0030).difference(shapely.unary_union([turn_(fork_, k) for k in range(5)])).difference(sg.Point(0, 0).buffer(.0190, 28))
# Flutes: one groove down each arm.
flutes = shapely.unary_union([turn_(sg.LineString(l).buffer(.0028, 3), k) for k in range(5) for l in ([(.066, -.0085), (.098, -.0095), (.131, -.0350)], [(.066, .0085), (.098, .0095), (.131, .0350)])])
inside_ = wheels.inside_by(S5)
in_flute = lambda q: np.where(shapely.contains_xy(flutes, q[:, 0], q[:, 1]), np.minimum(shapely.distance(flutes.boundary, shapely.points(q)) / .0016, 1), 0)
rise_ = lambda q: np.interp(np.hypot(*q.T), [.02, .040, .060, .100, .130, .146], [.0320, .0310, .0230, .0205, .0190, .0185]) - .0045 * np.exp(-np.maximum(inside_(q), 0) / .0030) - .0038 * in_flute(q)
for flip in (False, True): H.put("wheel-f", "rim", wheel_at(wheels.relief(S5, rise_, cell=.0065, step=.0055, wall=.016, draft=.05), 0, flip))
H.put("wheel-f", "rim", wheel_at(ring_(rim_profile(FLANGE, WELL, .0265), 96)), wheel_at(ring_([(.0420, .030), (.0425, -.030)], 40, False)))
H.put("wheel-f", "metal", wheel_at(ring_([(.0260, .033), (.0190, .036), (.0120, .060), (.0110, .060)], 28, False)), wheel_at(ring_([(.0260, .033), (.0190, .036), (.0120, .052), (.0110, .052)], 28, False), 0, True))
H.put("wheel-f", "rubber", wheel_at(tyre(90, 90, 12, .057, OD=2 * RF, around=104)))
CUTS = [[(.07, .00), (.20, .50), (.44, 1.10), (.86, 1.60)], [(-.07, .50), (-.20, 1.0), (-.44, 1.60), (-.86, 2.10)], [(.60, .55), (.95, .85)], [(-.60, 1.05), (-.95, 1.35)], [(.02, -.05), (-.02, .45), (.02, .95)]]
H.put("wheel-f", "groove", wheel_at(grooves(90, 90, 12, CUTS, 24, OD=2 * RF, wide=.0044, turn=-1)))
# Disc: 178 mm, black as the pictures have it, its face where the pads run bright, and three rows of holes.
dx = -.0560
disc_ = sg.Point(0, 0).buffer(.0890, 64).difference(sg.Point(0, 0).buffer(.0300, 40)).difference(shapely.unary_union([sg.Point(np.cos(a_) * .0410, np.sin(a_) * .0410).buffer(.0090, 8) for a_ in np.linspace(0, 2 * np.pi, 5, endpoint=False) + .3])).simplify(.0002)
H.put("wheel-f", "disc", plate(disc_, lambda q, h: AXLE + np.c_[dx - np.reshape(h, -1), q[:, 0], q[:, 1]], .0036, .0005, 1), plate(disc_, lambda q, h: AXLE + np.c_[dx + .0036 + np.reshape(h, -1), q[:, 0], q[:, 1]], .0001, 0, 1))
dots = []
for k in range(30):
    a_ = 2 * np.pi * k / 30
    c = A([np.cos(a_), np.sin(a_)]) * (.0820, .0750, .0680)[k % 3]
    dots.append(face(plate(sg.Point(*c).buffer(.0038, 3), lambda q, h: AXLE + np.c_[np.full(len(q), dx - .0003), q[:, 0], q[:, 1]], .00001, 0, 1), (-9, *AXLE[1:])))
H.put("wheel-f", "bore", *dots)
for k in range(5):
    a_ = 2 * np.pi * k / 5 + .93
    H.put("wheel-f", "metal", bolt(AXLE + [dx - .0005, np.cos(a_) * .0405, np.sin(a_) * .0405], [-1, 0, 0], .0068, .005))
H.put("wheel-f", "rim", wheel_at(ring_([(.050, -.0525), (.050, -.034), (.035, -.032)], 40, False)))
VALVE = AXLE + [0, *(A([-np.cos(np.radians(30)), -np.sin(np.radians(30))]) * .139)]
H.put("wheel-f", "black", tube([VALVE, VALVE + (AXLE - VALVE) * .19 + [.012, 0, 0]], [.0045, .0036], 8))

if __name__ == "__main__":
    import pickle
    pickle.dump(dict(H), open(WORK / "head.pkl", "wb"))
    trail = float(-AXLE[2] + (AT[2] - AT[1] * UP[2] / UP[1])) * -1
    json.dump(dict(at=AT.tolist(), up=UP.tolist(), rake=90 - float(np.degrees(RAKE)), trail=trail, grip=END.tolist(), bar=IN.tolist(), axle=AXLE.tolist()), open(WORK / "axis.json", "w"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    print("axis through", AT.round(4), "rake", round(float(np.degrees(RAKE)), 1), "trail", round(trail, 4))
    for v in asked("d_right", "d_front"): sketch(H, v, WORK / f"h_{v}.jpg", wide=800, crop=dict(CROP, d_right=(2900, 0, 4896, 3520), cream=(40, 0, 820, 1290), quarter=(420, 60, 760, 650), street1=(1080, 40, 1760, 1160), behind=(230, 40, 480, 440)).get(v))
