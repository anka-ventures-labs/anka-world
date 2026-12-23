#!/usr/bin/env python3
"""Pack scanned models into one light GLB with two pictures each.

    python3 tools/polyhaven.py get SCANS boulder_01 ... --size 2k
    python3 tools/scan_model.py SCANS OUT boulder_01 ... [--triangles 4000] [--size 1024]

Every model becomes a node of OUT/body.glb.bin in metres, standing on y = 0 over the origin, its length along x. Thinning keeps the corners of
the scan and lets the relief picture hold what is lost, so check a thinned one beside the original: --triangles 0 keeps all.

  NAME.webp.bin        its colour
  NAME_relief.jpg.bin  red and green the slope (OpenGL, green up), blue how open to the sky; without colour subsampling, which would smear it
  sheet.json           {name: {size, triangles, tone}}; tone is its mean colour, linear, by which a place can give it another

Needs numpy, scipy, pillow and meshoptimizer.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from vehicles.pack import thin

TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}


def read(path):
    """Corners, directions, picture places and triangles of a glTF with one plain mesh, and its material's pictures."""
    path = Path(path)
    g = json.loads(path.read_text())

    def need(ok, what):
        if not ok:
            raise SystemExit(f"{path}: {what}")

    parts = [p for m in g["meshes"] for p in m["primitives"]]
    need(len(parts) == 1, "only one mesh of one material is read")
    need(not any(set(n) & {"matrix", "rotation", "scale", "translation"} for n in g["nodes"]), "a mesh that is moved or turned is not read")
    need(not g.get("extensionsRequired"), f"needs {g.get('extensionsRequired')}")
    need(parts[0].get("mode", 4) == 4 and "indices" in parts[0], "only triangles with an index are read")
    need(not any(b.get("uri", "data:").startswith("data:") for b in g["buffers"]), "its data has to lie in files beside it")
    buffers = [(path.parent / b["uri"]).read_bytes() for b in g["buffers"]]

    def at(i):
        a = g["accessors"][i]
        need("bufferView" in a and "sparse" not in a, "sparse data is not read")
        b = g["bufferViews"][a["bufferView"]]
        n = WIDE[a["type"]]
        kind = np.dtype(TYPES[a["componentType"]])
        step = b.get("byteStride", kind.itemsize * n)
        start = b.get("byteOffset", 0) + a.get("byteOffset", 0)
        wide, data = kind.itemsize * n, buffers[b["buffer"]]
        end = start + step * (a["count"] - 1) + wide
        need(a["count"] > 0 and step >= wide and 0 <= start and end <= min(len(data), b.get("byteOffset", 0) + b["byteLength"]), f"accessor {i} reaches out of its data")
        raw = np.lib.stride_tricks.as_strided(np.frombuffer(data, np.uint8)[start:], (a["count"], wide), (step, 1))
        got = np.ascontiguousarray(raw).view(kind).reshape(a["count"], n)
        # Whole numbers that stand for 0 to 1, or -1 to 1.
        return np.maximum(got / np.iinfo(kind).max, -1).astype(np.float32) if a.get("normalized") else got

    p = parts[0]
    v, n, uv = (at(p["attributes"][k]).astype(np.float32) for k in ("POSITION", "NORMAL", "TEXCOORD_0"))
    m = g["materials"][p["material"]]
    pictures = {
        "colour": m["pbrMetallicRoughness"]["baseColorTexture"],
        "relief": m["normalTexture"],
        "arm": m["pbrMetallicRoughness"].get("metallicRoughnessTexture"),
    }
    for t in filter(None, pictures.values()):
        need(not t.get("texCoord") and not t.get("extensions"), "only pictures laid out by the first set of places are read")
    where = lambda t: t and path.parent / g["images"][g["textures"][t["index"]]["source"]]["uri"]
    return v, n, uv, at(p["indices"]).reshape(-1, 3).astype(np.uint32), {k: where(t) for k, t in pictures.items()}


def join(v, n, uv, f):
    """One corner where a scan has several that differ only in direction. Split corners hold every edge open and nothing can be thinned."""
    _, first, which = np.unique(np.c_[v, uv].round(6), axis=0, return_index=True, return_inverse=True)
    which = which.ravel()
    soft = np.zeros((len(first), 3))
    np.add.at(soft, which, n)
    soft /= np.maximum(np.linalg.norm(soft, axis=1, keepdims=True), 1e-9)
    f = which[f].astype(np.uint32)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    return v[first], soft.astype(np.float32), uv[first], f


def stand(v, n):
    """On the ground over the origin, with its length along x."""
    flat = v[:, [0, 2]] - v[:, [0, 2]].mean(0)
    x, z = np.linalg.eigh(flat.T @ flat)[1][:, 1]
    turn = np.array([[x, 0, -z], [0, 1, 0], [z, 0, x]], np.float32)
    v, n = v @ turn, n @ turn
    low, high = v.min(0), v.max(0)
    return v - [(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2], n


def lighten(v, n, f, want):
    """The smallest loss of shape that leaves no more than `want` triangles. Returns them and the error that was allowed, in metres: the thinner's own
    estimate, not a bound."""
    if not want or len(f) <= want:
        return f, 0.0
    shade = np.zeros((len(v), 1), np.float32)
    low, high = 1e-5, float(np.ptp(v, 0).max()) * 0.2
    keep = f
    for _ in range(14):
        error = (low * high) ** 0.5
        i = thin(v.astype(np.float32), n.astype(np.float32), f, shade, error, turn=0.0)
        if len(i) // 3 > want:
            low = error
        else:
            high, keep = error, i.reshape(-1, 3)
    return keep, high


def glb(models):
    """{name: (v, n, uv, f)} as the bytes of a binary glTF."""
    blob, views, accessors, meshes = b"", [], [], []

    def add(a, kind, target, **more):
        nonlocal blob
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        size = a.size if kind == "SCALAR" else len(a)
        part = {np.dtype(t): k for k, t in TYPES.items()}[a.dtype]
        accessors.append({"bufferView": len(views) - 1, "componentType": part, "count": size, "type": kind, **more})
        blob += a.tobytes() + bytes(-a.nbytes % 4)
        return len(accessors) - 1

    for name, (v, n, uv, f) in models.items():
        used, f = np.unique(f, return_inverse=True)
        v, n, uv = (a[used].astype(np.float32) for a in (v, n, uv))
        f = f.astype(np.uint16 if len(used) < 65536 else np.uint32).ravel()
        spots = {
            "POSITION": add(v, "VEC3", 34962, min=v.min(0).tolist(), max=v.max(0).tolist()),
            "NORMAL": add(n, "VEC3", 34962),
            "TEXCOORD_0": add(uv, "VEC2", 34962),
        }
        meshes.append({"name": name, "primitives": [{"attributes": spots, "indices": add(f, "SCALAR", 34963)}]})
    names = list(models)
    head = json.dumps({
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(names)))}],
        "nodes": [{"name": k, "mesh": i} for i, k in enumerate(names)], "meshes": meshes, "accessors": accessors,
        "bufferViews": views, "buffers": [{"byteLength": len(blob)}],
    }, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    size = 28 + len(head) + len(blob)
    return struct.pack("<4sIII4s", b"glTF", 2, size, len(head), b"JSON") + head + struct.pack("<I4s", len(blob), b"BIN\0") + blob


def blind(v, uv, f, shade):
    """The share of the surface to which a shading picture gives no light at all. On an open stone that is next to nothing, so more says that the
    picture is laid out for other islands than the colour, and its background shows."""
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    high, wide = shade.shape
    u, w = (uv[f].mean(1) % 1).T
    dark = shade[(w * high).astype(int).clip(0, high - 1), (u * wide).astype(int).clip(0, wide - 1)] < 10
    return float(area[dark].sum() / area.sum())


def pictures(files, out, name, size, v, uv, f):
    fit = lambda path: np.asarray(Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BOX))
    colour = fit(files["colour"])
    Image.fromarray(colour).save(out / f"{name}.webp.bin", "WEBP", quality=88, method=6)
    relief = fit(files["relief"])
    open_sky = fit(files["arm"])[..., 0] if files["arm"] else np.full((size, size), 255, np.uint8)
    lost = blind(v, uv, f, open_sky)
    if lost > 0.03:
        print(f"{name}: its shading picture leaves {lost:.0%} black and does not belong to this layout. Left out.")
        open_sky = np.full((size, size), 255, np.uint8)
    Image.fromarray(np.dstack([relief[..., :2], open_sky])).save(out / f"{name}_relief.jpg.bin", "JPEG", quality=90, subsampling=0)
    c = colour.astype(float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).mean((0, 1))


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("scans", type=Path)
    ask.add_argument("out", type=Path)
    ask.add_argument("names", nargs="+")
    ask.add_argument("--triangles", type=int, default=4000)
    ask.add_argument("--size", type=int, default=1024)
    a = ask.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    models, sheet = {}, {}
    for name in a.names:
        v, n, uv, f, files = read(a.scans / name / f"{name}.gltf")
        v, n, uv, f = join(v, n, uv, f)
        v, n = stand(v, n)
        few, loss = lighten(v, n, f, a.triangles)
        models[name] = v, n, uv, few
        tone = pictures(files, a.out, name, a.size, v, uv, f)
        sheet[name] = {"size": np.ptp(v, 0).astype(float).round(3).tolist(), "triangles": len(few), "tone": tone.round(4).tolist()}
        print(f"{name}: {len(f)} to {len(few)} triangles, {loss * 1000:.1f} mm allowed, {sheet[name]['size']} m")
    (a.out / "body.glb.bin").write_bytes(glb(models))
    (a.out / "sheet.json").write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v)}" for k, v in sheet.items()) + "\n}\n")
