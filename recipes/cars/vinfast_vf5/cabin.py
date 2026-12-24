"""The inside of the VF 5: dash, tablet, vents, wheel, console, doors, in the car's own frame; seats and linings come from tools/vehicles. The README says what was
measured and what is a guess. `fast`: without traced light, to look at shapes. `kept`: with the light of the last run."""
from kit import *
import pickle

import shapely.geometry as sg
import shapely.ops as so
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from shapely import affinity
from vehicles import panels, seats
from vehicles.cabin import across, at_z, buckle, inside, plane, thread, write
from vehicles.cabin import rounded as rr
from vehicles.linings import Card, Linings
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin, stitches

M = {k: A(v, float) for k, v in json.loads((HERE / "measured/cabin_points.json").read_text()).items()}
LINE = {k: A(v, float) for k, v in json.loads((HERE / "measured/cabin_lines.json").read_text()).items()}
UP, BACK = A([0, 1.0, 0]), A([0, 0, 1.0])
FLOOR = 0.325
ASSET = Path(os.environ.get("ASSET", ATUM / "assets/cars/vinfast_vf5"))
SEATS = [[-0.340, -0.020, 0.120], [0.340, -0.020, 0.120]]  # they stood fully forward in the photographs; slid back as somebody drives
BENCH, EYE = 0.955, [-0.335, 1.205, -0.020]
WHEEL = dict(centre=[-0.315, 0.940, -0.385], tilt=np.radians(24), wide=0.372, down=0.152)
flip = lambda p: A(p) * [-1, 1, 1]


def lines():
    """The glass on which the linings hang, from the body's sheets: the right half."""
    D = pickle.load(open(WORK / "sheets.pkl", "rb"))
    at = lambda n: D[n].P.reshape(*D[n].shape, 3)
    W, G, R, S = np.swapaxes(at("screen"), 0, 1), np.swapaxes(at("back"), 0, 1), at("roof"), at("side")
    W = W if W[0, :, 1].mean() < W[-1, :, 1].mean() else W[::-1]
    G = G if G[0, :, 1].mean() < G[-1, :, 1].mean() else G[::-1]
    out = lambda Q: Q if Q[0, 0, 0] < Q[0, -1, 0] else Q[:, ::-1]
    W, G = out(W), out(G)
    by = lambda q, k=2: q[np.argsort(q[:, k])]
    keep = lambda q: by(q[(q[:, 2] > -0.86) & (q[:, 2] < 1.06)])
    g = G[:, : int(G.shape[1] * 0.86)]
    return dict(ws_low=W[0], ws_side=W[::4, int(W.shape[1] * 0.955)], ws_top=W[-1], rg_low=g[2], rg_side=g[::6, -1], rg_top=g[-1], belt=keep(S[:, 0]), rail=keep(S[:, -1]), roof=by(R[0])), (D["screen"], D["back"])


# ---------------------------------------------------------------- dash
N = 90
X = np.linspace(0, 0.705, N)


def rail(name, dy=0.0, dz=0.0):
    q = LINE[name]
    if name == "line":  # its depth came out badly at the far end: it keeps one centimetre behind the strip, as the knobs on it say
        q = np.c_[q[:, :2], np.interp(q[:, 0], LINE["strip1"][:, 0], LINE["strip1"][:, 2]) - 0.010]
    x = np.sqrt(X**2 + 0.04**2) - 0.04  # level across the middle, or both halves meet in a crease
    return np.c_[X, np.interp(x, q[:, 0], q[:, 1]) + dy, np.interp(x, q[:, 0], q[:, 2]) + dz]


def dash(H, G):
    """Rails across the right half, from the windscreen down. The driver's side is its mirror image, as the car for driving on the left shows."""
    put = lambda f, *m: H.put("cabin", f, *m)
    ws = even(G["ws_low"], 200)
    wx = np.minimum(X, 0.680)
    glass = np.c_[X, np.interp(wx, ws[:, 0], ws[:, 1]) - 0.014, np.interp(wx, ws[:, 0], ws[:, 2]) + 0.014]
    seam = rail("seam")
    crest = across([(0, 1.088, -0.985), (0.34, 1.083, -0.985), (0.50, 1.074, -0.960), (0.60, 1.055, -0.905), (0.705, 1.020, -0.860)], X)
    near = across([(0, 1.058, -0.790), (0.30, 1.050, -0.860), (0.50, 1.036, -0.875), (0.60, 1.024, -0.855), (0.705, 1.000, -0.835)], X)
    put("in-dash", face(skin([glass, lerp(glass, crest, 0.55) + UP * 0.010, crest, near, seam + UP * 0.004 - BACK * 0.004, seam], [6, 6, 8, 4, 1]), (0, 3, 1)))
    # the padded shelf that slopes towards the seats, with a dark joint above it
    lip = rail("line", 0.026, 0.004)
    i_ = np.searchsorted(X, 0.17)
    lip[:, 2] = np.where(X < 0.17, np.interp(X, [0, 0.17], [-0.585, lip[i_, 2]]), lip[:, 2])
    k = np.clip((0.690 - X) / 0.05, 0, 1)[:, None] ** 0.5
    put("in-dark", face(skin([seam, seam - UP * 0.005 - BACK * 0.001, seam - UP * 0.006 + BACK * 0.006], [2, 2]), (0, 1.0, 3)))
    put("in-dash", face(skin([seam - UP * 0.006 + BACK * 0.004, seam - UP * 0.007 + BACK * 0.012, lerp(seam, lip, 0.35) + UP * 0.012 * k, lerp(seam, lip, 0.75) + UP * 0.012 * k, lip + UP * 0.002, lip - UP * 0.006 - BACK * 0.001], [2, 4, 5, 4, 2]), (0, 3, 1.5)))
    # the band of vents behind the bright line
    s1, s2 = rail("strip1"), rail("strip2")
    deep = lip - UP * 0.012 - BACK * 0.030
    shelf = s1 - BACK * 0.014 + UP * 0.002
    put("in-liner", face(skin([lip - UP * 0.006 - BACK * 0.001, deep, lerp(deep, shelf, 0.6), shelf, s1], [3, 5, 4, 2]), (0, 0.95, 3)))
    q = X > 0.135
    bar = (rail("line") + BACK * 0.004)[q & (X < 0.625)]
    put("in-chrome", tube(bar, oval(0.0016, 0.0016, 8), up=(0, 1, 0)))
    for x0, x1 in ((0.200, 0.345), (0.505, 0.625)):  # two mouths in it, with a knob each
        z = np.linspace(x0, x1, 30)
        i = lambda r: np.c_[z, np.interp(z, X, r[:, 1]), np.interp(z, X, r[:, 2])]
        t, b = i(lip) - UP * 0.012 - BACK * 0.010, i(s1) + UP * 0.008 - BACK * 0.014
        put("in-dark", face(skin([t, lerp(t, b, 0.5) - BACK * 0.030, b], [4, 4]), (0, 0.92, 3)))
        for v in (0.28, 0.72):
            put("in-low", tube(lerp(t, b, v) + BACK * 0.004, oval(0.0075, 0.0011, 10), up=(0, 0.2, 1)))
        for w in np.linspace(0.08, 0.92, 9):
            p = lerp(t[int(w * 29)], b[int(w * 29)], np.linspace(0, 1, 5)[:, None]) - BACK * 0.012
            put("in-low", tube(p, oval(0.0011, 0.009, 8), up=(0, 0, 1)))
    for p in (M["k1"], M["k2"]):
        put("in-satin", tube([p - BACK * 0.006, p + BACK * 0.013], oval(0.0068, 0.0068, 20), up=(0, 1, 0)))
    # the broad bright strip, which turns up round the outer vent
    n = nrm(A([0, 0.86, 0.5]))
    k = (X > 0.150) & (X < 0.630)
    e1, e2 = s1[k], s2[k]
    grow = ease(np.clip((X[k] - 0.150) / 0.045, 0, 1))[:, None]
    e1 = lerp(e2, e1, grow)
    put("in-satin", face(skin([e1 - n * 0.004, e1 + n * 0.0015, lerp(e1, e2, 0.5) + n * 0.0035, e2 + n * 0.0015, e2 - n * 0.004], [1, 3, 3, 1]), (0, 3, 2)))
    off = BACK * 0.012
    a, b, c = lerp(e1[-1], e2[-1], 0.5) - off * 0.7, M["vo"], A([0.560, 0.951, -0.668])
    ring = even(A([a + [-0.004, 0.001, 0.002], a + [0.014, 0.008, -0.004], b + [0, -0.004, 0], b + [-0.006, 0.020, 0.004], b + [-0.030, 0.034, 0.012], (0.590, 0.955, -0.664), c, c + [-0.030, -0.006, 0.010]]) + off, 60)
    w = np.interp(np.linspace(0, 1, 60), [0, 0.25, 0.5, 0.8, 1], [0.0135, 0.0095, 0.0060, 0.0045, 0.0015])
    put("in-satin", tube(ring, np.stack([oval(q, 0.0045, 16, 3) for q in w]), up=(0, 0.4, 1)))
    # the body below it, out to a fold, then back over the knees
    fold = rail("fold")
    fold[X > 0.62, 1] = fold[np.searchsorted(X, 0.62), 1]
    fold[X > 0.62, 2] = np.interp(X[X > 0.62], [0.62, 0.705], [-0.669, -0.700])
    top = np.where((X > 0.15)[:, None], s2, across([(0, 0.888, -0.520), (0.10, 0.886, -0.522), (0.15, 0.880, -0.532), (0.705, 0.88, -0.6)], X))
    bulge = 0.010 * np.clip((0.66 - X) / 0.1, 0, 1)[:, None]
    body = face(skin([shelf + UP * 0.001, top - n * 0.003, top + BACK * 0.004 - UP * 0.004, lerp(top, fold, 0.45) + (UP + BACK) * bulge * 0.7, fold + UP * 0.012 + BACK * 0.001, fold - UP * 0.004 - BACK * 0.004], [3, 2, 5, 5, 3]), (0, 1.1, 1.5))
    put("in-low", body)
    global lower
    m = body[0][(body[0][:, 0] < 0.25) & (body[0][:, 1] < np.interp(body[0][:, 0], X, top[:, 1]) - 0.001) & (body[0][:, 1] > np.interp(body[0][:, 0], X, fold[:, 1]) - 0.001)]
    m = np.vstack([m, m * [-1, 1, 1]])
    on_, beside = LinearNDInterpolator(m[:, :2], m[:, 2]), NearestNDInterpolator(m[:, :2], m[:, 2])

    def lower(x, y):
        x, y = np.broadcast_arrays(x, y)
        q = np.c_[x.ravel(), y.ravel()]
        z = on_(q)
        return np.where(np.isnan(z), beside(q), z).reshape(x.shape)
    at = lambda y, z: np.c_[X, np.full(N, y), z if np.ndim(z) else np.full(N, z)]
    knee = np.interp(X, [0, 0.14, 0.24, 0.705], [-0.545, -0.555, -0.600, -0.665])
    put("in-low", face(skin([fold - UP * 0.004 - BACK * 0.004, fold - UP * 0.016 - BACK * 0.030, at(0.735, knee), at(0.668, knee - 0.004), at(0.660, knee - 0.016), at(0.640, -0.780), at(0.560, -0.98)], [3, 4, 4, 2, 4, 3]), (0, 0.72, 3)))
    # the glovebox's shut line and grip, on the passenger's side alone
    lid = A([(0.225, 0.672), (0.245, 0.735), (0.285, 0.782), (0.360, 0.792), (0.520, 0.796), (0.640, 0.798)])
    zk = lambda q: np.interp(q[:, 0], X, knee) + np.interp(q[:, 1], [0.735, 0.80], [0.001, -0.004])
    p = even(np.c_[lid, zk(lid)], 60)
    H.put("cabin", "in-dark", tube(p + BACK * 0.0008, oval(0.0012, 0.0012, 6), up=(0, 0, 1)), mirror=False)
    H.put("cabin", "in-dark", plate(affinity.translate(rr(0.085, 0.020, 0.006), 0.330, 0.742), lambda q, h: np.c_[q, zk(q) + np.reshape(h, -1) + 0.0015], 0.004, 0.0010, 2), mirror=False)
    # slots that keep the side windows clear
    c, u = (M["gRi"] + M["gRo"]) / 2, nrm(M["gRo"] - M["gRi"])
    pl, x, y, _ = plane([c[0], 0, c[2]], (0.10, 0.98, 0.16), up=(0, 0, -1))
    c[1] = np.interp(c[2], [-0.875, -0.806], [1.036, 1.012])
    pl, x, y, _ = plane(c + UP * 0.012, (0.16, 0.95, 0.26), up=(0, 0, -1))
    turn = np.degrees(np.arctan2(u @ y, u @ x))
    slot = affinity.rotate(sg.Polygon([(-0.050, -0.013), (0.040, -0.013), (0.050, 0.013), (-0.040, 0.013)]).buffer(-0.003).buffer(0.003), turn, origin=(0, 0))
    put("in-dark", plate(slot, lambda q, h: pl(q, h + 0.0006), 0.003, 0, 1))
    for q in np.linspace(-0.038, 0.038, 6):
        put("in-low", plate(affinity.rotate(affinity.skew(sg.box(q - 0.0045, -0.013, q + 0.0045, 0.013), 25), turn, origin=(0, 0)).intersection(slot), lambda p, h: pl(p, h + 0.0030), 0.004, 0.0012, 2))


lower = None  # where the dash's body stands at a place seen from behind; dash() says it


def middle(H):
    """The mouth under the tablet with its bright line, and the three keys below it."""
    put = lambda f, *m: H.put("cabin", f, *m, mirror=False)
    lay = lambda q, h: np.c_[q[:, 0], q[:, 1], lower(q[:, 0], q[:, 1]) + np.reshape(h, -1)]
    boat = sg.Polygon([(-0.126, 0.884), (0.126, 0.884), (0.112, 0.866), (0.088, 0.842), (0.060, 0.835), (-0.060, 0.835), (-0.088, 0.842), (-0.112, 0.866)]).buffer(-0.010).buffer(0.010)
    put("in-gloss", plate(boat.difference(boat.buffer(-0.008)), lambda q, h: lay(q, h + 0.0125), 0.018, 0.0020, 3, h=0.012))
    hole = boat.buffer(-0.008)
    put("in-dark", plate(hole, lambda q, h: lay(q, h + 0.0055), 0.001, 0, 1, h=0.012))
    x = np.linspace(-0.098, 0.098, 40)
    put("in-chrome", tube(np.c_[x, np.full(40, 0.8655), lower(x, 0.8655) + 0.0100], oval(0.0014, 0.0016, 8), up=(0, 1, 0)))
    for v in (0.852, 0.875):
        x = np.linspace(-0.092, 0.092, 30)
        put("in-low", tube(np.c_[x, np.full(30, v), lower(x, v) + 0.0075], oval(0.0030, 0.0011, 10), up=(0, 0.2, 1)))
    for x in np.linspace(-0.085, 0.085, 11):
        put("in-low", tube(np.c_[np.full(5, x), np.linspace(0.843, 0.876, 5), np.full(5, lower(x, 0.865) + 0.0066)], oval(0.0011, 0.0025, 8), up=(0, 0, 1)))
    p = A([0.0, 0.8655, lower(0, 0.8655)])
    put("in-satin", tube([p + BACK * 0.002, p + BACK * 0.018], oval(0.0068, 0.0068, 20), up=(0, 1, 0)))
    out = sg.Polygon([(-0.100, 0.824), (0.092, 0.824), (0.098, 0.814), (0.080, 0.794), (0.060, 0.787), (-0.066, 0.787), (-0.086, 0.794), (-0.104, 0.812)]).buffer(-0.006).buffer(0.006)
    put("in-dark", plate(out.difference(out.buffer(-0.0012)), lambda q, h: lay(q, h + 0.0008), 0.001, 0, 1, h=0.012))
    bed = sg.Polygon([(-0.076, 0.817), (0.070, 0.817), (0.074, 0.811), (0.058, 0.795), (0.050, 0.792), (-0.056, 0.792), (-0.064, 0.795), (-0.080, 0.811)]).buffer(-0.004).buffer(0.004)
    put("in-satin2", plate(bed.buffer(0.0012).difference(bed), lambda q, h: lay(q, h + 0.0026), 0.003, 0.0005, 2, h=0.012))
    for a, b in ((-0.080, -0.033), (-0.031, 0.027), (0.029, 0.076)):
        put("in-gloss", plate(bed.intersection(sg.box(a, 0, b, 2)).buffer(-0.0004), lambda q, h: lay(q, h + 0.0034), 0.004, 0.0010, 2, h=0.012))
    icon = lambda f, g: put(f, plate(g, lambda q, h: lay(q, h + 0.0037), 0.0002, 0, 1))
    icon("in-red", affinity.translate(sg.Polygon([(-0.0055, -0.0045), (0.0055, -0.0045), (0, 0.0055)]).difference(sg.Polygon([(-0.0034, -0.0033), (0.0034, -0.0033), (0, 0.0030)])), 0.050, 0.804))
    icon("in-icon", affinity.translate(sg.Point(0, 0).buffer(0.0040).difference(sg.Point(0, 0).buffer(0.0031)).difference(sg.box(-0.0011, 0.001, 0.0011, 0.01)).union(sg.box(-0.0005, 0.0006, 0.0005, 0.0050)), -0.002, 0.7985))
    icon("in-icon", affinity.translate(rr(0.0090, 0.0060, 0.0012).difference(rr(0.0070, 0.0040, 0.0006)).union(sg.box(-0.0030, 0.0042, 0.0030, 0.0049)), -0.054, 0.803))


TABLET = [(-0.127, -0.022), (-0.121, 0.004), (-0.097, 0.060), (-0.087, 0.0695), (0.087, 0.0695), (0.097, 0.060), (0.121, 0.004), (0.127, -0.022), (0.119, -0.040), (0.100, -0.058), (0.090, -0.0625), (-0.090, -0.0625), (-0.100, -0.058), (-0.119, -0.040)]


def screen(H):
    """The tablet of 8 inches before the dash: widest below its middle, with a bright edge. Measured: its corners."""
    c = A([0.0, 0.960, -0.545])
    t = np.radians(9)  # leaning back
    at, x, y, n = plane(c, (0, np.sin(t), np.cos(t)))
    put = lambda f, m: H.put("cabin", f, outward(m), mirror=False)
    shape = sg.Polygon(TABLET).buffer(-0.012).buffer(0.012, quad_segs=8)
    put("in-gloss", plate(shape.buffer(-0.0025), at, 0.003, 0.0010, 3))
    put("in-satin", plate(shape, lambda p, h: at(p, h - 0.0006), 0.011, 0.0022, 4))
    put("in-low", plate(affinity.scale(shape.buffer(-0.006), -1, 1, origin=(0, 0)), lambda p, h: at(p * [-1, 1], -0.0115 - h), 0.010, 0.006, 4))
    put("in-low", tube([c - n * 0.014 - y * 0.02, c - n * 0.050 - y * 0.035, c - n * 0.090 - y * 0.05], oval(0.070, 0.022, 24, 4)))
    # The picture keeps clear of the slanting corners.
    return dict(center=(c + n * 0.0004 + y * 0.004).round(4).tolist(), right=x.round(4).tolist(), up=y.round(4).tolist(), size=[0.172, 0.100], bounce=0.25)


def meter(H):
    """The driver's own screen under a hood: narrower above than below. Its corners are measured in two photographs, a wheel hides the rest."""
    c, t = A([-0.315, 0.996, -0.630]), np.radians(20)
    at, x, y, n = plane(c, (0, np.sin(t), np.cos(t)))
    put = lambda f, m: H.put("cabin", f, m, mirror=False)
    p = sg.Polygon([(-0.082, 0.042), (0.082, 0.042), (0.110, -0.045), (-0.110, -0.045)]).buffer(-0.010).buffer(0.010, quad_segs=8)
    put("in-gloss", plate(p.buffer(-0.004), at, 0.003, 0.0010, 3))
    put("in-low", plate(p.difference(p.buffer(-0.0055)), lambda q, h: at(q, h + 0.010), 0.022, 0.0025, 4, h=0.02))
    loop = lambda g: A([g.exterior.interpolate(q, normalized=True).coords[0] for q in np.linspace(0, 1, 60)])
    m = grid(np.stack([at(loop(p.buffer(-d)), np.full(60, h)) for d, h in ((0.0, -0.006), (0.004, -0.035), (0.020, -0.070))]))
    put("in-low", m), put("in-low", (m[0], -m[1], m[2][:, ::-1]))
    dial = lambda f, g: put(f, plate(g, lambda q, h: at(q, h + 0.0004), 0.0002, 0, 1))
    # a nought for the speed, a line on both sides: a car at rest
    dial("in-icon", rr(0.014, 0.022, 0.005).difference(rr(0.0085, 0.0165, 0.003)))
    dial("in-icon", affinity.translate(rr(0.040, 0.0016, 0.0005), -0.058, -0.030)), dial("in-icon", affinity.translate(rr(0.040, 0.0016, 0.0005), 0.058, -0.030))


# ---------------------------------------------------------------- wheel
def wheel(H):
    """A round pad with a disc in it, keys to both sides between bright edges, a foot like an open V, a rim that is flat below."""
    t, R, r = WHEEL["tilt"], WHEEL["wide"] / 2, 0.0165
    c = A(WHEEL["centre"])
    at, x, y, w = plane(c, (0, np.sin(t), np.cos(t)))
    put = lambda f, *m: H.put("steer", f, *m, mirror=False)
    mm = lambda P: sg.Polygon([(a / 1000, b / 1000) for a, b in P])
    sym = lambda P: mm(P + [(-a, b) for a, b in P[::-1]])
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    ring = sg.Polygon(np.c_[(R - r) * np.cos(a), (R - r) * np.sin(a)]).intersection(sg.box(-1, r - WHEEL["down"], 1, 1)).buffer(-0.050).buffer(0.050, quad_segs=24)
    P = A([ring.exterior.interpolate(q, normalized=True).coords[0] for q in np.linspace(0, 1, 220, endpoint=False)])
    P = P if sg.LinearRing(P).is_ccw else P[::-1]
    deg = np.degrees(np.arctan2(P[:, 1], P[:, 0]))
    thumb = np.exp(-(((deg - 32) / 13) ** 2)) + np.exp(-(((deg - 148) / 13) ** 2))
    sec = np.stack([oval(r + 0.0035 * q, r - 0.0015 + 0.001 * q, 30, 2.4) for q in thumb])
    put("in-rimhide", tube(at(P, np.zeros(len(P))), sec, up=w, closed=True))
    deep = lambda p: -0.018 + 0.010 * np.clip((np.abs(p[:, 0]) - 0.08) / 0.080, 0, 1) ** 2
    for s in (1, -1):
        way = lambda g: affinity.scale(g, s, 1, origin=(0, 0))
        arm = way(mm([(48, 52), (84, 45), (128, 44), (150, 32), (166, 10), (164, -12), (148, -30), (120, -40), (84, -40), (48, -46)]).buffer(-0.005).buffer(0.005))
        put("in-hub", plate(arm, lambda p, h: at(p, deep(p) + h), 0.020, 0.004, 4, h=0.010))
        bed = way(mm([(86, 32), (124, 33), (142, 24), (153, 6), (150, -10), (138, -24), (118, -30), (86, -28)]).buffer(-0.003).buffer(0.003))
        put("in-gloss", plate(bed, lambda p, h: at(p, deep(p) + 0.0024 + h), 0.005, 0.0010, 2, h=0.010))
        for q in ([(86, 32), (124, 33), (142, 24), (153, 6)], [(153, 0), (150, -10), (138, -24), (118, -30), (86, -28)]):  # its bright edges, above and below
            e = even(A([(s * u / 1000, v / 1000) for u, v in q]), 40)
            put("in-satin", tube(at(e, deep(e) + 0.0026), np.stack([oval(0.0030 * k, 0.0016, 10, 3) for k in np.interp(np.linspace(0, 1, 40), [0, 0.3, 1], [0.5, 1.0, 1.0] if q[0][0] == 86 else [1.0, 1.0, 0.5])]), up=w))
        key = lambda f, g, h_: put(f, plate(g, lambda p, h: at(p, deep(p) + h_ + h), 0.004, 0.0012, 3, h=0.010))
        key("in-hub", affinity.translate(rr(0.044, 0.028, 0.009), s * 0.120, 0.012), 0.0046)
        key("in-gloss", affinity.translate(rr(0.0155, 0.0115, 0.003), s * 0.120, 0.012), 0.0062)
        for cx, wd in ((0.099, 0.021), (0.119, 0.016), (0.136, 0.014)):
            key("in-hub", affinity.translate(rr(wd, 0.0105, 0.002), s * cx, -0.0145), 0.0044)
        icon = lambda g: put("in-icon", plate(g, lambda p, h: at(p, deep(p) + 0.0066 + h), 0.0002, 0, 1))
        for dx, dy, turn in ((-0.0165, 0, 180), (0.0165, 0, 0), (0, 0.0100, 90), (0, -0.0100, -90)):
            icon(affinity.translate(affinity.rotate(sg.Polygon([(-0.0009, 0.0014), (0.0010, 0), (-0.0009, -0.0014)]), turn, origin=(0, 0)), s * 0.120 + dx, 0.012 + dy))
    foot = sym([(0, -60), (58, -58), (50, -100), (42, -124), (32, -148), (0, -148)]).buffer(-0.003).buffer(0.003)
    hole = sym([(0, -74), (34, -76), (30, -100), (22, -122), (0, -122)]).buffer(-0.004).buffer(0.004)
    put("in-low", plate(foot.difference(hole), lambda p, h: at(p, -0.013 + h), 0.018, 0.004, 4))
    disc = sg.Point(0, 0).buffer(0.0820, quad_segs=32)
    put("in-dark", plate(disc.buffer(0.0025), lambda p, h: at(p, -0.010 + h), 0.034, 0.002, 2))
    prof = [(0.0004, 0.0165), (0.020, 0.0163), (0.035, 0.0156), (0.0462, 0.0146), (0.0474, 0.0136), (0.0480, 0.0118), (0.0490, 0.0118), (0.0498, 0.0138), (0.0510, 0.0150), (0.060, 0.0138), (0.070, 0.0105), (0.077, 0.0060), (0.0812, 0.0010), (0.0826, -0.0060), (0.0826, -0.0160)]
    a = np.linspace(0, 2 * np.pi, 97)
    put("in-hub", face(grid(np.stack([at(q * np.c_[np.cos(a), np.sin(a)], np.full(97, h)) for q, h in prof])), c + w * 0.4))
    dome = lambda p: np.interp(np.hypot(*p.T), [q for q, _ in prof], [h for _, h in prof])
    vee = [(-22, 20), (-18, 21), (-3.5, -10), (0, -15.5), (3.5, -10), (18, 21), (22, 20), (19.5, 13), (5, -18), (0, -25), (-5, -18), (-19.5, 13)]
    put("in-chrome", plate(mm(vee), lambda p, h: at(p, dome(p) + 0.0045 + h), 0.006, 0.0020, 5, h=0.003))
    k = np.linspace(0, 1, 9)[:, None]
    fix = lambda f, m: H.put("cabin", f, m, mirror=False)
    fix("in-low", tube(c - w * (0.045 + k * 0.20) - UP * k * 0.012 - UP * 0.010, np.stack([oval(lerp(0.060, 0.075, q), lerp(0.050, 0.058, q), 32, 2.8) for q in k[:, 0]]), up=(0, 1, 0)))
    for s in (-1, 1):
        q = np.linspace(0, 1, 26)
        big = np.interp(q, [0, 0.45, 0.60, 0.95, 1], [0.6, 0.6, 1.0, 1.0, 0.9])
        fix("in-low", tube(at(np.c_[s * lerp(0.05, 0.190, q), 0.024 + 0.030 * q], -0.062 + 0.012 * q), np.stack([oval(0.0130 * z, 0.0130 * z, 28, 2.4) for z in big]), up=w))
        e = at(A([[s * 0.1905, 0.0541], [s * 0.1925, 0.0545]]), A([-0.050, -0.050]))
        fix("in-satin", tube(e, oval(0.0112, 0.0112, 24, 2.4), up=w))
    return dict(pivot=c.round(4).tolist(), axis=w.round(4).tolist(), radius=round(R, 4), section=r, tilt=round(-float(t), 4))


# ---------------------------------------------------------------- console
def console(H):
    """The stack under the dash, and a slim console that swells up at its front for the turning knob; hand brake, socket, cups."""
    put = lambda f, *m: H.put("cabin", f, *m, mirror=False)
    two = lambda f, *m: H.put("cabin", f, *m)
    y = np.linspace(0, 1, 7)
    rows_ = [np.c_[np.linspace(-1, 1, 25) * np.interp(k, [0, 1], [0.128, 0.092]), np.full(25, lerp(0.775, FLOOR - 0.02, k)), np.interp(k, [0, 0.4, 1], [-0.530, -0.560, -0.590]) - 0.030 * np.abs(np.linspace(-1, 1, 25)) ** 6] for k in y]
    put("in-low", face(grid(np.stack(rows_)), (0, 0.6, 3)))
    two("in-low", face(skin([np.c_[np.interp(y, [0, 1], [0.128, 0.092]), lerp(0.775, FLOOR - 0.02, y), np.interp(y, [0, 0.4, 1], [-0.560, -0.590, -0.620]) - d] for d in (0.0, 0.25)], 3), (3, 0.6, -0.7)))
    top = lambda z: np.interp(z, [-0.505, -0.490, -0.460, -0.420, -0.345, -0.300, -0.250, -0.10, 0.10, 0.30], [0.640, 0.664, 0.680, 0.684, 0.672, 0.640, 0.612, 0.592, 0.585, 0.585])
    half = lambda z: np.interp(z, [-0.505, -0.495, -0.475, -0.440, -0.35, -0.20, 0.30], [0.030, 0.050, 0.064, 0.073, 0.078, 0.081, 0.082])
    z = np.r_[np.linspace(-0.505, -0.44, 12), np.linspace(-0.43, 0.30, 46)]
    row = lambda k, dy, dx=0.0: np.c_[half(z) * k + dx, top(z) + dy, z]
    for s in (1,):
        two("in-low", face(skin([row(0, 0.004), row(0.45, 0.003), row(0.80, 0.0), row(0.95, -0.006), row(1.0, -0.018), np.c_[half(z) * 1.05 + 0.004, lerp(top(z), np.full(len(z), 0.40), 0.5), z], np.c_[half(z) * 1.08 + 0.010, np.full(len(z), FLOOR - 0.02), z]], [3, 3, 2, 3, 5, 4]), (0.5, 1.2, -0.1)))
    end = np.stack([np.c_[np.linspace(-1, 1, 15) * 0.080 * k, np.full(15, v), np.full(15, 0.30 + d)] for k, v, d in ((0.95, 0.585, 0), (1.0, 0.570, 0.006), (1.08, FLOOR - 0.02, 0.0))])
    put("in-low", face(grid(end), (0, 0.5, 3)))
    deck = lambda p, h: np.c_[p[:, 0], top(p[:, 1]) + 0.004 + np.reshape(h, -1), p[:, 1]]
    # the knob on its glossy plate, R N D before it
    c = A([M["dial"][0] * 0, -0.392])
    slab_ = sg.Polygon([(-0.040, -0.462), (0.040, -0.462), (0.058, -0.440), (0.060, -0.362), (0.046, -0.338), (-0.046, -0.338), (-0.060, -0.362), (-0.058, -0.440)]).buffer(-0.012).buffer(0.012, quad_segs=8)
    put("in-gloss", plate(slab_, lambda p, h: deck(p, h + 0.0015), 0.005, 0.0016, 3, h=0.012))
    n = nrm(A([0, 1.0, 0.18]))
    pl = plane([c[0], top(c[1]) + 0.005, c[1]], n, up=(0, 0, -1))[0]
    a = np.linspace(0, 2 * np.pi, 61)
    turned = lambda f, prof: put(f, face(grid(np.stack([pl(q * np.c_[np.cos(a), np.sin(a)], np.full(61, h)) for q, h in prof])), pl(A([[0, 0]]), A([0.0]))[0] + n * 0.03 if prof[-1][0] < 0.01 else pl(A([[0, 0]]), A([0.012]))[0]))
    m = grid(np.stack([pl(q * np.c_[np.cos(a), np.sin(a)], np.full(61, h)) for q, h in [(0.0300, 0.0), (0.0300, 0.004), (0.0270, 0.006), (0.0270, 0.020), (0.0262, 0.0225), (0.0235, 0.0232)]]))
    g_ = pl(A([[0, 0]]), A([0.011]))[0]
    put("in-satin", (m[0], nrm(m[0] - g_) if False else np.where(((m[0] - g_) * m[1]).sum(1, keepdims=True) < 0, -m[1], m[1]), m[2] if ((m[0][m[2][0, 0]] - g_) @ np.cross(m[0][m[2][0, 1]] - m[0][m[2][0, 0]], m[0][m[2][0, 2]] - m[0][m[2][0, 0]])) > 0 else m[2][:, ::-1]))
    turned("in-gloss", [(0.0236, 0.0228), (0.0225, 0.0236), (0.0004, 0.0238)])
    for q in np.linspace(0, 2 * np.pi, 56, endpoint=False):
        put("in-satin2", tube(pl(np.tile(0.0272 * A([np.cos(q), np.sin(q)]), (2, 1)), A([0.0068, 0.0185])), oval(0.0008, 0.0008, 5), up=(1, 0, 0)))
    LET = dict(R=[(0, 0, 0, 1), (0, 1, 0.6, 1), (0.6, 1, 0.6, 0.5), (0.6, 0.5, 0, 0.5), (0.25, 0.5, 0.65, 0)], N=[(0, 0, 0, 1), (0, 1, 0.65, 0), (0.65, 0, 0.65, 1)], D=[(0, 0, 0, 1), (0, 1, 0.4, 1), (0.4, 1, 0.65, 0.75), (0.65, 0.75, 0.65, 0.25), (0.65, 0.25, 0.4, 0), (0.4, 0, 0, 0)])
    for k, x0 in zip("RND", (-0.021, 0, 0.021)):
        g = so.unary_union([sg.LineString([(p, q), (r_, s)]).buffer(0.09, cap_style="square") for p, q, r_, s in LET[k]])
        g = affinity.scale(affinity.translate(g, -0.32, -0.5), 0.0075, -0.0085, origin=(0, 0))
        put("in-icon", plate(affinity.translate(g, x0, -0.4365), lambda p, h: deck(p, h + 0.0019), 0.0002, 0, 1))
    # socket under its cap, two cups, the hand brake on the driver's side
    put("in-rubber", plate(sg.Point(0.030, -0.262).buffer(0.017).union(affinity.translate(rr(0.016, 0.012, 0.002), 0.030, -0.283)), lambda p, h: deck(p, h + 0.003), 0.006, 0.0015, 3, h=0.006))
    for cz in (-0.165, -0.080):
        hole = sg.Point(0.034, cz).buffer(0.034, quad_segs=12)
        e = A(hole.exterior.coords)[:-1]
        put("in-dark", plate(hole, lambda p, h: deck(p, h + 0.0004), 0.0010, 0, 1, h=0.012))
        put("in-low", tube(deck(e, np.full(len(e), 0.0010)), oval(0.0028, 0.0016, 8), closed=True))
    x = -0.042
    lever = even(A([(x, 0.605, 0.040), (x, 0.632, -0.030), (x, 0.664, -0.120), (x, 0.690, -0.205), (x, 0.694, -0.218)]), 40)
    q = np.linspace(0, 1, 40)
    put("in-low", tube(lever, np.stack([oval(lerp(0.0125, 0.0150, np.sin(np.pi * k)), lerp(0.0150, 0.0175, np.sin(np.pi * k)), 22, 2.6) for k in q]), up=(0, 1, 0)))
    put("in-satin", tube([(x, 0.693, -0.216), (x, 0.697, -0.232)], oval(0.0085, 0.0080, 18, 3), up=(0, 1, 0)))
    b = lambda k, y_, z_: np.c_[x + 0.036 * k * np.cos(a), np.full(61, y_), z_ + 0.062 * k * np.sin(a)]
    fall = 1 + 0.05 * np.sin(a * 9)[:, None]
    boot = [b(1.0, 0.590, 0.005), b(0.86, 0.606, -0.002), b(0.62, 0.622, -0.012), b(0.36, 0.636, -0.024)]
    mid_ = lambda p: p.mean(0) + (p - p.mean(0)) * fall
    put("in-hide", face(grid(np.stack([boot[0], mid_(boot[1]), mid_(boot[2]), boot[3]])), (x, 0.80, 0.0)))


# ---------------------------------------------------------------- doors
def door(H, G, part="door-fr", z0=-0.835, z1=0.135, front=True):
    """A dark pad above, a scooped place for the handle, a boat-shaped rest with the window's key, a bin with the speaker. Seen in one photograph, placed by eye."""
    belt = even(G["belt"], 200)
    C = Card(H, part, belt, z0, z1)
    w = lambda k: z0 + (z1 - z0) * k
    z = np.linspace(z0, z1, 60)
    under = lambda l: sg.Polygon(np.vstack([l, [(l[-1][0], 0.0), (l[0][0], 0.0)]]))
    whole = under(np.c_[z, C.top(-0.010)(z)]).intersection(sg.box(z0, FLOOR + 0.075, z1, 2))
    if not front:
        whole = whole.difference(sg.Point(AXLE, 0.322).buffer(0.415, quad_segs=32))
    ringed = lambda g, n: A([g.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n, endpoint=False)])
    pad = under(np.c_[z, np.interp(z, [z0, w(0.5), z1], [0.985, 0.970, 0.985])])
    cup = sg.Polygon([(w(0.20), 0.945), (w(0.30), 0.952), (w(0.60), 0.918), (w(0.58), 0.888), (w(0.36), 0.878), (w(0.25), 0.905)]).buffer(-0.010).buffer(0.010)
    boat = sg.Polygon([(w(0.13), 0.745), (w(0.22), 0.778), (w(0.45), 0.782), (w(0.97), 0.775), (w(0.97), 0.672), (w(0.55), 0.668), (w(0.28), 0.690), (w(0.16), 0.722)]).buffer(-0.015).buffer(0.015)
    sp = sg.Point(w(0.17), 0.545).buffer(0.078, quad_segs=24)
    pocket = sg.Polygon([(w(0.32), 0.560), (w(0.32), 0.455), (w(0.40), 0.440), (w(0.86), 0.440), (w(0.92), 0.500), (w(0.92), 0.570), (w(0.60), 0.585)]).buffer(-0.02).buffer(0.02)
    if not front:
        pocket, sp = pocket.intersection(sg.box(z0, 0, w(0.55), 2)), affinity.scale(sp, 0.8, 0.8)
    C.panel("in-dash", whole.difference(pad), 0.006, lift=0.006)
    edge = C.at(np.c_[z, C.top(-0.010)(z)], np.full(60, 0.004))  # over to the frame of the window
    H.put(part, "in-dash", face(skin([at_z(belt, z) - [0.016, 0.004, 0], lerp(at_z(belt, z) - [0.016, 0, 0], edge, 0.6) + UP * 0.002, edge], [2, 2]), (0, 9, 0)))
    C.panel("in-low", pad.intersection(whole).difference(so.unary_union([cup, boat, pocket, sp]).buffer(0.0005)), 0.003)
    C.panel("in-dark", cup, 0.002, lift=-0.018)
    for g, deep in ((cup, -0.018),):
        e = ringed(g, 80)
        Q = np.stack([C.at(e, np.full(80, d)) for d in (0.001, deep)], 1)
        H.put(part, "in-low", face(grid(np.concatenate([Q, Q[:1]])), (0, 0.92, w(0.4))))
    hc = A([w(0.42), 0.912])
    H.put(part, "in-satin2", plate(affinity.rotate(affinity.translate(rr(0.150, 0.020, 0.008), *hc), -7), lambda p, h: C.at(p, h + 0.004 - 0.004 * ((p[:, 0] - hc[0]) / 0.07) ** 2), 0.006, 0.0022, 4, h=0.012))
    H.put(part, "in-gloss", plate(affinity.translate(rr(0.024, 0.016, 0.003), w(0.29), 0.925), lambda p, h: C.at(p, h - 0.010), 0.006, 0.0015, 2))
    C.panel("in-liner", sp.buffer(-0.004), 0.002, lift=0.002)
    H.put(part, "in-low", tube(C.at(ringed(sp, 120), np.full(120, 0.0030)), oval(0.0034, 0.0026, 10, 3), up=(1, 0, 0), closed=True))
    e, c = ringed(pocket, 96), A(pocket.centroid.coords[0])
    Q = np.stack([C.at(lerp(e, c, k), np.full(96, d)) for k, d in ((0, 0.0), (0.004, -0.004), (0.012, -0.014), (0.03, -0.034))], 1)
    H.put(part, "in-liner", face(grid(np.concatenate([Q, Q[:1]])), (0.0, c[1], c[0])), face(plate(pocket.buffer(-0.002), lambda p, h: C.at(p, h - 0.034), 0.001, 0, 1, h=0.04), (-30, 0.9, 0)))
    # the rest: a boat that stands out of the door, padded behind, glossy round the key ahead
    za = np.linspace(w(0.15), z1 - 0.006, 46)
    out = 0.012 + 0.052 * ease(np.clip((za - za[0]) / 0.16, 0, 1))
    ya = np.interp(za, [w(0.15), w(0.40), z1], [0.752, 0.748, 0.756])
    x0 = C.f(np.c_[za, ya])
    q = lambda dx, dy: np.c_[x0 - out * dx, ya + dy, za]
    H.put(part, "in-low", face(skin([q(-0.05, 0.026), q(0.06, 0.018), q(0.12, 0.002), q(0.55, -0.002), q(0.86, 0.003), q(0.98, -0.004), q(1.0, -0.016)], [3, 3, 3, 3, 3, 3]), (0.2, 1.2, 0.0)))
    H.put(part, "in-low", face(skin([q(1.0, -0.016), q(0.95, -0.042), q(0.60, -0.066), q(0.1, -0.080), q(-0.1, -0.082)], [3, 3, 3, 2]), (-0.2, 0.4, 0.0)))
    H.put(part, "in-satin2", tube(even(q(1.0, -0.010)[2:], 60), oval(0.0028, 0.0016, 8, 3), up=(-1, 0, 0)))
    pd = za > w(0.62)
    H.put(part, "in-cloth", face(skin([(q(0.10, 0.004))[pd], (q(0.30, 0.013))[pd], (q(0.70, 0.013))[pd], (q(0.93, 0.004))[pd], (q(0.97, -0.004))[pd]], [3, 4, 3, 2]), (0.2, 1.2, 0.0)))
    zs = w(0.42)
    ys, xs = float(np.interp(zs, za, ya)), float(np.interp(zs, za, x0 - out * 0.50))
    tp = lambda p, h: np.c_[xs - p[:, 1], ys + np.reshape(h, -1), zs - p[:, 0]]
    H.put(part, "in-gloss", plate(rr(0.130 if front else 0.070, 0.034, 0.008), lambda p, h: tp(p, h + 0.0040), 0.006, 0.0015, 3))
    for side, pz, px in ([(-1, a, b) for a in (0.024, -0.010) for b in (-0.008, 0.008)] + [(1, 0.010, 0)]) if front else ((-1, 0, 0), (1, 0, 0)):  # four windows for the driver
        v, n, f = plate(affinity.translate(rr(0.026, 0.0135, 0.003), pz, px), lambda p, h: tp(p, h + 0.0070 + 0.003 * np.clip((p[:, 0] - pz) / 0.013, 0, 1) ** 2), 0.004, 0.0014, 3, h=0.006)
        m = (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]) if side < 0 else (v, n, f)
        H.put(part[:-1] + ("l" if side < 0 else "r") if front else part, "in-low", m, mirror=False)


def finishes():
    hide = lambda c, r, relief=1.0, size=0.30, **k: inside(c, r, "hide", size, relief, 0.35, **k)
    return {
        "in-hide": hide("#2f3132", 0.50), "in-perf": hide("#303233", 0.52), "in-dash": hide("#3c3d3f", 0.66, 1.0, 0.18), "in-low": hide("#323335", 0.68, 0.9, 0.16), "in-hub": hide("#2b2c2e", 0.58, 1.4, 0.12), "in-rimhide": hide("#28292b", 0.52, 1.0, 0.20),
        "in-cloth": inside("#8c8a86", 0.95, "melange", 0.20, 1.2, 0.8), "in-carpet": inside("#2b2b2d", 1.0, "carpet", 0.22, 1.8, 1.4), "in-mat": inside("#303032", 1.0, "carpet", 0.14, 1.6, 1.3),
        "in-satin": inside("#c2c3c5", 0.30, metal=1.0), "in-chrome": inside("#d5d8da", 0.10, metal=1.0), "in-satin2": inside("#9b9ca0", 0.36, metal=1.0), "in-gloss": inside("#060607", 0.09), "in-dark": inside("#050506", 0.6), "in-liner": inside("#29292b", 0.8),
        "in-thread": inside("#c9c8c4", 0.75), "in-webbing": inside("#2a2a2c", 0.8, "linen", 0.05, 1.4, 0.6), "in-rubber": inside("#262627", 0.8), "in-strip": dict(kind="lamp"), "in-lamp": dict(kind="lamp", pigment="#d8d4c8", glow="#ffe9c8"),
        "in-icon": dict(kind="lamp", pigment="#c9cacb", glow="#eef4ff", power=0.35), "in-red": dict(kind="lamp", pigment="#b0170f", glow="#ff2a18", power=0.35),
    }  # fmt: skip


class Shorter:
    """linings.back() draws the boot of a longer car. This hands it our glass as that car would have it, and brings what it makes back to our size."""

    THERE, HERE = [-2.0, 0.30, 1.00, 1.26, 1.42, 1.93, 2.12], [-2.0, 0.30, 0.830, 1.055, 1.190, 1.570, 1.690]
    WIDE = 0.93

    def __init__(s, heap):
        s.heap = heap

    def there(s, q):
        return np.c_[q[:, 0] / s.WIDE, q[:, 1], np.interp(q[:, 2], s.HERE, s.THERE)]

    def put(s, part, finish, *meshes, mirror=True):
        s.heap.put(part, finish, *[(np.c_[m[0][:, 0] * s.WIDE, m[0][:, 1], np.interp(m[0][:, 2], s.THERE, s.HERE)], *m[1:]) for m in meshes], mirror=mirror)


def build(G, panes):
    pane, window = panes
    H = Heap()
    dash(H, G), middle(H), meter(H), console(H), door(H, G), door(H, G, "cabin", 0.200, 0.93, False)
    display, steer = screen(H), wheel(H)
    F = panels.Flat(pane)
    U, V = F.pu[-1], F.pv[-1]
    whole = sg.box(0, 0, U, V)
    v, n, f = panels.cut(pane, F, whole.difference(sg.box(-1, 0.060, U - 0.036, V - 0.030).buffer(-0.03).buffer(0.03)).intersection(whole), gap=0, inset=0.011, radius=0.0005, depth=0.001)
    H.put("cabin", "in-dark", (v, -n, f[:, ::-1]), (v - n * 0.0004, n, f))
    T = Linings(H, G, FLOOR, SEATS[0][0], wide=0.93, ahead=0.05, behind=-0.10)
    T.ground(), T.pedals(), T.pillars(split=(0.135, 0.205))
    cloth = G["roof"] - UP * (0.022 + 0.016 * np.clip((-0.12 - G["roof"][:, 2:]) / 0.22, 0, 1))  # this roof falls away to its sides and front more than the common headliner
    T.L = dict(G, roof=cloth)
    T.headliner(hole=(0.44, -0.15, 0.85))
    # over the front wheels' wells, which reach into the corners of the footwells
    t = np.linspace(-0.35, 1.75, 26)
    arch = lambda r, x_: np.c_[np.full(26, x_), 0.322 + r * np.sin(t), -AXLE + r * np.cos(t)]
    H.put("cabin", "in-carpet", face(skin([arch(0.15, 0.500), arch(0.40, 0.500), arch(0.440, 0.520), arch(0.445, 0.600), arch(0.445, 0.745)], [4, 3, 3, 4]), (0.2, 0.9, -0.5)))
    # between the dash's ends and the doors, where the body's paint would show
    y = np.linspace(0.70, 1.062, 9)
    H.put("cabin", "in-low", face(grid(np.stack([np.c_[np.full(9, q), y, np.full(9, z)] for q, z in ((0.640, -0.815), (0.690, -0.822), (0.735, -0.835), (0.790, -0.850))])), (0.3, 0.9, 0.5)))
    # cloth where the common headliner leaves the body's back open: over the side windows, over the rear window, and on the rear pillars
    z = np.linspace(-0.40, 1.00, 40)
    q = at_z(even(G["rail"], 200), z)
    top = lambda x, z_: np.interp(z_, cloth[:, 2], cloth[:, 1]) - 0.036 - 0.030 * (x / 0.6) ** 2
    H.put("cabin", "in-cloth", face(skin([q + [-0.030, -0.016, 0], q + [-0.044, 0.004, 0], np.c_[q[:, 0] - 0.070, lerp(q[:, 1] + 0.020, top(q[:, 0] - 0.070, z), 0.7), z], np.c_[np.full(40, 0.455), top(0.455, z) - 0.001, z]], [3, 4, 4]), (0, 1.0, 0.3)))
    g = even(G["rg_top"], 24)
    z1 = float(G["rg_top"][-1, 2]) - 0.035
    H.put("cabin", "in-cloth", face(skin([np.c_[g[:, 0], top(g[:, 0], z1), np.full(24, z1)], np.c_[g[:, 0], lerp(top(g[:, 0], z1), g[:, 1], 0.4) - 0.006, lerp(np.full(24, z1), g[:, 2], 0.55)], g + [0, -0.014, -0.016]], [4, 4]), (0, 1.0, 0.8)))
    k = np.linspace(0, 1, 9)[:, None]
    rows_ = [lerp(A([0.632, 1.180, 0.930]), A([0.545, 1.175, 1.500]), k), lerp(A([0.612, 1.290, 1.010]), A([0.535, 1.290, 1.400]), k), lerp(A([0.560, 1.395, 1.040]), A([0.520, 1.385, 1.235]), k)]
    H.put("cabin", "in-cloth", face(skin(rows_, [5, 5]), (0, 1.1, 1.0)))
    # the black print round the rear window
    R = panels.Flat(window)
    U2, V2 = R.pu[-1], R.pv[-1]
    all_ = sg.box(0, 0, U2, V2)
    v, n, f = panels.cut(window, R, all_.difference(sg.box(-1, 0.045, U2 - 0.050, V2 - 0.085).buffer(-0.03).buffer(0.03)).intersection(all_), gap=0, inset=0.010, radius=0.0005, depth=0.001)
    H.put("cabin", "in-dark", (v, -n, f[:, ::-1]))
    # behind the slots at the post between the doors
    H.put("cabin", "in-low", face(grid(np.stack([np.c_[np.full(5, 0.672), np.linspace(1.000, 1.075, 5), np.full(5, z)] for z in np.linspace(0.115, 0.225, 4)])), (0, 1.0, 0.17)))
    H.put("cabin", "in-low", face(grid(np.stack([np.c_[np.full(8, 0.716), np.linspace(FLOOR + 0.06, 1.02, 8), np.full(8, z)] for z in np.linspace(0.06, 0.28, 4)])), (0, 0.8, 0.17)))
    x, mid = np.linspace(-0.44, 0.44, 24), cloth  # no glass in this roof: the cloth goes on over the opening
    H.put("cabin", "in-cloth", face(grid(np.stack([np.c_[x, np.interp(z, mid[:, 2], mid[:, 1]) - 0.034 - 0.030 * (x / 0.6) ** 2, np.full(24, z)] for z in np.linspace(-0.15, 0.85, 26)])), (0, 1.0, 0.4)), mirror=False)
    for part, m in pickle.load(open(WORK / "frames.pkl", "rb")):  # round the side windows, laid behind the outside's own frames
        H.put(part, "in-low", m)
    short = Shorter(H)
    Linings(short, {k: short.there(A(v)) for k, v in G.items()}, FLOOR).back()
    # the mirror hangs lower and nearer than the common one: its corners are measured in one photograph
    hung = Linings(H, dict(G, ws_top=A([[0, 1.360, -0.480]])), FLOOR, SEATS[0][0])
    inner = hung.mirror(eye=(EYE[1], EYE[2]))
    H.put("cabin", "in-low", tube([(0, 1.330, -0.505), (0, 1.372, -0.560), (0, 1.400, -0.535)], np.stack([oval(0.016, 0.010, 14), oval(0.022, 0.012, 14), oval(0.045, 0.012, 14)]), up=(1, 0, 0)), mirror=False)
    for x, y, z, L_ in ((0.130, 0.580, BENCH - 0.065, 0.062), (-0.130, 0.580, BENCH - 0.065, 0.062), (-0.080, 0.580, BENCH - 0.065, 0.062)):
        buckle(H, (x, y, z), (0, 0.45, -0.9), (0, 0.9, 0.45), L=L_)
    for x in (-0.112, 0.112):
        buckle(H, (x, 0.625, 0.10), (0, 0.95, -0.25), (0, 0.25, 0.95))
    one = dict(yoke="in-hide")
    less = lambda v: np.c_[v[:, 0] * 0.93, v[:, 1] - 0.030 * np.clip((v[:, 1] - 0.62) / 0.58, 0, 1), v[:, 2]]  # a narrower car than the one for which the seat was drawn
    for f, m in seats.front(one, triangles=False).items():
        H.put("seat", f, *[(less(q[0]) + SEATS[0], *q[1:]) for q in m], mirror=False)
    for f, m in seats.bench(one, triangles=False, back=BENCH).items():
        H.put("cabin", f, *[(q[0] * [0.93, 1, 1] - [0, 0.02, 0], *q[1:]) for q in m], mirror=False)
    for k, L_ in H.items():
        assert all(np.isfinite(m[0]).all() and np.isfinite(m[1]).all() for m in L_), k
    return H, display, steer, inner


r4 = lambda c: [round(float(v), 4) for v in c]


def openings(G):
    two = lambda P: [[-x, y, z] for x, y, z in P]
    b, r = even(G["belt"], 300), even(G["rail"], 300)
    q = lambda l, z: at_z(l, z).tolist()
    front = [q(b, -0.72), q(b, 0.12), q(r, 0.12), q(r, -0.36)]
    rear = [q(b, 0.24), q(b, 0.80), q(r, 0.85), q(r, 0.24)]
    quad = lambda a, c: [[-a[0], a[1], a[2]], a, c, [-c[0], c[1], c[2]]]
    return [[p] + [r4(c) for c in cs] for p, cs in ((0.70, quad(G["ws_low"][-1], G["ws_top"][-1])), (0.69, two(front)), (0.69, front), (0.30, two(rear)), (0.30, rear), (0.30, quad(G["rg_top"][-1], G["rg_low"][-1])))]


if __name__ == "__main__":
    G, pane = lines()
    info = json.loads((WORK / "vinfast_vf5.json").read_text())
    H, display, steer, inner = build(G, pane)
    F = finishes()
    fine = {"in-thread": 0.0003, "in-satin": 0.00012, "in-gloss": 0.00015, "in-low": 0.0004, "in-carpet": 0.0006, "in-mat": 0.0006, "in-dark": 0.0004, "in-liner": 0.0004, "in-webbing": 0.0004, "in-rubber": 0.0003, "rubber": 0.0002, "chrome": 0.0002}
    glass = dict(windscreen=0.70, rearscreen=0.30, tint=0.30, **{"pane-l": 0.69, "pane-r": 0.69})
    n = write(H, pickle.load(open(WORK / "vinfast_vf5.pkl", "rb")), F, SEATS, glass, ASSET, WORK, error=fine, crisp=("in-chrome", "in-gloss", "in-satin", "in-satin2", "in-dash"), samples=int(os.environ.get("SAMPLES", 48)), fast="fast" in sys.argv, kept="kept" in sys.argv, behind=0.013)
    pickle.dump(dict(H), open(WORK / "cab.pkl", "wb"))
    S = json.loads((ASSET / "sheet.json").read_text())
    S["parts"]["steer"] = dict(role="steering", **steer)
    for side, s in (("l", -1), ("r", 1)):
        S["parts"]["door-f" + side] = dict(role="door", pivot=r4((s * info["hinge"][0], *info["hinge"][1:])), angle=round(s * 1.12, 3))
    S["finishes"] = {k: v for k, v in S["finishes"].items() if not k.startswith("in-")} | F
    S["driver"] = EYE
    sx, _, sz = SEATS[0]
    rail_, belt = even(G["rail"], 300), even(G["belt"], 300)
    hb = at_z(belt, -0.35)
    S["cabin"] = dict(
        seats=SEATS, openings=openings(G), lines=[],
        entry=dict(seat=[sx, round(sz - 0.26, 3)], handle=r4([-info["handle"][0], *info["handle"][1:]]), grip=r4([-hb[0] + 0.05, hb[1] + 0.005, -0.37]), tow=r4([-at_z(belt, 0.03)[0] + 0.05, at_z(belt, 0.03)[1] + 0.01, 0.03]), elbow=[-0.33, 1.00, -0.18],
                   sill=dict(outer=-0.84, inner=-0.66, top=round(FLOOR + 0.105, 3)), railX=round(-float(at_z(rail_, 0)[0]) - 0.02, 3), rail=[[z, round(float(at_z(rail_, z)[1]) - 0.03, 3)] for z in (-0.5, -0.35, -0.2, 0, 0.1, 0.15)], pillar=0.165),
        rests=dict(sill=r4([-hb[0] + 0.06, at_z(belt, -0.255)[1] + 0.005, -0.255]), feet=[[-0.500, FLOOR + 0.105, -0.74], [-0.190, FLOOR + 0.105, -0.74]], cup=[0.034, 0.590, -0.165]),
        mirrors=[info["mirror"][0], inner, info["mirror"][1]], display=display, windscreen=info["windscreen"], eye=EYE,
        rain=dict(wipers=[[-0.57, -0.03, 0.14, 0.66], [0.02, -0.035, 0.14, 0.50]], arc=[0.054, 0.729], panes=[  # spindles estimated
            *[dict(part="door-f" + s, finish="pane-" + s, across=[0, 0, 1], up=[0, 1, 0], drift=-0.91, opens=True) for s in "lr"], dict(part="body", finish="tint", across=[0, 0, 1], up=[0, 1, 0], drift=-0.91),
            dict(part="body", finish="rearscreen", across=[1, 0, 0], up=[0, 0, -1.1], drift=-0.6)]),
    )  # fmt: skip
    write_json(ASSET / "sheet.json", S)
    print("triangles", sum(n.values()), dict(sorted(n.items(), key=lambda a: -a[1])[:14]))
