"""Low plants that somebody has modelled from life, such as the ferns of Poly Haven: read from a glTF, and made simpler for further off.

Such a plant is a handful of leaves, each a strip bent through the air with a picture of the whole leaf on it. Near, it stays as it came. Farther, every leaf becomes a strip of few panes
that follows the same bend on the same picture. No two of these know of each other, so whatever has leaves of this kind may be a `scanned` plant: ferns, agaves, broad weeds.
"""
import json
from pathlib import Path
from urllib.parse import unquote

import cv2
import numpy as np

from . import draw

WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
KIND = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}


def read(path):
    """[(name, corners, normals, layout, triangles)] of a glTF whose numbers lie beside it. Where the models stand beside each other in it does not count."""
    path = Path(path)
    sheet = json.loads(path.read_text())
    parts = [(path.parent / unquote(b["uri"])).read_bytes() for b in sheet["buffers"]]

    def numbers(i):
        a = sheet["accessors"][i]
        view = sheet["bufferViews"][a["bufferView"]]
        kind, wide = np.dtype(KIND[a["componentType"]]), WIDE[a["type"]]
        step, begin = view.get("byteStride", kind.itemsize * wide), view.get("byteOffset", 0) + a.get("byteOffset", 0)
        rows = np.lib.stride_tricks.as_strided(np.frombuffer(parts[view["buffer"]], "u1", (a["count"] - 1) * step + kind.itemsize * wide, begin), (a["count"], kind.itemsize * wide), (step, 1))
        out = np.frombuffer(rows.tobytes(), kind).reshape(-1, wide)
        return out if kind.kind == "f" or not a.get("normalized") else out / np.iinfo(kind).max

    for node in sheet.get("nodes", []):
        if node.keys() & {"rotation", "scale", "matrix"}: raise SystemExit(f"{path.name} turns or stretches {node.get('name', 'a model')}, which nobody here undoes: apply that in Blender first")
    out = []
    for mesh in sheet["meshes"]:
        got, count = [[], [], [], []], 0
        for part in mesh["primitives"]:
            if part.get("mode", 4) != 4 or "indices" not in part: raise SystemExit(f"{path.name} is not made of triangles with an index")
            p, n, uv = (numbers(part["attributes"][k]).astype(float) for k in ("POSITION", "NORMAL", "TEXCOORD_0"))
            for to, what in zip(got, (p, n, uv, numbers(part["indices"]).astype(int).reshape(-1, 3) + count)): to.append(what)
            count += len(p)
        out.append((mesh.get("name", str(len(out))), *(np.concatenate(g) for g in got)))
    return out


def pieces(count, triangles):
    """Which leaf each corner belongs to: those that triangles join are one."""
    # Here, so that all other plants need no scipy.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    a, b = np.r_[triangles[:, 0], triangles[:, 1]], np.r_[triangles[:, 1], triangles[:, 2]]
    return connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(count, count)), directed=False)


def strip(p, uv, along, across=2):
    """The same leaf on `along` x `across` panes: a smooth surface through its corners over its picture, and where that picture lies."""
    low, high = uv.min(0), uv.max(0)
    span = np.maximum(high - low, 1e-6)
    # Its longer side runs from the foot to the tip.
    long = int(span[1] >= span[0])
    s, t = ((uv - low) / span)[:, [long, 1 - long]].T
    terms = lambda s, t: np.column_stack([np.ones_like(s), s, s * s, s ** 3, t, t * t, s * t, s * t * t])
    # Too few corners bear no more than a plane.
    many = 8 if len(p) >= 24 else 2
    solved = np.linalg.lstsq(terms(s, t)[:, :many] if many == 8 else np.column_stack([np.ones_like(s), s, t]), p, rcond=None)[0]
    j, i = np.meshgrid(np.linspace(0, 1, along + 1), np.linspace(0, 1, across + 1), indexing="ij")
    s, t = j.ravel(), i.ravel()
    at = (terms(s, t) if many == 8 else np.column_stack([np.ones_like(s), s, t])) @ solved
    layout = np.empty((len(s), 2))
    layout[:, long], layout[:, 1 - long] = low[long] + s * span[long], low[1 - long] + t * span[1 - long]
    w = across + 1
    panes = [(a, a + 1, a + w + 1, a + w) for r in range(along) for a in range(r * w, r * w + across)]
    return at, layout, panes


def scanned(sheet, seed, Plant):
    """One of the models in `model`, number `seed` of them, made to stand `height` metres high in the book: thicket.gd makes each as high as it is to be."""
    models = read(sheet["model"])
    name, p, n, uv, triangles = models[seed % len(models)]
    p = p * sheet["height"] / p[:, 1].max()
    reach = float(np.quantile(np.linalg.norm(p[:, [0, 2]], axis=1), 0.98))
    plant = Plant({**sheet, "reach": reach}, seed)
    out = lambda q: q * [1, 0, 1] / np.maximum(np.linalg.norm(q[:, [0, 2]], axis=1, keepdims=True), 1e-6)
    # Deep between the leaves there is little sky.
    far = lambda q: np.linalg.norm(q[:, [0, 2]], axis=1) / reach
    open_ = lambda q: np.clip(0.42 + 0.35 * q[:, 1] / plant.height + 0.35 * far(q), 0.3, 1)
    # Lit as a low cushion is, with a little of each leaf's own bend.
    def lit(q, own):
        own = own * np.where(own[:, 1:2] < 0, -1, 1)
        return own * 0.55 + [0, 0.6, 0] + out(q) * 0.25
    count, whose = pieces(len(p), triangles)
    first = whose[triangles[:, 0]]
    for k in range(count):
        mine, its = whose == k, triangles[first == k]
        number = np.cumsum(mine) - 1
        q, phase = p[mine], plant.dice.random()
        plant.near["leaf"].add(q, lit(q, n[mine]), uv[mine], plant.data(q, open_(q), np.clip(far(q), 0, 1) * 0.5, phase), number[its])
        at, layout, panes = strip(q, uv[mine], sheet.get("panes", 3))
        a, b, c, d = np.array(panes).T
        cross = np.cross(at[c] - at[a], at[b] - at[d])
        faces = np.zeros_like(at)
        for corner in (a, b, c, d): np.add.at(faces, corner, cross * np.where(cross[:, 1:2] < 0, -1, 1))
        faces /= np.maximum(np.linalg.norm(faces, axis=1, keepdims=True), 1e-9)
        light = lit(at, faces)
        plant.mid["leaf"].add(at, light, layout, plant.data(at, open_(at), np.clip(far(at), 0, 1) * 0.5, phase), [t for w, x, y, z in panes for t in ((w, x, y), (w, y, z))])
        for pane in panes:
            pane = np.array(pane)
            low, high = layout[pane].min(0), layout[pane].max(0)
            # As a picture is laid on: upper left, upper right, lower right, lower left of its own.
            order = [pane[np.argmin(np.abs(layout[pane] - c).sum(1))] for c in ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1]))]
            plant.quads.append((at[order], (*low, *high), light[pane].mean(0) / np.linalg.norm(light[pane].mean(0)), float(open_(at[pane]).mean())))
    return plant


def page(sheet, size=1024):
    """The picture on its leaves with what is no leaf cut away. Poly Haven keeps the two apart."""
    folder = Path(sheet["model"]).parent
    found = {}
    for path in sorted(folder.rglob("*")):
        for part, word in (("colour", "_diff"), ("alpha", "_alpha")):
            if path.suffix.lower() in (".jpg", ".png") and word in path.stem: found[part] = path
    if len(found) < 2: raise SystemExit(f"{folder} has no picture of its leaves, or none of where they end")
    rgb = cv2.imread(str(found["colour"])).astype(np.float32)[:, :, ::-1] / 255
    a = cv2.imread(str(found["alpha"]), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    rgb, a = (cv2.resize(v, (size, size), interpolation=cv2.INTER_AREA) for v in (rgb, a))
    # Dust on the glass of a scanner is no leaf.
    count, label, rows, _ = cv2.connectedComponentsWithStats((a > 0.3).astype(np.uint8))
    leaf = np.isin(label, [k for k in range(1, count) if rows[k][4] > 0.002 * a.size])
    a = a * cv2.dilate(leaf.astype(np.uint8), np.ones((3, 3)))
    pick = sheet.get("leaf", {})
    if "tone" in pick:
        mean = (rgb * a[..., None]).sum((0, 1)) / a.sum()
        rgb = np.clip(rgb * (np.array(pick["tone"]) / mean) ** pick.get("pull", 1.0), 0, 1)
    return draw.spread(np.dstack([rgb, a]).astype(np.float32))
