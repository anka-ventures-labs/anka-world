"""Measure a car in photographs.

Any photos will do if they show the same marks: corners, seam ends, lamp tips. Give
each mark a rough place and its pixel in every photo that shows it, tell the solver
which marks mirror each other and which distances are published, and it finds where
every camera stood, its lens, and where the marks really are.

    cameras, points, miss = solve(marks, views, mirrored=[...], lengths=[...])
    drawing = flatten(photo, cameras["left"], origin, across, up, (-0.8, 0.8), (0, 0.6))
    seam = line({"left": pixels, "front": pixels}, cameras, rough)

The car's frame: metres, +x right, +y up, -z forward, x = 0 on its centre plane.
Pixels run right and down from the photo's top left corner.
"""

import numpy as np
from scipy.interpolate import BSpline, PchipInterpolator
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

NEAR = 0.05


class Camera:
    """Where a photo was taken and through what lens.

    `c` is a turn (rotation vector), a place, the log of the focal length in pixels
    and two terms of barrel distortion. The photo's middle is on the lens axis, so a
    cropped photo needs its uncropped `size` and pixels.
    """

    def __init__(self, c, size):
        self.c, self.size = np.asarray(c, float), tuple(size)

    @classmethod
    def rough(cls, at, to, focal, size):
        """A first guess: standing at a place, looking at another. focal in pixels:
        the photo's width times the 35 mm equivalent focal length, over 36."""
        at, to = np.array(at, float), np.array(to, float)
        ahead = (to - at) / np.linalg.norm(to - at)
        right = np.cross(ahead, [0, 1, 0])
        right /= np.linalg.norm(right)
        turn = Rotation.from_matrix(np.stack([right, np.cross(ahead, right), ahead]))
        return cls(np.r_[turn.as_rotvec(), at, np.log(focal), 0, 0], size)

    @property
    def place(self):
        return self.c[3:6]

    @property
    def focal(self):
        return float(np.exp(self.c[6]))

    def project(self, points):
        """Pixels and depths. A point behind the camera has a depth below NEAR."""
        q = Rotation.from_rotvec(self.c[:3]).apply(np.atleast_2d(points) - self.place)
        a = q[:, :2] / np.maximum(q[:, 2:], 0.02)
        r = (a**2).sum(1, keepdims=True)
        return a * (1 + self.c[7] * r + self.c[8] * r**2) * self.focal + np.array(self.size) / 2, q[:, 2]

    def sight(self, pixels):
        """The unit direction each pixel looks in, from `place`."""
        q = (np.atleast_2d(pixels) - np.array(self.size) / 2) / self.focal
        a = q
        for _ in range(12):
            r = (a**2).sum(1, keepdims=True)
            a = q / (1 + self.c[7] * r + self.c[8] * r**2)
        d = Rotation.from_rotvec(self.c[:3]).inv().apply(np.c_[a, np.ones(len(a))])
        return d / np.linalg.norm(d, axis=1, keepdims=True)

    def save(self):
        return dict(c=self.c.tolist(), size=self.size)


def _calm(r):
    """Misses count in full while small and hardly more when gross."""
    return np.sign(r) * np.sqrt(np.log1p(r**2 / 9) * 9)


def solve(marks, views, mirrored=(), lengths=(), known={}, sigma=2.0, even=0.004, rounds=3, loose=()):
    """Solve cameras and marks together.

    marks: {name: (rough place, {view: (x, y)})}
    views: {view: rough Camera}
    mirrored: pairs of names that are each other's reflection in x = 0, within `even`
    lengths: (name, name, metres) from a specification sheet, held to a millimetre
    known: {name: place} held to a millimetre
    sigma: how well a mark can be placed, in pixels of a 1500 pixel wide photo
    loose: views cut out of a larger picture, whose lens axis may be anywhere. Theirs is solved too, and
    their camera's `size` is then twice the axis: draw on a page of that size and cut the photo's own part out.

    Returns cameras, {name: place} and {view: {name: miss in pixels}}. Read the
    misses: a single large one is nearly always a mark set on the wrong thing.
    """
    names, order = list(marks), list(views)
    at = {n: i for i, n in enumerate(names)}
    seen = {v: [(at[n], p[v]) for n, (_, p) in marks.items() if v in p] for v in order}
    unknown = {v for _, p in marks.values() for v in p} - set(order)
    if unknown:
        raise ValueError(f"no camera for {sorted(unknown)}")
    for v, s in seen.items():
        if len(s) < 5:
            raise ValueError(f"{v} shows {len(s)} marks; a camera needs at least five")
    index = {v: np.array([i for i, _ in s]) for v, s in seen.items()}
    pixels = {v: np.array([p for _, p in s], float) for v, s in seen.items()}
    n, first = 9 * len(order), {v: views[v].c[6] for v in order}
    if not (lengths or len(known) > 1):
        raise ValueError("nothing sets the scale: give a length or two known places")

    loose = [v for v in order if v in loose]
    wide = {v: np.array(views[v].size, float) for v in order}

    def unpack(p):
        # The last two numbers of a loose view say how far its axis lies off the middle, in tenths of its width.
        off = dict(zip(loose, p[len(p) - 2 * len(loose) :].reshape(-1, 2)))
        size = {v: tuple(wide[v] + 0.2 * off[v] * wide[v][0]) if v in off else views[v].size for v in order}
        return {v: Camera(c, size[v]) for v, c in zip(order, p[:n].reshape(-1, 9))}, p[n : n + 3 * len(names)].reshape(-1, 3)

    def residual(p):
        cameras, X = unpack(p)
        r = []
        for v in order:
            q, depth = cameras[v].project(X[index[v]])
            r.append(_calm(((q - pixels[v]) / (sigma * views[v].size[0] / 1500)).ravel()))
            r.append(np.minimum(depth - NEAR, 0) * 100)
            c = cameras[v].c
            r.append([(c[6] - first[v]) / 0.25, c[7] / 0.05, c[8] / 0.02])
        for a, b in mirrored:
            r.append((X[at[a]] * [-1, 1, 1] - X[at[b]]) / even)
        for a, b, metres in lengths:
            r.append([(np.linalg.norm(X[at[a]] - X[at[b]]) - metres) / 0.001])
        for name, place in known.items():
            r.append((X[at[name]] - place) / 0.001)
        # Marks seen once are only as good as their rough place.
        r.append(((X - start) / 0.5).ravel())
        r.append(p[len(p) - 2 * len(loose) :] / 3)
        return np.concatenate([np.ravel(q) for q in r])

    start = np.array([marks[name][0] for name in names], float)
    p = np.r_[np.concatenate([views[v].c for v in order]), start.ravel(), np.zeros(2 * len(loose))]

    # Which number moves which miss. Those that share none are tried in one step, or most of an hour goes by with thirty marks and eight photos.
    def slopes(p):
        base = residual(p)
        step = 1.5e-8 * np.maximum(1.0, np.abs(p))
        J = np.zeros((len(base), len(p)))
        for group in groups:
            moved = p.copy()
            moved[group] += step[group]
            change = residual(moved) - base
            for i in group:
                rows = owns[i]
                J[rows, i] = change[rows] / step[i]
        return J

    owns, groups = _sharing(order, index, names, at, mirrored, lengths, known, loose, n)
    for _ in range(rounds):
        # The cameras find the rough marks first, then everything moves.
        p[:n] = least_squares(lambda c: residual(np.r_[c, p[n:]]), p[:n], lambda c: slopes(np.r_[c, p[n:]])[:, :n], x_scale="jac", max_nfev=60).x
        p = least_squares(residual, p, slopes, x_scale="jac", max_nfev=200).x
    cameras, X = unpack(p)
    miss = {}
    for v in order:
        e = np.linalg.norm(cameras[v].project(X[index[v]])[0] - pixels[v], axis=1)
        miss[v] = {names[i]: round(float(d), 1) for i, d in zip(index[v], e)}
    return cameras, dict(zip(names, X)), miss


def _sharing(order, index, names, at, mirrored, lengths, known, loose, n):
    """For each number that solve() looks for, the rows of its misses that it moves, and groups of numbers that share no row."""
    owns, row = [[] for _ in range(n + 3 * len(names) + 2 * len(loose))], 0

    def ties(count, *numbers):
        nonlocal row
        for i in numbers: owns[i] += range(row, row + count)
        row += count

    of = lambda i: range(n + 3 * i, n + 3 * i + 3)
    for k, v in enumerate(order):
        lens = [*range(9 * k, 9 * k + 9)]
        if v in loose: lens += [n + 3 * len(names) + 2 * loose.index(v) + j for j in (0, 1)]
        for i in index[v]: ties(2, *lens, *of(i))
        for i in index[v]: ties(1, *lens, *of(i))
        ties(3, *lens)
    for a, b in mirrored: ties(3, *{*of(at[a]), *of(at[b])})
    for a, b, _ in lengths: ties(1, *of(at[a]), *of(at[b]))
    for name in known: ties(3, *of(at[name]))
    ties(3 * len(names), *range(n, n + 3 * len(names)))
    ties(2 * len(loose), *range(n + 3 * len(names), len(owns)))
    owns = [np.array(sorted(r), int) for r in owns]
    # The rough places at the end tie each number to one row only.
    last = row - 3 * len(names) - 2 * len(loose)
    for i in range(n, len(owns)): owns[i] = np.r_[owns[i][owns[i] < last], last + i - n]
    groups, taken = [], []
    for i in np.argsort([-len(r) for r in owns]):
        for g, t in zip(groups, taken):
            if not t[owns[i]].any(): break
        else:
            g, t = [], np.zeros(row, bool)
            groups.append(g)
            taken.append(t)
        g.append(int(i))
        t[owns[i]] = True
    return owns, groups


def meet(pixels, cameras):
    """The place several photos agree on, and how far their sight lines pass it, in metres."""
    A, b, lines = np.zeros((3, 3)), np.zeros(3), []
    for v, p in pixels.items():
        d = cameras[v].sight(p)[0]
        M = np.eye(3) - np.outer(d, d)
        A += M
        b += M @ cameras[v].place
        lines.append((M, cameras[v].place))
    X = np.linalg.solve(A, b)
    return X, max(float(np.linalg.norm(M @ (X - o))) for M, o in lines)


def flatten(photo, camera, origin, u, v, across, up, scale=2000, bulge=None):
    """A solved photo laid flat on a plane of the car: a drawing to scale.

    photo is an array [rows, columns, channels]. u and v point across and up the
    drawing from origin; `across` and `up` are its limits in metres, `scale` pixels
    a metre. bulge(a, b) moves the plane's points where the surface is not flat.
    Pixel (i, j) shows (across[0] + i / scale, up[1] - j / scale).
    """
    from scipy.ndimage import map_coordinates

    o, u, v = (np.array(q, float) for q in (origin, u, v))
    a, b = np.meshgrid(np.arange(across[0], across[1], 1 / scale), np.arange(up[1], up[0], -1 / scale))
    X = o + a[..., None] * u / np.linalg.norm(u) + b[..., None] * v / np.linalg.norm(v)
    if bulge is not None:
        X = X + bulge(a, b)
    q, depth = camera.project(X.reshape(-1, 3))
    k = np.asarray(photo).shape[1] / camera.size[0]
    y, x = q[:, 1] * k - 0.5, q[:, 0] * k - 0.5
    photo = np.asarray(photo)
    photo = photo[..., None] if photo.ndim == 2 else photo
    out = np.stack(
        [map_coordinates(photo[..., c].astype(np.float32), [y, x], order=1) for c in range(photo.shape[2])], 1
    )
    out[depth < NEAR] = 0
    return np.clip(out, 0, 255).astype(np.uint8).reshape(*a.shape, -1)


def dense(p, n=600):
    """A trace of a few clicks as a smooth, evenly stepped line."""
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return PchipInterpolator(s, p)(np.linspace(0, s[-1], n))


def line(traces, cameras, rough, knots=9, mirrored=False, n=160, stiff=0.1, ends=0.03):
    """One smooth line in space that falls on its trace in every photo.

    traces: {view: pixels in order along the line, from either end}, any number
    rough: a few places along it, from its start to its end
    mirrored: a trace may show either side of the car; the line is the +x one
    stiff: lower for gentler bends. ends: how far, in metres, its ends may stray, since
    a trace does not say where along it a point lies.

    Returns points [n, 3] and {view: miss in pixels}. A line that runs along the
    sight lines of all its photos cannot be measured; add a photo from the side.
    """
    t = np.r_[[0] * 3, np.linspace(0, 1, knots - 2), [1] * 3]
    B = BSpline(t, np.eye(knots), 3)(np.linspace(0, 1, n))
    rough = np.array(rough, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rough, axis=0), axis=1))]
    s /= s[-1]
    q0 = np.stack([np.interp(np.linspace(0, 1, knots), s, rough[:, i]) for i in range(3)], 1)
    step = np.linalg.norm(np.diff(q0, axis=0), axis=1).mean()
    traces = {v: np.array(p, float) for v, p in traces.items()}

    def match(camera, C, p):
        """Each click's miss from the line, the clicks following it in order. Without
        that, a line seen nearly end on folds over and fits its own far half."""
        c, z = camera.project(C)
        a, d = c[:-1], np.diff(c, axis=0)
        w = p[:, None] - a
        k = np.clip((w * d).sum(2) / ((d * d).sum(1) + 1e-9), 0, 1)
        e = w - d * k[..., None]
        far = (e**2).sum(2) + 1e8 * (z[:-1] < NEAR)
        total, came = far[0], []
        for row in far[1:]:
            low = np.minimum.accumulate(total)
            came.append(np.maximum.accumulate(np.where(total == low, np.arange(len(low)), 0)))
            total = row + low
        i = [int(total.argmin())]
        for back in reversed(came):
            i.append(int(back[i[-1]]))
        return e[np.arange(len(p)), i[::-1]], total.min()

    def settle(q):
        """Which side of the car each trace shows, and which way it was clicked."""
        for v, p in traces.items():
            ways = [(side, way) for side in ((1, -1) if mirrored else (1,)) for way in (1, -1)]
            costs = [match(cameras[v], B @ q * [side, 1, 1], p[::way])[1] for side, way in ways]
            shown[v] = ways[int(np.argmin(costs))]

    def misses(q):
        C = B @ q
        return {
            v: match(cameras[v], C * [shown[v][0], 1, 1], p[:: shown[v][1]])[0] for v, p in traces.items()
        }

    def residual(x, stiff):
        q = x.reshape(-1, 3)
        r = [_calm(e.ravel() / (2 * cameras[v].size[0] / 1500)) for v, e in misses(q).items()]
        r.append((np.diff(q, 3, axis=0) / step / stiff).ravel())
        r.append((np.linalg.norm(np.diff(q, axis=0), axis=1) - step) / step / 0.3)
        r.append(((q[[0, -1]] - rough[[0, -1]]) / ends).ravel())
        return np.concatenate(r)

    # Gentle bends first, so that a rough start cannot settle on a wiggle.
    q, shown = q0.ravel(), {}
    for part in (0.1, 0.3, 1):
        settle(q.reshape(-1, 3))
        q = least_squares(residual, q, x_scale=0.01, max_nfev=300, args=(stiff * part,)).x
    q = q.reshape(-1, 3)
    return B @ q, {v: round(float(np.sqrt((e**2).sum(1).mean())), 2) for v, e in misses(q).items()}
