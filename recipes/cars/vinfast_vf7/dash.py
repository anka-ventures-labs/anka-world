"""Dash, screen, console and door linings. Left-hand drive. See README.md for what was seen and what was invented."""
from kit import *
import shapely
import shapely.geometry as sg
from shapely import affinity
from scipy.interpolate import PchipInterpolator, RBFInterpolator
from vehicles.shapes import both, ease, even, face, grid, join, lerp, nrm, oval, skin, stitches
from tub import FLOOR, at_z, rr

UP, BACK = A([0, 1.0, 0]), A([0, 0, 1.0])
SCREEN = dict(centre=(0.0, 1.045, -0.560), wide=0.291, high=0.187, yaw=2.0, lean=8.0)  # measured, the turn estimated
WHEEL = dict(centre=(-0.375, 0.990, -0.365), normal=(0, 0.37, 0.929), up=(0, 1, 0))  # measured


def thread(line, normal, n=300):
    return stitches(even(line, n), np.tile(nrm(A(normal, float)), (n, 1)))


def dash(H, L):
    """Rails across the car from its middle to the door, top to bottom, each with a finish for the skin below it."""
    n = 70
    x = np.linspace(0, 1, n)
    ws = even(L["ws_low"], 200)
    wx = np.linspace(0, 0.725, n)
    glass = np.c_[wx, np.interp(wx, ws[:, 0], ws[:, 1]) - 0.012, np.interp(wx, ws[:, 0], ws[:, 2]) - 0.02]
    bow = 0.075 * x**2.4  # the dash curves towards the doors
    rail = lambda y, z, end=0.0, w=0.735: np.c_[x * w, y + end * x**3, z + bow]
    lip = rail(1.058, -0.672, 0.012)
    top = [glass, lerp(glass, lip, 0.45) + UP * 0.006, lerp(glass, lip, 0.85) + UP * 0.009, lip + UP * 0.004 - BACK * 0.012, lip, lip - UP * 0.010 + BACK * 0.003]
    put = lambda f, *m: [H.put("cabin", f, both(q), mirror=False) for q in m]
    put("in-dash", face(skin(top[:2], [6]), (0, 3, 0)))
    put("in-hide", face(skin(top[1:], [5, 4, 3, 3]), (0, 3, 0)))
    for q in (0.62, 0.74):
        l = lerp(glass, lip, q) + UP * 0.0092
        put("in-thread", thread(l[:62], (0, 1.0, 0.1), 400))
    # The padded band, sewn along its upper edge, over the slot of the vents.
    b0, b1 = lip - UP * 0.010 + BACK * 0.003, rail(0.990, -0.640, 0.022)
    put("in-hide", face(skin([b0 - BACK * 0.004, b0 - UP * 0.003 + BACK * 0.001, lerp(b0, b1, 0.4) + BACK * 0.010, lerp(b0, b1, 0.85) + BACK * 0.009, b1 + BACK * 0.003, b1 - UP * 0.004 - BACK * 0.006], [2, 5, 5, 3, 2]), (0, 1.05, 3)))
    for d in (0.016, 0.026):
        l = b0 - UP * d + BACK * (0.0050 + 0.10 * d)
        put("in-thread", thread(l, (0, 0.3, 0.95), 400))
    s0, s1 = b1 - UP * 0.004 - BACK * 0.006, rail(0.957, -0.640, 0.022)
    put("in-dark", face(skin([s0, s0 - BACK * 0.05 - UP * 0.004], 2), (0, 0, 3)), face(skin([s0 - BACK * 0.05 - UP * 0.004, s1 - BACK * 0.05 + UP * 0.002], 2), (0, 0.9, 3)), face(skin([s1, s1 - BACK * 0.05 + UP * 0.002], 2), (0, 3, 0)))
    for k in (0.36, 0.68):
        m = lerp(s0, s1, k) - BACK * 0.012
        put("in-low", face(skin([m - BACK * 0.02, m + UP * 0.0012 - BACK * 0.002, m, m - UP * 0.0012 - BACK * 0.002, m - BACK * 0.02 - UP * 0.001], 1), (0, 0.9, 3)))
    for xv in (0.06, 0.165, 0.27, *np.linspace(0.515, 0.700, 9)):
        k = np.interp(xv, x * 0.735, x)
        c = A([xv, np.interp(k, x, lerp(s0, s1, 0.5)[:, 1]), np.interp(k, x, s0[:, 2]) - 0.018])
        put("in-low", plate(rr(0.004, 0.028, 0.0015), lambda p, h: c + np.c_[p[:, 0], p[:, 1], np.reshape(h, -1)], 0.03, 0.0008, 1))
    put("in-satin", outward(skin_strip(s1, 0.0026)))
    rod = lerp(s0, s1, 0.5) - BACK * 0.006  # a thin bright rod runs along the slot and carries a tab at each outlet
    put("in-satin", outward(skin_strip(rod[(x * 0.735 > 0.17)], 0.0014)))
    for xv in (0.245, 0.610):
        k = np.interp(xv, x * 0.735, x)
        c = A([np.interp(k, x, rod[:, j]) for j in range(3)])
        put("in-satin", plate(rr(0.024, 0.0105, 0.003), lambda p, h: c + np.c_[p[:, 0], p[:, 1], np.reshape(h, -1) + 0.004], 0.012, 0.0018, 3))
    fr = lambda xv, dy: A([xv, np.interp(np.interp(xv, x * 0.735, x), x, (s0 if dy > 0 else s1)[:, 1]) - 0.001 * dy, np.interp(np.interp(xv, x * 0.735, x), x, s0[:, 2]) - 0.001])
    for xv in (0.498, 0.716):  # the outer outlet stands in a frame of its own
        put("in-gloss", outward(tube(even(A([fr(xv, 1), fr(xv, -1)]), 6), oval(0.0030, 0.0050, 12, 4), up=(0, 0, 1))))
    # Below it a plain band, then the knee panel that goes away under the dash.
    a = [s1 - UP * 0.0025 + BACK * 0.001, rail(0.945, -0.628, 0.022), rail(0.895, -0.612, 0.020), rail(0.868, -0.618, 0.018)]
    put("in-gloss", face(skin([a[0] - BACK * 0.003, a[0], a[1], a[1] - UP * 0.003 - BACK * 0.003], [1, 3, 1]), (0, 0.9, 3)))
    put("in-dash", face(skin([a[1] - UP * 0.003 - BACK * 0.003, lerp(a[1], a[2], 0.2), a[2], a[3], rail(0.855, -0.632, 0.016)], [2, 4, 3, 2]), (0, 0.9, 3)))
    put("in-low", face(skin([rail(0.855, -0.632, 0.016), rail(0.850, -0.628, 0.014), rail(0.770, -0.650), rail(0.68, -0.715), rail(0.60, -0.82, 0, 0.72), rail(0.56, -0.98, 0, 0.70)], [1, 4, 4, 4, 3]), (0, 0.6, 3)))
    # Head-up display: a dark well in the top before the driver, and its sheet of clear plastic.
    c = A([WHEEL["centre"][0], 0, -0.86])
    y = lambda z: np.interp(z, lerp(glass, lip, 0.5)[[0]][:, 2].tolist() + [lip[0, 2]], [lerp(glass, lip, 0.45)[0, 1] + 0.006, lip[0, 1]]) + 0.0025
    lay = lambda p, h: np.c_[c[0] + p[:, 0], y(c[2] - p[:, 1]) + np.reshape(h, -1), c[2] - p[:, 1]]
    H.put("cabin", "in-low", (plate(rr(0.250, 0.115, 0.018).difference(rr(0.226, 0.092, 0.012)), lay, 0.012, 0.002, 2)), mirror=False)
    H.put("cabin", "in-gloss", (plate(rr(0.228, 0.094, 0.012), lambda p, h: lay(p, h - 0.004), 0.004, 0.0005, 1)), mirror=False)
    return dict(lip=lip, end=lip[-1], slot=s1)


def skin_strip(line, r):
    return tube(line, oval(r, r * 0.8, 10), up=(0, 0, 1))


def screen(H):
    """12.9 inches corner to corner, turned to the driver."""
    q = SCREEN
    a, b = np.radians(q["yaw"]), np.radians(q["lean"])
    n = nrm(A([-np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)]))
    x = nrm(np.cross(UP, n))
    y = np.cross(n, x)
    c = A(q["centre"], float)
    at = lambda p, h: c + p[:, :1] * x + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * n
    W, T = q["wide"], q["high"]
    put = lambda f, m: H.put("cabin", f, outward(m), mirror=False)
    put("in-gloss", plate(rr(W - 0.003, T - 0.003, 0.010), at, 0.0025, 0.0012, 3))
    put("in-satin2", plate(rr(W, T, 0.0115), lambda p, h: at(p, h - 0.0012), 0.010, 0.0016, 3))
    put("in-low", plate(rr(W - 0.014, T - 0.014, 0.012), lambda p, h: at(p * [-1, 1], -0.0105 - h), 0.004, 0.003, 3))
    put("in-low", tube([c - n * 0.012 - y * 0.03, c - n * 0.045 - y * 0.05, A([c[0] * 0.5, 1.02, -0.70]), A([c[0] * 0.3, 1.0, -0.76])], oval(0.075, 0.022, 24, 4)))
    # The picture is a 16:10 panel inside a black border.
    w = 12.9 * 0.0254 / np.hypot(16, 10)
    return dict(center=(c + n * 0.0004).round(4).tolist(), right=x.round(4).tolist(), up=y.round(4).tolist(), size=[round(16 * w, 4), round(10 * w, 4)])


ICONS = {
    "P": [sg.box(-0.4, -0.5, -0.2, 0.5), sg.box(-0.4, 0.3, 0.3, 0.5), sg.box(-0.4, -0.1, 0.3, 0.1), sg.box(0.15, -0.1, 0.35, 0.5)],
    "R": [sg.box(-0.4, -0.5, -0.2, 0.5), sg.box(-0.4, 0.3, 0.3, 0.5), sg.box(-0.4, -0.1, 0.3, 0.1), sg.box(0.15, -0.1, 0.35, 0.5), sg.Polygon([(-0.05, -0.1), (0.15, -0.1), (0.4, -0.5), (0.16, -0.5)])],
    "N": [sg.box(-0.4, -0.5, -0.2, 0.5), sg.box(0.2, -0.5, 0.4, 0.5), sg.Polygon([(-0.4, 0.5), (-0.18, 0.5), (0.4, -0.5), (0.18, -0.5)])],
    "D": [sg.box(-0.4, -0.5, -0.2, 0.5), sg.Polygon([(-0.4, 0.5), (0.1, 0.5), (0.4, 0.25), (0.4, -0.25), (0.1, -0.5), (-0.4, -0.5), (-0.4, -0.3), (0.02, -0.3), (0.2, -0.16), (0.2, 0.16), (0.02, 0.3), (-0.4, 0.3)])],
}


def buttons(H, c=(0.0, 0.840, -0.598)):
    """Under the screen: a dark panel with two vents, and the row that picks the gear, five keys in one bright frame. Places measured."""
    put = lambda f, m: H.put("cabin", f, m, mirror=False)
    vc, vn = A([0, 0.915, -0.566]), nrm(A([0, 0.10, 0.995]))
    X = A([1.0, 0, 0])
    vy = np.cross(vn, X)
    va = lambda p, h: vc + p[:, :1] * X + p[:, 1:2] * vy + np.reshape(h, (-1, 1)) * vn
    pan = sg.Polygon([(-0.143, 0.036), (0.143, 0.036), (0.146, 0.010), (0.122, -0.036), (-0.122, -0.036), (-0.146, 0.010)]).buffer(-0.008).buffer(0.008)
    mouth = sg.Polygon([(-0.112, 0.020), (0.112, 0.020), (0.112, 0.002), (0.098, -0.020), (-0.098, -0.020), (-0.112, 0.002)]).buffer(-0.006).buffer(0.006)
    put("in-low", plate(pan.buffer(0.004), lambda p, h: va(p, h - 0.006), 0.075, 0.004, 3))
    put("in-gloss", plate(pan.difference(mouth), va, 0.030, 0.004, 4))
    put("in-dark", plate(mouth.buffer(0.002), lambda p, h: va(p, h - 0.030), 0.002, 0, 1))
    ring = A(mouth.buffer(0.001).exterior.coords)[:-1]
    put("in-satin", outward(tube(va(ring, np.full(len(ring), 0.0002)), oval(0.0016, 0.0016, 8), up=(0, 0, 1), closed=True)))
    for k in (-0.010, 0.0, 0.010):
        put("in-low", plate(sg.box(-0.110, k - 0.0011, 0.110, k + 0.0011).intersection(mouth), lambda p, h: va(p, h - 0.008), 0.018, 0.0004, 1))
    for g in (-1, 1):
        for q in np.linspace(0.022, 0.094, 6):
            put("in-low", plate(sg.box(g * q - 0.0009, -0.019, g * q + 0.0009, 0.019).intersection(mouth), lambda p, h: va(p, h - 0.018), 0.012, 0.0003, 1))
        put("in-satin", plate(affinity.translate(rr(0.030, 0.0075, 0.0025), g * 0.056, 0), lambda p, h: va(p, h + 0.003), 0.012, 0.0015, 3))
    put("in-satin", plate(sg.box(-0.108, -0.0011, 0.108, 0.0011), lambda p, h: va(p, h - 0.0045), 0.002, 0.0004, 1))
    c, n = A(c, float), nrm(A([0, 0.42, 0.907]))
    y = np.cross(n, X)
    at = lambda p, h: c + p[:, :1] * X + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * n
    pill = sg.Polygon([(-0.116, 0.016), (0.116, 0.016), (0.125, 0.002), (0.112, -0.016), (-0.112, -0.016), (-0.125, 0.002)]).buffer(-0.006).buffer(0.006)
    put("in-low", plate(pill.buffer(0.012), lambda p, h: at(p, h - 0.002), 0.05, 0.005, 4))
    put("in-satin", plate(pill.difference(pill.buffer(-0.0030)), lambda p, h: at(p, h + 0.0045), 0.008, 0.0012, 3))
    put("in-dark", plate(pill.buffer(-0.002), at, 0.002, 0, 1))
    for i, name in enumerate(("P", "R", "N", "D", "(P)")):
        o = A([(i - 2) * 0.0445, 0])
        key = sg.Polygon([(-0.0215, 0.0118), (0.0215, 0.0118), (0.0150, -0.0118), (-0.0150, -0.0118)]).buffer(-0.002).buffer(0.002)
        put("in-gloss", plate(key, lambda p, h: at(p + o, h + 0.0065), 0.006, 0.0012, 3))
        if i:
            m = A([(i - 2.5) * 0.0445, 0])
            put("in-satin", plate(sg.Polygon([(-0.0010, 0.012), (0.0010, 0.012), (0.0062, -0.012), (-0.0062, -0.012)]), lambda p, h: at(p + m, h + 0.0058), 0.006, 0.0008, 2))
        up = lambda k: lambda p, h: at(p * k + o, h + 0.0067)
        f = "in-red" if name == "P" else "in-icon"
        if name in ICONS:
            put(f, plate(shapely.unary_union(ICONS[name]), up(0.0085), 0.0002, 0, 1))
        else:
            put(f, plate(sg.Point(0, 0).buffer(0.50).difference(sg.Point(0, 0).buffer(0.40)).union(affinity.scale(shapely.unary_union(ICONS["P"]), 0.55, 0.55, origin=(0, 0))), up(0.0095), 0.0002, 0, 1))


def console(H):
    """A bridge from the dash to the armrest with an open shelf under it."""
    put = lambda f, *m: [H.put("cabin", f, q, mirror=False) for q in m]
    y = lambda z: np.interp(z, [-0.66, -0.50, -0.30, -0.14], [0.800, 0.788, 0.782, 0.780])
    deck = sg.box(-0.108, -0.640, 0.108, -0.135).buffer(-0.012).buffer(0.012)
    lay = lambda p, h: np.c_[p[:, 0], y(p[:, 1]) + np.reshape(h, -1), p[:, 1]]
    cups = shapely.unary_union([sg.Point(-0.034, -0.240).buffer(0.0405, quad_segs=16), sg.Point(-0.012, -0.345).buffer(0.0405, quad_segs=16), sg.Polygon([(-0.052, -0.262), (-0.002, -0.252), (0.010, -0.322), (-0.036, -0.332)])]).buffer(-0.003).buffer(0.003)
    pad = rr(0.170, 0.130, 0.010)
    pad = affinity.translate(pad, 0, -0.520)
    sw = affinity.translate(rr(0.165, 0.060, 0.008), 0, -0.345)
    put("in-gloss", (plate(deck.difference(cups).difference(pad), lay, 0.012, 0.003, 3, h=0.03)))
    put("in-rubber", (plate(pad.buffer(-0.0008), lambda p, h: lay(p, h - 0.006), 0.004, 0.0005, 1, h=0.03)))
    for r in range(7):
        put("in-low", (plate(affinity.translate(rr(0.130, 0.0035, 0.0016), 0, -0.572 + r * 0.0175), lambda p, h: lay(p, h - 0.0048), 0.002, 0.0006, 1)))
    # The driver's cluster: a turning knob in a satin ring, a key before it, one behind, on a raised island.
    isle = affinity.rotate(rr(0.052, 0.150, 0.016), -6, origin=(0, 0))
    isle = affinity.translate(isle, 0.062, -0.222)
    put("in-gloss", plate(isle, lambda p, h: lay(p, h + 0.010), 0.014, 0.004, 4))
    put("in-satin", plate(isle.buffer(0.0022).difference(isle.buffer(-0.0005)), lambda p, h: lay(p, h + 0.004), 0.010, 0.001, 2))
    kc = A([0.062, -0.232])
    turn = lambda r, z0, z1, f, n_=40: put(f, face(grid(np.stack([np.stack([lay(A([kc + q * A([np.cos(t), np.sin(t)])]), h_)[0] for t in np.linspace(0, 2 * np.pi, n_, endpoint=False)]) for q, h_ in ((r, z0), (r, z1 - 0.0015), (r - 0.0015, z1), (0.0005, z1))]), closed=True), (0.062, 0.9, -0.232)))
    turn(0.0205, 0.008, 0.0225, "in-satin2"), turn(0.0175, 0.02, 0.0245, "in-gloss")
    for t in np.linspace(0, 2 * np.pi, 36, endpoint=False):
        q = kc + 0.0205 * A([np.cos(t), np.sin(t)])
        put("in-satin", tube(A([lay(q[None], 0.0115)[0], lay(q[None], 0.0205)[0]]), oval(0.0008, 0.0008, 5), up=(1, 0, 0)))
    put("in-red", plate(affinity.translate(rr(0.018, 0.010, 0.002), 0.058, -0.278), lambda p, h: lay(p, h + 0.0118), 0.002, 0.0006, 1))
    put("in-satin2", plate(affinity.translate(rr(0.030, 0.026, 0.005), 0.066, -0.175), lambda p, h: lay(p, h + 0.0125), 0.004, 0.0015, 3))
    w = A(cups.exterior.coords)[:-1]
    w = w if sg.LinearRing(w).is_ccw else w[::-1]
    d = nrm(np.roll(w, -1, 0) - np.roll(w, 1, 0))
    row = lambda k, down: lay(w + np.c_[-d[:, 1], d[:, 0]] * k, np.full(len(w), -down))
    Q = np.stack([row(0, 0.002), row(0.0005, 0.006), row(0.003, 0.050), row(0.0045, 0.076), row(0.010, 0.080)], 1)
    put("in-liner", face(grid(np.concatenate([Q, Q[:1]])), (0, 0.72, -0.215)), (plate(cups.buffer(-0.004), lambda p, h: lay(p, h - 0.079), 0.001, 0, 1)))
    put("in-low", tube(lay(w, np.full(len(w), 0.0008)), oval(0.0016, 0.0013, 8), closed=True))
    for g in (-1, 1):
        e = np.linspace(-0.645, -0.135, 40)
        put("in-satin", outward(tube(np.c_[np.full(40, g * 0.1045), y(e) + 0.0035, e], oval(0.0042, 0.0030, 10, 3), up=(0, 1, 0))))
    # Its edges are padded and drop to thin sides, so that the shelf below stays open to both seats.
    z = np.linspace(-0.66, -0.13, 44)
    k = lambda x_, dy: np.c_[np.full(44, x_), y(z) + dy, z]
    side = [k(0.106, -0.003), k(0.1075, 0.0035), k(0.115, 0.0055), k(0.1225, 0.0015), k(0.1265, -0.008), k(0.1265, -0.030), k(0.121, -0.072), k(0.104, -0.088), k(0.0, -0.090)]
    put("in-hide", both(face(skin(side, [2, 3, 3, 3, 3, 3, 2, 3]), (0.4, 1.0, -0.4))))
    put("in-thread", both(thread(k(0.1245, -0.0045), (0.8, 0.6, 0), 200)))
    base = lambda x_, yy: np.c_[np.full(44, x_), np.full(44, yy), z]
    put("in-low", both(face(skin([base(0.0, FLOOR + 0.105), base(0.102, FLOOR + 0.105), base(0.116, FLOOR + 0.128), base(0.122, FLOOR + 0.130), base(0.128, FLOOR + 0.120), base(0.136, FLOOR + 0.0), base(0.138, FLOOR - 0.02)], [3, 2, 2, 2, 4, 1]), (0.5, 0.9, -0.4))))
    put("in-mat", (plate(affinity.translate(rr(0.19, 0.50, 0.02), 0, -0.40), lambda p, h: np.c_[p[:, 0], np.full(len(p), FLOOR + 0.109) + np.reshape(h, -1), p[:, 1]], 0.004, 0.001, 1, h=0.05)))
    # Armrest box, with its lid.
    zb = np.linspace(-0.135, 0.300, 40)
    f = lambda x_, yy: np.c_[np.full(40, x_), np.full(40, yy), zb]
    put("in-low", both(face(skin([f(0.100, 0.768), f(0.112, 0.762), f(0.118, 0.746), f(0.122, 0.60), f(0.130, 0.45), f(0.138, FLOOR - 0.02)], [2, 2, 4, 4, 3]), (0.6, 0.8, 0.1))))
    end = lambda z_, s: np.stack([np.c_[np.linspace(-1, 1, 21) * xx, np.full(21, yy), np.full(21, z_ + dz)] for xx, yy, dz in ((0.100, 0.768, 0.0), (0.112, 0.756, 0.0), (0.122, 0.60, 0.0), (0.138, FLOOR - 0.02, 0.0))])
    put("in-low", face(grid(end(-0.135, -1)), (0, 0.5, -3)), face(grid(end(0.300, 1)), (0, 0.5, 3)))
    lid = rr(0.214, 0.400, 0.028)
    lid = affinity.translate(lid, 0, 0.070)
    crown = lambda p: 0.012 * (1 - np.clip(np.abs(p[:, 0]) / 0.107, 0, 1) ** 4) * (1 - np.clip(np.abs(p[:, 1] - 0.07) / 0.200, 0, 1) ** 8)
    put("in-hide", (plate(lid, lambda p, h: np.c_[p[:, 0], 0.796 + crown(p) + np.reshape(h, -1), p[:, 1]], 0.024, 0.010, 5, h=0.014)))
    r = lid.buffer(-0.016)
    l = A([r.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 400)])
    put("in-thread", stitches(np.c_[l[:, 0], 0.7964 + crown(l), l[:, 1]], np.tile([0, 1.0, 0], (400, 1))))
    # Vents for the back seat.
    put("in-gloss", (plate(rr(0.170, 0.070, 0.008), lambda p, h: np.c_[p[:, 0], 0.640 + p[:, 1], 0.3005 + np.reshape(h, -1) + 0.004], 0.004, 0.001, 2)))
    for g in (-1, 1):
        for i in range(4):
            put("in-low", (plate(affinity.translate(rr(0.064, 0.003, 0.001), g * 0.040, -0.020 + 0.0135 * i), lambda p, h: np.c_[p[:, 0], 0.640 + p[:, 1], 0.3075 + np.reshape(h, -1)], 0.004, 0.0008, 1)))
    return y


# ---------------------------------------------------------------- doors


class Card:
    """A door lining as panels on one shallow surface x(z, y), a little inside the door's skin."""

    def __init__(s, H, part, belt, z0, z1, shift=0.0):
        s.H, s.part, s.z0, s.z1 = H, part, z0, z1
        s.belt = belt
        zz = np.linspace(z0, z1, 7)
        b = at_z(belt, np.clip(zz, belt[:, 2].min(), belt[:, 2].max()))
        rows = []
        for (y, d) in ((0.36, -0.002), (0.45, 0.022), (0.58, 0.040), (0.70, 0.046), (0.80, 0.046), (0.88, 0.040), (0.95, 0.036)):
            rows.append(np.c_[zz, np.full(7, y), b[:, 0] - 0.056 - d + shift])
        rows.append(np.c_[zz, b[:, 1] - 0.025, b[:, 0] - 0.066 + shift])
        rows.append(np.c_[zz, b[:, 1] + 0.004, b[:, 0] - 0.050 + shift])
        K = np.vstack(rows)
        s.f = RBFInterpolator(K[:, :2], K[:, 2], smoothing=2e-4, kernel="thin_plate_spline", degree=1)

    def at(s, p, h):
        return np.c_[s.f(p) - np.reshape(h, -1), p[:, 1], p[:, 0]]

    def panel(s, finish, poly, r=0.0022, h=0.022, lift=0.0, thick=0.010, gap=0.0012):
        poly = poly.buffer(-gap - 0.0004).buffer(0.0004)
        for t in getattr(poly, "geoms", [poly]):
            if t.area > 2e-4:
                m = plate(t, lambda p, k: s.at(p, k + lift), thick, r, 2, h=h)
                s.H.put(s.part, finish, face(m, (-30, 0.9, 0)))

    def top(s, y):
        return lambda z: np.interp(z, s.belt[:, 2], s.belt[:, 1]) + y


def door(H, L, part="door-fr", z0=-0.86, z1=0.245, front=True, shift=0.0):
    belt = even(L["belt"], 200)
    C = Card(H, part, belt, z0, z1, shift)
    n = 60
    z = np.linspace(z0, z1, n)
    w = lambda k: z0 + (z1 - z0) * k
    top = C.top(-0.012)(z)
    sweep = lambda a, b, c: PchipInterpolator([z0, w(0.45), z1], [a, b, c])(z)
    l1 = np.c_[z, sweep(0.945, 0.950, 0.965)]
    l2 = np.c_[z, sweep(0.800, 0.812, 0.838)]
    under = lambda l: sg.Polygon(np.vstack([l, [(z1, 0.0), (z0, 0.0)]]))
    whole = under(np.c_[z, top]).intersection(sg.box(z0, FLOOR + 0.075, z1, 2))
    if not front:  # the wheel arch takes the lower rear corner
        whole = whole.difference(sg.Point(1.42, 0.364).buffer(0.475, quad_segs=32))
    pocket = sg.Polygon([(w(0.10), 0.62), (w(0.12), 0.470), (w(0.20), 0.452), (w(0.72 if front else 0.55), 0.452), (w(0.78 if front else 0.62), 0.49), (w(0.80 if front else 0.66), 0.60), (w(0.76 if front else 0.62), 0.625), (w(0.14), 0.640)]).buffer(-0.02).buffer(0.02)
    rest = sg.Polygon([(w(0.32), 0.90), (w(0.40), 0.815), (z1 + 0.1, 0.835), (z1 + 0.1, 0.735), (w(0.42), 0.725), (w(0.30), 0.80), (w(0.26), 0.895)])
    upper = whole.difference(under(l1))
    middle = under(l1).difference(under(l2)).intersection(whole)
    lower = under(l2).intersection(whole)
    C.panel("in-hide", upper, 0.006, lift=0.006)  # leather above, satin strip, black below, as photographed
    C.panel("in-low", middle, 0.004, lift=0.000)
    C.panel("in-low", lower.difference(pocket), 0.003)
    s = l1.copy()
    H.put(part, "in-satin", tube(C.at(s, np.full(n, 0.0040)), oval(0.0030, 0.0030, 10), up=(1, 0, 0)))
    for d in (-0.010, -0.016):
        q = even(C.at(l1 + [0, d], np.full(n, 0.0024)), 260)
        H.put(part, "in-thread", stitches(q, np.tile([-1.0, 0, 0], (260, 1))))
    # Bin: a well behind the panel, with a lip.
    e = A([pocket.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 96, endpoint=False)])
    c = A(pocket.centroid.coords[0])
    Q = np.stack([C.at(lerp(e, c, k), np.full(96, d)) for k, d in ((0, 0.0), (0.004, -0.0035), (0.012, -0.012), (0.03, -0.030))], 1)
    H.put(part, "in-liner", face(grid(np.concatenate([Q, Q[:1]])), (0.0, c[1], c[0])))
    H.put(part, "in-liner", face(plate(pocket.buffer(-0.002), lambda p, h: C.at(p, h - 0.030), 0.001, 0, 1, h=0.04), (-30, 0.9, 0)))
    # Armrest: a padded shelf that grows out of the lining, with a pull cup and the switches on it.
    za = np.linspace(w(0.30), z1 - 0.004, 46)
    k = np.clip((za - za[0]) / 0.10, 0, 1)
    out = 0.060 * ease(k)
    ya = np.interp(za, [w(0.30), w(0.48), z1], [0.838, 0.824, 0.836])
    base = lambda y: C.f(np.c_[za, y])
    x0 = base(ya)
    rr_ = lambda dx, dy: np.c_[x0 - out * dx, ya + dy, za]
    R = [rr_(-0.05, 0.006), rr_(0.25, 0.006), rr_(0.70, 0.004), rr_(0.94, -0.001), rr_(1.0, -0.012), rr_(0.98, -0.030), rr_(0.86, -0.055), rr_(0.55, -0.075), rr_(0.1, -0.090), rr_(-0.1, -0.092)]
    H.put(part, "in-hide", face(skin(R, [3, 4, 3, 3, 3, 3, 3, 3, 2]), (0.2, 1.2, 0.0)))
    first = np.stack([q[0] for q in R])
    H.put(part, "in-hide", face(grid(np.stack([first, first * [1, 1, 1] + [0.012, 0, -0.002]])), (0.0, 0.9, -9)))
    H.put(part, "in-thread", stitches(even(rr_(0.93, -0.0002)[8:], 200), np.tile(nrm(A([-0.4, 0.9, 0])), (200, 1))))
    zs = w(0.50) if front else w(0.62)
    ys = float(np.interp(zs, za, ya)) + 0.0065
    xs = float(np.interp(zs, za, x0 - out * 0.48))
    tp = lambda p, h: np.c_[xs - p[:, 1], ys + np.reshape(h, -1), zs + p[:, 0] * -1]
    H.put(part, "in-gloss", (plate(rr(0.200 if front else 0.080, 0.046, 0.010), lambda p, h: tp(p, h + 0.0030), 0.005, 0.0015, 3)))
    keys = [(-0.060, 0.0)]

    def key(side, pz, px):
        m = (plate(affinity.translate(rr(0.028, 0.0175, 0.004), pz, px), lambda p, h: tp(p, h + 0.0062 + 0.003 * np.clip((p[:, 0] - pz) / 0.014, 0, 1) ** 2), 0.004, 0.0014, 3, h=0.006))
        v, nn, f = m
        if side < 0:
            m = (v * [-1, 1, 1], nn * [-1, 1, 1], f[:, ::-1])
        H.put(part[:-1] + ("l" if side < 0 else "r") if front else part, "in-low", m, mirror=False)

    if front:
        for pz in (0.045, 0.005):
            for px in (-0.0105, 0.0105):
                key(-1, pz, px)
        key(1, 0.025, 0)
    else:
        for side in (-1, 1):
            key(side, 0.0, 0)
    # The handle that opens the door, in its cup above the armrest.
    hc = A([w(0.22), 0.885])
    cup = affinity.translate(rr(0.120, 0.052, 0.018), *hc)
    H.put(part, "in-dark", face(plate(cup, lambda p, h: C.at(p, h + 0.0045), 0.003, 0.0005, 1, h=0.02), (-30, 0.9, 0)))
    H.put(part, "in-satin2", (plate(affinity.translate(rr(0.096, 0.026, 0.010), hc[0] + 0.004, hc[1] + 0.004), lambda p, h: C.at(p, h + 0.014 - 0.006 * ((p[:, 0] - hc[0]) / 0.05) ** 2), 0.006, 0.002, 3, h=0.012)))
    # Speaker low at the front, tweeter sail behind the mirror.
    sp = A([w(0.07) + 0.02, 0.56]) if front else A([w(0.30), 0.70])
    if front:
        a = A([[z0 + 0.004, C.top(0.006)(z0)], [z0 + 0.150, C.top(0.004)(z0 + 0.15)], [z0 + 0.142, C.top(0.035)(z0 + 0.14)], [z0 + 0.100, C.top(0.075)(z0 + 0.10)]])
        rail = even(L["rail"], 160)
        lim = lambda q: np.interp(q[:, 0], rail[:, 2], rail[:, 1]) - 0.02
        a[:, 1] = np.minimum(a[:, 1], np.maximum(lim(a), C.top(0.004)(a[:, 0])))
        sail = sg.Polygon(a).buffer(-0.003).buffer(0.003)
        if sail.area > 1e-4:
            H.put(part, "in-low", face(plate(sail, lambda p, h: np.c_[at_z(belt, np.clip(p[:, 0], belt[0, 2], None))[:, 0] - 0.062 - (p[:, 1] - 1.05) * 0.30 - np.reshape(h, -1), p[:, 1], p[:, 0]], 0.012, 0.003, 3), (-30, 1.1, 0)))
    return C


if __name__ == "__main__":
    import steering
    import tub

    H = Heap()
    L = {k: A(v, float) for k, v in json.loads((WORK / "lines.json").read_text()).items() if k not in ("band", "hood", "trace")}
    dash(H, L), print(screen(H)), buttons(H), console(H), door(H, L), door(H, L, "cabin", 0.335, 1.02, False), steering.wheel(H, WHEEL["centre"], WHEEL["normal"], WHEEL["up"])
    tub.floor(H), tub.pedals(H), tub.pillars(H, L), tub.headliner(H, L), tub.mirror_inside(H, L), tub.back(H, L)
    import pickle

    pickle.dump(dict(H), open(WORK / "cab.pkl", "wb"))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
