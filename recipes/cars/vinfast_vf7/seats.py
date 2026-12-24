"""Seats, sewn from flat patterns: brown below, a black yoke over the shoulders and black headrests, triangles pressed into the punched middle, as in two photographs
of the Indian car, which has the same seats. Front seat: its own frame, x across, y up from the ground, -z forward."""
from kit import *
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from vehicles.shapes import arc, both, ease, even, face, grid, join, lerp, nrm, oval, skin
from vehicles.upholstery import Cover, curve


def table(rows):
    R = A(rows, float)
    f = PchipInterpolator(R[:, 0], R[:, 1:], axis=0)
    return lambda q: f(np.clip(q, R[0, 0], R[-1, 0])).T


def section(s, flat, rise, r, dish=0.0, wall=1.0):
    """Across a cushion: flat, up a bolster `rise` high that starts at `flat`, over its round shoulder and down
    its side. Returns how far out and how far up, for a pattern place s; all may differ from point to point."""
    a = np.abs(s)
    top = flat + 0.055
    k = ease(np.clip((a - flat + 0.045) / 0.10, 0, 1))
    y = rise * k - dish * np.clip(1 - (a / np.maximum(flat, 0.05)) ** 2, 0, 1)
    th = np.clip((a - top) / r, 0, np.pi / 2)
    x = np.minimum(a, top) + r * np.sin(th)
    y = y - r * (1 - np.cos(th)) - np.maximum(a - top - r * np.pi / 2, 0) * wall
    return x * np.sign(s), y


class Seat:
    """Collects sewn pieces by finish. `main` and `centre` are the finishes of the panels."""

    def __init__(s, main="in-hide", centre="in-perf", shell="in-low", yoke="in-yoke"):
        s.out, s.main, s.centre, s.shell, s.yoke = {}, main, centre, shell, yoke

    def put(s, finish, *M):
        for m in M:
            if m is not None:
                s.out.setdefault(finish, []).append(m if len(m) == 4 else (*m, np.zeros((len(m[0]), 2))))

    def dress(s, outline, place, seams, toward, middle, centre=None, puff=0.0055, width=0.020, h=0.0090):
        c = Cover(outline, place, seams, puff, width, 0.0028, h).face(A([middle], float), toward)
        for q in c.panels():
            p = q.representative_point()
            f = centre(p.x, p.y) if centre else s.main
            s.put(f if isinstance(f, str) else s.centre if f else s.main, c.mesh(q))
        s.put("in-thread", c.thread())
        return c

    def lattice(s, c, field, step=0.062, r=0.00075):
        """Lines in three directions that make triangles, pressed into a panel: fine cords that lie half in the hide."""
        x0, y0, x1, y1 = field.bounds
        field = field.buffer(-0.010)
        for a in (0, 60, 120):
            d, n = A([np.cos(np.radians(a)), np.sin(np.radians(a))]), A([-np.sin(np.radians(a)), np.cos(np.radians(a))])
            m = A([(x0 + x1) / 2, (y0 + y1) / 2])
            for k in range(-14, 15):
                l = sg.LineString([m + n * k * step * 0.866 - d, m + n * k * step * 0.866 + d]).intersection(field)
                for g in getattr(l, "geoms", [l]):
                    if g.length < 0.02:
                        continue
                    p = even(A(g.coords), max(6, int(g.length / 0.012)), False)
                    s.put(s.main, tube(c.at(p) + c.n(p) * 0.0001, oval(r * 1.5, r, 6), up=c.n(p[:1])[0], caps=False))


def profile(P):
    P = A(P, float)
    t = arc(P)
    f = PchipInterpolator(t, P)
    d = f.derivative()

    def at(q):
        g = nrm(d(q))
        return f(q), np.c_[-g[:, 1], g[:, 0]]

    return at, t


def slab(P, half, flat, rise, r, dish, sign, drop=None, wall=((0, 1), (9, 1))):
    """A cover over a profile (forward, up): place(p) with p = (across, along)."""
    at, t = profile(P)
    H, Fl, Ri, Ra, Di, Wa = (table(q) for q in (half, flat, rise, r, dish, wall))

    def place(p):
        q = np.clip(p[:, 1], 0, t[-1])
        c, n = at(q)
        w = H(q)[0]
        x, y = section(p[:, 0], np.minimum(Fl(q)[0], w - 0.055 - Ra(q)[0]), Ri(q)[0], Ra(q)[0], Di(q)[0], Wa(q)[0])
        low = 0 if drop is None else drop(x, q)
        return np.c_[x, c[:, 1] - low + sign * n[:, 1] * y, -(c[:, 0] + sign * n[:, 0] * y)]

    return place, t


def front(main="in-hide", centre="in-perf"):
    S = Seat(main, centre)
    # Cushion: back edge under the backrest, up to a full front edge, then down to the skirt.
    P = [(0.07, 0.560), (0.16, 0.566), (0.28, 0.572), (0.40, 0.590), (0.49, 0.608), (0.545, 0.612), (0.580, 0.598), (0.598, 0.565), (0.596, 0.52), (0.585, 0.47)]
    place, t = slab(P, [(0, 0.255), (0.25, 0.265), (0.45, 0.262), (0.9, 0.245)], [(0, 0.150), (0.4, 0.170), (0.55, 0.190), (0.9, 0.185)],
                    [(0, 0.048), (0.25, 0.046), (0.42, 0.022), (0.52, 0.004), (0.9, 0.0)], [(0, 0.030), (0.9, 0.028)], [(0, 0.012), (0.4, 0.008), (0.55, 0), (0.9, 0)], 1)
    T, W = t[-1], 0.375
    f = lambda y: np.interp(y, A(P)[:6, 0], t[:6])
    side_ = lambda g: curve([(g * 0.150, -0.01), (g * 0.156, f(0.2)), (g * 0.166, f(0.35)), (g * 0.176, f(0.47)), (g * 0.180, T * 0.8), (g * 0.176, T + 0.01)])
    edge = lambda g: curve([(g * 0.232, -0.01), (g * 0.238, f(0.25)), (g * 0.236, f(0.42)), (g * 0.226, f(0.54)), (g * 0.222, T + 0.01)])
    ribs = [curve([(-0.19, f(y) + 0.012), (-0.08, f(y)), (0.08, f(y)), (0.19, f(y) + 0.012)]) for y in (0.20, 0.31, 0.42)]
    cut = curve([(-0.19, f(0.505) + 0.012), (-0.08, f(0.505)), (0.08, f(0.505)), (0.19, f(0.505) + 0.012)])
    clip = lambda L: L[np.abs(L[:, 0]) <= np.interp(L[:, 1], side_(1)[:, 1], side_(1)[:, 0]) + 0.002]
    seams = [dict(line=side_(g), twin=0.0045) for g in (1, -1)] + [dict(line=edge(g), twin=0) for g in (1, -1)]
    c = S.dress(sg.box(-W, 0, W, T - 0.001), place, seams, (0, 3, -0.3), (0, 0.3), lambda x, y: abs(x) < 0.15)
    S.lattice(c, sg.box(-0.150, 0.06, 0.150, f(0.53)))
    # Backrest, leaning 24 degrees back as a driver sets it. Points are (forward, up).
    lean = np.tan(np.radians(24))
    B = [(0.135, 0.575), (0.150, 0.63), (0.140, 0.72), (0.118, 0.82), (0.086, 0.92), (0.052, 1.02), (0.022, 1.10), (-0.006, 1.155), (-0.036, 1.178), (-0.070, 1.172), (-0.094, 1.150)]
    v = lambda y: np.interp(y, A(B)[:9, 1], tb[:9])
    place, tb = slab(B, [(0, 0.235), (0.12, 0.262), (0.30, 0.272), (0.45, 0.262), (0.55, 0.235), (0.62, 0.205), (0.75, 0.185)], [(0, 0.145), (0.2, 0.158), (0.4, 0.165), (0.5, 0.150), (0.75, 0.10)],
                     [(0, 0.045), (0.12, 0.058), (0.32, 0.055), (0.45, 0.032), (0.55, 0.010), (0.75, 0)], [(0, 0.032), (0.75, 0.030)], [(0, 0.012), (0.35, 0.010), (0.5, 0), (0.75, 0)], -1,
                     lambda x, q: 0.045 * np.clip(np.abs(x) / 0.25, 0, 1) ** 2.6 * ease(np.clip((q - 0.42) / 0.17, 0, 1)), [(0, 1), (0.40, 0.9), (0.52, 0.45), (0.60, 0.15), (0.75, 0.05)])
    TB = tb[-1]
    inner = lambda g: [(g * 0.146, -0.01), (g * 0.150, v(0.70)), (g * 0.158, v(0.85)), (g * 0.158, v(0.93)), (g * 0.140, v(0.985)), (g * 0.108, v(1.008)), (0, v(1.014))]
    loop = curve(inner(-1) + inner(1)[::-1][1:], 420)
    inside_ = sg.Polygon(loop)
    seams = [dict(line=loop, twin=0.0045)]
    seams += [dict(line=curve([(g * 0.234, -0.01), (g * 0.250, v(0.75)), (g * 0.252, v(0.95)), (g * 0.238, v(1.07)), (g * 0.205, v(1.16)), (g * 0.18, TB + 0.01)]), twin=0) for g in (1, -1)]
    # The yoke: black over the shoulders, down the bolsters to a slanted seam.
    for g in (-1, 1):
        L = curve([(g * 0.157, v(0.935)), (g * 0.20, v(0.918)), (g * 0.26, v(0.895)), (g * 0.32, v(0.875)), (g * 0.40, v(0.850))], 200)
        seams.append(dict(line=L, twin=0.0040))
    black = lambda x, y: y > np.interp(abs(x), [0.15, 0.20, 0.26, 0.32, 0.40], [v(0.935), v(0.918), v(0.895), v(0.875), v(0.850)])
    c = S.dress(sg.box(-0.385, 0, 0.385, TB - 0.001), place, seams, (0, 0.95, -3), (0, 0.3), lambda x, y: S.centre if inside_.contains(sg.Point(x, y)) else S.yoke if black(x, y) else S.main)
    S.lattice(c, inside_)
    # Piping where the cover meets the shell: it also closes the join.
    for g in (-1, 1):
        e = even(A([(g * 0.383, q) for q in np.linspace(0.02, TB - 0.03, 40)]), 90, False)
        S.put(S.yoke, tube(c.at(e), oval(0.0042, 0.0042, 10), up=(0, 0, 1)))
    e = np.c_[np.linspace(-0.383, 0.383, 90), np.full(90, TB - 0.004)]
    S.put(S.yoke, tube(c.at(e), oval(0.0042, 0.0042, 10), up=(0, 1, 0)))
    # Headrest: a closed shield on two posts.
    H = table([(1.196, 0.090, -0.030, 0.062), (1.206, 0.112, -0.004, 0.084), (1.235, 0.130, 0.018, 0.098), (1.29, 0.138, 0.030, 0.104), (1.34, 0.134, 0.028, 0.100), (1.385, 0.120, 0.012, 0.090), (1.408, 0.096, -0.010, 0.074), (1.418, 0.060, -0.034, 0.055)])

    def head(p, lo=1.196, hi=1.418):
        a, y = p[:, 0] / 0.115, np.clip(lo + p[:, 1], lo + 1e-4, hi - 1e-4)
        w, f0, b0 = H(y)
        c, s = np.cos(a), np.sin(a)
        m, d = (f0 - b0) / 2, (f0 + b0) / 2
        return np.c_[w * np.sign(s) * np.abs(s) ** 0.74, y, -(m + d * np.sign(c) * np.abs(c) ** 0.74 - 0.010 * np.abs(s) ** 3 * np.clip(c, 0, 1))]

    HA, HH = 0.115 * np.pi, 0.2218
    q = lambda g: curve([(g * 0.098, -0.01), (g * 0.106, 0.05), (g * 0.110, 0.11), (g * 0.104, 0.17), (g * 0.088, HH + 0.01)])
    S.dress(sg.box(-HA + 1e-6, 2e-4, HA - 1e-6, HH - 2e-4), head, [dict(line=q(1), twin=0.0042), dict(line=q(-1), twin=0.0042)], (0, 1.3, -3), (0, 0.12), lambda x, y: S.yoke, puff=0.004, h=0.0095)
    for z, up in ((HH - 3e-4, 1), (3e-4, -1)):
        r = A([head(A([[a, z]]))[0] for a in np.linspace(-HA, HA, 60)[:-1]])
        w = np.vstack([r.mean(0) + [0, 0.0035 * up, 0], r])
        f3 = A([(0, 1 + i, 1 + (i + 1) % 59) for i in range(59)])
        g = np.cross(w[f3[:, 1]] - w[0], w[f3[:, 2]] - w[0])[:, 1].mean() * up > 0
        S.put(S.yoke, (w, np.tile([0.0, up, 0], (60, 1)), f3 if g else f3[:, ::-1]))
    for g in (-1, 1):
        S.put("in-low", tube(A([(g * 0.060, 1.150, 0.031), (g * 0.060, 1.186, 0.039)]), oval(0.0135, 0.0105, 18, 3), up=(0, 0, 1)))
        S.put("in-satin", tube(A([(g * 0.060, 1.10, 0.020), (g * 0.060, 1.16, 0.034), (g * 0.060, 1.22, 0.046)]), oval(0.006, 0.006, 14), up=(0, 0, 1)))
    # The shell behind, the base and its rails. No photograph shows them: invented.
    y = np.linspace(0, 1, 28)
    x = np.linspace(-1, 1, 33)
    Y, X = np.meshgrid(y, x, indexing="ij")
    hy = lerp(0.50, 1.150, Y)
    w = np.interp(hy, [0.50, 0.65, 0.85, 1.0, 1.08, 1.165], [0.246, 0.274, 0.282, 0.262, 0.232, 0.168])
    zc = -np.interp(hy, [0.50, 0.63, 0.82, 1.02, 1.12, 1.165], [0.045, 0.020, -0.020, -0.066, -0.090, -0.085])
    hy = hy - 0.05 * np.abs(X) ** 2.4 * ease(np.clip((Y - 0.80) / 0.2, 0, 1))
    bulge = 0.030 * (1 - np.abs(X) ** 3) * np.clip(1.4 - 1.2 * Y, 0, 1) - 0.055 * np.abs(X) ** 6
    S.put(S.shell, face(grid(np.stack([X * w, hy, zc + bulge], -1)), (0, 0.9, 5)))

    def base(y, w, f0, f1, n=60):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        c, s = np.cos(a), np.sin(a)
        return np.c_[w * np.sign(c) * np.abs(c) ** 0.32, np.full(n, y), -((f0 + f1) / 2 + (f1 - f0) / 2 * np.sign(s) * np.abs(s) ** 0.32)]

    m = grid(np.stack([base(0.525, 0.240, 0.03, 0.580), base(0.470, 0.250, 0.02, 0.590), base(0.430, 0.246, 0.03, 0.575), base(0.385, 0.225, 0.05, 0.52), base(0.372, 0.20, 0.07, 0.49)]), closed=True)
    out = ((m[0] - A([0, 0.44, -0.3])) * m[1]).sum() > 0
    S.put(S.shell, m if out else (m[0], -m[1], m[2][:, ::-1]))
    trim = sg.Polygon([(0.02, 0.44), (0.10, 0.41), (0.42, 0.405), (0.52, 0.43), (0.52, 0.475), (0.38, 0.49), (0.20, 0.50), (0.17, 0.58), (0.11, 0.62), (0.045, 0.60), (0.015, 0.50)]).buffer(-0.012).buffer(0.030, quad_segs=6).buffer(-0.018)
    S.put(S.shell, both(plate(trim, lambda p, h: np.c_[0.266 + np.reshape(h, -1), p[:, 1], -p[:, 0]], 0.03, 0.008, 4, h=0.03)))
    S.put("in-satin2", both(plate(sg.box(-0.29, -0.019, 0.29, 0.019).buffer(0.004), lambda p, h: np.c_[0.205 - p[:, 1], 0.322 + np.reshape(h, -1), -(0.29 + p[:, 0])], 0.03, 0.002, 2)))
    S.put(S.shell, both(plate(sg.box(-0.05, -0.24, 0.05, 0.24), lambda p, h: np.c_[0.200 - p[:, 0] * 0.4, 0.385 + np.reshape(h, -1), -(0.29 + p[:, 1])], 0.09, 0.004, 2)))
    return S.out


def bench(main="in-hide", centre="in-perf", back=1.06, floor=0.0):
    """The rear bench in the car's own frame: `back` is where its cushion meets its backrest. No open photograph
    shows it from the front: its sizes are common ones for a car this wide, its seams follow the front seats."""
    S = Seat(main, centre)
    end = lambda x, w, r=0.05: -0.09 * np.clip((np.abs(x) - (w - r)) / r, 0, 1.4) ** 2

    def rise(x, up):
        a = np.abs(x)
        return (-0.022 * np.exp(-(((a - 0.365) / 0.125) ** 4)) + 0.026 * ease(np.clip((a - 0.53) / 0.05, 0, 1))) * up

    def place(P, w, sign, soft):
        at, t = profile(P)

        def f(p):
            q = np.clip(p[:, 1], 0, t[-1])
            c, n = at(q)
            x = np.sign(p[:, 0]) * np.minimum(np.abs(p[:, 0]), w - 0.03 + (np.abs(p[:, 0]) - w + 0.03) * np.where(np.abs(p[:, 0]) > w - 0.03, 0.5, 1))
            y = rise(x, soft(q)) + end(x, w)
            return np.c_[x, c[:, 1] + sign * n[:, 1] * y + floor, back - (c[:, 0] + sign * n[:, 0] * y)]

        return f, t

    P = [(-0.06, 0.590), (0.04, 0.602), (0.16, 0.612), (0.30, 0.628), (0.40, 0.640), (0.455, 0.640), (0.490, 0.622), (0.505, 0.585), (0.500, 0.52), (0.485, 0.42), (0.478, 0.37)]
    f, t = place(P, 0.665, 1, lambda q: 1 - ease(np.clip((q - 0.42) / 0.12, 0, 1)))
    T, W = t[-1], 0.70
    y = lambda q: np.interp(q, A(P)[:6, 0], t[:6])
    seams = []
    for g in (1, -1):
        X = lambda L: curve([(g * a, b) for a, b in L])
        seams += [dict(line=X([(0.215, -0.01), (0.215, 0.2), (0.205, 0.36), (0.200, 0.50), (0.200, T + 0.01)]), twin=0.0045), dict(line=X([(0.520, -0.01), (0.522, 0.2), (0.518, 0.36), (0.512, 0.50), (0.510, T + 0.01)]), twin=0.0045)]
        seams += [dict(line=X([(0.206, y(0.40)), (0.30, y(0.40) - 0.004), (0.43, y(0.40) - 0.004), (0.5215, y(0.40))]), twin=0)]
    c = S.dress(sg.box(-W, 0, W, T - 0.001), f, seams, (0, 3, 0.8), (0, 0.2), lambda a, b: 0.21 < abs(a) < 0.52 and b < y(0.395), h=0.0105)
    for g in (0.365, -0.365):
        S.lattice(c, sg.box(g - 0.150, 0.03, g + 0.150, y(0.39)))
    B = [(0.02, 0.565), (0.005, 0.64), (-0.028, 0.74), (-0.066, 0.85), (-0.106, 0.96), (-0.142, 1.055), (-0.172, 1.115), (-0.206, 1.142), (-0.250, 1.140), (-0.290, 1.120)]
    f, tb = place(B, 0.655, -1, lambda q: 1 - ease(np.clip((q - 0.46) / 0.10, 0, 1)))
    TB = tb[-1]
    v = lambda k: np.interp(k, A(B)[:8, 1], tb[:8])
    seams, loops = [], []
    for g in (1, -1):
        X = lambda L, n=160: curve([(g * a, b) for a, b in L], n)
        loops.append(X([(0.222, -0.01), (0.214, v(0.70)), (0.212, v(0.85)), (0.218, v(0.90)), (0.262, v(0.955)), (0.365, v(0.968)), (0.468, v(0.955)), (0.512, v(0.90)), (0.518, v(0.85)), (0.516, v(0.70)), (0.508, -0.01)], 420))
        seams += [dict(line=loops[-1], twin=0.0045), dict(line=X([(0.128, -0.01), (0.128, v(0.8)), (0.128, v(1.1)), (0.128, TB + 0.01)]), twin=0, soft=2.0)]
        seams.append(dict(line=X([(0.516, v(0.90)), (0.60, v(0.885)), (0.70, v(0.875))]), twin=0.004))
        seams.append(dict(line=X([(0.0, v(0.90)), (0.10, v(0.90)), (0.2165, v(0.90))]), twin=0.004))
    c = S.dress(sg.box(-0.69, 0, 0.69, TB - 0.001), f, seams, (0, 1.5, -1), (0, 0.3), lambda a, b: S.centre if any(sg.Polygon(l).contains(sg.Point(a, b)) for l in loops) else S.yoke if b > v(0.893) else S.main, h=0.0105)
    for l in loops:
        S.lattice(c, sg.Polygon(l).buffer(0))
    H = table([(0.0, 0.070, 0.0, 0.020), (0.010, 0.098, 0.020, 0.036), (0.045, 0.122, 0.034, 0.044), (0.10, 0.130, 0.040, 0.048), (0.145, 0.124, 0.034, 0.046), (0.172, 0.104, 0.018, 0.036), (0.186, 0.070, 0.0, 0.018)])
    for cx, k in ((-0.365, 1.0), (0.365, 1.0), (0, 0.72)):

        def head(p):
            a, q = p[:, 0] / 0.10, np.clip(p[:, 1], 1e-4, 0.1859)
            w, f0, b0 = H(q)
            c, s = np.cos(a), np.sin(a)
            m, d = (f0 - b0) / 2, (f0 + b0) / 2
            return np.c_[cx + k * w * np.sign(s) * np.abs(s) ** 0.76, 1.136 + floor + q * k, back + 0.215 + 0.30 * q - (m + d * np.sign(c) * np.abs(c) ** 0.76 - 0.008 * np.abs(s) ** 3 * np.clip(c, 0, 1))]

        HB = 0.10 * np.pi
        s_ = lambda g: curve([(g * 0.080, -0.01), (g * 0.088, 0.05), (g * 0.090, 0.10), (g * 0.082, 0.15), (g * 0.070, 0.19)])
        S.dress(sg.box(-HB + 1e-6, 2e-4, HB - 1e-6, 0.1857), head, [dict(line=s_(1), twin=0.004), dict(line=s_(-1), twin=0.004)], (cx, 1.25, -3), (0, 0.10), lambda a, b: S.yoke, puff=0.004, h=0.0105)
        r = head(np.c_[np.linspace(-HB, HB, 50)[:-1], np.full(49, 0.1856)])
        w = np.vstack([r.mean(0) + [0, 0.003, 0], r])
        t3 = A([(0, 1 + (i + 1) % 49, 1 + i) for i in range(49)])
        up = np.cross(w[t3[:, 1]] - w[0], w[t3[:, 2]] - w[0])[:, 1].mean() > 0
        S.put(S.yoke, (w, np.tile([0.0, 1, 0], (50, 1)), t3 if up else t3[:, ::-1]))
    g = np.stack(np.meshgrid(np.linspace(0, 1, 9), np.linspace(-0.62, 0.62, 13), indexing="ij"), -1)
    m = grid(np.stack([g[..., 1], lerp(0.56, 1.125, g[..., 0]) + floor, back + lerp(0.10, 0.285, g[..., 0])], -1))
    S.put("in-carpet", face(m, (0, 0.9, 5)))
    return S.out


if __name__ == "__main__":
    S = front()
    print({k: sum(len(m[2]) for m in v) for k, v in S.items()})
