"""How far a panel leans, read off what it mirrors.

An outline says where an edge runs and a traced line where a crease runs. Neither says how the paint leans between them, and gloss paint shows nothing
else: a shoulder at 50 degrees mirrors the sky, the same shoulder at 30 the houses. But every photograph also holds the light it was taken in. All the paint
whose shape is known (roof, bonnet, the middle of the doors) says how bright the surroundings are at each height above the horizon; the panel that is
in question is then as bright as the height it mirrors, and its lean follows, half of that height and half of the camera's.

    views = [lean.View(camera, photo, heap), ...]                    # heap: the car as it stands, {(part, finish): [(v, n, f), ...]}
    lean.relit(views[0])                                             # beside the photograph. Where the two differ, the paint leans otherwise: look at this first
    lean.unrolled(views, sheet, flat, box)                           # and which edges are creases
    strip = lean.Strip(sheet, flat, line, up=0.10, down=0.25)        # both sides of a crease, `line` in flat metres
    found = lean.measure(views, [strip])[0]                          # degrees above and below along the crease, each view's own answer beside it
    side = Creased(sheet, [strip.fold(found.above, found.below)])    # the surface with these leans, back on the old one at the ends of the strip
    lean.apart(view, new_heap) < lean.apart(view, heap)              # in most views, or it was not that

Leans are degrees of the panel's outward direction above the horizontal: 0 a wall, 90 a floor. For a bonnet give `axis=(1, 0, 0)`: its lean to the side.
One view cannot tell a lean from a cloud. Take two or more, from different sides or heights, and mistrust what they do not agree on.
"""

import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator, make_interp_spline
from scipy.ndimage import binary_erosion, gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.optimize import least_squares

from . import glance

DARK = 0.003


def light(photo):
    """Linear green of a picture: what the paint sent to the camera."""
    g = photo[..., 1].astype(np.float32) / 255 if photo.ndim == 3 else np.asarray(photo, np.float32)
    return np.where(g <= 0.04045, g / 12.92, ((g + 0.055) / 1.055) ** 2.4) if photo.ndim == 3 else g


def mirrored(place, P, N):
    """(degrees above the horizon, degrees round) of what each place mirrors, and how squarely the camera sees it."""
    e = place - P
    e = e / np.linalg.norm(e, axis=-1, keepdims=True)
    c = (N * e).sum(-1)
    r = 2 * c[..., None] * N - e
    return np.degrees(np.arcsin(np.clip(r[..., 1], -1, 1))), np.degrees(np.arctan2(r[..., 2], r[..., 0])), c


def normal(place, P, toward):
    """The outward direction a mirror at P needs to show what lies in the direction `toward`: half way between that and the camera. With two marks that are
    certain, the foot of a house or the far edge of the road, this alone measures a panel."""
    a, b = place - np.asarray(P, float), np.asarray(toward, float)
    n = a / np.linalg.norm(a, axis=-1, keepdims=True) + b / np.linalg.norm(b, axis=-1, keepdims=True)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Light:
    """The surroundings of one photograph: log brightness by height and direction, from paint whose shape is known. `add` gives a copy that has seen more."""

    def __init__(s, high, round_, seen, weight=1.0, step=(2.0, 20.0), calm=(1.0, 1.0)):
        s.step, s.calm = step, calm
        s.shape = int(180 / step[0]) + 1, int(360 / step[1])
        s.n, s.y = s._sums(high, round_, np.log(np.asarray(seen) + DARK), weight)
        s._fill()

    def _sums(s, high, round_, y, weight):
        i = np.clip((np.asarray(high) + 90) / s.step[0], 0, s.shape[0] - 1).astype(int) * s.shape[1] + ((np.asarray(round_) + 180) / s.step[1]).astype(int) % s.shape[1]
        return tuple(weight * np.bincount(i, a, s.shape[0] * s.shape[1]).reshape(s.shape) for a in (np.ones(len(i)), y))

    def _fill(s):
        trust = s.n / (s.n + 30)
        mean, top, low = s.y / np.maximum(s.n, 1e-9), 0.0, 1e-9
        # Near neighbours first, far ones only where there is nothing nearer.
        for k, share in ((1, 1.0), (3, 0.03), (9, 0.001)):
            g = lambda a: gaussian_filter(a, (s.calm[0] * k, s.calm[1] * min(k, 4)), mode=("nearest", "wrap"))
            top, low = top + share * g(mean * trust), low + share * g(trust)
        s.table = top / low

    def add(s, high, round_, y, weight):
        c = object.__new__(Light)
        c.step, c.calm, c.shape = s.step, s.calm, s.shape
        n, y = s._sums(high, round_, y, weight)
        c.n, c.y = s.n + n, s.y + y
        c._fill()
        return c

    def __call__(s, high, round_):
        return map_coordinates(np.pad(s.table, ((0, 0), (1, 1)), mode="wrap"), [(high + 90) / s.step[0] - 0.5, (round_ + 180) / s.step[1] + 0.5], order=1, mode="nearest")


class View:
    """One photograph with its camera, and which of its pixels are visible paint of the car as it stands."""

    def __init__(s, cam, photo, heap, finish="paint", wide=1400, blur=1.0, other=("lens",), name=""):
        s.name, s.cam, s.photo, s.finish, s.other = name, cam, photo, finish, other
        h, w = photo.shape[:2]
        s.k = wide / w
        s.size = wide, int(h * s.k)
        s.seen = cv2.GaussianBlur(light(photo), (0, 0), max(0.6 / s.k, 0.5) * blur)
        s.stand(heap)

    def at(s, P):
        q, z = s.cam.project(P.reshape(-1, 3))
        return q.reshape(*P.shape[:-1], 2), z.reshape(P.shape[:-1])

    def stand(s, heap):
        """Draws the car as it stands into the picture: place and direction of the paint at each pixel."""
        w, h = s.size
        z, N, zP, P = (np.zeros((h, w) + d, np.float32) for d in ((), (3,), (), (3,)))
        paint = np.zeros((h, w), bool)
        for own in (False, True):  # the paint last, so that what covers it keeps its pixels
            for (_, f), ms in heap.items():
                if (f == s.finish) != own or f in s.other:
                    continue
                for v, n, t, *_ in ms:
                    if not len(t):
                        continue
                    q, d = s.at(np.asarray(v, float))
                    t = t[(d[t] > 0.05).all(1)]
                    p = np.dstack([q[t] * s.k, 1 / d[t][..., None]]).astype(np.float32)
                    was = z.copy() if own else None
                    for a, depth, out in ((n, z, N), (v, zP, P)):
                        c = np.ascontiguousarray(np.asarray(a)[t].astype(np.float32))
                        glance._raster().draw(len(t), *(glance.ctypes.c_void_p(x.ctypes.data) for x in (np.ascontiguousarray(p), c)), w, h, *(glance.ctypes.c_void_p(x.ctypes.data) for x in (depth, out)))
                    if own:
                        paint |= z > was
        s.mask = paint
        N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        s.P, s.N = P, N
        s.inner = binary_erosion(paint, iterations=2)

    def known(s, leave=()):
        """(high, round, seen, picture row) of all visible paint, without the strips in `leave`."""
        m = s.inner.copy()
        for p in leave:
            m &= ~p.cover(s)
        y, x = np.nonzero(m)
        P, N = s.P[y, x].astype(float), s.N[y, x].astype(float)
        e, a, c = mirrored(s.cam.place, P, N)
        g = s.read(np.stack([x, y], 1) / s.k)
        ok = c > 0.12
        return e[ok], a[ok], g[ok]

    def read(s, q):
        return map_coordinates(s.seen, [q[..., 1], q[..., 0]], order=1, mode="nearest")

    def clear(s, q):
        """Whether each place of the picture shows paint, two pixels from anything else."""
        x, y = (np.round(q[..., k] * s.k).astype(int) for k in (0, 1))
        ok = (x >= 0) & (y >= 0) & (x < s.size[0]) & (y < s.size[1])
        return ok & s.inner[np.clip(y, 0, s.size[1] - 1), np.clip(x, 0, s.size[0] - 1)]


class Strip:
    """Both sides of a crease. line: flat metres, one end to the other. up, down: how far the strip reaches on each side, numbers or one per point; there
    the new surface is back on the old. axis: what a lean leans toward. keep: share of each side that has the wanted lean before it fades.
    sharp: how wide the crease is rounded, metres. crest: how far the crease itself stands out of the old surface, where that is known (0 where an outline
    ran through it); otherwise the upper side has its lean all the way and the crease comes to lie where that puts it."""

    def __init__(s, sheet, flat, line, up, down, axis=(0, 1, 0), keep=(0.7, 0.25), sharp=0.004, stations=60, step=0.002, crest=None):
        s.sheet, s.flat, s.axis, s.keep, s.sharp, s.crest = sheet, flat, np.asarray(axis, float), keep, sharp, crest
        p = np.asarray(line, float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s.t = np.linspace(0, t[-1], stations)
        s.line = make_interp_spline(t, p, k=min(3, len(p) - 1))(s.t)  # smooth: where a line has corners, its sections cross and the paint crumples
        each = lambda a: np.interp(s.t, t, np.broadcast_to(np.asarray(a, float), len(p)))
        s.up, s.down = each(up), each(down)
        way = np.gradient(s.line, axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None]
        off = np.stack([-way[:, 1], way[:, 0]], 1)
        s.d = np.arange(-np.ceil(s.down.max() / step), np.ceil(s.up.max() / step) + 1) * step
        P, N, C = s._lay(off)
        s.side = 1.0  # +1: "up" lies on the left of the line
        if np.median(C[:, len(s.d) // 2] @ s.axis) < 0:
            s.side, off = -1.0, -off
            P, N, C = s._lay(off)
        s.P, s.N, s.C = P, N, C
        a, b = N @ s.axis, C @ s.axis
        s.big, s.turn = np.hypot(a, b), np.arctan2(a, b)
        s.base = np.degrees(np.arcsin(np.clip(a, -1, 1)))
        s.inside = (s.d[None] <= s.up[:, None]) & (s.d[None] >= -s.down[:, None])

    def _lay(s, off):
        q = s.line[:, None] + s.d[None, :, None] * off[:, None]
        s.q = q
        u, v = s.flat.back(q.reshape(-1, 2))
        P, N = s.sheet.eval(u, v).reshape(*q.shape[:2], 3), s.sheet.frame(u, v)[2].reshape(*q.shape[:2], 3)
        C = np.gradient(P, axis=1)
        C -= (C * N).sum(2, keepdims=True) * N
        return P, N, C / np.maximum(np.linalg.norm(C, axis=2, keepdims=True), 1e-12)

    def along(s, a):
        """One value for each station, from one number or some that are evenly spaced along the crease."""
        a = np.atleast_1d(np.asarray(a, float))
        return np.full(len(s.t), a[0]) if len(a) == 1 else PchipInterpolator(np.linspace(0, s.t[-1], len(a)), a)(s.t)

    def slopes(s, above, below):
        """dh/dd that gives the wanted leans, closed so that the rise is 0 at both ends of each section."""
        above, below = s.along(above)[:, None], s.along(below)[:, None]
        U, D = s.up[:, None], s.down[:, None]
        ease = lambda x: (lambda c: 1 - c * c * (3 - 2 * c))(np.clip(x, 0, 1))
        turn = lambda a: -np.tan(np.clip(np.arcsin(np.clip(np.sin(np.radians(a)) / s.big, -1, 1)) - s.turn, -1.2, 1.2))
        d, step = s.d[None], s.d[1] - s.d[0]
        top = np.where(d >= 0, turn(above) * ease((d / U - s.keep[0]) / (1 - s.keep[0])), 0) * (d <= U)
        low = np.where(d < 0, turn(below) * ease((-d / D - s.keep[1]) / (1 - s.keep[1])), 0) * (d >= -D)
        # What the ledge has gained must be given back below: a long shallow bump of slope, little in degrees.
        hump = lambda x: (np.clip(x, 0, 1) * (1 - np.clip(x, 0, 1))) ** 2
        if s.crest is not None:
            bump = hump(d / U)
            top = top - bump * ((s.crest / step + top.sum(1)) / bump.sum(1))[:, None]
        bump = hump(-d / D)
        gain = (top.sum(1) + low.sum(1)) * step
        return gaussian_filter1d(top + low - bump * (gain / (bump.sum(1) * step))[:, None], max(s.sharp / step / 2, 0.01), axis=1, mode="nearest")

    def rise(s, above, below):
        """How far the new surface stands out of the old, [station, across]."""
        g, step = s.slopes(above, below), s.d[1] - s.d[0]
        h = np.concatenate([np.zeros((len(g), 1)), np.cumsum((g[:, 1:] + g[:, :-1]) / 2, axis=1) * step], 1)
        return h - h[:, -1:] * np.linspace(0, 1, h.shape[1])

    def bent(s, above, below):
        """(places, directions) of the new surface."""
        g = s.slopes(above, below)
        n = s.N - g[..., None] * s.C
        return s.P + s.rise(above, below)[..., None] * s.N, n / np.linalg.norm(n, axis=2, keepdims=True)

    def lean(s, above, below):
        return np.degrees(np.arcsin(np.clip(s.bent(above, below)[1] @ s.axis, -1, 1)))

    def fold(s, above, below, ends=(0.0, 0.0)):
        """For crease.Creased. ends: metres over which the crease dies away at either end of the line, 0 where it runs off the panel."""
        h = s.rise(above, below)
        for k, e in enumerate(ends):
            if e:
                x = np.clip((s.t if k == 0 else s.t[-1] - s.t) / e, 0, 1)
                h = h * (x * x * (3 - 2 * x))[:, None]
        return dict(line=s.line, across=s.d * s.side if s.side > 0 else (-s.d)[::-1], rise=h if s.side > 0 else h[:, ::-1])

    def cover(s, view):
        """The pixels of a view that lie in the strip."""
        m = np.zeros(view.size[::-1], np.uint8)
        q, z = view.at(s.P)
        q = (q * view.k).astype(np.float32)
        i = s.inside
        for a in range(len(q) - 1):
            k = np.nonzero(i[a] & i[a + 1])[0]
            if len(k) > 1:
                r = np.vstack([q[a, k], q[a + 1, k[::-1]]])
                if np.abs(r).max() < 3e4:
                    cv2.fillPoly(m, [np.int32(r)], 1)
        return m > 0


class Found:
    """above, below: degrees, one per knot along the crease. each: {view: (above, below)} from that view alone. miss: how far the brightness is off, as a share."""

    def __repr__(s):
        r = lambda a: " ".join(f"{x:.0f}" for x in a)
        return f"above {r(s.above)}  below {r(s.below)}  off {s.miss:.2f}  " + "; ".join(f"{k}: {r(a)} / {r(b)}" for k, (a, b) in s.each.items())


def measure(views, strips, knots=4, place=0.004, hold=0.01, even=0.05, across=2, tries=((15, 30, 45, 60), (-5, 8, 20, 32)), own=1.0):
    """The leans of each strip from all views together, and from each alone. One height of the surroundings has one brightness: the leans are looked for that
    let the strip and all the other paint agree on it. place: metres by which the traced line may be off; it holds the ledge as strongly as the light does,
    since a wider or steeper one would push the crease out. hold: how little is thought of the sheet's own lean, per degree. even: of a lean that changes along
    the crease. tries: the leans, above and below, that are looked at first, since a wrong band can fit as well as the right one."""
    known = []
    for v in views:
        e, r, g = v.known(strips)
        l = Light(e, r, g)
        l.y, l.n = l.y / np.maximum(l.n, 1) * np.minimum(l.n, 400), np.minimum(l.n, 400)
        l._fill()
        known.append(l)
    return [_one(views, known, s, knots, place, hold, even, across, tries, own) for s in strips]


def _one(views, known, s, knots, place, hold, even, across, tries, own):
    j = np.linspace(0, len(s.t) - 1, knots).round().astype(int)
    near = lambda lo, hi: np.array([np.median(s.base[a][(s.d >= lo[a]) & (s.d <= hi[a])]) for a in j])
    base = np.r_[near(0.3 * s.up, s.up), near(-0.9 * s.down, -0.4 * s.down)]  # beside the crease itself the sheet is soft and knows nothing
    ok = s.inside[:, ::across]
    soft = lambda r: np.sign(r) * np.sqrt(2 * (np.sqrt(1 + r * r) - 1))

    def off(a, chosen, plain=False):
        P, N = (q[:, ::across] for q in s.bent(a[:knots], a[knots:]))
        out = []
        for i in chosen:
            v, l = views[i], known[i]
            e, r, c = mirrored(v.cam.place, P, N)
            q, _ = v.at(P)
            m = ok & v.clear(q)
            if m.sum() < 50:
                continue
            y = np.log(v.read(q) + DARK)
            e, r = np.where(c > 0.02, e, -89), r
            got = l.add(e[m], r[m], y[m], own * 400 / 60)
            d = (got(e, r) - y) / 0.35
            if plain:
                out.append(np.abs(d[m]) * 0.35)
                continue
            out.append(np.where(m, soft(d), 0).ravel() / np.sqrt(m.sum()) * 10)
            has = l.n > 20
            out.append((soft((got.table - l.y / np.maximum(l.n, 1e-9)) / 0.35) * has).ravel() / np.sqrt(max(has.sum(), 1)) * 5)
        return np.concatenate(out) if out else None

    def solve(chosen, starts):
        best = None
        at = len(s.d) - 1 - int(round(s.up.max() / (s.d[1] - s.d[0])))
        out = lambda a: s.rise(a[:knots], a[knots:])[j, at] / place
        f = lambda a: np.r_[off(a, chosen), out(a), hold * (a - base), even * np.diff(a[:knots]), even * np.diff(a[knots:])]
        ranked = sorted(starts, key=lambda a: (f(a) ** 2).sum())[:3]
        for a in ranked:
            got = least_squares(f, a, diff_step=0.02, x_scale=5.0, max_nfev=30)
            if best is None or got.cost < best.cost:
                best = got
        return best.x

    f = Found()
    seen = [i for i in range(len(views)) if off(base, [i]) is not None]
    x = solve(seen, [base] + [np.r_[np.full(knots, a), np.full(knots, b)] for a in tries[0] for b in tries[1]])
    f.above, f.below, f.miss, f.each = x[:knots], x[knots:], float(np.median(off(x, seen, True))), {}
    for i in seen:
        a = solve([i], [x])
        f.each[views[i].name or i] = a[:knots], a[knots:]
    return f


def _under(view, step, calm):
    y, x = np.nonzero(view.mask)
    P, N = view.P[y, x].astype(float), view.N[y, x].astype(float)
    e, a, c = mirrored(view.cam.place, P, N)
    g = view.read(np.stack([x, y], 1) / view.k)
    ok = view.inner[y, x] & (c > 0.05)
    return y, x, P, g, ok, Light(e[ok], a[ok], g[ok], step=step, calm=calm)(e, a)


def apart(view, heap=None, where=None, step=(1.5, 20.0), calm=(0.8, 1.0)):
    """How far the paint of a photograph is from our shape under the same light, in the logarithm of brightness: 0.1 is a tenth. The middle of all paint, or of
    the places that `where(places)` picks. A crease that is right makes this smaller in most photographs; one drawn the wrong way round makes it larger in all."""
    if heap is not None:
        view.stand(heap)
    _, _, P, g, ok, new = _under(view, step, calm)
    pick = ok if where is None else ok & where(P)
    return float(np.median(np.abs(new - np.log(g + DARK))[pick])) if pick.any() else np.nan


def relit(view, box=None, wide=1000, heap=None, step=(1.5, 20.0), calm=(0.8, 1.0)):
    """The photograph, and beside it the car's own shape under the light that this photograph itself shows. Every band that sits elsewhere is a wrong lean."""
    if heap is not None:
        view.stand(heap)
    y, x, _, _, _, new = _under(view, step, calm)
    new = np.exp(new) - DARK
    im = cv2.resize(view.photo, view.size, interpolation=cv2.INTER_AREA)
    lin = np.where(im[y, x] / 255 <= 0.04045, im[y, x] / 255 / 12.92, ((im[y, x] / 255 + 0.055) / 1.055) ** 2.4)
    tint = np.median(lin / np.maximum(lin[:, 1:2], 1e-3), 0)
    k = np.clip(new[:, None] * tint, 0, 1)
    o = im.copy()
    o[y, x] = np.clip(np.where(k <= 0.0031308, k * 12.92, 1.055 * np.maximum(k, 1e-9) ** (1 / 2.4) - 0.055) * 255, 0, 255)
    if box:
        x0, y0, x1, y1 = (int(b * view.k) for b in box)
        im, o = im[y0:y1, x0:x1], o[y0:y1, x0:x1]
    s = wide / im.shape[1]
    return np.hstack([cv2.resize(p, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC) for p in (im, o)])


def unrolled(views, sheet, flat, box, scale=500, marks=()):
    """One piece of a sheet as each photograph sees it, all laid flat in the same frame and put under each other, the last of them the lean of the sheet
    itself (white 90 degrees, black -90). A crease lies in the same place in all of them. A bright band whose edge moves from one to the next is something
    that a smooth panel mirrors, and must not be traced. box: x0, y0, x1, y1 in flat metres. marks: lines to draw in."""
    x0, y0, x1, y1 = box
    X, Y = np.meshgrid(np.arange(x0, x1, 1 / scale), np.arange(y1, y0, -1 / scale))
    u, v = flat.back(np.c_[X.ravel(), Y.ravel()])
    P, N = sheet.eval(u, v), sheet.frame(u, v)[2]
    out = []
    for w in views:
        q, _ = w.at(P)
        g = cv2.cvtColor(w.photo, cv2.COLOR_BGR2GRAY)
        seen = (mirrored(w.cam.place, P, N)[2] > 0.08) & (q[:, 0] > 0) & (q[:, 1] > 0) & (q[:, 0] < g.shape[1] - 1) & (q[:, 1] < g.shape[0] - 1)
        a = np.where(seen, map_coordinates(g.astype(np.float32), [q[:, 1], q[:, 0]], order=1, mode="nearest"), 0).reshape(X.shape)
        ok = a[a > 0]
        a = np.clip((a - np.percentile(ok, 2)) / (np.ptp(np.percentile(ok, [2, 98])) + 1) * 235 + 10, 0, 255) * (a > 0) if len(ok) > 99 else a
        out.append((w.name, a))
    out.append(("lean", (np.degrees(np.arcsin(np.clip(N[:, 1], -1, 1))) / 180 + 0.5).reshape(X.shape) * 255))
    rows = []
    for name, a in out:
        a = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for g in np.arange(np.ceil(x0 * 5) / 5, x1, 0.2):
            cv2.putText(a, f"{g:.1f}", (int((g - x0) * scale), 10), 0, 0.35, (0, 200, 255), 1)
            a[::6, int((g - x0) * scale)] = (0, 200, 255)
        for g in np.arange(np.ceil(y0 * 10) / 10, y1, 0.1):
            cv2.putText(a, f"{g:.1f}", (0, int((y1 - g) * scale) + 4), 0, 0.35, (0, 200, 255), 1)
            a[min(int((y1 - g) * scale), len(a) - 1), ::6] = (0, 200, 255)
        for m in marks:
            cv2.polylines(a, [np.int32(np.c_[(np.asarray(m)[:, 0] - x0) * scale, (y1 - np.asarray(m)[:, 1]) * scale])], False, (60, 60, 255), 1)
        cv2.putText(a, str(name), (40, 26), 0, 0.6, (80, 255, 80), 2)
        rows.append(np.vstack([a, np.zeros((4, a.shape[1], 3), np.uint8)]))
    return np.vstack(rows)
