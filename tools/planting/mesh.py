"""A mesh with two layouts and a colour, and a GLB that holds several of them."""
import json
import struct
import sys
from pathlib import Path

import numpy as np


class Mesh:
    """Corners are added in pieces. Colour is data for the shader: see README.md."""

    def __init__(self):
        self.p, self.n, self.uv, self.c, self.t, self.count = [], [], [], [], [], 0

    def add(self, p, n, uv, c, t):
        p = np.asarray(p, float).reshape(-1, 3)
        k = len(p)
        self.p.append(p)
        self.n.append(np.broadcast_to(np.asarray(n, float), (k, 3)))
        self.uv.append(np.asarray(uv, float).reshape(-1, 2))
        self.c.append(np.broadcast_to(np.asarray(c, float), (k, 4)))
        self.t.append(np.asarray(t, int).reshape(-1, 3) + self.count)
        self.count += k

    def arrays(self):
        n = np.concatenate(self.n)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        return np.concatenate(self.p), n, np.concatenate(self.uv), np.clip(np.concatenate(self.c), 0, 1), np.concatenate(self.t)

    @property
    def triangles(self): return sum(len(t) for t in self.t)


def outwards(p, n, t):
    """Triangles with their corners in the order that shows them from the side their normals look to: counter-clockwise, as glTF has it."""
    a, b, c = (p[t[:, k]] for k in range(3))
    back = (np.cross(b - a, c - a) * (n[t[:, 0]] + n[t[:, 1]] + n[t[:, 2]])).sum(1) < 0
    return np.where(back[:, None], t[:, [0, 2, 1]], t)


def save(path, meshes):
    """`meshes` is {name: {surface: Mesh}}. Every surface keeps its name as a material. Wood is drawn from outside only. Leaves are drawn from both sides, and keep their order."""
    body, views, seen, made, names = b"", [], [], [], []

    def put(data, kind, wide, low=None):
        nonlocal body
        body += b"\0" * (-len(body) % 4)
        views.append({"buffer": 0, "byteOffset": len(body), "byteLength": data.nbytes})
        body += data.tobytes()
        row = {"bufferView": len(views) - 1, "componentType": kind, "count": len(data) if wide != "SCALAR" else data.size, "type": wide}
        if low is not None: row.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        if kind == 5121: row["normalized"] = True
        seen.append(row)
        return len(seen) - 1

    for name, surfaces in meshes.items():
        parts = []
        for surface, mesh in surfaces.items():
            if not mesh.count: continue
            p, n, uv, c, t = mesh.arrays()
            if surface == "wood": t = outwards(p, n, t)
            if surface not in names: names.append(surface)
            parts.append({"attributes": {"POSITION": put(p.astype("<f4"), 5126, "VEC3", True), "NORMAL": put(n.astype("<f4"), 5126, "VEC3"),
                                         "TEXCOORD_0": put(uv.astype("<f4"), 5126, "VEC2"), "COLOR_0": put(np.round(c * 255).astype("u1"), 5121, "VEC4")},
                          "indices": put(t.astype("<u4").ravel(), 5125, "SCALAR"), "material": names.index(surface)})
        made.append({"name": name, "primitives": parts})
    body += b"\0" * (-len(body) % 4)
    head = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(made)))}], "nodes": [{"name": m["name"], "mesh": i} for i, m in enumerate(made)],
                       "meshes": made, "materials": [{"name": n, "doubleSided": True} for n in names], "accessors": seen, "bufferViews": views, "buffers": [{"byteLength": len(body)}]},
                      separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(body)) + struct.pack("<I4s", len(head), b"JSON") + head + struct.pack("<I4s", len(body), b"BIN\0") + body)


def turn(path):
    """Puts the wood of a finished plant the right way round and leaves every other byte as it is. Returns how many triangles were turned."""
    data = bytearray(path.read_bytes())
    size = int.from_bytes(data[12:16], "little")
    head, begin, count = json.loads(data[20:20 + size]), 28 + size, 0

    def read(i, kind, wide):
        a = head["accessors"][i]
        at = begin + head["bufferViews"][a["bufferView"]]["byteOffset"]
        return at, np.frombuffer(bytes(data[at:at + a["count"] * wide * 4]), kind).reshape(-1, wide)

    for part in (p for m in head["meshes"] for p in m["primitives"]):
        if head["materials"][part["material"]]["name"] != "wood": continue
        at, t = read(part["indices"], "<u4", 1)
        t = t.reshape(-1, 3)
        right = outwards(read(part["attributes"]["POSITION"], "<f4", 3)[1].astype(float), read(part["attributes"]["NORMAL"], "<f4", 3)[1].astype(float), t).astype("<u4")
        count += int((right != t).any(1).sum())
        data[at:at + right.nbytes] = right.tobytes()
    if count: path.write_bytes(data)
    return count


if __name__ == "__main__":
    # python3 -m tools.planting.mesh FILE.glb.bin ...: for plants that were grown before 25 December 2026 and whose scans are not at hand.
    for name in sys.argv[1:]: print(name, turn(Path(name)), "triangles of wood turned")
