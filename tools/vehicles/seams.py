"""Shut lines that hold from afar.

    python3 -m tools.vehicles.seams assets/cars/vinfast_vf9 [...]        a finished body.glb.bin, in place. Doing it twice changes nothing

A gap of four millimetres is thinner than a dot of the screen from some 6 m on. It is then hit at one dot and missed at the next, and the line falls apart into dashes that crawl when the
camera moves. A photograph has a thin grey line there. paint.gdshader draws that line itself, on the paint beside the gap and never narrower than the screen can show. For that it has to
know how far each spot of paint is from the next gap: COLOR.a, 0 at the gap and 1 from `REACH` on. This cuts the paint's triangles at that distance and writes it. A body without it has 1
everywhere and looks as before.

A gap is where the edges of two pieces of paint face each other. The edge of a wheel arch or a window is none.
"""

import json
import os
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

REACH = 0.015
GAP = 0.010  # edges further from each other are not one line
FINISH = ("paint",)


def _weld(v):
    return np.unique(np.round(v, 5), axis=0, return_inverse=True)[1].ravel()


def _edges(f):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    return np.unique(e, axis=0, return_inverse=True, return_counts=True)


def _rims(v, f, first=0):
    """Points every millimetre along the free edges of a mesh, the way of the edge there, and which piece each belongs to."""
    w = _weld(v)
    g = w[f]
    g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 2] != g[:, 0])]
    at = np.zeros((w.max() + 1, 3))
    at[w] = v
    e, _, count = _edges(g)
    n, piece = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(at),) * 2), directed=False)
    e = e[count == 1]
    long = np.linalg.norm(at[e[:, 1]] - at[e[:, 0]], axis=1)
    k = np.maximum(1, np.ceil(long / 0.001).astype(int))
    i = np.repeat(np.arange(len(e)), k)
    t = (np.arange(len(i)) - np.repeat(np.cumsum(k) - k, k) + 0.5) / k[i]
    way = (at[e[:, 1]] - at[e[:, 0]]) / np.maximum(long, 1e-9)[:, None]
    return at[e[i, 0]] + (at[e[i, 1]] - at[e[i, 0]]) * t[:, None], way[i], first + piece[e[i, 0]], n


def gaps(meshes):
    """Points along all gaps between the pieces of (v, f) meshes."""
    P, E, C, n = [], [], [], 0
    for v, f in meshes:
        p, e, c, m = _rims(v, f, n)
        P.append(p), E.append(e), C.append(c)
        n += m
    P, E, C = np.concatenate(P), np.concatenate(E), np.concatenate(C)
    if not len(P):
        return P
    d, i = cKDTree(P).query(P, k=min(60, len(P)), distance_upper_bound=GAP)
    there = np.isfinite(d)
    i = np.where(there, i, 0)
    across = np.abs(((P[i] - P[:, None]) * E[:, None]).sum(2)) < 0.5 * np.where(there, d, 0) + 1e-6  # beside it, and not round the corner
    return P[(there & across & (C[i] != C[:, None])).any(1)]


def _split(a, f, e, back, t):
    """Cuts the triangles f at places on some of their edges: t[edge] from the edge's first corner to its second, NaN for none. a: what a corner carries, in rows."""
    has = np.isfinite(t)
    new = np.full(len(e), -1)
    new[has] = len(a) + np.arange(has.sum())
    a = np.concatenate([a, a[e[has, 0]] + (a[e[has, 1]] - a[e[has, 0]]) * t[has, None]])
    m = new[back.reshape(3, -1).T]  # the new corner on the edges 01, 12, 20 of each triangle
    count = (m >= 0).sum(1)
    out = [f[count == 0]]
    k = count == 1
    q, r = f[k], m[k]
    s = (r >= 0).argmax(1)
    turn = lambda x, j: x[np.arange(len(x)), (s + j) % 3]
    out += [np.stack([turn(q, 0), turn(r, 0), turn(q, 2)], 1), np.stack([turn(r, 0), turn(q, 1), turn(q, 2)], 1)]
    k = count == 2
    q, r = f[k], m[k]
    s = ((r < 0).argmax(1) + 1) % 3  # the two cut edges are s and s + 1, and meet in corner s + 1
    out += [np.stack([turn(r, 0), turn(q, 1), turn(r, 1)], 1), np.stack([turn(q, 0), turn(r, 0), turn(r, 1)], 1), np.stack([turn(q, 0), turn(r, 1), turn(q, 2)], 1)]
    k = count == 3
    q, r = f[k], m[k]
    out += [np.stack([q[:, 0], r[:, 0], r[:, 2]], 1), np.stack([r[:, 0], q[:, 1], r[:, 1]], 1), np.stack([r[:, 2], r[:, 1], q[:, 2]], 1), r]
    return a, np.concatenate(out)


def mark(a, f, line):
    """a: rows whose first three are the place. Returns rows and triangles, cut at REACH from the gap, and for each corner 0 at the gap to 1."""
    tree = cKDTree(line)
    far = lambda p: tree.query(p, distance_upper_bound=0.5)[0].clip(0, 0.5)
    # An edge from one gap to another passes over open paint: it needs a corner there.
    for _ in range(3):
        e, back, _n = _edges(f)
        d = far(a[:, :3])
        p, q = a[e[:, 0], :3], a[e[:, 1], :3]
        both = (d[e].max(1) < REACH) & (np.linalg.norm(p - q, axis=1) > 2.2 * REACH)
        t = np.full(len(e), np.nan)
        i = np.nonzero(both)[0]
        if len(i):
            s = np.linspace(0.1, 0.9, 9)
            m = far((p[i, None] + (q[i] - p[i])[:, None] * s[None, :, None]).reshape(-1, 3)).reshape(len(i), -1)
            best = m.argmax(1)
            open_ = m.max(1) > REACH
            t[i[open_]] = s[best[open_]]
        if not np.isfinite(t).any():
            break
        a, f = _split(a, f, e, back.ravel(), t)
    e, back, _n = _edges(f)
    d = far(a[:, :3])
    x, y = d[e[:, 0]], d[e[:, 1]]
    cross = (np.minimum(x, y) < REACH * 0.9) & (np.maximum(x, y) > REACH * 1.1)
    t = np.where(cross, (REACH - x) / np.where(cross, y - x, 1), np.nan)
    a, f = _split(a, f, e, back.ravel(), t)
    return a, f, np.clip(far(a[:, :3]) / REACH, 0, 1)


WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def file(path):
    """Marks the gaps of one GLB file. Returns the triangles before and after, or None where it has no gap or was done before."""
    raw = Path(path).read_bytes()
    n = struct.unpack("<I", raw[12:16])[0]
    plan, data = json.loads(raw[20 : 20 + n]), raw[28 + n :]
    if plan["asset"].get("extras", {}).get("gaps"):
        return None

    def read(i):
        a = plan["accessors"][i]
        b = plan["bufferViews"][a["bufferView"]]
        return np.frombuffer(data, TYPES[a["componentType"]], a["count"] * WIDE[a["type"]], b.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], -1)

    held = [read(i) for i in range(len(plan["accessors"]))]
    todo = [plan["meshes"][q["mesh"]]["primitives"][0] for q in plan["nodes"] if "mesh" in q and q["name"].split("_")[1] in FINISH and not q["name"].startswith("wheel")]
    todo = [p for p in todo if "COLOR_0" in p["attributes"]]
    if not todo:
        return None
    line = gaps([(held[p["attributes"]["POSITION"]].astype(float), held[p["indices"]].reshape(-1, 3).astype(int)) for p in todo])
    if not len(line):
        return None
    was = now = 0
    for p in todo:
        at = p["attributes"]
        names = ["POSITION"] + [k for k in at if k != "POSITION"]
        cols = np.cumsum([0] + [held[at[k]].shape[1] for k in names])
        f = held[p["indices"]].reshape(-1, 3).astype(int)
        a, g, s = mark(np.concatenate([held[at[k]].astype(float) for k in names], 1), f, line)
        was, now = was + len(f), now + len(g)
        for k, lo, hi in zip(names, cols, cols[1:]):
            q, kind = a[:, lo:hi], held[at[k]].dtype
            if k == "NORMAL":
                q = q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
            if k == "COLOR_0":
                q = q.copy()
                q[:, 3] = s * 255
            held[at[k]] = q.round().astype(kind) if kind != np.float32 else q.astype(kind)
        held[p["indices"]] = g.astype(np.uint16 if len(a) < 65536 else np.uint32).reshape(-1, 1)
    out, views = bytearray(), []
    code = {np.dtype(v): k for k, v in TYPES.items()}
    for i, h in enumerate(held):
        a, old = plan["accessors"][i], plan["bufferViews"][plan["accessors"][i]["bufferView"]]
        views.append(dict(buffer=0, byteOffset=len(out), byteLength=h.nbytes, **({"target": old["target"]} if "target" in old else {})))
        out += h.tobytes()
        out += b"\0" * (-len(out) % 4)
        a.update(bufferView=i, componentType=code[h.dtype], count=len(h))
        a.pop("byteOffset", None)
        if "min" in a:
            a.update(min=h.min(0).tolist(), max=h.max(0).tolist())
    plan["bufferViews"], plan["buffers"] = views, [dict(byteLength=len(out))]
    plan["asset"].setdefault("extras", {})["gaps"] = REACH
    j = json.dumps(plan, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    new = str(path) + ".new"
    Path(new).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(out)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out))
    os.replace(new, path)  # whole or not at all: a game may be reading it
    return was, now


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        body = Path(folder) / "body.glb.bin"
        print(Path(folder).name, file(body) if body.exists() else "no body")
