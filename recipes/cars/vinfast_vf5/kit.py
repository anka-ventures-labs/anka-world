"""What every step of this car shares: sizes, the list of finished meshes, mirroring, slabs and tubes."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATUM = HERE.parent.parent.parent
sys.path[:0] = [str(HERE), str(ATUM / "tools")]
import numpy as np
from shapely import affinity
from vehicles import shapes

A = np.array
WORK = Path(os.environ.get("WORK", "."))
AXLE = 2.514 / 2
TYRE = 0.4318 + 2 * 0.205 * 0.55  # 205/55 R17
STANDS = 0.322  # its axle's height, the tyre a little flat below


class Heap(dict):
    """{(part, finish): [mesh, ...]}. Build the right side, `put` makes the left."""

    def put(s, part, finish, *meshes, mirror=True):
        for m in meshes:
            if m is None or not len(m[2]):
                continue
            m = tuple(np.asarray(q) for q in m)
            s.setdefault((part, finish), []).append(m)
            if mirror:
                other = lambda n: n[:-1] + "l" if n.endswith(("-fr", "-rr", "-r")) else n
                v, n, f, *t = m
                s.setdefault((other(part), other(finish)), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1], *t))


def outward(m):
    """A closed mesh with its outside out, by the sign of its volume."""
    v, n, f = m[:3]
    p = v - v.mean(0)
    if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) < 0:
        f = f[:, ::-1]
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if np.einsum("ij,ij->", g, n[f[:, 0]]) < 0:
        n = -n
    return v, n, f


def tube(*a, **k):
    return outward(shapes.tube(*a, **k))


def plate(poly, place, *a, **k):
    """shapes.plate, for a `place` of either hand: a mirrored one would turn the walls inside out."""
    big = max(poly.geoms, key=lambda g: g.area) if hasattr(poly, "geoms") else poly
    c = A(big.representative_point().coords)
    e, z = 1e-4, np.zeros(1)
    o = place(c, z)[0]
    if np.cross(place(c + [e, 0], z)[0] - o, place(c + [0, e], z)[0] - o) @ (place(c, z + e)[0] - o) < 0:
        return shapes.plate(affinity.scale(big, -1, 1, origin=(0, 0)), lambda p, h: place(p * [-1, 1], h), *a, **k)
    return shapes.plate(big, place, *a, **k)


def write_json(path, what):
    """Whole or not at all: a game may be reading it."""
    t = str(path) + ".new"
    Path(t).write_text(json.dumps(what, indent=1))
    os.replace(t, path)
