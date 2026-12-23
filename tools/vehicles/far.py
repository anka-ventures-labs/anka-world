"""A light copy of a finished car, for traffic some way off.

    python3 -m tools.vehicles.far assets/cars/model_y [TRIANGLES]      from the root of this repository

Reads body.glb.bin and writes far.glb.bin beside it: the same parts and finishes, without what nobody sees from outside, and the rest thinned until
the whole is below TRIANGLES (6000 if not said) or 15 mm off. Paint and glass are never more than 4 mm off, for a dent in them shows as far as a car does.
If it says that it has more triangles than you asked for, the car has many loose small pieces: let its recipe drop some. A car whose maker drew its own
far copy needs none of this.
"""
import json
import struct
import sys
from pathlib import Path

import meshoptimizer as mo
import numpy as np

from .pack import glb, thin

TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def rows(path):
    """(part, finish, vertices, normals, triangles, openness) for each node of a file that pack.py wrote."""
    raw = Path(path).read_bytes()
    n = struct.unpack("<I", raw[12:16])[0]
    plan, data = json.loads(raw[20:20 + n]), raw[28 + n:]

    def read(i):
        a = plan["accessors"][i]
        view = plan["bufferViews"][a["bufferView"]]
        kind = np.dtype(TYPES[a["componentType"]])
        out = np.frombuffer(data, kind, a["count"] * WIDE[a["type"]], view.get("byteOffset", 0) + a.get("byteOffset", 0))
        return out.reshape(a["count"], -1) if WIDE[a["type"]] > 1 else out

    for node in plan["nodes"]:
        if "mesh" not in node: continue
        part, finish = node["name"].split("_")[:2]
        one = plan["meshes"][node["mesh"]]["primitives"][0]
        at = one["attributes"]
        seen = read(at["COLOR_0"])[:, 0] / 255 if "COLOR_0" in at else np.ones(len(read(at["POSITION"])))
        yield part, finish, read(at["POSITION"]), read(at["NORMAL"]), read(one["indices"]).reshape(-1, 3).astype(np.uint32), seen.astype(np.float32)


def seen_outside(all_, sheet, cell=0.012, count=3_000_000):
    """Only the triangles that show from one of 25 sides, with dark glass and without the clear covers of lamps, as distant.gd draws it."""
    looks = sheet["finishes"]
    clear = [looks[r[1]]["kind"] == "glass" and (looks[r[1]].get("lamp") or looks[r[1]].get("passes", 0) > 0.8) for r in all_]
    corners = np.concatenate([r[2][r[4]] for r, off in zip(all_, clear) if not off])
    size = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    dice = np.random.default_rng(1)
    of = np.concatenate([np.arange(len(corners)), dice.choice(len(corners), count, p=size / size.sum())])
    a, b = dice.random((2, len(of)))
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    points = corners[of, 0] + (corners[of, 1] - corners[of, 0]) * a[:, None] + (corners[of, 2] - corners[of, 0]) * b[:, None]
    shows = np.zeros(len(corners), bool)
    for turn, up in [(t, u) for u in (3, 25, 55) for t in range(0, 360, 45)] + [(0, 90)]:
        t, u = np.radians(turn), np.radians(up)
        way = np.array([np.sin(t) * np.cos(u), np.sin(u), np.cos(t) * np.cos(u)])
        x = np.array([np.cos(t), 0, -np.sin(t)])
        y = np.cross(way, x)
        at = np.c_[points @ x, points @ y] / cell
        at = (at - at.min(0)).astype(int)
        key = at[:, 0] * (at[:, 1].max() + 1) + at[:, 1]
        near = points @ way
        top = np.full(key.max() + 1, -np.inf)
        np.maximum.at(top, key, near)
        shows[of[near > top[key] - cell * 1.5]] = True
    out, first = [], 0
    for r, off in zip(all_, clear):
        if off: continue
        keep = shows[first:first + len(r[4])]
        first += len(r[4])
        if keep.any(): out.append((*r[:4], r[4][keep], r[5]))
    return out


def slim(all_, error, fine=()):
    out = []
    for part, finish, v, n, f, seen in all_:
        off = min(error, 0.004) if finish in fine else error
        # Corners of one place are one, or every seam between two directions stays as it is.
        _, first, back = np.unique(np.round(v / 1e-4), axis=0, return_index=True, return_inverse=True)
        i = thin(v[first].copy(), n[first].copy(), back.ravel()[f].astype(np.uint32).copy(), seen[first].copy(), off, 0.02 * min(1.0, off / 0.01), 0.0, mo.SIMPLIFY_PRUNE).reshape(-1, 3)
        i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
        if not len(i): continue
        v_, n_ = v[first][i], n[first][i]
        # Large triangles show their own direction where a corner's is far off it.
        face = np.cross(v_[:, 1] - v_[:, 0], v_[:, 2] - v_[:, 0])
        face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
        face *= np.where((n_ * face[:, None]).sum((1, 2)) < 0, -1, 1)[:, None]
        n_ = np.where(((n_ * face[:, None]).sum(2) < 0.6)[..., None], face[:, None], n_).reshape(-1, 3)
        v_, s_ = v_.reshape(-1, 3), seen[first][i].ravel()
        _, one, again = np.unique(np.c_[np.round(v_, 4), np.round(n_, 2)], axis=0, return_index=True, return_inverse=True)
        out.append((part, finish, v_[one], n_[one], again.reshape(-1, 3), None, s_[one], None))
    return out


def main(folder, most=6000):
    whole = list(rows(Path(folder) / "body.glb.bin"))
    sheet = json.loads((Path(folder) / "sheet.json").read_text())
    outside = seen_outside(whole, sheet)
    fine = {name for name, row in sheet["finishes"].items() if row["kind"] in ("paint", "glass")}
    low, high = 0.0005, 0.015
    for _ in range(8):
        middle = (low * high) ** 0.5
        if sum(len(r[4]) for r in slim(outside, middle, fine)) > most: low = middle
        else: high = middle
    made = slim(outside, high, fine)
    size = glb(made, str(Path(folder) / "far.glb.bin"))
    print(f"{folder}: {sum(len(r[4]) for r in whole)} triangles, {sum(len(r[4]) for r in outside)} of them outside, to {sum(len(r[4]) for r in made)}, {high * 1000:.1f} mm off, {size // 1024} KB")


if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6000)
