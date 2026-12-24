"""What the inside of any car needs, one small part at a time: slabs, tubes, belts, buckles, sewn cushions, rows of places across the car, and the last
step into cabin.glb.bin. Whole seats are in seats.py, floor, pillars, headliner, boot and door cards in linings.py; both are made of these parts.

A `heap` is the recipe's {(part, finish): [(v, n, f), ...]} with put(part, finish, *meshes, mirror=True). Metres, x right,
y up, -z forward. Places come from the recipe; nothing here knows a car."""

import json
import os
import shutil
import struct
from pathlib import Path

import numpy as np
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely import affinity

from . import pack, shapes
from .shapes import A, arc, ease, even, grid, lerp, nrm, oval, stitches
from .tuck import Skin
from .upholstery import Cover

SCANS = Path(__file__).resolve().parents[2] / "assets/cars/model_y/scans"


def rounded(w, h, r):
    """A rectangle round 0 with round corners."""
    return sg.box(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r).buffer(r, quad_segs=8)


def at_z(line, z):
    """The place on a line at a given z."""
    p = A(line, float)
    p = p[np.argsort(p[:, 2])]
    return np.stack([np.interp(z, p[:, 2], p[:, k]) for k in range(3)], -1)


def outward(m):
    """A closed mesh with its outside out, by the sign of its volume."""
    v, n, f = m[:3]
    p = v - v.mean(0)
    if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) < 0:
        f = f[:, ::-1]
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return (v, n if np.einsum("ij,ij->", g, n[f[:, 0]]) >= 0 else -n, f)


def tube(*a, **k):
    return outward(shapes.tube(*a, **k))


def plate(poly, place, *a, **k):
    """shapes.plate for a `place` of either hand: a mirrored one would turn the walls inside out."""
    big = max(poly.geoms, key=lambda g: g.area) if hasattr(poly, "geoms") else poly
    c, e, z = A(big.representative_point().coords), 1e-4, np.zeros(1)
    o = place(c, z)[0]
    if np.cross(place(c + [e, 0], z)[0] - o, place(c + [0, e], z)[0] - o) @ (place(c, z + e)[0] - o) < 0:
        return shapes.plate(affinity.scale(big, -1, 1, origin=(0, 0)), lambda p, h: place(p * [-1, 1], h), *a, **k)
    return shapes.plate(big, place, *a, **k)


def plane(c, normal, up=(0, 1, 0)):
    """place(p, h) on a plane through c, x to the right of whoever looks at it, and its three directions."""
    c, n = A(c, float), nrm(A(normal, float))
    x = nrm(np.cross(A(up, float), n))
    y = np.cross(n, x)
    return (lambda p, h: c + p[:, :1] * x + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * n), x, y, n


def slab(heap, part, finish, c, x, y, poly, thick, r, h=None, mirror=False):
    """A rounded block standing on a place: x and y across it, its top towards x cross y."""
    c, x = A(c, float), nrm(A(x, float))
    y = nrm(A(y, float) - x * (A(y, float) @ x))
    n = np.cross(x, y)
    heap.put(part, finish, plate(poly, lambda p, q: c + p[:, :1] * x + p[:, 1:2] * y + np.reshape(q, (-1, 1)) * n, thick, r, 3, h=h), mirror=mirror)


def strap(heap, P, N, w=0.047, th=0.0012, part="cabin", mirror=True, finish="in-webbing"):
    """Webbing along P that faces N."""
    P = even(P, max(30, int(arc(A(P, float))[-1] / 0.012)))
    N = A(N, float)
    k = np.linspace(0, 1, len(P))
    N = nrm(np.stack([np.interp(k, np.linspace(0, 1, len(N)), N[:, i]) for i in range(3)], 1))
    s = nrm(np.cross(nrm(np.gradient(P, axis=0)), N))
    u = np.cross(s, nrm(np.gradient(P, axis=0)))
    sec = A([(-w / 2, 0), (-w / 2 + 0.001, th), (-w / 6, th * 0.75), (w / 6, th * 0.75), (w / 2 - 0.001, th), (w / 2, 0), (w / 2 - 0.001, -th), (-w / 2 + 0.001, -th)])
    v, n, f = grid(P[:, None] + sec[None, :, :1] * s[:, None] + sec[None, :, 1:] * u[:, None], True, True)
    if ((v - np.repeat(P, len(sec), 0)) * n).sum() < 0:
        n, f = -n, f[:, ::-1]
    heap.put(part, finish, (v, n, f), mirror=mirror)


def buckle(heap, o, along, toward, L=0.075):
    """A belt's lock that stands at o."""
    y = nrm(A(along, float))
    n = nrm(A(toward, float) - y * (A(toward, float) @ y))
    x = np.cross(y, n)
    P = lambda k: lambda p, h: A(o) + p[:, :1] * x + p[:, 1:2] * y + (np.reshape(h, (-1, 1)) + k) * n
    heap.put("cabin", "in-low", plate(sg.box(-0.0195, 0, 0.0195, L).buffer(0.0035), P(0.009), 0.018, 0.004, 3), mirror=False)
    heap.put("cabin", "in-red", plate(sg.box(-0.015, L - 0.022, 0.015, L - 0.002).buffer(0.002), P(0.0115), 0.004, 0.0015, 3), mirror=False)


def across(knots, x):
    """A line across the car from a few places [(x, y, z), ...] in rising x, at every x."""
    k = A(knots, float)
    return np.c_[x, PchipInterpolator(k[:, 0], k[:, 1:])(np.clip(x, k[0, 0], k[-1, 0]))]


# ---------------------------------------------------------------- sewn cushions


def table(rows):
    """{first column: the others}, smoothly between the rows."""
    R = A(rows, float)
    f = PchipInterpolator(R[:, 0], R[:, 1:], axis=0)
    return lambda q: f(np.clip(q, R[0, 0], R[-1, 0])).T


def section(s, flat, rise, r, dish=0.0, wall=1.0):
    """Across a cushion: flat, up a bolster `rise` high that starts at `flat`, over its round shoulder and down its side."""
    a = np.abs(s)
    top = flat + 0.055
    y = rise * ease(np.clip((a - flat + 0.045) / 0.10, 0, 1)) - dish * np.clip(1 - (a / np.maximum(flat, 0.05)) ** 2, 0, 1)
    th = np.clip((a - top) / r, 0, np.pi / 2)
    y = y - r * (1 - np.cos(th)) - np.maximum(a - top - r * np.pi / 2, 0) * wall
    return (np.minimum(a, top) + r * np.sin(th)) * np.sign(s), y


def profile(P):
    """at(length) -> place and direction, and the lengths of the given places."""
    P = A(P, float)
    t = arc(P)
    f = PchipInterpolator(t, P)
    d = f.derivative()

    def at(q):
        g = nrm(d(q))
        return f(q), np.c_[-g[:, 1], g[:, 0]]

    return at, t


def cushion(P, half, flat, rise, r, dish, sign, drop=None, wall=((0, 1), (9, 1))):
    """A cover over a profile of (forward, up): place(p) with p = (across, along). The tables run along the profile."""
    at, t = profile(P)
    H, Fl, Ri, Ra, Di, Wa = (table(q) for q in (half, flat, rise, r, dish, wall))

    def place(p):
        q = np.clip(p[:, 1], 0, t[-1])
        c, n = at(q)
        x, y = section(p[:, 0], np.minimum(Fl(q)[0], H(q)[0] - 0.055 - Ra(q)[0]), Ri(q)[0], Ra(q)[0], Di(q)[0], Wa(q)[0])
        low = 0 if drop is None else drop(x, q)
        return np.c_[x, c[:, 1] - low + sign * n[:, 1] * y, -(c[:, 0] + sign * n[:, 0] * y)]

    return place, t


class Seat:
    """Sewn pieces by finish."""

    def __init__(s, thread="in-thread"):
        s.out, s.thread = {}, thread

    def put(s, finish, *M):
        """Meshes with their places in the pattern, for a hide that is punched; those without get zeros."""
        s.out.setdefault(finish, []).extend(m if len(m) == 4 else (*m, np.zeros((len(m[0]), 2))) for m in M if m is not None)

    def dress(s, outline, place, seams, toward, middle, finish, puff=0.0055, width=0.020, h=0.0090):
        """finish: a function of a place in the pattern."""
        c = Cover(outline, place, seams, puff, width, 0.0028, h).face(A([middle], float), toward)
        for q in c.panels():
            p = q.representative_point()
            s.put(finish(p.x, p.y), c.mesh(q))
        if any(q.get("twin") for q in seams):
            s.put(s.thread, c.thread())
        return c


def thread(line, normal, n=300, **k):
    return stitches(even(line, n), np.tile(nrm(A(normal, float)), (n, 1)), **k)


# ---------------------------------------------------------------- the files


def inside(colour, rough, scan=None, size=0.3, relief=0.0, fleck=0.0, metal=0.0, **k):
    return dict(kind="inside", pigment=colour, rough=rough, metal=metal, **(dict(scan=scan, scan_size=size, relief=relief, fleck=fleck) if scan else {}), **k)


def _to_origin(b, part, o):
    """The packed file with one part's places counted from o."""
    size = struct.unpack("<I", b[12:16])[0]
    J, data = json.loads(b[20 : 20 + size]), bytearray(b[28 + size :])
    for node in J["nodes"]:
        if node["name"].split("_")[0] == part:
            a = J["accessors"][J["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
            w = J["bufferViews"][a["bufferView"]]
            i = w["byteOffset"]
            v = np.frombuffer(bytes(data[i : i + w["byteLength"]]), "<f4").reshape(-1, 3) - A(o, np.float32)
            data[i : i + w["byteLength"]] = v.astype("<f4").tobytes()
            a.update(min=v.min(0).tolist(), max=v.max(0).tolist())
    j = json.dumps(J, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(data), b"BIN\0") + bytes(data)


def write(heap, body, finishes, seats, glass, folder, work, error={}, usual=0.00025, crisp=(), free=("steer", "seat"), samples=112, fast=False, kept=False, middle=(0, 0.85, 0), mapped=(), close={}, behind=0.007):
    """cabin.glb.bin and scans/ in `folder`.

    body: the outside's heap. What is modelled inside is held behind its paint and glass, and lit through that glass.
    glass: {finish: share of light}. seats: the places of the front seats; the first stands in the heap in the car's own frame.
    free: parts and finishes that need not be held in, such as a lining that was cut from the glass's own sheet. crisp: finishes that keep their edges. close: small parts of the outside, in the body's own finishes, that only somebody beside the player's own car sees, such as
    letters on a tyre; they are not held in. behind: how far inner parts keep behind the paint, more where the body has boards behind its
    gaps. mapped: finishes with punched holes, which need their
    places in the pattern. fast: no traced light, to look at shapes. Returns the triangles of each node."""
    work, folder = Path(work), Path(folder)
    if fast:
        np.savez(work / "bake-none-open.npz", none=np.zeros(1))
    skin = Skin([(np.asarray(m[0], float), np.asarray(m[1], float), m[2], 0.005 if f in glass else behind) for (p, f), ms in body.items() if p.split("-")[0] in ("body", "door") and f in ("paint", *glass) for m in ms], 0.006, middle)
    for k, ms in heap.items():
        if k[0] in free or k[1] in free:
            continue
        for i, (v, *r) in enumerate(ms):
            q, h = skin.tuck(np.asarray(v, float))
            ms[i] = (q, *r)
            if h > 0.012:
                print("tucked", k, round(float(h), 3), q[np.linalg.norm(q - v, axis=1).argmax()].round(2))
    heap = {k: list(ms) for k, ms in heap.items()}
    for k, ms in close.items():
        heap.setdefault(k, []).extend(ms)
    lin = lambda h: [((q / 255 + 0.055) / 1.055) ** 2.4 if q > 10 else q / 255 / 12.92 for q in (int(h[i : i + 2], 16) for i in (1, 3, 5))]
    colour = {k: lin(v["pigment"]) for k, v in finishes.items() if v["kind"] == "inside"}
    colour.update({k: lin(v.get("pigment", "#808080")) for k, v in finishes.items() if v["kind"] == "lamp"}, mirror=[0.6] * 3)
    np.savez(work / "shell.npz", **{f"{f}.{p}{i}_{a}": np.asarray(m[j]) for (p, f), ms in body.items() for i, m in enumerate(ms) for j, a in ((0, "v"), (2, "f")) if not p.startswith(("wheel", "hub"))})
    twice = [b - a for a, b in zip(*seats)] if len(seats) == 2 else None
    sun = dict(shell=str(work / "shell.npz"), plan=dict(colour=colour, passes=glass, twice={"seat": twice} if twice else {}, samples=samples))
    out = work / "cabin.glb"
    count = pack.write(heap, str(out), error=error, usual=usual, kept=kept or fast, rounded=[m for _, m in heap if m not in crisp], mapped=mapped, tmp=str(work / ("bake-none" if fast else "bake-cabin")), shade=dict(reach=0.16, samples=samples), sun=None if fast else sun, covered=0.0 if fast else 0.04)
    (folder / "scans").mkdir(parents=True, exist_ok=True)
    for q in {v["scan"] for v in finishes.values() if v.get("scan")}:
        shutil.copy(SCANS / (q + ".scan.bin"), folder / "scans")
    new = folder / "cabin.glb.bin.new"
    new.write_bytes(_to_origin(out.read_bytes(), "seat", seats[0]))
    os.replace(new, folder / "cabin.glb.bin")
    return count
