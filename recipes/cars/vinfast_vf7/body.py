"""The outside: large sheets, the panels cut from them, glass, lamps, trim and wheels. Writes WORK/body.pkl."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from shapely import affinity
from scipy.interpolate import PchipInterpolator
from vehicles import panels, wheels
from vehicles.photos import Camera
from vehicles.shapes import both, ease, even, face, grid, join, lerp, nrm, oval, skin
from vehicles.sheet import resample

from sheets import lofted, outside

H = Heap()
RAW = json.loads((WORK / "lines.json").read_text())
L = {k: A(v, float) for k, v in RAW.items() if k not in ("band", "hood", "trace")}
T = RAW["trace"]
CAMS = {k: Camera(r["c"], r["size"]) for k, r in (json.loads((MEASURED / "cameras.json").read_text()) if (MEASURED / "cameras.json").exists() else {}).items()}
FAR = 60.0


def rays(view, p):
    """Sight lines through a trace: pixels of a solved photograph, or metres of a flat drawing."""
    p = A(p, float)
    if view in CAMS:
        c = CAMS[view]
        return np.repeat(c.place[None], len(p), 0), c.sight(p)
    o = {"side": lambda a, b: np.c_[np.full(len(a), FAR), b, a], "front": lambda a, b: np.c_[a, b, np.full(len(a), -FAR)], "rear": lambda a, b: np.c_[a, b, np.full(len(a), FAR)], "top": lambda a, b: np.c_[a, np.full(len(a), FAR), b]}[view](*p.T)
    d = {"side": (-1, 0, 0), "front": (0, 0, 1), "rear": (0, 0, -1), "top": (0, -1, 0)}[view]
    return o, np.tile(A(d, float), (len(p), 1))


class Skin:
    """A sheet with its flat map, and traces laid on it."""

    def __init__(s, sheet):
        s.S, s.F = sheet, panels.Flat(sheet)
        s.lines = []

    def lay(s, view, p, step=0.02, close=False):
        o, d = rays(view, p)
        k = [panels.lay(a, [b], s.S, s.F)[0] for a, b in zip(o, d)]
        return A(k)

    def trace(s, name, sharp=38, closed=False):
        t = T[name]
        q = s.lay(t["view"], t["at"])
        return panels.curve(q, sharp, closed=closed or t.get("closed", False))

    def loop(s, name, r=0.0, sharp=38):
        return panels.rnd(panels.big(sg.Polygon(s.trace(name, sharp, True)).buffer(0)), r)

    def on(s, P, ext=0.0):
        return panels.on(s.S, s.F, P, ext=ext)

    def cut(s, poly, **k):
        return panels.cut(s.S, s.F, poly, **k)

    def at(s, q, inset=0.0):
        u, v = s.F.back(np.atleast_2d(q))
        return s.S.eval(u, v) - s.S.frame(u, v)[2] * np.reshape(inset, (-1, 1))


def panel(skin_, part, finish, poly, mirror=True, dark="black", **k):
    """A panel on the heap, with the walls of its shut lines dark."""
    w = []
    for p in getattr(poly, "geoms", [poly]):
        if p.area > 3e-5:
            H.put(part, finish, skin_.cut(p, walls=w, **k), mirror=mirror)
    for m in w:
        H.put(part, dark, m, mirror=mirror)


# ---------------------------------------------------------------- sheets
band = outside(lofted(RAW["band"], np.r_[0:len(RAW["band"][0])].astype(float), [0, 0.14, 0.28, 0.42, 0.56, 0.68, 0.78, 0.87, 0.94, 1.0]), A([0, 0.7, 0]))
B = Skin(band)
UB, VB = B.F.pu[-1], B.F.pv[-1]
fr = B.S.P.reshape(*B.S.shape, 3)


def ruled(rows, nu=8, nv=5, inner=(0, 0.6, 0)):
    return Skin(outside(lofted(rows, np.linspace(0, 1, nu), np.linspace(0, 1, nv), 160, 70), A(inner)))


edge = lambda P, n=60: even(P, n)
front_top = A(RAW["band"][-1], float)
k_c = int(np.argmin(np.abs(front_top[:, 2] + 1.2)))
nose = edge(front_top[: k_c + 1], 60)
wsl = edge(L["ws_low"], 60)
# Bonnet: from its front edge and its side shut line back to the foot of the windscreen.
side_at = lambda t: nose[-1] * (1 - t) + wsl[-1] * t
hood_rows = []
for t in np.linspace(0, 1, 6):
    q = lerp(nose, wsl, t)
    hood_rows.append(q)
corner = int(np.argmax(nose[:, 0] > 0.68))
C_ = [(x, z) for x, z in ()]
gx = np.linspace(0, 1, 26)
rows = []
sideline = np.vstack([front_top[3 : k_c + 1], wsl[-1:]])  # the shut line from the nose's corner to the scuttle
frontline = front_top[:4]
for t in np.linspace(0, 1, 7):
    e = resample(sideline, 200)[int(t * 199)]
    m = lerp(frontline[0], wsl[0], t)
    f = resample(frontline, 26)
    w = resample(L["ws_low"], 26)
    q = lerp(f, w, t)
    q = q + (e - q[-1]) * (gx[:, None] ** 3)
    q[:, 1] += 0.030 * np.sin(np.pi * t) * (1 - gx**2 * 0.6)
    rows.append(q)
HD = ruled(rows, 9, 7)
# Glass and roof: straight between measured edges, with a little bow.
bow = lambda a, b, h, n=7: [lerp(a, b, t) + A([0, 0, 0]) + nrm(A(h, float)) * np.linalg.norm(h) * 4 * t * (1 - t) for t in np.linspace(0, 1, n)]
WS = ruled(bow(edge(L["ws_low"], 40), edge(L["ws_top"], 40), (0, 0.030, -0.030)), 7, 5)
RG = ruled(bow(edge(L["rg_low"], 40), edge(L["rg_top"], 40), (0, 0.020, 0.030)), 7, 5)
SG_ = ruled(bow(edge(L["belt"], 60), edge(L["rail"], 60), (0.022, 0, 0)), 9, 5)
mid = L["roof"]
railz = lambda z: A([np.interp(z, L["rail"][:, 2], L["rail"][:, k]) for k in range(3)])
rows = []
for z in np.linspace(-0.42, 1.72, 12):
    c = A([0, np.interp(z, mid[:, 2], mid[:, 1]), z])
    if z < -0.30:
        e = A([0.555, 1.522, z + 0.05])
    elif z < 0.95:
        e = railz(z) + [-0.02, 0.028, 0]
    else:
        q = railz(0.95) + [-0.02, 0.028, 0]
        t = (z - 0.95) / 0.77
        e = lerp(q, A([0.545, 1.435, 1.70]), t)
    x = np.linspace(0, 1, 16)
    y = c[1] + (e[1] - c[1]) * x**3.2
    rows.append(np.c_[x * e[0], y, c[2] + (e[2] - c[2]) * x**2])
RF = ruled(rows, 7, 9)

# ---------------------------------------------------------------- side and ends
arch = lambda z, r, n=80: np.c_[z + r * np.cos(np.linspace(-0.5, np.pi + 0.5, n)), TYRE / 2 + r * np.sin(np.linspace(-0.5, np.pi + 0.5, n))]
line = lambda *p: B.lay("side", even(A(p, float), 40))
flat_side = {k: B.trace(k) for k in ("door_a", "door_b", "door_c", "bump_f", "bump_r", "clad")}
af, ar = B.lay("side", arch(-AXLE, 0.402)), B.lay("side", arch(AXLE, 0.402))
cf, cr = B.lay("side", arch(-AXLE, 0.452)), B.lay("side", arch(AXLE, 0.452))
box = [A([(0, 0), (UB, 0)]), A([(UB, 0), (UB, VB)]), A([(UB, VB), (0, VB)]), A([(0, VB), (0, 0)])]
ends = [B.trace(k) for k in ("lamp_f", "low_f", "gate_low", "low_r")]
ll = lambda q, u1: np.vstack([q, [(u1, q[-1, 1])]])
FACES = panels.faces([*box, *flat_side.values(), af, ar, cf, cr, *ends])


def pick(view, *pts):
    return panels.face(FACES, *[B.lay(view, [p])[0] for p in pts])




def backing(skin_, part, poly, inset=0.022, grow=0.004):
    """Black board behind the shut lines, so that no daylight comes through them."""
    for p in getattr(poly, "geoms", [poly]):
        if p.area > 3e-4:
            H.put(part, "black", skin_.cut(p.buffer(grow), gap=0, inset=inset, cell=0.05, step=0.03, radius=0.001, depth=0.002))


PAINT = dict(gap=0.0038)
door_f, door_r = pick("side", (-0.3, 0.7)), pick("side", (0.6, 0.7))
fender = pick("side", (-1.42, 0.90))
rear = pick("side", (1.5, 1.0))
wells = pick("side", (-AXLE, 0.4)).union(pick("side", (AXLE, 0.4)))
for part, p in (("door-fr", door_f), ("body", door_r), ("body", fender), ("body", rear)):
    panel(B, part, "paint", p, **PAINT)
    backing(B, part, p)
bumper = pick("front", (0.2, 0.65))
panel(B, "body", "paint", bumper, **PAINT)
backing(B, "body", bumper)
strip = pick("front", (0.2, 0.84))
panel(B, "body", "drl", strip, gap=0.003)
low = [f for f in FACES if not any(f.intersection(q).area > 0.5 * f.area for q in (door_f, door_r, fender, rear, bumper, strip, wells)) and f.area > 2e-4]
for f in low:
    c = B.at(A(f.representative_point().coords))[0]
    door = -0.93 < c[2] < 0.18
    panel(B, "door-fr" if door else "body", "trim", f, gap=0.002)
panel(HD, "body", "paint", sg.box(HD.F.pu[0], HD.F.pv[0], HD.F.pu[-1], HD.F.pv[-1]), **PAINT)
full = lambda s: sg.box(s.F.pu[0], s.F.pv[0], s.F.pu[-1], s.F.pv[-1])
panel(WS, "body", "windscreen", full(WS), gap=0, radius=0.001, depth=0.004)
panel(RG, "body", "rearscreen", full(RG), gap=0, radius=0.001, depth=0.004)
panel(RF, "body", "roof", full(RF), gap=0, radius=0.001, depth=0.004)
sgp = full(SG_)
f_ = lambda z: np.interp(z, SG_.at(np.c_[np.linspace(0, SG_.F.pu[-1], 60), np.full(60, 0.1)])[:, 2], np.linspace(0, SG_.F.pu[-1], 60))
cutz = [f_(0.17), f_(0.29)]
side_glass = panels.faces([A(sgp.exterior.coords), A([(cutz[0], -1), (cutz[0], 1)]), A([(cutz[1], -1), (cutz[1], 1)])])
for g in side_glass:
    x = g.representative_point().x
    if x < cutz[0]:
        panel(SG_, "door-fr", "pane-r", g, gap=0, radius=0.001, depth=0.004)
    elif x < cutz[1]:
        panel(SG_, "body", "black", g, gap=0.004)
    else:
        panel(SG_, "body", "tint", g, gap=0, radius=0.001, depth=0.004)
# pillar between windscreen and side glass
n = 40
ws = even(np.vstack([L["ws_low"][-1:], L["ws_top"][-1:]]), n)
fr_ = L["rail"][L["rail"][:, 2] < -0.1]
pl = even(fr_, n)
H.put("body", "paint", face(skin([ws, lerp(ws, pl, 0.5) + [0.012, 0.010, -0.010], pl], [6, 6]), (30, 10, -30)))
up = even(L["rail"][(L["rail"][:, 2] >= -0.16)], 60)
zz = np.clip(up[:, 2], -0.42, 1.72)
re_ = np.stack([np.interp(zz, [r[-1][2] for r in rows], [r[-1][k] for r in rows]) for k in range(3)], 1)
H.put("body", "paint", face(skin([up, lerp(up, re_, 0.5) + [0.012, 0.008, 0], re_], [6, 6]), (30, 30, 0)))

# the broad pillar behind the side glass, over to the rear screen's edge
a_ = even(np.vstack([L["rail"][L["rail"][:, 2] > 0.9], L["belt"][-1:]]), n)
b_ = even(np.vstack([L["rg_top"][-1:] + [0.02, 0.01, -0.03], L["rg_low"][-1:]]), n)
H.put("body", "black", face(skin([a_, lerp(a_, b_, 0.5) + [0.022, 0.012, 0.012], b_], [7, 7]), (30, 20, 30)))

# ---------------------------------------------------------------- wheels
R = 0.254 + 0.0075


def wheel(part, x, z):
    lip = 0.2032 / 2 + 0.0085
    disc_ = sg.Point(0, 0).buffer(R, 128)
    ringp = disc_.difference(sg.Point(0, 0).buffer(R - 0.006, 128))
    one = sg.Polygon([(0.03, -0.030), (0.10, -0.022), (R, -0.034), (R, 0.012), (0.10, 0.018), (0.03, 0.030)])
    F_ = shapely.unary_union([affinity.rotate(one, 36 * k, origin=(0, 0)) for k in range(10)] + [ringp, sg.Point(0, 0).buffer(0.07, 48)]).intersection(disc_).buffer(0.002).buffer(-0.004).buffer(0.002)
    sd = wheels.inside_by(F_)
    dish = lambda r: -np.interp(r, [0, 0.06, 0.12, 0.2, 0.26], [0.040, 0.036, 0.020, 0.006, 0.0])
    hgt = lambda q: dish(np.hypot(*q.T)) + 0.0025 * (1 - np.exp(-np.maximum(sd(q), -0.001) / 0.0045))
    put = lambda p, f, m: H.put(p, f, (m[0] * [1, 1, 1] + [x, TYRE / 2, z], m[1], m[2]))
    put(part, "rim", wheels.relief(F_, hgt, wall=0.040))
    put(part, "rim", wheels.orient(wheels.barrel(R, 0.2032 + 0.017), lambda V: -np.c_[V[:, 0] * 0, V[:, 1:]]))
    put(part, "rubber", wheels.orient(wheels.tyre(245, 45, 20, 0.2032, -lip), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]]))
    put(part, "metal", wheels.orient(wheels.disc(0.170), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:]]))


PIV = {}
for n_, z in (("f", -AXLE), ("r", AXLE)):
    face_x = TRACK / 2 + 0.2032 / 2 + 0.0085
    wheel(f"wheel-{n_}r", face_x, z)
    PIV[n_] = (TRACK / 2, TYRE / 2, z)
H.put("hub-fr", "metal", (lambda m: (m[0] + [TRACK / 2 + 0.11, TYRE / 2, -AXLE], m[1], m[2]))(wheels.caliper(mid=0.0)))
# wells and floor
for z in (-AXLE, AXLE):
    t = np.linspace(-0.35, np.pi + 0.35, 48)
    G = np.stack([np.c_[np.full(48, px), 0.36 + r * np.sin(t), z + r * np.cos(t)] for r, px in ((0.402, 0.90), (0.412, 0.88), (0.415, 0.58), (0.40, 0.55), (0.10, 0.545))])
    H.put("body", "trim", face(grid(G), (0.75, 0.36, z)))
P = [(0.86, -0.98), (0.86, 0.97), (0.55, 0.99), (0.55, 1.86), (0.50, 2.12), (0, 2.18), (0, -2.24), (0.52, -2.17), (0.70, -1.95), (0.55, -1.88), (0.55, -1.0)]
H.put("body", "trim", face(plate(sg.Polygon(P), lambda p, h: np.c_[p[:, 0], 0.235 - np.reshape(h, -1), p[:, 1]], 0.002, 0, 1), (0, -300, 0)))


def sinking():
    """The circle a side window follows as it sinks, from three places up the glass, and the line it sinks behind."""
    u = f_(-0.25)
    p = SG_.at(np.c_[np.full(3, u), np.linspace(0.02, 0.98, 3) * SG_.F.pv[-1]])
    p[:, 0] *= -1  # the left one
    M = np.c_[2 * (p[1:, 0] - p[0, 0]), 2 * (p[1:, 1] - p[0, 1])]
    c = np.linalg.solve(M, (p[1:, :2] ** 2).sum(1) - (p[0, :2] ** 2).sum())
    r = np.hypot(*(p[0, :2] - c))
    b = L["belt"][(L["belt"][:, 2] < 0.3)]
    k = np.polyfit(b[:, 2], b[:, 1], 1)
    return dict(axis=c.tolist(), travel=float((p[2, 1] - p[0, 1] + 0.03) / r), belt=[float(k[1]), float(k[0])])



def mirror(c, wide=0.215, high=0.135, deep=0.115, yaw=18, tilt=-7):
    """A door mirror: a rounded shell, its glass, a black foot. c is the middle of the glass."""
    c = A(c, float)
    n = np.linspace(0, 1, 34)
    out = c[0] - wide * 0.47 + wide * 1.0 * n
    full = np.sqrt(np.clip(1 - np.abs(2 * n - 1) ** 3.4, 0, 1))
    path = np.c_[out, np.full(34, c[1]) + 0.004 * n, c[2] - deep * 0.42 + 0.055 * n]
    sec = np.stack([oval(max(deep * 0.55 * (0.85 - 0.25 * a) * f, 0.002), max(high * 0.56 * (1 - 0.12 * a) * f, 0.002), 40, 2.7) for a, f in zip(n, full)])
    shell = tube(path, sec, up=(0, 1, 0))
    back_ = lambda v: v[:, 2] > np.interp(v[:, 0], path[:, 0], path[:, 2]) + deep * 0.30
    v, nn, f = shell
    low_ = v[f].mean(1)[:, 1] < c[1] - high * 0.26
    H.put("door-fr", "paint", (v, nn, f[~low_]))
    H.put("door-fr", "black", (v, nn, f[low_]))
    a, b = np.radians(yaw), np.radians(tilt)
    w = nrm(A([-np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)]))
    x = nrm(np.cross([0, 1.0, 0], w))
    y = np.cross(w, x)
    at = lambda p, h: c + p[:, :1] * x + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * w
    g = sg.box(-wide * 0.40 + 0.03, -high * 0.40 + 0.03, wide * 0.40 - 0.03, high * 0.40 - 0.03).buffer(0.03, quad_segs=10)
    H.put("door-fr", "black", plate(g.buffer(0.007), lambda p, h: at(p, h - 0.0015), 0.030, 0.003, 3))
    H.put("door-fr", "mirror", plate(g, lambda p, h: at(p, h), 0.002, 0.0004, 1))
    H.put("door-fr", "black", tube([c + [-wide * 0.30, -high * 0.42, -deep * 0.35], c + [-wide * 0.52, -high * 0.62, -deep * 0.35], c + [-wide * 0.80, -high * 0.72, -deep * 0.35]], oval(0.030, 0.014, 20, 3), up=(0, 0, 1)))
    span = [round(wide * 0.80, 4), round(high * 0.80, 4)]
    m = lambda s: dict(part="door-f" + ("r" if s > 0 else "l"), center=[round(s * c[0], 4), round(c[1], 4), round(c[2], 4)], span=span, yaw=s * yaw, tilt=tilt, fov=26, toe=round(-s * float(a), 4))
    return [m(-1), m(1)]


def screen_grid(across=33, up=13):
    """The windscreen as places, row by row from the bottom left, for wipers and rain."""
    U, V_ = WS.F.pu[-1], WS.F.pv[-1]
    P = []
    for v in np.linspace(0.02, 0.98, up):
        q = WS.at(np.c_[np.linspace(0, U, 80), np.full(80, v * V_)])
        w = q[-1, 0]
        for x in np.linspace(-w, w, across):
            P += [round(float(x), 4)] + [round(float(np.interp(abs(x), q[:, 0], q[:, k])), 4) for k in (1, 2)]
    return dict(across=across, up=up, points=P)


INFO = dict(mirror=mirror([1.0, 1.125, -0.69]), windscreen=screen_grid(), handle=[-0.93, 0.93, 0.06],pivots=PIV, pane=sinking(), hinge=[0.90, 0.60, -0.925], plates=[dict(center=[0, 0.62, 2.262], size=[0.33, 0.165], tilt=0.0, about="Vietnam's short plate. The place supplies the picture")])
json.dump(INFO, open(WORK / "body.json", "w"))
pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
print("window", INFO["pane"])
if __name__ == "__main__":
    import cv2

    im = np.full((760, 2700, 3), 255, np.uint8)
    rng = np.random.default_rng(3)
    for f in FACES:
        p = np.int32(np.c_[A(f.exterior.coords)[:, 0] * 500 + 20, 700 - A(f.exterior.coords)[:, 1] * 500])
        cv2.fillPoly(im, [p], rng.integers(120, 250, 3).tolist())
        cv2.polylines(im, [p], True, (0, 0, 0), 1)
    cv2.imwrite(str(WORK / "flat.png"), im)
