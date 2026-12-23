"""Turn an openly licensed gun model into a game asset: moving parts named, brands off, surfaces painted.

    python3 tools/weapons/dress.py tools/weapons/<recipe>.json source.glb out.gltf

Many good free models have sound shapes and thin surfaces: one flat colour per
finish, and paint marked as bare metal. This keeps the shape, its normal maps
and its shading of corners, and paints the rest again from the recipe. Wear
follows the shape: paint leaves the outside corners first, dirt stays in the
inside ones, and both are found from the model itself. The .bin and the pictures
are written beside the .gltf. Needs numpy, scipy and Pillow.

A model its maker painted well keeps its own pictures: a material without
``finishes`` only loses its brands and, with ``lift``, its darkness. Parts of a
gun that was joined into one mesh are picked by boxes: see ``loose``.
"""

import hashlib
import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

KINDS = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read(raw):
    """The JSON and the binary block of a .glb."""
    size = struct.unpack("<I", raw[12:16])[0]
    return json.loads(raw[20:20 + size]), raw[28 + size:]


def accessor(doc, blob, index):
    item = doc["accessors"][index]
    view = doc["bufferViews"][item["bufferView"]]
    kind, wide = np.dtype(KINDS[item["componentType"]]), WIDE[item["type"]]
    start = view.get("byteOffset", 0)
    data = memoryview(blob)[start:start + view["byteLength"]]
    step = view.get("byteStride", kind.itemsize * wide)
    if step < kind.itemsize * wide:
        raise ValueError("Invalid accessor stride")
    return np.ndarray((item["count"], wide), dtype=kind, buffer=data,
                      offset=item.get("byteOffset", 0), strides=(step, kind.itemsize))


def matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    out = np.eye(4)
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    out[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    out[:3, :3] *= np.array(node.get("scale", (1, 1, 1)))
    out[:3, 3] = node.get("translation", (0, 0, 0))
    return out


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def parts(doc, blob, recipe):
    """Every piece of the source in metres, muzzle to -Z and up +Y."""
    turn = np.array(recipe["turn"], float)
    out = []

    def walk(index, above):
        node = doc["nodes"][index]
        here = above @ matrix(node)
        for prim in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            at = prim["attributes"]
            line = turn @ here[:3, :3]
            tangent = accessor(doc, blob, at["TANGENT"])
            spot = accessor(doc, blob, at["POSITION"]) @ line.T + turn @ here[:3, 3]
            face = accessor(doc, blob, prim["indices"]).reshape(-1, 3).astype(int)
            # Baking a reflection into vertices reverses both winding and the tangent frame.
            line = line * recipe["scale"]
            hand = np.sign(np.linalg.det(line))
            out.append(dict(
                name=node["name"], material=doc["materials"][prim["material"]]["name"],
                spot=spot * recipe["scale"] - np.array(recipe["origin"]),
                normal=unit(accessor(doc, blob, at["NORMAL"]) @ np.linalg.inv(line)),
                tangent=np.c_[unit(tangent[:, :3] @ line.T), tangent[:, 3] * hand],
                uv=accessor(doc, blob, at["TEXCOORD_0"]).astype(float),
                face=face[:, ::-1] if hand < 0 else face))
        for child in node.get("children", ()):
            walk(child, here)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(root, np.eye(4))
    return out


def loose(piece):
    """The separate bodies in one mesh. Corners at the same place are one, whatever their normals and texture."""
    _, weld = np.unique(np.round(piece["spot"], 6), axis=0, return_inverse=True)
    face = weld.ravel()[piece["face"]]
    count = face.max() + 1
    joins = coo_matrix((np.ones(2 * len(face)), (face[:, :2].T.ravel(), face[:, 1:].T.ravel())), (count, count))
    body = connected_components(joins, directed=False)[1][face[:, 0]]
    order = np.argsort(body, kind="stable")
    out = []
    for mine in np.split(piece["face"][order], np.flatnonzero(np.diff(body[order])) + 1):
        used, again = np.unique(mine, return_inverse=True)
        out.append({**piece, "face": again.reshape(-1, 3), **{k: piece[k][used] for k in ("spot", "normal", "tangent", "uv")}})
    return out


def within(piece, box):
    """Whether a loose piece belongs to the part a recipe describes: from this node, and wholly inside this box in metres."""
    return (piece["name"].startswith(box["from"]) and (piece["spot"].min(0) >= box["low"]).all()
            and (piece["spot"].max(0) <= box["high"]).all())


def turned(recipe):
    """A tube turned on a lathe, for the parts the source lacks. ``profile`` is (z, radius) pairs."""
    line = np.array(recipe["profile"], float)
    around, sides = np.linspace(0, 2 * np.pi, 49), 49
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    spot, normal, tangent, uv, face = [], [], [], [], []
    for a, b, u, v in zip(line[:-1], line[1:], along[:-1], along[1:]):
        out = unit(np.array([b[0] - a[0], b[1] - a[1]]))  # along the profile; the outside is to its side
        base = len(spot) * sides
        for end, far in ((a, u), (b, v)):
            ring = np.c_[np.cos(around), np.sin(around), np.zeros(sides)]
            spot.append(ring * end[1] + np.array(recipe["centre"] + [0]) + np.array([0, 0, end[0]]))
            normal.append(ring * -out[0] + np.array([0, 0, out[1]]))
            tangent.append(np.c_[-np.sin(around), np.cos(around), np.zeros(sides), -np.ones(sides)])
            uv.append(np.c_[around / (2 * np.pi), np.full(sides, .01 + .98 * far / along[-1])])
        i = base + np.arange(sides - 1)
        face += [np.c_[i, i + sides, i + 1], np.c_[i + 1, i + sides, i + sides + 1]]
    spot, face = np.concatenate(spot), np.concatenate(face)
    normal = np.concatenate(normal)
    flat = np.cross(spot[face[:, 1]] - spot[face[:, 0]], spot[face[:, 2]] - spot[face[:, 0]])
    wrong = (flat * normal[face[:, 0]]).sum(1) < 0
    face[wrong] = face[wrong][:, ::-1]
    return dict(name=recipe["name"], material=recipe["name"], spot=spot, normal=normal,
                tangent=np.concatenate(tangent), uv=np.concatenate(uv), face=face)


def spread(pieces, size):
    """Where each pixel of a material lies on the gun: place, normal, tangent frame and piece."""
    place, normal = np.zeros((size, size, 3)), np.zeros((size, size, 3))
    tangent, owner = np.zeros((size, size, 4)), np.full((size, size), -1)
    for index, piece in enumerate(pieces):
        for face in piece["face"]:
            uv = piece["uv"][face] * size - .5
            low = np.maximum(np.floor(uv.min(0)).astype(int), 0)
            high = np.minimum(np.ceil(uv.max(0)).astype(int) + 1, size)
            if (high <= low).any():
                continue
            a, b, c = uv
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(area) < 1e-9:
                continue
            x, y = np.meshgrid(np.arange(low[0], high[0]), np.arange(low[1], high[1]))
            one = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / area
            two = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / area
            inside = (one >= -1e-6) & (two >= -1e-6) & (one + two <= 1 + 1e-6)
            if not inside.any():
                continue
            share = np.stack([1 - one - two, one, two], -1)[inside]
            y, x = y[inside], x[inside]
            place[y, x] = share @ piece["spot"][face]
            normal[y, x] = share @ piece["normal"][face]
            tangent[y, x] = share @ piece["tangent"][face]
            owner[y, x] = index
    return place, unit(normal), tangent, owner


def bend(place, normal, owner, reach, seed):
    """How sharply the surface turns, 1/m: above 0 on outside corners, below on inside ones."""
    turn = np.zeros(owner.shape)
    rng = np.random.default_rng(seed)
    for index in range(owner.max() + 1):
        mask = owner == index
        spot, face = place[mask], normal[mask]
        if len(spot) < 32:
            continue
        few = rng.permutation(len(spot))[:200000]
        far, near = cKDTree(spot[few]).query(spot, 16, distance_upper_bound=reach, workers=-1)
        near = np.where(np.isfinite(far), near, 0)
        step = spot[few][near] - spot[:, None]
        other = face[few][near]
        good = np.isfinite(far) & (far > reach * .1) & ((other * face[:, None]).sum(-1) > -.2)
        value = ((other - face[:, None]) * step).sum(-1) / np.maximum((step ** 2).sum(-1), 1e-12)
        turn[mask] = (value * good).sum(1) / np.maximum(good.sum(1), 1)
    return turn


def cloud(place, grain, seed):
    """Smooth noise in space, -1 to 1, so it runs across the cuts in a texture."""
    total, height = np.zeros(len(place)), 0.
    for octave in range(4):
        at = place * 2 ** octave / grain + seed * 17.31
        cell = np.floor(at).astype(np.int64)
        part = at - cell
        part = part * part * (3 - 2 * part)
        value = np.zeros(len(place))
        for corner in range(8):
            step = np.array([corner & 1, corner >> 1 & 1, corner >> 2])
            key = ((cell + step) * np.array([73856093, 19349663, 83492791])).sum(1) + seed * 2654435761
            key = (key ^ key >> 13) * 1274126177 & 0xffffffff
            key = (key ^ key >> 16) & 0xffff
            value += key / 32767.5 * np.prod(np.where(step, part, 1 - part), 1)
        total += (value - 1) * .5 ** octave
        height += .5 ** octave
    return total / height * 1.6


def ramp(x, low, high):
    x = np.clip((x - low) / (high - low), 0, 1)
    return x * x * (3 - 2 * x)


def linear(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def screen(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255


def grown(picture, size):
    image = Image.fromarray(picture)
    return np.asarray(image if image.size == (size, size) else image.resize((size, size), Image.LANCZOS), float)


def scratches(size, count, seed):
    """Thin straight marks, faint at both ends."""
    from PIL import ImageDraw
    rng = np.random.default_rng(seed)
    image = Image.new("L", (size, size))
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        a, angle = rng.uniform(0, size, 2), rng.uniform(0, np.pi)
        way = np.array([np.cos(angle), np.sin(angle)]) * size * rng.uniform(.004, .03)
        depth = rng.uniform(60, 255)
        for k in range(8):
            draw.line([*(a + way * k / 8), *(a + way * (k + 1) / 8)], fill=int(depth * np.sin((k + .5) / 8 * np.pi)))
    return ndimage.gaussian_filter(np.asarray(image, float) / 255, .5)


def heal(picture, box):
    """Fills a box with what lies round it, small marks such as lettering smoothed out."""
    x0, y0, x1, y1 = box
    top, left = max(y0 - 24, 0), max(x0 - 24, 0)
    patch = ndimage.median_filter(picture[top:y1 + 24, left:x1 + 24], (41, 41, 1))
    picture[y0:y1, x0:x1] = patch[y0 - top:y1 - top, x0 - left:x1 - left]


def keep(plan, pictures):
    """The maker's own pictures, without the brands. ``blank`` counts in the pixels of the colour picture."""
    colour, orm, bump = (np.asarray(p.convert("RGB")).copy() for p in pictures)
    for picture in (colour, orm, bump):
        share = np.array(picture.shape[1::-1] * 2) / np.array(colour.shape[1::-1] * 2)
        for box in plan.get("blank", ()):
            heal(picture, np.round(box * share).astype(int))
    if "lift" in plan:
        colour = (screen(linear(colour) * plan["lift"]) + .5).astype("u1")
    return colour, orm, bump


def paint(name, pieces, pictures, recipe, seed):
    """New colour, surface and normal pictures for one material."""
    plan = recipe["materials"][name]
    if "finishes" not in plan:
        return keep(plan, pictures)
    size = plan["size"]
    colour, orm, bump = (np.asarray(p.convert("RGB")).copy() for p in pictures)
    old = colour.shape[0]
    boxes = np.zeros((old, old), bool)
    for x0, y0, x1, y1 in plan.get("blank", ()):
        # what lay under a brand: the finish round it, and the shape with the lettering smoothed out
        boxes[y0:y1, x0:x1] = True
        for picture in (orm, bump):
            heal(picture, (x0, y0, x1, y1))
    colour, orm, bump = grown(colour, size), grown(orm, size) / 255, grown(bump, size)
    boxes = np.asarray(Image.fromarray(boxes).resize((size, size)))

    place, flat, tangent, owner = spread(pieces, size)
    on = owner >= 0
    side = unit(tangent[..., :3])
    over = np.cross(flat, side) * np.sign(tangent[..., 3:] + 1e-9)
    slope = unit(bump / 127.5 - 1)
    shape = unit(side * slope[..., :1] + over * slope[..., 1:2] + flat * slope[..., 2:])

    # curvature is dear at full size and smooth anyway
    half = size // 1024 if size > 1024 else 1
    turn = bend(place[::half, ::half], shape[::half, ::half], owner[::half, ::half], recipe["reach"], seed)
    turn = ndimage.zoom(turn, half, order=1) if half > 1 else turn

    spot = place[on]
    broad, patch = np.zeros((size, size)), np.zeros((size, size))
    broad[on] = cloud(spot, .06, seed)
    patch[on] = cloud(spot, .009, seed + 1)
    corner, shade = turn, orm[..., 0]
    marks = scratches(size, plan.get("scratches", 0), seed)
    rng = np.random.default_rng(seed)
    grain = ndimage.gaussian_filter(rng.standard_normal((size, size)), .6)
    grain /= grain.std()

    names = plan["finishes"]
    source = np.array([recipe["finishes"][n]["from"] for n in names], float)
    pick = ((colour[:, :, None] - source) ** 2).sum(-1).argmin(-1)
    pick[boxes] = names.index(plan.get("under", names[0]))
    sums = np.zeros((size, size, 3))
    rough, metal, coarse = (np.zeros((size, size)) for _ in range(3))
    for index, finish in enumerate(names):
        look = recipe["finishes"][finish]
        mine = pick == index
        weight = ndimage.gaussian_filter(mine.astype(float), .6)[..., None]
        base = np.broadcast_to(linear(look["colour"]), (size, size, 3)) * (1 + look.get("mottle", .05) * broad)[..., None]
        level = orm[..., 1]
        middle = np.median(level[mine & on]) if (mine & on).any() else 0
        r = look["rough"] + look.get("smudge", .6) * (level - middle) + .04 * broad + .03 * patch
        m = np.full((size, size), look["metal"], float)
        # dirt in the inside corners and shaded places
        dirt = look.get("dirt", 0) * np.clip(ramp(-corner, 60, 700) + ramp(1 - shade, .25, .9), 0, 1) * (.7 + .3 * patch)
        base = base * (1 - dirt[..., None]) + linear(recipe["dirt"]) * dirt[..., None]
        r = r + (.85 - r) * dirt
        if "worn" in look:
            worn = look["worn"]
            edge = ramp(corner / worn["bend"] + .55 * patch + .35 * broad, .7, 1.2) * ramp(corner, 80, 300)
            edge = np.maximum(edge, marks * worn.get("marks", .5)) * worn["much"]
            base = base * (1 - edge[..., None]) + linear(worn["colour"]) * edge[..., None]
            r, m = r + (worn["rough"] - r) * edge, m + (worn["metal"] - m) * edge
        sums += base * weight
        rough += r * weight[..., 0]
        metal += m * weight[..., 0]
        coarse += look.get("grain", 0) * weight[..., 0]

    push = np.stack([np.roll(grain, -1, 1) - np.roll(grain, 1, 1), np.roll(grain, -1, 0) - np.roll(grain, 1, 0)], -1)
    slope[..., :2] += push * coarse[..., None]
    slope = unit(slope)

    near = ndimage.distance_transform_edt(~on, return_distances=False, return_indices=True)
    pad = lambda picture: np.clip(picture[tuple(near)] + .5, 0, 255).astype("u1")
    return (pad(screen(sums)), pad(np.stack([shade, np.clip(rough, .03, 1), np.clip(metal, 0, 1)], -1) * 255),
            pad((slope + 1) * 127.5))


def write(path, nodes, pictures, recipe):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = dict(asset=dict(version="2.0", generator="atum-world tools/weapons/dress.py", copyright=recipe["source"]["credit"]),
               scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=recipe["name"], children=[])], meshes=[], materials=[],
               textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987)], accessors=[], bufferViews=[])
    blob = bytearray()

    def view(raw, **more):
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw), **more))
        blob.extend(raw + bytes(-len(raw) % 4))
        return len(doc["bufferViews"]) - 1

    def put(array, kind):
        array = np.asarray(array).astype(kind)
        wide = array.shape[1] if array.ndim > 1 else 1
        item = dict(bufferView=view(array.tobytes(), target=34963 if wide == 1 else 34962),
                    componentType={"<f4": 5126, "<u4": 5125}[kind], count=len(array),
                    type={v: k for k, v in WIDE.items()}[wide])
        if wide == 3:
            item.update(min=array.min(0).tolist(), max=array.max(0).tolist())
        doc["accessors"].append(item)
        return len(doc["accessors"]) - 1

    index = {}
    for name, (colour, orm, bump) in pictures.items():
        at = []
        for tag, picture, quality in (("colour", colour, 92), ("surface", orm, 90), ("normal", bump, 90)):
            file = f"{path.stem}_{name}_{tag}.jpg".lower()
            Image.fromarray(picture).save(path.parent / file, quality=quality, subsampling=0, optimize=True)
            doc["images"].append(dict(name=f"{name}_{tag}", uri=file, mimeType="image/jpeg"))
            doc["textures"].append(dict(sampler=0, source=len(doc["images"]) - 1))
            at.append(dict(index=len(doc["textures"]) - 1))
        index[name] = len(doc["materials"])
        doc["materials"].append(dict(name=name, normalTexture=at[2], occlusionTexture=at[1], pbrMetallicRoughness=dict(
            baseColorTexture=at[0], metallicRoughnessTexture=at[1])))

    if recipe.get("glass"):
        index["Glass"] = len(doc["materials"])
        doc["materials"].append(dict(name="Glass", alphaMode="BLEND", doubleSided=True, pbrMetallicRoughness=dict(
            baseColorFactor=recipe["glass"]["colour"], roughnessFactor=.03, metallicFactor=0)))

    for name, (pivot, pieces) in nodes.items():
        node = dict(name=name, translation=list(map(float, pivot)))
        if pieces:
            surfaces = []
            for material in dict.fromkeys(p["material"] for p in pieces):
                mine = [p for p in pieces if p["material"] == material]
                start = np.cumsum([0] + [len(p["spot"]) for p in mine])
                surfaces.append(dict(material=index[material], attributes=dict(
                    POSITION=put(np.concatenate([p["spot"] for p in mine]) - pivot, "<f4"),
                    NORMAL=put(np.concatenate([p["normal"] for p in mine]), "<f4"),
                    TANGENT=put(np.concatenate([p["tangent"] for p in mine]), "<f4"),
                    TEXCOORD_0=put(np.concatenate([p["uv"] for p in mine]), "<f4")),
                    indices=put(np.concatenate([p["face"].ravel() + s for p, s in zip(mine, start)]), "<u4")))
            doc["meshes"].append(dict(name=name, primitives=surfaces))
            node["mesh"] = len(doc["meshes"]) - 1
        doc["nodes"].append(node)
        doc["nodes"][0]["children"].append(len(doc["nodes"]) - 1)

    doc["buffers"] = [dict(byteLength=len(blob), uri=path.stem + ".bin")]
    path.with_suffix(".bin").write_bytes(blob)
    path.write_text(json.dumps(doc, indent=1) + "\n")


def drawn(doc, blob, material):
    """A material's colour, surface (shade, roughness, metal) and normal pictures, its factors worked in."""
    def picture(slot):
        view = doc["bufferViews"][doc["images"][doc["textures"][slot["index"]]["source"]]["bufferView"]]
        start = view.get("byteOffset", 0)
        return Image.open(io.BytesIO(blob[start:start + view["byteLength"]])).convert("RGB")

    surface = material["pbrMetallicRoughness"]
    colour, orm = picture(surface["baseColorTexture"]), picture(surface["metallicRoughnessTexture"])
    tint = np.array(surface.get("baseColorFactor", (1, 1, 1, 1))[:3], float)
    if (tint != 1).any():
        colour = Image.fromarray((screen(linear(colour) * tint) + .5).astype("u1"))
    level = np.asarray(orm).astype(float)
    level[..., 1:] *= surface.get("roughnessFactor", 1), surface.get("metallicFactor", 1)
    shade = material.get("occlusionTexture")  # often the red of the surface picture, but red means nothing unless said
    level[..., 0] = np.asarray(picture(shade).resize(orm.size))[..., 0] if shade else 255
    return colour, Image.fromarray((level + .5).astype("u1")), picture(material["normalTexture"])


def main(plan, source, out):
    recipe = json.loads(Path(plan).read_text())
    raw = Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest() != recipe["source"]["sha256"]:
        sys.exit("This is not the source file the recipe was written for.")
    doc, blob = read(raw)
    pieces = parts(doc, blob, recipe)
    for start in recipe.get("leave", ()):
        if not any(p["name"].startswith(start) for p in pieces):
            sys.exit(f"No piece starting with {start} to leave out.")
    pieces = [p for p in pieces if not p["name"].startswith(tuple(recipe.get("leave", ())))]
    pictures = {m["name"]: drawn(doc, blob, m) for m in doc["materials"]}
    for extra in recipe.get("turned", ()):
        pieces.append(turned(extra))
        pictures[extra["name"]] = [Image.new("RGB", (64, 64), c) for c in
                                   (tuple(recipe["finishes"][extra["finish"]]["from"]), (255, 128, 0), (128, 128, 255))]

    lenses = recipe.get("glass", {}).get("loose", [])
    cut = tuple({box["from"] for node in (*recipe["nodes"].values(), dict(loose=lenses)) for box in node.get("loose", ())})
    if cut:
        pieces = [part for p in pieces for part in (loose(p) if p["name"].startswith(cut) else [p])]
    for box in lenses:  # drawn solid by the maker, seen through here
        panes = [p for p in pieces if within(p, box)]
        if not panes:
            sys.exit(f"No loose piece in the box {box} for the glass.")
        for pane in panes:
            pane["material"] = "Glass"
    nodes, left = {}, list(pieces)
    for name, node in recipe["nodes"].items():
        starts = tuple(node.get("parts", ()))
        for start in starts:
            if not any(p["name"].startswith(start) for p in left):
                sys.exit(f"No piece starting with {start} left for {name}.")
        for box in node.get("loose", ()):
            if not any(within(p, box) for p in left):
                sys.exit(f"No loose piece in the box {box} left for {name}.")
        chosen = [p["name"].startswith(starts) or any(within(p, box) for box in node.get("loose", ())) for p in left]
        mine = [p for p, yes in zip(left, chosen) if yes]
        left = [p for p, yes in zip(left, chosen) if not yes]
        nodes[name] = (np.array(node.get("at", (0, 0, 0)), float), mine)
    nodes = {recipe["rest"]: (np.zeros(3), left), **nodes}

    painted = {}
    for seed, (name, old) in enumerate(pictures.items()):
        painted[name] = paint(name, [p for p in pieces if p["material"] == name], old, recipe, seed)
        print("painted", name, flush=True)
    write(out, nodes, painted, recipe)
    every = np.concatenate([p["spot"] for p in pieces])
    print(f"{Path(out).name}: {sum(len(p['face']) for p in pieces)} triangles, "
          f"{np.round(np.ptp(every, axis=0), 3).tolist()} m")


if __name__ == "__main__":
    main(*sys.argv[1:4])
