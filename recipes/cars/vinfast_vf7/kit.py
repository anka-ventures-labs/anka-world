"""What every step of this car shares: where things are, the list of finished meshes, and mirroring."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATUM = Path(os.environ["ATUM"]) if "ATUM" in os.environ else HERE.parent.parent.parent
sys.path.insert(0, str(ATUM / "tools"))
import numpy as np

ASSET = Path(os.environ.get("ASSET", ATUM / "assets/cars/vinfast_vf7"))
WORK = Path(os.environ.get("WORK", "."))
A = np.array
MEASURED = Path(os.environ.get("MEASURED", HERE / "measured"))


def measured(name):
    return json.loads((MEASURED / (name + ".json")).read_text())


from vehicles.datum import RunningGear

# Published wheelbase and 245/45 R20. Track, loaded height and arch radius
# are estimates from the four hub marks and the rectified side view (g7).
SPEC = json.loads((MEASURED.parent / "recipe.json").read_text())
GEAR = RunningGear(SPEC["wheelbase"], 1.604, 245, 45, 20, 8 * .0254, .358, SPEC["size"][1], .440)
AXLE, TYRE, TRACK = GEAR.wheelbase / 2, 2 * GEAR.radius, GEAR.track


def save(name, what):
    (MEASURED / (name + ".json")).write_text(json.dumps(what, separators=(",", ":")).replace("],\"", "],\n\""))


class Heap(dict):
    """{(part, finish): [mesh, ...]}. Build the right side, `put` makes the left."""

    def put(s, part, finish, *meshes, mirror=True):
        for m in meshes:
            if m is None:
                continue
            m = tuple(np.asarray(q) for q in m)
            s.setdefault((part, finish), []).append(m)
            if mirror:
                other = lambda n: n[:-1] + "l" if n.endswith(("-fr", "-rr", "-r")) else n
                v, n, f, *t = m
                s.setdefault((other(part), other(finish)), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1], *t))


def across(m, axis=0):
    """A mesh and its reflection in the centre plane, as two."""
    v, n, f = m[:3]
    return m, (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1])


def write_json(path, what):
    """Whole or not at all: the game may be reading it."""
    t = str(path) + ".new"
    Path(t).write_text(json.dumps(what, indent=1))
    os.replace(t, path)


def outward(m):
    """A closed mesh with its outside out, by the sign of its volume."""
    v, n, f = m[:3]
    p = v - v.mean(0)
    if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) < 0:
        f = f[:, ::-1]
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if np.einsum("ij,ij->", g, n[f[:, 0]]) < 0:
        n = -n
    return (v, n, f, *m[3:])


def tube(*a, **k):
    from vehicles import shapes

    return outward(shapes.tube(*a, **k))


def plate(poly, place, *a, **k):
    """shapes.plate, for a `place` of either hand: a mirrored one would turn the walls inside out."""
    from shapely import affinity
    from vehicles import shapes

    big = max(poly.geoms, key=lambda g: g.area) if hasattr(poly, "geoms") else poly
    c = A(big.representative_point().coords)
    e, z = 1e-4, np.zeros(1)
    o = place(c, z)[0]
    if np.cross(place(c + [e, 0], z)[0] - o, place(c + [0, e], z)[0] - o) @ (place(c, z + e)[0] - o) < 0:
        return shapes.plate(affinity.scale(big, -1, 1, origin=(0, 0)), lambda p, h: place(p * [-1, 1], h), *a, **k)
    return shapes.plate(big, place, *a, **k)
