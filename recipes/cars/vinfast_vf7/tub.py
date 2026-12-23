"""The cabin round the seats: floor, mats, pedals, belts, pillars, headliner, boot. It hangs on the glass lines
of the body, so it follows when those are measured again. Nothing here was seen in a photograph under an open
licence: heights and widths are common ones, fitted between the measured glass and the published ground clearance."""
from kit import *
import shapely
import shapely.geometry as sg
from shapely import affinity
from scipy.interpolate import PchipInterpolator
from vehicles.shapes import arc, both, ease, even, face, frames, grid, lerp, nrm, oval, skin


FLOOR = 0.345
SEATS = [[-0.375, 0, 0.305], [0.375, 0, 0.305]]
BENCH = 1.075


def rr(w, h, r):
    return sg.box(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r).buffer(r, quad_segs=8)


def at_z(line, z):
    """The place on a line at a given z."""
    l = A(line)[np.argsort(A(line)[:, 2])]
    return np.stack([np.interp(z, l[:, 2], l[:, k]) for k in range(3)], -1)


def slab(H, part, finish, c, x, y, poly, thick, r, h=None, mirror=False):
    """A rounded block standing on a place: x and y across it, its top towards x cross y."""
    c, x = A(c, float), nrm(A(x, float))
    y = nrm(A(y, float) - x * (A(y, float) @ x))
    n = np.cross(x, y)
    H.put(part, finish, plate(poly, lambda p, q: c + p[:, :1] * x + p[:, 1:2] * y + np.reshape(q, (-1, 1)) * n, thick, r, 3, h=h), mirror=mirror)


def strap(H, P, N, w=0.047, th=0.0012, part="cabin", mirror=True):
    P = even(P, max(30, int(arc(A(P, float))[-1] / 0.012)))
    k = np.linspace(0, 1, len(P))
    N = nrm(np.stack([np.interp(k, np.linspace(0, 1, len(N)), A(N, float)[:, i]) for i in range(3)], 1))
    t = nrm(np.gradient(P, axis=0))
    s = nrm(np.cross(t, N))
    u = np.cross(s, t)
    sec = A([(-w / 2, 0), (-w / 2 + 0.001, th), (-w / 6, th * 0.75), (w / 6, th * 0.75), (w / 2 - 0.001, th), (w / 2, 0), (w / 2 - 0.001, -th), (-w / 2 + 0.001, -th)])
    Q = P[:, None] + sec[None, :, :1] * s[:, None] + sec[None, :, 1:] * u[:, None]
    v, n, f = grid(Q, True, True)
    if ((v - np.repeat(P, len(sec), 0)) * n).sum() < 0:
        n, f = -n, f[:, ::-1]
    H.put(part, "in-webbing", (v, n, f), mirror=mirror)


def floor(H):
    xs = A([0, 0.09, 0.132, 0.145, 0.160, 0.30, 0.45, 0.58, 0.67, 0.695, 0.712, 0.726])
    up = A([0.055, 0.055, 0.045, 0.02, 0.004, 0, 0, 0, 0.010, 0.045, 0.085, 0.098])
    zs = np.r_[-1.15, -1.10, -1.04, -0.98, -0.93, -0.88, -0.82, np.linspace(-0.70, 0.55, 13), 0.62, 0.76, 0.84, 0.92]
    fy = PchipInterpolator([-1.15, -1.04, -0.96, -0.88, -0.80, -0.6, 0.35, 0.55, 0.95], FLOOR + A([0.46, 0.29, 0.145, 0.045, 0.010, 0.0, 0.0, 0.006, 0.012]))
    X, Z = np.meshgrid(xs, zs)
    H.put("cabin", "in-carpet", face(grid(np.stack([X, fy(Z) + up[None], Z], -1)), (0.3, 3, -0.2)))
    H.put("cabin", "in-low", face(skin([np.c_[np.full(14, x), np.full(14, FLOOR + y), np.linspace(-0.86, 1.02, 14)] for x, y in ((0.722, 0.096), (0.738, 0.102), (0.790, 0.101), (0.812, 0.092), (0.822, 0.070))], 2), (0.72, 3, 0.1)))
    H.put("cabin", "in-low", face(skin([A([(0.80, FLOOR + 0.09, -0.78), (0.80, 0.65, -0.78), (0.80, 0.90, -0.78)]), A([(0.742, FLOOR + 0.09, -0.835), (0.742, 0.65, -0.835), (0.742, 0.90, -0.835)]), A([(0.715, FLOOR + 0.11, -0.93), (0.715, 0.66, -0.93), (0.715, 0.86, -0.93)]), A([(0.68, 0.64, -1.08), (0.68, 0.74, -1.08), (0.68, 0.86, -1.08)])], 4), (0, 0.7, -0.8)))
    H.put("cabin", "in-satin2", plate(sg.box(-0.23, -0.012, 0.23, 0.012).buffer(0.003), lambda p, h: np.c_[0.762 - p[:, 1], np.full(len(p), FLOOR + 0.1045) + np.reshape(h, -1), -0.28 + p[:, 0] * -1], 0.003, 0.0010, 2))

    def mat(poly):
        lay = lambda p, h: np.c_[p[:, 0], fy(p[:, 1]) + 0.012 + np.reshape(h, -1), p[:, 1]]
        H.put("cabin", "in-mat", face(plate(poly, lay, 0.008, 0.002, 2, h=0.05), (poly.centroid.x, 30, poly.centroid.y)))
        R = even(A(poly.buffer(-0.006).exterior.coords), 260)[:-1]
        H.put("cabin", "in-low", tube(lay(R, np.full(len(R), 0.0005)), oval(0.0060, 0.0022, 8), closed=True))

    mat(sg.Polygon([(0.19, -0.94), (0.36, -0.985), (0.58, -0.975), (0.650, -0.90), (0.665, -0.60), (0.660, -0.28), (0.640, -0.23), (0.195, -0.23), (0.172, -0.27), (0.172, -0.89)]).buffer(-0.03).buffer(0.03))
    mat(sg.Polygon([(0.03, 0.52), (0.665, 0.52), (0.665, 0.79), (0.03, 0.79)]).buffer(-0.03).buffer(0.03))
    H.put("cabin", "in-low", face(skin([np.c_[np.linspace(0, 0.68, 8), np.full(8, y), np.full(8, z)] for y, z in ((FLOOR, 0.86), (0.38, 0.815), (0.42, 0.800), (0.555, 0.592 + 0.2))], 3), (0, 0.4, -1)))
    return fy


def pedals(H, x0=-0.375):
    bx, by = (1, 0, 0), (0, 0.93, -0.36)
    y = FLOOR + 0.205
    slab(H, "cabin", "in-rubber", (x0 + 0.010, y, -0.945), bx, by, sg.Polygon([(-0.047, 0.030), (0.047, 0.030), (0.043, -0.034), (-0.043, -0.034)]).buffer(-0.008).buffer(0.012), 0.014, 0.004)
    slab(H, "cabin", "in-satin2", (x0 + 0.010, y, -0.9438), bx, by, rr(0.076, 0.046, 0.006), 0.002, 0.0008)
    slab(H, "cabin", "in-rubber", (x0 + 0.158, y - 0.015, -0.940), bx, (0, 0.86, -0.51), sg.Polygon([(-0.023, 0.075), (0.021, 0.075), (0.027, -0.075), (-0.027, -0.075)]).buffer(-0.008).buffer(0.010), 0.014, 0.004)
    slab(H, "cabin", "in-satin2", (x0 + 0.158, y - 0.0145, -0.9390), bx, (0, 0.86, -0.51), rr(0.030, 0.125, 0.006), 0.002, 0.0008)
    H.put("cabin", "in-low", tube([(x0 + 0.014, y + 0.007, -0.958), (x0 + 0.03, y + 0.08, -0.985), (x0 + 0.05, y + 0.20, -1.01), (x0 + 0.055, y + 0.32, -1.02)], oval(0.011, 0.006, 14, 3), up=(0, 0, 1)), mirror=False)
    H.put("cabin", "in-low", tube([(x0 + 0.158, y + 0.02, -0.965), (x0 + 0.158, y + 0.10, -1.01), (x0 + 0.155, y + 0.22, -1.02)], oval(0.012, 0.008, 14, 3), up=(0, 0, 1)), mirror=False)
    slab(H, "cabin", "in-rubber", (x0 - 0.205, FLOOR + 0.11, -0.955), bx, (0, 0.80, -0.60), rr(0.095, 0.235, 0.02), 0.02, 0.004)


def rails(L, n=40):
    """The edges of glass that the linings start from, evenly stepped: belt, cant rail, windscreen side and top."""
    ws = even(np.vstack([L["ws_low"][-1:], L["ws_side"][1:-1], L["ws_top"][-1:]]) if "ws_side" in L else np.vstack([L["ws_low"][-1:], L["ws_top"][-1:]]), n)
    return dict(ws=ws, rail=even(L["rail"], 160), belt=even(L["belt"], 160))


def pillars(H, L, split=(0.17, 0.30), rear=1.02):
    """split: where the front door's glass ends and the rear one's begins, at the top."""
    R = rails(L)
    rail = R["rail"]
    ends = lambda y0, y1, C: A([[np.interp(y, C[:, 1], C[:, k]) for k in range(3)] for y in np.linspace(y0, y1, 36)])
    W = R["ws"]
    front = rail[rail[:, 2] < split[0] - 0.12]
    y1 = min(W[-1, 1], front[:, 1].max()) - 0.012
    y0 = max(W[0, 1], front[0, 1]) + 0.004
    a, b = ends(y0, y1, W), ends(y0, y1, front)
    d = nrm(b - a)
    inn = nrm(np.cross(np.gradient(a, axis=0), d))
    inn *= np.sign((inn @ A([-1, 0, 1.0])).mean())
    row = lambda t, h: lerp(a, b, t) + inn * h
    H.put("cabin", "in-cloth", face(skin([a + inn * 0.002, row(0.05, 0.012), row(0.25, 0.028), row(0.5, 0.034), row(0.78, 0.028), row(0.97, 0.012), b + inn * 0.003], [2, 4, 5, 5, 4, 2]), (0, 1.25, 0)))
    # Between the doors: hard below the belt, cloth above.
    top = at_z(rail, sum(split) / 2)
    yy = np.r_[np.linspace(FLOOR + 0.06, 1.02, 14), np.linspace(1.05, top[1] - 0.012, 20)]
    belt = at_z(R["belt"], sum(split) / 2)
    px = np.interp(yy, [FLOOR, 0.60, 0.86, belt[1], top[1]], [0.735, 0.740, 0.735, belt[0] - 0.090, top[0] - 0.010])
    lean = np.interp(yy, [FLOOR, belt[1], top[1]], [-0.06, -0.03, 0.0])
    f, r = split[0] + lean - np.interp(yy, [FLOOR, belt[1], top[1]], [0.005, 0.0, 0.0]), split[1] + lean + np.interp(yy, [FLOOR, belt[1], top[1]], [0.02, 0.010, 0.0])
    col = lambda t, o, m: np.c_[px - o, yy, lerp(f, r, t)][m]
    for finish, m in (("in-low", yy < 1.03), ("in-cloth", yy > 1.03)):
        H.put("cabin", finish, face(skin([col(t, o, m) for t, o in ((-0.02, -0.035), (0, -0.012), (0.06, 0.006), (0.22, 0.014), (0.5, 0.017), (0.78, 0.014), (0.94, 0.006), (1.0, -0.012), (1.02, -0.035))], [1, 2, 2, 3, 3, 2, 2, 1]), (0, 1, split[0] + 0.1)))
    zb = split[0] + 0.075
    strap(H, [(px[-1] - 0.028, 1.26, zb), (px[-1] - 0.030, 1.20, zb - 0.002), (0.712, 1.04, zb - 0.008), (0.706, 0.80, zb - 0.012), (0.704, 0.55, zb - 0.012), (0.706, FLOOR + 0.08, zb - 0.010)], [(-1, 0, -0.1)] * 6)
    q = A([0.704, 0.86, zb - 0.012])
    H.put("cabin", "in-low", face(plate(rr(0.050, 0.062, 0.006), lambda p, h: q + np.c_[-np.reshape(h, -1) - 0.005, p[:, 1], p[:, 0]], 0.009, 0.003, 3), (0, 0.86, zb)))
    H.put("cabin", "in-satin", face(plate(sg.box(-0.014, -0.066, 0.014, -0.030).buffer(0.002).difference(sg.box(-0.008, -0.058, 0.008, -0.048)), lambda p, h: q + np.c_[-np.reshape(h, -1) - 0.004, p[:, 1], p[:, 0]], 0.003, 0.0008, 2), (0, 0.8, zb)))
    H.put("cabin", "in-low", face(plate(rr(0.075, 0.050, 0.012), lambda p, h: A([px[-1] - 0.020, 1.262, zb]) + np.c_[-np.reshape(h, -1) - 0.004, p[:, 1], p[:, 0]], 0.014, 0.004, 3), (0, 1.2, zb)))


def headliner(H, L, hole=(0.44, -0.20, 1.20)):
    """Cloth from the windscreen's top to the back, with an opening under the glass roof. hole: its half width, front and back."""
    w, z0, z1 = hole
    mid = L["roof"]
    y = lambda z: np.interp(z, mid[:, 2], mid[:, 1])
    rail = even(L["rail"], 200)
    zz = np.r_[np.linspace(L["ws_top"][-1, 2] + 0.02, z0, 8), np.linspace(z0, z1, 30)[1:], np.linspace(z1, L["rg_top"][-1, 2] - 0.02, 12)[1:]]
    e = at_z(rail, np.minimum(zz, rail[:, 2].max()))
    e[:, 2] = zz
    back = np.clip((zz - 1.05) / 0.5, 0, 1)
    e[:, 0] = lerp(e[:, 0], np.minimum(e[:, 0], L["rg_top"][-1, 0] + 0.05), back)
    e[:, 1] = np.maximum(e[:, 1], lerp(e[:, 1], y(zz) - 0.075, back))
    roof = lambda x: y(zz) - 0.012 - 0.030 * (x / 0.6) ** 2
    k = lambda x, d: np.c_[np.full(len(zz), x), roof(x) - d, zz]
    side = [e + [-0.004, -0.004, 0], e + [-0.016, 0.004, 0], lerp(e, k(w, 0.024), 0.35) + UP3 * 0.010, lerp(e, k(w, 0.024), 0.75) + UP3 * 0.006, k(w + 0.012, 0.024), k(w, 0.020), k(w, 0.0)]
    n = np.searchsorted(zz, [z0 - 1e-6, z1 + 1e-6])
    H.put("cabin", "in-cloth", face(skin(side, [2, 4, 5, 3, 2, 2]), (0, 1.0, 0.4)))
    for a, b in ((0, n[0] + 1), (n[1] - 1, len(zz))):
        x = np.linspace(0, w, 12)
        P = np.stack([np.c_[x, y(z) - 0.012 - 0.030 * (x / 0.6) ** 2 - 0.022, np.full(12, z)] for z in zz[a:b]])
        H.put("cabin", "in-cloth", face(grid(P), (0, 1.0, 0.4)))
        z = zz[b - 1] if a == 0 else zz[a]
        lip = np.c_[x, y(z) - 0.012 - 0.030 * (x / 0.6) ** 2, np.full(12, z)]
        H.put("cabin", "in-cloth", face(skin([lip - UP3 * 0.022, lip], 2), (0, 1.0, (z0 + z1) / 2)))
    # Lamp and switches in front, a mirror on its stem, sun visors, handles over the doors.
    zf = L["ws_top"][0, 2] + 0.10
    yf = y(zf) - 0.034
    lay = lambda p, h: np.c_[p[:, 0], yf - np.reshape(h, -1) + 0.10 * (p[:, 1] * 0), zf + p[:, 1]]
    H.put("cabin", "in-low", plate(rr(0.190, 0.115, 0.020), lambda p, h: lay(p, h + 0.014), 0.020, 0.005, 3), mirror=False)
    for x in (-0.055, 0.055):
        H.put("cabin", "in-lamp", plate(sg.Point(x, 0.0).buffer(0.018).union(sg.box(x - 0.018, -0.012, x + 0.018, 0.012)).buffer(0.002), lambda p, h: lay(p, h + 0.0152), 0.003, 0.001, 2), mirror=False)
    for x in (-0.015, 0.015):
        H.put("cabin", "in-gloss", plate(affinity.translate(rr(0.022, 0.030, 0.004), x, 0.0), lambda p, h: lay(p, h + 0.0155), 0.003, 0.001, 2), mirror=False)
    ws = L["ws_top"]
    for g in (-1, 1):
        a = A([g * 0.17, yf + 0.004, ws[0, 2] + 0.035])
        n_, u_ = nrm(A([0, -0.94, 0.34])), A([g * 1.0, 0, 0])
        v_ = np.cross(n_, u_) * g
        P = sg.Polygon([(0, 0), (0.335, 0.006), (0.330, 0.150), (0.01, 0.160)]).buffer(-0.02).buffer(0.02)
        H.put("cabin", "in-cloth", plate(P, lambda p, h: a + p[:, :1] * u_ + p[:, 1:2] * (v_ if v_[2] > 0 else -v_) + np.reshape(h, (-1, 1)) * n_ + n_ * 0.014, 0.016, 0.006, 4, h=0.03), mirror=False)
    for z in (-0.02, 0.72):
        q = at_z(rail, z)
        c = q + [-0.075, 0.018, 0]
        H.put("cabin", "in-low", tube([c + [0.030, 0.004, -0.085], c + [0.004, -0.020, -0.066], c + [0, -0.026, -0.040], c + [0, -0.026, 0.040], c + [0.004, -0.020, 0.066], c + [0.030, 0.004, 0.085]], oval(0.0085, 0.0060, 16), up=(1, 0, 0)))


UP3 = A([0, 1.0, 0])


def mirror_inside(H, L, driver=(-0.375, 1.22, 0.18)):
    """The mirror behind the windscreen, turned to the driver's eye and the back window."""
    t = L["ws_top"][0]
    c = A([0.0, t[1] - 0.105, t[2] + 0.060])
    n = nrm(nrm(A(driver, float) - c) + nrm(A([0, 1.30, 2.0]) - c))
    n = nrm(A([0, n[1], np.hypot(n[0], n[2])]))
    x = A([1.0, 0, 0])
    y = np.cross(n, x)
    at = lambda p, h: c + p[:, :1] * x + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * n
    W, T = 0.222, 0.056
    H.put("cabin", "in-low", plate(rr(W + 0.010, T + 0.010, 0.016), lambda p, h: at(p, h - 0.0005), 0.004, 0.0015, 3), mirror=False)
    H.put("cabin", "in-low", plate(rr(W + 0.010, T + 0.010, 0.016), lambda p, h: at(p * [-1, 1], -0.004 - h - 0.020 * np.clip(1 - (p[:, 0] / 0.115) ** 4, 0, 1) * np.clip(1 - (p[:, 1] / 0.034) ** 2, 0, 1)), 0.001, 0.0005, 1, h=0.008), mirror=False)
    H.put("lens-c", "mirror", plate(rr(W, T, 0.012), lambda p, h: at(p, h + 0.0004), 0.001, 0.0003, 1), mirror=False)
    H.put("cabin", "in-low", tube([c - n * 0.018, c - n * 0.035 + y * 0.03, A([0, t[1] - 0.030, t[2] - 0.030])], oval(0.011, 0.009, 14), up=x), mirror=False)
    H.put("cabin", "in-low", plate(rr(0.090, 0.075, 0.014), lambda p, h: A([0, t[1] - 0.030, t[2] - 0.028]) + np.c_[p[:, 0], p[:, 1] * 0.62 + np.reshape(h, -1) * -0.7, p[:, 1] * 0.78 + np.reshape(h, -1) * 0.7], 0.03, 0.006, 3), mirror=False)
    return dict(part="lens-c", center=(c + n * 0.0004).round(4).tolist(), span=[W, T], yaw=0, tilt=-2, fov=11, toe=0)


def back(H, L):
    """Behind the bench: pillars round the quarter glass, boot sides, floor, tailgate lining, parcel shelf."""
    belt, rail = even(L["belt"], 200), even(L["rail"], 200)
    end = rail[-1]
    gl = even(np.vstack([L["rg_top"][-1:], L["rg_side"][1:-1] if "rg_side" in L else np.zeros((0, 3)), L["rg_low"][-1:]]), 30)
    t = np.linspace(0, 1, 30)
    a = rail[rail[:, 2] > 1.0]
    a = even(np.vstack([a, lerp(end, gl[-1], 0.5)[None] + [0.03, -0.03, 0]]), 30)
    row = lambda k, d: lerp(a, gl, k) - np.c_[np.full(30, d), np.full(30, d * 0.5), np.zeros(30)]
    H.put("cabin", "in-cloth", face(skin([row(0.02, 0.006), row(0.12, 0.024), row(0.5, 0.034), row(0.88, 0.022), row(0.99, 0.006)], [3, 4, 4, 3]), (0, 1.1, 1.5)))
    low = even(np.vstack([belt[belt[:, 2] > 1.05][::12], lerp(end, gl[-1], 0.5)[None] + [0.03, -0.05, 0], gl[-1:]]), 40)
    k = lambda x, y, q: np.c_[lerp(low[:, 0] - 0.02, np.full(40, x), q), np.full(40, y), lerp(low[:, 2], np.linspace(1.24, 2.10, 40), q)]
    H.put("cabin", "in-low", face(skin([low + [-0.006, -0.004, 0], low + [-0.028, -0.018, 0], k(0.545, 0.98, 0.8), k(0.530, 0.88, 1)], [2, 4, 3]), (0, 1, 1.7)))
    H.put("cabin", "in-carpet", face(skin([k(0.530, 0.88, 1), k(0.520, 0.78, 1), k(0.510, 0.645, 1), k(0.49, 0.630, 1)], 3), (0, 1, 1.7)))
    H.put("cabin", "in-carpet", face(grid(np.stack([np.stack([np.linspace(0, 0.51, 7), np.full(7, 0.630), np.full(7, z)], 1) for z in np.linspace(1.20, 2.12, 8)])), (0, 3, 1.7)))
    g = even(L["rg_low"], 24)
    H.put("cabin", "in-low", face(skin([g + [0, -0.004, -0.004], g + [0, -0.018, -0.026], np.c_[g[:, 0], np.full(24, 1.02), g[:, 2] - 0.030], np.c_[g[:, 0], np.full(24, 0.85), g[:, 2] - 0.02], np.c_[g[:, 0], np.full(24, 0.66), g[:, 2] - 0.005]], [2, 4, 4, 3]), (0, 1, 1.5)))
    sh = lambda x, z: np.c_[x, np.full(len(x), 1.03) + 0.02 * (1 - (x / 0.6) ** 2), z]
    x = np.linspace(0, 0.535, 14)
    H.put("cabin", "in-carpet", face(grid(np.stack([sh(x, np.full(14, z)) for z in np.linspace(1.42, 1.93, 6)])), (0, 3, 1.7)))
    # Beside the bench, over the wheel arch.
    H.put("cabin", "in-low", face(skin([np.c_[np.full(6, x_), np.linspace(FLOOR + 0.05, 1.08, 6), np.full(6, z_)] for x_, z_ in ((0.60, 1.38), (0.70, 1.28), (0.79, 1.22), (0.80, 1.08), (0.80, 0.98))], 3), (0, 0.8, 1.0)))
    H.put("cabin", "in-hide", face(skin([even(A(w, float), 16) for w in ([(0.745, 1.110, 1.215), (0.710, 0.93, 1.17), (0.690, 0.75, 1.10), (0.690, 0.58, 1.04)], [(0.700, 1.115, 1.235), (0.672, 0.93, 1.165), (0.665, 0.75, 1.085), (0.668, 0.58, 1.01)], [(0.660, 1.10, 1.30), (0.620, 0.93, 1.21), (0.620, 0.75, 1.12), (0.625, 0.58, 1.06)], [(0.60, 1.10, 1.36), (0.580, 0.93, 1.30), (0.585, 0.75, 1.21), (0.60, 0.58, 1.15)])], 4), (0, 1, 0.6)))
    H.put("cabin", "in-dark", face(grid(np.stack([np.stack([np.linspace(0, 0.80, 9), np.full(9, 0.42), np.full(9, z)], 1) for z in np.linspace(0.80, 1.26, 5)])), (0, 3, 1.0)))
    for g_ in (-1, 1):
        strap(H, [(g_ * 0.585, 1.175, 1.42), (g_ * 0.590, 1.168, 1.345), (g_ * 0.595, 1.125, 1.268), (g_ * 0.607, 0.98, 1.200), (g_ * 0.617, 0.83, 1.140), (g_ * 0.625, 0.69, 1.085), (g_ * 0.632, 0.60, 1.05)], [(0, 1, -0.2), (0, 0.9, -0.6), (-g_ * 0.1, 0.35, -1), (-g_ * 0.2, 0.2, -1), (-g_ * 0.3, 0.2, -1), (-g_ * 0.4, 0.2, -1)], mirror=False)


def buckle(H, o, ax, toward, L=0.075):
    ax = nrm(A(ax, float))
    fc = nrm(A(toward, float) - ax * (A(toward, float) @ ax))
    sd = np.cross(ax, fc)
    box = sg.box(-0.0195, 0, 0.0195, L).buffer(0.0035)
    P = lambda k: lambda p, h: A(o) + p[:, :1] * sd + p[:, 1:2] * ax + (np.reshape(h, (-1, 1)) + k) * fc
    H.put("cabin", "in-low", (plate(box, P(0.009), 0.018, 0.004, 3)), mirror=False)
    H.put("cabin", "in-red", (plate(sg.box(-0.015, L - 0.022, 0.015, L - 0.002).buffer(0.002), P(0.0115), 0.004, 0.0015, 3)), mirror=False)


if __name__ == "__main__":
    H = Heap()
    L = {k: A(v, float) for k, v in json.loads((WORK / "lines.json").read_text()).items() if k not in ("band", "hood", "trace")}
    floor(H), pedals(H), pillars(H, L), headliner(H, L), mirror_inside(H, L), back(H, L)
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
