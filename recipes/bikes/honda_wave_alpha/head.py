"""What turns with the bar: cowl with headlamp and signals, dash, grips, lever, mirrors, and below it mudguard, fork, drum brake and the wire wheel.

Places are pixels of the large picture from the right (y, z) and of the one from the front (x, y)."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from shapely import affinity

from vehicles import panels, wheels
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval
from vehicles.crease import Creased
from vehicles.twowheel import Skin, bar, bolt, grooves, laced, lathe, limb, loft, melt, plate, reflector, ribbed, skinned, tube, turned, tyre

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)
CELL = float(os.environ.get("CELL", 0.0034))
zy = lambda *px, x=0.0: side(PIX(*px), x)[:, [2, 1]]

# ---------------------------------------------------------------- the axis everything here turns about: through the joint of cowl and body, as steep as the fork legs
RF = .2790
AXLE = A([0, RF, -.6120])
leg_ = side(PIX((2700, 1420), (2868, 1790)), .083)
RAKE = float(np.arctan2(leg_[0, 2] - leg_[1, 2], leg_[0, 1] - leg_[1, 1]))
UP = A([0, np.cos(RAKE), np.sin(RAKE)])
JOINT = zy((2168, 789), (2335, 703))
# The stem stands in the front part of the neck: 74 mm of trail, which is estimated, as other bikes of this kind have it.
ON_JOINT = A([0, *JOINT.mean(0)[::-1]])
AT = A([0, *lerp(JOINT[0], JOINT[1], .5)[::-1]]) - [0, 0, .0440]

# ---------------------------------------------------------------- cowl: where three outlines meet, from the side, from the front and from above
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



ring_of = lambda q: np.vstack([q, (q * [-1, 1])[-2:0:-1]])
SIDE = gauge(zy((2138, 432), (2205, 395), (2275, 350), (2408, 437), (2468, 497), (2500, 570), (2509, 612), (2499, 641), (2430, 655), (2300, 640), (2106, 602), (2063, 521), (2092, 468)), .003)
FRONT = gauge(ring_of(PIX((0, 1.089), (.050, 1.084), (.100, 1.066), (.165, 1.046), (.214, 1.031), (.218, .985), (.207, .941), (.120, .926), (0, .918))), .004)
PLAN = gauge(ring_of(PIX((0, -.396), (.045, -.387), (.091, -.364), (.137, -.322), (.192, -.268), (.2165, -.236), (.2185, -.200), (.206, -.164), (.120, -.146), (0, -.134))), .005)
NECK = gauge(zy((2100, 600), (2166, 789), (2312, 714), (2366, 695), (2400, 668), (2430, 645), (2300, 600)), .003)
joint_n = nrm(A([0, JOINT[0, 0] - JOINT[1, 0], JOINT[1, 1] - JOINT[0, 1]]))
END_X = .2170
D0, D1 = A([0, *zy((2236, 392))[0][::-1]]), A([0, *zy((2086, 496))[0][::-1]])          # the slant that carries the dash
dash_n = nrm(np.cross([1.0, 0, 0], D1 - D0))
dash_n = dash_n if dash_n[1] > 0 else -dash_n


def flesh(p):
    ax, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    side_ = np.stack([z, y], -1)
    # Towards the bar's ends the back of the cowl is lower than in the middle.
    low = np.interp(ax, [0, .06, .12, .2], [0, .002, .006, .012])
    a = soft_max(soft_max(SIDE(np.stack([z, y + low * np.clip((z + .30) / .06, 0, 1)], -1)), FRONT(p[..., :2]), .005), PLAN(np.stack([p[..., 0], z], -1)), .006)
    c = soft_max(NECK(side_), ax - np.interp(y, [.84, .92, .95], [.0760, .0790, .0950]), .006)
    k, m = .0060, np.minimum(a, c)
    return m - k * np.log(np.exp(-(a - m) / k) + np.exp(-(c - m) / k))


HOLE = gauge(zy((2208, 458), (2262, 452), (2322, 486), (2333, 520), (2312, 548), (2216, 552), x=.205), .003)
hollow = lambda p: np.maximum(HOLE(np.stack([p[..., 2], p[..., 1]], -1)), .1800 - np.abs(p[..., 0]))


def solid(p):
    d = flesh(p)
    # The dash lies in a dish: the rim round it stays.
    r_ = np.hypot(p[..., 0] / .128, ((p - lerp(D0, D1, .5)) @ nrm(D0 - D1)) / .052) - 1
    dish = .010 * np.log1p(np.exp(np.clip(r_ / .16, -30, 30)))          # bends smoothly, for a kink would run through the cells as a saw
    d = soft_max(d, (p - D0) @ dash_n - .0010 - np.minimum(dish, .03), .004)
    d = soft_max(d, -(p - ON_JOINT) @ joint_n + .0015, .0012)
    return soft_max(d, np.abs(p[..., 0]) - END_X, .0018)


# How far ahead the cowl reaches at each place seen from the front.
gx, gy = np.linspace(0, .212, 72), np.linspace(.915, 1.060, 50)
zs_ = np.linspace(-.42, -.18, 160)
G = np.stack(np.meshgrid(gx, gy, zs_, indexing="ij"), -1)
F_ = np.stack([solid(g) for g in G])
first = (F_ < 0).argmax(-1)
first = np.where((F_ < 0).any(-1), np.maximum(first, 1), len(zs_) - 1)
i_, j_ = np.indices(first.shape)
f1, f0 = F_[i_, j_, first], F_[i_, j_, first - 1]
zf_ = zs_[first - 1] + (zs_[1] - zs_[0]) * np.clip(f0 / np.where(np.abs(f0 - f1) < 1e-9, 1, f0 - f1), 0, 1)
_zf = RegularGridInterpolator((gx, gy), zf_, bounds_error=False, fill_value=None)
zf = lambda q: _zf(np.c_[np.abs(q[:, 0]), q[:, 1]])

HL = ring_of(PIX((0, 1.0365), (.060, 1.0365), (.101, 1.0310), (.0930, 1.0120), (.0780, .9850), (.0670, .9560), (.0590, .9450), (.0330, .9385), (0, .9350)))
SIG = PIX((.1810, .9980), (.1540, .9900), (.1240, .9820), (.1020, .9680), (.0790, .9480), (.0830, .9445), (.1090, .9500), (.1300, .9480), (.1480, .9580), (.1660, .9760))
HL_G, hl_, sig_ = gauge(HL, .002), sg.Polygon(HL).buffer(0), panels.rnd(sg.Polygon(SIG).buffer(0), .003)
sig_hull = gauge(A(sig_.convex_hull.exterior.coords)[:-1], .002)


def cowl(p):
    d = solid(p)
    near = p[..., 2] < -.20
    q = np.stack([np.abs(p[..., 0]), p[..., 1]], -1)
    d = soft_max(d, -np.where(near, np.maximum(HL_G(p[..., :2]) + .0012, p[..., 2] + .2850), 1), .0010)
    deep = p[..., 2] - _zf(np.clip(q.reshape(-1, 2), [0, .915], [.212, 1.060])).reshape(q.shape[:-1]) - .0170
    d = soft_max(d, -np.where(near, np.maximum(sig_hull(q) + .0012, deep), 1), .0010)
    return soft_max(d, -hollow(p), .0014)


rise_ = zy((2150, 398), (2190, 406), (2240, 422), (2300, 447), (2330, 470), (2400, 515), (2460, 565), (2492, 612), (2520, 640), x=.12)[::-1]
# Above this line the cowl has the paint's colour. Below it is black, and so is the frame of the dash, 14 mm deep.
split = lambda p: np.maximum((np.interp(p[..., 2], rise_[:, 0], rise_[:, 1]) - p[..., 1]) * .85, (p - D0) @ dash_n + .0140)
FINE = CELL * .66
LO, HI = [0, .835, -.405], [.226, 1.098, -.125]
H.put("bar", "paint", skinned(lambda p: soft_max(cowl(p), split(p) + .0008, .0022), LO, HI, FINE))
H.put("bar", "mat", skinned(lambda p: soft_max(cowl(p) + .0003, -split(p), .0022), LO, HI, FINE * 1.1))
H.put("bar", "groove", skinned(lambda p: cowl(p) + .0026, LO, HI, CELL * 2.4))
# A dark core across the joint, so that no daylight shows between cowl and body.
_way = nrm(JOINT[1] - JOINT[0])
_up = A([joint_n[2], joint_n[1]])
_core = sg.Polygon([JOINT[0] + _way * .010 - _up * .012, JOINT[1] - _way * .012 - _up * .012, JOINT[1] - _way * .012 + _up * .010, JOINT[0] + _way * .010 + _up * .010])
H.put("bar", "groove", plate(_core, lambda q, h: np.c_[np.reshape(h, -1) + .0620, q[:, 1], q[:, 0]], .1240, .004, 1, .05))


def meet_from(at, d, field=cowl):
    """Where a straight way from outside enters the cowl, and which way the cowl faces there."""
    at, d = A(at, float), nrm(A(d, float))
    t = np.linspace(0, .3, 1200)
    k = int(np.argmax(field(at + t[:, None] * d) < 0))
    p = at + t[k] * d
    return p, nrm(A([field(p[None] + q)[0] - field(p[None] - q)[0] for q in np.eye(3) * 6e-4]))


# ---------------------------------------------------------------- headlamp with its bulb, signals beside it
ahead = lambda up: (lambda q, h: np.c_[q, zf(q) - up - np.reshape(h, -1)])
bulge = lambda q: .0060 * np.clip(1 - (q[:, 0] / .102) ** 2 - ((q[:, 1] - .985) / .056) ** 2, 0, 1)
H.put("bar", "groove", plate(hl_.buffer(.0030).difference(hl_.buffer(-.0016)), ahead(.0012), .0100, .0008, 1, .02))
H.put("bar", "lens", plate(hl_.buffer(-.0012), lambda q, h: ahead(.0026)(q, np.reshape(h, -1) + bulge(q)), .0022, .0010, 2, .006))
cup = lambda q: .046 * np.clip(1 - (q[:, 0] / .078) ** 2 - ((q[:, 1] - .987) / .056) ** 2, 0, 1) ** .6
H.put("bar", "beam", reflector(hl_.buffer(-.0012), lambda q, z: np.c_[q, zf(q) + .0110 + cup(q) - np.reshape(z, -1)], .0040, (.0170, .0150), (1, 0), bowl=.25, flute=.0045, h=.005))
bulb = A([0, .987, float(zf(A([[0, .987]]))[0]) + .0500])
H.put("bar", "metal", lathe(bulb, bulb - [0, 0, .030], [(0, .013), (.004, .013), (.005, .0085), (.024, .0085), (.0265, .0060), (.0270, .0001)], 18))
H.put("bar", "groove", plate(sig_.buffer(.0022).difference(sig_.buffer(-.0012)), ahead(.0010), .0080, .0006, 1, .02), mirror=True)
H.put("bar", "lens", plate(sig_.buffer(-.0006), ahead(.0016), .0020, .0008, 2, .006), mirror=True)
H.put("bar", "turn-fr", reflector(sig_.buffer(-.0010), lambda q, z: np.c_[q, zf(q) + .0060 - np.reshape(z, -1)], .0060, (.0150, .0120), bowl=.8, h=.004), mirror=True)

# ---------------------------------------------------------------- dash: an eye-shaped glass over one round dial
oy = nrm(D0 - D1)
C_ = lerp(D0, D1, .50) + dash_n * .0010
on_dash = lambda up: (lambda q, h: C_ + q[:, :1] * [1.0, 0, 0] + q[:, 1:2] * oy + (np.reshape(h, (-1, 1)) + up) * dash_n)
e_ = np.linspace(0, 2 * np.pi, 60, endpoint=False)
eye = panels.rnd(sg.Polygon([(-.108, .010), (-.070, .030), (-.034, .043), (0, .0455), (.034, .043), (.070, .030), (.108, .010), (.090, -.010), (.050, -.034), (.022, -.0425), (0, -.044), (-.022, -.0425), (-.050, -.034), (-.090, -.010)]), .004)
H.put("bar", "gloss", plate(eye, on_dash(.0020), .0060, .0012, 2, .02))
dial = lambda r0, r1, a0=0.0, a1=360.0: sg.Polygon([(r1 * np.sin(t), r1 * np.cos(t) - .004) for t in np.radians(np.linspace(a0, a1, 50))] + [(r0 * np.sin(t), r0 * np.cos(t) - .004) for t in np.radians(np.linspace(a1, a0, 50))]).buffer(0)
H.put("bar", "blue", plate(panels.big(dial(.0325, .0350, -128, 128)), on_dash(.0026), .0005, 0, 1))
for k in range(15):
    a = np.radians(-120 + k * 240 / 14)
    r0 = .0245 if k % 2 == 0 else .0265
    H.put("bar", "mark", plate(sg.LineString([(r0 * np.sin(a), r0 * np.cos(a) - .004), (.0300 * np.sin(a), .0300 * np.cos(a) - .004)]).buffer(.0007), on_dash(.0026), .0005, 0, 1))
a = np.radians(-119)
H.put("bar", "needle", plate(sg.LineString([(-.006 * np.sin(a), -.006 * np.cos(a) - .004), (.0255 * np.sin(a), .0255 * np.cos(a) - .004)]).buffer(.0010).union(sg.Point(0, -.004).buffer(.0038)), on_dash(.0040), .0012, .0002, 1))
H.put("bar", "screen", plate(eye.buffer(-.0030), on_dash(.0062), .0008, .0002, 1, .03))

# ---------------------------------------------------------------- bar ends, right side; the left is their mirror image but for the lever
END, IN = A([.3395, .9870, -.1495]), A([.2050, 1.0010, -.2080])
way = nrm(END - IN)
g = lambda *r: lathe(IN, END, r, 24)
L = np.linalg.norm(END - IN)
H.put("bar", "black", g((-.020, .012), (.006, .0245), (.014, .0245), (.018, .0225), (.022, .0180)), mirror=True)
H.put("bar", "rubber", g((.018, .0178), (.020, .0215), (.0235, .0215), (.0255, .0172), (L - .024, .0166), (L - .022, .0200), (L - .017, .0202), (L - .015, .0150), (L - .013, .0150), (L - .0115, .0168), (L - .002, .0160), (L, .0140), (L, .0060), (L - .003, .0055), (L - .003, .0001)), mirror=True)
# Its raised waves.
e1, e2 = (lambda e: (e, np.cross(way, e)))(nrm(np.cross(way, [0, 1, 0])))
for k in range(4):
    t = np.linspace(0, 1, 16)
    for s in (0, np.pi):
        a = s + 2.4 * t
        u_ = .036 + .021 * k + .014 * np.sin(np.pi * t)
        H.put("bar", "rubber", tube(IN + way * u_[:, None] + (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2) * .0168, .0011, 4), mirror=True)
BALL = A([.3370, .9610, -.2560])
bow_ = line([.186, .9880, -.2440], [.215, .9860, -.2540], [.250, .9820, -.2620], [.300, .9690, -.2620], BALL, n=18)
r = np.interp(np.linspace(0, 1, 18), [0, .2, .8, 1], [.0085, .0068, .0056, .0046])
H.put("bar", "alloy", bar(bow_, oval(1, 1, 10)[None] * np.stack([r * .62, r], 1)[:, None, :], up=(0, 1, 0)), lathe(BALL - [.009, 0, 0], BALL + [.009, 0, 0], [(0, .0002), (.0012, .0045), (.0045, .0080), (.009, .0090), (.0135, .0080), (.0168, .0045), (.018, .0002)], 14))
# The front brake's cable, from the lever into the neck.
H.put("bar", "black", tube(line([.196, .9800, -.2270], [.196, .9500, -.2200], [.190, .9250, -.2160], [.165, .9120, -.2170], [.120, .8960, -.2200], [.074, .8820, -.2210], n=26), .0032, 7), tube([[.194, .9330, -.2170], [.178, .9180, -.2165]], .0060, 8))
# Switches: dip and horn and signals on the left, the starter on the right.
for s, x, y, w, h in ((-1, .1800, 1.0150, .0125, .0170), (-1, .1750, .9830, .0130, .0080), (-1, .1750, .9620, .0120, .0060), (1, .1750, .9640, .0130, .0070)):
    p, n_ = meet_from([s * x, y + .010, -.05], [0, -.10, -1])
    ex = nrm(A([1.0, 0, 0]) - n_ * n_[0])
    ey = np.cross(n_, ex)
    q_ = sg.box(-w, -h, w, h).buffer(.0015)
    H.put("bar", "gloss", plate(q_, lambda q, h_: p + q[:, :1] * ex + q[:, 1:] * ey + (np.reshape(h_, (-1, 1)) + .0015) * n_, .0050, .0010, 2, .02), plate(affinity.scale(q_, .55, .60), lambda q, h_: p + q[:, :1] * ex + q[:, 1:] * ey + (np.reshape(h_, (-1, 1)) + .0045) * n_, .0048, .0014, 2, .02))

# ---------------------------------------------------------------- mirrors: drop-shaped, a cone behind the glass, on a bent stalk
px_ = A([(282, 60), (284, 51.5), (289, 46.5), (296, 44.5), (304, 46), (312, 51), (320, 59.5), (325, 69), (327, 78), (324.5, 86), (318, 89), (308, 86), (298, 79.5), (289, 72.5), (283.5, 66)], float)
MO = np.c_[(406 - px_[:, 0]) * .002710, 1.2289 - (px_[:, 1] - 44.5) * .002690]
mc = MO.mean(0)
mir = panels.rnd(sg.Polygon(MO - mc), .010)
Mz = lambda q: -.1980 - q[:, 1] * .06
tilt = lambda q, h: np.c_[q[:, 0] + mc[0], q[:, 1] + mc[1], Mz(q) + np.reshape(h, -1)]
H.put("bar", "black", plate(mir, lambda q, h: tilt(q, np.reshape(h, -1) + .002), .010, .0035, 3, .02), mirror=True)
H.put("bar", "mirror", plate(mir.buffer(-.0045), lambda q, h: tilt(q, np.reshape(h, -1) + .0026), .0008, .0002, 1, .03), mirror=True)
co = A(mir.simplify(.0004).exterior.coords)[:-1]
co = even(np.vstack([co, co[:1]]), 49)[:-1]
S_ = np.linspace(0, 1, 13)
foot_ = A([(406 - 316.5) * .00271, 1.2289 - (79 - 44.5) * .00269]) - mc          # the cone's tip lies over the stalk's end
dome = np.stack([tilt(lerp(co, foot_, .80 * t), np.full(len(co), -.008 - .056 * t ** .92)) for t in S_], 0)
dome = np.concatenate([dome, dome[:, :1]], 1)
H.put("bar", "black", face(grid(dome), (0, .1, -1)), mirror=True)
tip_ = dome[-1][:-1]
H.put("bar", "black", plate(sg.Polygon(tip_[:, :2]).buffer(0), lambda q, h: np.c_[q, tip_[:, 2].mean() - np.reshape(h, -1)], .0030, .0014, 2, .02), mirror=True)
foot = A([.1870, 1.0210, -.2450])
H.put("bar", "black", lathe(foot, foot + [0, .1, 0], [(-.014, .0165), (.016, .0165), (.0175, .0125), (.0290, .0120), (.0300, .0055)], 18), mirror=True)
H.put("bar", "black", tube(line(foot + [0, .026, 0], [.1870, 1.0790, -.2460], [.1890, 1.0870, -.2465], [.1950, 1.0945, -.2475], [.2380, 1.1330, -.2570], n=24), .0052, 9), mirror=True)

# ---------------------------------------------------------------- mudguard, which rides with the wheel: its crown, its lower edge and two lines between
rail = lambda ts, P, n=241: PchipInterpolator(ts, P)(np.linspace(0, 1, n))
at = lambda *rows: side(A(rows, float)[:, :2], A(rows, float)[:, 2])
ts = [0, .10, .22, .34, .47, .62, .78, .92, 1]
crown = rail(ts, side(((2540, 1092), (2590, 1072), (2660, 1062), (2730, 1071), (2810, 1090), (2900, 1118), (3010, 1165), (3120, 1222), (3191, 1262))))
edge = rail(ts, at((2566, 1330, .114), (2596, 1348, .118), (2652, 1358, .123), (2704, 1348, .124), (2716, 1296, .121), (2762, 1248, .112), (2900, 1231, .088), (3080, 1244, .046), (3190, 1264, .004)))
mid_ = lambda k, b, up: np.c_[np.maximum(edge[:, 0] * k, .0002), lerp(crown, edge, b)[:, 1:]] + A([0, up, 0]) * np.sin(np.pi * np.linspace(.08, .98, 241))[:, None]
GUARD = Skin(loft([crown, mid_(.40, .070, 0), mid_(.72, .215, -.002), mid_(.93, .50, 0), edge], [0, .26, .50, .74, 1], knots=(np.r_[0, .06, .12, .19, .26, .33, .40, .47, .56, .66, .78, .89, 1], np.r_[0, .12, .24, .36, .48, .60, .73, .87, 1]), middle=True, fine=(260, 130), spline="round"), CAMS)
ridge = even(panels.curve(GUARD.seen("cat", PIX((1115, 1475), (1200, 1488), (1300, 1510), (1400, 1545), (1470, 1580))), 70, .006), 70, False)
GUARD = Skin(Creased(GUARD.S, [dict(line=ridge, high=np.interp(np.linspace(0, 1, 70), [0, .25, .85, 1], [.0005, .0030, .0030, 0]), wide=(.026, .030), sharp=.004)]), CAMS)
whole = sg.box(0, 0, GUARD.F.pu[-1], GUARD.F.pv[-1])
H.put("fork", "paint", GUARD.cut(whole, gap=0.0, radius=.0014, depth=.004, middle=True, cell=.008, step=.005, along=(ridge,)), mirror=True)
v, n, f = GUARD.cut(whole, gap=.006, radius=.0005, depth=.0005, middle=True, cell=.02, step=.012, inset=.0056)
H.put("fork", "black", (v, -n, f[:, ::-1]), mirror=True)
# Behind the wheel hangs its black rear half.
ang = np.radians(np.linspace(112, 342, 40))          # from the top of the wheel round its back, 180 degrees being straight behind
back_dir = lambda a: np.c_[0 * a, np.sin(a), -np.cos(a)]
turn_ = np.radians(np.linspace(100, 196.6, 34))
rad = np.interp(np.degrees(turn_), [100, 150, 180, 196.6], [.302, .306, .322, .3385])
half = np.interp(np.degrees(turn_), [100, 165, 182, 192, 196.6], [.062, .060, .046, .022, .004])
mid = AXLE + back_dir(turn_) * rad[:, None]
xs = np.linspace(-1, 1, 13)
sheet_ = np.stack([mid + np.c_[half * s, 0 * half, 0 * half] - back_dir(turn_) * (half * .42 * abs(s) ** 2.6)[:, None] for s in xs], 1)
v, n, f = face(grid(sheet_), (0, .5, 3))
H.put("fork", "mat", (v, n, f))
v, n, f = face(grid(sheet_ - back_dir(turn_)[:, None] * .0030), (0, .5, 3))
H.put("fork", "black", (v, -n, f[:, ::-1]))

# ---------------------------------------------------------------- fork
along = lambda y, x=.0830: A([x, y, leg_[0, 2] + (y - leg_[0, 1]) * np.tan(RAKE)])
P = np.stack([along(y) for y in (.2560, .2640, .3000, .3600, .4300, .4900, .5150)])
sec = np.stack([oval(a_, b_, 18, p_) for a_, b_, p_ in ((.0130, .0140, 2.6), (.0155, .0175, 2.6), (.0165, .0180, 2.4), (.0165, .0170, 2.1), (.0165, .0170, 2.0), (.0175, .0180, 2.0), (.0180, .0185, 2.0))])
H.put("fork", "frame", bar(P, sec, up=(0, 0, 1)), mirror=True)
eye_ = sg.Point(AXLE[2], AXLE[1]).buffer(.0165, 12).union(sg.LineString([(AXLE[2], AXLE[1]), (along(.279)[2], .279)]).buffer(.0150))
H.put("fork", "frame", plate(panels.big(eye_), lambda q, h: np.c_[.0900 + np.reshape(h, -1), q[:, 1], q[:, 0]], .0150, .0020, 2, .02), mirror=True)
H.put("fork", "metal", bolt([.0935, *AXLE[1:]], [1, 0, 0], .0110, .009), lathe([.0900, *AXLE[1:]], [.10, *AXLE[1:]], [(0, .0150), (.0035, .0150), (.0040, .010)], 20), mirror=True)
H.put("fork", "metal", tube([[-.090, *AXLE[1:]], [.090, *AXLE[1:]]], .0070, 10))
H.put("fork", "chrome", tube([along(.50), along(.570)], .0130, 14), mirror=True)
on_axis = lambda y: AT + UP * ((y - AT[1]) / UP[1])
H.put("bar", "frame", tube([on_axis(.600), on_axis(.850)], .018, 14), bar(np.stack([along(.600) * [k, 1, 1] for k in (-1.2, -.6, 0, .6, 1.2)]), oval(.026, .012, 12, 3.5), up=(0, 1, 0)))

# ---------------------------------------------------------------- the wire wheel: hub with its drum, 36 spokes, steel rim
wheel_at = lambda m, x=0.0, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + AXLE + [x, 0, 0], m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
RIM_R = json.loads((MEASURED / "marks.json").read_text())["rim"]


def rim_section(w, R_=RIM_R):
    """A steel rim, w metres to the outside of its flange: the well with the nipples, a bead seat on each side and the rolled edge."""
    out = [(R_ - .0190, 0), (R_ - .0185, .007), (R_ - .0120, w - .0100), (R_ - .0080, w - .0050), (R_ - .0010, w - .0035), (R_, w - .0010), (R_ - .0020, w), (R_ - .0085, w - .0012), (R_ - .0140, w - .0068), (R_ - .0205, .0085), (R_ - .0215, 0)]
    return out + [(r_, -x_) for r_, x_ in out[-2:0:-1]]


def hub(put, part, place, half, disc=.0755, drum=.0700, right=True):
    """An alloy hub with a flange for the spokes on each side."""
    put(part, "hub", place(turned([(.016, half), (.050, half), (.053, half - .0035), (disc - .003, half - .0035), (disc, half - .006), (disc, half - .0115), (drum, half - .015), (drum - .002, 0), (drum, -half + .015), (disc, -half + .0115), (disc, -half + .006), (disc - .003, -half + .0035), (.053, -half + .0035), (.050, -half), (.016, -half)], 64)))
    for s_ in (1, -1):
        for k_ in range(18):
            a_ = 2 * np.pi * k_ / 18 + (np.pi / 18 if s_ < 0 else 0)
            put(part, "metal", place(bolt([s_ * (half - .0040), .0690 * np.cos(a_), .0690 * np.sin(a_)], [s_, 0, 0], .0024, .0020, 5)))


H.put("wheel-f", "rim", wheel_at(turned(rim_section(.0215))))
hub(H.put, "wheel-f", wheel_at, .0460)
wires, ends = laced(.0690, RIM_R - .0200, .0400, 36, 2)
H.put("wheel-f", "spoke", wheel_at(wires))
H.put("wheel-f", "spoke", wheel_at(ends))
H.put("wheel-f", "rubber", wheel_at(tyre(70, 90, 17, .043, OD=2 * RF, around=108)))
CUTS = [[(.05, .00), (.24, .20), (.42, .28)], [(-.05, .50), (-.24, .70), (-.42, .78)], [(.40, .60), (.62, .74), (.92, .80)], [(-.40, 1.10), (-.62, 1.24), (-.92, 1.30)]]
H.put("wheel-f", "groove", wheel_at(grooves(70, 90, 17, CUTS, 40, OD=2 * RF, wide=.0036, turn=-1)))
VALVE = AXLE + [0, *(A([-np.cos(.42), np.sin(.42)]) * (RIM_R - .018))]
H.put("wheel-f", "black", tube([VALVE, VALVE + (AXLE - VALVE) * .15], [.0040, .0034], 7))
# On the left the brake plate with its lever and two cables.
plate_x = -.0500
H.put("fork", "hub", lathe([-.0440, *AXLE[1:]], [-.0600, *AXLE[1:]], [(0, .0640), (.0050, .0640), (.0100, .0560), (.0140, .0300), (.0150, .0140), (.0150, .0001)], 40))
o_c = AXLE + A([0, .0060, -.0440])
H.put("fork", "metal", plate(sg.LineString([(o_c[2], o_c[1]), (o_c[2] - .006, o_c[1] - .070)]).buffer(.0065), lambda q, h: np.c_[-.0660 - np.reshape(h, -1), q[:, 1], q[:, 0]], .0040, .0008, 1), lathe([-.0560, *o_c[1:]], [-.0720, *o_c[1:]], [(0, .0085), (.0150, .0085), (.0160, .0060)], 14), bolt([-.0700, o_c[1] - .070, o_c[2] - .006], [-1, 0, 0], .0070, .006))
low_ = A([-.0680, o_c[1] - .070, o_c[2] - .006])
H.put("fork", "metal", tube([low_, low_ + [0, .004, .060]], .0024, 6))
H.put("fork", "black", tube(line(low_ + [0, .004, .050], low_ + [.004, .006, .110], [-.060, .245, -.440], [-.055, .330, -.385], [-.050, .450, -.375], [-.045, .560, -.360], n=34), .0042, 7), tube(line([-.060, .262, -.560], [-.060, .262, -.500], [-.056, .300, -.420], [-.050, .380, -.385], [-.040, .500, -.372], [-.035, .600, -.350], n=34), .0042, 7))

if __name__ == "__main__":
    import pickle
    pickle.dump(dict(H), open(WORK / "head.pkl", "wb"))
    trail = float(AXLE[2] - 0) - float((AT - UP * (AT[1] / UP[1]))[2])
    json.dump(dict(at=AT.tolist(), up=UP.tolist(), axle=AXLE.tolist(), bar=lerp(IN, END, .20).tolist(), grip=END.tolist()), open(WORK / "axis.json", "w"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    print("axis through", AT.round(4), "rake", round(np.degrees(RAKE), 1), "trail", round(trail, 4))
    for v in asked("side", "cat", "t0"): sketch(H, v, WORK / f"h_{v}.jpg", crop=CROP.get(v))
