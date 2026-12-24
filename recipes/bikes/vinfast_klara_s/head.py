"""What turns with the bar: the painted cowl with its headlamp and dash, grips, levers, mirrors, and below it mudguard, fork and front wheel.

All places are read in the drawings, seen from the side (y, z) and from the front or the rider's place (x, y)."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from shapely import affinity

from vehicles import panels, wheels
from vehicles.shapes import even, face, fill, grid, join, lerp, nrm, oval, smoothn
from vehicles.twowheel import Skin, bar, bolt, grooves, lathe, limb, loft, melt, plate, skinned, tube, tyre

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
CELL = float(os.environ.get("CELL", 0.0032))

# ---------------------------------------------------------------- the axis everything here turns about
# Square to the joint of cowl and body, through its middle, and along the fork legs: both say 27 degrees.
RF, RR = .2585, .2358
AXLE = A([0, RF, -.6605])
JOINT = A([[-.2335, .8565], [-.3535, .9180]])                   # z, y of its two ends
UP = A([0, np.cos(np.radians(27)), np.sin(np.radians(27))])
AT = A([0, *JOINT.mean(0)[::-1]])

# ---------------------------------------------------------------- cowl: flat faces with narrow round edges, melted together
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


# Half of the lamp ring's outline, seen from the front: a hexagon with bowed sides.
HEX = PIX((0, 1.1060), (.034, 1.1030), (.0500, 1.0945), (.0640, 1.0790), (.0790, 1.0590), (.0920, 1.0380), (.0985, 1.0235), (.0985, 1.0140), (.0930, 1.0010), (.0800, .9830), (.0640, .9665), (.0480, .9540), (.0280, .9475), (0, .9455))
INNER_HEX = PIX((0, 1.0870), (.030, 1.0850), (.0390, 1.0790), (.0520, 1.0635), (.0630, 1.0470), (.0720, 1.0290), (.0750, 1.0190), (.0730, 1.0080), (.0640, .9920), (.0530, .9780), (.0440, .9690), (.0360, .9655), (0, .9630))
ring_of = lambda half: np.vstack([half, (half * [-1, 1])[-2:0:-1]])
MID = A([0, 1.0255])


def pod(p):
    """The helmet behind the lamp. Its crown rises to 1.124 m where the dash begins."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    t = np.clip((z + .405) / .115, 0, 1.6)
    high, low, wide = lerp(1.000, 1.270, t), lerp(1.0, 1.06, t), lerp(1.0, 1.045, np.minimum(t, 1))
    v = np.where(y > MID[1], (y - MID[1]) / high, (y - MID[1]) / low) + MID[1]
    return HULL(np.stack([x / wide, v], -1))


HULL = gauge(ring_of(HEX), .0022)
# The wings, seen from the side: their section where they leave the pod and at their open ends.
WING_IN = PIX((-.262, 1.0862), (-.322, 1.0822), (-.344, 1.0630), (-.353, 1.0200), (-.352, .9950), (-.330, .9680), (-.290, .9600), (-.195, .9600), (-.180, .9750), (-.178, 1.0060), (-.215, 1.0470))
WING_OUT = PIX((-.256, 1.0625), (-.300, 1.0440), (-.338, 1.0220), (-.3545, 1.0070), (-.350, .9930), (-.325, .9745), (-.300, .9640), (-.275, .9600), (-.222, .9640), (-.205, .9780), (-.203, 1.0050), (-.216, 1.0290))
wing_in, wing_out = gauge(WING_IN, .0035), gauge(WING_OUT, .0025)


def wing(p):
    x = np.abs(p[..., 0])
    q = np.stack([p[..., 2], p[..., 1]], -1)
    t = np.clip((x - .085) / (.205 - .085), 0, 1.2)
    # The top falls away outwards: 1.081 m beside the pod, 1.058 at the end.
    return lerp(wing_in(q), wing_out(q), t)


NECK = gauge(PIX((0, -.360), (.034, -.356), (.056, -.335), (.066, -.300), (.0665, -.262), (.058, -.226), (.040, -.205), (0, -.200), (-.040, -.205), (-.058, -.226), (-.0665, -.262), (-.066, -.300), (-.056, -.335), (-.034, -.356)), .006)


def neck(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    # Seen from the rider it narrows downwards, and it leans with the fork.
    k = np.interp(y, [.855, .88, .93, .96], [.86, .92, 1.03, 1.10])
    return np.maximum(NECK(np.stack([x / k, z - (y - .905) * .50 + 0 * x], -1)), y - .985)


def cut_x(p):
    """Where a wing ends: the plane leans in towards the front and the ground."""
    return .2215 - .245 * np.clip(-.255 - p[..., 2], -.02, .2) - .14 * np.clip(1.055 - p[..., 1], -.01, .2)


joint_n = nrm(A([0, JOINT[1, 0] * -1 + JOINT[0, 0], JOINT[1, 1] - JOINT[0, 1]]))
joint_n = joint_n if joint_n[1] > 0 else -joint_n
SLOPE = A([[0, 1.1130, -.2870], [0, 1.0100, -.1790]])            # the slant that carries the dash
slant = nrm(np.cross([1, 0, 0], SLOPE[1] - SLOPE[0]))
slant = slant if slant[1] > 0 else -slant
BACK = A([[0, .965, -.1775], [0, .8565, -.2335]])                # and the back below it, down to the joint
back_n = nrm(np.cross([1, 0, 0], BACK[1] - BACK[0]))
back_n = back_n if back_n[2] > 0 else -back_n
HOLLOW = gauge(affinity.scale(sg.Polygon(WING_OUT), .86, .84).exterior.coords[:-1], .003)


def flesh(p):
    a, b, c = pod(p), wing(p), neck(p)
    k = .0075
    m = np.minimum(np.minimum(a, b), c)
    return m - k * np.log(np.exp(-(a - m) / k) + np.exp(-(b - m) / k) + np.exp(-(c - m) / (k * 3.0)))


def hollow(p):
    return np.maximum(HOLLOW(np.stack([p[..., 2], p[..., 1]], -1)), .150 - np.abs(p[..., 0]))


def cowl(p):
    d = flesh(p)
    ax = np.abs(p[..., 0])
    d = soft_max(d, (p - SLOPE[0]) @ slant - .10 * np.maximum(ax - .095, 0), .003)
    d = soft_max(d, (p - BACK[0]) @ back_n - .0015, .005)
    d = soft_max(d, p[..., 2] + .1785 + .10 * np.maximum(ax - .10, 0), .004)
    d = soft_max(d, -(p - AT) @ joint_n + .0015, .0012)
    d = soft_max(d, ax - cut_x(p), .0012)
    d = soft_max(d, -(p[..., 2] + .4035 + .045 * ((p[..., 1] - 1.022) / .08) ** 2 * .10), .0010)
    return soft_max(d, -hollow(p), .0016)


mesh = skinned(cowl, [0, .845, -.412], [.232, 1.132, -.168], CELL)
v, n, f_ = mesh
mid = v[f_].mean(1)
inside = (np.abs(mid[:, 0]) < cut_x(mid) - .009) & (hollow(mid) > -.0012) & (np.abs(mid[:, 0]) > .148) & (HOLLOW(mid[:, [2, 1]]) < .0012)
H.put("bar", "paint", (v, n, f_[~inside]))
H.put("bar", "black", (v, n, f_[inside]))

# ---------------------------------------------------------------- headlamp
smooth_ring = lambda half, n=96: gaussian_filter1d(even(np.vstack([ring_of(half), ring_of(half)[:1]]), n + 1, False)[:-1], 1.0, axis=0, mode="wrap")
OUT_, IN_ = smooth_ring(HEX), smooth_ring(INNER_HEX)
size = lambda k: (OUT_ - MID) * k + MID
bow = lambda P, z, b=.0085: np.c_[P, z - b * (1 - ((P[:, 1] - 1.022) / .080) ** 2)]       # seen from the side its rim is bowed forwards in the middle
rows = [bow(size(.985), -.3995), bow(size(1.0), -.4035), bow(size(1.001), -.4060), bow(size(.985), -.4170), bow(size(.955), -.4270), bow(size(.935), -.4300), bow(lerp(size(.90), IN_, .35), -.4312), bow(lerp(size(.88), IN_, .75), -.4300), bow(IN_, -.4270), bow((IN_ - MID) * .985 + MID, -.4200)]
G = np.stack(rows)
m = face(grid(G, closed=True), (0, 1.02, -3))
g_ = np.cross(np.gradient(G, axis=0), np.roll(G, -1, 1) - np.roll(G, 1, 1))
out_of = G - A([0, *(lambda c: (c[1], -.39))(MID)])
s = np.sign((g_ * out_of).sum(-1).mean())
H.put("bar", "satin", (m[0], nrm(g_.reshape(-1, 3)) * s, m[2]))
lens_edge = (IN_ - MID) * .992 + MID
dome = lambda k, b: np.c_[(lens_edge - MID) * k + MID, np.interp((lens_edge[:, 1] - 1.022) * k, [-.06, 0, .06], [-.4245, -.4315, -.4245]) - b * (1 - k**2)]
G = np.stack([dome(k, .0105) for k in (1, .97, .9, .78, .62, .42, .2, .001)])
H.put("bar", "lens", face(grid(G, closed=True), (0, 1.02, -3)))
# Behind the glass: a dark case with bright reflectors above and below, and the bar of the day light across the middle.
case = sg.Polygon((IN_ - MID) * .985 + MID).buffer(0)
at_z = lambda z: (lambda q, h: np.c_[q[:, 0], q[:, 1], z - np.reshape(h, -1)])
H.put("bar", "gloss", plate(case, at_z(-.4055), .004, .0005, 1, .012))
H.put("bar", "satin", plate(case.difference(case.buffer(-.0045)), at_z(-.4205), .016, .001, 1))
beam = sg.box(-.0705, 1.0125, .0705, 1.0275).buffer(-.002).buffer(.002).intersection(case.buffer(-.002))
H.put("bar", "drl", plate(beam, at_z(-.4235), .006, .0015, 2, .012))
for lo, hi, bend in ((1.0315, 1.077, 1), (.9705, 1.0085, -1)):
    zone = case.buffer(-.006).intersection(sg.box(-.2, lo, .2, hi))
    # Fluted bowls: narrow upright ribs, deeper in the middle of each of the two bowls.
    x0, y0, x1, y1 = zone.bounds
    q, t = fill(zone, .0042)
    c = np.abs(np.abs(q[:, 0]) - .024) / .024
    z = -.4080 - .0085 * np.clip(c, 0, 1.3) ** 2 - .0016 * np.abs(np.sin(q[:, 0] / .0060 * np.pi)) - .004 * ((q[:, 1] - (lo + hi) / 2) / (hi - lo) * 2) ** 2
    P = np.c_[q, z]
    N_ = smoothn(P, t)
    H.put("bar", "chrome", (P, N_ * np.sign(-N_[:, 2:]), t))
    for s_ in (-1, 1):
        lamp_ = affinity.translate(sg.box(-.0085, -.0048, .0085, .0048).buffer(.002), s_ * .024, (lo + hi) / 2 + bend * .006)
        H.put("bar", "beam", plate(lamp_, at_z(-.4190), .009, .001, 1))

# ---------------------------------------------------------------- dash, in the slant
ox, oy = A([1.0, 0, 0]), nrm(SLOPE[0] - SLOPE[1])
C = SLOPE[1] + oy * ((1.062 - SLOPE[1, 1]) / oy[1])
on_dash = lambda up: (lambda q, h: C + q[:, :1] * ox + q[:, 1:2] * oy + (np.reshape(h, (-1, 1)) + up - .12 * q[:, :1] ** 2) * slant)
rise = lambda *p: PIX(*p) * [1, 1] - [0, 1.062]
half = rise((0, 1.1010), (.030, 1.1000), (.055, 1.0965), (.074, 1.0885), (.0900, 1.0765), (.0945, 1.0695), (.0920, 1.0620), (.0800, 1.0470), (.0640, 1.0320), (.0500, 1.0240), (.0400, 1.0215), (0, 1.0200)) / [1, oy[1]]
glass = sg.Polygon(ring_of(half)).buffer(-.003).buffer(.003)
H.put("bar", "black", plate(glass.buffer(.0035), on_dash(.0042), .012, .0020, 3, .01))
H.put("bar", "gloss", plate(glass, on_dash(.0048), .003, .0008, 1, .01))
H.put("bar", "screen", plate(sg.box(-.050, -.0235, .050, .0265).buffer(.002), on_dash(.0062), .0018, .0004, 1, .012))
from vehicles.twowheel import word
for p in word("VINFAST", .0050, .55, .17): H.put("bar", "alloy", plate(affinity.translate(p, 0, -.0335), on_dash(.0056), .0008, .0001, 1))

# ---------------------------------------------------------------- bar ends, right side; the left is their mirror image
END, IN = A([.3390, .9850, -.2180]), A([.196, 1.0125, -.2500])
g = lambda *r: lathe(IN, END, r, 24)
L = np.linalg.norm(END - IN)
H.put("bar", "black", g((-.020, .012), (.004, .012), (.006, .0290), (.012, .0295), (.017, .0270), (.024, .0200), (.030, .0178), (.032, .0160)), mirror=True)
H.put("bar", "rubber", g((.030, .0172), (.0315, .0182), (.052, .0182), (.0535, .0170), (L - .030, .0168), (L - .028, .0190), (L - .0225, .0192), (L - .0205, .0172)), mirror=True)
way = nrm(END - IN)
e1 = nrm(np.cross(way, [0, 1, 0]))
e2 = np.cross(way, e1)
for k in range(10):
    a = 2 * np.pi * k / 10
    d_ = e1 * np.cos(a) + e2 * np.sin(a)
    H.put("bar", "rubber", tube([IN + way * .060 + d_ * .0166, IN + way * (L - .036) + d_ * .0166], .0014, 5), mirror=True)
H.put("bar", "black", g((L - .022, .0168), (L - .018, .0186), (L - .004, .0186), (L, .0165), (L + .0005, .0075), (L - .004, .0070), (L - .004, .0001)), mirror=True)
H.put("bar", "metal", g((L - .006, .0060), (L - .0015, .0060), (L - .0010, .0035), (L - .003, .0001)), mirror=True)
# Lever: root, a flat bow, and its ball.
BALL = A([.3335, .9720, -.3160])
bow_ = line([.176, 1.004, -.300], [.205, 1.0010, -.312], [.250, .9960, -.319], [.295, .9850, -.320], BALL, n=18)
r = np.interp(np.linspace(0, 1, 18), [0, .2, .8, 1], [.0085, .0070, .0055, .0045])
H.put("bar", "alloy", bar(bow_, oval(1, 1, 10)[None] * np.stack([r * .62, r], 1)[:, None, :], up=(0, 1, 0)), lathe(BALL - [.009, -.002, 0], BALL + [.009, -.002, 0], [(0, .0002), (.0012, .0045), (.0045, .0080), (.009, .0090), (.0135, .0080), (.0168, .0045), (.018, .0002)], 14), mirror=True)
H.put("bar", "metal", skinned(melt([limb([[.160, 1.000, -.268], [.190, 1.000, -.272]], [(.017, .016), (.015, .014)], 3.4), limb([[.165, 1.001, -.300], [.196, 1.001, -.304]], [(.012, .011), (.010, .009)], 3)], .005), [.145, .97, -.33], [.205, 1.035, -.24], .0045, half=False), mirror=True)
# Switches on the back, three on each side, seen from the rider's place.


def on_back(poly, thick, up, finish, r=.0012):
    """Laid on the cowl's back by sight lines along the bike."""
    c = np.array(poly.centroid.coords[0])
    zs = np.linspace(-.16, -.33, 700)

    def z_on(q):
        P = np.stack([np.repeat(np.abs(q[:, :1]), 700, 1), np.repeat(q[:, 1:2], 700, 1), np.repeat(zs[None], len(q), 0)], -1)
        d = np.maximum(flesh(P), np.maximum((P - SLOPE[0]) @ slant - .10 * np.maximum(P[..., 0] - .095, 0), P[..., 2] + .1785 + .10 * np.maximum(P[..., 0] - .10, 0)))
        return zs[np.argmax(d < 0, 1)]

    e = .006
    z0, zx, zy = z_on(A([c]))[0], z_on(A([c + [e, 0], c - [e, 0]])), z_on(A([c + [0, e], c - [0, e]]))
    gx, gy = (zx[0] - zx[1]) / (2 * e), (zy[0] - zy[1]) / (2 * e)
    n_ = nrm(A([-gx, -gy, 1.0]))
    return plate(poly, lambda q, h: np.c_[q, z0 + (q - c) @ [gx, gy]] + (np.reshape(h, (-1, 1)) + up) * n_, thick, r, 2, .02)


for poly in (PIX((.1690, 1.0390), (.1785, 1.0605), (.1965, 1.0580), (.1900, 1.0365)), PIX((.1520, 1.0060), (.1595, 1.0265), (.1900, 1.0265), (.1900, 1.0060)), PIX((.1535, .9790), (.1510, .9925), (.1900, .9925), (.1880, .9790))):
    q = sg.Polygon(poly).buffer(.001)
    H.put("bar", "black", on_back(q, .012, .0022, "black"), mirror=True)
    H.put("bar", "gloss", on_back(affinity.scale(q, .62, .60), .006, .0058, "gloss", .0015), mirror=True)
H.put("bar", "gloss", on_back(sg.Point(0, .906).buffer(.0085, 10), .004, .0008, "gloss", .0005))
H.put("bar", "metal", on_back(sg.Point(0, .906).buffer(.0050, 8), .004, .0014, "metal", .0008))
H.put("bar", "gloss", on_back(sg.box(.1185, .967, .1295, .982).buffer(.0025), .004, .0010, "gloss", .0005), mirror=True)
# The round blind plugs in front, and the screw with its plate at each side of the neck.
from scipy.optimize import brentq


def meet_from(at, d):
    """Where a straight way from outside enters the cowl, and which way the cowl faces there."""
    at, d = A(at, float), nrm(A(d, float))
    t = np.linspace(0, .3, 1200)
    k = int(np.argmax(cowl(at + t[:, None] * d) < 0))
    p = at + t[k] * d
    n_ = nrm(A([cowl(p[None] + q)[0] - cowl(p[None] - q)[0] for q in np.eye(3) * 6e-4]))
    return p, n_


p, n_ = meet_from([.1365, 1.0375, -.60], [0, 0, 1])
H.put("bar", "gloss", bolt(p, n_, .0062, .0012, 16), mirror=True)
p, n_ = meet_from([.30, .9195, -.3140], [-1, 0, 0])
e_z = nrm(A([0, 0, -1.0]) - n_ * (A([0, 0, -1.0]) @ n_))
e_y = np.cross(n_, e_z) * np.sign(np.cross(n_, e_z)[1])
tag = sg.Polygon([(.0265, .0105), (.004, .0095), (-.006, .0075), (-.0105, 0), (-.006, -.0080), (.004, -.0100), (.0145, -.0105)]).buffer(.0008)
H.put("bar", "paint", plate(tag, lambda q, h: p + q[:, :1] * e_z + q[:, 1:2] * e_y + (np.reshape(h, (-1, 1)) + .0018) * n_, .006, .0010, 2), mirror=True)
H.put("bar", "metal", bolt(p + n_ * .0015, n_, .0058, .0022, 12), mirror=True)


def onto(field, P, rounds=14):
    """Places near a surface of `field`, moved onto it."""
    P = np.array(P, float)
    for _ in range(rounds):
        g_ = np.stack([field(P + d) - field(P - d) for d in np.eye(3) * 5e-4], 1) / 1e-3
        P -= field(P)[:, None] / np.maximum((g_**2).sum(1, keepdims=True), 1e-3) * g_
    return P, nrm(g_)


# The seam between the cowl's front and back half: from the wing's underside down to the joint.
sm = line([.10, .960, -.2830], [.075, .935, -.2920], [.066, .910, -.3010], [.0625, .888, -.3110], n=30)
q, w_ = onto(flesh, sm)
H.put("bar", "groove", face(grid(np.stack([q + np.cross(w_, nrm(np.gradient(q, axis=0))) * s + w_ * .0005 for s in (-.0007, .0007)], 1)), (1, .9, -.2)), mirror=True)

# ---------------------------------------------------------------- mirrors: three outlines one behind the other in the drawings
M0 = PIX((.295, 1.2205), (.340, 1.2190), (.390, 1.2110), (.4025, 1.2040), (.4085, 1.1920), (.4075, 1.1830), (.4020, 1.1680), (.3930, 1.1555), (.3820, 1.1480), (.3550, 1.1390), (.3100, 1.1345), (.2750, 1.1355), (.2620, 1.1420), (.2545, 1.1550), (.2560, 1.1650), (.2620, 1.1850), (.2700, 1.2030), (.2800, 1.2145))
M1 = PIX((.300, 1.1960), (.345, 1.1930), (.3660, 1.1905), (.3760, 1.1850), (.3790, 1.1740), (.3760, 1.1590), (.3680, 1.1470), (.3520, 1.1400), (.3250, 1.1365), (.2980, 1.1345), (.2750, 1.1355), (.2650, 1.1450), (.2660, 1.1560), (.2700, 1.1700), (.2760, 1.1830), (.2860, 1.1925))
M2 = PIX((.2900, 1.1840), (.3250, 1.1800), (.3430, 1.1775), (.3530, 1.1720), (.3550, 1.1640), (.3500, 1.1520), (.3400, 1.1455), (.3150, 1.1420), (.2900, 1.1410), (.2720, 1.1430), (.2660, 1.1520), (.2690, 1.1650), (.2750, 1.1770), (.2820, 1.1825))


def loop_(P, n=72):
    """Rounded, beginning at the same corner, so that outlines match."""
    q = panels.even(A(panels.rnd(sg.Polygon(P), .006).exterior.coords)[:-1], .002)
    q = q if panels.area(q) > 0 else q[::-1]
    c = q.mean(0)
    q = np.roll(q, -int(np.argmin(np.abs(np.arctan2(*(q - c).T[::-1])))), 0)
    a = np.unwrap(np.arctan2(*(q - c).T[::-1]))
    t = np.linspace(a[0], a[0] + 2 * np.pi, n, endpoint=False)
    k = np.r_[a, a[0] + 2 * np.pi]
    return np.stack([np.interp(t, k, np.r_[q[:, i], q[0, i]]) for i in (0, 1)], 1)


m0, m1, m2 = loop_(M0), loop_(M1), loop_(M2)
tilt = lambda y: (y - 1.176) * .095          # the glass leans forward a little at the top: 7 mm over its height
put_z = lambda P, z: np.c_[P, z + tilt(P[:, 1]) * 1.0]
c0 = m0.mean(0)
sc = lambda P, k: (P - P.mean(0)) * k + P.mean(0)
G = np.stack([put_z(sc(m0, .975), -.2640), put_z(sc(m0, .995), -.2632), put_z(m0, -.2660), put_z(m0, -.2700), put_z(lerp(m0, m1, .22), -.2790), put_z(lerp(m0, m1, .60), -.2890), put_z(lerp(m0, m1, .95), -.2960), put_z(lerp(m1, m2, .35), -.3010), put_z(lerp(m1, m2, .9), -.3085), put_z(sc(m2, .93), -.3115), put_z(sc(m2, .5), -.3125), put_z(sc(m2, .01), -.3125)])
g_ = np.cross(np.gradient(G, axis=0), np.roll(G, -1, 1) - np.roll(G, 1, 1))
s = np.sign((g_ * (G - A([*c0, -.285]))).sum(-1).mean())
m = grid(G, closed=True)
H.put("bar", "black", (m[0], nrm(g_.reshape(-1, 3)) * s, m[2]), mirror=True)
v2, t2 = fill(sg.Polygon(sc(m0, .977)), .02)
P = put_z(v2, -.2637)
H.put("bar", "mirror", (P, np.tile(nrm(A([0, -.095, 1.0])), (len(P), 1)), t2), mirror=True)
foot, head_ = A([.1885, 1.0600, -.2965]), A([.1905, 1.0860, -.2945])
H.put("bar", "black", lathe(foot, head_, [(-.006, .0168), (.004, .0165), (.024, .0098), (.0262, .0080), (.0265, .0045)], 18), mirror=True)
H.put("bar", "black", tube(line(head_ - [0, .006, 0], [.1925, 1.1000, -.2945], [.1955, 1.1150, -.2945], [.2010, 1.1245, -.2940], [.2100, 1.1300, -.2935], [.2300, 1.1372, -.2920], [.2580, 1.1470, -.2900], [.2700, 1.1510, -.2890], n=26), .0050, 10), mirror=True)

# ---------------------------------------------------------------- mudguard, which rides with the wheel
crown = side(ink("d_right", (4155, 2166), (4300, 2172), (4450, 2205), (4600, 2265), (4765, 2400)))[::-1]
crown = np.vstack([crown[crown[:, 2] < -.605], [0, .5960, -.570], [0, .5900, -.530], [0, .5800, -.497]])
at = [0, .22, .42, .60, .76, .90, 1]
from vehicles.twowheel import walk
R0 = walk(line(crown), [(0, 0), (.22, [0, .553, -.785]), (.42, [0, .583, -.71]), (.60, [0, .595, -.64]), (.76, [0, .596, -.575]), (.90, [0, .590, -.530]), (1, 1)])


def rail(*rows, n=241):
    r = A(rows, float)
    return PchipInterpolator(r[:, 0], r[:, 1:])(np.linspace(0, 1, n))


R1 = rail((0, .0240, .5095, -.8315), (.22, .0360, .5475, -.783), (.42, .0440, .5760, -.71), (.60, .0520, .5865, -.64), (.76, .0640, .5870, -.575), (.90, .0760, .5800, -.530), (1, .0790, .5690, -.495))
R2 = rail((0, .0390, .5080, -.8290), (.22, .0590, .5320, -.780), (.42, .0700, .5540, -.71), (.60, .0800, .5620, -.64), (.76, .0940, .5570, -.578), (.90, .1010, .5480, -.532), (1, .1020, .5360, -.490))
R3 = rail((0, .0425, .5065, -.8280), (.22, .0660, .5190, -.779), (.42, .0765, .5280, -.71), (.60, .0860, .5260, -.64), (.76, .1025, .5020, -.583), (.90, .1090, .4830, -.545), (1, .1090, .4760, -.503))
R4 = rail((0, .0430, .5050, -.8275), (.22, .0665, .5065, -.778), (.42, .0775, .5040, -.71), (.60, .0880, .4960, -.645), (.70, .0980, .4820, -.605), (.78, .1080, .4570, -.577), (.84, .1130, .4415, -.5640), (.92, .1130, .4300, -.5400), (1, .1130, .4180, -.5160))
GUARD = Skin(loft([R0, R1, R2, R3, R4], [0, .28, .58, .78, 1], knots=(np.r_[0, .08, .18, .30, .42, .54, .64, .72, .78, .84, .92, 1], np.r_[0, .14, .26, .38, .48, .56, .64, .76, .88, 1]), middle=True, fine=(260, 130), spline="round"), CAMS)
whole = sg.box(0, 0, GUARD.F.pu[-1], GUARD.F.pv[-1])
# A fold runs from the leg's cover forward to the tip.
fold = GUARD.on(line(R2[8:-8]), n=90)
from vehicles.crease import Creased
GS = Creased(GUARD.S, [dict(line=fold, high=np.interp(np.linspace(0, 1, 90), [0, .15, .8, 1], [0, .0035, .0045, .003]), wide=(.028, .028), sharp=.003),
                         # The leg's cover stands out of the mudguard, with a step along its front edge.
                         dict(line=GUARD.on(line([.079, .5700, -.590], [.0935, .5450, -.603], [.0975, .5100, -.612], [.0935, .4890, -.628]), n=70), high=np.interp(np.linspace(0, 1, 70), [0, .3, 1], [-.0010, -.0045, -.0055]), wide=(.032, .016), sharp=.004)])
GUARD = Skin(GS, CAMS)
m = GUARD.cut(whole, gap=0.0, radius=.0015, depth=.005, middle=True, cell=.006, step=.005)
H.put("fork", "paint", m, mirror=True)
v, n, f_ = GUARD.cut(whole, gap=0.007, radius=.0005, depth=.0005, middle=True, cell=.02, step=.012, inset=.0095)
H.put("fork", "black", (v, -n, f_[:, ::-1]), mirror=True)
# Behind the wheel its tongue follows the tyre down between the sides of the shield.
a = np.radians(np.linspace(28, 100, 26))          # from straight back, upwards
rad = np.interp(np.degrees(a), [28, 60, 100], [.292, .285, .292])
arc_ = np.c_[0 * a, AXLE[1] + rad * np.sin(a - np.radians(18)), AXLE[2] + rad * np.cos(a - np.radians(18))]
half = np.interp(np.degrees(a), [28, 34, 60, 100], [.030, .046, .058, .070])
back_of = nrm(arc_ - AXLE)
xs = np.linspace(-1, 1, 15)
sheet_ = np.stack([arc_ * [0, 1, 1] + np.c_[half * s, 0 * a, 0 * a] - back_of * (.016 * abs(s) ** 3) for s in xs], 1)
H.put("fork", "paint", face(grid(sheet_), (0, .9, 3)))
v, n, f_ = face(grid(sheet_ - back_of[:, None] * .003), (0, .9, 3))
H.put("fork", "black", (v, -n, f_[:, ::-1]))

# ---------------------------------------------------------------- fork: the legs lie some 30 mm behind the axle
leg = lambda y, x=.0775: A([x, y, -.5575 - (.400 - y) * np.tan(np.radians(27))])
way = nrm(leg(.5) - leg(.2))
P = np.stack([leg(y) for y in (.2095, .2180, .2500, .3000, .3600, .4300, .4700)])
sec = np.stack([oval(a_, b_, 18, p_) for a_, b_, p_ in ((.0125, .0170, 2.6), (.0150, .0195, 2.6), (.0165, .0205, 2.8), (.0165, .0205, 2.6), (.0165, .0205, 2.4), (.0170, .0205, 2.2), (.0170, .0205, 2.2))])
H.put("fork", "alloy", bar(P, sec, up=(0, 0, 1)), mirror=True)
lug = limb([[.0775, .2585, -.6605], [.0775, .2585 + .004, -.632]], [(.0150, .0165), (.0150, .022)], 3, up=(0, 1, 0))
H.put("fork", "alloy", skinned(melt([lug, limb([leg(.232), leg(.285)], [(.0150, .0195), (.0155, .0195)], 2.8, up=(0, 0, 1))], .006), [.055, .215, -.69], [.10, .31, -.58], .0042, half=False), mirror=True)
H.put("fork", "metal", bolt([.0915, .2585, -.6605], [1, 0, 0], .0110, .010), lathe([.088, .2585, -.6605], [.094, .2585, -.6605], [(0, .0150), (.004, .0150), (.0045, .010)], 20), mirror=True)
H.put("fork", "metal", tube([[-.085, *AXLE[1:]], [.085, *AXLE[1:]]], .0080, 10))
H.put("fork", "chrome", tube([leg(.44), leg(.615)], .0130, 14), mirror=True)
on_axis = lambda y: AT + UP * ((y - AT[1]) / UP[1])
H.put("bar", "black", tube([on_axis(.60), on_axis(.885)], .019, 14), bar(np.stack([leg(.585) * [k, 1, 1] for k in (-1.25, -.6, 0, .6, 1.25)]), oval(.030, .013, 12, 3.5), up=(0, 1, 0)))

# ---------------------------------------------------------------- brake, on the left leg
wheel_at = lambda m, x=0.0, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + AXLE + [x, 0, 0], m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
cal = melt([limb([[-.0800, .2830, -.5480], [-.0800, .2680, -.5520]], [(.0165, .0205), (.0165, .0215)], 2.6, up=(0, 0, 1)), limb([[-.0800, .2480, -.5530], [-.0800, .2280, -.5530]], [(.0165, .0215), (.0165, .0205)], 2.6, up=(0, 0, 1)), limb([[-.0700, .286, -.532], [-.0700, .224, -.534]], [(.0235, .012), (.0235, .012)], 3.4, up=(0, 0, 1))], .0035)
H.put("fork", "metal", skinned(cal, [-.108, .200, -.59], [-.04, .315, -.505], .0040, half=False))
for y, z in ((.2700, -.5505), (.2380, -.5530)):
    H.put("fork", "black", lathe([-.0955, y, z], [-.1000, y, z], [(0, .0125), (.0012, .0125), (.0016, .0110), (.0010, .0001)], 18))
bracket = sg.Polygon([(-.572, .330), (-.553, .322), (-.538, .305), (-.548, .290), (-.575, .235), (-.606, .226), (-.612, .238), (-.590, .285)]).buffer(.002)
H.put("fork", "alloy", plate(bracket, lambda q, h: np.c_[-.0690 - np.reshape(h, -1), q[:, 1], q[:, 0]], .007, .0010, 1))
for y, z, r_ in ((.3240, -.5690, .0078), (.3050, -.5545, .0070), (.2340, -.5990, .0078)): H.put("fork", "metal", bolt([-.0755, y, z], [-1, 0, 0], r_, .005))
hose = line([-.078, .286, -.522], [-.078, .312, -.507], [-.077, .345, -.504], [-.078, .372, -.512], [-.080, .395, -.505], [-.078, .43, -.488], [-.070, .48, -.462], [-.045, .60, -.40], n=30)
H.put("fork", "black", tube(hose, .0052, 8), tube(line([-.078, .386, -.506], [-.078, .410, -.498]), .0090, 10))
H.put("fork", "alloy", plate(sg.Polygon([(-.545, .398), (-.545, .388), (-.503, .378), (-.500, .394)]), lambda q, h: np.c_[-.074 - np.reshape(h, -1), q[:, 1], q[:, 0]], .008, .001, 1))


# ---------------------------------------------------------------- front wheel, all of it from the drawing of the right side
def ring_(prof, k=80, inward=True): return wheels.orient(wheels.lathe(prof, k), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]] * (-1 if inward else 1))


def rim_profile(flange, inner, w):
    """From the flange, whose radius shows beside the tyre, over the step to the well, and the same on the other side."""
    d = flange - inner
    half = [(flange - .001, w + .0005), (flange - .0015, w + .0030), (flange - .0045, w + .0034), (flange - .0065, w + .0010), (flange - .0110, w - .0010), (flange - .0125, w - .0040), (flange - .0165, w - .0050), (inner + .0025, w - .0095), (inner, w - .0150), (inner - .0005, 0)]
    return half + [(r, -x) for r, x in half[-2::-1]]


def arm(q, k):
    """A shape drawn in (radius, across) turned to the k-th of five: (up, back) in the wheel's plane."""
    return affinity.rotate(q, 72 * k, origin=(0, 0))


FLANGE, WELL = .1915, .1650
spoke = panels.curve(PIX((.034, -.0290), (.047, -.0275), (.062, -.0285), (.090, -.0170), (.125, -.0025), (.152, .0050), (.166, .0035), (.168, .0240), (.166, .0445), (.155, .0420), (.120, .0330), (.090, .0245), (.062, .0150), (.047, .0165), (.034, .0230)), 38, .003, True)
slot = panels.curve(PIX((.0620, -.0165), (.0660, -.0185), (.0950, -.0075), (.1330, .0095), (.1430, .0165), (.1405, .0215), (.1330, .0215), (.1000, .0095), (.0660, -.0035), (.0625, -.0070)), 38, .003, True)
# In the drawing the first spoke stands 9 degrees off upright, leaning back.
S5 = shapely.unary_union([arm(sg.Polygon(spoke), k) for k in range(5)] + [sg.Point(0, 0).buffer(.0400, 40), sg.Point(0, 0).buffer(.1685, 96).difference(sg.Point(0, 0).buffer(.1635, 96))])
S5 = S5.buffer(-.0015).buffer(.0040).buffer(-.0025).difference(shapely.unary_union([arm(sg.Polygon(slot), k) for k in range(5)]).buffer(-.0010).buffer(.0010)).difference(sg.Point(0, 0).buffer(.0190, 28))
inside_ = wheels.inside_by(S5)
rise_ = lambda q: np.interp(np.hypot(*q.T), [.02, .038, .055, .10, .150, .168], [.0310, .0300, .0215, .0190, .0175, .0170]) - .0045 * np.exp(-np.maximum(inside_(q), 0) / .0030)
for flip in (False, True):
    H.put("wheel-f", "rim", wheel_at(wheels.relief(S5, rise_, cell=.009, step=.006, wall=.016, draft=.05), 0, flip))
H.put("wheel-f", "rim", wheel_at(ring_(rim_profile(FLANGE, WELL, .0260), 96)), wheel_at(ring_([(.0400, .030), (.0405, -.030)], 40, False)))
H.put("wheel-f", "metal", wheel_at(ring_([(.0260, .033), (.0190, .036), (.0120, .060), (.0110, .060)], 28, False)), wheel_at(ring_([(.0260, .033), (.0190, .036), (.0120, .052), (.0110, .052)], 28, False), 0, True))
H.put("wheel-f", "rubber", wheel_at(tyre(90, 90, 14, .052, OD=2 * RF, around=112)))
# A curved cut on each side in every 13 degrees, as the drawing has them at the shoulder and a photograph from the front on the crown.
CUTS = [[(.07, .00), (.20, .50), (.44, 1.10), (.86, 1.60)], [(-.07, .50), (-.20, 1.0), (-.44, 1.60), (-.86, 2.10)], [(.60, .55), (.95, .85)], [(-.60, 1.05), (-.95, 1.35)], [(.02, -.05), (-.02, .45), (.02, .95)]]
H.put("wheel-f", "groove", wheel_at(grooves(90, 90, 14, CUTS, 28, OD=2 * RF, wide=.0042, turn=-1)))
# Disc, 220 mm, with its row of holes and its eleven windows.
dx = -.0560
windows = []
for k in range(11):
    w = panels.curve(PIX((.0590, -.0095), (.0720, -.0085), (.0820, -.0010), (.0820, .0075), (.0730, .0085), (.0600, .0010)), 40, .003, True)
    windows.append(affinity.rotate(sg.Polygon(w), 360 / 11 * k + 12, origin=(0, 0)))
disc_ = sg.Point(0, 0).buffer(.1100, 72).difference(sg.Point(0, 0).buffer(.0290, 40)).difference(shapely.unary_union(windows)).simplify(.0002)
H.put("wheel-f", "disc", plate(disc_, lambda q, h: AXLE + np.c_[dx - np.reshape(h, -1), q[:, 0], q[:, 1]], .0036, .0005, 1), plate(disc_, lambda q, h: AXLE + np.c_[dx + .0036 + np.reshape(h, -1), q[:, 0], q[:, 1]], .0001, 0, 1))
dots = []
for k in range(33):
    r_ = (.1015, .0935, .0975)[k % 3]
    a_ = 2 * np.pi * k / 33
    c = A([np.cos(a_), np.sin(a_)]) * r_
    for s, x in ((-1, dx - .0003), (1, dx + .0040)): dots.append(face(plate(sg.Point(*c).buffer(.0040, 3), lambda q, h: AXLE + np.c_[np.full(len(q), x), q[:, 0], q[:, 1]], .00001, 0, 1), (s * 9, *AXLE[1:])))
H.put("wheel-f", "groove", *dots)
for k in range(3):
    a_ = 2 * np.pi * k / 3 + .5
    H.put("wheel-f", "metal", bolt(AXLE + [dx - .0005, np.cos(a_) * .040, np.sin(a_) * .040], [-1, 0, 0], .0072, .005))
H.put("wheel-f", "rim", wheel_at(ring_([(.050, -.0525), (.050, -.034), (.035, -.032)], 40, False)))
VALVE = AXLE + [0, *(A([np.cos(np.radians(232)), np.sin(np.radians(232)) * -1]) * .160)]
H.put("wheel-f", "black", tube([VALVE, VALVE + (AXLE - VALVE) * .16 + [.012, 0, 0]], [.0042, .0032], 8))

if __name__ == "__main__":
    import pickle
    pickle.dump(dict(H), open(WORK / "head.pkl", "wb"))
    rake = float(np.degrees(np.arctan2(UP[2], UP[1])))
    trail = float(AXLE[2] - (AT[2] - AT[1] * UP[2] / UP[1]))
    json.dump(dict(at=AT.tolist(), up=UP.tolist(), rake=90 - rake, trail=trail, grip=END.tolist(), bar=IN.tolist(), axle=AXLE.tolist()), open(WORK / "axis.json", "w"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    print("axis through", AT.round(4), "rake", round(rake, 1), "trail", round(trail, 4), "cowl", len(mesh[2]))
    for v in asked("d_right", "d_front", "d_rider", "blue_front", "display"): sketch(H, v, WORK / f"h_{v}.jpg", wide=800, crop=dict(CROP, d_right=(3000, 480, 5056, 3860), display=(160, 90, 980, 1260), d_rider=(0, 620, 3856, 2500), d_front=(200, 780, 3632, 2300)).get(v))
