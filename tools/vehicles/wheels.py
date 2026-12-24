"""Road wheels from measured outlines: spokes raised from a face-on trace, turned
parts from their profile, a tyre from its size marking.

Local frame: metres outboard of the rim's outer lip (negative is inwards), then
the plane of the wheel. Profiles are rows of (radius, outboard).
"""

import numpy as np
import shapely, shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from .panels import area, evenc, mesh2d
from .shapes import join


def inside_by(poly):
    """Signed distance to an outline: positive inside, carrying on smoothly outside."""
    b = poly.boundary
    shapely.prepare(poly)
    return lambda q: (
        shapely.distance(shapely.points(q), b) * np.where(shapely.contains_xy(poly, q[:, 0], q[:, 1]), 1, -1)
    )


def lathe(prof, n=180):
    """A profile turned round the axle."""
    prof = np.asarray(prof, float)
    m = len(prof)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    R = prof[:, 0][:, None]
    A = np.repeat(prof[:, 1][:, None], n, 1)
    V = np.stack([A, R * np.cos(t), R * np.sin(t)], -1)
    d = np.gradient(prof, axis=0)
    nr, na = d[:, 1], -d[:, 0]
    L = np.hypot(nr, na) + 1e-12
    nr, na = nr / L, na / L
    N = np.stack([np.repeat(na[:, None], n, 1), nr[:, None] * np.cos(t), nr[:, None] * np.sin(t)], -1)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    a = (i * n + j).ravel()
    b = (i * n + (j + 1) % n).ravel()
    F = np.concatenate([np.stack([a, b, a + n], 1), np.stack([b, b + n, a + n], 1)])
    return V.reshape(-1, 3), N.reshape(-1, 3), F


def orient(m, out):
    """Turn a mesh outwards; out(V) gives the wanted direction."""
    V, N, F = m
    g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (N * out(V)).sum() < 0:
        N = -N
    if np.einsum("ij,ij->i", g, N[F[:, 0]]).sum() < 0:
        F = F[:, ::-1]
    return V, N, F


def sharp(prof, r=0.0012):
    """Keep a profile's corners crisp but not knife-edged."""
    p = [prof[0]]
    for a, b, c in zip(prof[:-2], prof[1:-1], prof[2:]):
        a, b, c = map(np.array, (a, b, c))
        u = (a - b) / np.linalg.norm(a - b)
        v = (c - b) / np.linalg.norm(c - b)
        k = min(r, 0.4 * np.linalg.norm(a - b), 0.4 * np.linalg.norm(c - b))
        p += [b + u * k, b + (u + v) * k * 0.25, b + v * k]
    return np.array(p + [prof[-1]], float)


def relief(poly, height, cell=0.0045, step=0.004, wall=0.045, draft=0.10):
    """A flat outline raised into a face by height(points), with walls going inwards."""
    ex = evenc(np.array(poly.exterior.coords)[:-1], step)
    H = [evenc(np.array(h.coords)[:-1], step) for h in poly.interiors]
    ex = ex if area(ex) > 0 else ex[::-1]
    H = [h if area(h) < 0 else h[::-1] for h in H]
    P, T = mesh2d(ex, H, cell)
    e = 5e-4
    a = height(P)
    g = np.stack([(height(P + d) - height(P - d)) / (2 * e) for d in ([e, 0], [0, e])], 1)
    N = np.c_[np.ones(len(P)), -g]
    N /= np.linalg.norm(N, axis=1)[:, None]
    V = np.c_[a, P]
    out = [(V, N, T)]
    s = 0
    for B in [ex] + H:
        n = len(B)
        t = np.roll(B, -1, 0) - np.roll(B, 1, 0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        o = np.stack([t[:, 1], -t[:, 0]], 1)
        a0 = a[s : s + n]
        s += n
        rows = []
        nn = []
        for d, w, k in (
            (0, 0, 0.6),
            (0.0012, 0.0009, 0.25),
            (wall * 0.5, 0.0009 + draft * wall * 0.5, draft),
            (wall, 0.0009 + draft * wall, draft),
        ):
            rows.append(np.c_[a0 - d, B + o * w])
            nn.append(np.c_[np.full(n, k), o])
        Vv, Nn = np.vstack(rows), np.vstack(nn)
        Nn /= np.linalg.norm(Nn, axis=1)[:, None]
        i, j = np.meshgrid(np.arange(3), np.arange(n), indexing="ij")
        p = (i * n + j).ravel()
        q = (i * n + (j + 1) % n).ravel()
        F = np.concatenate([np.stack([p, q, p + n], 1), np.stack([q, q + n, p + n], 1)])
        gg = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]])
        F = F if np.einsum("ij,ij->i", gg, Nn[F[:, 0]]).sum() > 0 else F[:, ::-1]
        out.append((Vv, Nn, F))
    return join(*out)


def tread(width, height, rim, seat, grooves=4):
    """A plain road tyre by its size: section width, outer diameter / 2, radius of the rim's seat, the rim's width. Its outer face at x = 0. For cars of the street; `tyre` below has lettering and a pattern."""
    hw, d = width / 2, height - rim
    half = [(rim + 0.004, seat / 2 - 0.003), (rim + 0.012, seat / 2 + 0.005), (rim + 0.022, seat / 2 + 0.005), (rim + 0.40 * d, hw - 0.006), (rim + 0.58 * d, hw), (rim + 0.65 * d, hw - 0.0015), (rim + 0.80 * d, hw - 0.006), (height - 0.014, hw - 0.009), (height - 0.007, hw - 0.014), (height - 0.002, hw - 0.023)]
    ribs = [q for c in np.linspace(hw * 0.52, -hw * 0.52, grooves) for q in ((height, c + 0.0045), (height - 0.006, c + 0.0036), (height - 0.006, c - 0.0036), (height, c - 0.0045))]
    v, n, f = lathe(sharp(half + ribs + [(r, -x) for r, x in half[::-1]], 0.0012), 84)
    return orient((v - [seat / 2 + 0.002, 0, 0], n, f), lambda q: np.c_[q[:, 0] * 0, q[:, 1:]])


def pressed(rim, holes=8, size=(0.0085, 0.019), at=0.71, nuts=4, dish=((0, -0.030), (0.16, -0.030), (0.18, -0.038), (0.30, -0.040), (0.38, -0.036), (0.51, -0.020), (0.61, -0.017), (0.79, -0.022), (0.86, -0.034), (0.92, -0.040))):
    """A pressed steel wheel seen from outside, face at x = 0 and the middle at 0: [(name, mesh), ...] with steel, metal and within. rim: radius of its seat. holes of half axes `size` at that share of the radius,
    dish: (share of the radius, how far in)."""
    r_ = lambda q: np.hypot(*np.asarray(q).T)
    turned = lambda g, k, n, a=0: affinity.rotate(g, k * 360 / n + a, origin=(0, 0))
    slots = shapely.union_all([turned(affinity.scale(sg.Point(at * rim, 0).buffer(1, 16), *size), k, holes, 11) for k in range(holes)])
    out = [("steel", relief(sg.Point(0, 0).buffer(0.92 * rim, 72).difference(slots), lambda q: np.interp(r_(q) / rim, *np.transpose(dish)), cell=0.007, step=0.006, wall=0.010, draft=0.05))]
    out.append(("steel", orient(lathe(sharp([(rim + 0.010, -0.006), (rim + 0.009, 0.002), (rim + 0.003, 0.003), (rim - 0.002, -0.003), (0.955 * rim, -0.016), (0.92 * rim, -0.040), (0.91 * rim, -0.060)], 0.0015), 72), lambda q: np.c_[q[:, 0] * 0 + 0.6, -q[:, 1:]])))
    out.append(("metal", orient(lathe([(0.001, -0.022), (0.016, -0.022), (0.021, -0.026), (0.022, -0.034)], 28), lambda q: np.c_[q[:, 0] * 0 + 1, q[:, 1:] * 0])))
    for k in range(nuts): out.append(("metal", relief(turned(sg.Point(0.26 * rim, 0).buffer(0.0085, 3), k, nuts, 20), lambda q: q[:, 0] * 0 - 0.028, cell=0.01, step=0.006, wall=0.012)))
    out.append(("within", orient(lathe([(0.001, -0.085), (0.94 * rim, -0.085)], 32), lambda q: np.c_[q[:, 0] * 0 + 1, q[:, 1:] * 0])))
    return out


def barrel(R=0.2885, width=0.254):
    """The rim behind the spokes: lip, outer bead seat, drop centre, inner lip."""
    k = R / 0.2885
    p = [
        (R + 0.0005, -0.006),
        (R - 0.001, -0.001),
        (R - 0.006, -0.0005),
        (R - 0.0085, -0.004),
        (0.2665 * k, -0.018),
        (0.2645 * k, -0.040),
        (0.249 * k, -0.058),
        (0.247 * k, -0.105),
        (0.2575 * k, -0.125),
        (0.2610 * k, -width + 0.03),
        (0.2665 * k, -width + 0.012),
        (0.2790 * k, -width + 0.004),
        (0.283 * k, -width),
    ]
    return lathe(sharp(p, 0.004), 144)


def tyre(section, aspect, rim_in, rim_w, a0, OD=None, pitches=60):
    """From the size marking: section width in mm, aspect in %, rim in inches; rim_w in
    metres, a0 the outboard place of its middle plane, OD a measured diameter. The
    grid itself leans with the tread cuts, so their edges stay clean."""
    W = section / 1000
    h = W * aspect / 100
    rb = rim_in * 0.0254 / 2
    R = OD / 2 if OD else rb + h
    hw = W / 2
    tw = W * 0.455
    s = np.array(
        [
            (rb + 0.004, rim_w / 2 - 0.004),
            (rb + 0.012, rim_w / 2 + 0.0045),
            (rb + 0.018, rim_w / 2 + 0.0065),
            (rb + 0.024, rim_w / 2 + 0.0050),
            (rb + 0.030, rim_w / 2 + 0.0045),
            (rb + h * 0.48, hw),
            (rb + h * 0.62, hw - 0.0008),
            (rb + h * 0.76, hw - 0.0045),
            (rb + h * 0.86, hw - 0.0095),
            (R - 0.0085, tw + 0.0065),
            (R - 0.0035, tw - 0.002),
        ]
    )
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]
    ts = np.r_[np.linspace(0, t[4], 9)[:-1], np.linspace(t[4], t[8], 6)[:-1], np.linspace(t[8], t[-1], 7)]
    S = np.stack([PchipInterpolator(t, s[:, k])(ts) for k in (0, 1)], 1)
    G = [(-0.62, 0.0055), (-0.22, 0.0075), (0.22, 0.0075), (0.62, 0.0055)]
    g = 0.0008
    X = []
    for c, w in G:
        X += [c * tw - w - g, c * tw - w, c * tw + w, c * tw + w + g]
    rib = [(-1, -0.62), (-0.62, -0.22), (-0.22, 0.22), (0.22, 0.62), (0.62, 1)]
    for l, r in rib:
        lo = l * tw + (0.0063 if l > -1 else 0.004) + 0.0025
        hi = r * tw - (0.0063 if r < 1 else 0.004) - 0.0025
        X += list(np.linspace(lo, hi, 4))
    b = np.array(sorted(X))
    gd = np.zeros(len(b))
    for c, w in G:
        gd = np.maximum(gd, np.where(np.abs(b - c * tw) <= w + 1e-6, 0.0068, 0))
    tr = np.stack([R - 0.0035 * (np.abs(b) / tw) ** 3 - gd, b], 1)[::-1]
    prof = np.vstack([S, tr, S[::-1] * [1, -1]])
    m = len(prof)
    x = np.clip(prof[:, 1] / tw, -1, 1)
    r = prof[:, 0]
    pit = 2 * np.pi / pitches
    e, w = 0.0007 / R, 0.0050 / R
    base = np.r_[0, e, w - e, w, w + (pit - w) * np.array([0.33, 0.67])]
    th = (np.arange(pitches)[:, None] * pit + base).ravel()
    n = len(th)
    ss = np.clip((0.2 - x) / 0.4, 0, 1)
    lean = np.sign(x) * np.abs(x) ** 1.6 * 0.10 + 0.5 * pit * ss * ss * (3 - 2 * ss)
    TH = th[None] + lean[:, None]
    low = np.tile(np.array([0, 1, 1, 0, 0, 0.0]), pitches)
    depth = np.where(
        (np.abs(x) > 0.66) & (r > R - 0.013),
        0.0050,
        np.where(
            (np.abs(x) > 0.40)
            & (np.abs(x) < 0.58)
            & np.isin(np.arange(m), np.arange(len(S), len(S) + len(tr))),
            0.0040,
            0,
        ),
    )
    rad = np.clip(r[:, None] - depth[:, None] * low[None], 0, None)
    rad = np.minimum(rad, r[:, None])
    V = np.stack([np.repeat(prof[:, 1][:, None], n, 1), rad * np.cos(TH), rad * np.sin(TH)], -1).reshape(
        -1, 3
    )
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    a = (i * n + j).ravel()
    c = (i * n + (j + 1) % n).ravel()
    F = np.concatenate([np.stack([a, c, a + n], 1), np.stack([c, c + n, a + n], 1)])
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    [np.add.at(N, F[:, k], fn) for k in range(3)]
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    return V + [a0, 0, 0], N, F


def disc(r=0.1775, a=-0.105, t=0.032):
    """A vented brake disc with its bell."""
    p = [
        (0.075, a + 0.030),
        (0.078, a + 0.030),
        (0.094, a + 0.028),
        (0.098, a + 0.002),
        (0.102, a),
        (r, a),
        (r, a - 0.012),
        (r - 0.004, a - 0.013),
        (r - 0.004, a - 0.019),
        (r, a - 0.020),
        (r, a - t),
        (0.10, a - t),
    ]
    return lathe(sharp(p, 0.001), 120)


def caliper(r0=0.108, r1=0.186, ang=0.50, a=-0.066, t=0.085, mid=0.0):
    """A rounded one-piece caliper over the disc's edge."""
    P = (
        sg.Polygon(
            [
                (r * np.cos(x), r * np.sin(x))
                for r, x in [(r1, x) for x in np.linspace(-ang, ang, 16)]
                + [(r0, x) for x in np.linspace(ang * 0.92, -ang * 0.92, 12)]
            ]
        )
        .buffer(-0.008)
        .buffer(0.008)
    )
    P = affinity.rotate(P, np.degrees(mid), origin=(0, 0))
    sd = inside_by(P)
    return relief(
        P,
        lambda q: (
            a
            + 0.010 * (1 - np.exp(-np.maximum(sd(q), -0.002) / 0.008))
            - 0.004 * (np.hypot(*q.T) > r1 - 0.014)
        ),
        wall=t,
        cell=0.006,
        draft=0.02,
    )
