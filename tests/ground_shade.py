"""Light on the road under and beside real vehicles, traced, for tests/ground_shade.gd to hold the shader against.

python3 tests/ground_shade.py writes tests/ground_shade.json anew. Only needed when one of these vehicles gets another shape."""

import json
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.interior.gltf import read  # noqa: E402

WHAT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
MANY = {"SCALAR": 1, "VEC3": 3}


def triangles(folder):
    doc, data = read(ROOT / "assets" / folder / "far.glb.bin")

    def take(n):
        a = doc["accessors"][n]
        view = doc["bufferViews"][a["bufferView"]]
        kind, many = np.dtype(WHAT[a["componentType"]]), MANY[a["type"]]
        start, step = view.get("byteOffset", 0) + a.get("byteOffset", 0), view.get("byteStride", kind.itemsize * many)
        return np.ndarray((a["count"], many), kind, data, start, (step, kind.itemsize)).copy()

    out = []
    for node in doc["nodes"]:
        assert not {"translation", "rotation", "scale", "matrix"} & set(node), "a light copy with parts that are turned"
        for part in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            out.append(take(part["attributes"]["POSITION"])[take(part["indices"])[:, 0]].reshape(-1, 3, 3))
    return np.concatenate(out).astype(np.float32)


def light(folder, xs, zs, rays=4096):
    """The share of an overcast sky, brighter overhead, that level ground gets."""
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, triangles(folder))
    up, turn = (np.arange(rays) + 0.5) / rays, np.arange(rays) * 2.399963
    y, r = np.sqrt(1 - up), np.sqrt(up)
    ways = np.column_stack([r * np.cos(turn), y, r * np.sin(turn)]).astype(np.float32)
    weight = (1 + 2 * y) / (1 + 2 * y).sum()
    out = []
    for z in zs:
        for x in xs:
            hit = scene.run(np.tile(np.float32([x, 0.004, z]), (rays, 1)), ways, query="INTERSECT")
            out.append([round(float(x), 2), round(float(z), 2), round(float(weight[hit < 0].sum()), 3)])
    return out


if __name__ == "__main__":
    book = {}
    for folder in ["cars/vinfast_vf7", "cars/model_y", "cars/vinfast_vinbus", "bikes/honda_vision"]:
        size = json.loads((ROOT / "assets" / folder / "sheet.json").read_text())["size"]
        side = np.append(np.arange(0, size[1] / 2 - 0.3, 0.4), size[1] / 2 + np.array([-0.3, -0.15, 0, 0.15, 0.3, 0.6, 1.0]))
        ends = size[0] / 2 + np.array([-0.9, -0.6, -0.4, -0.2, 0, 0.15, 0.3, 0.6, 1.0])
        middle = np.arange(0, size[0] / 2 - 0.9, 0.8)
        zs = np.unique(np.round(np.concatenate([ends, -ends, middle, -middle]), 2))
        book[folder] = light(folder, side, zs)
        print(folder, len(book[folder]))
    text = ",\n".join(f'"{k}": {json.dumps(v, separators=(",", ":"))}' for k, v in book.items())
    (ROOT / "tests/ground_shade.json").write_text("{\n" + text + "\n}\n")
