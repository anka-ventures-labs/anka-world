"""The inside of the VF 8: dash, screen, vents, wheel, console, doors, in the car's own frame; seats and linings come from tools/vehicles. The README says what was
measured and what is a guess. `fast`: without traced light, to look at shapes. `kept`: with the light of the last run."""
from kit import *
import pickle

import shapely.geometry as sg
import shapely.ops as so
from shapely import affinity
from vehicles import panels, seats
from vehicles.cabin import across, at_z, buckle, inside, outward, plane, plate, thread, tube, write
from vehicles.cabin import rounded as rr
from vehicles.linings import Card, Linings
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin, stitches

_c = json.loads((MEASURED / "cabin.json").read_text())
M = {k: A(v, float) for k, v in _c["points"].items()}
UP, BACK = A([0, 1.0, 0]), A([0, 0, 1.0])
FLOOR = 0.355
SEATS = [[-0.385, -0.030, 0.155], [0.385, -0.030, 0.155]]  # measured from behind and from the door, then slid back 5 cm, as somebody drives
BENCH, EYE = 1.10, [-0.388, 1.225, 0.02]
WHEEL = dict(centre=(M["rimL"] + M["rimR"]) / 2, tilt=_c["rim"]["tilt"], wide=_c["rim"]["wide"], down=_c["rim"]["down"])
TAN = ("#93572f", "#8b522d")


class Room(Heap):
    """The body's heap, for several meshes at once, as the shared parts want it."""

    def put(self, part, finish, *meshes, mirror=True):
        for m in meshes:
            if m is None:
                continue
            super().put(part, finish, m, mirror)
            if len(m) > 3:  # places in the pattern
                q = self[part, finish]
                q[-2 if mirror else -1] = (*q[-2 if mirror else -1], m[3])
                if mirror:
                    q[-1] = (*q[-1], m[3])


def lines():
    """The glass on which the linings hang, from the measured sheets: the right half."""
    D = pickle.load(open(WORK / "sheets.pkl", "rb"))

    def edges(S):  # rows from below upwards, each from the middle outwards
        P = S.P.reshape(*S.shape, 3)
        P = P if np.ptp(P[0, :, 0]) > np.ptp(P[:, 0, 0]) else np.swapaxes(P, 0, 1)
        P = P if P[0, 0, 0] < P[0, -1, 0] else P[:, ::-1]
        return P if P[0, :, 1].mean() < P[-1, :, 1].mean() else P[::-1]

    W, G, R = edges(D["screen"]), edges(D["window"]), D["roof"].P.reshape(*D["roof"].shape, 3)
    mid = R[0] if np.ptp(R[0][:, 2]) > np.ptp(R[:, 0][:, 2]) else R[:, 0]
    rail = by(L["top"][(L["top"][:, 2] > -0.86) & (L["top"][:, 2] < 1.50)], 2)
    belt = by(np.vstack([[(0.828, 1.098, -0.86)], L["belt"][(L["belt"][:, 2] > -0.8) & (L["belt"][:, 2] < 1.52)]]), 2)
    g = G[:, : int(G.shape[1] * 0.80)]
    return dict(ws_low=W[0], ws_side=W[::4, -1], ws_top=W[-1], rg_low=g[2], rg_side=g[::6, -1], rg_top=g[-1], belt=belt, rail=rail, roof=by(mid, 2)), D["screen"]


# ---------------------------------------------------------------- dash
N = 90
X = np.linspace(0, 0.765, N)


def dash(H, G):
    """Rails across the right half, from the windscreen down. The places come from cabin.json's lines, evened out: two views of a smooth pad differ by a centimetre."""
    put = lambda f, *m: H.put("cabin", f, *m)
    ws = even(G["ws_low"], 200)
    wx = np.minimum(X, 0.775)
    glass = np.c_[wx, np.interp(wx, ws[:, 0], ws[:, 1]) - 0.014, np.interp(wx, ws[:, 0], ws[:, 2]) + 0.012]
    lo = across([(0, 1.022, -0.612), (0.19, 1.020, -0.616), (0.30, 1.012, -0.640), (0.40, 1.010, -0.652), (0.50, 1.016, -0.646), (0.60, 1.034, -0.622), (0.655, 1.045, -0.606), (0.765, 1.050, -0.600)], X)
    seam = across([(0, 1.138, -0.700), (0.20, 1.143, -0.700), (0.377, 1.150, -0.668), (0.466, 1.147, -0.645), (0.527, 1.139, -0.627), (0.582, 1.118, -0.610), (0.622, 1.085, -0.600), (0.652, 1.049, -0.602), (0.765, 1.0505, -0.5985)], X)
    crest = across([(0, 1.146, -0.76), (0.40, 1.157, -0.74), (0.55, 1.150, -0.70), (0.66, 1.130, -0.655), (0.765, 1.108, -0.645)], X)
    far = lerp(glass, crest, 0.55) + UP * 0.012
    bulge = lambda k, d: lerp(seam, lo, k) + BACK * d * np.clip((0.66 - X) / 0.08, 0, 1)[:, None] ** 0.5
    put("in-dash", face(skin([glass, far, crest, seam + UP * 0.0005], [6, 6, 8]), (0, 3, 1)))
    put("in-hide", face(skin([seam, seam - UP * 0.004 + BACK * 0.003, bulge(0.35, 0.020), bulge(0.72, 0.020), bulge(0.94, 0.010), lo - BACK * 0.004], [2, 6, 6, 4, 2]), (0, 1.05, 3)))
    k = X < 0.640
    put("in-thread", thread((seam + UP * 0.0035 - BACK * 0.006)[k], (0, 0.9, 0.4), 420), thread((seam - UP * 0.0085 + BACK * 0.0075)[k], (0, 0.4, 0.9), 420))
    # a dark step, the bright strip that runs from the screen to the outer vent, and the hard panel below
    s0 = lo - BACK * 0.016
    s1, s2 = s0 - UP * 0.010, across([(0, 0.983, -0.610), (0.19, 0.985, -0.612), (0.35, 0.980, -0.638), (0.48, 0.983, -0.636), (0.595, 1.000, -0.616), (0.765, 1.006, -0.608)], X)
    put("in-dark", face(skin([lo - BACK * 0.004, s0, s1], [1, 2]), (0, 0.9, 3)))
    k = X < 0.625
    put("in-satin", face(skin([q[k] for q in (s1 - BACK * 0.004, s1 + BACK * 0.004, lerp(s1, s2, 0.5) + BACK * 0.006, s2 + BACK * 0.004, s2 - BACK * 0.004)], [1, 3, 3, 1]), (0, 0.98, 3)))
    low = across([(0, 0.905, -0.605), (0.19, 0.912, -0.606), (0.32, 0.900, -0.636), (0.47, 0.902, -0.640), (0.56, 0.915, -0.626), (0.713, 0.940, -0.600), (0.765, 0.945, -0.598)], X)
    n = low - UP * 0.020 - BACK * 0.008
    put("in-low", face(skin([s2 - BACK * 0.004, s2 - UP * 0.004 + BACK * 0.002, lerp(s2, low, 0.5) + BACK * 0.012, low + UP * 0.006 + BACK * 0.004, low - BACK * 0.004, n], [1, 4, 4, 2, 2]), (0, 0.9, 3)))
    b = lambda y, z, w=1.0: np.c_[X * w, np.full(N, y), np.full(N, z)]
    put("in-low", face(skin([n, b(0.800, -0.640), b(0.700, -0.690), b(0.610, -0.80, 0.98), b(0.565, -0.98, 0.96)], [4, 4, 4, 3]), (0, 0.6, 3)))
    # the slot that keeps the side window clear, let into the dark end of the top
    a, z = M["dfA"], M["dfB"]
    c, u = (a + z) / 2 + [0, 0.004, -0.012], nrm(a - z)
    up = np.cross(u, A([0.75, 0, 0.66]))
    at, x, y, _ = plane(c, up * np.sign(up[1]), up=(0, 0, -1))
    turn = np.degrees(np.arctan2(u @ y, u @ x))
    slot = affinity.rotate(sg.Polygon([(-0.070, -0.010), (0.050, -0.012), (0.072, 0.0), (0.056, 0.011), (-0.052, 0.012)]).buffer(-0.004).buffer(0.004), turn, origin=(0, 0))
    put("in-dark", plate(slot, lambda p, h: at(p, h + 0.0006), 0.003, 0, 1))
    put("in-low", plate(slot.buffer(0.004).difference(slot), lambda p, h: at(p, h + 0.0030), 0.006, 0.0014, 2))
    for q in np.linspace(-0.052, 0.052, 8):
        put("in-low", plate(affinity.rotate(affinity.skew(sg.box(q - 0.0022, -0.012, q + 0.0022, 0.012), 25), turn, origin=(0, 0)).intersection(slot), lambda p, h: at(p, h + 0.0024), 0.004, 0.0008, 1))


def vent(H, corners, normal, mouths, mirror, tabs, wide=0.0085):
    """A bright frame with its corners in space, a dark mouth or two in it, slats, and the tabs that turn them."""
    P = A(corners, float)
    at, x, y, n = plane(P.mean(0), normal)
    outer = sg.Polygon(np.c_[(P - P.mean(0)) @ x, (P - P.mean(0)) @ y]).buffer(0).buffer(-0.010).buffer(0.0125, quad_segs=8)
    put = lambda f, m: H.put("cabin", f, m, mirror=mirror)
    put("in-satin", plate(outer.difference(outer.buffer(-wide)), lambda p, h: at(p, h + 0.009), 0.020, min(0.0035, wide * 0.35), 4))
    inner = outer.buffer(-wide - 0.0005)
    holes = [sg.box(*m).buffer(-0.006).buffer(0.006).intersection(inner.buffer(-0.007)) for m in mouths]
    put("in-low", plate(outer.buffer(0.003).difference(so.unary_union(holes).buffer(0.002)), lambda p, h: at(p, h - 0.004), 0.075, 0.0035, 3))
    put("in-low", plate(inner.difference(so.unary_union(holes)), lambda p, h: at(p, h + 0.003), 0.012, 0.002, 3))
    for m in holes:
        x0, y0, x1, y1 = m.bounds
        put("in-dark", plate(m.buffer(0.003), lambda p, h: at(p, h - 0.030), 0.002, 0, 1))
        e = A(m.buffer(0.001).exterior.coords)[:-1]
        Q = np.stack([at(e, np.full(len(e), h)) for h in (0.0025, -0.031)], 1)
        put("in-dark", face(grid(np.concatenate([Q, Q[:1]])), at(A([m.centroid.coords[0]]), A([0.0]))[0]))
        for v in np.linspace(y0, y1, 7)[1:-1]:
            put("in-low", plate(sg.box(x0, v - 0.0011, x1, v + 0.0011).intersection(m), lambda p, h: at(p, h - 0.004), 0.018, 0.0005, 1))
        for v in np.linspace(x0, x1, 9)[1:-1]:
            put("in-low", plate(sg.box(v - 0.0009, y0, v + 0.0009, y1).intersection(m), lambda p, h: at(p, h - 0.016), 0.012, 0.0004, 1))
    for t in tabs:
        put("in-satin", plate(affinity.translate(rr(0.040, 0.0065, 0.002), *t), lambda p, h: at(p, h + 0.004), 0.010, 0.0016, 3))


def vents(H):
    flip = lambda p: p * [-1, 1, 1]
    TR, R, BR = [(flip(M["m" + a]) + M["m" + b]) / 2 for a, b in (("TL", "TR"), ("L", "R"), ("BL", "BR"))]
    vent(H, [flip(TR), TR, R, BR, flip(BR), flip(R)], (0, 0.12, 0.993), [(-0.118, -0.032, -0.010, 0.032), (0.010, -0.032, 0.118, 0.032)], False, [(-0.064, 0.001), (0.064, 0.001)])
    m = lambda a, b: (flip(M["l" + a]) + M["r" + b]) / 2
    vent(H, [flip(M["lTR"]), m("TL", "TR"), m("BL", "BR"), m("BR", "BL"), m("R", "R")], (-0.10, 0.20, 0.975), [(-0.052, -0.038, 0.060, 0.040)], True, [(0.004, 0.0)], 0.0105)


def screen(H):
    """The upright 15.6 inches, 38 cm wide with its bright edge, leaning back. Measured: its corners."""
    tl, tr, br, bl = (M["sc" + k] for k in ("TL", "TR", "BR", "BL"))
    c, u = (tl + tr + br + bl) / 4, nrm(((tl + tr) - (bl + br)) * [0, 1, 1])
    at, x, y, n = plane(c, np.cross([1.0, 0, 0], u))
    W, T = np.linalg.norm(tr - tl), np.linalg.norm((tl + tr - bl - br) / 2)
    put = lambda f, m: H.put("cabin", f, outward(m), mirror=False)
    put("in-gloss", plate(rr(W - 0.007, T - 0.007, 0.009), at, 0.003, 0.0010, 3))
    put("in-satin", plate(rr(W, T, 0.012), lambda p, h: at(p, h - 0.0006), 0.010, 0.0022, 4))
    put("in-low", plate(rr(W - 0.012, T - 0.012, 0.012), lambda p, h: at(p * [-1, 1], -0.0105 - h), 0.008, 0.005, 4))
    put("in-low", tube([c - n * 0.014 - y * 0.05, c - n * 0.045 - y * 0.08, A([0, 1.00, -0.70])], oval(0.080, 0.022, 24, 4)))
    w = 15.6 * 0.0254 / np.hypot(16, 9)
    # bounce: estimated. No photograph shows light lines, so by night only the screen lights the cabin.
    return dict(center=(c + n * 0.0004 + y * 0.004).round(4).tolist(), right=x.round(4).tolist(), up=y.round(4).tolist(), size=[round(16 * w, 4), round(9 * w, 4)], bounce=0.3)


# ---------------------------------------------------------------- wheel
def wheel(H):
    """Seen square on from the driver's seat: a round pad with a bright ring, a glossy yoke to both sides that holds the keys, a glossy foot, a rim that is flat below."""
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
    thumb = np.exp(-(((deg - 34) / 12) ** 2)) + np.exp(-(((deg - 146) / 12) ** 2))
    sec = np.stack([oval(r + 0.0045 * q, r - 0.0015 + 0.001 * q, 30, 2.4) for q in thumb])
    put("in-rimhide", tube(at(P, np.zeros(len(P))), sec, up=w, closed=True))
    d_ = nrm(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    for g in (128, 52, -36, -144):  # where smooth and punched hide meet
        k = np.argmin(np.abs(deg - g))
        q = np.linspace(0, 2 * np.pi, 40)
        n = A([d_[k][1], -d_[k][0]])
        put("in-dark", tube(at(np.repeat(P[k : k + 1], 40, 0) + n * ((sec[k][:, 0].max() + 0.0002) * np.cos(q))[:, None], (sec[k][:, 1].max() + 0.0002) * np.sin(q)), oval(0.0010, 0.0005, 6), up=x * d_[k][0] + y * d_[k][1]))
    inn = P + np.c_[-d_[:, 1], d_[:, 0]] * (sec[:, :, 0].max(1) * 0.93)[:, None]
    for lo, hi in ((20, 160), (-58, -14), (-166, -122)):
        k = np.nonzero((deg > lo) & (deg < hi))[0]
        k = k[np.argsort(deg[k])]
        q = even(at(inn[k], sec[k, :, 1].max(1) * 0.42), 260)
        put("in-thread", stitches(q, nrm(np.repeat(w[None], 260, 0) * 0.5 + nrm(c - q) * 0.87), pitch=0.0062, length=0.0060, r=0.0007, slant=0.55))
    # the yoke and its keys
    deep = lambda p: -0.020 + 0.012 * np.clip((np.abs(p[:, 0]) - 0.09) / 0.075, 0, 1) ** 2
    for s in (1, -1):
        way = lambda g: affinity.scale(g, s, 1, origin=(0, 0))
        arm = way(mm([(50, 58), (80, 46), (118, 42), (152, 34), (166, 14), (160, -8), (146, -18), (100, -20), (66, -24), (50, -30)]).buffer(-0.005).buffer(0.005))
        put("in-gloss", plate(arm, lambda p, h: at(p, deep(p) + h), 0.020, 0.004, 4, h=0.010))
        bed = way(mm([(84, 34), (118, 33), (146, 24), (155, 8), (146, -11), (92, -12), (86, 8)]).buffer(-0.004).buffer(0.004))
        put("in-satin2", plate(bed.buffer(0.0018).difference(bed), lambda p, h: at(p, deep(p) + 0.0022 + h), 0.004, 0.0007, 2, h=0.010))
        put("in-low", plate(bed, lambda p, h: at(p, deep(p) + 0.0018 + h), 0.004, 0.0008, 2, h=0.010))
        for cx, cy, w_, h_ in ((0.119, 0.016, 0.038, 0.024), (0.100, -0.006, 0.0165, 0.0088), (0.118, -0.006, 0.0165, 0.0088), (0.136, -0.0055, 0.0155, 0.0088)):
            put("in-hub", plate(affinity.translate(rr(w_, h_, 0.003), s * cx, cy), lambda p, h: at(p, deep(p) + 0.0040 + h), 0.004, 0.0012, 3))
        put("in-gloss", plate(affinity.translate(rr(0.014, 0.0095, 0.002), s * 0.119, 0.016), lambda p, h: at(p, deep(p) + 0.0056 + h), 0.003, 0.0010, 2))
        icon = lambda g: put("in-icon", plate(g, lambda p, h: at(p, deep(p) + 0.0060 + h), 0.0002, 0, 1))
        for dx, dy, turn in ((-0.0145, 0, 180), (0.0145, 0, 0), (0, 0.0090, 90), (0, -0.0090, -90)):
            icon(affinity.translate(affinity.rotate(sg.Polygon([(-0.0009, 0.0014), (0.0010, 0), (-0.0009, -0.0014)]), turn, origin=(0, 0)), s * 0.119 + dx, 0.016 + dy))
        for cx in (0.100, 0.118, 0.136):
            icon(affinity.translate(sg.Point(0, 0).buffer(0.0019).difference(sg.Point(0, 0).buffer(0.0012)).union(sg.box(-0.0004, -0.0012, 0.0004, 0.0012)), s * cx, -0.006))
    # the foot: two glossy legs round an opening, edged in chrome
    foot = sym([(0, -72), (30, -74), (44, -96), (60, -126), (64, -140), (0, -140)]).buffer(-0.003).buffer(0.003)
    hole = sym([(0, -90), (26, -90), (38, -112), (44, -126), (0, -126)]).buffer(-0.004).buffer(0.004)
    put("in-gloss", plate(foot.difference(hole), lambda p, h: at(p, -0.013 + h), 0.018, 0.004, 4))
    put("in-satin", plate(hole.buffer(0.0022).difference(hole), lambda p, h: at(p, -0.0115 + h), 0.012, 0.0009, 2))
    # the pad: a shallow round dish inside a dark skirt
    disc = sg.Point(0, 0).buffer(0.0730, quad_segs=32)
    put("in-dark", plate(disc.buffer(0.0025), lambda p, h: at(p, -0.010 + h), 0.034, 0.002, 2))
    dome = lambda p: 0.013 - 0.011 * np.clip((np.hypot(*p.T) - 0.050) / 0.023, 0, 1) ** 2
    put("in-hub", plate(disc, lambda p, h: at(p, dome(p) + h), 0.020, 0.005, 5, h=0.005))
    q = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    put("in-chrome", tube(at(np.c_[0.0565 * np.cos(q), 0.0565 * np.sin(q)], np.full(120, dome(A([[0.0565, 0]]))[0] + 0.0004)), oval(0.0016, 0.0011, 10), up=w, closed=True))
    vee = [(-25, 23), (-20, 23), (-4, -9), (0, -14.5), (4, -9), (20, 23), (25, 23), (21.5, 15), (5.5, -18), (0, -24.5), (-5.5, -18), (-21.5, 15)]
    put("in-chrome", plate(mm(vee), lambda p, h: at(p, dome(p) + 0.0048 + h), 0.006, 0.0022, 5, h=0.003))
    # column, stalks, and the eye on the column that watches the driver
    k = np.linspace(0, 1, 9)[:, None]
    fix = lambda f, m: H.put("cabin", f, m, mirror=False)
    fix("in-low", tube(c - w * (0.045 + k * 0.20) - UP * k * 0.012 - UP * 0.010, np.stack([oval(lerp(0.062, 0.078, q), lerp(0.054, 0.060, q), 32, 2.8) for q in k[:, 0]]), up=(0, 1, 0)))
    for s in (-1, 1):
        q = np.linspace(0, 1, 26)
        big = np.interp(q, [0, 0.45, 0.60, 0.95, 1], [0.6, 0.6, 1.0, 1.0, 0.9])
        fix("in-low", tube(at(np.c_[s * lerp(0.05, 0.166, q), 0.050 + 0.006 * q], -0.062 + 0.012 * q), np.stack([oval(0.0150 * z, 0.0110 * z, 28, 5.0) for z in big]), up=w))
    fix("in-gloss", plate(rr(0.040, 0.020, 0.005), plane(M["sens"] + [0, -0.004, 0.006], (0, 0.2, 0.98))[0], 0.030, 0.004, 4))
    return dict(pivot=c.round(4).tolist(), axis=w.round(4).tolist(), radius=round(R, 4), section=r, tilt=round(-float(t), 4))


# ---------------------------------------------------------------- console
LETTER = dict(P=[(0, 0, 0, 1), (0, 1, 0.6, 1), (0.6, 1, 0.6, 0.5), (0.6, 0.5, 0, 0.5)], R=[(0, 0, 0, 1), (0, 1, 0.6, 1), (0.6, 1, 0.6, 0.5), (0.6, 0.5, 0, 0.5), (0.25, 0.5, 0.65, 0)], N=[(0, 0, 0, 1), (0, 1, 0.65, 0), (0.65, 0, 0.65, 1)], D=[(0, 0, 0, 1), (0, 1, 0.4, 1), (0.4, 1, 0.65, 0.75), (0.65, 0.75, 0.65, 0.25), (0.65, 0.25, 0.4, 0), (0.4, 0, 0, 0)])


def console(H):
    """A glossy tray between two padded sides, four keys that stand up like piano keys, a long well for cups, a knob; behind it the armrest's box with vents for the back."""
    put = lambda f, *m: H.put("cabin", f, *m, mirror=False)
    two = lambda f, *m: H.put("cabin", f, *m)
    top = lambda z: np.interp(z, [-0.62, -0.50, -0.40, -0.28, -0.20], [0.812, 0.795, 0.790, 0.790, 0.790])
    half = lambda z: np.interp(z, [-0.62, -0.50, -0.40, -0.30, -0.22], [0.092, 0.092, 0.090, 0.085, 0.080])
    deck = lambda p, h: np.c_[p[:, 0], top(p[:, 1]) - 0.012 + np.reshape(h, -1), p[:, 1]]
    z = np.linspace(-0.505, -0.215, 30)
    tray = sg.Polygon(np.r_[np.c_[half(z), z], np.c_[-half(z), z][::-1]]).buffer(-0.010).buffer(0.010)
    well = sg.Polygon([(0.000, -0.470), (0.040, -0.485), (0.070, -0.470), (0.076, -0.420), (0.074, -0.330), (0.060, -0.296), (0.020, -0.300), (0.006, -0.330)]).buffer(-0.012).buffer(0.012, quad_segs=8)
    put("in-gloss", plate(tray.difference(well), deck, 0.012, 0.0025, 3, h=0.02))
    e = A([well.exterior.interpolate(q, normalized=True).coords[0] for q in np.linspace(0, 1, 90, endpoint=False)])
    m = A(well.centroid.coords[0])
    Q = np.stack([deck(lerp(e, m, k), np.full(90, -h)) for k, h in ((0, 0.001), (0.01, 0.005), (0.06, 0.060), (0.12, 0.066))], 1)
    put("in-liner", face(grid(np.concatenate([Q, Q[:1]])), (m[0], 0.78, m[1])), plate(well.buffer(-0.003), lambda p, h: deck(p, h - 0.066), 0.001, 0, 1))
    put("in-satin", tube(deck(e, np.full(90, 0.0012)), oval(0.0014, 0.0012, 8), closed=True))
    for name in "PRND":
        k = M["k" + name]
        at = plane((-0.041, k[1] - 0.001, k[2]), (0, 0.90, 0.436))[0]
        key = sg.Polygon([(-0.0145, 0.0170), (0.0145, 0.0170), (0.0205, -0.0150), (-0.0205, -0.0150)]).buffer(-0.003).buffer(0.003)
        put("in-gloss", plate(key, lambda p, h: at(p, h + 0.003), 0.020, 0.003, 4))
        put("in-satin", plate(key.buffer(-0.0016).difference(key.buffer(-0.0026)), lambda p, h: at(p, h + 0.0033), 0.0006, 0.0002, 1))
        g = so.unary_union([sg.LineString([(a, b), (c, d)]).buffer(0.09, cap_style="square") for a, b, c, d in LETTER[name]])
        g = affinity.scale(affinity.translate(g, -0.32, -0.5), 0.0085, 0.0095, origin=(0, 0))
        put("in-red" if name == "P" else "in-icon", plate(affinity.translate(g, 0, 0.002), lambda p, h: at(p, h + 0.0034), 0.0002, 0, 1))
    c = A([0.022, -0.262])
    turned = lambda f, prof: put(f, face(grid(np.stack([deck(c + q * np.c_[np.cos(a), np.sin(a)], np.full(41, h)) for q, h in prof for a in [np.linspace(0, 2 * np.pi, 41)]])), (c[0], 0.95, c[1])))
    turned("in-satin2", [(0.0225, 0), (0.0225, 0.014), (0.0205, 0.0165), (0.0185, 0.0165)]), turned("in-gloss", [(0.0185, 0.0160), (0.0175, 0.0185), (0.0005, 0.0185)])
    for a in np.linspace(0, 2 * np.pi, 40, endpoint=False):
        put("in-satin", tube(deck(np.tile(c + 0.0226 * A([np.cos(a), np.sin(a)]), (2, 1)), A([0.003, 0.0135])), oval(0.0008, 0.0008, 5), up=(1, 0, 0)))
    put("in-low", plate(affinity.translate(rr(0.038, 0.026, 0.004), -0.042, -0.252), lambda p, h: deck(p, h + 0.004), 0.006, 0.0014, 3))
    warn = sg.Polygon([(-0.005, -0.004), (0.005, -0.004), (0, 0.005)]).difference(sg.Polygon([(-0.0034, -0.0031), (0.0034, -0.0031), (0, 0.003)]))
    put("in-red", plate(affinity.translate(warn, 0.060, -0.255), lambda p, h: deck(p, h + 0.0004), 0.0003, 0, 1))
    # the open tray ahead of it, ribbed rubber, with two sockets under the dash
    bay = sg.box(-0.086, -0.640, 0.086, -0.508).buffer(-0.008).buffer(0.008)
    put("in-rubber", plate(bay, lambda p, h: deck(p, h - 0.018), 0.004, 0.001, 1))
    for q in np.linspace(-0.625, -0.525, 9):
        put("in-rubber", plate(affinity.translate(rr(0.150, 0.004, 0.0018), 0, q), lambda p, h: deck(p, h - 0.0160), 0.003, 0.0010, 2))
    put("in-low", face(skin([np.c_[np.linspace(-0.12, 0.12, 9), np.full(9, a), np.full(9, b)] for a, b in ((0.885, -0.585), (0.850, -0.600), (0.780, -0.645))], 3), (0, 0.85, 1)))
    for s in (-1, 1):
        put("in-dark", plate(affinity.translate(rr(0.019, 0.012, 0.002), s * 0.014, 0), plane((0, 0.842, -0.603), (0, 0.45, 0.89))[0], 0.004, 0.0006, 1))
    # padded sides
    z = np.linspace(-0.62, -0.215, 40)
    k = lambda dx, dy: np.c_[half(z) + dx, top(z) + dy, z]
    two("in-hide", face(skin([k(0.000, -0.014), k(0.001, 0.0005), k(0.008, 0.0045), k(0.020, 0.003), k(0.030, -0.008), k(0.034, -0.030)], [2, 3, 4, 4, 3]), (0.3, 1.2, -0.4)))
    two("in-thread", thread(k(0.0288, -0.0065), (0.8, 0.6, 0), 260))
    two("in-low", face(skin([k(0.034, -0.030), k(0.034, -0.045), k(0.038, -0.150), np.c_[half(z) + 0.050, np.full(40, 0.52), z], np.c_[half(z) + 0.056, np.full(40, FLOOR - 0.02), z]], [1, 4, 4, 3]), (0.9, 0.6, -0.4)))
    # the armrest and its box
    z0, z1 = -0.222, 0.318
    lid = sg.box(-0.098, z0, 0.098, z1).buffer(-0.020).buffer(0.020, quad_segs=8).difference(sg.Point(0.022, z0 - 0.004).buffer(0.030))
    crown = lambda p: 0.007 * (1 - np.clip(np.abs(p[:, 0]) / 0.098, 0, 1) ** 4) - 0.006 * np.clip((p[:, 1] - 0.05) / 0.27, 0, 1)
    put("in-hide", plate(lid, lambda p, h: np.c_[p[:, 0], 0.800 + crown(p) + np.reshape(h, -1), p[:, 1]], 0.030, 0.010, 5, h=0.014))
    q = lid.buffer(-0.0125)
    l = A([q.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 420)])
    put("in-thread", stitches(np.c_[l[:, 0], 0.8002 + crown(l), l[:, 1]], np.tile([0, 1.0, 0], (420, 1))))
    z = np.linspace(z0 + 0.002, z1, 30)
    f = lambda a, b: np.c_[np.full(30, a), np.full(30, b), z]
    two("in-low", face(skin([f(0.088, 0.776), f(0.106, 0.768), f(0.112, 0.750), f(0.118, 0.640), f(0.130, 0.52), f(0.138, FLOOR - 0.02)], [2, 2, 4, 4, 3]), (0.9, 0.8, 0.1)))
    end = lambda z_: np.stack([np.c_[np.linspace(-1, 1, 21) * a, np.full(21, b), np.full(21, z_ + d)] for a, b, d in ((0.088, 0.776, 0), (0.108, 0.762, 0.004), (0.116, 0.66, 0.018), (0.130, 0.52, 0.010), (0.138, FLOOR - 0.02, 0))])
    put("in-low", face(grid(end(z0 + 0.002)), (0, 0.6, -3)), face(grid(end(z1)), (0, 0.6, 3)))
    w = 0.070
    vent(H, [(-w, 0.752, z1 + 0.012), (w, 0.752, z1 + 0.012), (w, 0.690, z1 + 0.022), (w - 0.014, 0.650, z1 + 0.024), (-w + 0.014, 0.650, z1 + 0.024), (-w, 0.690, z1 + 0.022)], (0, 0.14, 0.99), [(-0.058, -0.022, -0.004, 0.042), (0.004, -0.022, 0.058, 0.042)], False, [(-0.031, 0.012), (0.031, 0.012)], 0.004)


# ---------------------------------------------------------------- doors
def door(H, G, part="door-fr", z0=-0.845, z1=0.205, front=True):
    """A long bright inlay with the handle ahead of it, a padded rest that grows out of a slanting grip, a deep bin, the speaker in a bright frame. Seen in four photographs, placed by eye."""
    belt = even(G["belt"], 200)
    C = Card(H, part, belt, z0, z1)
    w = lambda k: z0 + (z1 - z0) * k
    z = np.linspace(z0, z1, 60)
    under = lambda l: sg.Polygon(np.vstack([l, [(l[-1][0], 0.0), (l[0][0], 0.0)]]))
    whole = under(np.c_[z, C.top(-0.010)(z)]).intersection(sg.box(z0, FLOOR + 0.080, z1, 2))
    if not front:
        whole = whole.difference(sg.Point(AXLE, 0.364).buffer(0.475, quad_segs=32))
    l1 = np.c_[z, np.interp(z, [z0, z1], [1.030, 1.062])]
    inlay = sg.Polygon([(w(0.34), 1.018), (w(0.55), 1.026), (w(0.96), 1.040), (w(0.93), 1.000), (w(0.80), 0.972), (w(0.60), 0.960), (w(0.47), 0.958)]).buffer(-0.006).buffer(0.006)
    cup = sg.Polygon([(w(0.10), 1.006), (w(0.34), 1.014), (w(0.465), 0.956), (w(0.18), 0.950), (w(0.12), 0.975)]).buffer(-0.010).buffer(0.010)
    sp = sg.Polygon([(w(0.055), 0.50), (w(0.050), 0.62), (w(0.12), 0.72), (w(0.20), 0.725), (w(0.30), 0.56), (w(0.30), 0.50)]).buffer(-0.02).buffer(0.02)
    pocket = sg.Polygon([(w(0.34), 0.60), (w(0.34), 0.470), (w(0.42), 0.452), (w(0.82), 0.452), (w(0.90), 0.52), (w(0.92), 0.66), (w(0.86), 0.690), (w(0.50), 0.655)]).buffer(-0.02).buffer(0.02)
    if not front:
        pocket, sp = pocket.intersection(sg.box(z0, 0, w(0.62), 2)), affinity.scale(sp, 0.8, 0.8)
    lower = under(l1).intersection(whole)
    C.panel("in-dash", whole.difference(under(l1)), 0.006, lift=0.006)
    C.panel("in-low", lower.difference(so.unary_union([inlay, cup, pocket, sp]).buffer(0.0005)), 0.003)
    C.panel("in-satin2", inlay, 0.0025, lift=0.0035)
    C.panel("in-dark", cup, 0.002, lift=-0.014)
    ringed = lambda g, n: A([g.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n, endpoint=False)])
    e = ringed(cup, 80)
    Q = np.stack([C.at(e, np.full(80, d)) for d in (0.001, -0.014)], 1)
    H.put(part, "in-low", face(grid(np.concatenate([Q, Q[:1]])), (0, 0.98, w(0.27))))
    hc = A([w(0.30), 0.985])
    H.put(part, "in-satin", plate(affinity.rotate(affinity.translate(rr(0.112, 0.021, 0.008), *hc), 4), lambda p, h: C.at(p, h + 0.006 - 0.005 * ((p[:, 0] - hc[0]) / 0.056) ** 2), 0.006, 0.0022, 4, h=0.012))
    H.put(part, "in-gloss", plate(affinity.translate(rr(0.030, 0.018, 0.004), w(0.18), 0.985), lambda p, h: C.at(p, h - 0.008), 0.006, 0.0015, 2))
    C.panel("in-liner", sp.buffer(-0.004), 0.002, lift=0.002)
    H.put(part, "in-satin2", tube(C.at(ringed(sp, 160), np.full(160, 0.0030)), oval(0.0036, 0.0026, 10, 3), up=(1, 0, 0), closed=True))
    e, c = ringed(pocket, 96), A(pocket.centroid.coords[0])
    Q = np.stack([C.at(lerp(e, c, k), np.full(96, d)) for k, d in ((0, 0.0), (0.004, -0.004), (0.012, -0.014), (0.03, -0.034))], 1)
    H.put(part, "in-liner", face(grid(np.concatenate([Q, Q[:1]])), (0.0, c[1], c[0])), face(plate(pocket.buffer(-0.002), lambda p, h: C.at(p, h - 0.034), 0.001, 0, 1, h=0.04), (-30, 0.9, 0)))
    # the rest: hide above, and a dark grip that runs forward and up from its front end
    za = np.linspace(w(0.40), z1 - 0.004, 46)
    out = 0.020 + 0.050 * ease(np.clip((za - za[0]) / 0.12, 0, 1))
    ya = np.interp(za, [w(0.40), w(0.60), z1], [0.838, 0.822, 0.834])
    x0 = C.f(np.c_[za, ya])
    q = lambda dx, dy: np.c_[x0 - out * dx, ya + dy, za]
    H.put(part, "in-hide", face(skin([q(-0.05, 0.004), q(0.25, 0.006), q(0.70, 0.004), q(0.94, -0.001), q(1.0, -0.012), q(0.98, -0.024)], [3, 4, 3, 3, 3]), (0.2, 1.2, 0.0)))
    H.put(part, "in-low", face(skin([q(0.98, -0.024), q(0.90, -0.050), q(0.55, -0.078), q(0.1, -0.094), q(-0.1, -0.096)], [3, 3, 3, 2]), (-0.2, 0.4, 0.0)))
    H.put(part, "in-thread", stitches(even(q(0.93, -0.0002)[8:], 200), np.tile(nrm(A([-0.4, 0.9, 0])), (200, 1))))
    g = even(A([C.at(A([[a, b]]), A([d]))[0] for a, b, d in ((w(0.19), 0.925, -0.004), (w(0.22), 0.915, 0.026), (w(0.30), 0.880, 0.046), (w(0.38), 0.842, 0.052), (w(0.44), 0.812, 0.050), (w(0.50), 0.795, 0.030), (w(0.54), 0.790, -0.002))]), 40)
    H.put(part, "in-low", tube(g, np.stack([oval(0.017 * s, 0.012 * s, 24, 3) for s in np.interp(np.linspace(0, 1, 40), [0, 0.15, 0.85, 1], [0.8, 1, 1.1, 0.9])]), up=(1, 0, 0)))
    zs = w(0.52)
    ys, xs = float(np.interp(zs, za, ya)) + 0.0065, float(np.interp(zs, za, x0 - out * 0.48))
    tp = lambda p, h: np.c_[xs - p[:, 1], ys + np.reshape(h, -1), zs - p[:, 0]]
    H.put(part, "in-gloss", plate(rr(0.170 if front else 0.070, 0.044, 0.010), lambda p, h: tp(p, h + 0.0030), 0.005, 0.0015, 3))
    for side, pz, px in ([(-1, a, b) for a in (0.040, 0.004) for b in (-0.0105, 0.0105)] + [(1, 0.022, 0)]) if front else ((-1, 0, 0), (1, 0, 0)):  # four windows for the driver
        v, n, f = plate(affinity.translate(rr(0.028, 0.0170, 0.004), pz, px), lambda p, h: tp(p, h + 0.0062 + 0.003 * np.clip((p[:, 0] - pz) / 0.014, 0, 1) ** 2), 0.004, 0.0014, 3, h=0.006)
        m = (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]) if side < 0 else (v, n, f)
        H.put(part[:-1] + ("l" if side < 0 else "r") if front else part, "in-low", m, mirror=False)
    if front:  # the corner behind the mirror
        GLASS = [1.12, 1.17, 1.22, 1.27, 1.32], [0.829, 0.816, 0.802, 0.784, 0.754]  # how far out the window is, read off the finished body
        rail = even(G["rail"], 160)
        edge = lambda z_: float(np.interp(z_, rail[:, 2], rail[:, 1])) - 0.012
        q = A([[z0 + 0.004, C.top(0.004)(z0)], [-0.608, C.top(0.004)(-0.608)], [-0.596, edge(-0.596)], [-0.70, edge(-0.70)], [-0.79, edge(-0.79)], [z0 + 0.004, edge(z0 + 0.004)]])
        sail = sg.Polygon(q).buffer(-0.003).buffer(0.003)
        if sail.area > 1e-4:
            H.put(part, "in-low", face(plate(sail, lambda p, h: np.c_[np.interp(p[:, 1], *GLASS) + (p[:, 0] + 0.62) * 0.03 - 0.020 - np.reshape(h, -1), p[:, 1], p[:, 0]], 0.012, 0.003, 3), (-30, 1.1, 0)))


def finishes():
    hide = lambda c, r, relief=1.0, size=0.30, **k: inside(c, r, "hide", size, relief, 0.35, **k)
    return {
        "in-hide": hide(TAN[0], 0.50), "in-perf": hide(TAN[1], 0.52, punched=0.0042), "in-dash": hide("#3c3c3e", 0.62, 0.9, 0.20), "in-low": hide("#39393b", 0.68, 0.9, 0.16), "in-hub": hide("#363638", 0.58, 1.5, 0.12), "in-rimhide": hide("#323234", 0.52, 1.0, 0.20),
        "in-cloth": inside("#b3afa7", 0.95, "melange", 0.20, 1.2, 0.8), "in-carpet": inside("#353538", 1.0, "carpet", 0.22, 1.8, 1.4), "in-mat": inside("#39393b", 1.0, "carpet", 0.14, 1.6, 1.3),
        "in-satin": inside("#b9babd", 0.30, metal=1.0), "in-chrome": inside("#d5d8da", 0.10, metal=1.0), "in-satin2": inside("#a3a4a8", 0.36, metal=1.0), "in-gloss": inside("#060607", 0.09), "in-dark": inside("#050506", 0.6), "in-liner": inside("#29292b", 0.8),
        "in-thread": inside("#c49a74", 0.75), "in-webbing": inside("#2a2a2c", 0.8, "linen", 0.05, 1.4, 0.6), "in-rubber": inside("#262627", 0.8), "in-strip": dict(kind="lamp"), "in-lamp": dict(kind="lamp", pigment="#d8d4c8", glow="#ffe9c8"),
        "in-icon": dict(kind="lamp", pigment="#c9cacb", glow="#eef4ff", power=0.35), "in-red": dict(kind="lamp", pigment="#b0170f", glow="#ff2a18", power=0.35),
    }  # fmt: skip


def build(G, pane):
    H = Room()
    dash(H, G), vents(H), console(H), door(H, G), door(H, G, "cabin", 0.335, 1.05, False)
    display, steer = screen(H), wheel(H)
    # from inside, the black print round the windscreen is matt: gloss there would mirror the bonnet as a dark wave
    F = panels.Flat(pane)
    U, V = F.pu[-1], F.pv[-1]
    whole = sg.box(0, 0, U, V)
    v, n, f = panels.cut(pane, F, whole.difference(sg.box(-1, 0.10, U - 0.055, V - 0.055).buffer(-0.03).buffer(0.03)).intersection(whole), gap=0, inset=0.011, radius=0.0005, depth=0.001)
    H.put("cabin", "in-dark", (v, -n, f[:, ::-1]), (v - n * 0.0004, n, f))
    T = Linings(H, G, FLOOR, SEATS[0][0], wide=1.03, ahead=-0.02, behind=0.03)
    T.ground(), T.pedals(), T.pillars(split=(0.19, 0.335)), T.headliner(hole=(0.43, -0.28, 1.0)), T.back()
    inner = T.mirror(eye=(EYE[1], EYE[2]))
    for x, y, z, L_ in ((0.140, 0.600, BENCH - 0.065, 0.062), (-0.140, 0.600, BENCH - 0.065, 0.062), (-0.085, 0.600, BENCH - 0.065, 0.062)):
        buckle(H, (x, y, z), (0, 0.45, -0.9), (0, 0.9, 0.45), L=L_)
    for x in (-0.158, 0.158):
        buckle(H, (x, M["bk"][1], M["bk"][2] + 0.05), (0, 0.95, -0.25), (0, 0.25, 0.95))
    one = dict(yoke="in-hide")  # one colour all over, and no pattern but the holes
    # its back is shorter than the VF 7's, for which the seat was drawn, and the headrest sat low in the photographs
    lower = lambda v: v - np.c_[0 * v[:, 0], 0.055 * np.clip((v[:, 1] - 0.62) / 0.58, 0, 1), 0 * v[:, 0]]
    for f, m in seats.front(one, triangles=False).items():
        H.put("seat", f, *[(lower(q[0]) + SEATS[0], *q[1:]) for q in m], mirror=False)
    for f, m in seats.bench(one, triangles=False, back=BENCH).items():
        H.put("cabin", f, *m, mirror=False)
    return H, display, steer, inner


r4 = lambda c: [round(float(v), 4) for v in c]


def openings(G):
    two = lambda P: [[-x, y, z] for x, y, z in P]
    b, r = even(G["belt"], 300), even(G["rail"], 300)
    q = lambda l, z: at_z(l, z).tolist()
    front = [q(b, -0.76), q(b, 0.15), q(r, 0.17), q(r, -0.40)]
    rear = [q(b, 0.33), q(b, 1.35), q(r, 1.25), q(r, 0.33)]
    y = lambda z: float(np.interp(z, G["roof"][:, 2], G["roof"][:, 1]))
    quad = lambda a, c: [[-a[0], a[1], a[2]], a, c, [-c[0], c[1], c[2]]]
    roof = [[-0.43, y(-0.25), -0.25], [0.43, y(-0.25), -0.25], [0.43, y(0.95) - 0.01, 0.95], [-0.43, y(0.95) - 0.01, 0.95]]
    return [[p] + [r4(c) for c in cs] for p, cs in ((0.70, quad(G["ws_low"][-1], G["ws_top"][-1])), (0.69, two(front)), (0.69, front), (0.10, two(rear)), (0.10, rear), (0.03, roof), (0.08, quad(G["rg_top"][-1], G["rg_low"][-1])))]


if __name__ == "__main__":
    G, pane = lines()
    info = json.loads((WORK / "body.json").read_text())
    H, display, steer, inner = build(G, pane)
    F = finishes()
    fine = {"in-thread": 0.0003, "in-satin": 0.00012, "in-gloss": 0.00015, "in-low": 0.0004, "in-carpet": 0.0006, "in-mat": 0.0006, "in-dark": 0.0004, "in-liner": 0.0004, "in-webbing": 0.0004, "in-rubber": 0.0003, "rubber": 0.0002, "chrome": 0.0002}
    glass = dict(windscreen=0.70, roof=0.03, rearscreen=0.08, tint=0.10, **{"pane-l": 0.69, "pane-r": 0.69})
    n = write(H, pickle.load(open(WORK / "body.pkl", "rb")), F, SEATS, glass, ASSET, WORK, error=fine, crisp=("in-chrome", "in-gloss", "in-satin", "in-satin2", "in-dash"), samples=int(os.environ.get("SAMPLES", 48)), fast="fast" in sys.argv, kept="kept" in sys.argv, mapped=("in-perf",), behind=0.013, close=pickle.load(open(WORK / "close.pkl", "rb")))
    pickle.dump(dict(H), open(WORK / "cab.pkl", "wb"))
    S = json.loads((ASSET / "sheet.json").read_text())
    S["parts"]["steer"] = dict(role="steering", **steer)
    for side, s in (("l", -1), ("r", 1)):
        S["parts"]["door-f" + side] = dict(role="door", pivot=r4((s * info["hinge"][0], *info["hinge"][1:])), angle=round(s * 1.12, 3))
    S["finishes"] = {k: v for k, v in S["finishes"].items() if not k.startswith("in-")} | F
    S["driver"] = EYE
    sx, _, sz = SEATS[0]
    rail, belt = even(G["rail"], 300), even(G["belt"], 300)
    hb = at_z(belt, -0.35)
    S["cabin"] = dict(
        seats=SEATS, openings=openings(G), lines=[],
        entry=dict(seat=[sx, round(sz - 0.26, 3)], handle=r4([-info["handle"][0], *info["handle"][1:]]), grip=r4([-hb[0] + 0.05, hb[1] + 0.005, -0.37]), tow=r4([-at_z(belt, 0.06)[0] + 0.05, at_z(belt, 0.06)[1] + 0.01, 0.06]), elbow=[-0.37, 1.04, -0.18],
                   sill=dict(outer=-0.94, inner=-0.72, top=round(FLOOR + 0.105, 3)), railX=round(-float(at_z(rail, 0)[0]) - 0.02, 3), rail=[[z, round(float(at_z(rail, z)[1]) - 0.03, 3)] for z in (-0.6, -0.4, -0.2, 0, 0.15, 0.25)], pillar=0.255),
        rests=dict(sill=r4([-hb[0] + 0.06, at_z(belt, -0.255)[1] + 0.005, -0.255]), feet=[[-0.565, FLOOR + 0.105, -0.80], [-0.225, FLOOR + 0.105, -0.80]], cup=[0.040, 0.782, -0.40]),
        mirrors=[info["mirror"][0], inner, info["mirror"][1]], display=display, windscreen=info["windscreen"], eye=EYE,
        rain=dict(wipers=[[-0.585, -0.03, 0.18, 0.80], [0.035, -0.035, 0.17, 0.72]], arc=[0.054, 0.729], panes=[  # spindles estimated
            *[dict(part="door-f" + s, finish="pane-" + s, across=[0, 0, 1], up=[0, 1, 0], drift=-0.91, opens=True) for s in "lr"], dict(part="body", finish="tint", across=[0, 0, 1], up=[0, 1, 0], drift=-0.91),
            dict(part="body", finish="roof", across=[1, 0, 0], up=[0, 0, 1], drift=0.0, flat=True), dict(part="body", finish="rearscreen", across=[1, 0, 0], up=[0, 0, -1.1], drift=-0.6)]),
    )  # fmt: skip
    write_json(ASSET / "sheet.json", S)
    print("triangles", sum(n.values()), dict(sorted(n.items(), key=lambda a: -a[1])[:14]))
