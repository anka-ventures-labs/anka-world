"""Somebody else's whole car, openly licensed, as a car folder of the engine.

    python3 tools/vehicles/adopt.py recipes/cars/porsche_930/recipe.json MODEL.glb assets/cars/porsche_930

For the other cars on a road. The player's own is measured from photographs. Everything about one car is in its recipe, so another
car is another recipe and no code:

  source     page, author, licence and sha256 of the model. Another file, or a licence that forbids changes or sale, is refused
  forward    which way the model faces, "+z" or "-z"
  wheelbase  metres, published. It gives the scale
  size       published length, width without mirrors and height. The finished car may miss them by `slack` (0.05)
  fit        "x", "y" or "xy": a body drawn too narrow or too low is brought to that width or height, with its wheels left round
  measured   finishes that count for width and height, "paint.*" if left out
  drop       patterns of what to leave out
  rules      [pattern, finish] in order, first match wins. Instead of a finish {"red": .., "amber": .., "clear": ..} asks the
             picture on the model. "turn" becomes turn-fl, turn-rr and so on by where it is. "plate" marks where plates go, and is not drawn
  tyres      pattern of the tyres. The four that touch the ground are the wheels
  turns      pattern of what turns with a tyre, and `still` of what sits inside it and does not, such as a caliper
  plates     where a number plate hangs if the model has none: {"at": [x, y], "front": true}. It is laid flat against the body
  paints     colours that the real one came in, and `share`, how often it is met beside an ordinary car (1.0)
  driver     where the driver's eyes are, by the wheel and the seat. `"ahead": [z, passes]` in `tint` makes the panes ahead of z clear, so that they
             are seen, while the rear ones stay dark
  finishes   as in any sheet, and `lights` what lights.gd should know, such as own_turns

A pattern is a regular expression, looked for in "node|material". What nobody can see from outside, cabin included, is thrown away.
"""

import hashlib
import io
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vehicles import pack

# A number plate of North America. Say `size` in the recipe for another.
USUAL = (0.305, 0.152)
FORM = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)
FREE = ("CC0", "CC-BY-4.0", "CC-BY-3.0", "CC BY 4.0", "CC BY 3.0")
LICENCES = {"CC BY 4.0": "creativecommons.org/licenses/by/4.0", "CC BY 3.0": "creativecommons.org/licenses/by/3.0"}
FLIP = np.array([-1.0, 1.0, -1.0])


class Refused(Exception):
    """The model or its recipe cannot be used as it is. Says why."""


def need(so, why):
    if not so:
        raise Refused(why)


class Model:
    """A GLB's triangles in one frame, a piece for each node and material."""

    def __init__(self, path):
        data = Path(path).read_bytes()
        need(len(data) >= 28 and data[:4] == b"glTF" and data[4:8] == struct.pack("<I", 2), "Not a GLB of glTF 2.0")
        whole, length = struct.unpack("<II", data[8:16])
        need(whole == len(data) and 28 + length <= whole and data[16:20] == b"JSON", "The GLB is cut short")
        size = struct.unpack("<I", data[20 + length : 24 + length])[0]
        need(data[24 + length : 28 + length] == b"BIN\0" and 28 + length + size <= whole, "The GLB holds no whole BIN part")
        self.j = json.loads(data[20 : 20 + length])
        held = self.j.get("buffers", [])
        need(len(held) == 1 and "uri" not in held[0], "Export the model again with all its data inside the GLB")
        need(0 < held[0]["byteLength"] <= size, "The GLB holds less data than it says")
        self.data = memoryview(data)[28 + length : 28 + length + held[0]["byteLength"]]
        self.pictures, self.pieces = {}, []
        for i in self.j["scenes"][self.j.get("scene", 0)]["nodes"]:
            self._walk(i, np.eye(4), "")

    def _view(self, i):
        """The bytes of one buffer view, and nothing beyond them."""
        need(0 <= i < len(self.j["bufferViews"]), f"There is no view {i}")
        view = self.j["bufferViews"][i]
        at, size = view.get("byteOffset", 0), view["byteLength"]
        need(view["buffer"] == 0 and at >= 0 and size > 0, f"View {i} makes no sense")
        need(at + size <= len(self.data), f"View {i} reaches past its data")
        return view, self.data[at : at + size]

    def _read(self, i):
        need(0 <= i < len(self.j["accessors"]), f"There is no accessor {i}")
        a = self.j["accessors"][i]
        need("sparse" not in a and "bufferView" in a and a["type"] in WIDE and a["componentType"] in FORM, "Export the model again without sparse accessors")
        view, data = self._view(a["bufferView"])
        wide, form = WIDE[a["type"]], np.dtype(FORM[a["componentType"]])
        step = view.get("byteStride") or wide * form.itemsize
        at = a.get("byteOffset", 0)
        need(a["count"] > 0 and at >= 0 and step >= wide * form.itemsize, f"Accessor {i} makes no sense")
        need(at + (a["count"] - 1) * step + wide * form.itemsize <= len(data), f"Accessor {i} reaches past its data")
        out = np.ndarray((a["count"], wide), form, data, at, (step, form.itemsize))
        return np.maximum(out / np.iinfo(form).max, -1.0) if a.get("normalized") else out.copy()

    @staticmethod
    def _stand(node):
        if "matrix" in node:
            return np.array(node["matrix"], float).reshape(4, 4).T
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        out = np.eye(4)
        out[:3, :3] = [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
        out[:3, :3] *= node.get("scale", [1, 1, 1])
        out[:3, 3] = node.get("translation", [0, 0, 0])
        return out

    def _walk(self, i, above, parent):
        node = self.j["nodes"][i]
        at = above @ self._stand(node)
        name = node.get("name", "")
        for p in self.j["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            need(p.get("mode", 4) == 4, f"{name} is drawn in lines, points, strips or fans. Export the model again in triangles")
            need(not p.get("extensions"), "Export the model again without compression")
            has, turn = p["attributes"], at[:3, :3]
            v = self._read(has["POSITION"]) @ turn.T + at[:3, 3]
            f = self._read(p["indices"]).reshape(-1, 3).astype(int) if "indices" in p else np.arange(len(v)).reshape(-1, 3)
            need(f.min() >= 0 and f.max() < len(v), f"{name} has triangles without corners")
            if np.linalg.det(turn) < 0:
                f = f[:, ::-1]
            if "NORMAL" in has:
                n = self._read(has["NORMAL"]) @ np.linalg.inv(turn)
            else:
                n = np.zeros_like(v)
                face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
                for k in range(3):
                    np.add.at(n, f[:, k], face)
            n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            uv = self._read(has["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in has else None
            of = self.j["materials"][p["material"]] if "material" in p else {}
            # Sketchfab puts each mesh in a node of its own, <name>_<material>_0 or Object_12, below the one that somebody named.
            material = of.get("name", "")
            theirs = name.startswith(parent + "_" + material) or re.fullmatch(r"Object_\d+", name)
            label = f"{parent if theirs else name}|{material}"
            self.pieces.append(dict(label=label, v=v, n=n, f=f, uv=uv, of=of))
        for child in node.get("children", []):
            self._walk(child, at, name)

    def colours(self, piece):
        """The colour of the model at the middle of each triangle, 0 to 1."""
        base = piece["of"].get("pbrMetallicRoughness", {})
        flat = np.tile(base.get("baseColorFactor", [1, 1, 1, 1])[:3], (len(piece["f"]), 1)).astype(float)
        if "baseColorTexture" not in base or piece["uv"] is None:
            return flat
        i = self.j["textures"][base["baseColorTexture"]["index"]]["source"]
        if i not in self.pictures:
            _, data = self._view(self.j["images"][i]["bufferView"])
            self.pictures[i] = np.asarray(Image.open(io.BytesIO(data)).convert("RGB")) / 255
        picture = self.pictures[i]
        uv = piece["uv"][piece["f"]].mean(1) % 1
        return picture[(uv[:, 1] * (picture.shape[0] - 1)).astype(int), (uv[:, 0] * (picture.shape[1] - 1)).astype(int)]


def hue(rgb):
    """red, amber or clear for each colour, as lamps come."""
    r, g, b = rgb.T
    strong = (r - np.minimum(g, b)) > 0.35 * np.maximum(r, 0.05)
    return np.where(~strong, "clear", np.where(g < 0.33 * r, "red", "amber"))


def sort(model, recipe):
    """[label, finish, v, n, f] for everything that stays."""
    out, lost = [], {}
    for piece in model.pieces:
        if any(re.search(p, piece["label"]) for p in recipe.get("drop", [])):
            continue
        to = next((finish for pattern, finish in recipe["rules"] if re.search(pattern, piece["label"])), None)
        if to is None:
            lost[piece["label"]] = len(piece["f"])
            continue
        if isinstance(to, str):
            out.append([piece["label"], to, piece["v"], piece["n"], piece["f"]])
            continue
        kinds = hue(model.colours(piece))
        for kind in np.unique(kinds):
            need(kind in to, f"{piece['label']} is {kind} in places, and its rule does not say what that is")
            out.append([piece["label"], to[kind], piece["v"], piece["n"], piece["f"][kinds == kind]])
    need(not lost, f"No rule for {lost}")
    return out


def islands(v, f):
    """Which connected body each triangle belongs to. Corners in one place count as one."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    span = np.ptp(v, 0).max()
    _, same = np.unique(np.round(v / (span * 1e-5)).astype(np.int64), axis=0, return_inverse=True)
    t = same.ravel()[f]
    a, b = np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]]
    size = t.max() + 1
    _, of = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (size, size)), False)
    return of[t[:, 0]]


def wheels(rows, pattern):
    """Middle, radius and half width of each tyre that touches the ground, in the model's own measure."""
    found = []
    for label, _, v, _, f in rows:
        if not re.search(pattern, label):
            continue
        of = islands(v, f)
        for k in np.unique(of):
            p = v[f[of == k]].reshape(-1, 3)
            found.append((p.min(0), p.max(0)))
    need(found, "No tyres. Look at `tyres`")
    # Tread blocks and sidewalls may be bodies of their own: gather what belongs round one axle.
    tall = max(hi[1] - lo[1] for lo, hi in found)
    ground = min(lo[1] for lo, _ in found)
    whole = [(lo, hi) for lo, hi in found if hi[1] - lo[1] > tall * 0.9 and lo[1] < ground + tall * 0.12]
    out = {}
    middle = np.mean([(lo + hi) / 2 for lo, hi in whole], 0)
    for lo, hi in whole:
        at = (lo + hi) / 2
        key = ("f" if at[2] < middle[2] else "r") + ("l" if at[0] < middle[0] else "r")
        a, b = out.get(key, (lo, hi))
        out[key] = np.minimum(a, lo), np.maximum(b, hi)
    need(len(out) == 4, f"{len(out)} wheels on the ground, not 4")
    # Blocks of tread stand out from the tyre that they are on.
    for k, (a, b) in out.items():
        at, radius, half = (a + b) / 2, (b[1] - a[1]) / 2, (b[0] - a[0]) / 2
        on = [(lo, hi) for lo, hi in found if np.hypot(*((lo + hi) / 2 - at)[1:]) < radius * 1.1 and abs((lo + hi)[0] / 2 - at[0]) < half * 1.7]
        out[k] = np.min([lo for lo, _ in on], 0), np.max([hi for _, hi in on], 0)
    return {k: ((a + b) / 2, (b[1] - a[1]) / 2, (b[0] - a[0]) / 2) for k, (a, b) in out.items()}


def frame(rows, recipe):
    """Metres, -Z forward, origin on the ground between the axles. Returns the wheels in it."""
    for row in rows:
        if recipe["forward"] == "+z":
            row[2], row[3] = row[2] * FLIP, row[3] * FLIP
    found = wheels(rows, recipe["tyres"])
    front = (found["fl"][0] + found["fr"][0]) / 2
    rear = (found["rl"][0] + found["rr"][0]) / 2
    scale = recipe["wheelbase"] / (rear[2] - front[2])
    origin = (front + rear) / 2
    origin[1] = min(at[1] - r for at, r, _ in found.values())
    for row in rows:
        row[2] = (row[2] - origin) * scale
    return {k: ((at - origin) * scale, r * scale, w * scale) for k, (at, r, w) in found.items()}


def part_out(rows, recipe, found):
    """{(part, finish): [(v, n, f)]}, with what turns on its wheel and the lamps by side."""
    groups, plates = {}, []
    for label, finish, v, n, f in rows:
        if not len(f):
            continue
        middle = v[f].mean(1)
        if finish == "plate":
            for some in (middle[:, 2] < 0, middle[:, 2] >= 0):
                if some.any():
                    plates.append(v[np.unique(f[some])])
            continue
        part = np.full(len(f), "body", object)
        role = next((r for r, key in (("wheel", "turns"), ("hub", "still")) if key in recipe and re.search(recipe[key], label)), None)
        if role:
            for k, (at, radius, half) in found.items():
                away = middle - at
                part[(np.hypot(away[:, 1], away[:, 2]) < radius * 1.02) & (np.abs(away[:, 0]) < half * 1.7)] = f"{role}-{k}"
        if finish == "tail" and (middle[:, 2] < 0).any():
            # No car shows red ahead: this is the edge of an amber lens.
            rows.append([label, "turn", v, n, f[middle[:, 2] < 0]])
            f, middle, part = (a[middle[:, 2] >= 0] for a in (f, middle, part))
        kind = np.full(len(f), finish, object)
        if finish == "turn":
            end = np.where(middle[:, 2] < 0, "turn-f", "turn-r").astype(object)
            kind = end + np.where(middle[:, 0] < 0, "l", "r").astype(object)
        for g in np.unique(part.astype(str)):
            for m in np.unique(kind.astype(str)):
                some = (part == g) & (kind == m)
                if some.any():
                    groups.setdefault((g, m), []).append((v, n, f[some]))
    return groups, plates


def measure(groups, pattern):
    """Length over all, width below the windows, where no mirror is, and height, of what `pattern` names. Aerials and racks do not count."""
    p = np.vstack([v[np.unique(f)] for (_, m), L in groups.items() if re.fullmatch(pattern, m) for v, _, f in L])
    whole = np.vstack([v[np.unique(f)] for L in groups.values() for v, _, f in L])
    high = p[:, 1].max()
    return np.array([np.ptp(whole[:, 2]), np.abs(p[p[:, 1] < high * 0.55, 0]).max() * 2, high])


def fit(groups, plates, found, axes, box, size):
    """Bring a body that was drawn too low or too narrow to the published size. Wheels move with it and stay round."""
    axle = np.mean([at[1] for at, _, _ in found.values()])
    wide = size[1] / box[1] if "x" in axes else 1.0
    tall = (size[2] - axle) / (box[2] - axle) if "y" in axes else 1.0

    def body(v):
        return np.c_[v[:, 0] * wide, np.maximum(axle + (v[:, 1] - axle) * tall, np.minimum(v[:, 1], 0.05)), v[:, 2]]

    out = {}
    for (g, m), L in groups.items():
        if g == "body":
            slope = np.array([1 / wide, 1 / tall, 1])
            out[g, m] = [(body(v), n * slope / np.maximum(np.linalg.norm(n * slope, axis=1, keepdims=True), 1e-9), f) for v, n, f in L]
        else:
            shift = np.array([found[g.split("-")[1]][0][0] * (wide - 1), 0, 0])
            out[g, m] = [(v + shift, n, f) for v, n, f in L]
    for at, _, _ in found.values():
        at[0] *= wide
    return out, [body(p) for p in plates]


def weld(v, n, f, bend=25.0):
    """One direction where faces meet at less than `bend` degrees, and one corner instead of several. Some models are drawn in flat faces:
    round tubes show their sides, and nothing can be thinned since no two triangles share a corner. Directions that agree already stay."""
    from scipy.sparse import coo_matrix

    v, n, f = np.asarray(v, float), np.asarray(n, float), np.asarray(f, int)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    weight = np.bincount(f.ravel(), np.repeat(np.linalg.norm(face, axis=1), 3), len(v)) + 1e-12
    _, at = np.unique(np.round(v / 2e-5).astype(np.int64), axis=0, return_inverse=True)
    order = np.argsort(at.ravel(), kind="stable")
    at = at.ravel()[order]
    out = n * weight[:, None]
    # Each corner against the next, the one after it and so on, for as long as any two are in one place.
    for step in range(1, 65):
        same = at[step:] == at[:-step]
        if not same.any():
            break
        a, b = order[step:][same], order[:-step][same]
        near = (n[a] * n[b]).sum(1) > np.cos(np.radians(bend))
        a, b = a[near], b[near]
        for i, j in ((a, b), (b, a)):
            out += coo_matrix((weight[j], (i, j)), (len(v), len(v))) @ n
    n = out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
    _, first, to = np.unique(np.c_[np.round(v / 2e-5), np.round(n / 0.01)].astype(np.int64), axis=0, return_index=True, return_inverse=True)
    f = to.ravel()[f]
    whole = (f != np.roll(f, 1, 1)).all(1)
    return v[first], n[first], f[whole]


def split(v, n, f, longest):
    """Cut long edges in half until none is longer than `longest`. A panel drawn with two triangles has nowhere to hold the shade of the
    gap beside it, and smears it from end to end."""
    v, n, f = np.asarray(v, float), np.asarray(n, float), np.asarray(f, int)
    for _ in range(9):
        a, b = f, np.roll(f, -1, 1)
        long_ = np.linalg.norm(v[a] - v[b], axis=2) > longest
        if not long_.any():
            break
        edge = np.sort(np.stack([a, b], 2)[long_], 1)
        of, at = np.unique(edge, axis=0, return_inverse=True)
        new = np.full(f.shape, -1)
        new[long_] = at.ravel() + len(v)
        way = n[of[:, 0]] + n[of[:, 1]]
        v = np.vstack([v, (v[of[:, 0]] + v[of[:, 1]]) / 2])
        n = np.vstack([n, way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)])
        cuts, out = long_.sum(1), [f[~long_.any(1)]]
        three = cuts == 3
        t, m = f[three], new[three]
        out += [np.c_[t[:, 0], m[:, 0], m[:, 2]], np.c_[m[:, 0], t[:, 1], m[:, 1]], np.c_[m[:, 2], m[:, 1], t[:, 2]], m]
        for k in range(3):
            i, j, l = k, (k + 1) % 3, (k + 2) % 3
            one = (cuts == 1) & long_[:, i]
            t, m = f[one], new[one]
            out += [np.c_[t[:, i], m[:, i], t[:, l]], np.c_[m[:, i], t[:, j], t[:, l]]]
            two = (cuts == 2) & long_[:, i] & long_[:, j]
            t, m = f[two], new[two]
            out += [np.c_[m[:, i], t[:, j], m[:, j]], np.c_[t[:, i], m[:, i], m[:, j]], np.c_[t[:, i], m[:, j], t[:, l]]]
        f = np.vstack(out)
    return v, n, f


def cabin(groups, finishes, found):
    """A dark block from sill to belt. Nobody drew a floor, and light would come through the car and out at its windows."""
    panes = [v[np.unique(f)] for (g, m), L in groups.items() if finishes[m]["kind"] == "glass" and not finishes[m].get("lamp") for v, _, f in L]
    if not panes:
        return
    p = np.vstack(panes)
    front, rear, radius = found["fl"][0][2], found["rl"][0][2], found["fl"][1]
    beside = np.abs(p[:, 0]) > np.abs(p[:, 0]).max() * 0.75
    x = np.abs(p[:, 0]).max() * 0.8
    lo = np.array([-x, radius * 0.9, max(front + radius * 1.1, p[:, 2].min())])
    hi = np.array([x, np.percentile(p[beside, 1], 5) - 0.04, min(rear + radius, p[:, 2].max() - 0.1)])
    # Behind the doors, which on some cars stand far in between the arches.
    for (g, m), L in groups.items():
        for v, _, f in L if g == "body" and finishes[m]["kind"] != "glass" else []:
            middle, c = v[f].mean(1), np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            out = np.abs(middle[:, 0])
            side = (np.abs(c[:, 0]) > 0.8 * np.linalg.norm(c, axis=1)) & (out > x * 0.6) & ((middle > lo) & (middle < hi))[:, 1:].all(1)
            if side.any():
                hi[0] = min(hi[0], out[side].min() - 0.03)
    lo[0] = -hi[0]
    v, n, f = [], [], []
    for axis in range(3):
        for side in (0, 1):
            a, b = (axis + 1) % 3, (axis + 2) % 3
            c = np.empty((4, 3))
            c[:, axis] = (lo, hi)[side][axis]
            c[:, a] = [lo[a], hi[a], hi[a], lo[a]]
            c[:, b] = [lo[b], lo[b], hi[b], hi[b]]
            way = np.zeros(3)
            way[axis] = 2 * side - 1
            f += [[len(v), len(v) + 1, len(v) + 2], [len(v), len(v) + 2, len(v) + 3]] if side else [[len(v), len(v) + 2, len(v) + 1], [len(v), len(v) + 3, len(v) + 2]]
            v += list(c)
            n += [way] * 4
    groups["body", "within"] = [(np.array(v), np.array(n), np.array(f))]
    finishes["within"] = dict(kind="trim", pigment="#0b0b0c", rough=0.9, metal=0.0)


def outside(groups, finishes, tmp, least=0.004):
    """Only what can be seen from outside, facing the way it is seen from. Windows count as walls."""
    clear = [k for k, row in finishes.items() if row["kind"] == "glass" and row.get("lamp")]
    raw = {}
    for key, pieces in groups.items():
        v, n, f = weld(*pack.join(pieces)[:3])
        v, n, f = v.astype(np.float32), n.astype(np.float32), f.astype(np.uint32)
        i = pack.thin(v, n, f, np.ones(len(v), np.float32), 0.00015, 0.03)
        used, i = np.unique(i, return_inverse=True)
        # A pane whose corners are all tucked into its frame would look hidden.
        v, n, f = split(v[used], n[used], i.reshape(-1, 3), 0.07)
        raw[key] = v.astype(np.float32), n.astype(np.float32), f.astype(np.uint32), np.zeros((len(v), 2), np.float32)
    # What an arch hides of a wheel comes round when it rolls.
    alone = sorted({g for g, _ in groups if g.startswith("wheel")})
    plan = dict(reach=6.0, samples=24, clear=clear, ground=[-4, -6, 4, 6], alone=alone)
    there = pack.openness(raw, tmp + "-out", plan)
    back = pack.openness({k: (v, -n, f[:, ::-1], t) for k, (v, n, f, t) in raw.items()}, tmp + "-in", plan)
    kept, gone = {}, 0
    for key, (v, n, f, _) in raw.items():
        if key not in there:
            kept[key] = [(v, n, f)]
            continue
        a, b = there[key][f].max(1), back[key][f].max(1)
        # A panel that was made inside out sees nothing on its own side and the street on the other.
        turned = (a < 0.02) & (b > 0.15)
        if key[0] in alone:
            # Baked alone, both sides of a rim see something. The outer one sees more.
            turned |= b > 1.3 * np.maximum(a, 0.05)
        seen = (a > least) & ~turned
        if seen.any():
            # Scraps of a lining that a stray ray found: small, dim, and joined to nothing that is seen well. They come through the paint
            # of the lighter copies that are drawn from afar. What lines a wheel arch is as dim, but large.
            t = f[seen]
            size = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
            of = islands(v, t)
            brightest = np.zeros(of.max() + 1)
            np.maximum.at(brightest, of, a[seen])
            seen[seen] = (brightest[of] > 0.12) | (np.bincount(of, size)[of] > 0.03)
        gone += int((~seen & ~turned).sum())
        both = [(v, n, f[seen])] if seen.any() else []
        if turned.any():
            both.append((v, -n, f[turned][:, ::-1]))
        if both:
            kept[key] = both
    print("out of sight", gone, "triangles")
    return kept


def sheet_of(recipe, groups, plates, found, box):
    lamp = lambda *names: [np.vstack([v[np.unique(f)] for v, _, f in L]) for (_, m), L in groups.items() if m in names]
    parts = {}
    for k, (at, radius, _) in found.items():
        pivot = [round(float(x), 4) for x in at]
        parts["wheel-" + k] = dict(role="wheel", pivot=pivot, radius=round(float(at[1]), 4))
        if any(g == "hub-" + k for g, _ in groups):
            parts["hub-" + k] = dict(role="hub", pivot=pivot)
    lights = dict(recipe.get("lights", {}))
    if beams := lamp("beam"):
        p = np.vstack(beams)
        # Ahead of the nose. From between the lamps it would shine through the grille.
        nose = min(v[np.unique(f), 2].min() for L in groups.values() for v, _, f in L)
        at = [0, round(float(p[:, 1].mean()), 3), round(float(nose) - 0.02, 3)]
        lights["beam"] = dict(at=at, reach=26.0, low=0.21)
    for end, key in (("front", "turn-fr"), ("rear", "turn-rr")):
        if p := lamp(key):
            p = np.vstack(p)
            lights.setdefault("glow", {})[end] = [round(float(x), 3) for x in p.mean(0) + [0.05, 0, -0.1 if end == "front" else 0.1]]
    hung = [lay(groups, row["at"], row["front"], row.get("size", USUAL)) if "at" in row else row for row in recipe.get("plates", [])]
    if not hung and plates:
        for front in (True, False):
            p = [q for q in plates if (q[:, 2].mean() < 0) == front]
            if p:
                p = np.vstack(p)
                z = p[:, 2].min() - 0.004 if front else p[:, 2].max() + 0.004
                hung.append(dict(center=[0, round(float(np.ptp(p[:, 1]) / 2 + p[:, 1].min()), 3), round(float(z), 3)], size=list(USUAL), tilt=0.0, front=front))
    where = {"driver": recipe["driver"]} if "driver" in recipe else {}
    reach = np.vstack([v[np.unique(f)] for L in groups.values() for v, _, f in L])[:, 2]
    return dict(
        version=1, id=recipe["id"], units="metres, X right, Y up, -Z forward, origin on the ground between the axles",
        size=[round(float(x), 3) for x in box], ends=[round(float(-reach.min()), 3), round(float(reach.max()), 3)], parts=parts, finishes=recipe["finishes"], plates=hung, lights=lights,
        paints=recipe.get("paints", [recipe["finishes"]["paint"]["pigment"]]), share=recipe.get("share", 1.0), credit=credit(recipe["source"]), **where,
    )  # fmt: skip


def lay(groups, at, front, size=USUAL):
    """A number plate at this x, y, flat against whatever is outermost there."""
    t = np.vstack([v[f] for (g, _), L in groups.items() if g == "body" for v, _, f in L]).astype(float)
    out = -1 if front else 1
    t = t[t[:, :, 2].mean(1) * out > 0]
    a, b, c = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    flat = b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0]
    a, b, c, flat = (q[np.abs(flat) > 1e-9] for q in (a, b, c, flat))
    found = []
    for y in np.linspace(-0.5, 0.5, 7) * size[1] + at[1]:
        depth = []
        for x in np.linspace(-0.5, 0.5, 9) * size[0] + at[0]:
            p = np.array([x, y]) - a[:, :2]
            s, u = (p[:, 0] * c[:, 1] - p[:, 1] * c[:, 0]) / flat, (b[:, 0] * p[:, 1] - b[:, 1] * p[:, 0]) / flat
            on = (s >= 0) & (u >= 0) & (s + u <= 1)
            if on.any():
                depth.append(((a[:, 2] + s * b[:, 2] + u * c[:, 2])[on] * out).max())
        if depth:
            found.append((y, max(depth) * out))
    need(len(found) > 1, f"Nothing to hang a plate on at {at}")
    y, z = np.array(found).T
    # Brackets make up for a slanting bumper.
    lean = np.clip(np.polyfit(y, z, 1)[0], -0.14, 0.14)
    # Small things between the rays stand out too.
    p = t.reshape(-1, 3)
    p = p[(np.abs(p[:, :2] - at) < np.array(size) / 2).all(1)]
    z = at[1] * lean + out * (out * (np.r_[z, p[:, 2]] - np.r_[y, p[:, 1]] * lean)).max()
    # car.gd turns it about X, after half a turn about Y for a front one.
    return dict(center=[at[0], at[1], round(float(z) + 0.004 * out, 3)], size=list(size), tilt=round(float(np.arctan(lean * out)), 3), front=front)


def credit(source):
    """The line that a game shows. The licences ask for the title, the author, where it is, the licence and its address, and that it was
    changed."""
    licence = source["licence"].replace("CC-BY-", "CC BY ")
    if licence in LICENCES:
        licence += f" ({LICENCES[licence]})"
    return f'"{source["title"]}" by {source["author"]}, {source["page"].removeprefix("https://")}, {licence}, changed'


def main(recipe_path, model_path, out, tmp="/tmp/adopt"):
    recipe = json.loads(Path(recipe_path).read_text())
    source = recipe["source"]
    need(source["licence"] in FREE, "This licence does not allow a changed copy in a game: " + source["licence"])
    held = hashlib.sha256(Path(model_path).read_bytes()).hexdigest()
    need(held == source["sha256"], "Another file than the recipe was written for: " + held)
    model = Model(model_path)
    rows = sort(model, recipe)
    found = frame(rows, recipe)
    groups, plates = part_out(rows, recipe, found)
    before = sum(len(f) for L in groups.values() for *_, f in L)
    tmp = f"{tmp}-{recipe['id']}"
    box = measure(groups, recipe.get("measured", "paint.*"))
    if recipe.get("fit"):
        print(recipe["id"], "drawn", np.round(box, 3))
        groups, plates = fit(groups, plates, found, recipe["fit"], box, recipe["size"])
        box = measure(groups, recipe.get("measured", "paint.*"))
    miss = [a / b - 1 for a, b in zip(box, recipe["size"])]
    print(recipe["id"], "long, wide, high", np.round(box, 3), "published", recipe["size"], "off by", [f"{100 * m:+.1f}%" for m in miss])
    need(max(map(abs, miss)) < recipe.get("slack", 0.05), "Not the size of the real one")
    groups = outside(groups, recipe["finishes"], tmp)
    cabin(groups, recipe["finishes"], found)
    need(len({k for k, _ in groups} & {f"wheel-{k}" for k in found}) == 4, "A wheel has nothing on it. Look at `turns`")
    sheet = sheet_of(recipe, groups, plates, found, box)
    sheet["finishes"] = {k: v for k, v in sheet["finishes"].items() if any(m == k for _, m in groups)}
    clear = [k for k, row in sheet["finishes"].items() if row["kind"] == "glass"]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    # Paint mirrors its surroundings, so it shows a dent of a third of a millimetre.
    coats = [k for k, row in sheet["finishes"].items() if row["kind"] == "paint"]
    half, end = float(box[1]) / 2, float(box[0]) / 2
    count = pack.write(
        groups, str(out / "body.glb.bin"), usual=0.0005, turn=dict.fromkeys(coats, 0.03), tone=dict.fromkeys(coats, 0.006),
        error=dict.fromkeys(coats, 0.0003) | {"rubber": 0.0012} | recipe.get("error", {}),
        shade=dict(reach=0.7, clear=clear, ground=[-half, -end, half, end], alone=sorted({g for g, _ in groups if g != "body"})),
        covered=0.02, tmp=tmp,
    )  # fmt: skip
    (out / "sheet.json").write_text(json.dumps(sheet, indent=1) + "\n")
    print("from", before, "to", sum(count.values()), "triangles")
    return sheet


if __name__ == "__main__":
    main(*sys.argv[1:4])
