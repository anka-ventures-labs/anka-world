"""The inside of the VF 3: dash, screen, vents, wheel, seats, door cards and linings, in the car's own frame. README.md says what was measured and what is a guess.
Places marked "measured" come from measured/cabin_points.json or were read off the photographs laid flat with measure/flat.py."""
from kit import *
import shapely.ops as so
from scipy.interpolate import RBFInterpolator
from vehicles.cabin import Seat, across, at_z, buckle, cushion, outward, plane, plate, rounded as rr, strap, table, thread, tube
from vehicles.shapes import both, ease, even, face, grid, lerp, nrm, oval, skin, stitches
from vehicles.upholstery import curve
P0 = {k: A(v, float) for k, v in measured("cabin_points").items()}
UP, BACK = A([0, 1., 0]), A([0, 0, 1.])
FLOOR, SEATS, BENCH = .335, [[-.31, 0, .30], [.31, 0, .30]], .985
WHEEL = dict(centre=(-.318, 1.028, -.196), normal=(0, .41, .912), up=(0, 1, 0), R=.178)
EYE = [-.31, 1.255, .13]
N = 121; X = np.linspace(-.628, .628, N)
c_ = lambda *k: across(k, X)
mirrored = lambda *k: across([(-x, y, z) for x, y, z in k[::-1] if x > 0] + list(k), X)

def lay(H, finish, rows, steps, toward=(0, 1.1, 3), keep=None, part="cabin"):
    """A skin through lines across the car; keep: which stretch of x."""
    r = [q[keep] if keep is not None else q for q in rows]; H.put(part, finish, face(skin(r, steps), toward), mirror=False)

# ---------------------------------------------------------------- dash
EDGE = c_((-.62, 1.000, -.470), (-.50, .996, -.462), (-.465, .998, -.460), (-.435, 1.012, -.468), (-.40, 1.040, -.490), (-.35, 1.070, -.522), (-.28, 1.085, -.548), (-.10, 1.085, -.550), (.02, 1.078, -.538), (.12, 1.050, -.503), (.18, 1.020, -.476), (.22, 1.008, -.464), (.32, 1.007, -.461), (.50, 1.013, -.462), (.62, 1.018, -.468))  # the soft pad's lower edge, measured in two views
LIP = mirrored((0, .866, -.446), (.19, .868, -.450), (.25, .870, -.452), (.30, .876, -.456), (.35, .884, -.461), (.40, .891, -.468), (.43, .900, -.476), (.45, .916, -.482), (.463, .940, -.487), (.48, .952, -.490), (.628, .955, -.492))  # the bright line under the shelf
def dash(H, L):
    g = even(np.vstack([L["ws_low"][::-1] * [-1, 1, 1], L["ws_low"][1:]]), 300); wx = np.clip(X, -.585, .585)
    z0 = np.interp(wx, g[:, 0], g[:, 2]); y0 = np.interp(wx, g[:, 0], g[:, 1]); foot = np.c_[X * .955, y0 - .010, z0 + .020]
    ledge = np.c_[X * .975, y0 + .002, z0 + .046]
    a = EDGE + UP * .010 - BACK * .012; far = lerp(ledge, a, .16); crown = UP * .010
    lay(H, "in-low", [foot, ledge, far - UP * .003], [2, 2], (0, 3, 0)); lay(H, "in-dark", [far - UP * .003, far - UP * .006 + BACK * .004], [1], (0, 3, 0))
    lay(H, "in-dash", [far - UP * .006 + BACK * .004, far + BACK * .007, lerp(far, a, .35) + crown, lerp(far, a, .7) + crown, a + UP * .002, EDGE + UP * .001 - BACK * .002, EDGE - UP * .005, EDGE - UP * .010 - BACK * .006], [2, 6, 6, 4, 3, 2, 2], (0, 3, 1))
    # Under the pad's edge a dark step back, then the hard grey panel that runs down and out into the beam.
    g0 = EDGE - UP * .024 - BACK * .030; lay(H, "in-dark", [EDGE - UP * .010 - BACK * .006, EDGE - UP * .012 - BACK * .030, g0], [1, 1], (0, .8, 3))
    b0 = mirrored((0, .990, -.458), (.30, .991, -.458), (.50, .996, -.460), (.628, 1.000, -.466)); low = mirrored((0, .953, -.452), (.19, .953, -.452), (.30, .955, -.455), (.40, .959, -.462), (.48, .964, -.470), (.628, .968, -.476))
    b0[:, 1] = np.minimum(b0[:, 1], g0[:, 1] + .010)
    for f, k in (("in-grey", np.abs(X) < .512), ("in-low", X < -.501), ("in-low", X > .501)):   # its ends stop at the outer vents
        lay(H, f, [g0, lerp(g0, b0, .5) + UP * .001, b0, b0 - UP * .005 + BACK * .008, lerp(b0, low, .5) + BACK * .011, low + UP * .006 + BACK * .008, low + BACK * .001, low - BACK * .05 - UP * .002], [4, 4, 3, 3, 3, 2, 3], (0, 1.1, 3), k)
    # The open shelf between the beam and the lip.
    sh = np.abs(X) < .470; deep = LIP * [1, 1, 0] + A([0, .018, -.560]); deep[:, 1] = np.minimum(deep[:, 1], low[:, 1] - .012)
    lay(H, "in-grey", [low - BACK * .05 - UP * .002, np.c_[X, low[:, 1] - .006, np.full(N, -.572)], deep, LIP - BACK * .045 + UP * .004, LIP - BACK * .008 + UP * .001], [2, 3, 4, 3], (0, 1.0, 3), sh)
    lay(H, "in-cream", [LIP - BACK * .008 + UP * .001, LIP + UP * .0015 - BACK * .001, LIP + BACK * .002 - UP * .002, LIP - UP * .006 + BACK * .001], [2, 2, 1], (0, 1.1, 3), sh)
    # The dark lower half: a nose, in the middle drawn down round three knobs, towards the doors turning away over the glove box and the knee panel.
    n1 = mirrored((0, .853, -.405), (.13, .853, -.405), (.20, .848, -.408), (.30, .856, -.416), (.42, .866, -.428), (.54, .876, -.440), (.628, .884, -.450))
    n2 = mirrored((0, .845, -.395), (.14, .845, -.395), (.20, .836, -.400), (.30, .840, -.410), (.42, .850, -.424), (.54, .860, -.436), (.628, .866, -.446))
    n3 = mirrored((0, .797, -.376), (.105, .797, -.376), (.145, .812, -.386), (.19, .826, -.400), (.30, .822, -.422), (.42, .818, -.440), (.54, .814, -.452), (.628, .812, -.460))
    n4 = mirrored((0, .785, -.386), (.10, .785, -.386), (.15, .800, -.402), (.20, .800, -.425), (.30, .790, -.445), (.42, .778, -.460), (.54, .770, -.470), (.628, .766, -.476))
    n5 = mirrored((0, .778, -.440), (.10, .778, -.440), (.20, .755, -.470), (.30, .738, -.482), (.42, .728, -.492), (.54, .722, -.500), (.628, .720, -.505)); n6 = np.c_[X, np.full(N, .690), np.full(N, -.60)]
    top = np.where(sh[:, None], LIP - UP * .006 + BACK * .001, low - BACK * .004)
    lay(H, "in-low", [top, lerp(top, n1, .45) + UP * .003, n1, n2, lerp(n2, n3, .5) + BACK * .001, n3, n4, n5, n6], [3, 3, 2, 3, 3, 2, 3, 3], (0, .95, 3))
    lay(H, "in-liner", [n6, np.c_[X, np.full(N, .56), np.full(N, -.70)], np.c_[X * .92, np.full(N, .42), np.full(N, -.74)]], [3, 3], (0, .7, 3))
    H.put("cabin", "in-liner", face(grid(np.stack([np.stack([np.full(7, .640 - .02 * (z < -.7)), np.linspace(FLOOR - .01, .90, 7), np.full(7, z)], 1) for z in np.linspace(-.80, -.52, 5)])), (0, .6, -.6)))   # beside the feet, behind the panel
    # The front wheels' housings reach into the footwell: carpet over their round backs and their inner sides.
    a = np.radians(np.linspace(-4, 100, 26)); rim = lambda k, x: np.c_[np.full(26, x), .325 + k * np.sin(a), -AXLE + k * np.cos(a)]
    H.put("cabin", "in-carpet", face(skin([rim(.30, .534), rim(.440, .534), rim(.452, .538), rim(.456, .550), rim(.456, .660)], [3, 1, 1, 4]), (0, .7, 0)))
    # Seams of the glove box and of the panel over the driver's knees.
    for s in (1, -1):
        q = lambda x, t: at_x(lerp(n2, n4, t) if t <= 1 else lerp(n4, n5, t - 1), s * x) + BACK * .0005
        H.put("cabin", "in-dark", tube(even(A([q(.205, 1.6), q(.225, .55), q(.30, .33), q(.45, .33), q(.575, .36), q(.590, .8), q(.585, 1.6)]), 90, False), oval(.0011, .0008, 6), up=(0, 0, 1)), mirror=False)
        if s > 0: H.put("cabin", "in-low", plate(rr(.110, .012, .004), lambda p, h: q(.40, 1.12) + np.c_[p[:, 0], p[:, 1] * .9, np.reshape(h, -1) + .006 + p[:, 1] * .3], .012, .003, 3), mirror=False)
    return dict(low=low, beam=b0)
def at_x(line, x): return A([np.interp(x, line[:, 0], line[:, k]) for k in range(3)])

def round_(H, finish, place, c, prof, n=36, part="cabin"):
    """A turned piece on a plane: prof [(radius, height), ...] from outside to the middle."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); d = np.c_[np.cos(t), np.sin(t)]
    Q = np.stack([place(A(c) + d * r, np.full(n, h)) for r, h in prof], 1); m = grid(np.concatenate([Q, Q[:1]])); top = place(A([c], float), A([9.]))[0]; H.put(part, finish, face(m, top), mirror=False)

def screen(H):
    """Ten inches in one flat housing that stands clear of the beam. Measured: its four corners."""
    tl, tr, br, bl = (P0["s_" + k] for k in ("tl", "tr", "br", "bl")); c = (tl + tr + br + bl) / 4 * [0, 1, 1]; up = nrm((tl + tr - bl - br) * [0, 1, 1])
    at, x, y, n = plane(c, np.cross([1., 0, 0], up)); W, T = .268, float(np.linalg.norm((tl + tr - bl - br) / 2)); put = lambda f, m: H.put("cabin", f, outward(m), mirror=False)
    put("in-gloss", plate(rr(W - .004, T - .004, .007), at, .003, .0012, 3)); put("in-low", plate(rr(W, T, .009), lambda p, h: at(p, h - .0016), .014, .002, 3)); put("in-low", plate(rr(W - .05, T - .04, .02), lambda p, h: at(p * [-1, 1], -.013 - h), .008, .004, 3))
    put("in-low", tube([c - n * .012 - y * .045, c - n * .03 - y * .062, A([0, .985, -.50])], oval(.060, .016, 24, 4)))
    w = 10.1 * .0254 / np.hypot(16, 10); return dict(center=(c + n * .0004).round(4).tolist(), right=x.round(4).tolist(), up=y.round(4).tolist(), size=[round(float(16 * w), 4), round(float(10 * w), 4)])

def vents(H, L):
    put = lambda f, m, mirror=False: H.put("cabin", f, m, mirror=mirror)
    # Middle: a wide mouth under the beam, framed at its sides and below. Measured: corners of the frame and the two knobs.
    at, x, y, n = plane((0, .928, -.4445), (0, .10, .995)); sy = lambda P: [(a, b) for a, b in P] + [(-a, b) for a, b in P[::-1]]
    under = sg.box(-1, -1, 1, .026)
    mouth = sg.Polygon(sy([(.1724, .046), (.124, -.013)])).buffer(-.006).buffer(.006).intersection(under); outer = sg.Polygon(sy([(.2116, .046), (.140, -.027)])).buffer(-.008).buffer(.008).intersection(under)
    put("in-accent", plate(outer.difference(sg.Polygon(sy([(.1724, .046), (.124, -.013)])).buffer(-.006).buffer(.006)), lambda p, h: at(p, h + .006), .026, .004, 4)); put("in-dark", plate(mouth.buffer(.004), lambda p, h: at(p, h - .045), .002, 0, 1))
    wall = A(mouth.buffer(.0015).exterior.coords)[:-1]; Q = np.stack([at(wall, np.full(len(wall), h)) for h in (.0, -.046)], 1); put("in-dark", face(grid(np.concatenate([Q, Q[:1]])), at(A([[0, 0.]]), A([0.]))[0]))
    put("in-low", plate(sg.box(-.0065, -.013, .0065, .026), lambda p, h: at(p, h - .004), .03, .001, 2)); put("in-low", plate(sg.box(-.140, .0035, .140, .0065).intersection(mouth), lambda p, h: at(p, h - .006), .02, .0008, 2))
    for s in (-1, 1):
        for k in np.linspace(.020, .128, 7): put("in-low", plate(sg.box(s * k - .0008, -.013, s * k + .0008, .026).intersection(mouth), lambda p, h: at(p, h - .020), .012, .0003, 1))
        put("in-low", plate(affinity.translate(rr(.036, .010, .003), s * .0765, .005), lambda p, h: at(p, h - .001), .012, .002, 3)); round_(H, "in-knob", at, (s * .0765, .006), [(.0062, -.004), (.0062, .009), (.0045, .0115), (.0004, .012)], 20)
    # Beside the doors: upright boxes that stand proud of the dash, in a frame of their own colour.
    c = (P0["wt_r"] + P0["wb_r"]) / 2 * [0, 1, 1] + A([.5555, -.002, .002]); at, x, y, n = plane(c, (0, .22, .975)); box = rr(.094, .168, .026); hole = rr(.050, .128, .014)
    put("in-low", plate(rr(.100, .176, .030), lambda p, h: at(p, h - .012), .13, .010, 4, h=.03), True)
    put("in-accent", plate(box.difference(hole), lambda p, h: at(p, h + .010), .034, .008, 5), True)
    e = A(hole.buffer(.0008).exterior.coords)[:-1]; Q = np.stack([at(e, np.full(len(e), h)) for h in (.003, -.040)], 1); put("in-dark", face(grid(np.concatenate([Q, Q[:1]])), at(A([[0, 0.]]), A([0.]))[0]), True); put("in-dark", plate(hole.buffer(.003), lambda p, h: at(p, h - .039), .002, 0, 1), True)
    put("in-low", plate(sg.box(-.0022, -.064, .0022, .064), lambda p, h: at(p, h - .002), .022, .001, 2), True)
    for k in np.linspace(-.048, .048, 7): put("in-low", plate(sg.box(-.0255, k - .0007, .0255, k + .0007), lambda p, h: at(p, h - .020), .012, .0003, 1), True)
    put("in-low", plate(rr(.016, .034, .003), lambda p, h: at(p, h + .001), .012, .002, 3), True)
    for s in (1, -1): round_(H, "in-knob", (lambda p, h: at(p, h) * [s, 1, 1]), (0, .004), [(.0068, 0), (.0068, .012), (.005, .0145), (.0004, .015)], 20)
    return n

ICON = dict(lock=sg.box(-.003, -.0035, .003, .0008).union(sg.Point(0, .001).buffer(.0022).difference(sg.Point(0, .001).buffer(.0014))), hazard=sg.Polygon([(-.0052, -.004), (.0052, -.004), (0, .005)]).difference(sg.Polygon([(-.0035, -.0031), (.0035, -.0031), (0, .0031)])),
            window=sg.box(-.0035, -.003, .0035, .003).difference(sg.box(-.0028, -.0002, .0028, .0023)), power=sg.Point(0, 0).buffer(.0036).difference(sg.Point(0, 0).buffer(.0028)).difference(sg.box(-.001, 0, .001, .005)).union(sg.box(-.0004, .0005, .0004, .0045)))
def controls(H):
    """The row of keys with the volume knob, and the three round knobs under it. Measured: their middles and the corners of the panel."""
    put = lambda f, m: H.put("cabin", f, m, mirror=False)
    at, x, y, n = plane((0, .8685, -.4320), (0, .42, .907)); sy = lambda P: sg.Polygon([(a, b) for a, b in P] + [(-a, b) for a, b in P[::-1]])
    row = sy([(.076, .0125), (.0865, .002), (.074, -.0125)]).buffer(-.002).buffer(.002); put("in-low", plate(row.buffer(.0035), lambda p, h: at(p, h + .002), .03, .002, 3)); put("in-dark", plate(row, lambda p, h: at(p, h + .0024), .002, 0, 1))
    cut = [-.09, -.046, -.0165, .0165, .046, .09]
    for i in (0, 1, 3, 4):
        k = row.buffer(-.0008).intersection(sg.box(cut[i] + .0006, -1, cut[i + 1] - .0006, 1)).buffer(-.001).buffer(.001); put("in-gloss", plate(k, lambda p, h: at(p, h + .0052), .004, .0012, 3)); c = A(k.centroid.coords[0])
        put("in-red" if i == 3 else "in-icon", plate(affinity.translate(ICON[("window", "lock", 0, "hazard", "window")[i]], *c), lambda p, h: at(p, h + .0054), .0002, 0, 1))
    def knob(at, c, r, high, ring): round_(H, "in-low", at, c, [(r, 0), (r, high - .003), (r - .0006, high - .002)]); round_(H, "in-satin", at, c, [(r - .0004, high - .0024), (r + .0002, high - .0012), (r - .0006, high), (r - ring, high), (r - ring - .0006, high - .0010)]); round_(H, "in-gloss", at, c, [(r - ring - .0004, high - .0010), (.0004, high - .0008)])
    knob(at, (0, .0005), .0125, .013, .0018); put("in-icon", plate(affinity.translate(ICON["power"], 0, .001), lambda p, h: at(p, h + .0124), .0002, 0, 1))
    c = P0["k"] * [0, 1, 1] - A([0, .001, .008]); at, x, y, n = plane(c, (0, .36, .933)); pan = sy([(.134, .024), (.136, .013), (.110, -.024)]).buffer(-.006).buffer(.006)
    put("in-low", plate(pan, lambda p, h: at(p, h - .0060), .010, .0012, 3)); rim = A(pan.buffer(.0009).exterior.coords)[:-1]; put("in-dark", tube(at(rim, np.full(len(rim), -.0085)), oval(.0014, .0014, 6), up=(0, 0, 1), closed=True))
    for i, k in enumerate((-.0657, 0, .0657)):
        knob(at, (k, 0), .0195, .016, .0020); arc_ = lambda a, b, r=.0125, w=.0007: sg.LineString([(k + r * np.cos(t), r * np.sin(t)) for t in np.linspace(np.radians(a), np.radians(b), 20)]).buffer(w); up = lambda p, h: at(p, h + .0154)
        if i < 2: put("in-icon", plate(arc_(30, 88 if i == 0 else 150), up, .0002, 0, 1))
        if i == 0: put("in-red", plate(arc_(92, 150), up, .0002, 0, 1))
        if i == 2: [put("in-icon", plate(sg.Point(k + .0115 * np.cos(t), .0115 * np.sin(t)).buffer(.0013, 6), up, .0002, 0, 1)) for t in np.radians([-30, 30, 90, 150, 210])]
        if i == 1: put("in-icon", plate(sg.box(-.004, -.0008, .004, .0008), up, .0002, 0, 1))

def console(H):
    """Below the knobs an open shaft with a small box, a tray lined with rubber and a rounded foot; between the seats a low box with a cup and a switch. The outline is measured, the depth estimated."""
    put = lambda f, m, mirror=False: H.put("cabin", f, m, mirror=mirror)
    prof = sg.Polygon([(-.60, .775), (-.470, .775), (-.452, .700), (-.375, .560), (-.330, .520), (-.285, .505), (-.272, .480), (-.270, FLOOR - .02), (-.60, FLOOR - .02)]).buffer(-.012).buffer(.012)
    side = lambda s: lambda p, h: np.c_[(.088 + np.reshape(h, -1)) * s * np.ones(len(p)), p[:, 1], p[:, 0]]
    put("in-low", plate(prof, side(1), .012, .004, 4), True)
    z = lambda yy: np.interp(yy, [FLOOR, .480, .505, .520, .560, .700, .775], [-.274, -.274, -.290, -.332, -.377, -.454, -.472])
    bar = lambda y0, y1, d=.03: put("in-low", face(skin([np.c_[np.linspace(-.080, .080, 9), np.full(9, yy), np.full(9, z(yy) - .002 - e)] for yy, e in ((y1 + .0, d), (y1, .002), (y1 - .003, 0), ((y0 + y1) / 2, 0), (y0 + .003, 0), (y0, .002), (y0, d))], [2, 1, 3, 3, 1, 2]), (0, .7, 3)))
    bar(.705, .775), bar(.632, .646)
    w = np.linspace(-.080, .080, 9); wall = lambda P, f: put(f, face(skin([np.c_[w, np.full(9, a), np.full(9, b)] for a, b in P], 2), (0, .62, -.3)))
    wall([(.704, -.47), (.704, -.56), (.647, -.56), (.647, -.44)], "in-liner"); wall([(.631, -.44), (.631, -.555), (.500, -.545), (.487, -.52), (.487, -.345)], "in-liner")
    put("in-low", plate(rr(.036, .050, .004), lambda p, h: np.c_[.060 + p[:, 0], .6755 + p[:, 1], -.470 + p[:, 1] * -.5 + np.reshape(h, -1)], .02, .002, 2)); put("in-dark", plate(rr(.014, .006, .002), lambda p, h: np.c_[.060 + p[:, 0], .676 + p[:, 1], -.4695 + p[:, 1] * -.5 + np.reshape(h, -1)], .001, 0, 1))
    put("in-rubber", plate(sg.box(-.078, -.53, .078, -.35).buffer(-.008).buffer(.008), lambda p, h: np.c_[p[:, 0], .4905 + np.reshape(h, -1), p[:, 1]], .004, .001, 2))
    for k in np.linspace(-.060, .060, 9): put("in-rubber", plate(sg.box(k - .0018, -.515, k + .0018, -.365), lambda p, h: np.c_[p[:, 0], .4930 + np.reshape(h, -1), p[:, 1]], .003, .0010, 2))
    lip = [(.487, -.347), (.500, -.342), (.507, -.330), (.508, -.305), (.503, -.288), (.488, -.276), (.470, -.272), (FLOOR + .06, -.271), (FLOOR - .02, -.268)]; put("in-low", face(skin([np.c_[np.linspace(-.0885, .0885, 15), np.full(15, a) - .010 * np.linspace(-1, 1, 15) ** 8, np.full(15, b) - .012 * np.linspace(-1, 1, 15) ** 8] for a, b in lip], 2), (0, .7, 3)))
    # The box between the seats.
    top, b = .505, sg.box(-.062, .045, .062, .375).buffer(-.022).buffer(.022); cup = sg.Point(0, .285).buffer(.039, 20); tray = affinity.translate(rr(.062, .050, .006), 0, .115)
    fall = lambda p: -.012 * np.clip((p[:, 1] - .20) / .17, -1, 1); at = lambda p, h: np.c_[p[:, 0], top + fall(p) + np.reshape(h, -1), p[:, 1]]
    put("in-low", plate(b.difference(cup).difference(tray), at, .19, .008, 5, h=.03)); put("in-dark", plate(cup.buffer(.002), lambda p, h: at(p, h - .055), .002, 0, 1)); put("in-dark", plate(tray.buffer(.002), lambda p, h: at(p, h - .010), .002, 0, 1))
    for q, d in ((cup, .056), (tray, .011)):
        e = A(q.buffer(.0006).exterior.coords)[:-1]; Q = np.stack([at(e, np.full(len(e), -h)) for h in (.004, d)], 1); put("in-liner", face(grid(np.concatenate([Q, Q[:1]])), A([0, top, q.centroid.y])))
    put("in-gloss", plate(affinity.translate(rr(.030, .036, .010), 0, .112), lambda p, h: at(p, h + .009 + .10 * (p[:, 1] - .112)), .020, .004, 4))   # the parking brake's switch, or the mirrors': the photograph does not say

# ---------------------------------------------------------------- wheel
def wheel(H):
    """Measured in two photographs: the outline, 356 mm wide and flat below, the wing across it, the pad with its cut corners. The section is estimated."""
    c, w = A(WHEEL["centre"]), nrm(A(WHEEL["normal"])); at, x, y, w = plane(c, w); R = WHEEL["R"]; put = lambda f, *m: H.put("steer", f, *m, mirror=False)
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False); r = .0165; ring = sg.Polygon(np.c_[(R - r) * np.cos(a), (R - r) * np.sin(a)]).intersection(sg.Polygon([(-1, 1), (-1, -.05), (-.165, -.05), (-.082, -.141), (.082, -.141), (.165, -.05), (1, -.05), (1, 1)])).buffer(-.05).buffer(.05, quad_segs=24)
    L = A([ring.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 220, endpoint=False)]); L = L if sg.LinearRing(L).is_ccw else L[::-1]; b = np.clip((-L[:, 1] - .10) / .04, 0, 1)
    put("in-rimhide", tube(at(L, np.zeros(220)), np.stack([oval(r + .0015 * q, r - .0010 * q, 30, 2.4) for q in b]), up=w, closed=True))
    both_ = lambda P: sg.Polygon([(p / 1000, q / 1000) for p, q in P] + [(-p / 1000, q / 1000) for p, q in P[::-1]])
    wing = both_([(0, 30), (90, 33), (152, 33), (161, 20), (160, -28), (146, -48), (92, -66), (30, -83), (0, -86)]).buffer(-.004).buffer(.004); deep = lambda p: -.012 + .004 * (np.abs(p[:, 0]) / .16) ** 2 - .006 * np.clip((-p[:, 1] - .05) / .03, 0, 1)
    put("in-low", plate(wing, lambda p, h: at(p, deep(p) + h), .020, .006, 5, h=.012))
    pad = both_([(0, 73), (66, 73), (88, 54), (95, 34), (91, -34), (84, -44), (34, -64), (0, -72)]).buffer(-.008).buffer(.008, quad_segs=8); bow = lambda p: .016 - .010 * np.clip((np.abs(p[:, 0]) - .055) / .04, 0, 1) ** 1.6 - .012 * np.clip((p[:, 1] - .045) / .028, 0, 1) ** 1.6 - .008 * np.clip((-p[:, 1] - .03) / .04, 0, 1) ** 1.5
    put("in-dark", plate(pad.buffer(.0018), lambda p, h: at(p, bow(p) - .008 + h), .020, .001, 2, h=.012)); put("in-hub", plate(pad, lambda p, h: at(p, bow(p) + h), .020, .006, 6, h=.006))
    k = .001; v = sg.Polygon([(p * k, q * k) for p, q in [(-27, 25), (-21, 23), (-3, -12), (0, -16), (3, -12), (21, 23), (27, 25), (24, 17), (6, -19), (0, -24), (-6, -19), (-24, 17)]]); put("in-chrome", plate(v, lambda p, h: at(p, bow(p) + .0035 + h), .005, .0014, 4, h=.004))
    q = np.linspace(0, 1, 9); col = c - w * (.030 + q[:, None] * .25) - UP * q[:, None] * .012; H.put("cabin", "in-low", tube(col, np.stack([oval(lerp(.040, .066, k), lerp(.040, .054, k), 32, 2.8) for k in q]), up=(0, 1, 0)), mirror=False)
    for g in (-1, 1):   # left lamps and wipers, right the drive, whose end is a square button
        q = np.linspace(0, 1, 26); s_ = np.c_[g * lerp(.040, .196 if g < 0 else .206, q), .012 + .014 * q]; big = np.interp(q, [0, .5, .62, .96, 1], [.6, .6, 1., 1., .9]); H.put("cabin", "in-low", tube(at(s_, -.056 + .014 * q), np.stack([oval(.0150 * z, .0120 * z, 28, 4.) for z in big]), up=w), mirror=False)
        H.put("cabin", "in-satin2", plate(rr(.018, .022, .005), lambda p, h: at(np.c_[np.full(len(p), g * (.1965 if g < 0 else .2065)) + g * np.reshape(h, -1), .026 + p[:, 1]], -.042 + p[:, 0]), .006, .002, 3), mirror=False)
    return dict(pivot=c.round(4).tolist(), axis=w.round(4).tolist(), radius=R, section=r, tilt=round(float(-np.arctan2(w[1], w[2])), 4))

# ---------------------------------------------------------------- seats: cloth, dark in the middle, light along the edges, the head's rest in one piece with the back
def front():
    """Its own frame: x across, y up from the ground, -z forward. Seen: seams, colours, the cushion's front and width; the height of its top, 1.39 m, through the windscreen. The rest is a guess."""
    S = Seat(); D, G = "in-seat", "in-edge"
    P = [(.07, .575), (.16, .580), (.28, .588), (.40, .606), (.49, .624), (.540, .628), (.572, .614), (.588, .58), (.584, .53), (.572, .47)]
    place, t = cushion(P, [(0, .245), (.25, .252), (.45, .250), (.9, .238)], [(0, .150), (.4, .160), (.55, .178), (.9, .180)], [(0, .040), (.25, .036), (.42, .016), (.52, .003), (.9, 0)], [(0, .032), (.9, .028)], [(0, .010), (.4, .006), (.55, 0), (.9, 0)], 1); T = t[-1]
    f = lambda y: np.interp(y, A(P)[:6, 0], t[:6]); W = .365
    inner = lambda g: curve([(g * .150, -.01), (g * .156, f(.2)), (g * .166, f(.38)), (g * .178, f(.50)), (g * .186, T * .80), (g * .186, T + .01)]); outer = lambda g: curve([(g * .226, -.01), (g * .232, f(.25)), (g * .230, f(.42)), (g * .218, f(.52)), (g * .200, T * .76), (g * .170, T * .86)])
    cross = curve([(-.19, f(.335) + .004), (-.08, f(.335)), (.08, f(.335)), (.19, f(.335) + .004)]); cross = cross[np.abs(cross[:, 0]) <= np.interp(cross[:, 1], inner(1)[:, 1], inner(1)[:, 0]) + .002]
    rim = lambda x, y: float(np.interp(y, outer(1)[:, 1], outer(1)[:, 0])); mid = lambda x, y: float(np.interp(y, inner(1)[:, 1], inner(1)[:, 0]))
    S.dress(sg.box(-W, 0, W, T - .001), place, [dict(line=inner(g), twin=.0042) for g in (1, -1)] + [dict(line=outer(g), twin=0) for g in (1, -1)] + [dict(line=cross, twin=0)], (0, 3, -.3), (0, .3), lambda x, y: G if mid(x, y) < abs(x) < rim(x, y) and y < T * .82 else D)
    # Back and head in one, leaning 23 degrees.
    B = [(.135, .590), (.150, .64), (.142, .73), (.122, .83), (.092, .93), (.060, 1.03), (.030, 1.10), (.002, 1.152), (-.028, 1.174), (-.062, 1.168), (-.086, 1.146)]
    v = lambda y: np.interp(y, A(B)[:9, 1], tb[:9]); place, tb = cushion(B, [(0, .225), (.12, .245), (.30, .252), (.45, .244), (.55, .220), (.62, .195), (.75, .175)], [(0, .140), (.2, .150), (.4, .150), (.5, .138), (.75, .09)],
        [(0, .036), (.12, .046), (.32, .042), (.45, .026), (.55, .008), (.75, 0)], [(0, .030), (.75, .028)], [(0, .010), (.35, .008), (.5, 0), (.75, 0)], -1, lambda x, q: .045 * np.clip(np.abs(x) / .25, 0, 1) ** 2.6 * ease(np.clip((q - .42) / .17, 0, 1)), [(0, 1), (.40, .9), (.52, .45), (.60, .15), (.75, .05)]); TB = tb[-1]
    inn = lambda g: curve([(g * .142, -.01), (g * .147, v(.72)), (g * .152, v(.86)), (g * .150, v(.98)), (g * .136, v(1.07)), (g * .128, v(1.15)), (g * .126, TB + .01)]); out = lambda g: curve([(g * .222, -.01), (g * .234, v(.75)), (g * .234, v(.93)), (g * .214, v(1.06)), (g * .170, v(1.135)), (g * .112, v(1.172))])
    mid2 = lambda y: float(np.interp(y, inn(1)[:, 1], inn(1)[:, 0])); rim2 = lambda y: float(np.interp(y, out(1)[:, 1], out(1)[:, 0])); low = curve([(-.151, v(.80) + .004), (-.05, v(.80)), (.05, v(.80)), (.151, v(.80) + .004)])
    # The pattern is as wide as it takes to reach the seat's back, whose depth is `back_`.
    back_ = lambda y: -np.interp(y, [.50, .63, .82, 1.02, 1.10], [.050, .022, -.032, -.078, -.094]); at_ = lambda x, q: place(np.c_[np.broadcast_to(x, np.shape(q)), q]); sq = np.linspace(.16, .37, 120)
    def reach(q): p = at_(sq, np.full(120, q)); i = np.nonzero(p[:, 2] > back_(p[:, 1]) - .022)[0]; i = i[i > 5]; return sq[i[0]] if len(i) else .37
    qe = np.linspace(0, v(1.05), 30); we = np.array([reach(q) for q in qe]); edge_ = lambda q: np.interp(q, np.r_[qe, TB], np.r_[we, we[-1]]); half_ = np.c_[edge_(np.linspace(0, TB - .001, 60)), np.linspace(0, TB - .001, 60)]
    cov = S.dress(sg.Polygon(np.vstack([half_, half_[::-1] * [-1, 1]])), place, [dict(line=inn(g), twin=.0042) for g in (1, -1)] + [dict(line=out(g), twin=0) for g in (1, -1)] + [dict(line=low, twin=0)], (0, .95, -3), (0, .3), lambda x, y: G if mid2(y) < abs(x) < rim2(y) and y < v(1.16) else D)
    HT = table([(1.075, .150, .020, .085), (1.12, .144, .032, .092), (1.17, .139, .034, .098), (1.24, .137, .030, .104), (1.31, .133, .018, .108), (1.355, .122, .000, .104), (1.380, .102, -.020, .092), (1.392, .076, -.036, .078), (1.396, .050, -.048, .068)]); lo, hi = 1.075, 1.396; HA = .115 * np.pi
    def head(p):
        a, y = p[:, 0] / .115, np.clip(lo + p[:, 1], lo + 1e-4, hi - 1e-4); w, f0, b0 = HT(y); c, s_ = np.cos(a), np.sin(a); m, d = (f0 - b0) / 2, (f0 + b0) / 2; return np.c_[w * np.sign(s_) * np.abs(s_) ** .72, y, -(m + d * np.sign(c) * np.abs(c) ** .72 - .008 * np.abs(s_) ** 3 * np.clip(c, 0, 1))]
    qh = lambda g: curve([(g * .106, -.01), (g * .104, .08), (g * .102, .16), (g * .100, .24), (g * .092, .30), (g * .085, .33)]); S.dress(sg.box(-HA + 1e-6, 2e-4, HA - 1e-6, hi - lo - 2e-4), head, [dict(line=qh(1), twin=.0042), dict(line=qh(-1), twin=.0042)], (0, 1.25, -3), (0, .15), lambda x, y: D, puff=.004, h=.0095)
    r_ = A([head(A([[a, hi - lo - 3e-4]]))[0] for a in np.linspace(-HA, HA, 60)[:-1]]); w_ = np.vstack([r_.mean(0) + [0, .003, 0], r_]); f3 = A([(0, 1 + i, 1 + (i + 1) % 59) for i in range(59)]); up = np.cross(w_[f3[:, 1]] - w_[0], w_[f3[:, 2]] - w_[0])[:, 1].mean() > 0; S.put(D, (w_, np.tile([0., 1, 0], (60, 1)), f3 if up else f3[:, ::-1]))
    # Behind: a closed cover that ends on the front's own hem, at the sides and over the top. Below: a skirt with the handle that raises it.
    fin_ = lambda x, q: cov.at(np.c_[np.broadcast_to(x, np.shape(q)), q]); u = np.linspace(-1, 1, 33); qc = v(1.085); qs = np.r_[np.linspace(.002, qc, 26), np.linspace(qc, TB - .002, 12)[1:]]; w_ = edge_(qs) - 3e-4
    l_, r_ = fin_(-w_, qs), fin_(w_, qs); line_ = lambda a, b: a[..., None, :] + (b - a)[..., None, :] * ((u + 1) / 2)[:, None]; m = line_(l_, r_); m[..., 2] += (back_(r_[:, 1]) - r_[:, 2])[:, None] * (1 - np.abs(u) ** 5)
    # Over the shoulders its middle goes to the hem while its sides stay on the cover's edge.
    hem_ = fin_(u * w_[-1], np.full(33, TB - .002)); n_ = 25; t = np.linspace(0, 1, 12)[1:, None, None]; top_ = m[n_][None] * (1 - t) + hem_[None] * t + A([0, 0, .012]) * (4 * t * (1 - t)) * (1 - np.abs(u) ** 5)[None, :, None]
    m[n_ + 1:] = top_ + line_(l_[n_ + 1:] - top_[:, 0], r_[n_ + 1:] - top_[:, -1]) * (np.abs(u) ** 2)[None, :, None]; foot_ = m[0] * [1, 0, 1] + A([0, .50, 0]); S.put(D, face(grid(np.concatenate([foot_[None], m])), (0, .9, 5)))
    def ring(y, w, f0, f1, n=60): a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); return np.c_[w * np.sign(c) * np.abs(c) ** .3, np.full(n, y), -((f0 + f1) / 2 + (f1 - f0) / 2 * np.sign(s) * np.abs(s) ** .3)]
    m = grid(np.stack([ring(.535, .230, .03, .570), ring(.480, .238, .02, .578), ring(.430, .235, .03, .565), ring(.392, .215, .05, .50), ring(.380, .19, .07, .47)]), closed=True); S.put(D, m if ((m[0] - A([0, .44, -.3])) * m[1]).sum() > 0 else (m[0], -m[1], m[2][:, ::-1]))
    trim = sg.Polygon([(.02, .44), (.10, .40), (.34, .395), (.40, .415), (.39, .455), (.22, .485), (.17, .56), (.11, .60), (.045, .58), (.015, .50)]).buffer(-.012).buffer(.030, quad_segs=6).buffer(-.018); S.put("in-low", both(plate(trim, lambda p, h: np.c_[.254 + np.reshape(h, -1), p[:, 1], -p[:, 0]], .03, .008, 4, h=.03)))
    S.put("in-low", both(plate(sg.Polygon([(.17, .452), (.355, .440), (.360, .462), (.20, .490)]).buffer(.004), lambda p, h: np.c_[.264 + np.reshape(h, -1), p[:, 1], -p[:, 0]], .012, .004, 4)))
    S.put("in-satin2", both(plate(sg.box(-.27, -.017, .27, .017).buffer(.004), lambda p, h: np.c_[.185 - p[:, 1], FLOOR + .016 + np.reshape(h, -1), -(.27 + p[:, 0])], .03, .002, 2)))
    S.put("in-low", both(plate(sg.box(-.04, -.22, .04, .22), lambda p, h: np.c_[.185 - p[:, 0], .392 + np.reshape(h, -1), -(.27 + p[:, 1])], .06, .004, 2))); return S.out

def bench():
    """Two places side by side in the car's own frame, the back in one piece with both heads and a dip between them, as seen through the windscreen: top 1.33 m, dip 1.24 m. Its depth is a guess."""
    S = Seat(); D, G = "in-seat", "in-edge"; W, z0 = .520, BENCH; end = lambda x, w, r=.05: -.07 * np.clip((np.abs(x) - (w - r)) / r, 0, 1.4) ** 2
    def cover(P, sign, w, up, drop=lambda x, q: 0.):
        from vehicles.cabin import profile
        at, t = profile(P)
        def f(p):
            q = np.clip(p[:, 1], 0, t[-1]); c, n = at(q); a = np.abs(p[:, 0]); x = np.sign(p[:, 0]) * np.minimum(a, w - .03 + (a - w + .03) * np.where(a > w - .03, .5, 1)); y = (-.018 * np.exp(-(((np.abs(x) - .275) / .13) ** 4)) + .014 * ease(np.clip((np.abs(x) - .42) / .05, 0, 1))) * up(q) + end(x, w)
            return np.c_[x, c[:, 1] + sign * n[:, 1] * y - drop(x, q), z0 - (c[:, 0] + sign * n[:, 0] * y)]
        return f, t
    P = [(-.05, .600), (.05, .608), (.16, .617), (.27, .630), (.345, .640), (.390, .636), (.418, .616), (.428, .580), (.424, .52), (.412, .43), (.405, .37)]; f, t = cover(P, 1, W, lambda q: 1 - ease(np.clip((q - .34) / .12, 0, 1))); T = t[-1]; y = lambda q: np.interp(q, A(P)[:6, 0], t[:6])
    seams = [dict(line=curve([(g * a, b) for a, b in L]), twin=w) for g in (1, -1) for L, w in (([(.140, -.01), (.140, .2), (.132, .32), (.130, T + .01)], .0042), ([(.415, -.01), (.418, .2), (.412, .32), (.405, T + .01)], .0042))] + [dict(line=curve([(g * .1405, y(.20)), (g * .27, y(.20) - .004), (g * .417, y(.20))]), twin=0) for g in (1, -1)]
    S.dress(sg.box(-W - .03, 0, W + .03, T - .001), f, seams, (0, 3, .8), (0, .2), lambda a, b: D if .14 < abs(a) < .415 or abs(a) < .05 else G if b < y(.33) else D, h=.0105)
    B = [(.02, .575), (.008, .64), (-.020, .74), (-.055, .85), (-.092, .96), (-.122, 1.055), (-.142, 1.13), (-.156, 1.20), (-.168, 1.26), (-.186, 1.312), (-.212, 1.332), (-.245, 1.330), (-.270, 1.312)]; dip = lambda x: ease(np.clip((.150 - np.abs(x)) / .075, 0, 1)) + ease(np.clip((np.abs(x) - .405) / .075, 0, 1))
    f, tb = cover(B, -1, .515, lambda q: 1 - ease(np.clip((q - .40) / .10, 0, 1)), lambda x, q: np.where(q > .46, 1, 0) * dip(x) * .095 * np.clip((q - .46) / .26, 0, 1.25)); TB = tb[-1]; v = lambda k: np.interp(k, A(B)[:11, 1], tb[:11])
    seams = [dict(line=curve([(g * a, b) for a, b in L]), twin=w) for g in (1, -1) for L, w in (([(.140, -.01), (.138, v(.8)), (.146, v(1.0)), (.166, v(1.10)), (.176, v(1.20)), (.176, TB + .01)], .0042), ([(.415, -.01), (.417, v(.8)), (.410, v(1.0)), (.390, v(1.10)), (.380, v(1.20)), (.380, TB + .01)], .0042))] + [dict(line=curve([(g * .1665, v(1.10)), (g * .27, v(1.085)), (g * .3895, v(1.10))]), twin=0) for g in (1, -1)]
    S.dress(sg.box(-.54, 0, .54, TB - .001), f, seams, (0, 1.5, -1), (0, .3), lambda a, b: D if .175 < abs(a) < .38 or .14 < abs(a) < .415 and b < v(1.02) or abs(a) < .05 or b > v(1.12) else G, h=.0105)
    x = np.linspace(-.512, .512, 41); d = dip(x); top = np.c_[x, 1.314 - .118 * d, np.full(41, z0 + .272)]; S.put("in-carpet", face(skin([top, np.c_[x, np.full(41, 1.10), np.full(41, z0 + .228)], np.c_[x, np.full(41, .56), np.full(41, z0 + .090)]], [5, 8]), (0, .9, 5))); return S.out

# ---------------------------------------------------------------- doors
SPAN = (-.555, .575)
def card(H, L, part="door-fr"):
    """The door's lining, a surface x(z, y) a little inside the skin. Seen in two photographs: a rolled top, the slanted fold down to the front, the handle in its cup, the pull, the pocket, the loudspeaker below at the front. Depths are guesses."""
    z0, z1 = SPAN; belt = even(L["belt"], 200); zz = np.linspace(z0, z1, 7); b = at_z(belt, zz); rows = [np.c_[zz, np.full(7, y), b[:, 0] - .045 - d] for y, d in ((.33, .000), (.42, .020), (.55, .034), (.68, .036), (.80, .030), (.88, .030), (.96, .034))]
    rows += [np.c_[zz, b[:, 1] - .040, b[:, 0] - .078], np.c_[zz, b[:, 1] - .012, b[:, 0] - .066], np.c_[zz, b[:, 1] + .000, b[:, 0] - .044]]; K = np.vstack(rows); f = RBFInterpolator(K[:, :2], K[:, 2], smoothing=2e-4, kernel="thin_plate_spline", degree=1)
    at = lambda p, h: np.c_[f(p) - np.reshape(h, -1), p[:, 1], p[:, 0]]
    def pan(finish, poly, lift=0., r=.0025, thick=.012, h=.022):
        for q in getattr(poly, "geoms", [poly]):
            if q.area > 2e-4: H.put(part, finish, face(plate(q.buffer(-.0014).buffer(.0004), lambda p, k: at(p, k + lift), thick, r, 3, h=h), (-30, .9, 0)))
    top = np.c_[np.linspace(z0, z1, 40), np.interp(np.linspace(z0, z1, 40), belt[:, 2], belt[:, 1]) - .006]; whole = sg.Polygon(np.vstack([top, [(z1, .36), (z0 + .06, .36), (z0, .42)]])); under = lambda l: sg.Polygon(np.vstack([l, [(z1 + .1, 0), (z0 - .1, 0)]]))
    fold = curve([(z0 - .01, .965), (-.42, .950), (-.30, .915), (-.15, .905), (.20, .930), (z1 + .01, .965)]); cup = sg.Polygon([(-.255, .935), (-.10, .965), (-.075, .950), (-.090, .895), (-.130, .872), (-.262, .862), (-.278, .885)]).buffer(-.010).buffer(.010)
    speaker = sg.Polygon([(z0 + .035, .62), (-.33, .62), (-.265, .55), (-.265, .43), (-.30, .40), (z0 + .075, .40), (z0 + .035, .45)]).buffer(-.015).buffer(.015); pocket = sg.Polygon([(-.22, .60), (.38, .60), (.44, .55), (.42, .44), (-.18, .44), (-.225, .48)]).buffer(-.02).buffer(.02); rest = sg.Polygon([(-.20, .775), (.02, .800), (.36, .805), (.40, .775), (.36, .735), (.0, .725), (-.18, .735)]).buffer(-.012).buffer(.012)
    up = whole.difference(under(fold)); pan("in-dash", up.difference(cup), .004, h=.018); mid = whole.intersection(under(fold)).difference(cup).difference(rest.buffer(.001)).difference(pocket).difference(speaker); pan("in-low", mid)
    def well(q, d, finish="in-liner"):
        e = A([q.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 90, endpoint=False)]); c = A(q.centroid.coords[0]); Q = np.stack([at(lerp(e, c, k), np.full(90, h)) for k, h in ((0, .002), (.03, -d * .5), (.08, -d))], 1); H.put(part, finish, face(grid(np.concatenate([Q, Q[:1]])), (0., c[1], c[0]))); H.put(part, finish, face(plate(affinity.scale(q, .93, .93), lambda p, h: at(p, h - d), .001, 0, 1, h=.03), (-30, .9, 0)))
    well(cup, .024, "in-low"), well(pocket, .030)
    H.put(part, "in-satin2", face(plate(sg.Polygon([(-.235, .915), (-.115, .938), (-.108, .925), (-.125, .912), (-.240, .892)]).buffer(-.004).buffer(.004), lambda p, h: at(p, h + .004 - .10 * np.clip(-.12 - p[:, 0], 0, 1) * .1), .009, .003, 4), (-30, .9, 0)))
    # Pull and rest: a shelf that stands out, with a slot for the hand and the window's switch.
    pan("in-dash", rest, .040, .010, .045, .014); slot = affinity.scale(rest, .52, .42, origin=(.16, .772)); H.put(part, "in-dark", face(plate(slot, lambda p, h: at(p, h + .0406), .002, 0, 1), (-30, .9, 0)))
    H.put(part, "in-gloss", face(plate(affinity.translate(rr(.075, .030, .005), -.085, .764), lambda p, h: at(p, h + .043), .004, .0015, 3), (-30, .9, 0))); H.put(part, "in-low", face(plate(affinity.translate(rr(.026, .016, .003), -.085, .764), lambda p, h: at(p, h + .047), .004, .0015, 3), (-30, .9, 0)))
    pan("in-low", speaker, .004); g = affinity.scale(speaker, .84, .80); x0, y0, x1, y1 = g.bounds   # its holes, as dark dots in rows
    dots = [(a + (j % 2) * .006, c) for j, c in enumerate(np.arange(y0, y1, .0105)) for a in np.arange(x0, x1, .012)]; six = A([(np.cos(t), np.sin(t)) for t in np.arange(6) * np.pi / 3]) * .0036; q = A([p for p in dots if g.contains(sg.Point(p).buffer(.004))]); V = at((q[:, None] + six[None]).reshape(-1, 2), np.full(len(q) * 6, .0048)); F_ = (np.arange(len(q))[:, None, None] * 6 + A([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)])[None]).reshape(-1, 3)
    H.put(part, "in-dark", face((V, np.tile([-1., 0, 0], (len(V), 1)), F_), (-30, .5, -.4)))

# ---------------------------------------------------------------- floor, linings, roof
def lining(H, HS, PANES, RF):
    """Pillars and frames as one light lining behind the measured glass, cut out where the panes are, and the roof's cloth."""
    U, V = HS.size; hole = PANES.buffer(.006, join_style=1); base = sg.box(-.02, .012, U + .02, V - .004)
    for a, b, d in ((-1, .06, -.04), (U - .06, 9, .04)): hole = hole.union(affinity.translate(hole.intersection(sg.box(a, -1, b, 9)), d, 0))   # on over the car's middle
    low = HS.on(A([(.612, 1.112, -.67), (.612, 1.113, -.67)]), n=2)[0]; base = base.difference(sg.box(-1, -1, *low))   # under the windscreen lies the dash
    whole = base.difference(hole).buffer(-.004).buffer(.004)
    # The frame round the door's window goes with the door, and is dark. Its seams are those of the outside.
    seam = lambda P, cut: HS.lay("side", A(P, float) / 1.75 + [cut, 290], flip=True); a, b = seam([(848, 482), (1100, 126)], 160), seam([(570, 126), (562, 486)], 940); ext = lambda p, q: q + (q - p) * .6
    door = sg.Polygon([ext(a[1], a[0]), ext(a[0], a[1]), ext(b[1], b[0]), ext(b[0], b[1])]).buffer(0)
    deep = lambda p: .022 + .014 * ease(np.clip((p[:, 1] / V - .45) / .52, 0, 1))   # further in where the roof and the screens' upper edges meet
    for part, finish, where in (("cabin", "in-cloth", whole.difference(door.buffer(.002))), ("door-fr", "in-low", whole.intersection(door.buffer(-.002)))):
        for q in getattr(where, "geoms", [where]):
            if q.area < 1e-4: continue
            m = plate(q.buffer(-.002).buffer(.002).segmentize(.02), lambda p, h: HS.at(np.c_[np.clip(p[:, 0], 0, U), p[:, 1]], deep(p) + np.reshape(h, -1)), .016, .005, 4, h=.022); long = np.ptp(m[0][m[2]], axis=1).max(1) > .15   # slivers along a straight edge of the pattern, which here goes round the car
            H.put(part, finish, (m[0], m[1], m[2][~long]))
    Q = roof_(RF, *RF.size); H.put("cabin", "in-cloth", face(grid(Q), (0, 0, .4)))
    top = HS.at(np.c_[np.linspace(0, U, 300), np.full(300, V - .010)], .044); edge = np.vstack([Q[::-1, 0], Q[0], Q[:, -1]]); d = np.linalg.norm(top[:, None] - edge[None], axis=2); i = np.maximum.accumulate(d.argmin(1)); over = edge[i]
    H.put("cabin", "in-cloth", face(skin([top - UP * .012, top, lerp(top, over, .5) - UP * .004, over], [1, 3, 3]), (0, 1.1, .4)))
def roof_(RF, u, v):
    a, b = np.meshgrid(np.linspace(u * .062, u * .94, 60), np.linspace(v * .04, v, 30)); p = np.c_[a.ravel(), b.ravel()]; d = .030 + .036 * np.clip((p[:, 0] / u - .80) / .10, 0, 1)
    q = RF.at(p, d).reshape(30, 60, 3); q[-1, :, 0] = 0; x = q[..., 0]   # where the roof comes down to the windscreen the cloth stays behind and below the glass's edge
    q[..., 2] = np.maximum(q[..., 2], np.interp(x, [0, .3, .46, .575, .64], [-.462, -.440, -.400, -.345, -.27])); q[..., 1] = np.minimum(q[..., 1], np.interp(q[..., 2], [-.47, -.40, -.33, -.25], [1.490, 1.512, 1.545, 1.62]) - .030 * (x / .6) ** 2)
    q[..., 1] = np.minimum(q[..., 1], np.interp(q[..., 2], [.40, .74, .84, .95, 1.10, 1.25], [1.560, 1.520, 1.505, 1.485, 1.475, 1.462]) + .25 * np.clip(.56 - np.abs(x), 0, 1)); return q   # and over the rear side windows, where the roof's edge dips
def cabin_floor(H):
    xs = A([0, .06, .10, .125, .150, .30, .45, .56, .610, .635, .655]); up = A([.045, .045, .035, .012, .003, 0, 0, 0, .010, .040, .062]); zs = np.r_[-.80, -.76, -.72, -.67, -.62, -.56, np.linspace(-.48, .45, 12), .55, .62, .70]; fy = PchipInterpolator([-.80, -.74, -.68, -.62, -.54, -.3, .45, .70], FLOOR + A([.40, .27, .13, .045, .006, 0, 0, .004])); Xx, Z = np.meshgrid(xs, zs)
    H.put("cabin", "in-carpet", face(grid(np.stack([Xx, fy(Z) + up[None], Z], -1)), (.3, 3, -.1)))
    H.put("cabin", "in-liner", face(plate(sg.box(-.64, .36, .64, .84), lambda p, h: np.c_[p, -.775 + np.reshape(h, -1)], .004, 0, 1, h=.1), (0, .6, 3)), mirror=False)   # the board behind the feet
    H.put("cabin", "in-low", face(skin([np.c_[np.full(14, x), np.full(14, FLOOR + y), np.linspace(-.52, .535, 14)] for x, y in ((.650, .058), (.660, .070), (.684, .072), (.698, .066), (.702, .045))], 2), (.66, 3, .1)))   # sill
    H.put("cabin", "in-low", face(skin([A([(.700, y, -.540) for y in (FLOOR + .07, .62, .90, 1.00)]), A([(.678, y, -.580) for y in (FLOOR + .07, .62, .90, 1.02)]), A([(.640, y, -.66) for y in (FLOOR + .06, .62, .90, 1.02)]), A([(.570, y, -.74) for y in (.60, .72, .88, .99)])], 4), (0, .7, 1)))   # beside the feet
    lay_ = lambda p, h: np.c_[p[:, 0], fy(p[:, 1]) + .010 + np.reshape(h, -1), p[:, 1]]
    for P in ([(.14, -.63), (.30, -.665), (.52, -.655), (.590, -.60), (.600, -.40), (.595, -.10), (.575, -.05), (.15, -.05), (.130, -.09), (.130, -.60)], [(.10, .43), (.52, .43), (.52, .56), (.10, .56)]):
        q = sg.Polygon(P).buffer(-.025).buffer(.025); H.put("cabin", "in-mat", face(plate(q, lay_, .007, .002, 2, h=.05), (q.centroid.x, 30, q.centroid.y)))
    b = lambda x, y, z: np.c_[np.linspace(0, x, 8), np.full(8, y), np.full(8, z)]; H.put("cabin", "in-carpet", face(skin([b(.64, FLOOR, .66), b(.60, .37, .590), b(.55, .42, .580), b(.52, .57, .610)], 3), (0, .4, -1)))
def pedals(H, x0=-.31):
    def slab(finish, c, up, poly, thick, r, mirror=False): at = plane(c, np.cross([1., 0, 0], nrm(A(up, float))))[0]; H.put("cabin", finish, plate(poly, at, thick, r, 3), mirror=mirror)
    y, z = FLOOR + .165, -.640
    slab("in-rubber", (x0 + .005, y, z), (0, .93, -.36), sg.Polygon([(-.045, .028), (.045, .028), (.041, -.032), (-.041, -.032)]).buffer(-.008).buffer(.012), .014, .004); slab("in-rubber", (x0 + .125, y - .020, z + .010), (0, .88, -.47), sg.Polygon([(-.022, .070), (.020, .070), (.026, -.070), (-.026, -.070)]).buffer(-.008).buffer(.010), .014, .004)
    for k in (-.018, -.006, .006, .018): slab("in-low", A([x0 + .005, y, z]) + A([0, .93, -.36]) * k + A([0, .0004, .0010]), (0, .93, -.36), rr(.072, .003, .001), .002, .0008)
    for a, b in (((.010, 0), (.045, .24)), ((.125, -.01), (.120, .20))): H.put("cabin", "in-low", tube([(x0 + a[0], y + a[1], z - .014), (x0 + lerp(a[0], b[0], .5), y + .09, z - .045), (x0 + b[0], y + b[1], z - .075)], oval(.010, .006, 14, 3), up=(0, 0, 1)), mirror=False)
    slab("in-rubber", (x0 - .165, FLOOR + .095, -.655), (0, .80, -.60), rr(.075, .200, .018), .02, .004)

def rear(H, L):
    """Beside and behind the bench: hard side panels over the arches, belts, the low boot. Seen from the tail in one small picture: dark, plain, the floor level with the folded seat."""
    belt = even(L["belt"], 200); s = belt[belt[:, 2] > SPAN[1] + .01]; low = even(np.vstack([s[::6], L["rg_low"][-1:]]), 40); z = low[:, 2]
    k = lambda x, y, q: np.c_[lerp(low[:, 0] - .03, np.full(40, x), q), np.full(40, y), np.clip(z, None, 1.36)]
    H.put("cabin", "in-low", face(skin([low - A([.032, .000, .004]), low - A([.054, .012, .010]), k(.612, 1.03, .7), k(.585, .93, 1), k(.545, .80, 1), k(.535, .60, 1), k(.535, .40, 1)], [2, 4, 3, 3, 3, 3]), (0, 1, .9)))
    t = lambda y, z_, w: np.c_[np.linspace(0, w, 9), np.full(9, y), np.full(9, z_)]; g = even(L["rg_low"], 9)
    H.put("cabin", "in-carpet", face(skin([t(.60, 1.05, .53), t(.60, 1.36, .53)], 6), (0, 3, 1.2))); H.put("cabin", "in-low", face(skin([g - A([0, .004, .018]), g - A([0, .016, .046]), t(1.02, 1.385, .56), t(.80, 1.395, .55), t(.61, 1.375, .53)], [2, 3, 3, 3]), (0, 1, .8)))
    # between door and bench
    H.put("cabin", "in-low", face(skin([np.c_[np.full(8, x), np.linspace(FLOOR + .07, 1.090, 8), np.full(8, z_)] for x, z_ in ((.695, .560), (.680, .578), (.650, .605), (.605, .680), (.560, .74))], 3), (0, .8, 0)))
    for z_, lo in ((.605, .42),):
        x = lambda y: np.interp(y, [.42, 1.08, 1.45], [.628, .640, .580]); strap(H, [(x(y) - .010, y, z_ + .02 * (y - .9)) for y in (1.42, 1.25, 1.08, .85, .62, lo)], [(-1, .1, -.1)] * 6)
        H.put("cabin", "in-low", face(plate(rr(.050, .070, .012), lambda p, h: np.c_[x(1.41) - .004 - np.reshape(h, -1), 1.41 + p[:, 1], z_ + .01 + p[:, 0]], .014, .004, 3), (0, 1.3, z_))); H.put("cabin", "in-satin", face(plate(sg.box(-.014, -.030, .014, .006).buffer(.002).difference(sg.box(-.008, -.022, .008, -.012)), lambda p, h: np.c_[x(.78) - .012 - np.reshape(h, -1), .78 + p[:, 1], z_ + p[:, 0]], .003, .0008, 2), (0, .8, z_)))
    for g_ in (-1, 1): strap(H, [(g_ * .500, 1.20, 1.235), (g_ * .490, 1.215, 1.165), (g_ * .485, 1.12, 1.095), (g_ * .480, .95, 1.045), (g_ * .478, .78, .995), (g_ * .475, .64, .955)], [(0, .9, -.4), (0, .8, -.6), (0, .3, -1), (0, .25, -1), (0, .3, -1), (0, .5, -1)], mirror=False)

def overhead(H, L):
    """The mirror on the windscreen, two sun shades and the lamp. Measured: how wide the mirror looks. The rest is a guess."""
    t = L["ws_top"][0]; c = A([0, t[1] - .058, t[2] + .100]); n = nrm(nrm(A(EYE) - c) + nrm(A([0, 1.30, 1.6]) - c)); n = nrm(A([0, n[1], np.hypot(n[0], n[2])])); at, x, y, n = plane(c, n); W, T = .226, .062; put = lambda f, m: H.put("cabin", f, m, mirror=False)
    put("in-low", plate(rr(W + .012, T + .012, .018), lambda p, h: at(p, h - .0005), .004, .0015, 3)); put("in-low", plate(rr(W + .012, T + .012, .018), lambda p, h: at(p * [-1, 1], -.004 - h - .020 * np.clip(1 - (p[:, 0] / .117) ** 4, 0, 1) * np.clip(1 - (p[:, 1] / .035) ** 2, 0, 1)), .001, .0005, 1, h=.008)); H.put("lens-c", "mirror", plate(rr(W, T, .013), lambda p, h: at(p, h + .0004), .001, .0003, 1), mirror=False)
    put("in-low", tube([c - n * .018, c - n * .034 + y * .025, A([0, t[1] - .022, t[2] + .010])], oval(.011, .009, 14), up=x)); put("in-low", plate(rr(.075, .060, .014), lambda p, h: A([0, t[1] - .026, t[2] + .020]) + np.c_[p[:, 0], p[:, 1] * .62 - np.reshape(h, -1) * .7, p[:, 1] * .78 + np.reshape(h, -1) * .7], .025, .006, 3))
    for g in (-1, 1):
        a = A([g * .105, t[1] - .004, t[2] + .045]); n_ = nrm(A([0, -.96, .28])); u_ = A([g * 1., 0, 0]); v_ = np.cross(n_, u_); v_ = v_ * np.sign(v_[2]); Q = sg.Polygon([(0, 0), (.345, .012), (.335, .150), (.012, .155)]).buffer(-.02).buffer(.02); put("in-cloth", plate(Q, lambda p, h: a + p[:, :1] * u_ + p[:, 1:2] * v_ + np.reshape(h, (-1, 1)) * n_ + n_ * .012, .014, .006, 4, h=.03))
    z = t[2] + .27; yy = L["roof_y"](z) - .040; put("in-low", plate(rr(.120, .085, .014), lambda p, h: np.c_[p[:, 0], np.full(len(p), yy) - np.reshape(h, -1), z + p[:, 1]], .02, .005, 3)); put("in-lamp", plate(rr(.080, .036, .008), lambda p, h: np.c_[p[:, 0], np.full(len(p), yy) - np.reshape(h, -1) - .001, z + .012 + p[:, 1]], .003, .001, 2))
    return dict(part="lens-c", center=(c + n * .0004).round(4).tolist(), span=[W, T], yaw=0, tilt=-2, fov=11, toe=0)

def lines(HS, RF):
    """The glass's edges, on which the cabin hangs, from the measured glasshouse."""
    from sheets import house
    T = HS.S; q = lambda u, inset=.0: HS.at(u, inset); U, V = HS.size; row = lambda v: HS.at(np.c_[np.linspace(0, U, 300), np.full(300, v)])
    lo, hi = row(.055), row(V - .02); f = lambda P, m: P[m(P)]; front = lambda P: (P[:, 2] < -.30) & (P[:, 0] < .625); back = lambda P: (P[:, 2] > 1.25) & (P[:, 0] < .60)
    r = RF.at(np.c_[np.linspace(0, RF.size[0], 200), np.full(200, RF.size[1] - 1e-3)]); r = r[np.argsort(r[:, 2])]
    side = row(np.interp(1.09, HS.at(np.c_[np.full(60, U * .4), np.linspace(0, V, 60)])[:, 1], np.linspace(0, V, 60)))
    return dict(ws_low=f(lo, front), ws_top=f(hi, lambda P: (P[:, 2] < -.36) & (P[:, 0] < .60)), belt=f(side, lambda P: (P[:, 2] > -.60) & (P[:, 2] < 1.30) & (P[:, 0] > .6)), rail=f(hi, lambda P: (P[:, 2] > -.36) & (P[:, 2] < 1.25) & (P[:, 0] > .5)), rg_low=f(row(.03), back), rg_top=f(hi, back), roof_y=lambda z: float(np.interp(z, r[:, 2], r[:, 1])))

def build(HS, RF, PANES):
    H = Heap(); L = lines(HS, RF); dash(H, L); display = screen(H); vents(H, L); controls(H); console(H); card(H, L); cabin_floor(H); pedals(H); lining(H, HS, PANES, RF); rear(H, L); inner = overhead(H, L); steer = wheel(H)
    for x in (-.115, .115): buckle(H, (x, .555, .215), (0, .95, -.25), (0, .25, .95))
    for f, m in front().items(): H.put("seat", f, *[(q[0] + SEATS[0], *q[1:]) for q in m], mirror=False)
    for f, m in bench().items(): H.put("cabin", f, *m, mirror=False)
    return H, L, display, steer, inner
