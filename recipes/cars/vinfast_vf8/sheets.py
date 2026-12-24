"""The large surfaces: the flank from sill to roof, bonnet, roof, windscreen, rear window, and the two ends as nets of measured lines."""
from kit import *
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from vehicles import skim

STIFF = 0.6
lerp = lambda a, b, t: a + (b - a) * t
say = lambda name, d: print(name, "misses its lines by", (np.median(d) * 1000).round(1), "mm, at worst", (d.max() * 1000).round(1))
seg = lambda n, a, b, axis=2: (lambda p: p[(p[:, axis] >= a) & (p[:, axis] <= b)])(L[n])


# The upper edge of the light band was read only from behind, along the line of sight. The hatch's corner on it is a mark that the drawing from above
# holds in length as well, and it lies 55 mm further back: the line is drawn out to it.
BAND = L["bandu"] + np.stack([0 * L["bandu"][:, 0], 0 * L["bandu"][:, 0], np.interp(L["bandu"][:, 0], [0, 0.2, 0.4, 0.55, 0.67, 0.76, 0.83, 0.875], [0, 0.006, 0.022, 0.040, 0.055, 0.052, 0.035, 0.0])], 1)


_b = by(BAND, 0)
_k = np.linalg.lstsq(np.stack([_b[:, 0] ** 2, _b[:, 0] ** 4], 1)[_b[:, 0] < 0.62], (_b[:, 2] - 2.393)[_b[:, 0] < 0.62], rcond=None)[0]
_w = np.clip((0.62 - BAND[:, 0]) / 0.15, 0, 1)
BAND = np.c_[BAND[:, 0], BAND[:, 1] * (1 - _w) + 1.137 * _w, BAND[:, 2] * (1 - _w) + (2.393 + _k[0] * BAND[:, 0] ** 2 + _k[1] * BAND[:, 0] ** 4) * _w]


def gate():
    """The hatch's seam from the roof down to the lamp, one even line: the flank, the window's frame and the deck are all cut along it."""
    a, b = by(L["hatchu"], 1)[::-1], L["hatch"][:24]
    p = np.vstack([a[a[:, 1] > 1.262], b[(b[:, 1] < 1.205)], X["gt_r"][None] + [0, -0.03, 0.004]]) if b[-1, 1] > 1.12 else np.vstack([a[a[:, 1] > 1.262], b[(b[:, 1] < 1.205) & (b[:, 1] > 1.11)]])
    q = resample(p, 240)
    q = np.stack([gaussian_filter1d(np.r_[2 * q[0, k] - q[60:0:-1, k], q[:, k], 2 * q[-1, k] - q[-2:-62:-1, k]], 9)[60:-60] for k in range(3)], 1)
    return resample(q, 120)


def flank():
    """Sill, doors, wings, side windows, pillars and the edge of the roof are one smooth skin on this car: glass and chrome lie flush."""
    G = by(gate(), 2)
    over = G + np.clip((G[:, 2:] - 1.56) / 0.12, 0, 1) * [-0.035, 0.006, 0.010]  # it goes on a little past the seam, to be cut there
    T = np.vstack([by(L["hoods"], 2)[:-3], by(seg("wsside", -1.0, -0.34), 2), by(seg("ditch", -0.25, 1.50), 2), by(over, 2)])
    T = np.vstack([[T[0] + [-0.004, -0.02, -0.10]], T])
    zs = np.linspace(-2.02, 2.27, 60)
    mid = PchipInterpolator([-2.02, -1.9, -1.75, -1.5, -0.9, 0.2, 1.4, 1.7, 1.85, 2.0, 2.15, 2.27], [0.855, 0.905, 0.930, 0.940, 0.932, 0.920, 0.930, 0.925, 0.905, 0.872, 0.80, 0.70])
    cl = PchipInterpolator([-2.02, -1.0, -0.9, -0.2, 0.4, 0.65, 1.0, 2.27], [0.0, 0.0, 0.004, -0.021, -0.050, -0.045, -0.008, 0.0])
    rows = []
    for z in zs:
        m, t = float(mid(z)), at(T, 2, z)
        p = [(m - 0.05, 0.20), (m - 0.012, 0.36), (m + float(cl(z)), 0.44), (m - 0.004, 0.62), (m, 0.76), (m + 0.001, 0.86)]
        if -0.86 < z < 1.56:
            b, c = at(L["belt"], 2, z), at(L["top"], 2, z)
            p += [(lerp(m, b[0], 0.10), 0.98), (lerp(m, b[0], 0.35), lerp(0.98, b[1], 0.55)), (b[0], max(b[1], 1.09)), (lerp(b[0], c[0], 0.5) + 0.012, lerp(b[1], c[1], 0.5))] + ([(c[0], c[1])] if c[1] > b[1] + 0.12 else [])
        else:
            y = min(0.96, t[1] - 0.10)
            p += [(m - 0.006, y), (lerp(m - 0.006, t[0], 0.45), lerp(y, t[1], 0.62))]
        p = A(p + [(t[0], t[1])])
        p = p[np.r_[True, np.diff(p[:, 1]) > 0.004]]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        q = PchipInterpolator(s / s[-1], p)(np.r_[0, 0.09, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.64, 0.72, 0.80, 0.90, 1.0])
        rows.append(np.c_[q, np.full(len(q), z)])
    S = lofted(np.swapaxes(A(rows), 0, 1), np.linspace(0, 1, 30), [0, 0.06, 0.12, 0.18, 0.25, 0.34, 0.43, 0.51, 0.58, 0.65, 0.73, 0.82, 0.91, 1.0], 320, 120)
    outside(S, A([0, 0.8, 0]))
    P, W = [], []

    def add(q, w=1.0):
        q = A(q, float).reshape(-1, 3)
        P.append(q), W.append(np.full(len(q), w))

    for n in ("door1", "door2", "door3", "seamf", "seamr"):
        add(resample(L[n][4:], 40), 1.0)
    add(resample(seg("belt", -0.70, 1.55), 60))
    add(resample(seg("top", -0.80, 1.50), 70))
    add(resample(seg("clad", -0.90, 1.05), 50), 1.5)
    add(resample(L["archf"][(L["archf"][:, 1] > 0.45)], 50)), add(resample(L["archr"][(L["archr"][:, 1] > 0.45)], 50))
    add(resample(T[1:-2], 120), 0.6), add(resample(G[3:], 50), 1.5)
    add(resample(by(BAND, 2)[:60], 25), 0.6)
    for k in ("hf_r", "hF_r", "hr_r", "hR_r"):
        add(X[k] - [0.022, 0, 0], 0.5)  # the handles stand out by about that much
    add([(x, y, z) for z in np.linspace(-0.85, 0.95, 12) for x, y in ((0.905, 0.365), (0.862, 0.215))], 0.5)
    w = np.concatenate(W)
    d = S.fit(np.vstack(P), w, stiff=STIFF, rounds=8)
    say("flank", d[w >= 1])
    return S


def bonnet():
    n = 16
    f = resample(np.vstack([[(0, 0.888, -2.292)], by(L["nose"], 0)[4:]]), n)
    b = resample(np.vstack([by(L["wslow"], 0)[by(L["wslow"], 0)[:, 0] > 0.01], X["hc_r"][None]]), n)
    s = np.vstack([by(L["hoods"], 2)])
    c = A([(-2.292, 0.888), (-2.238, 0.947), (-2.168, 0.987), (-2.078, 1.026), (-1.951, 1.066), (-1.79, 1.094), (-1.66, 1.110), (-1.53, 1.123), (-1.39, 1.136), (-1.250, 1.149)])  # the drawing's outline
    mid = lambda t: A([0, np.interp(lerp(c[0, 0], c[-1, 0], t), c[:, 0], c[:, 1]), lerp(c[0, 0], c[-1, 0], t)])
    rows, g = [], np.linspace(0, 1, n)[:, None]
    for t in np.linspace(0, 1, 11):
        m, e = mid(t**1.15), at(s, 2, lerp(f[-1, 2], b[-1, 2], t))
        q = lerp(f, b, t**1.15)
        q = q + (m - q[0]) * (1 - g**2) + (e - q[-1]) * g**4
        rows.append(q)
    S = outside(lofted(rows, [0, 0.2, 0.42, 0.62, 0.78, 0.9, 1], [0, 0.05, 0.12, 0.22, 0.36, 0.52, 0.7, 0.86, 1], 200, 110), A([0, 0.5, -1.6]))
    p = np.vstack([resample(f, 40), resample(b, 40), resample(s, 60), np.c_[np.zeros(len(c)), c[:, 1], c[:, 0]]])
    say("bonnet", S.fit(p, 1.0, stiff=0.03, centre=("u0",), rounds=6))
    return S


def screen():
    lo = resample(np.vstack([by(L["wslow"], 0)[by(L["wslow"], 0)[:, 0] > 0.01] + [0, -0.012, 0.0], X["hc_r"][None] + [0.008, -0.010, 0.02]]), 16)
    hi = resample(np.vstack([[(0, 1.543, -0.40)], by(L["wstop"], 0)[45:]]), 16)
    c = A([(1.143, -1.235), (1.223, -1.045), (1.302, -0.890), (1.382, -0.748), (1.461, -0.598), (1.543, -0.40)])
    rows = [lerp(lo, hi, t) + A([0, 0.030, -0.030]) * 4 * t * (1 - t) for t in np.linspace(0, 1, 6)]
    S = outside(lofted(rows, [0, 0.35, 0.7, 1], [0, 0.35, 0.7, 1], 130, 70), A([0, 0.8, 0]))
    side = by(L["wsside"], 2)
    p = np.vstack([resample(side, 40), resample(lo, 20), resample(hi, 20), resample(np.c_[np.zeros(len(c)), c], 25)])
    say("windscreen", S.fit(p, 1.0, stiff=0.03, centre=("u0",), rounds=6))
    return S


def roof():
    top = A([(-0.40, 1.543), (-0.2, 1.601), (0.07, 1.639), (0.34, 1.654), (0.6, 1.656), (0.87, 1.649), (1.14, 1.632), (1.4, 1.608), (1.67, 1.579), (1.8, 1.562), (1.945, 1.543)])
    e = np.vstack([X["wt_r"][None], by(seg("ditch", -0.2, 1.5), 2), [(0.527, 1.560, 1.60), (0.518, 1.549, 1.76), (0.505, 1.532, 1.900)]])
    rows, g = [], np.linspace(0, 1, 12)
    for t in np.linspace(0, 1, 13):
        z = lerp(-0.40, 1.945, t)
        c, q = np.interp(z, top[:, 0], top[:, 1]), at(e, 2, lerp(e[0, 2], e[-1, 2], t))
        rows.append(np.stack([g * q[0], c + (q[1] - c) * g ** lerp(3.0, 2.0, max(0.0, (t - 0.7) / 0.3)), z + (q[2] - z) * g**2], 1))
    S = outside(lofted(rows, [0, 0.35, 0.6, 0.8, 0.92, 1], [0, 0.12, 0.3, 0.5, 0.7, 0.85, 1], 130, 130), A([0, 0.8, 0.5]))
    say("roof", S.fit(np.vstack([resample(e, 80), *[A(rows[-1])] * 4, np.c_[np.zeros(len(top)), top[:, 1], top[:, 0]], resample(by(L["wstop"], 0)[45:], 20)]), 1.0, stiff=0.03, centre=("u0",), rounds=6))
    return S


def window():
    """The rear window and the black frame round it, up to the wing's underside."""
    lo = resample(np.vstack([[(0, 1.200, 2.300)], by(L["rwb"], 0)[by(L["rwb"], 0)[:, 0] > 0.05]]), 16)
    c = A([(1.200, 2.300), (1.254, 2.212), (1.294, 2.146), (1.334, 2.076), (1.375, 2.003), (1.415, 1.930), (1.48, 1.815)])
    e = by(gate(), 1)
    rows, g = [], np.linspace(0, 1, 16)[:, None]
    for t in np.linspace(0, 1, 8):
        y = lerp(1.2, 1.48, t)
        m, q = A([0, y, np.interp(y, c[:, 0], c[:, 1])]), at(e[e[:, 1] < 1.52], 1, lerp(1.219, 1.50, t))
        r = lerp(m, q, g)
        r[:, 2] = m[2] + (q[2] - m[2]) * g[:, 0] ** 2.2
        r = np.vstack([r, r[-1:] + (r[-1:] - r[-2:-1]) * 0.5])
        rows.append(r)
    S = outside(lofted(rows, [0, 0.3, 0.55, 0.75, 0.9, 1], [0, 0.35, 0.7, 1], 150, 60), A([0, 0.9, 1.0]))
    say("rear window", S.fit(np.vstack([resample(lo, 40), np.c_[np.zeros(len(c)), c], resample(e[(e[:, 1] < 1.50) & (e[:, 1] > 1.215)], 40)]), 1.0, stiff=0.03, centre=("u0",), rounds=6))
    return S


def deck():
    """The hatch between the lamps and the window. Its side edge is the hatch's own seam."""
    G = by(gate(), 1)
    n, g = 18, np.linspace(0, 1, 18)[:, None]
    lo, hi = at(G, 1, 1.128), at(G, 1, 1.221)
    a = np.vstack([[(0, 1.137, 2.393)], by(BAND, 0)[(by(BAND, 0)[:, 0] > 0.05) & (by(BAND, 0)[:, 0] < 0.60)], lo[None]])
    b = np.vstack([[(0, 1.200, 2.300)], by(L["rwb"], 0)[(by(L["rwb"], 0)[:, 0] > 0.05) & (by(L["rwb"], 0)[:, 0] < 0.60)], hi[None]])
    a, b = resample(a, n), resample(b, n)
    rows = []
    for t in np.linspace(0, 1, 6):
        q = lerp(a, b, t) + A([0, 0.004, 0.006]) * 4 * t * (1 - t)
        q = q + (at(G, 1, lerp(1.128, 1.221, t)) - q[-1]) * g**4
        rows.append(np.vstack([q, q[-1:] + (q[-1:] - q[-2:-1]) * 0.6]))
    return outside(lofted(rows, [0, 0.35, 0.65, 0.85, 1], [0, 0.35, 0.7, 1], 130, 50), A([0, 0.8, 1.5]))


class Net:
    """A skin over measured lines that run round a corner of the car, folded where they are creases. Each section is an upright cut: across
    the middle up to `flat`, then fanned round a pivot. It offers what panels.py asks of a sheet."""

    sign = 1

    def __init__(s, rails, folds, z0, flat, end, nu=300, nv=300, soft=0.006, sag={}):
        """rails: from bottom to top, each running outwards from the car's middle. folds: those that keep a rounded edge."""
        back = 1 if z0 > 0 else -1
        arc = 0.55
        u = np.linspace(0, flat + arc * end, nu)

        def cut(p):  # where a place lies along u
            x, d = p[:, 0], (p[:, 2] - z0) * back
            return np.where(x < flat, x, flat + arc * np.arctan2(np.maximum(x - flat, 0), d))

        table = []
        for p in rails:
            q = resample(p, 500)
            k = cut(q)
            q, k = q[np.argsort(k)], np.sort(k)
            keep = np.r_[True, np.diff(k) > 1e-6]
            r = np.stack([np.interp(u, k[keep], q[keep, i]) for i in range(3)], 1)
            r = gaussian_filter1d(r, 8, axis=0, mode="nearest")
            r[0, 0] = 0
            table.append(r)
        T = A(table)  # [rail, u, 3]
        w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=2).mean(1))]
        v = np.linspace(0, w[-1], nv)
        P = np.empty((nu, nv, 3))
        cuts = sorted({0, len(rails) - 1, *folds})
        for a, b in zip(cuts[:-1], cuts[1:]):
            k = (v >= w[a] - 1e-9) & (v <= w[b] + 1e-9)
            f = CubicSpline(w[a : b + 1], T[a : b + 1], axis=0, bc_type="natural") if b - a > 1 else (lambda x, a=a, b=b: T[a] + (T[b] - T[a]) * ((x - w[a]) / (w[b] - w[a]))[:, None, None])
            P[:, k] = np.swapaxes(f(v[k]), 0, 1)
            if a in sag:  # how far a flat between two creases bulges
                t = (v[k] - w[a]) / (w[b] - w[a])
                P[:, k, 2] += back * sag[a] * 4 * (t * (1 - t))[None]
        P = gaussian_filter1d(P, soft / (v[1] - v[0]), axis=1, mode="nearest")
        P[0, :, 0] = 0
        s.gu, s.gv, s.shape, s.rail = u, v, (nu, nv), w
        s.tu, s.tv = u, v
        s.f = [RectBivariateSpline(u, v, P[..., i]) for i in range(3)]
        U, V = np.meshgrid(u, v, indexing="ij")
        s.U, s.V = U.ravel(), V.ravel()
        s.P = s.eval(s.U, s.V)
        s.N = s.frame(s.U, s.V)[2]
        s.tree = cKDTree(s.P)

    def eval(s, u, v):
        return np.stack([f.ev(u, v) for f in s.f], -1)

    def frame(s, u, v):
        a, b = np.stack([f.ev(u, v, dx=1) for f in s.f], -1), np.stack([f.ev(u, v, dy=1) for f in s.f], -1)
        n = np.cross(a, b)
        return a, b, s.sign * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)

    def grid(s):
        s.N = s.frame(s.U, s.V)[2]
        return s.P, s.N

    foot = Sheet.foot


def onto(line, F, a, b, n=30):
    """The part of a level line on the flank between two z, at its heights."""
    z = np.linspace(a, b, n)
    y = np.interp(z, *by(line, 2)[:, [2, 1]].T) if np.ndim(line) == 2 else np.full(n, line)
    P = F.P.reshape(*F.shape, 3)
    out = []
    for yy, zz in zip(y, z):
        i = np.argmin(np.abs(P[:, F.shape[1] // 2, 2] - zz))
        r = P[i]
        out.append((np.interp(yy, r[:, 1], r[:, 0]), yy, zz))
    return A(out)


def even_arc(p, z0, y0=None):
    """A line across the car as a smooth, symmetric arc: its places from the middle out, without the ripple of the clicks."""
    x = p[:, 0]
    B = np.stack([x**2, x**4, x**6], 1)
    k = np.linalg.lstsq(B, p[:, 2] - z0, rcond=None)[0]
    y0 = np.median(p[:, 1]) if y0 is None else y0
    q = np.linspace(0, x.max(), 40)
    w = np.clip(q / 0.5, 0, 1)
    return np.c_[q, y0 * (1 - w) + np.interp(q, x, p[:, 1]) * w, z0 + np.stack([q**2, q**4, q**6], 1) @ k]


def tail(F):
    far = 1.72
    ext = lambda p, y: np.vstack([p, onto(float(y), F, 1.95, far)[0:]])
    m = lambda n, lo=0.0: by(L[n], 0)[by(L[n], 0)[:, 0] > lo]
    c = lambda y, z: A([(0, y, z)])
    arc = even_arc(m("rsu", 0.2)[:-6], 2.437, 0.504)
    rails = [
        ext(np.vstack([c(0.290, 2.345), [(0.45, 0.285, 2.305), (0.70, 0.27, 2.22), (0.83, 0.25, 2.06)]]), 0.24),
        ext(np.c_[arc[:, 0], np.interp(arc[:, 0], [0, 0.30, 0.44, 0.53, 0.68, 0.80, 0.873], [0.478, 0.474, 0.462, 0.438, 0.430, 0.422, 0.418]), arc[:, 2] - 0.002], 0.415),
        ext(arc, 0.45),
        ext(np.vstack([c(0.60, 2.398), [(0.30, 0.60, 2.405), (0.55, 0.595, 2.365), (0.735, 0.56, 2.300), (0.85, 0.55, 2.15)]]), 0.53),
        ext(np.vstack([c(0.765, 2.430), [(0.3, 0.774, 2.422), (0.53, 0.773, 2.392), (0.70, 0.770, 2.340), (0.80, 0.757, 2.284), (0.868, 0.742, 2.200), (0.90, 0.735, 2.09)]]), 0.73),
        ext(np.vstack([c(0.862, 2.389), [(0.3, 0.866, 2.381), (0.53, 0.866, 2.347), (0.70, 0.863, 2.292), (0.80, 0.858, 2.230), (0.865, 0.852, 2.148)]]), 0.84),
        ext(np.vstack([c(0.958, 2.411), [(0.3, 0.962, 2.402), (0.53, 0.966, 2.366), (0.70, 0.966, 2.300), (0.80, 0.966, 2.230), (0.868, 0.964, 2.125)]]), 0.95),
        ext(np.vstack([c(1.045, 2.403), [(0.3, 1.048, 2.395), (0.53, 1.045, 2.352), (0.70, 1.040, 2.290), (0.80, 1.035, 2.215), (0.868, 1.022, 2.055)]]), 1.02),
        np.vstack([c(1.137, 2.393), by(BAND, 0)[by(BAND, 0)[:, 0] > 0.05][:-5], onto(1.075, F, 1.90, far)]),
    ]
    N = Net(rails, [4, 5, 6, 8], 1.75, 0.45, 1.62, sag={4: -0.004, 5: 0.004})
    return outside(N, A([0, 0.7, 1.7]))


def nose(F):
    far = -1.70
    ext = lambda p, y: np.vstack([p, onto(float(y), F, -1.93, far)])
    m = lambda n, lo=0.0: by(L[n], 0)[by(L[n], 0)[:, 0] > lo]
    c = lambda y, z: A([(0, y, z)])
    rails = [
        ext(np.vstack([c(0.262, -2.318), [(0.40, 0.258, -2.307), (0.53, 0.250, -2.290), (0.66, 0.245, -2.232), (0.80, 0.238, -2.132), (0.872, 0.235, -2.035)]]), 0.225),
        ext(np.vstack([c(0.276, -2.323), m("lipl", 0.15)[:-6]]), 0.345),
        ext(np.vstack([c(0.295, -2.312), m("lipu", 0.15)[:-6]]), 0.360),
        ext(np.vstack([c(0.395, -2.312), [(0.30, 0.395, -2.308), (0.55, 0.392, -2.243), (0.72, 0.395, -2.150), (0.82, 0.397, -2.062), (0.878, 0.395, -1.99)]]), 0.395),
        ext(np.vstack([c(0.522, -2.324), m("ridge", 0.20)]), 0.62),
        ext(np.vstack([c(0.610, -2.322), [(0.30, 0.614, -2.305)], m("shelf", 0.40)]), 0.80),
        ext(np.vstack([c(0.745, -2.322), [(0.20, 0.765, -2.296), (0.42, 0.785, -2.238), (0.60, 0.800, -2.165), (0.74, 0.825, -2.080), (0.82, 0.860, -2.00)]]), 0.87),
        np.vstack([c(0.888, -2.292), m("nose", 0.05)[:-4], onto(by(L["hoods"], 2), F, -1.88, far)]),
    ]
    N = Net(rails, [1, 2, 4, 5, 7], -1.75, 0.45, 1.62, soft=0.007)
    return outside(N, A([0, 0.6, -1.7]))


def build():
    F = flank()
    return dict(flank=F, bonnet=bonnet(), screen=screen(), roof=roof(), window=window(), deck=deck(), tail=tail(F), nose=nose(F))


if __name__ == "__main__":
    import pickle

    import sheets

    D = sheets.build()
    for S in D.values():
        for k in ("g", "F", "soft"):
            S.__dict__.pop(k, None)
    pickle.dump(D, open(WORK / "sheets.pkl", "wb"))
