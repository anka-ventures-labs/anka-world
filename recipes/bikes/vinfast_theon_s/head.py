"""What turns with the bar: cowl with its small screen, dash, switches, grips, levers, mirrors, and below it mudguard, fork, brake and front wheel.

All places are read in the drawings, seen from the side (y, z) and from the front (x, y)."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from vehicles import panels, wheels
from vehicles.shapes import even, face, fill, grid, join, lerp, nrm, oval
from vehicles.twowheel import Skin, bar, bolt, grooves, lathe, limb, loft, melt, plate, skinned, tube, tyre, walk, word

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
drawn = lambda *p: side(PIX(*p))
CELL = float(os.environ.get("CELL", 0.0034))

# ---------------------------------------------------------------- the axis everything here turns about: square to the joint of cowl and body, through its middle. The fork legs lie at the same 25 degrees
RF = .2785
AXLE = A([0, RF, -.6750])
RAKE = np.radians(25)
JOINT = A([[-.2780, .9290], [-.3660, .9700]])                   # z, y of its two ends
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



CORE = gauge(PIX((-.262, 1.0660), (-.331, 1.1170), (-.350, 1.1130), (-.405, 1.0860), (-.432, 1.0600), (-.448, 1.0130), (-.440, 1.0060), (-.385, .9880), (-.300, .9860), (-.246, .9950), (-.240, 1.0150)), .005)
WING = gauge(PIX((-.268, 1.0560), (-.300, 1.0740), (-.350, 1.0750), (-.392, 1.0690), (-.402, 1.0500), (-.388, 1.0000), (-.374, .9800), (-.300, .9800), (-.262, .9950), (-.254, 1.0200)), .0045)
NECK = gauge(PIX((0, -.374), (.056, -.366), (.066, -.350), (.060, -.300), (.034, -.268), (0, -.264), (-.034, -.268), (-.060, -.300), (-.066, -.350), (-.056, -.366)), .005)
joint_n = nrm(A([0, JOINT[0, 0] - JOINT[1, 0], JOINT[1, 1] - JOINT[0, 1]]))
END_X = .1780


def flesh(p):
    q = np.stack([p[..., 2], p[..., 1]], -1)
    ax = np.abs(p[..., 0])
    t = np.clip((ax - .062) / .050, 0, 1)
    a = lerp(CORE(q), WING(q), t * t * (3 - 2 * t))
    y = p[..., 1]
    k = np.interp(y, [.925, .97, 1.0], [.92, 1.0, 1.08])
    b = np.maximum(NECK(np.stack([p[..., 0] / k, p[..., 2] - (y - .950) * .30], -1)), y - 1.02)
    m, k = np.minimum(a, b), .008
    return m - k * np.log(np.exp(-(a - m) / k) + np.exp(-(b - m) / k))


HOLE = gauge(PIX((-.300, 1.0400), (-.345, 1.0340), (-.3800, 1.0220), (-.3760, .9960), (-.330, .9900), (-.292, 1.0000)), .003)
hollow = lambda p: np.maximum(HOLE(np.stack([p[..., 2], p[..., 1]], -1)), .1520 - np.abs(p[..., 0]))


def cowl(p):
    d = soft_max(flesh(p), -(p - AT) @ joint_n + .0015, .0012)
    d = soft_max(d, np.abs(p[..., 0]) - END_X, .0018)
    return soft_max(d, -hollow(p), .0014)


def split(p):
    """How far behind the joint of its front and its rear half a place lies: a line that runs along under the dash's hood and down before the switches."""
    y = p[..., 1]
    return p[..., 2] - np.interp(y, [.92, .985, 1.03, 1.08, 1.12], [-.352, -.330, -.312, -.330, -.352])


LO, HI = [0, .915, -.460], [.186, 1.130, -.225]
H.put("bar", "panel", skinned(lambda p: soft_max(cowl(p), split(p) + .0009, .0009), LO, HI, CELL))
H.put("bar", "panel", skinned(lambda p: soft_max(cowl(p) + .0006, -split(p), .0009), LO, HI, CELL * 1.05))
H.put("bar", "groove", skinned(lambda p: cowl(p) + .0024, LO, HI, CELL * 2.2))
# A dark collar in the joint between cowl and body, which nobody sees through.
H.put("bar", "groove", skinned(lambda p: np.maximum(NECK(np.stack([p[..., 0], p[..., 2]], -1)) + .0055, np.abs((p - AT) @ joint_n) - .0085), [0, .91, -.39], [.08, .99, -.25], CELL * 1.6))


def meet_from(at, d, field=cowl):
    """Where a straight way from outside enters the cowl, and which way the cowl faces there."""
    at, d = A(at, float), nrm(A(d, float))
    t = np.linspace(0, .3, 1200)
    k = int(np.argmax(field(at + t[:, None] * d) < 0))
    p = at + t[k] * d
    return p, nrm(A([field(p[None] + q)[0] - field(p[None] - q)[0] for q in np.eye(3) * 6e-4]))


# ---------------------------------------------------------------- the small screen, with badge and four screws
Vp = A([(1.1450, -.3570), (1.1130, -.4020), (1.0800, -.4400), (1.0330, -.4640), (.9950, -.4840), (.9880, -.4880)])          # y, z of its front in the middle
VZ = PchipInterpolator(Vp[::-1, 0], Vp[::-1, 1])
vy = np.linspace(.9890, 1.1450, 61)
W_ = PchipInterpolator([.9890, 1.0000, 1.0280, 1.0600, 1.0914, 1.1200, 1.1450], [.0480, .0640, .0757, .0840, .0915, .0720, .0470])(vy)
back = np.interp(vy, [.989, 1.03, 1.0914, 1.145], [.030, .034, .038, .012])          # how far its sides lie behind
vis = np.stack([np.c_[W_ * s, vy, VZ(vy) + back * (.18 * s**2 + .82 * s**4)] for s in np.linspace(0, 1, 21)], 1)
VIS = Skin(loft([np.stack([np.interp(np.linspace(0, 1, 241), np.linspace(0, 1, 61), vis[:, j, k]) for k in range(3)], 1) for j in (0, 5, 10, 15, 20)], [0, .25, .5, .75, 1], knots=(np.r_[0, .06, .15, .3, .45, .6, .72, .84, .93, 1], np.r_[0, .15, .3, .45, .6, .75, .88, 1]), middle=True), CAMS)
whole = panels.rnd(sg.box(0, -VIS.F.pv[-1], VIS.F.pu[-1], VIS.F.pv[-1]), .012).intersection(sg.box(0, 0, 9, 9))
H.put("bar", "panel", VIS.cut(whole, gap=0, radius=.0015, depth=.0040, middle=True, cell=.007, step=.005), mirror=True)
v, n, f = VIS.cut(whole, gap=.001, radius=.0003, depth=.0005, middle=True, cell=.010, step=.008, inset=.0042)
H.put("bar", "black", (v, -n, f[:, ::-1]), mirror=True)
fr = lambda *xy: VIS.seen("d_front", CAMS["d_front"].project(np.c_[A(xy, float), np.full(len(xy), -.46)])[0])
for x, y in ((.0683, 1.0620), (.0647, 1.0330)):
    c = fr((x, y), (x, y))[0]
    H.put("bar", "groove", VIS.raised(sg.Point(c).buffer(.0072, 6), .0006, .0002, 0, .01), mirror=True)
    H.put("bar", "gloss", VIS.raised(sg.Point(c).buffer(.0048, 6), .0026, .0004, .0010, .01), mirror=True)
half = fr((.0004, .9985), (.0100, 1.0060), (.0360, 1.0560), (.0345, 1.0600), (.0290, 1.0560), (.0004, 1.0170))
half[[0, -1], 1] = 0
H.put("bar", "chrome", VIS.slab(VIS.over(sg.Polygon(half).buffer(0)), .0040, .0005, .0014, .008, 2))

# ---------------------------------------------------------------- dash, in the slant behind the hood
S0, S1 = A([0, 1.1080, -.3270]), A([0, 1.0540, -.2560])
oy = nrm(S0 - S1)
slant = nrm(np.cross(oy, [1.0, 0, 0]))
slant = slant if slant[1] > 0 else -slant
C_ = lerp(S0, S1, .46)
on_dash = lambda up: (lambda q, h: C_ + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * oy + (np.reshape(h, (-1, 1)) + up) * slant)
glass = panels.rnd(sg.Polygon([(-.080, -.030), (-.068, -.043), (.068, -.043), (.080, -.030), (.080, .026), (.066, .043), (-.066, .043), (-.080, .026)]), .006)
H.put("bar", "black", plate(glass.buffer(.0040), on_dash(-.004), .013, .0020, 3, .02))
H.put("bar", "gloss", plate(glass, on_dash(.0086), .0014, .0006, 1, .02))
H.put("bar", "screen", plate(glass.buffer(-.0120), on_dash(.0092), .0012, .0003, 1, .02))

# ---------------------------------------------------------------- bar ends, right side; the left is their mirror image
END, IN = A([.3400, 1.0136, -.2250]), A([.1960, 1.0290, -.2730])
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
BALL = A([.3340, .9830, -.3430])
bow_ = line([.176, 1.0060, -.3180], [.205, 1.0050, -.3300], [.250, 1.0020, -.3420], [.300, .9900, -.3470], BALL, n=18)
r = np.interp(np.linspace(0, 1, 18), [0, .2, .8, 1], [.0085, .0068, .0056, .0046])
H.put("bar", "alloy", bar(bow_, oval(1, 1, 10)[None] * np.stack([r * .62, r], 1)[:, None, :], up=(0, 1, 0)), lathe(BALL - [.009, 0, 0], BALL + [.009, 0, 0], [(0, .0002), (.0012, .0045), (.0045, .0080), (.009, .0090), (.0135, .0080), (.0168, .0045), (.018, .0002)], 14), mirror=True)
# The switch block: a box that stands out of the cowl behind, with four keys on the right one, a cross on the left one; here both have three.
blk = melt([limb([[.1560, 1.0290, -.2700], [.2060, 1.0250, -.2640]], [(.0340, .0400), (.0300, .0370)], 3.4, up=(0, 1, 0))], .004)
H.put("bar", "black", skinned(blk, [.110, .97, -.34], [.250, 1.09, -.20], .0042, half=False), mirror=True)
for at_, w, h in (([.1800, 1.0520, -.2420], .0110, .0065), ([.1790, 1.0310, -.2300], .0085, .0120), ([.1780, 1.0060, -.2360], .0110, .0065)):
    p, n_ = meet_from(A(at_) + [0, .02, .09], [0, -.2, -1], blk)
    ex = nrm(A([1.0, 0, 0]) - n_ * n_[0])
    ey = np.cross(n_, ex)
    H.put("bar", "gloss", plate(sg.box(-w, -h, w, h).buffer(.0015), lambda q, h_: p + q[:, :1] * ex + q[:, 1:] * ey + (np.reshape(h_, (-1, 1)) - .002) * n_, .0065, .0014, 2, .02), mirror=True)
p, n_ = meet_from([.1540, 1.0270, -.60], [0, 0, 1])
H.put("bar", "groove", bolt(p, n_, .0068, .0008, 12), mirror=True)

# ---------------------------------------------------------------- mirrors: wedge-shaped, on a bent stalk
MO = A([(.3956, 1.2013), (.3907, 1.2208), (.3773, 1.2257), (.3138, 1.2306), (.2783, 1.2294), (.2649, 1.2208), (.2478, 1.1696), (.2490, 1.1525), (.2600, 1.1427), (.2893, 1.1439), (.3626, 1.1573), (.3821, 1.1696), (.3919, 1.1867)])
mc = MO.mean(0)
mir = panels.rnd(sg.Polygon(MO - mc), .006)
Mz = lambda q: -.3080 - (q[:, 1]) * .10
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
foot = A([.1890, 1.0480, -.3230])
H.put("bar", "black", lathe(foot, foot + [0, .1, -.004], [(-.010, .0170), (.012, .0172), (.030, .0125), (.0440, .0085), (.0450, .0055)], 18), mirror=True)
H.put("bar", "black", tube(line(foot + [0, .040, -.002], [.1880, 1.1000, -.3265], [.1905, 1.1140, -.3275], [.1980, 1.1245, -.3285], [.2090, 1.1310, -.3290], [.2530, 1.1510, -.3260], n=26), .0052, 10), tube([[.2450, 1.1475, -.3270], [.2640, 1.1560, -.3220]], [.0070, .0110], 10), mirror=True)

# ---------------------------------------------------------------- mudguard: a flat blade ahead, and an arm on each side down to the legs' covers
crown = side(((4005, 1700), (4060, 1682), (4200, 1668), (4330, 1678), (4450, 1700), (4550, 1722), (4562, 1735)))
at = [0, .12, .35, .6, .85, .97, 1]
M0 = walk(line(crown), [(0, 0), (.12, crown[1]), (.35, crown[2]), (.6, crown[3]), (.85, crown[4]), (.97, crown[5]), (1, 1)])
def rail(*rows, n=241):
    r_ = A(rows, float)
    return PchipInterpolator(r_[:, 0], r_[:, 1:])(np.linspace(0, 1, n))
M1 = rail((0, .0560, .5640, -.5800), (.12, .0600, .5700, -.6020), (.35, .0620, .5720, -.6590), (.6, .0600, .5660, -.7120), (.85, .0560, .5570, -.7600), (.97, .0510, .5500, -.7980), (1, .0490, .5450, -.8030))
M2 = rail((0, .0700, .5480, -.5860), (.12, .0760, .5480, -.6060), (.35, .0790, .5450, -.6600), (.6, .0750, .5420, -.7120), (.85, .0680, .5410, -.7600), (.97, .0580, .5410, -.7960), (1, .0520, .5410, -.8020))
M3 = rail((0, .0720, .5380, -.5900), (.12, .0780, .5340, -.6080), (.35, .0800, .5300, -.6600), (.6, .0750, .5320, -.7120), (.85, .0670, .5360, -.7590), (.97, .0560, .5390, -.7950), (1, .0500, .5400, -.8010))
GUARD = Skin(loft([M0, M1, M2, M3], [0, .55, .85, 1], knots=(np.r_[0, .06, .13, .25, .4, .55, .7, .84, .93, 1], np.r_[0, .2, .4, .55, .68, .78, .86, 1]), middle=True, fine=(200, 110)), CAMS)
whole = sg.box(0, 0, GUARD.F.pu[-1], GUARD.F.pv[-1])
H.put("fork", "panel", GUARD.cut(whole, gap=0.0, radius=.0012, depth=.004, middle=True, cell=.009, step=.006), mirror=True)
v, n, f = GUARD.cut(whole, gap=.002, radius=.0004, depth=.0005, middle=True, cell=.02, step=.012, inset=.0045)
H.put("fork", "black", (v, -n, f[:, ::-1]), mirror=True)

# ---------------------------------------------------------------- fork: bright tubes above, silver sliders below, a black cover over each
TAN = np.tan(RAKE)
leg = lambda y, x=.1015: A([x, y, -.6750 + (y - RF) * TAN])
P = np.stack([leg(y) for y in (.2470, .2560, .2900, .3400, .4000, .4600, .4900, .5000)])
sec = np.stack([oval(a_, b_, 18, p_) for a_, b_, p_ in ((.0130, .0170, 2.8), (.0160, .0210, 2.8), (.0170, .0210, 2.8), (.0170, .0185, 2.4), (.0170, .0175, 2.1), (.0185, .0185, 2.0), (.0195, .0195, 2.0), (.0180, .0180, 2.0))])
H.put("fork", "alloy", bar(P, sec, up=(0, 0, 1)), mirror=True)
H.put("fork", "groove", tube([leg(.4990), leg(.5060)], .0165, 16), mirror=True)
H.put("fork", "chrome", tube([leg(.495), leg(.690)], .0150, 16), mirror=True)
cov = panels.rnd(sg.Polygon([(-.5330, .5130), (-.5810, .5310), (-.6010, .5030), (-.6220, .5130), (-.6330, .5080), (-.6950, .3680), (-.6830, .3580), (-.6550, .3510), (-.6230, .3580), (-.6170, .3660)]), .005)
bow = lambda q, h: np.c_[.1450 + np.reshape(h, -1) - 9.0 * (q[:, 0] - (-.6750 + (q[:, 1] - RF) * TAN) + .012) ** 2, q[:, 1], q[:, 0]]
H.put("fork", "panel", plate(cov, bow, .0160, .0060, 4, .010), mirror=True)
for z_, y_ in ((-.6225, .4380), (-.6480, .3845)): H.put("fork", "groove", lathe([.1400, y_, z_], [.150, y_, z_], [(0, .0085), (.0062, .0085), (.0064, .0001)], 18), mirror=True); H.put("fork", "metal", bolt([.1455, y_, z_], [1, 0, 0], .0050, .003, 12), mirror=True)
H.put("fork", "metal", bolt([.1160, *AXLE[1:]], [1, 0, 0], .0120, .010), lathe([.112, *AXLE[1:]], [.119, *AXLE[1:]], [(0, .0170), (.005, .0170), (.0055, .010)], 20), mirror=True)
H.put("fork", "metal", tube([[-.112, *AXLE[1:]], [.112, *AXLE[1:]]], .0085, 10))
on_axis = lambda y: AT + UP * ((y - AT[1]) / UP[1])
H.put("bar", "black", tube([on_axis(.640), on_axis(.945)], .020, 14), bar(np.stack([leg(.640) * [k, 1, 1] for k in (-1.2, -.6, 0, .6, 1.2)]), oval(.030, .016, 12, 3.5), up=(0, 1, 0)))

# ---------------------------------------------------------------- brake, on the left leg
wheel_at = lambda m, x=0.0, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + AXLE + [x, 0, 0], m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
at_l = lambda px, py, x: AXLE + A([x, (500 - py) * .000493, (px - 500) * .000493])          # places in a cut from the left drawing, centred on the axle
cal = melt([limb([at_l(700, 400, -.092), at_l(715, 510, -.092)], [(.0200, .0250), (.0200, .0220)], 2.6, up=(0, 0, 1)), limb([at_l(720, 440, -.088), at_l(790, 440, -.088)], [(.0150, .0260), (.0120, .0200)], 2.8), limb([at_l(640, 500, -.090), at_l(700, 460, -.090)], [(.0060, .0120), (.0080, .0140)], 2.6)], .004)
H.put("fork", "alloy", skinned(cal, [-.125, .19, -.64], [-.05, .40, -.50], .0042, half=False))
for px, py in ((702, 415), (713, 495)): H.put("fork", "silver", lathe(at_l(px, py, -.108), at_l(px, py, -.118), [(0, .0165), (.0040, .0165), (.0052, .0150), (.0046, .0001)], 26))
br = sg.Polygon([(680, 315), (715, 345), (690, 470), (655, 505), (600, 500), (565, 470), (610, 400), (655, 340)])
H.put("fork", "alloy", plate(affinity.affine_transform(br, [.000493, 0, 0, -.000493, -.2465, .2465]).buffer(.002), lambda q, h: AXLE + np.c_[-.0720 - np.reshape(h, -1), q[:, 1], q[:, 0]], .008, .0012, 1))
for px, py in ((680, 313), (660, 463), (653, 502)): H.put("fork", "metal", bolt(at_l(px, py, -.080), [-1, 0, 0], .0085, .006))
hose = line(at_l(775, 400, -.094), at_l(810, 360, -.096), at_l(870, 300, -.098), at_l(905, 240, -.098), at_l(905, 180, -.097), at_l(870, 130, -.096), at_l(800, 125, -.094), [-.090, .520, -.530], [-.070, .600, -.470], n=36)
H.put("fork", "black", tube(hose, .0050, 8), tube(line(at_l(780, 395, -.094), at_l(835, 335, -.097)), .0080, 10))
H.put("fork", "alloy", plate(sg.box(-.020, -.008, .020, .008).buffer(.003), lambda q, h: at_l(765, 125, -.094) + np.c_[-np.reshape(h, -1), q[:, 1], q[:, 0]], .010, .0015, 1))


# ---------------------------------------------------------------- wheels: five pairs of bars that pass beside the hub, from the drawing
def ring_(prof, k=80, inward=True): return wheels.orient(wheels.lathe(prof, k), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]] * (-1 if inward else 1))


def rim_profile(flange, inner, w):
    """From the flange, whose radius shows beside the tyre, over the step to the well, and the same on the other side."""
    half = [(flange - .001, w + .0005), (flange - .0015, w + .0030), (flange - .0045, w + .0034), (flange - .0065, w + .0010), (flange - .0110, w - .0010), (flange - .0125, w - .0040), (flange - .0165, w - .0050), (inner + .0025, w - .0095), (inner, w - .0150), (inner - .0005, 0)]
    return half + [(r_, -x) for r_, x in half[-2::-1]]


FLANGE, WELL = .2150, .1860
_t = lambda g_, k: affinity.rotate(g_, -72 * k, origin=(0, 0))
_right = sg.Polygon([(.0905, -.3), (.1160, .3), (.6, .3), (.6, -.3)])          # beyond the outer bar of one pair
_above = _t(sg.Polygon([(.0420, -.3), (.0610, .3), (-.6, .3), (-.6, -.3)]), 1)          # before the inner bar of the next
OPEN = sg.Point(0, 0).buffer(.1840, 96).intersection(_right).intersection(_above)
OPEN = max(OPEN.geoms, key=lambda g_: g_.area) if hasattr(OPEN, "geoms") else OPEN
OPEN = OPEN.buffer(-.009).buffer(.009, 6)
SLOT = sg.LineString([(.0660, -.0080), (.0800, .1620)]).buffer(.0060, 6)
SPOKES = sg.Point(0, 0).buffer(.1900, 120).difference(shapely.unary_union([_t(OPEN, k) for k in range(5)] + [_t(SLOT, k) for k in range(5)])).difference(sg.Point(0, 0).buffer(.0190, 28))
SPOKES = max(SPOKES.geoms, key=lambda g_: g_.area) if hasattr(SPOKES, "geoms") else SPOKES
_in = wheels.inside_by(SPOKES)
_rise = lambda q: np.interp(np.hypot(*q.T), [.02, .045, .070, .110, .160, .188], [.0330, .0320, .0250, .0190, .0180, .0190]) - .0050 * np.exp(-np.maximum(_in(q), 0) / .0032)


def cast_wheel(put, part, centre, hub):
    """The cast wheel, seen from the right as drawn: the front of the bike is at positive u."""
    def place(m, flip=False):
        v_, n_, f_ = m
        k = A([-1.0 if flip else 1.0, 1, -1.0])          # the relief's second axis is along the bike, drawn forwards
        g_ = f_ if np.prod(k) > 0 else f_[:, ::-1]
        return v_[:, [0, 2, 1]] * k + centre, n_[:, [0, 2, 1]] * k, g_
    for flip in (False, True):
        put(part, "rim", place(wheels.relief(SPOKES, _rise, cell=.0075, step=.006, wall=.015, draft=.05), flip))
    at_ = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + centre, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
    put(part, "rim", at_(ring_(rim_profile(FLANGE, WELL, hub), 104)))
    for s in (-1, 1): put(part, "stripe", at_(ring_([(FLANGE - .0076, s * (hub + .0010)), (FLANGE - .0108, s * (hub - .0004))], 80)))


cast_wheel(H.put, "wheel-f", AXLE, .0300)
H.put("wheel-f", "rim", wheel_at(ring_([(.0420, .032), (.0425, -.032)], 40, False)))
for flip in (False, True): H.put("wheel-f", "metal", wheel_at(ring_([(.0260, .034), (.0190, .038), (.0130, .086), (.0120, .086)], 28, False), 0, flip))
H.put("wheel-f", "rubber", wheel_at(tyre(100, 80, 16, .064, OD=2 * RF, around=112)))
CUTS = [[(.10, .00), (.30, .35), (.62, .55), (.95, .62)], [(-.10, .50), (-.30, .85), (-.62, 1.05), (-.95, 1.12)], [(.42, .05), (.66, .42)], [(-.42, .55), (-.66, .92)]]
H.put("wheel-f", "groove", wheel_at(grooves(100, 80, 16, CUTS, 18, OD=2 * RF, wide=.0044, turn=-1)))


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


brake_disc(H.put, "wheel-f", AXLE, -.0560, .1170, 36, .0420)
teeth = shapely.unary_union([affinity.rotate(sg.box(.0335, -.0011, .0465, .0011), 360 * k / 48, origin=(0, 0)) for k in range(48)] + [sg.Point(0, 0).buffer(.0350, 48), sg.Point(0, 0).buffer(.0500, 48).difference(sg.Point(0, 0).buffer(.0455, 48))]).difference(sg.Point(0, 0).buffer(.0260, 32)).simplify(.0001)
H.put("wheel-f", "alloy", plate(panels.big(teeth), lambda q, h: AXLE + np.c_[-.0640 - np.reshape(h, -1), q[:, 0], q[:, 1]], .0020, 0, 1))
H.put("wheel-f", "rim", wheel_at(ring_([(.050, -.0525), (.050, -.034), (.035, -.032)], 40, False)))
VALVE = AXLE + [0, *(A([-np.cos(np.radians(42)), -np.sin(np.radians(42))]) * .184)]
H.put("wheel-f", "black", tube([VALVE, VALVE + (AXLE - VALVE) * .17 + [.014, 0, 0]], [.0045, .0036], 8))

if __name__ == "__main__":
    import pickle
    pickle.dump(dict(H), open(WORK / "head.pkl", "wb"))
    trail = float(-AXLE[2] + (AT[2] - AT[1] * UP[2] / UP[1])) * -1
    json.dump(dict(at=AT.tolist(), up=UP.tolist(), rake=90 - float(np.degrees(RAKE)), trail=trail, grip=END.tolist(), bar=IN.tolist(), axle=AXLE.tolist()), open(WORK / "axis.json", "w"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    print("axis through", AT.round(4), "rake", round(float(np.degrees(RAKE)), 1), "trail", round(trail, 4))
    for v in asked("d_right", "d_front"): sketch(H, v, WORK / f"h_{v}.jpg", wide=800, crop=dict(CROP, d_right=(3000, 0, 4992, 3152), n007=(660, 60, 1580, 1310), n006=(1080, 130, 1660, 1200)).get(v))
