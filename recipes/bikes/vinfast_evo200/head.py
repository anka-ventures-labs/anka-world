"""What turns with the bar: the painted cowl, headlamp, dash, grips, levers, mirrors, and below it mudguard, fork and front wheel."""
from kit import *
import shapely
import shapely.geometry as sg
from shapely import affinity

from vehicles import wheels
from vehicles.shapes import even, face, grid, join, lerp, mirror as twin, nrm, oval
from vehicles.twowheel import (Skin, ball, bar, bolt, grooves, lathe, limb, loft, melt, parts_by, plate, skinned, spring, steering, tube, tyre, walk)

H = Heap()
PIX = lambda *p: A(p, float)
line = lambda *P, n=300: even(np.vstack([np.atleast_2d(p) for p in P]), n, False)

# ---------------------------------------------------------------- the axis everything here turns about
LEG = side(PIX((2790, 1700), (2965, 2065)), 0.083)
# Its slant is that of the legs. How far it lies behind them cannot be seen: 40 mm is usual, and gives 66 mm of trail.
UP = nrm(LEG[0] - LEG[1])
AT = LEG[0] * [0, 1, 1] + UP * ((0.89 - LEG[0, 1]) / UP[1]) + nrm(np.cross([-1, 0, 0], UP)) * -0.040
AXIS = steering(LEG[0], LEG[1], AT, [0, .2334, -.64], .2334)

# ---------------------------------------------------------------- cowl
RING = A([0, 1.0408, -0.357])
pod = limb([[0, 1.041, -.352], [0, 1.0435, -.30], [0, 1.044, -.25], [0, 1.036, -.17]], [(.0768, .0772), (.0785, .0785), (.084, .078), (.082, .060)], 2.2)
wing = limb([[.0, 1.030, -.235], [.09, 1.030, -.235], [.155, 1.021, -.232], [.20, 1.012, -.230]], [(.06, .055), (.055, .050), (.050, .042), (.048, .038)], 2.8, up=(0, 1, 0.12))
neck = limb([[0, 1.00, -.232], [0, .95, -.250], [0, .905, -.268], [0, .888, -.275]], [(.056, .064), (.057, .058), (.060, .054), (.061, .054)], 3.0, up=(0, -.35, .93))
both_wings = lambda p: wing(np.abs(p) * [1, 0, 0] + p * [0, 1, 1])
flesh = melt([pod, both_wings, neck], 0.013)
JOINT = side(PIX((2203, 940), (2380, 845)))
joint = nrm(np.cross([1, 0, 0], JOINT[1] - JOINT[0]))
joint = joint if joint[1] > 0 else -joint
# The back slants down from the crown to the rider, and the dash lies in the slant.
SLOPE = side(PIX((2300, 482), (2160, 612)))
slant = nrm(np.cross([1, 0, 0], SLOPE[1] - SLOPE[0]))
slant = slant if slant[1] > 0 else -slant
soft_max = lambda a, b, k: -(np.minimum(-a, -b) - k * np.log1p(np.exp(-np.abs(a - b) / k)))


def cowl(p):
    d = soft_max(flesh(p), (p - SLOPE[0]) @ slant - 0.05 * np.maximum(np.abs(p[..., 0]) - 0.07, 0), 0.006)
    # Cut where it turns on the frame, at its ends, and at the lamp's ring, each with a rounded edge.
    d = soft_max(d, -((p - JOINT[0]) @ joint), .0016)
    d = soft_max(d, np.abs(p[..., 0]) - 0.198 + 0.25 * (1.02 - p[..., 1]), .0022)
    return soft_max(d, -(p[..., 2] + 0.352), .0012)


CELL = float(os.environ.get("CELL", 0.0042))
mesh = skinned(cowl, [0, .84, -.37], [.215, 1.14, -.11], CELL)
v, n, f_ = mesh
H.put("bar", "paint", mesh)

# ---------------------------------------------------------------- headlamp
turned = lambda prof, k=64: lathe(RING, RING + [0, 0, -1], prof, k)
H.put("bar", "chrome", turned([(-.003, .0772), (.001, .0790), (.004, .0793), (.012, .0772), (.0185, .0735), (.0205, .0712), (.0205, .0690), (.017, .0672), (.012, .0668)]))
H.put("bar", "gloss", turned([(.013, .0672), (.0165, .0655), (.0165, .0600), (.012, .0560), (.009, .0500), (.009, .0484)], 48), turned([(.009, .0356), (.005, .0330), (.002, .0260), (-.002, .0001)], 40))
H.put("bar", "drl", turned([(.009, .0486), (.0115, .0480), (.0125, .0420), (.0115, .0362), (.009, .0354)], 48))
eye = sg.box(-.0085, -.0065, .0085, .0065).buffer(.0065, quad_segs=6)
H.put("bar", "beam", plate(eye, lambda q, h: RING + np.c_[-q[:, 0], q[:, 1], -(np.reshape(h, -1) + .009 - 6 * (q**2).sum(1) * .12)], .010, .002, 2, .006))
H.put("bar", "metal", plate(eye.buffer(.0035).difference(eye), lambda q, h: RING + np.c_[-q[:, 0], q[:, 1], -(np.reshape(h, -1) + .007)], .008, .0008, 1))
dome = np.linspace(0, 1, 10)
H.put("bar", "lens", turned([(.0165 + .024 * np.sqrt(max(1 - r**2, 0)) - .0, max(.0665 * r, .0001)) for r in dome[::-1]], 48))

# ---------------------------------------------------------------- dash, in the slant
ox, oy = A([1.0, 0, 0]), nrm(SLOPE[0] - SLOPE[1])
C = lerp(SLOPE[0], SLOPE[1], 0.47)
on_dash = lambda up: (lambda q, h: C + q[:, :1] * ox + q[:, 1:2] * oy + (np.reshape(h, (-1, 1)) + up - 1.2 * q[:, :1] ** 2) * slant)
glass = sg.Polygon([(-.066, .024), (-.045, .036), (0, .043), (.045, .036), (.066, .024), (.069, .012), (.036, -.040), (.028, -.045), (-.028, -.045), (-.036, -.040), (-.069, .012)]).buffer(-.004).buffer(.006)
H.put("bar", "chrome", plate(glass.buffer(.0055), on_dash(.0055), .012, .0022, 3, .01))
H.put("bar", "gloss", plate(glass, on_dash(.0062), .003, .0008, 1, .01))
H.put("bar", "screen", plate(sg.Polygon([(-.046, .016), (0, .024), (.046, .016), (.030, -.028), (-.030, -.028)]).buffer(.003), on_dash(.0082), .0022, .0004, 1, .012))

# ---------------------------------------------------------------- bar ends, right side; the left is their mirror image
END = MARK["gripR"]
IN = END + nrm(A([.185, 1.0255, -.206]) - END) * 0.150
g_ = lambda *rows: lathe(IN, END, rows, 20)
L = np.linalg.norm(END - IN)
H.put("bar", "rubber", g_((.028, .0175), (.030, .0195), (.036, .0195), (.038, .0170), (.060, .0168), (.062, .0158), (L - .018, .0162), (L - .016, .0190), (L - .011, .0190), (L - .009, .0165)), mirror=True)
H.put("bar", "black", g_((L - .012, .0170), (L - .002, .0172), (L + .002, .0150), (L + .003, .0001)), g_((-.02, .013), (.028, .013), (.029, .021), (.012, .022), (.010, .013)), mirror=True)
box = melt([limb([[.178, 1.028, -.190], [.2095, 1.026, -.192]], [(.028, .028), (.026, .026)], 3.2, up=(0, 1, 0)), limb([[.181, .999, -.197], [.206, .998, -.198]], [(.021, .019), (.020, .018)], 4, up=(0, 1, 0))], .008)
ends = lambda p: np.maximum(np.maximum(box(p), p[..., 0] - .2085), .177 - p[..., 0] + 0)
v, n, f_ = skinned(ends, [.17, .955, -.245], [.22, 1.075, -.14], CELL, half=False)
H.put("bar", "metal", (v, n, f_), mirror=True)
for y, z, w, h in ((1.044, -.1705, .013, .008), (1.022, -.1645, .019, .008), (.998, -.1755, .015, .007)):
    way = nrm(A([.25, .25 if y > 1.04 else 0, 1]))
    at = A([.193, y, z])
    H.put("bar", "black", plate(sg.box(-w / 2, -h / 2, w / 2, h / 2).buffer(.002), lambda q, t: at + np.c_[q, np.zeros(len(q))] + (np.reshape(t, (-1, 1)) + .004) * way, .012, .001, 1), mirror=True)

# Brake lever: root, a bow outwards, and the ball.
ball_at = MARK["leverR"]
bow = line([.186, 1.013, -.272], [.215, 1.012, -.292], [.255, 1.006, -.294], [.295, .999, -.284], ball_at, n=16)
r = np.interp(np.linspace(0, 1, 16), [0, .2, .8, 1], [.0085, .0075, .0052, .0048])
H.put("bar", "metal", bar(bow, oval(1, 1, 8)[None] * np.stack([r * .72, r], 1)[:, None, :], up=(0, 1, 0)), lathe(ball_at - [.0095, 0, 0], ball_at + [.0095, 0, 0], [(0, .0002), (.0014, .0050), (.005, .0085), (.0095, .0095), (.014, .0085), (.0176, .0050), (.019, .0002)], 12), mirror=True)
pocket = sg.Polygon([(-.232, 1.048), (-.262, 1.041), (-.318, 1.027), (-.322, 1.018), (-.313, 1.003), (-.262, .996), (-.245, .985), (-.21, .985), (-.20, 1.0), (-.205, 1.045)])
H.put("bar", "black", plate(pocket.buffer(.002), lambda q, h: np.c_[.1905 + np.reshape(h, -1) + (q[:, 1] - 1.02) * .25 - .22 * np.maximum(-q[:, 0] - .262, 0), q[:, 1], q[:, 0]], .012, .002, 2, .012), mirror=True)

# Mirrors: a boot, a bent stalk, a dish with its glass towards the rider.
foot, top_ = A([.156, 1.056, -.2615]), MARK["bootR"]
way = nrm(top_ - foot)
H.put("bar", "black", lathe(foot, top_, [(-.004, .0168), (.002, .0168), (.020, .0145), (.040, .0100), (.0425, .0060)], 16), mirror=True)
bend, attach = pair(right=(2293, 490), quarter=(1239, 228)), pair(right=(2272, 335), quarter=(1390, 118))
H.put("bar", "black", tube(line(top_ - way * .01, top_ + way * .006, bend + [.004, .002, 0], bend + nrm(attach - bend) * .016, attach, attach + nrm(attach - bend) * .012, n=22), .0047, 8), mirror=True)
# The picture's two mirrors are not each other's image: 15 mm. Theirs is the middle.
M = pair(right=(2225, 281), quarter=(1437, 91)) + [.006, 0, 0]
out_ = nrm(A([-.20, .10, 1.0]))
R = .0535
H.put("bar", "black", lathe(M, M + out_, [(-.040, .0002), (-.0385, .012), (-.030, .027), (-.016, .045), (-.004, .0532), (.002, .0538), (.004, .0530), (.004, .0505), (.002, .0500)], 40), mirror=True)
H.put("bar", "mirror", lathe(M, M + out_, [(.0022, .0503), (.0026, .025), (.0028, .0001)], 32), mirror=True)
for at, w in ((MARK["cowl_screwR"], [.85, -.1, .45]), ([.128, .990, -.193], [.1, -.35, 1])): H.put("bar", "black", bolt(at, w, .0058, .002, 10), mirror=True)
# The seam between the cowl's halves, a dark thread in the paint.
seam = side(PIX((2213, 750), (2222, 780), (2237, 815), (2256, 855), (2276, 904)), .06)
seam[:, 0] = np.interp(seam[:, 1], [.88, .97], [.0615, .0595])


def onto(field, P, rounds=12):
    """Places near a surface of `field`, moved onto it."""
    P = np.array(P, float)
    for _ in range(rounds):
        g = np.stack([field(P + d) - field(P - d) for d in np.eye(3) * 5e-4], 1) / 1e-3
        P -= field(P)[:, None] / np.maximum((g**2).sum(1, keepdims=True), 1e-3) * g
    return P, nrm(g)


q, way = onto(flesh, even(seam, 30))
H.put("bar", "black", face(grid(np.stack([q + np.cross(way, nrm(np.gradient(q, axis=0))) * s + way * .0006 for s in (-.0007, .0007)], 1)), (1, 1, -.2)), mirror=True)

# ---------------------------------------------------------------- mudguard, which rides with the wheel
px = lambda *p: A(p, float)
top = np.vstack([side(px((2745, 1470), (2826, 1478), (2900, 1481), (3000, 1513), (3100, 1555), (3205, 1605), (3238, 1640), (3262, 1666)))])
crease = side(px((2712, 1608), (2745, 1578), (2790, 1560), (2870, 1546), (3000, 1551), (3100, 1577), (3200, 1617), (3238, 1645), (3262, 1667)), A([.1255, .1265, .1258, .118, .096, .073, .051, .044, .040]))
edge = side(px((2764, 1746), (2870, 1716), (2960, 1680), (3050, 1662), (3150, 1662), (3225, 1666), (3258, 1668)), A([.129, .1235, .111, .094, .070, .052, .0445]))
crown = lerp(top[0], crease[0], .5)
at = [0, .3, .6, .85, 1]
z_ = lambda *z: [(t, None) for t in z]
rails = []
for P, q in ((top, (0, (2900, 1481), (3050, 1534), (3205, 1605), 1)), (crease, (0, (2870, 1546), (3000, 1551), (3200, 1617), 1)), (edge, (0, (2870, 1716), (3010, 1668), (3200, 1665), 1))):
    x = {0: 0, 1: 1}
    rails.append(walk(even(P, 300), [(t, a if np.ndim(a) == 0 else P[np.abs(A([CAMS["right"].project(P)[0][:, 0]]).T - a[0]).argmin()] if False else side([a], np.interp(a[0], CAMS["right"].project(P)[0][:, 0], P[:, 0]))[0]) for t, a in zip(at, q)]))
# Its lip is level, and a little rounded seen from above.
rails[0][-1] = rails[1][-1] * [0, 1, 1] + [0, .001, -.005]
rails[0][-14:] = lerp(rails[0][-14], rails[0][-1], np.linspace(0, 1, 14)[:, None])
round_ = lambda t, h: np.c_[rails[1][:, 0] * t, rails[1][:, 1] + (rails[0][:, 1] - rails[1][:, 1]) * h, rails[0][:, 2] + (rails[1][:, 2] - rails[0][:, 2]) * (1 - h)]
GUARD = Skin(loft([rails[0], round_(.48, .87), round_(.84, .43), rails[1], lerp(rails[1], rails[2], .5) + [.0030, 0, 0], rails[2]], [0, .28, .52, .66, .84, 1], knots=(np.r_[0, .15, .3, .45, .6, .75, .85, .92, .97, 1], np.r_[0, .2, .4, .52, .60, .66, .72, .82, 1]), middle=True))
whole = sg.box(0, 0, GUARD.F.pu[-1], GUARD.F.pv[-1])
v, n, f_ = GUARD.cut(whole, gap=0.0, radius=.0018, depth=.006, middle=True, cell=.012, step=.008)
H.put("fork", "paint", (v, n, f_), mirror=True)
v, n, f_ = GUARD.cut(whole, gap=0.009, radius=.0005, depth=.0005, middle=True, cell=.03, step=.02, inset=.0035)
H.put("fork", "black", (v, -n, f_[:, ::-1]), mirror=True)
# Behind the wheel hangs a painted flap with sides.
back = side(px((2745, 1520), (2738, 1640), (2722, 1757), (2560, 1849)), .0)
wall = sg.Polygon(side(px((2690, 1560), (2716, 1600), (2718, 1757), (2560, 1849), (2560, 1800), (2640, 1640)), .066)[:, [2, 1]])
H.put("fork", "paint", plate(wall.buffer(-.002), lambda q, h: np.c_[.068 + np.reshape(h, -1), q[:, 1], q[:, 0]], .003, .001, 1), mirror=True)
H.put("fork", "paint", face(grid(np.stack([side(px((2690, 1562), (2640, 1642), (2560, 1800), (2560, 1849)), .067) * [s, 1, 1] for s in (-1, -.5, 0, .5, 1)], 1)), (0, .3, -2)))

# ---------------------------------------------------------------- fork
foot, head_ = LEG[1] * [0, 1, 1] + [.0865, 0, 0], LEG[1] * [0, 1, 1] + [.0785, 0, 0] + UP * .262
s_ = lambda t: lerp(foot, head_, t)
P = np.stack([s_(t) for t in (-.045, -.02, .06, .30, .66, .80, .84, .90, 1.0)])
sec = np.stack([oval(a, b, 14, p) for a, b, p in ((.010, .010, 2), (.0135, .0165, 2.4), (.0145, .0185, 2.8), (.0140, .0165, 3), (.0145, .0165, 3), (.0155, .0185, 2.6), (.0175, .0200, 2), (.0175, .0200, 2), (.0175, .0200, 2))])
H.put("fork", "alloy", bar(P, sec, up=(0, 0, 1)), mirror=True)
H.put("fork", "metal", bolt(MARK["nutR"] - [.012, 0, 0], [1, 0, 0], .0095, .013), lathe(MARK["nutR"] - [.016, 0, 0], MARK["nutR"], [(0, .0150), (.004, .0150), (.0045, .009)], 18), mirror=True)
H.put("fork", "metal", tube([[-.085, .2334, -.64], [.085, .2334, -.64]], .0085, 10))
up_ = lambda x, y: AT * [0, 1, 1] + UP * ((y - AT[1]) / UP[1]) + [x, 0, 0]
H.put("bar", "black", tube([up_(0, .66), up_(0, .885)], .017, 12))
stanchion = lambda t: head_ + UP * t
H.put("fork", "black", tube([stanchion(-.02), stanchion(.12)], .0130, 12), mirror=True)
H.put("bar", "black", bar(np.stack([stanchion(.10) * [x, 1, 1] for x in (-1.15, -.5, 0, .5, 1.15)]) + [0, 0, .012], oval(.030, .014, 12, 3.5), up=(0, 1, 0)))

# ---------------------------------------------------------------- brake, on the left leg
HUB = A([0, .2334, -.64])
wheel_at = lambda m, x=0.0, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + HUB + [x, 0, 0], m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
cal = melt([limb([[-.082, .262, -.566], [-.082, .232, -.558], [-.082, .200, -.566]], [(.020, .024), (.023, .026), (.018, .022)], 3.2, up=(0, 0, 1)), limb([[-.098, .236, -.562], [-.110, .236, -.562]], [(.021, .021), (.018, .018)], 2)], .006)
H.put("fork", "black", skinned(cal, [-.125, .16, -.61], [-.05, .30, -.52], .005, half=False))
for y, z, r_ in ((.272, -.598, .0075), (.216, -.612, .0075), (.226, -.522, .006)): H.put("fork", "metal", bolt([-.100, y, z], [-1, 0, 0], r_, .006))
hose = line([-.090, .262, -.535], [-.092, .30, -.522], [-.088, .36, -.515], [-.080, .41, -.50], [-.070, .48, -.455], [-.045, .60, -.39], n=26)
H.put("fork", "black", tube(hose, .0052, 7))

# ---------------------------------------------------------------- front wheel
def ring_(prof, k=72, inward=True): return wheels.orient(wheels.lathe(prof, k), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]] * (-1 if inward else 1))


def rim_profile(w=.0285, R=.1525):
    half = [(R + .002, w + .001), (R - .001, w + .0025), (R - .0045, w + .001), (R - .008, w - .005), (R - .0125, w - .009), (R - .0165, w - .018), (R - .0175, 0)]
    return half + [(r, -x) for r, x in half[-2::-1]]


def spokes():
    """One of five, traced from the right side picture, along the way from the hub to the rim."""
    trunk = sg.Polygon([(.030, -.035), (.047, -.034), (.060, -.0225), (.094, -.0225), (.1375, -.049), (.1395, -.036), (.1395, -.0235), (.1065, 0), (.1395, .0235), (.1395, .036), (.1375, .049), (.094, .0225), (.060, .0225), (.047, .034), (.030, .035)])
    slots = [sg.LineString([(.064, s * .0118), (.090, s * .0118)]).buffer(.0036) for s in (-1, 1)]
    return trunk.difference(shapely.unary_union(slots))


def star(n=5, first=0.0):
    one = spokes()
    all_ = [affinity.rotate(one, first + 360 / n * k, origin=(0, 0)) for k in range(n)] + [sg.Point(0, 0).buffer(.050, 32), sg.Point(0, 0).buffer(.1405, 72).difference(sg.Point(0, 0).buffer(.1355, 72))]
    return shapely.unary_union(all_).buffer(-.0012).buffer(.0026).buffer(-.0014).difference(sg.Point(0, 0).buffer(.022, 24))


S5 = star()
inside = wheels.inside_by(S5)
rise = lambda q: np.interp(np.hypot(*q.T), [.02, .045, .06, .10, .14], [.034, .033, .022, .019, .017]) - .004 * np.exp(-np.maximum(inside(q), 0) / .003)
for flip in (False, True): H.put("wheel-f", "rim", wheel_at(wheels.relief(S5, rise, cell=.010, step=.008, wall=.016, draft=.06), 0, flip))
H.put("wheel-f", "rim", wheel_at(ring_(rim_profile())), wheel_at(ring_([(.050, .032), (.0505, -.032)], 40, False)))
H.put("wheel-f", "metal", wheel_at(ring_([(.030, .036), (.022, .037), (.013, .037), (.012, .034)], 28, False)))
H.put("wheel-f", "rubber", wheel_at(tyre(90, 90, 12, .057, around=88)))
CUTS = [[(.12, .02), (.38, .20), (.60, .26)], [(-.12, .52), (-.38, .70), (-.60, .76)], [(.66, .42), (.90, .55)], [(-.66, .92), (-.90, 1.05)], [(-.05, .30), (.08, .55), (-.05, .80)]]
H.put("wheel-f", "groove", wheel_at(grooves(90, 90, 12, CUTS, 20)))
dx = -.0585
disc_ = sg.Point(0, 0).buffer(.089, 48).difference(sg.Point(0, 0).buffer(.052, 32))
H.put("wheel-f", "disc", (lambda m: m)(plate(disc_, lambda q, h: HUB + np.c_[dx - np.reshape(h, -1), q[:, 0], q[:, 1]], .0038, .0006, 1)), plate(disc_, lambda q, h: HUB + np.c_[dx + .0038 + np.reshape(h, -1), q[:, 0], q[:, 1]], .0001, 0, 1))
dots = []
for k in range(10):
    for j, r in enumerate((.081, .073, .065)):
        a = 2 * np.pi * k / 10 + j * .16
        c = A([np.cos(a), np.sin(a)]) * r
        for s, x in ((-1, dx - .0003), (1, dx + .0042)): dots.append(face(plate(sg.Point(*c).buffer(.0036, 3), lambda q, h: HUB + np.c_[np.full(len(q), x), q[:, 0], q[:, 1]], .00001, 0, 1), (s * 9, .23, -.64)))
H.put("wheel-f", "groove", *dots)
hold = shapely.unary_union([sg.Point(0, 0).buffer(.040, 24)] + [affinity.rotate(sg.box(.03, -.010, .058, .010), 72 * k, origin=(0, 0)) for k in range(5)]).difference(sg.Point(0, 0).buffer(.022, 20))
H.put("wheel-f", "rim", plate(hold.buffer(.003), lambda q, h: HUB + np.c_[dx - .001 - np.reshape(h, -1), q[:, 0], q[:, 1]], .012, .0015, 1))
for k in range(5):
    a = 2 * np.pi * k / 5
    H.put("wheel-f", "metal", bolt(HUB + [dx - .002, np.cos(a) * .046, np.sin(a) * .046], [-1, 0, 0], .0068, .005))

if __name__ == "__main__":
    import pickle
    pickle.dump(dict(H), open(WORK / "head.pkl", "wb"))
    json.dump(dict(at=AT.tolist(), up=UP.tolist(), rake=AXIS[2], trail=AXIS[3], grip=END.tolist(), bar=IN.tolist()), open(WORK / "axis.json", "w"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    print("axis through", AXIS[0].round(4), "up", AXIS[1].round(4), "rake", round(float(np.degrees(AXIS[2])), 1), "trail", round(AXIS[3], 4), "cowl", len(mesh[2]))
    box = dict(right=(2050, 100, 3450, 2500), quarter=(560, 0, 1560, 1760), left=(150, 100, 1450, 2400), yellow=(420, 60, 1020, 560), white=(480, 100, 1000, 500), green=(900, 150, 1350, 480), cover=(2750, 1450, 3600, 2050))
    for v in asked("right", "quarter", "left"): sketch(H, v, WORK / f"s_{v}.jpg", wide=800, crop=box.get(v))
