"""A light copy of a finished car, for traffic some way off.

    python3 -m tools.vehicles.far assets/cars/model_y [TRIANGLES]      from the root of this repository

Reads body.glb.bin and writes far.glb.bin beside it: the same parts and finishes, every one thinned to the same error, the
smallest that brings the whole below TRIANGLES (6000 if not said). A car whose maker drew its own far copy needs none of this.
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


def slim(all_, error):
    out = []
    for part, finish, v, n, f, seen in all_:
        # Corners of one place are one, or every seam between two directions stays as it is.
        _, first, back = np.unique(np.round(v / 1e-4), axis=0, return_index=True, return_inverse=True)
        i = thin(v[first].copy(), n[first].copy(), back.ravel()[f].astype(np.uint32).copy(), seen[first].copy(), error, 0.02 * min(1.0, error / 0.01), 0.0, mo.SIMPLIFY_PRUNE).reshape(-1, 3)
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
    low, high = 0.0005, 0.12
    for _ in range(12):
        middle = (low * high) ** 0.5
        if sum(len(r[4]) for r in slim(whole, middle)) > most: low = middle
        else: high = middle
    made = slim(whole, high)
    size = glb(made, str(Path(folder) / "far.glb.bin"))
    print(f"{folder}: {sum(len(r[4]) for r in whole)} triangles to {sum(len(r[4]) for r in made)}, {high * 1000:.1f} mm off, {size // 1024} KB")


if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6000)
