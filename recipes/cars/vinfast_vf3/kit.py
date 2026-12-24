"""What every step of this car shares: where things are, the heap of finished meshes, sheets from tables, and laying traces on them."""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ATUM = HERE.parents[2]
sys.path[:0] = [str(ATUM / "tools"), str(HERE / "measure")]
import numpy as np
import shapely.geometry as sg
from shapely import affinity
from scipy.interpolate import PchipInterpolator
from vehicles import panels
from vehicles.shapes import tube as _tube
from vehicles.sheet import Sheet, resample
A = np.array
MEASURED = HERE / "measured"
WORK = Path(os.environ.get("WORK", "."))
AXLE, TYRE, WIDE = 2.075 / 2, .4064 + 2 * .175 * .75, 1.679  # wheelbase, 175/75 R16, width without mirrors
measured = lambda n: json.loads((MEASURED / (n + ".json")).read_text())
LINES = {k: A(r["at"]) for k, r in measured("lines").items()}

def fair(p):
    """Places in the hand-written tables, whose widths were read before two real number plates fixed the scale across the car: the nose was right, the tail 5.5 % too wide."""
    p = A(p, float); p[..., 0] *= np.interp(p[..., 2], [-1.5, -1.3, -.6, 0, .65, 1.35, 1.6], [.998, .995, .981, .970, .958, .948, .945]); return p

class Heap(dict):
    """{(part, finish): [mesh, ...]}. Build the right side, `put` makes the left (mirror: True both, False as it is, "left" the left alone)."""
    def put(s, part, finish, *meshes, mirror=True):
        other = lambda n: n[:-1] + "l" if n.endswith(("-fr", "-rr", "-r")) else n
        for m in meshes:
            v, n, f = (np.asarray(q) for q in m[:3])
            if mirror != "left": s.setdefault((part, finish), []).append((v, n, f))
            if mirror in (True, "left"): s.setdefault((other(part), other(finish)), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))

def lofted(rows, bu, bv, inside, nu=260, nv=90, warp=fair):
    """A sheet through a table of places [row][station]. u runs along a row, v across the rows, both 0 to 1 by length. bu, bv: knots, as places in the table."""
    T = warp(rows) if warp else A(rows, float); step = lambda a: np.r_[0, np.cumsum(a)] / a.sum()
    s, t = step(np.linalg.norm(np.diff(T, axis=1), axis=2).mean(0)), step(np.linalg.norm(np.diff(T, axis=0), axis=2).mean(1))
    fine = np.linspace(0, 1, 120); along = PchipInterpolator(s, T, axis=1)
    from scipy.interpolate import RegularGridInterpolator
    G = RegularGridInterpolator((fine, np.linspace(0, 1, 400)), PchipInterpolator(t, along(np.linspace(0, 1, 400)), axis=0)(fine))
    S = Sheet(np.interp(bu, np.arange(len(s)), s), np.interp(bv, np.arange(len(t)), t), lambda u, v: G(np.c_[np.clip(v, 0, 1), np.clip(u, 0, 1)]), nu, nv)
    if ((S.P - A(inside, float)) * S.N).sum(1).mean() < 0: S.sign = -S.sign; S.grid()
    return S

class Skin:
    """A sheet with its flat map, and traces laid on it."""
    ends = None  # (x, z, z): where lines are looked at from straight ahead or behind
    def __init__(s, sheet): s.S = sheet; s.F = panels.Flat(sheet)
    @property
    def size(s): return s.F.pu[-1], s.F.pv[-1]
    def lay(s, view, pixels, flip=False):
        """A trace of a photograph where its sight lines meet the sheet. flip: the picture shows the left side."""
        from cams import load
        global _K
        try: _K
        except NameError: _K = load()
        c = _K[view]; m = A([-1, 1, 1]) if flip else 1
        return s.beam(c.place * m, c.sight(A(pixels, float)) * m)
    def beam(s, o, d):
        """Where rays first meet the sheet: panels.lay for many at once."""
        S = s.S; d = np.atleast_2d(A(d, float)); d = d / np.linalg.norm(d, axis=1)[:, None]; o = np.broadcast_to(A(o, float), d.shape); i = np.empty(len(d), int)
        for r in range(len(d)):
            w = S.P - o[r]; t = w @ d[r]; e = np.linalg.norm(w - t[:, None] * d[r], axis=1) + np.where((S.N @ d[r]) < 0, 0, 9); k = np.nonzero(e < e.min() + .03)[0]; i[r] = k[np.argmin(t[k] + e[k] * 20)]
        u, v = S.U[i].copy(), S.V[i].copy()
        for _ in range(10):
            X = S.eval(u, v); a, b, _n = S.frame(u, v); x = np.linalg.solve(np.stack([a, b, -d], 2) + np.eye(3) * 1e-9, (o - X)[..., None])[..., 0]
            u = np.clip(u + np.clip(x[:, 0], -.1, .1), S.tu[0], S.tu[-1]); v = np.clip(v + np.clip(x[:, 1], -.1, .1), S.tv[0], S.tv[-1])
        return s.F.to(u, v)
    def on(s, P, ext=0., n=200):
        """A line laid onto the sheet. A plain list is a hand-written one, an array is measured."""
        P = fair(P) if isinstance(P, list) else A(P, float)
        if not s.ends: return panels.on(s.S, s.F, P, n, ext)
        # Lines across the nose and the tail are sharp in height but soft in depth: they go straight in along the car, not to the nearest place.
        P = resample(P, n); q = s.F.to(*s.S.foot(P)[:2]); m = (P[:, 0] < s.ends[0]) & ((P[:, 2] < s.ends[1]) | (P[:, 2] > s.ends[2]))
        for way in (1, -1):
            i = np.nonzero(m & (P[:, 2] * way < 0))[0]
            if len(i): q[i] = s.beam(np.c_[np.maximum(P[i, 0], 1e-4), P[i, 1], np.full(len(i), -9. * way)], np.tile([0., 0, way], (len(i), 1)))
        if ext:
            a, b = q[0] - q[max(4, n // 20)], q[-1] - q[-1 - max(4, n // 20)]; q = np.vstack([q[0] + a / np.linalg.norm(a) * ext, q, q[-1] + b / np.linalg.norm(b) * ext])
        return q
    def at(s, q, inset=0.):
        u, v = s.F.back(np.atleast_2d(q)); return s.S.eval(u, v) - s.S.frame(u, v)[2] * np.reshape(inset, (-1, 1))
    def normal(s, q): return s.S.frame(*s.F.back(np.atleast_2d(q)))[2]
    def shrunk(s, poly, d):
        """Drawn back by d, but not from the car's centre plane."""
        for ax, c in s.F.sym: poly = poly.union(affinity.scale(poly, *((-1, 1) if ax == 0 else (1, -1)), origin=(c, 0) if ax == 0 else (0, c)).buffer(1e-5))
        return poly.buffer(-d, join_style=2).buffer(.002).buffer(-.002).intersection(s.box())
    def cut(s, poly, **k): return panels.cut(s.S, s.F, poly, **k)
    def box(s, grow=0.): return sg.box(-grow, -grow, s.size[0] + grow, s.size[1] + grow)

def tidy(p, r=0.):
    p = p.buffer(0); return panels.rnd(panels.big(p), r)

def outward(m):
    """A closed mesh with its outside out, by the sign of its volume."""
    v, n, f = m[:3]; p = v - v.mean(0)
    if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) < 0: f = f[:, ::-1]
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return (v, n, f) if np.einsum("ij,ij->", g, n[f[:, 0]]) > 0 else (v, -n, f)
tube = lambda *a, **k: outward(_tube(*a, **k))
