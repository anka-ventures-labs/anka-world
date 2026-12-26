"""Scanned plants of any size as triangles with their pictures, and what they look like from any side.

`read` takes a glTF as tools/polyhaven.py brings it, with leaves whose opacity lies in a picture of its own. `look` draws
triangles by strewing points over them, some to every spot, so that millions of leaves need neither a graphics card nor Blender.
"""
import json
from pathlib import Path

import cv2
import numpy as np

TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def turned(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class Skin:
    """The pictures of one material: colour, slope and opacity, 0 to 1. Colours as they are on the screen."""

    def __init__(self, colour, slope=None, opacity=None, scale=(1, 1), offset=(0, 0)):
        self.colour, self.slope, self.opacity, self.scale, self.offset = colour, slope, opacity, np.array(scale, float), np.array(offset, float)
        self.petals = None

    def at(self, uv):
        """Colour, opacity and slope at places of the pictures, which repeat."""
        uv = uv * self.scale + self.offset

        def pick(image):
            high, wide = image.shape[:2]
            return image[(uv[:, 1] % 1 * high).astype(int) % high, (uv[:, 0] % 1 * wide).astype(int) % wide]

        return pick(self.colour), None if self.opacity is None else pick(self.opacity), None if self.slope is None else pick(self.slope)


class Part:
    """Triangles of one material. `leaf` says whether they are foliage: whatever has an opacity, unless a recipe says otherwise."""

    def __init__(self, name, p, n, uv, t, skin):
        self.name, self.p, self.n, self.uv, self.t, self.skin = name, p, n, uv, t, skin
        self.leaf = skin.opacity is not None

    def only(self, keep):
        """The same with some of its triangles."""
        used, t = np.unique(self.t[keep], return_inverse=True)
        out = Part(self.name, self.p[used], self.n[used], self.uv[used], t.reshape(-1, 3), self.skin)
        out.leaf = self.leaf
        return out


def picture(path, grey=False):
    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE if grey else cv2.IMREAD_COLOR)
    if image is None: raise SystemExit(f"No picture {path}")
    return (image if grey else image[:, :, ::-1]).astype(np.float32) / 255


def read(path):
    """{name of a node: [Part]} in metres, Y up, each node where it stands. The opacity is a picture with `alpha` in its name beside the colour."""
    path = Path(path)
    g = json.loads(path.read_text())
    files = [np.fromfile(path.parent / b["uri"], np.uint8) for b in g["buffers"]]

    def at(i):
        a = g["accessors"][i]
        b, kind, n = g["bufferViews"][a["bufferView"]], np.dtype(TYPES[a["componentType"]]), WIDE[a["type"]]
        start, step = b.get("byteOffset", 0) + a.get("byteOffset", 0), b.get("byteStride", kind.itemsize * n)
        data = files[b["buffer"]][start:start + step * (a["count"] - 1) + kind.itemsize * n]
        rows = np.lib.stride_tricks.as_strided(data, (a["count"], kind.itemsize * n), (step, 1))
        got = np.ascontiguousarray(rows).view(kind).reshape(a["count"], n)
        return got / np.float32(np.iinfo(kind).max) if a.get("normalized") else got

    beside = sorted(p for p in (path.parent / "textures").glob("*.*") if "alpha" in p.name.lower() and p.suffix in (".png", ".jpg"))
    skins = {}

    def skin(k):
        if k in skins: return skins[k]
        m = g["materials"][k]
        where = lambda t: path.parent / g["images"][g["textures"][t["index"]]["source"]]["uri"]
        base = m["pbrMetallicRoughness"]["baseColorTexture"]
        colour, moved = where(base), base.get("extensions", {}).get("KHR_texture_transform", {})
        # Of several opacities the one whose name goes with the colour's.
        stem = colour.name.split("_diff")[0].lower()
        mine = [p for p in beside if p.name.lower().split("_alpha")[0] == stem]
        slope = picture(where(m["normalTexture"])) if "normalTexture" in m else None
        skins[k] = Skin(picture(colour), slope, picture(mine[0], True) if mine else None, moved.get("scale", (1, 1)), moved.get("offset", (0, 0)))
        return skins[k]

    out = {}

    def walk(k, turn, shift):
        node = g["nodes"][k]
        shift = turn @ np.array(node.get("translation", (0, 0, 0)), float) + shift
        turn = turn @ turned(node.get("rotation", (0, 0, 0, 1))) * np.array(node.get("scale", (1, 1, 1)), float)
        if "mesh" in node:
            for p in g["meshes"][node["mesh"]]["primitives"]:
                a = p["attributes"]
                n = at(a["NORMAL"]) @ np.linalg.inv(turn)
                out.setdefault(node["name"], []).append(Part(g["materials"][p["material"]]["name"], (at(a["POSITION"]) @ turn.T + shift).astype(np.float32),
                    (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype(np.float32), at(a["TEXCOORD_0"]).astype(np.float32),
                    at(p["indices"]).reshape(-1, 3).astype(np.int64), skin(p["material"])))
        for child in node.get("children", ()): walk(child, turn, shift)

    for k in g["scenes"][g.get("scene", 0)]["nodes"]: walk(k, np.eye(3), np.zeros(3))
    return out


def strew(part, density, dice, tilt=True):
    """Points strewn over the triangles, `density` to the square metre: place, colour, direction, and the triangle's own. Where the leaf's picture is empty there are none."""
    a, b, c = (part.p[part.t[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    want = area * density
    many = (want + dice.random(len(want))).astype(int)
    which = np.repeat(np.arange(len(many)), many)
    if not len(which): return (np.zeros((0, 3)),) * 4
    u, v = dice.random((2, len(which)), np.float32)
    over = u + v > 1
    u[over], v[over] = 1 - u[over], 1 - v[over]
    share = np.column_stack([1 - u - v, u, v])
    mix = lambda values: sum(share[:, k:k + 1] * values[part.t[:, k]][which] for k in range(3))
    colour, solid, slope = part.skin.at(mix(part.uv))
    place, face = mix(part.p), mix(part.n)
    if solid is not None:
        keep = solid > 0.5
        colour, place, face, which, slope = colour[keep], place[keep], face[keep], which[keep], None if slope is None else slope[keep]
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-9)
    if slope is not None and tilt and len(which):
        # Which way the picture runs over each triangle, so that its slopes can be laid on.
        d1, d2 = (part.uv[part.t[:, k]] - part.uv[part.t[:, 0]] for k in (1, 2))
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        along = ((b - a) * d2[:, 1:] - (c - a) * d1[:, 1:]) * np.sign(det)[:, None]
        t = along[which] - face * (along[which] * face).sum(1, keepdims=True)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
        s = np.cross(face, t) * -np.sign(det)[which][:, None]
        n = slope * 2 - 1
        face = t * n[:, :1] + s * n[:, 1:2] + face * np.maximum(n[:, 2:], 0.2)
        face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-9)
    flat = np.cross(b - a, c - a)[which]
    return place, colour, face, flat / np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-20)


def look(parts, right, up, middle, wide, high, size, fine=3, seed=1, sky=None, lay=3.0, dark=0.0):
    """What parts look like from far off: `size` (across, down) pixels for `wide` by `high` metres round `middle`. Seen along -(right x up).

    Returns colour with straight opacity, the directions as (right, up, to the eye), how many layers of leaf lie behind each other, and how much of each spot is leaf and not wood. `sky` gives
    each point its share of light from its place: f(places) -> 0 to 1. `dark` darkens what lies behind other leaves or stands aslant, 0 to 1."""
    right, up, middle = np.asarray(right, float), np.asarray(up, float), np.asarray(middle, float)
    ahead, dice = np.cross(right, up), np.random.default_rng(seed)
    w, h = size[0] * fine, size[1] * fine
    density = lay * (w / wide) * (h / high)
    best, rgb, face, layers = np.full(w * h, -np.inf), np.zeros((w * h, 3), np.float32), np.zeros((w * h, 3), np.float32), np.zeros(w * h, np.float32)
    green = np.zeros(w * h, np.float32)
    for part in parts:
        flat = part.p - middle
        x, y = (flat @ right * 2 / wide)[part.t], (flat @ up * 2 / high)[part.t]
        # What lies wholly to one side is not worth a point.
        part = part.only((x.min(1) < 1) & (x.max(1) > -1) & (y.min(1) < 1) & (y.max(1) > -1))
        if not len(part.t): continue
        # In portions, or a whole tree would not fit into memory.
        area = np.linalg.norm(np.cross(part.p[part.t[:, 1]] - part.p[part.t[:, 0]], part.p[part.t[:, 2]] - part.p[part.t[:, 0]]), axis=1).cumsum() / 2 * density
        cuts = np.searchsorted(area, np.arange(4e6, area[-1], 4e6)) if len(area) else []
        for rows in np.split(np.arange(len(part.t)), cuts):
            if not len(rows): continue
            p, c, n, flat = strew(Part(part.name, part.p, part.n, part.uv, part.t[rows], part.skin), density, dice)
            if not len(p): continue
            q = p - middle
            x, y = np.floor((q @ right / wide + 0.5) * w).astype(int), np.floor((0.5 - q @ up / high) * h).astype(int)
            ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
            k, deep = (y * w + x)[ok], (q @ ahead)[ok]
            n = n[ok]
            if part.leaf: np.add.at(layers, k, (np.abs(flat[ok] @ ahead) / lay).astype(np.float32))
            order = np.argsort(deep, kind="stable")
            k, deep = k[order], deep[order]
            # Of the points of one pixel the nearest is written last.
            top = np.full(w * h, -1)
            top[k] = np.arange(len(k))
            spot = np.nonzero(top >= 0)[0]
            who = top[spot]
            nearer = deep[who] > best[spot]
            spot, who = spot[nearer], order[who[nearer]]
            best[spot] = (q @ ahead)[ok][who]
            shade = c[ok][who]
            if sky is not None: shade = shade * sky(p[ok][who])[:, None]
            rgb[spot], face[spot], green[spot] = shade, n[who], float(part.leaf)
    if dark:
        seen = np.isfinite(best)
        if seen.any():
            low, top = np.percentile(best[seen], [4, 90])
            share = np.clip((best[seen] - low) / max(top - low, 1e-6), 0, 1) ** 0.8 * (0.55 + 0.45 * np.abs(face[seen] @ ahead))
            rgb[seen] *= (1 - dark + dark * 1.7 * share)[:, None].astype(np.float32)
    image, turn = rgb.reshape(h, w, 3), face.reshape(h, w, 3)
    a = np.isfinite(best).reshape(h, w).astype(np.float32)
    # A leaf seen from behind is lit like one seen from the front.
    n = np.stack([turn @ right, turn @ up, turn @ ahead], -1)
    n = np.where(n[:, :, 2:] < 0, -n, n)
    small = lambda i: cv2.resize(i.astype(np.float32), tuple(size), interpolation=cv2.INTER_AREA)
    cover = small(a)
    weight = np.maximum(cover, 1e-4)[:, :, None]
    n = small(n * a[:, :, None])
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    leafy = np.where(cover > 1e-3, small(green.reshape(h, w)) / np.maximum(cover, 1e-3), 1.0)
    return np.dstack([small(image * a[:, :, None]) / weight, cover]), n, small(layers.reshape(h, w)), leafy
