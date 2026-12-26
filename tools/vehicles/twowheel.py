"""Parts that every scooter and motorcycle has, from a few measured sizes, and what only two wheels need of a sheet.

    axis, trail = steering(leg_top, leg_low, through, axle)      # the line that the front turns about, from the slant of the fork legs
    side = Skin(loft([walk(low, ...), walk(widest, ...), walk(top, ...)]))   # a sheet over measured lines, with its flat map
    tyre(90, 90, 12), spring(a, b), grip(...), lever(...), mirror(...), tube(...), bolt(...)

Metres, +x right, +y up, -z forward, as in the rest of tools/vehicles. A mesh is (vertices, normals, triangles). What stands right of the
middle has a twin: shapes.mirror.
"""
import numpy as np
import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from . import panels, wheels
from .shapes import A, arc, even, fill, frames, grid, join, lerp, nrm, oval, smoothn
from .shapes import plate as pressed
from .shapes import tube as swept
from .sheet import Sheet


def steering(top, low, through, axle, radius):
    """The steering axis of a fork: (point on it, unit vector pointing up, rake in radians, trail in metres).

    `top` and `low` are two places on the middle line of a leg seen from the side, y and z. Legs are parallel to the axis. `through` is a place
    on the axis, such as the middle of the joint where the bar's cover turns on the frame, and `axle` the front one."""
    top, low, through, axle = (np.asarray(p, float)[-2:] for p in (top, low, through, axle))
    way = nrm(top - low)
    rake = np.arctan2(way[1], way[0])
    ground = through - way * (through[0] / way[0])
    return A([0, *through]), A([0, *way]), float(rake), float(axle[1] - ground[1])


def walk(P, anchors, n=241):
    """A line in space at n places, such that `anchors` = [(share of the way, place near the line), ...] fall on theirs. Two lines walked with
    like anchors belong together: the same share is the same height, or the same lamp's end."""
    P = np.asarray(P, float)
    s = arc(P)
    share, at = [], []
    for t, q in anchors:
        if np.ndim(q) == 0: i = {0: 0, 1: len(P) - 1}[int(q)]
        else: i = int(np.linalg.norm(P - q, axis=1).argmin())
        share.append(t)
        at.append(s[i])
    at = np.maximum.accumulate(np.asarray(at) + np.arange(len(at)) * 1e-6)
    w = PchipInterpolator(share, at)(np.linspace(0, 1, n))
    return np.stack([np.interp(w, s, P[:, i]) for i in range(3)], 1)


def loft(lines, shares=None, knots=(12, 8), fine=(220, 80), spline=None, middle=False):
    """A smooth sheet over lines that belong together, each [n, 3], u along them and v across from the first to the last. `shares` says where across
    each lies, from 0 to 1; without it by their mean distance. Few knots iron out the small waves that a trace has: ask `foot` how far they moved. `middle`: the first line lies on the
    middle plane, and the sheet goes on to its twin beyond it without a crease."""
    from scipy.interpolate import Akima1DInterpolator, CubicSpline

    R = np.stack([np.asarray(q, float) for q in lines], 1)
    if shares is None:
        d = np.linalg.norm(np.diff(R, axis=1), axis=2).mean(0)
        shares = np.r_[0, np.cumsum(d)] / d.sum()
    shares = np.asarray(shares, float)
    if middle:
        R = np.concatenate([(R[:, 1:] * [-1, 1, 1])[:, ::-1], R], 1)
        shares = np.r_[-shares[1:][::-1], shares]
    across = {None: PchipInterpolator, "round": lambda x, y, axis: CubicSpline(x, y, axis=axis, bc_type="natural"), "akima": Akima1DInterpolator}[spline](shares, R, axis=1)
    w = np.linspace(0, 1, 161)
    dense = across(w)
    t = np.linspace(0, 1, len(R))
    from scipy.interpolate import RegularGridInterpolator
    read = RegularGridInterpolator((t, w), dense)
    bu, bv = (np.asarray(k, float) if np.ndim(k) else np.linspace(0, 1, k) for k in knots)
    out = Sheet(bu, bv, lambda u, v: read(np.c_[u, v]), *fine)
    out.shares = shares[shares >= 0]
    if out.N[:, 0].sum() < 0:
        out.sign = -1
        out.grid()
    return out


def plate(poly, place, thick, r=0.002, steps=3, h=None):
    """shapes.plate, whose face looks where `place` puts greater heights, however `place` turns the outline round. An inside-out face is
    drawn black on whatever nobody sits in, and its traced shade is that of its back."""
    v, n, f = pressed(poly, place, thick, r, steps, h)
    one = panels.big(poly)
    flat = fill(one.buffer(-r, join_style=1, quad_segs=6) if r else one, h)[0]
    k = len(flat)
    out = place(flat, np.full(k, 1e-3)) - place(flat, np.zeros(k))
    if (n[:k] * out).sum() < 0:
        n = np.vstack([-n[:k], n[k:]])
        top = (f < k).all(1)
        f = np.vstack([f[top][:, ::-1], f[~top]])
    return v, n, f


def reflector(poly, place, deep=0.010, pitch=(0.012, 0.012), along=None, bowl=0.5, flute=0.0, h=0.004):
    """What one sees through the lens of a lamp: rows of small bowls `deep` metres under it, `pitch` metres from one to the next along the lamp and across
    it, with sharp edges between them. `poly` and `place` as for `plate`: heights are over the lens. `along`: the direction of the rows, else that of
    the outline's longer side. `bowl`: how round each is, 1 for half a ball. `flute`: metres between the fine ribs that some have besides.

    Give it a finish of kind "lamp" with metal near 1 and the lamp's colour, and lay a lens of kind "glass" with "lamp": true over it: `Skin.lamp`."""
    poly = panels.big(poly)
    if along is None:
        c = A(poly.minimum_rotated_rectangle.exterior.coords)
        along = max((c[1] - c[0], c[2] - c[1]), key=np.linalg.norm)
    u = nrm(A(along, float))
    M = np.stack([u, [-u[1], u[0]]])
    flat = affinity.affine_transform(poly, [*M[0], *M[1], 0, 0])
    x0, y0, x1, y1 = flat.bounds
    # Whole bowls, a little larger or smaller than asked for.
    n = [max(1, round((b - a) / p)) for a, b, p in ((x0, x1, pitch[0]), (y0, y1, pitch[1]))]
    X, Y = np.linspace(x0, x1, n[0] + 1), np.linspace(y0, y1, n[1] + 1)
    rise = bowl * min(X[1] - X[0], Y[1] - Y[0]) / 2
    out = []
    for i in range(n[0]):
        for j in range(n[1]):
            cell = flat.intersection(sg.box(X[i], Y[j], X[i + 1], Y[j + 1]))
            for piece in getattr(cell, "geoms", [cell]):
                if piece.geom_type != "Polygon" or piece.area < (X[1] - X[0]) * (Y[1] - Y[0]) * 0.02: continue
                q, t = fill(piece, min(h, (X[1] - X[0]) / 2, (Y[1] - Y[0]) / 2))
                if len(t) == 0: continue
                e, g = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]
                used, t = np.unique(t[np.abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]) > 1e-10], return_inverse=True)
                if len(used) == 0: continue
                q, t = q[used], t.reshape(-1, 3)
                a, b = (q[:, 0] - X[i : i + 2].mean()) / (X[1] - X[0]) * 2, (q[:, 1] - Y[j : j + 2].mean()) / (Y[1] - Y[0]) * 2
                up = -deep + rise * (a * a + b * b) / 2
                if flute: up += flute * 0.18 * np.abs(np.sin(np.pi * q[:, 0] / flute))
                q = q @ M
                v = place(q, up)
                f = smoothn(v, t)
                if (f * (place(q, up + 1e-3) - v)).sum() < 0: f, t = -f, t[:, ::-1]
                out.append((v, f, t))
    return join(*out)


def tidy(poly, off=0.00025):
    """An outline without its crowds of corners: round corners from shapely have one for each tenth of a millimetre, and nothing thins those later."""
    return panels.big(poly.simplify(off))


class Skin:
    """A sheet, its flat map, and traces of photographs laid on it."""

    def __init__(s, sheet, cameras={}):
        s.S, s.F, s.cameras = sheet, panels.Flat(sheet), cameras

    def on(s, P, ext=0.0, n=200):
        return panels.on(s.S, s.F, P, n=n, ext=ext)

    def seen(s, view, pixels, left=False):
        """Where the sight lines of a photograph meet the sheet, in flat metres. `left`: the photograph shows the other side of the bike."""
        c, k = s.cameras[view], A([-1.0 if left else 1.0, 1, 1])
        return panels.lay(c.place * k, c.sight(pixels) * k, s.S, s.F)

    def loop(s, q, r=0.0):
        return panels.rnd(panels.big(sg.Polygon(q).buffer(0)), r)

    def cut(s, poly, gap=0.0035, middle=False, **k):
        """A panel with its rim drawn back for the gap, as panels.cut. `middle`: where it meets the middle plane it runs through to its twin on the
        other side without a gap."""
        if not middle: return panels.cut(s.S, s.F, poly, gap=gap, **k)
        back = gap / 2 + 0.8 * k.get("radius", 0.0025) if gap else 0.0
        q = panels.big(poly.buffer(-back, join_style="mitre", mitre_limit=3))
        edge = np.array(poly.exterior.segmentize(0.004).coords)
        on = np.abs(s.at(edge)[:, 0]) < 0.0015
        # The strip that was drawn back there is put on again.
        strips = [sg.LineString(edge[i : i + 2]).buffer(back * 1.02, cap_style="square") for i in range(len(edge) - 1) if on[i] and on[i + 1]]
        q = panels.big(shapely.unary_union([q, *strips]).intersection(poly).buffer(1e-6).buffer(-1e-6)) if strips else q
        flush = lambda p: np.abs(s.at(p)[:, 0]) < 0.0015
        return panels.panel(s.S, s.F, np.array(q.exterior.coords)[:-1], [np.array(h.coords)[:-1] for h in q.interiors], gap=0, open=flush, **k)

    def at(s, q, up=0.0):
        u, v = s.F.back(np.atleast_2d(np.asarray(q, float)))
        return s.S.eval(u, v) + s.S.frame(u, v)[2] * np.reshape(up, (-1, 1))

    def over(s, half):
        """A shape drawn on one half, and its twin across the middle, as one: for `spread`. The sheet has the middle plane at v = 0."""
        return panels.big(shapely.unary_union([half.buffer(1e-5), affinity.scale(half, 1, -1, origin=(0, 0)).buffer(1e-5)]))

    def spread(s, q, up=0.0):
        """As `at`, but the flat map goes on to the bike's other side below v = 0."""
        q = np.atleast_2d(np.asarray(q, float))
        return s.at(np.c_[q[:, 0], np.abs(q[:, 1])], up) * np.c_[np.where(q[:, 1] < 0, -1, 1), np.ones((len(q), 2))]

    def slab(s, poly, thick, sink=0.0, r=0.0015, h=0.008, steps=2):
        """`raised` for a shape that reaches over the middle."""
        return plate(tidy(poly), lambda q, z: s.spread(q, np.reshape(z, (-1, 1)) + thick - sink), thick, r, steps, h)

    def raised(s, poly, thick, sink=0.0, r=0.0015, h=0.008, steps=2):
        """A slab that follows the sheet, such as a badge or a lamp's lens: its face stands `thick - sink` above the paint."""
        return plate(tidy(poly), lambda q, z: s.at(q, np.reshape(z, (-1, 1)) + thick - sink), thick, r, steps, h)

    def lamp(s, poly, up=0.002, deep=0.010, pitch=(0.012, 0.012), rim=0.0012, middle=False, **k):
        """A lamp let into the sheet: its clear lens, which stands `up` over the paint, and the `reflector` under it. Two meshes. `middle`: it reaches over the middle."""
        lens = (s.slab if middle else s.raised)(poly, 0.0022, 0.0022 - up, min(rim, 0.0016), 0.008, 2)
        return lens, reflector(panels.big(poly.buffer(-rim)), lambda q, z: (s.spread if middle else s.at)(q, np.reshape(z, (-1, 1)) + up - 0.0022), deep, pitch, **k)


def tyre(section, aspect, rim_in, rim_w, out=0.0, OD=None, round_=0.42, around=96):
    """A motorcycle tyre from its size marking: the tread is as round as the tyre is wide, so that it can lean. `round_` is the height of the crown
    over its shoulders as a share of the section. Local frame of wheels.py: x outboard, then the plane of the wheel."""
    w, rb = section / 2000, rim_in * 0.0254 / 2
    R = OD / 2 if OD else rb + section * aspect / 100000
    crown = 2 * w * round_ * aspect / 100
    k = np.linspace(-1, 1, 25)
    tread = np.c_[R - crown * (1 - np.sqrt(np.clip(1 - (k * 0.97) ** 2, 0, 1))) * 0.98, k * w * 0.985]
    side = np.array([(rb + 0.002, rim_w / 2 - 0.003), (rb + 0.009, rim_w / 2 + 0.002), (rb + 0.016, rim_w / 2 + 0.003), (rb + (R - crown - rb) * 0.62, w * 0.965)])
    prof = np.vstack([side * [1, -1], tread, side[::-1]])
    v, n, f = wheels.orient(wheels.lathe(prof, around), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]])
    return v + [out, 0, 0], n, f


def grooves(section, aspect, rim_in, cuts, count=22, OD=None, round_=0.42, sink=0.0006, wide=0.0045, turn=1):
    """Tread cuts as thin dark strips that lie in the crown of `tyre`: each of `cuts` is a line of (share of half the width, share of one pitch)."""
    w = section / 2000
    R = OD / 2 if OD else rim_in * 0.0254 / 2 + section * aspect / 100000
    crown = 2 * w * round_ * aspect / 100
    out = []
    for i in range(count):
        for line in cuts:
            p = even(np.asarray(line, float), 7, len(line) > 2)
            d = nrm(np.gradient(p * [w, 2 * np.pi * R / count], axis=0))
            side = np.c_[-d[:, 1], d[:, 0]] * wide / 2 * np.sin(np.linspace(0.25, np.pi - 0.25, 7))[:, None]
            rows = []
            for s in (-1, 1):
                q = p * [w, 2 * np.pi * R / count] + side * s
                r = R - crown * (1 - np.sqrt(np.clip(1 - np.clip(q[:, 0] / w * 0.985, -1, 1) ** 2, 0, 1))) * 0.98 + sink
                a = turn * (q[:, 1] / R + 2 * np.pi * i / count)
                rows.append(np.c_[q[:, 0], r * np.cos(a), r * np.sin(a)])
            m = grid(np.stack(rows, 1))
            out.append(m if (m[1][:, 1:] * m[0][:, 1:]).sum() > 0 else (m[0], -m[1], m[2][:, ::-1]))
    return join(*out)


def tube(P, r, n=10, steps=None, caps=True, up=None):
    """A round bar through a few places, of one radius or one for each."""
    P = np.asarray(P, float)
    if steps:
        s = arc(P)
        r = np.interp(np.linspace(0, s[-1], steps), s, np.broadcast_to(r, len(P)))
        P = even(P, steps)
    r = np.broadcast_to(r, len(P))
    way = nrm(P[-1] - P[0])
    up = up if up is not None else ((0, 1, 0) if abs(way[1]) < 0.9 else (0, 0, 1))
    return bar(P, oval(1, 1, n)[None] * r[:, None, None], up=up, caps=caps)


def spring(a, b, turns, radius, wire, n=16, sides=5):
    """A coil spring from a to b."""
    a, b = A(a, float), A(b, float)
    d = nrm(b - a)
    s = nrm(np.cross(d, [1, 0, 0] if abs(d[0]) < 0.8 else [0, 0, 1]))
    u = np.cross(d, s)
    t = np.linspace(0, 1, int(turns * n) + 1)
    w = 2 * np.pi * turns * t
    P = a + (b - a) * t[:, None] + radius * (np.cos(w)[:, None] * s + np.sin(w)[:, None] * u)
    return bar(P, oval(wire, wire, sides), up=tuple(d))


def bar(P, section, up=(0, 1, 0), caps=True):
    """`shapes.tube` whose sides and ends both have their outside out: a section, or one for each place, along a line."""
    P = np.asarray(P, float)
    v, n, f = swept(P, section, up=up, caps=False)
    k = len(v) // len(P)
    rows = v.reshape(len(P), k, 3)
    if ((v - np.repeat(rows.mean(1), k, 0)) * n).sum() < 0: n = -n
    if (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * n[f].sum(1)).sum() < 0: f = f[:, ::-1]
    parts = [(v, n, f)]
    for ring, beside in ((rows[0], rows[1]), (rows[-1], rows[-2])) if caps else ():
        c = ring.mean(0)
        way = nrm(c - beside.mean(0))
        q = np.vstack([c, ring])
        t = np.c_[np.zeros(k, int), 1 + np.arange(k), 1 + (np.arange(k) + 1) % k]
        turn = np.cross(q[t[:, 1]] - c, q[t[:, 2]] - c).sum(0) @ way
        parts.append((q, np.tile(way, (k + 1, 1)), t if turn > 0 else t[:, ::-1]))
    return join(*parts)


def lathe(a, b, prof, n=20):
    """A profile of (along from a in metres, radius) turned round the line from a to b."""
    a, d = A(a, float), nrm(A(b, float) - A(a, float))
    s = nrm(np.cross(d, [0, 1, 0] if abs(d[1]) < 0.8 else [0, 0, 1]))
    u = np.cross(d, s)
    prof = np.asarray(prof, float)
    v, m, f = wheels.lathe(np.c_[prof[:, 1], prof[:, 0]], n)
    M = np.stack([d, s, u])
    v, m = v @ M + a, m @ M
    # Outside is where the profile, read along the line, has its left hand.
    q = v - a
    out = q - (q @ d)[:, None] * d
    if (m * out).sum() < 0: m = -m
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return v, m, f if (g * m[f[:, 0]]).sum() > 0 else f[:, ::-1]


LETTERS = {  # strokes in a box one high; the second number of each is its width
    "V": ([[(0, 1), (.42, 0), (.84, 1)]], .84), "I": ([[(0, 0), (0, 1)]], .0), "N": ([[(0, 0), (0, 1), (.72, 0), (.72, 1)]], .72), "F": ([[(0, 0), (0, 1), (.62, 1)], [(0, .5), (.55, .5)]], .62),
    "A": ([[(0, 0), (.42, 1), (.84, 0)], [(.17, .32), (.67, .32)]], .84), "S": ([[(.66, .86), (.52, 1), (.14, 1), (0, .86), (0, .64), (.12, .52), (.54, .48), (.66, .36), (.66, .14), (.52, 0), (.14, 0), (0, .14)]], .66), "T": ([[(0, 1), (.7, 1)], [(.35, 1), (.35, 0)]], .7)}


def word(text, high, gap=0.45, stroke=0.17):
    """A word in plain strokes, its middle at (0, 0): one polygon for each letter."""
    out, x = [], 0.0
    for c in text:
        lines, wide = LETTERS[c]
        out.append(shapely.unary_union([sg.LineString(A(l, float) + [x, -.5]).buffer(stroke / 2, cap_style="flat", join_style="mitre") for l in lines]))
        x += wide + gap
    return [affinity.scale(affinity.translate(p, -(x - gap) / 2, 0), high, high, origin=(0, 0)) for p in out]


def bolt(at, way, r=0.006, high=0.004, sides=6):
    """The head of a bolt, `way` pointing out."""
    at, way = A(at, float), nrm(A(way, float))
    return lathe(at, at + way, [(-0.002, r), (high * 0.8, r), (high, r * 0.85), (high, 0.0001)], sides)


# -------------------------------------------------------------------------------------------------- shapes that melt into each other
def ball(at, size):
    """Distance to an ellipsoid with half axes `size`, near enough for `melt`."""
    at, size = A(at, float), np.broadcast_to(np.asarray(size, float), 3)

    def f(p):
        q = (p - at) / size
        a, b = np.linalg.norm(q, axis=-1), np.linalg.norm(q / size, axis=-1)
        return a * (a - 1) / np.maximum(b, 1e-9)

    return f


def limb(P, sections, power=2.6, up=(0, 1, 0)):
    """Distance to a limb along places P with a section (half as broad, half as high) at each, `power` above 2 for squarer ones."""
    P, sec = np.asarray(P, float), np.asarray(sections, float)
    s = arc(P)
    t = np.linspace(0, s[-1], 40)
    C, S = PchipInterpolator(s, P)(t), PchipInterpolator(s, sec)(t)
    d, x, y = frames(C, up)
    from scipy.spatial import cKDTree
    tree = cKDTree(C)

    def f(p):
        q = p.reshape(-1, 3)
        _, i = tree.query(q)
        j = np.clip(i + np.where(((q - C[i]) * d[i]).sum(1) > 0, 1, -1), 0, len(C) - 1)
        w = np.clip(((q - C[i]) * (C[j] - C[i])).sum(1) / np.maximum(((C[j] - C[i]) ** 2).sum(1), 1e-12), 0, 1)[:, None]
        c, h = lerp(C[i], C[j], w), lerp(S[i], S[j], w)
        r = q - c
        a, b, e = (r * lerp(x[i], x[j], w)).sum(1), (r * lerp(y[i], y[j], w)).sum(1), np.abs((r * d[i]).sum(1))
        k = (np.abs(a / h[:, 0]) ** power + np.abs(b / h[:, 1]) ** power) ** (1 / power)
        side = (k - 1) * h.min(1)
        # Past an end only the way back to it.
        beyond = np.where((i == 0) | (i == len(C) - 1), np.where(w[:, 0] <= 0, e, 0), 0)
        return np.where(beyond > 0, np.hypot(np.maximum(side, 0), beyond) + np.minimum(side, 0) * 0, side).reshape(p.shape[:-1])

    return f


def melt(fields, soft):
    """One field from several. They flow together over about `soft` metres."""
    def f(p):
        d = np.stack([g(p) for g in fields])
        m = d.min(0)
        return m - soft * np.log(np.exp(-(d - m) / soft).sum(0))

    return f


def skinned(field, low, high, cell=0.004, half=True):
    """The surface where a field is 0, as a mesh with the field's own directions. With `half` only x >= 0 is worked out and its twin added."""
    low, high = A(low, float), A(high, float)
    if half: low[0] = -cell / 2 * 1.0
    n = np.ceil((high - low) / cell).astype(int) + 1
    ax = [low[i] + cell * np.arange(n[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
    F = np.concatenate([field(G[i : i + 16]) for i in range(0, len(G), 16)])
    # Surface nets: a corner in each cell that the surface passes, at the middle of where it cuts the cell's edges.
    c = np.stack([F[i : n[0] - 1 + i, j : n[1] - 1 + j, k : n[2] - 1 + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    cut = (c.min(0) < 0) & (c.max(0) >= 0)
    ids = np.full(cut.shape, -1)
    ids[cut] = np.arange(cut.sum())
    where = np.argwhere(cut)
    corner = A([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    val = c[:, cut]
    total, count = np.zeros((len(where), 3)), np.zeros(len(where))
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(corner[a] - corner[b]).sum() != 1: continue
            on = (val[a] < 0) != (val[b] < 0)
            t = np.where(on, val[a] / np.where(on, val[a] - val[b], 1), 0)[:, None]
            total += np.where(on[:, None], lerp(corner[a], corner[b], t), 0)
            count += on
    V = low + (where + total / count[:, None]) * cell
    T = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        f0, f1 = np.moveaxis(F, a, 0)[:-1], np.moveaxis(F, a, 0)[1:]
        change = np.argwhere((f0 < 0) != (f1 < 0))
        inv = np.argsort([a] + [q for q in range(3) if q != a])
        p = change[:, inv]
        p = p[(p[:, b] > 0) & (p[:, d] > 0) & (p[:, b] < n[b] - 1) & (p[:, d] < n[d] - 1)]
        e = np.eye(3, dtype=int)
        q = [ids[tuple((p - e[b] * i - e[d] * j).T)] for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
        T += [np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]
    T = np.vstack(T)
    T = T[(T >= 0).all(1)]
    # Onto the surface, and its direction.
    e = cell * 0.2
    slope = lambda P: np.stack([field(P + d) - field(P - d) for d in np.eye(3) * e], 1) / (2 * e)
    for _ in range(2):
        g = slope(V)
        V = V - np.clip(field(V)[:, None] / np.maximum((g**2).sum(1, keepdims=True), 1e-6), -cell, cell) * g
    N = nrm(slope(V))
    g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    T = np.where(((g * N[T[:, 0]]).sum(1) < 0)[:, None], T[:, ::-1], T)
    if not half: return V, N, T
    mid = np.abs(V[:, 0]) < cell * 0.75
    V[mid, 0] = 0
    N[mid, 0] = 0
    k = A([-1, 1, 1])
    return join((V, nrm(N), T), (V * k, nrm(N) * k, T[:, ::-1]))


def parts_by(mesh, *rules):
    """Share a mesh out: each rule takes, of what is left, the triangles whose middles it says yes to. The last list is the rest."""
    v, n, f = mesh
    mid, left, out = v[f].mean(1), np.ones(len(f), bool), []
    for r in rules:
        k = left & r(mid)
        out.append((v, n, f[k]))
        left &= ~k
    return out + [(v, n, f[left])]


# -------------------------------------------------------------------------------------------------- wire wheels, pipes and pegs of a motorcycle
def laced(hub, rim, half, count=36, cross=2, wire=0.0013, nipple=(0.0032, 0.014), sides=5, shift=0.004):
    """The spokes of a wire wheel: (wires, nipples), in the frame of `tyre`, x outboard.

    `hub`: radius of the circle of holes, `half`: how far each flange lies from the middle, one number or (right, left). `rim`: radius where the spokes end.
    Half of `count` leave each flange, every other one leaning forwards, and each meets the rim `cross` flange holes further on. All ends at the rim are evenly apart.
    `shift`: spokes pass each other, those with their heads inside that much further out than the others."""
    n = count // 2
    if n % 2: raise ValueError("a flange holds pairs of spokes that lean to either side: count has to be a multiple of 4")
    step = 2 * np.pi / n
    wires, ends = [], []
    for s, h in zip((1, -1), np.broadcast_to(half, 2)):
        for i in range(n):
            a = i * step + (step / 2 if s < 0 else 0)
            lean = 1 if i % 2 else -1
            b = a + lean * cross * step
            p = A([s * (h + (shift if i % 2 else 0)), hub * np.cos(a), hub * np.sin(a)])
            q = A([s * 0.002, rim * np.cos(b), rim * np.sin(b)])
            wires.append(tube([p, q], wire, sides))
            way = nrm(p - q)
            ends.append(tube([q - way * nipple[1] * 0.2, q + way * nipple[1]], nipple[0], sides))
    return join(*wires), join(*ends)


def guard(P, sections, turn, out=0.004, thick=0.0015, up=(0, 1, 0), edge=0.0, n=20, share=(0.0, 1.0), steps=40):
    """A shield that lies on part of a pipe or silencer. `P` and `sections` as for `bar`, [k, 2] each; `turn` = (from, to), the directions it covers, in radians from the
    section's first axis to its second, or two such pairs for its start and its end. It stands `out` metres off and its long edges bend back by `edge`."""
    P, sec = np.asarray(P, float), np.asarray(sections, float)
    if sec.ndim == 2: sec = np.repeat(sec[None], len(P), 0)
    s = arc(P) / arc(P)[-1]
    t = np.linspace(*share, steps)
    C = np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1)
    _, x, y = frames(C, up)
    ring = np.linspace(0, 2 * np.pi, sec.shape[1], endpoint=False)
    turn = np.asarray(turn, float)
    turn = np.repeat(turn[None], 2, 0) if turn.ndim == 1 else turn
    rows = []
    for i, k in enumerate(t):
        q = np.stack([[np.interp(k, s, sec[:, j, a]) for j in range(sec.shape[1])] for a in (0, 1)], 1)
        a = np.linspace(*lerp(turn[0], turn[1], (k - share[0]) / max(share[1] - share[0], 1e-9)), n)
        # The section seen by direction: where a ray at each angle leaves it.
        w = np.unwrap(np.arctan2(q[:, 1], q[:, 0]))
        o = np.argsort(np.mod(w, 2 * np.pi))
        r = np.interp(np.mod(a, 2 * np.pi), np.r_[np.mod(w[o], 2 * np.pi) - 2 * np.pi, np.mod(w[o], 2 * np.pi), np.mod(w[o], 2 * np.pi) + 2 * np.pi], np.tile(np.linalg.norm(q[o], axis=1), 3))
        r = r + out - edge * np.clip(1 - np.minimum(a - a.min(), a.max() - a) / 0.22, 0, 1) ** 2
        rows.append(C[i] + (r * np.cos(a))[:, None] * x[i] + (r * np.sin(a))[:, None] * y[i])
    face = np.stack(rows)
    v, m, f = grid(face)
    middle = np.repeat(C, n, 0)
    if ((v - middle) * m).sum() < 0: m = -m
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = np.where(((g * m[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f)
    # Its back and the rim between, so that it is a sheet of metal and not a film.
    k = len(v)
    at = np.arange(k).reshape(len(t), n)
    loop = np.r_[at[0], at[1:, -1], at[-1, -2::-1], at[-2:0:-1, 0]]
    a, b = loop, np.roll(loop, -1)
    back = v - m * thick
    side = nrm(np.cross(v[b] - v[a], m[a]))
    if ((v[a] - v.mean(0)) * side).sum() < 0: side = -side
    j = len(loop)
    q = np.vstack([v[a], back[a]])
    e = np.arange(j)
    w = np.vstack([np.c_[e, (e + 1) % j, (e + 1) % j + j], np.c_[e, (e + 1) % j + j, e + j]])
    g = np.cross(q[w[:, 1]] - q[w[:, 0]], q[w[:, 2]] - q[w[:, 0]])
    w = np.where(((g * np.vstack([side, side])[w[:, 0]]).sum(1) < 0)[:, None], w[:, ::-1], w)
    return join((v, m, f), (back, -m, f[:, ::-1]), (q, np.vstack([side, side]), w))


def ribbed(a, b, wide, high, ribs=9, deep=0.0018, up=(0, 1, 0), power=3.0, n=14):
    """The rubber of a footrest or a pedal from a to b: a bar with ribs round it, its ends a little smaller. `wide` and `high` are half its section."""
    a, b = A(a, float), A(b, float)
    t = np.linspace(0, 1, ribs * 4 + 1)
    r = 1 - np.where(np.arange(len(t)) % 4 < 2, 0, deep / min(wide, high))
    r = r * np.interp(t, [0, 0.03, 0.97, 1], [0.86, 1, 1, 0.86])
    return bar(a + (b - a) * t[:, None], np.stack([oval(wide * k, high * k, n, power) for k in r]), up=up)


def turned(prof, n=96):
    """A closed section of (radius, x) turned round the axle, in the frame of `tyre`: rims, hubs. Each of its edges by itself, so that corners stay sharp."""
    prof = A(prof, float)
    prof = prof if panels.area(prof) > 0 else prof[::-1]
    q = np.vstack([prof, prof[:1]])
    d = nrm(np.diff(q, axis=0))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    e, e1 = np.arange(n), (np.arange(n) + 1) % n
    v, m, f = [], [], []
    for i in range(len(d)):
        b = 2 * i * n
        for r, x in q[i : i + 2]:
            v.append(np.c_[np.full(n, x), r * np.cos(a), r * np.sin(a)])
            m.append(np.c_[np.full(n, -d[i, 0]), d[i, 1] * np.cos(a), d[i, 1] * np.sin(a)])
        f.append(np.vstack([np.c_[b + e, b + e1, b + n + e1], np.c_[b + e, b + n + e1, b + n + e]]))
    v, m, f = np.vstack(v), np.vstack(m), np.vstack(f)
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return v, m, np.where(((g * m[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f)


def brake_disc(outer, inner, holes=36, thick=0.004, arms=5, radius=0.0034):
    """A drilled brake disc, its face at x = 0 and looking to +x, in the frame of `tyre`: (disc, the dark holes on both sides, bolts). The holes are dots, not holes: nobody sees through them."""
    ring = sg.Point(0, 0).buffer(outer, 72).difference(sg.Point(0, 0).buffer(inner, 40))
    ring = ring.difference(shapely.unary_union([sg.Point((inner + .013) * np.cos(t), (inner + .013) * np.sin(t)).buffer(.0100, 8) for t in np.linspace(0, 2 * np.pi, arms, endpoint=False) + .3])).simplify(.0002)
    at = lambda x: (lambda q, h: np.c_[x + np.reshape(h, -1), q[:, 0], q[:, 1]])
    dots, bolts = [], []
    for k in range(holes):
        t = 2 * np.pi * k / holes
        c = A([np.cos(t), np.sin(t)]) * outer * (.94, .83, .72)[k % 3]
        for s in (1, -1):
            v, n, f = pressed(sg.Point(*c).buffer(radius, 3), lambda q, h: np.c_[np.full(len(q), .0005 if s > 0 else -thick - .0005), q], 1e-5, 0, 1)
            top = (np.abs(v[f][:, :, 0] - v[0, 0]) < 1e-9).all(1)
            n, f = np.tile([s, 0.0, 0.0], (len(v), 1)), f[top]
            g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 0] * s
            dots.append((v, n, np.where((g < 0)[:, None], f[:, ::-1], f)))
    for k in range(arms):
        t = 2 * np.pi * k / arms + .93
        bolts.append(bolt([.0005, np.cos(t) * (inner + .012), np.sin(t) * (inner + .012)], [1, 0, 0], .0065, .005))
    # A plate has no back of its own.
    back = plate(ring, lambda q, h: np.c_[-thick - np.reshape(h, -1), q[:, 0], q[:, 1]], 1e-5, 0, 1)
    return join(plate(ring, at(0.0), thick, .0005, 1), back), join(*dots), join(*bolts)
