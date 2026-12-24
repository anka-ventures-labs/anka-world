"""What turns with the bar: cowl with its headlamp, dash, grips, levers, mirrors, and below it mudguard, fork, disc brake and the cast front wheel.

Places are pixels of the turntable: heights and lengths from the picture from the right (t6), widths from the one from the front (t0)."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely import affinity

from vehicles import panels, wheels
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval
from vehicles.crease import Creased
from vehicles.twowheel import Skin, bar, bolt, brake_disc, grooves, lathe, limb, loft, melt, plate, reflector, skinned, tube, turned, tyre

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
CELL = float(os.environ.get("CELL", 0.0034))
zy = lambda *px, x=0.0: side(PIX(*px), x)[:, [2, 1]]
xy = lambda z, *px: front(PIX(*px), z)[:, :2]

# ---------------------------------------------------------------- the axis everything here turns about: as steep as the fork legs
RF = .2752
AXLE = A([0, RF, -.6385])
leg_ = side(PIX((1748, 890), (1868, 1140)), .087)
RAKE = float(np.arctan2(leg_[0, 2] - leg_[1, 2], leg_[0, 1] - leg_[1, 1]))
UP = A([0, np.cos(RAKE), np.sin(RAKE)])
JOINT = zy((1460, 499), (1517, 476), (1577, 438))          # z, y along the gap between cowl and body
ON_JOINT = A([0, *JOINT[1][::-1]])
AT = A([0, *lerp(JOINT[0], JOINT[2], .82)[::-1]])          # the stem in its front part; estimated, as is the trail that follows

# ---------------------------------------------------------------- cowl: where three outlines meet, from the side, from the front and from above
soft_max = lambda a, b, k: -(np.minimum(-a, -b) - k * np.log1p(np.exp(-np.abs(a - b) / k)))


def gauge(poly, r=.004, cell=.0011, room=.05):
    """Distance to a prism with this outline (any two coordinates), below 0 inside, its corners rounded by about r. From a table, so that hollow outlines work and cost no more."""
    one = sg.Polygon(np.asarray(poly, float)).buffer(0)
    x0, y0, x1, y1 = one.bounds
    ax, ay = np.arange(x0 - room, x1 + room, cell), np.arange(y0 - room, y1 + room, cell)
    g = np.stack(np.meshgrid(ax, ay, indexing="ij"), -1)
    d = gaussian_filter(-np.asarray(wheels.inside_by(one)(g.reshape(-1, 2))).reshape(g.shape[:2]), r * .55 / cell)
    return lambda q: map_coordinates(d, [(q[..., 0].ravel() - ax[0]) / cell, (q[..., 1].ravel() - ay[0]) / cell], order=1, mode="nearest").reshape(q.shape[:-1])


ring_of = lambda q: np.vstack([q, (q * [-1, 1])[-2:0:-1]])
SIDE = gauge(zy((1405, 352), (1425, 330), (1470, 288), (1500, 264), (1524, 246), (1536, 230), (1600, 258), (1642, 296), (1668, 330), (1680, 365), (1682, 398), (1655, 399), (1600, 402), (1540, 404), (1424, 402)), .003)
TOPS = xy(-.27, (1180, 211), (1235, 217), (1285, 244), (1308, 258), (1345, 259), (1404, 277), (1410, 292), (1404, 384), (1335, 389), (1180, 392))
TOPS = np.c_[np.abs(TOPS[:, 0]), TOPS[:, 1]]
dome_ = np.vstack([[0, 1.1395], TOPS[TOPS[:, 0] > .02][:3]])
dome_x = np.linspace(0, dome_[-1, 0], 24)          # one round line over the headlamp, not three straight ones
FRONT = gauge(ring_of(np.vstack([np.c_[dome_x, PchipInterpolator(dome_[:, 0], dome_[:, 1])(dome_x)], TOPS[TOPS[:, 0] > .02][3:], [[.070, .966], [0, .960]]])), .003)
PLAN = gauge(ring_of(PIX((0, -.4130), (.045, -.4090), (.083, -.3930), (.103, -.3530), (.140, -.3230), (.1790, -.3000), (.2110, -.2570), (.2170, -.2050), (.2150, -.1500), (.150, -.1250), (.080, -.1080), (0, -.0980))), .005)
NECK = gauge(zy((1405, 352), (1460, 499), (1517, 476), (1577, 438), (1582, 420), (1596, 404), (1640, 380), (1500, 300), (1424, 332)), .003)
joint_n = nrm(A([0, JOINT[0, 0] - JOINT[2, 0], JOINT[2, 1] - JOINT[0, 1]]))
END_X = .2140
D0, D1 = A([0, *zy((1521, 251))[0][::-1]]), A([0, *zy((1409, 345))[0][::-1]])          # the slant that carries the dash
dash_n = nrm(np.cross([1.0, 0, 0], D1 - D0))
dash_n = dash_n if dash_n[1] > 0 else -dash_n


def flesh(p):
    ax, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    side_ = np.stack([z, y], -1)
    a = soft_max(soft_max(SIDE(side_), FRONT(p[..., :2]), .004), PLAN(np.stack([p[..., 0], z], -1)), .006)
    c = soft_max(NECK(side_), ax - np.interp(y, [.85, .90, .97, 1.02, 1.06], [.0520, .0660, .0690, .0780, .0980]), .010)
    k, m = .0110, np.minimum(a, c)
    return m - k * np.log(np.exp(-(a - m) / k) + np.exp(-(c - m) / k))


HOLE = gauge(zy((1462, 330), (1478, 315), (1500, 312), (1545, 318), (1572, 330), (1584, 350), (1575, 370), (1552, 388), (1505, 394), (1468, 384), x=.200), .003)
hollow = lambda p: np.maximum(HOLE(np.stack([p[..., 2], p[..., 1]], -1)), .1600 - np.abs(p[..., 0]))


def solid(p):
    d = flesh(p)
    d = soft_max(d, -(p - ON_JOINT) @ joint_n + .0015, .0012)
    return soft_max(d, np.abs(p[..., 0]) - END_X, .0018)


# How far ahead the cowl reaches at each place seen from the front.
gx, gy, zs_ = np.linspace(0, .150, 60), np.linspace(.955, 1.115, 56), np.linspace(-.44, -.18, 180)
G = np.stack(np.meshgrid(gx, gy, zs_, indexing="ij"), -1)
F_ = np.stack([solid(g) for g in G])
first = (F_ < 0).argmax(-1)
first = np.where((F_ < 0).any(-1), np.maximum(first, 1), len(zs_) - 1)
i_, j_ = np.indices(first.shape)
f1, f0 = F_[i_, j_, first], F_[i_, j_, first - 1]
_zf = RegularGridInterpolator((gx, gy), zs_[first - 1] + (zs_[1] - zs_[0]) * np.clip(f0 / np.where(np.abs(f0 - f1) < 1e-9, 1, f0 - f1), 0, 1), bounds_error=False, fill_value=None)
zf = lambda q: _zf(np.c_[np.abs(q[:, 0]), q[:, 1]])

hl = np.vstack([xy(-.375, (1180, 276)), xy(-.350, (1220, 273)), xy(-.310, (1274, 263)), xy(-.335, (1262, 288)), xy(-.355, (1272, 330)), xy(-.375, (1252, 385)), xy(-.405, (1222, 401)), xy(-.41, (1180, 404))])
hl[[0, -1], 0] = 0
hl_ = panels.rnd(sg.Polygon(ring_of(hl)).buffer(0), .003)
HL_G = gauge(A(hl_.exterior.coords)[:-1], .001)


def cowl(p):
    d = solid(p)
    well = np.maximum(HL_G(p[..., :2]) + .0014, p[..., 2] + .3000)
    d = soft_max(d, -np.where(p[..., 2] < -.20, well, 1), .0010)
    # A flat bed for the dash's glass.
    e = np.stack([p[..., 0], (p - lerp(D0, D1, .59)) @ nrm(D0 - D1)], -1)
    bed = np.maximum(EYE(e) + .0006, -((p - D0) @ dash_n) - .0070)
    d = soft_max(d, -bed, .0010)
    return soft_max(d, -hollow(p), .0014)


EYE_ = PIX((0, .0560), (.040, .0540), (.064, .0470), (.0745, .0350), (.0560, .0050), (.0330, -.0280), (.0230, -.0330), (0, -.0335))
EYE = gauge(ring_of(EYE_ * [1.08, 1.4]), .002)
FINE = CELL * .74
LO, HI = [0, .835, -.425], [.226, 1.150, -.080]
seam_z = lambda y: np.interp(y, [.850, .905, .930, .985, 1.045, 1.075, 1.110, 1.150], [-.215, -.222, -.210, -.200, -.1920, -.1860, -.2100, -.2550])          # the joint between front and rear half
part = lambda p: (p[..., 2] - seam_z(p[..., 1])) * .9
H.put("bar", "paint", skinned(lambda p: soft_max(cowl(p), part(p) + .0005, .0016), LO, HI, FINE), skinned(lambda p: soft_max(cowl(p), -part(p) + .0005, .0016), LO, HI, FINE))
H.put("bar", "groove", skinned(lambda p: cowl(p) + .0026, LO, HI, CELL * 2.3))
# A dark core across the joint, so that no daylight shows between cowl and body.
_way = nrm(JOINT[2] - JOINT[0])
_up = A([joint_n[2], joint_n[1]])
_core = sg.Polygon([JOINT[0] + _way * .010 - _up * .012, JOINT[1] - _up * .014, JOINT[2] - _way * .012 - _up * .016, JOINT[2] - _way * .012 + _up * .008, JOINT[1] + _up * .012, JOINT[0] + _way * .010 + _up * .012])
H.put("bar", "groove", plate(_core, lambda q, h: np.c_[np.reshape(h, -1) + .0480, q[:, 1], q[:, 0]], .0960, .004, 1, .05))


def meet_from(at, d, field=cowl):
    """Where a straight way from outside enters the cowl, and which way the cowl faces there."""
    at, d = A(at, float), nrm(A(d, float))
    t = np.linspace(0, .3, 1200)
    k = int(np.argmax(field(at + t[:, None] * d) < 0))
    p = at + t[k] * d
    return p, nrm(A([field(p[None] + q)[0] - field(p[None] - q)[0] for q in np.eye(3) * 6e-4]))


# ---------------------------------------------------------------- headlamp
ahead = lambda up: (lambda q, h: np.c_[q, zf(q) - up - np.reshape(h, -1)])
H.put("bar", "groove", plate(hl_.buffer(.0030).difference(hl_.buffer(-.0014)), ahead(.0008), .0110, .0008, 1, .02))
H.put("bar", "lens", plate(hl_.buffer(-.0010), ahead(.0024), .0022, .0010, 2, .006))
cup = lambda q: .044 * np.clip(1 - (q[:, 0] / .078) ** 2 - ((q[:, 1] - 1.022) / .066) ** 2, 0, 1) ** .6
H.put("bar", "beam", reflector(hl_.buffer(-.0010), lambda q, z: np.c_[q, zf(q) + .0120 + cup(q) - np.reshape(z, -1)], .0040, (.0170, .0150), (1, 0), bowl=.25, flute=.0045, h=.005))
bulb = A([0, 1.022, float(zf(A([[0, 1.022]]))[0]) + .0520])
H.put("bar", "metal", lathe(bulb, bulb - [0, 0, .030], [(0, .013), (.004, .013), (.005, .0085), (.024, .0085), (.0265, .0060), (.0270, .0001)], 18))
under = zy((1590, 402), (1640, 397), (1642, 406), (1600, 416), (1585, 410))
H.put("bar", "groove", plate(sg.Polygon(under).buffer(.001), lambda q, h: np.c_[.0480 + np.reshape(h, -1), q[:, 1], q[:, 0]], .0960, .002, 1, .05))

# ---------------------------------------------------------------- dash: a fan-shaped glass over one half-round dial in a silver ring
oy = nrm(D0 - D1)
C_ = lerp(D0, D1, .59)
on_dash = lambda up: (lambda q, h: C_ + q[:, :1] * [1.1, 0, 0] + q[:, 1:2] * 1.25 * oy + (np.reshape(h, (-1, 1)) + up) * dash_n)
eye = panels.rnd(sg.Polygon(ring_of(EYE_ * [.98, 1.12])).buffer(0), .003)
H.put("bar", "gloss", plate(eye.buffer(.0010), on_dash(-.0060), .0040, .0004, 1, .02))
arc_ = lambda r0, r1, a0, a1, c=-.010: sg.Polygon([(r1 * np.sin(t), .92 * r1 * np.cos(t) + c) for t in np.radians(np.linspace(a0, a1, 50))] + [(r0 * np.sin(t), .92 * r0 * np.cos(t) + c) for t in np.radians(np.linspace(a1, a0, 50))]).buffer(0)
H.put("bar", "silver", plate(panels.big(arc_(.0385, .0425, -135, 135)), on_dash(-.0040), .0030, .0008, 2))
for k in range(15):
    a = np.radians(-108 + k * 216 / 14)
    r0 = .0290 if k % 2 == 0 else .0310
    H.put("bar", "mark", plate(sg.LineString([(r0 * np.sin(a), .92 * r0 * np.cos(a) - .010), (.0340 * np.sin(a), .92 * .0340 * np.cos(a) - .010)]).buffer(.0006), on_dash(-.0055), .0004, 0, 1))
a = np.radians(-106)
H.put("bar", "needle", plate(sg.LineString([(-.006 * np.sin(a), -.006 * np.cos(a) - .010), (.0290 * np.sin(a), .0290 * np.cos(a) - .010)]).buffer(.0010).union(sg.Point(0, -.010).buffer(.0052)), on_dash(-.0040), .0012, .0002, 1))
H.put("bar", "screen", plate(eye.buffer(-.0010), on_dash(-.0006), .0010, .0003, 1, .03))
p, n_ = meet_from(C_ - oy * .0540 + dash_n * .05, -dash_n)
H.put("bar", "chrome", plate(sg.box(-.0100, -.0065, .0100, .0065).buffer(.001), lambda q, h: p + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * nrm(np.cross(n_, [1.0, 0, 0])) + (np.reshape(h, (-1, 1)) + .0012) * n_, .0030, .0006, 1))

# ---------------------------------------------------------------- bar ends, right side; the left is their mirror image
END, IN = A([.3420, .9990, -.1500]), A([.1980, 1.0190, -.1960])
way = nrm(END - IN)
g = lambda *r: lathe(IN, END, r, 24)
L = np.linalg.norm(END - IN)
H.put("bar", "black", g((-.030, .012), (.006, .0230), (.018, .0235), (.022, .0215), (.026, .0180)), mirror=True)
H.put("bar", "rubber", g((.024, .0178), (.026, .0210), (.0290, .0210), (.0310, .0172), (L - .026, .0166), (L - .024, .0195), (L - .020, .0197), (L - .018, .0160)), mirror=True)
H.put("bar", "black", g((L - .019, .0155), (L - .016, .0170), (L - .003, .0168), (L, .0145), (L, .0070), (L - .003, .0065), (L - .003, .0001)), mirror=True)
e1, e2 = (lambda e: (e, np.cross(way, e)))(nrm(np.cross(way, [0, 1, 0])))
for k in range(4):
    t = np.linspace(0, 1, 16)
    for s in (0, np.pi):
        a = s + 2.4 * t
        u_ = .038 + .022 * k + .014 * np.sin(np.pi * t)
        H.put("bar", "rubber", tube(IN + way * u_[:, None] + (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2) * .0168, .0011, 4), mirror=True)
BALL = A([.3330, .9780, -.2640])
bow_ = line([.172, 1.0080, -.2440], [.205, 1.0060, -.2560], [.250, .9980, -.2680], [.300, .9860, -.2690], BALL, n=18)
r = np.interp(np.linspace(0, 1, 18), [0, .2, .8, 1], [.0090, .0070, .0056, .0046])
H.put("bar", "alloy", bar(bow_, oval(1, 1, 10)[None] * np.stack([r * .62, r], 1)[:, None, :], up=(0, 1, 0)), lathe(BALL - [.009, 0, 0], BALL + [.009, 0, 0], [(0, .0002), (.0012, .0045), (.0045, .0080), (.009, .0090), (.0135, .0080), (.0168, .0045), (.018, .0002)], 14), mirror=True)
H.put("bar", "black", plate(sg.Polygon(zy((1462, 330), (1478, 315), (1500, 312), (1545, 318), (1572, 330), (1584, 350), (1575, 370), (1552, 388), (1505, 394), (1468, 384), x=.170)).buffer(.004), lambda q, h: np.c_[.1645 + np.reshape(h, -1), q[:, 1], q[:, 0]], .0060, 0, 1, .02), mirror=True)          # the floor of the opening
# In the openings: holders of levers and master cylinder, dark.
H.put("bar", "black", skinned(melt([limb([[.160, 1.0150, -.2050], [.208, 1.0100, -.2080]], [(.0170, .0180), (.0180, .0180)], 2.6), limb([[.186, 1.0100, -.2100], [.186, 1.0040, -.2500]], [(.0140, .0130), (.0110, .0100)], 2.6)], .003), [.14, .97, -.28], [.232, 1.05, -.17], CELL * 1.2, half=False), mirror=True)
# On the right the hoses run along the bottom into the neck.
H.put("bar", "black", *[tube(line([.200, .9900, -.2080 + o], [.200, .9650, -.2020 + o], [.182, .9490, -.2040 + o], [.130, .9440, -.2100 + o], [.064, .9370, -.2130 + o], n=26), .0046, 8) for o in (0, -.0110)])
# Switches: dip, horn and signals on the left; the idle stop and the starter on the right.
for s, x, y, w, h in ((-1, .1710, 1.0560, .0110, .0125), (-1, .1600, 1.0230, .0190, .0130), (-1, .1640, .9900, .0140, .0085), (1, .1710, 1.0560, .0110, .0125), (1, .1590, .9900, .0160, .0085)):
    p, n_ = meet_from([s * x, y + .010, .02], [0, -.10, -1])
    ex = nrm(A([1.0, 0, 0]) - n_ * n_[0])
    ey = np.cross(n_, ex)
    q_ = sg.box(-w, -h, w, h).buffer(.0015)
    put_ = lambda up: (lambda q, h_: p + q[:, :1] * ex + q[:, 1:] * ey + (np.reshape(h_, (-1, 1)) + up) * n_)
    H.put("bar", "gloss", plate(q_, put_(.0015), .0050, .0010, 2, .02), plate(affinity.scale(q_, .55, .60), put_(.0045), .0048, .0014, 2, .02))

# ---------------------------------------------------------------- mirrors: wedge-shaped, on a bent stalk
px_ = PIX((773, 104), (780, 101), (830, 104), (892, 118), (902, 128), (921, 172), (912, 192), (902, 199), (866, 205), (792, 178), (780, 158), (774, 130))
MO = front(px_, -.215)[:, :2]
mc = MO.mean(0)
mir = panels.rnd(sg.Polygon(MO - mc), .007)
Mz = lambda q: -.1850 - q[:, 1] * .10
tilt = lambda q, h: np.c_[q[:, 0] + mc[0], q[:, 1] + mc[1], Mz(q) + np.reshape(h, -1)]
H.put("bar", "black", plate(mir, lambda q, h: tilt(q, np.reshape(h, -1) + .002), .010, .0035, 3, .02), mirror=True)
H.put("bar", "mirror", plate(mir.buffer(-.0045), lambda q, h: tilt(q, np.reshape(h, -1) + .0026), .0008, .0002, 1, .03), mirror=True)
co = A(mir.simplify(.0004).exterior.coords)[:-1]
co = even(np.vstack([co, co[:1]]), 49)[:-1]
S_ = np.linspace(0, 1, 13)
foot_ = xy(-.235, (912, 192))[0] - mc
dome = np.stack([tilt(lerp(co, foot_, .78 * t**1.3), np.full(len(co), -.008 - .046 * np.sin(t * np.pi / 2) ** .8)) for t in S_], 0)
dome = np.concatenate([dome, dome[:, :1]], 1)
H.put("bar", "black", face(grid(dome), (0, .1, -1)), mirror=True)
tip_ = dome[-1][:-1]
H.put("bar", "black", plate(sg.Polygon(tip_[:, :2]).buffer(0), lambda q, h: np.c_[q, tip_[:, 2].mean() - np.reshape(h, -1)], .0030, .0014, 2, .02), mirror=True)
foot = A([.1955, 1.0650, -.2440])
knee_, neck_ = xy(-.245, (965, 215))[0], xy(-.240, (925, 190))[0]
H.put("bar", "black", lathe(foot, foot + [0, .1, 0], [(-.012, .0140), (.020, .0130), (.0215, .0100), (.0220, .0055)], 18), mirror=True)
H.put("bar", "black", tube(line(foot + [0, .020, 0], [foot[0] + .001, knee_[1] - .012, -.2450], [*knee_, -.2445], [*lerp(knee_, neck_, .5), -.2420], [*neck_, -.2360], n=24), .0052, 9), tube([[*lerp(knee_, neck_, .72), -.2400], [*(neck_ + (neck_ - knee_) * .25), -.2330]], [.0066, .0120], 12), mirror=True)

# ---------------------------------------------------------------- mudguard, which rides with the wheel: its crown, its lower edge and lines between
rail = lambda ts, P, n=241: PchipInterpolator(ts, P)(np.linspace(0, 1, n))
at = lambda *rows: side(A(rows, float)[:, :2], A(rows, float)[:, 2])
ts = [0, .10, .24, .38, .52, .68, .84, 1]
crown = rail(ts, side(PIX((1716, 730), (1750, 716), (1800, 708), (1846, 706), (1908, 716), (1975, 745), (2035, 788), (2076, 826))))
edge = rail(ts, at((1706, 772, .098), (1722, 812, .110), (1751, 856, .117), (1796, 830, .116), (1838, 806, .112), (1905, 805, .095), (1992, 814, .078), (2076, 827, .026)))
mid_ = lambda k, b, up: np.c_[np.maximum(edge[:, 0] * k, .0002), lerp(crown, edge, b)[:, 1:]] + A([0, up, 0]) * np.sin(np.pi * np.linspace(.05, .97, 241))[:, None]
GUARD = Skin(loft([crown, mid_(.40, .030, 0), mid_(.72, .13, .002), mid_(.92, .42, 0), edge], [0, .26, .50, .74, 1], knots=(np.r_[0, .06, .13, .20, .27, .34, .42, .50, .60, .70, .80, .90, 1], np.r_[0, .12, .24, .36, .48, .60, .73, .87, 1]), middle=True, fine=(260, 130), spline="round"), CAMS)
ridge = even(panels.curve(GUARD.seen("t7", PIX((1560, 795), (1610, 780), (1680, 790), (1760, 815), (1840, 840))), 70, .006), 70, False)
GUARD = Skin(Creased(GUARD.S, [dict(line=ridge, high=np.interp(np.linspace(0, 1, 70), [0, .25, .75, 1], [.0010, .0030, .0020, 0]), wide=(.026, .030), sharp=.005)]), CAMS)
whole = sg.box(0, 0, GUARD.F.pu[-1], GUARD.F.pv[-1])
H.put("fork", "paint", GUARD.cut(whole, gap=0.0, radius=.0014, depth=.004, middle=True, cell=.008, step=.005, along=(ridge,)), mirror=True)
v, n, f = GUARD.cut(whole, gap=.006, radius=.0005, depth=.0005, middle=True, cell=.02, step=.012, inset=.0056)
H.put("fork", "black", (v, -n, f[:, ::-1]), mirror=True)
# Behind the wheel its rear half, painted too, short.
back_dir = lambda a: np.c_[0 * a, np.sin(a), -np.cos(a)]
turn_ = np.radians(np.linspace(104, 152, 26))
rad = np.interp(np.degrees(turn_), [104, 130, 152], [.300, .310, .328])
half = np.interp(np.degrees(turn_), [104, 125, 142, 149, 152], [.058, .068, .062, .036, .006])
mid = AXLE + back_dir(turn_) * rad[:, None]
xs = np.linspace(-1, 1, 13)
sheet_ = np.stack([mid + np.c_[half * s, 0 * half, 0 * half] - back_dir(turn_) * (half * .55 * abs(s) ** 2.6)[:, None] for s in xs], 1)
H.put("fork", "paint", face(grid(sheet_), (0, .5, 3)))
v, n, f = face(grid(sheet_ - back_dir(turn_)[:, None] * .0030), (0, .5, 3))
H.put("fork", "black", (v, -n, f[:, ::-1]))

# ---------------------------------------------------------------- fork
along = lambda y, x=.0765: A([x, y, leg_[0, 2] + (y - leg_[0, 1]) * np.tan(RAKE)])
P = np.stack([along(y) for y in (.2080, .2160, .2450, .3000, .3450, .3560, .4200, .4600, .4700)])
sec = np.stack([oval(a_, b_, 18, p_) for a_, b_, p_ in ((.0140, .0170, 2.8), (.0185, .0220, 2.8), (.0195, .0225, 2.6), (.0195, .0225, 2.5), (.0195, .0220, 2.4), (.0180, .0190, 2.1), (.0180, .0190, 2.0), (.0205, .0215, 2.0), (.0205, .0215, 2.0))])
H.put("fork", "black", bar(P, sec, up=(0, 0, 1)), mirror=True)
H.put("fork", "metal", bolt([.0960, *AXLE[1:]], [1, 0, 0], .0110, .009), lathe([.0935, *AXLE[1:]], [.12, *AXLE[1:]], [(0, .0150), (.0035, .0150), (.0040, .010)], 20), mirror=True)
H.put("fork", "metal", tube([[-.094, *AXLE[1:]], [.094, *AXLE[1:]]], .0080, 10))
H.put("fork", "chrome", tube([along(.455), along(.600)], .0135, 14), mirror=True)
on_axis = lambda y: AT + UP * ((y - AT[1]) / UP[1])
H.put("bar", "black", tube([on_axis(.590), on_axis(.880)], .019, 14), bar(np.stack([along(.590) * [k, 1, 1] for k in (-1.2, -.6, 0, .6, 1.2)]), oval(.030, .013, 12, 3.5), up=(0, 1, 0)))

# ---------------------------------------------------------------- brake: disc and red caliper on the left leg, seen in t2
wheel_at = lambda m, x=0.0, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + AXLE + [x, 0, 0], m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
two = lambda x, *px: (lambda c, d: c.place + d * ((x - c.place[0]) / d[:, 0])[:, None])(CAMS["t2"], CAMS["t2"].sight(A(px, float)))[:, [2, 1]]
DISC_X = -.0490
c_ = two(-.080, (565, 1112), (548, 1140), (590, 1118), (575, 1078))
cal = melt([limb([[-.0700, c_[3, 1], c_[3, 0]], [-.0700, c_[1, 1], c_[1, 0]]], [(.0200, .0240), (.0210, .0230)], 2.8, up=(0, 0, 1)), limb([[-.0730, c_[0, 1], c_[0, 0]], [-.0730, c_[2, 1], c_[2, 0]]], [(.0150, .0200), (.0110, .0130)], 2.6)], .004)
H.put("fork", "red", skinned(cal, [-.102, .15, -.68], [-.040, .36, -.46], .0044, half=False), lathe([-.0860, c_[0, 1], c_[0, 0]], [-.1080, c_[0, 1], c_[0, 0]], [(0, .0190), (.0070, .0190), (.0085, .0170), (.0088, .0001)], 26))
br = panels.rnd(sg.Polygon(two(-.072, (505, 1035), (560, 1050), (572, 1090), (540, 1150), (508, 1152), (470, 1110))), .004)
H.put("fork", "metal", plate(br, lambda q, h: np.c_[-.0640 - np.reshape(h, -1), q[:, 1], q[:, 0]], .0060, .0010, 1))
for px in ((558, 1061), (508, 1148)):
    q = two(-.08, px)[0]
    H.put("fork", "metal", bolt([-.0690, q[1], q[0]], [-1, 0, 0], .0095, .007))
hose = np.vstack([two(-.085, (607, 1100), (612, 1060), (592, 1010), (590, 985)), two(-.080, (600, 960), (650, 900), (690, 820)), two(-.050, (690, 740))])
hose = np.c_[np.interp(np.arange(len(hose)), [0, 3, 5, 7], [-.088, -.086, -.070, -.045]), hose[:, 1], hose[:, 0]]
H.put("fork", "black", tube(line(hose, n=44), .0050, 8))

# ---------------------------------------------------------------- wheels: five curved bars. Their angles were read where the background shows through, from both sides
Z_Y = lambda r, t: np.stack([-r * np.cos(np.radians(t)), r * np.sin(np.radians(t))], -1)          # wheels.relief looks at the wheel from outside: across is backwards


def spokes(rim_in, radii, middle, broad, hub):
    """Bars whose middle runs at `middle` degrees (from straight back, upwards) and which are `broad` metres wide, both at `radii`."""
    out = [sg.Point(0, 0).buffer(hub, 48), sg.Point(0, 0).buffer(rim_in + .0065, 120).difference(sg.Point(0, 0).buffer(rim_in, 120))]
    r = np.linspace(radii[0], radii[-1], 24)
    m, w = PchipInterpolator(radii, middle)(r), PchipInterpolator(radii, broad)(r)
    P = Z_Y(r, m)
    side_ = nrm(np.gradient(P, axis=0)) @ A([[0, 1], [-1, 0]])
    one = sg.Polygon(np.vstack([P + side_ * w[:, None] / 2, (P - side_ * w[:, None] / 2)[::-1]])).buffer(0)
    out += [affinity.rotate(one, 72 * k, origin=(0, 0)) for k in range(5)]
    return shapely.unary_union(out).buffer(.0100).buffer(-.0100).difference(sg.Point(0, 0).buffer(.0185, 28))


def cast_wheel(put, part, centre, poly, rise, flange, well, half):
    """`rise`: (radii, how far the bars stand out of the wheel's middle there)."""
    inside = wheels.inside_by(poly)
    up = lambda q: np.interp(np.hypot(*q.T), *rise) - .0050 * np.exp(-np.maximum(inside(q), 0) / .0032)
    for s in (1.0, -1.0):
        v, n, f = wheels.relief(poly, up, cell=.0066, step=.0058, wall=.014, draft=.06)
        k = A([s, 1, -1.0])
        put(part, "rim", (v[:, [0, 2, 1]] * k + centre, n[:, [0, 2, 1]] * k, f))
    side_ = [(flange - .001, half + .0005), (flange - .0015, half + .0030), (flange - .0045, half + .0034), (flange - .0070, half + .0008), (flange - .0120, half - .0012), (flange - .0135, half - .0045), (well + .0040, half - .0065), (well, half - .0130)]
    inner = [(well + .0040, half - .0130), (flange - .0060, half - .0060)]
    prof = side_ + [(r_, -x_) for r_, x_ in side_[::-1]] + [(r_, -x_) for r_, x_ in inner] + inner[::-1]
    m = turned(prof, 104)
    put(part, "rim", (m[0] + centre, m[1], m[2]))


SPOKES_F = spokes(.1870, [.030, .070, .115, .130, .145, .165, .190], [97, 88, 79, 76.8, 75.4, 73.2, 71.5], [.030, .026, .0240, .0225, .0212, .0205, .0230], .0430)
cast_wheel(H.put, "wheel-f", AXLE, SPOKES_F, ([.02, .043, .070, .120, .187], [.0300, .0290, .0170, .0140, .0160]), .2145, .1880, .0250)
H.put("wheel-f", "rim", wheel_at(turned([(.0185, .0480), (.0290, .0480), (.0310, .0300), (.0310, -.0300), (.0480, -.0320), (.0480, -.0440), (.0185, -.0440)], 40)))
H.put("wheel-f", "rubber", wheel_at(tyre(80, 90, 16, .050, OD=2 * RF, around=108)))
CUTS = [[(.06, .00), (.22, .16), (.52, .30)], [(-.06, .50), (-.22, .66), (-.52, .80)], [(.60, .10), (.76, .30), (.94, .36)], [(-.60, .60), (-.76, .80), (-.94, .86)]]
H.put("wheel-f", "groove", wheel_at(grooves(80, 90, 16, CUTS, 24, OD=2 * RF, wide=.0042, turn=-1)))
disc, dots, bolts = brake_disc(.1070, .0430, 48)
for finish, m in (("disc", disc), ("bore", dots), ("metal", bolts)): H.put("wheel-f", finish, (m[0] * [-1, 1, 1] + AXLE + [DISC_X, 0, 0], m[1] * [-1, 1, 1], m[2][:, ::-1]))

H.put("wheel-f", "black", tube([AXLE + [0, np.sin(np.radians(322)) * .187, np.cos(np.radians(322)) * .187], AXLE + [.012, np.sin(np.radians(322)) * .158, np.cos(np.radians(322)) * .158]], [.0052, .0042], 8))

if __name__ == "__main__":
    import pickle
    pickle.dump(dict(H), open(WORK / "head.pkl", "wb"))
    trail = float(AXLE[2]) - float((AT - UP * (AT[1] / UP[1]))[2])
    json.dump(dict(at=AT.tolist(), up=UP.tolist(), axle=AXLE.tolist(), bar=lerp(IN, END, .20).tolist(), grip=END.tolist()), open(WORK / "axis.json", "w"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    print("axis through", AT.round(4), "rake", round(np.degrees(RAKE), 1), "trail", round(trail, 4))
    for v in asked("t6", "t1", "t0"): sketch(H, v, WORK / f"h_{v}.jpg", crop=CROP.get(v))
