"""A crowd from a few characters: bodies whose bones are rows of a picture, so that a hundred people are a few draws.

    python3 -m tools.people.crowd SPEC.json OUT          from the root of this repository. Needs numpy, Pillow, meshoptimizer

SPEC.json, with paths beside it:
    {"credit": "...",
     "clips": {"walk": {"travel": 1.21, "seconds": 1.2, "frames": 24}, "idle": {"seconds": 6.0, "frames": 24}},
     "poses": {"ride": {"hip": [0, 0.86, 0.22], "hands": [0.31, 1.02, -0.36], "feet": [0.14, 0.33, -0.16], "lean": 8},
               "sit": {"hip": [0, 0.5, 0], "hands": [0.12, 0.62, -0.3], "feet": [0.12, 0.09, -0.42], "lean": 4},
               "ride-vinfast_evo200": "game/assets/bikes/vinfast_evo200/sheet.json#rider"},
     "people": [{"id": "ann", "model": "f03.glb", "clips": {"walk": "clip_f_walk.bin"}, "bones": {"walk": [names]},
                 "maps": {"body": "f03_body_color.webp", "head": "...", "opacity": "..."}, "dark_hair": true}]}

The model is a skinned glTF in metres, Y up, looking along +Z, with materials named *_body, *_head and *_opacity, and the bones of
a Biped, as Microsoft Rocketbox has them. A clip is uint32 frames, uint32 bones, float32 root[frames][3] and int16
quaternion[frames][bones][4]. A pose is worked out here: the limbs reach for the points given, in metres from the ground under
the middle, looking along -Z, with the right side given and the left mirrored. With `grips`, the middle of a bar's end, and `bar`, its
direction outwards, the hand takes hold there, fingers round it. Without them, or if the body has no finger bones, `hands` are the wrists. A scooter says in its sheet where hands and feet go: name the sheet
and `rider` or `pillion`, and call the pose ride-ID or pillion-ID, which streets/fleet.gd looks for.

Writes OUT/crowd.json and for each person ID.crowd.bin (geometry, near and far), ID.bones.bin (half floats, three texels a bone and a
row a frame) and ID.page.bin, a WebP under a name that no importer touches. addons/anka_world/people/crowd.gd draws them.

A helmet is built round every head. crowd.gd shows it on whoever should wear one, and a hat of palm leaves with `"straw_hat": true`.
A person may have somebody else's head: `"head": "m10.glb"`, with the maps of that head. Both must have the same bones. `"skin": true` then
moves the skin of the body to the colour of the face.
"""
import json
import re
import struct
import sys
from pathlib import Path

import meshoptimizer as mo
import numpy as np
from PIL import Image

KEEP = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head"] + [
    f"{side} {part}" for side in "LR" for part in ("Clavicle", "UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot", "Toe0")] + [
    # A thumb, and the four fingers as one, which is all that a hand on a bar or on a knee shows from a few metres.
    f"{side} Finger{part}" for side in "LR" for part in ("0", "01", "2", "21", "22")]
TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
NEAR, FAR = 5200, 900        # triangles
PAGE = 1024


def turn(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def about(axis, angle):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    return turn([*(axis * np.sin(angle / 2)), np.cos(angle / 2)])


def between(a, b):
    """The shortest turn that takes one direction to another."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    axis, c = np.cross(a, b), a @ b
    if np.linalg.norm(axis) < 1e-9: return np.eye(3)
    return about(axis, np.arctan2(np.linalg.norm(axis), c))


class Body:
    def __init__(self, path):
        raw = Path(path).read_bytes()
        n = struct.unpack("<I", raw[12:16])[0]
        self.plan, self.data = json.loads(raw[20:20 + n]), raw[28 + n:]
        self.nodes = self.plan["nodes"]
        self.up = {c: i for i, node in enumerate(self.nodes) for c in node.get("children", [])}
        self.named = {node["name"].replace("_", " "): i for i, node in enumerate(self.nodes)}
        skin = self.plan["skins"][0]
        self.joints = skin["joints"]
        self.inverse = self.read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        # Parents first.
        depth = lambda i: 0 if i not in self.up else 1 + depth(self.up[i])
        self.order = sorted(range(len(self.nodes)), key=depth)

    def read(self, i):
        a = self.plan["accessors"][i]
        view = self.plan["bufferViews"][a["bufferView"]]
        kind = np.dtype(TYPES[a["componentType"]])
        wide = WIDE[a["type"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        step = view.get("byteStride", kind.itemsize * wide)
        rows = np.ndarray((a["count"], wide), kind, self.data, start, (step, kind.itemsize)).copy()
        if a.get("normalized"): rows = rows / np.iinfo(kind).max
        return rows if wide > 1 else rows[:, 0]

    def rest(self):
        """Turn and place of every node to its parent."""
        return ({i: turn(n.get("rotation", [0, 0, 0, 1])) for i, n in enumerate(self.nodes)},
                {i: np.array(n.get("translation", [0, 0, 0]), float) for i, n in enumerate(self.nodes)})

    def world(self, turns, places):
        at = {}
        for i in self.order:
            here = np.eye(4)
            here[:3, :3], here[:3, 3] = turns[i], places[i]
            at[i] = at[self.up[i]] @ here if i in self.up else here
        return at

    def bone(self, name): return self.named["Bip01 " + name]

    def kept(self, joint):
        """The bone of KEEP that carries it."""
        name = lambda: re.sub(r"Finger[1-4]", "Finger2", self.nodes[joint]["name"].replace("_", " ")[6:])
        while name() not in KEEP:
            if joint not in self.up: return 0
            joint = self.up[joint]
        return KEEP.index(name())

    def carrier(self, name):
        """The bone called `name`, or in a body with fewer finger bones the next one towards the hand."""
        while "Bip01 " + name not in self.named: name = name[:-1] if name[-2:].isdigit() else name.split(" ")[0] + " Hand"
        return self.bone(name)

    def skin(self, world):
        """What each kept bone does to a point of the model at rest, looking along -Z."""
        about_ = np.diag([-1.0, 1.0, -1.0, 1.0])
        if not hasattr(self, "still"): self.still = self.world(*self.rest())
        return np.array([(about_ @ world[i] @ np.linalg.inv(self.still[i]))[:3] for i in map(self.carrier, KEEP)])

    def stand(self, v, n, joints, weights):
        """Points and directions of the file, whatever space they are kept in, as the model stands at rest."""
        world = self.world(*self.rest())
        all_ = np.array([world[j] @ self.inverse[k] for k, j in enumerate(self.joints)])
        m = (all_[joints] * weights[..., None, None]).sum(1) / np.maximum(weights.sum(1), 1e-9)[:, None, None]
        v = (m[:, :3, :3] @ v[..., None])[..., 0] + m[:, :3, 3]
        n = (m[:, :3, :3] @ n[..., None])[..., 0]
        return v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def aim(body, turns, places, bone, to, end):
    """Turns a bone so that `end`, further along it, points at `to` in the world."""
    world = body.world(turns, places)
    at = world[bone][:3, 3]
    more = between(world[end][:3, 3] - at, np.asarray(to, float) - at)
    parent = world[body.up[bone]][:3, :3]
    turns[bone] = parent.T @ more @ world[bone][:3, :3]


def reach(body, turns, places, upper, lower, end, to, knee):
    """Two bones to a point, bent towards `knee`."""
    world = body.world(turns, places)
    a, b, c = (world[i][:3, 3] for i in (upper, lower, end))
    one, two = np.linalg.norm(b - a), np.linalg.norm(c - b)
    way = np.asarray(to, float) - a
    far = min(np.linalg.norm(way), (one + two) * 0.995)
    way /= np.linalg.norm(way)
    along = (one * one - two * two + far * far) / (2 * far)
    out = np.asarray(knee, float) - way * (way @ knee)
    out /= np.linalg.norm(out)
    bend = a + way * along + out * max(one * one - along * along, 0) ** 0.5
    aim(body, turns, places, upper, bend, lower)
    aim(body, turns, places, lower, a + way * far, end)


def hold(body, turns, places, side, grip, along, palm, tube, knee):
    """The hand on a bar at `grip`: it lies across the palm just under the knuckles, and the fingers go round it. `along` is the bar's direction towards the
    thumb, `palm` where the palm comes from."""
    unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
    base = lambda a, b: np.stack([unit(a), unit(np.cross(np.cross(a, b), a)), unit(np.cross(a, b))], 1)
    world = body.world(turns, places)
    hand = body.bone(f"{side} Hand")
    p = lambda n: world[body.bone(f"{side} {n}")][:3, 3]
    ahead, across = (p("Finger1") + p("Finger4")) / 2 - p("Hand"), p("Finger1") - p("Finger4")
    along = unit(along)
    out = unit(palm - along * (along @ palm))
    # Fingers at rest are a little bent, towards the palm. It faces the bar, and so the knuckles go over to where they are not a mirror image.
    faces = np.sign(np.cross(ahead, across) @ (p("Finger22") - p("Finger2")))
    over = np.cross(along, -faces * out)
    more = base(over, along) @ base(ahead, across).T
    size = np.linalg.norm(ahead)
    wrist = grip + out * (tube + 0.017) - over * size * 0.82
    first = world[hand][:3, :3]
    reach(body, turns, places, *(body.bone(f"{side} {b}") for b in ("UpperArm", "Forearm", "Hand")), wrist, knee)
    # The forearm's two bones take half of the hand's roll.
    world = body.world(turns, places)
    arm = body.bone(f"{side} Forearm")
    axis = unit(world[hand][:3, 3] - world[arm][:3, 3])
    roll = more @ first @ world[hand][:3, :3].T
    angle = np.arctan2(axis @ [roll[2, 1] - roll[1, 2], roll[0, 2] - roll[2, 0], roll[1, 0] - roll[0, 1]], np.trace(roll) + 1)
    turns[arm] = world[body.up[arm]][:3, :3].T @ about(axis, angle) @ world[arm][:3, :3]
    world = body.world(turns, places)
    turns[hand] = world[body.up[hand]][:3, :3].T @ more @ first
    curl = np.cross(over, -out)
    for joint, bend in (("2", 48), ("21", 62), ("22", 42), ("0", 14), ("01", 26)):
        bone = body.bone(f"{side} Finger{joint}")
        world = body.world(turns, places)
        turns[bone] = world[body.up[bone]][:3, :3].T @ about(curl, np.radians(bend)) @ world[bone][:3, :3]


def posed(how, here):
    """The points of a pose, or those that a scooter's sheet holds."""
    if not isinstance(how, str): return how
    file, who = how.split("#")
    return json.loads((here / file).read_text())[who]


def between_poses(how):
    """A row for each moment of a pose. With `keys`, [[share of the time, what differs then], ...], it goes from one to the next and back to the first."""
    if "keys" not in how: return [how]
    still = {k: v for k, v in how.items() if k not in ("keys", "frames", "seconds")}
    keys = [(at, {**still, **more}) for at, more in how["keys"]]
    keys.append((1.0, keys[0][1]))
    out = []
    for i in range(how["frames"]):
        t = i / how["frames"]
        k = max(j for j, (at, _) in enumerate(keys[:-1]) if at <= t)
        (a, one), (b, two) = keys[k], keys[k + 1]
        f = (t - a) / (b - a)
        f = f * f * (3 - 2 * f)
        out.append({name: (np.asarray(one[name], float) * (1 - f) + np.asarray(two[name], float) * f) if name in two and not isinstance(one[name], str) else one[name] for name in one})
    return out


def pose(body, how):
    turns, places = body.rest()
    root = body.named["Bip01"]
    world = body.world(turns, places)
    hip = world[body.bone("Pelvis")][:3, 3]
    # Points are given looking along -Z, the model looks along +Z.
    flip = lambda p: np.array([-p[0], p[1], -p[2]], float)
    places[root] = places[root] + flip(how["hip"]) - hip
    spine = body.bone("Spine")
    world = body.world(turns, places)
    lean = about([1, 0, 0], np.radians(how.get("lean", 0)))
    turns[spine] = world[body.up[spine]][:3, :3].T @ lean @ world[spine][:3, :3]
    head = body.bone("Neck")
    world = body.world(turns, places)
    # The face looks ahead, or `nod` degrees down and `look` degrees to the left.
    turns[head] = world[body.up[head]][:3, :3].T @ about([0, 1, 0], np.radians(how.get("look", 0))) @ about([1, 0, 0], np.radians(how.get("nod", 0))) @ lean.T @ world[head][:3, :3]
    for side, sign in (("R", 1), ("L", -1)):
        mirror = lambda p: flip([p[0] * sign, p[1], p[2]])
        bar = "grips" in how and all(f"Bip01 {side} Finger{f}" in body.named for f in ("0", "01", "1", "2", "21", "22", "4"))
        if bar: hold(body, turns, places, side, mirror(how["grips"]), -mirror(how.get("bar", [1, 0, 0])), mirror([0, 0.98, 0.20]), how.get("tube", 0.017), flip([sign * 0.55, -1, 0.25]))
        else: reach(body, turns, places, *(body.bone(f"{side} {b}") for b in ("UpperArm", "Forearm", "Hand")), flip(how["right" if side == "R" else "left"]) if ("right" if side == "R" else "left") in how else mirror(how["hands"]), flip([sign * 0.55, -1, 0.25]))
        reach(body, turns, places, *(body.bone(f"{side} {b}") for b in ("Thigh", "Calf", "Foot")), mirror(how["feet"]), flip([sign * how.get("knees", 0.18), 0.8, -1]))
        # Soles level.
        foot = body.bone(f"{side} Foot")
        world = body.world(turns, places)
        toe = world[body.bone(f"{side} Toe0")][:3, 3] - world[foot][:3, 3]
        aim(body, turns, places, foot, world[foot][:3, 3] + flip([sign * 0.02, -abs(toe[1]) * 0 - 0.055, -0.13]), body.bone(f"{side} Toe0"))
        hand = body.bone(f"{side} Hand")
        world = body.world(turns, places)
        fingers = body.named.get(f"Bip01 {side} Finger2")
        if not bar and fingers is not None and "grip" in how: aim(body, turns, places, hand, world[hand][:3, 3] + flip([-sign * 0.15, *how["grip"]]), fingers)
    return body.skin(body.world(turns, places))


def clip(body, path, names, count):
    """A recorded one, `count` rows of it without the last, which repeats the first."""
    raw = Path(path).read_bytes()
    frames, bones = struct.unpack("<II", raw[:8])
    root = np.frombuffer(raw, "<f4", frames * 3, 8).reshape(-1, 3)
    quats = np.frombuffer(raw, "<i2", frames * bones * 4, 8 + frames * 12).reshape(frames, bones, 4).astype(float)
    out = []
    for i in range(count):
        t = i * (frames - 1) / count
        a, f = int(t), t % 1
        turns, places = body.rest()
        for k, name in enumerate(names):
            node = body.named.get(name.replace("_", " "))
            if node is None: continue
            p, q = quats[a, k], quats[min(a + 1, frames - 1), k]
            turns[node] = turn(p + ((q if p @ q >= 0 else -q) - p) * f)
        places[body.named["Bip01"]] = root[a] + (root[min(a + 1, frames - 1)] - root[a]) * f
        out.append(body.skin(body.world(turns, places)))
    return out


def helmet(top, middle, wide, deep):
    """Half a shell with a small peak, as most people here wear one. Looks along +Z as the model does."""
    V, F = [], []
    rings, spokes = 9, 24
    for i in range(rings + 1):
        for j in range(spokes):
            a = j / spokes * 2 * np.pi
            face = np.cos(a)                                      # 1 at the front
            low = np.radians(97 + 10 * -face)                     # lower at the back than over the eyes
            t = low * i / rings
            V.append([np.sin(t) * np.sin(a) * wide, np.cos(t) * (top - middle[1]), np.sin(t) * np.cos(a) * deep + (0.045 if i == rings and face > 0.72 else 0)])
    for i in range(rings):
        for j in range(spokes):
            a, b = i * spokes + j, i * spokes + (j + 1) % spokes
            F += [[a, a + spokes, b], [b, a + spokes, b + spokes]]
    v = np.array(V) + middle
    f = np.array([t for t in F if len(set(t)) == 3])
    n = (v - middle) / np.array([wide, top - middle[1], deep]) ** 2
    return v, n / np.linalg.norm(n, axis=1, keepdims=True), f


def straw_hat(top, middle):
    """A cone of palm leaves as wide as the shoulders, tied under the chin. Both sides of it are seen."""
    V, N, F = [], [], []
    peak, rim, low, spokes = top + 0.125, 0.205, top - 0.052, 20
    for side in (1, -1):
        at = len(V)
        for i in range(4):
            r = rim * i / 3
            for j in range(spokes):
                a = j / spokes * 2 * np.pi
                V.append([np.sin(a) * r, peak + (low - peak) * i / 3 - (0.006 if side < 0 else 0), np.cos(a) * r + middle[2]])
                N.append([side * np.sin(a) * 0.62, side * 0.78, side * np.cos(a) * 0.62])
        for i in range(3):
            for j in range(spokes):
                a, b = at + i * spokes + j, at + i * spokes + (j + 1) % spokes
                for t in ([a, a + spokes, b], [b, a + spokes, b + spokes]): F.append(t if side > 0 else t[::-1])
    return np.array(V), np.array(N), np.array(F)


def geometry(body):
    out = []
    for one in body.plan["meshes"][0]["primitives"]:
        at = one["attributes"]
        name = body.plan["materials"][one["material"]]["name"]
        part = next((k for k, w in enumerate(("body", "head", "opacity")) if name.endswith(w)), 0)
        uv = body.read(at["TEXCOORD_0"]).astype(float)
        joints, weights = body.read(at["JOINTS_0"]), body.read(at["WEIGHTS_0"]).astype(float)
        carried = np.array([body.kept(j) for j in body.joints])[joints.astype(int)]
        out.append((*body.stand(body.read(at["POSITION"]).astype(float), body.read(at["NORMAL"]).astype(float), joints.astype(int), weights), uv, carried, weights, body.read(one["indices"]).reshape(-1, 3), part))
    return out


def page(spec, here):
    """Body, head and hair in one picture: the body takes the left half, head and hair the right one, one above the other."""
    sheet = Image.new("RGBA", (PAGE, PAGE), (90, 80, 70, 255))
    read = lambda k: Image.open(here / spec["maps"][k]).convert("RGBA")
    solid = lambda im: Image.merge("RGBA", (*im.convert("RGB").split(), Image.new("L", im.size, 255)))
    dark = lambda im: Image.merge("RGBA", (*[c.point(lambda v: int(v * 0.36)) for c in im.split()[:3]], im.split()[3]))
    half = PAGE // 2
    skin = read("body")
    if spec.get("skin"):
        # What is skin on both: lit, and much redder than it is green, which khaki is not.
        def bare(image):
            rgb = np.asarray(image.convert("RGB")).astype(float)
            return rgb, np.clip((rgb[..., 0] / np.maximum(rgb[..., 1], 1) - 1.17) / 0.08, 0, 1) * np.clip((rgb.mean(-1) - 60) / 40, 0, 1) * (rgb[..., 0] < rgb[..., 1] * 1.9) * (rgb[..., 1] > rgb[..., 2])
        (rgb, on), (face, there) = bare(skin), bare(read("head"))
        mean = lambda c, w: (c * w[..., None]).sum((0, 1)) / max(w.sum(), 1)
        rgb = rgb * (1 + on[..., None] * (mean(face, there) / np.maximum(mean(rgb, on), 1) - 1))
        skin = Image.fromarray(rgb.clip(0, 255).astype(np.uint8), "RGB")
    sheet.paste(solid(skin).resize((half, PAGE), Image.LANCZOS), (0, 0))
    sheet.paste(solid(read("head")).resize((half, half), Image.LANCZOS), (half, 0))
    if "opacity" in spec["maps"]:
        hair = read("opacity").resize((half, half), Image.LANCZOS)
        # Colour under what is clear, or every edge gets a light seam.
        flat = np.asarray(hair).astype(float)
        some = flat[flat[..., 3] > 128][:, :3].mean(0) if (flat[..., 3] > 128).any() else np.array([30, 25, 22])
        a = flat[..., 3:] / 255
        flat[..., :3] = flat[..., :3] * np.minimum(a * 1.6, 1) + some * (1 - np.minimum(a * 1.6, 1))
        hair = Image.fromarray(flat.clip(0, 255).astype(np.uint8), "RGBA")
        sheet.paste(dark(hair) if spec.get("dark_hair") else hair, (half, half))
    return sheet


SPOT = [(0, 0, 0.5, 1), (0.5, 0, 0.5, 0.5), (0.5, 0.5, 0.5, 0.5)]


def simple(v, f, most):
    if len(f) <= most: return f
    out = np.zeros(f.size, np.uint32)
    _, first, back = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    n = mo.simplify(out, f.astype(np.uint32).ravel().copy(), v.astype(np.float32).copy(), target_index_count=most * 3, target_error=0.06, options=mo.SIMPLIFY_PRUNE)
    return out[:n].reshape(-1, 3)


def person(spec, whole, here, out):
    body = Body(here / spec["model"])
    parts = geometry(body)
    if "head" in spec: parts = [p for p in parts if p[6] == 0] + [p for p in geometry(Body(here / spec["head"])) if p[6] != 0]
    rows, frames, at = {}, [], 0
    for name, row in whole["clips"].items():
        if name not in spec["clips"]: continue
        made = clip(body, here / spec["clips"][name], spec["bones"][name], row["frames"])
        rows[name] = {"from": at, "frames": len(made), "seconds": spec.get("seconds", {}).get(name, row["seconds"]), "travel": spec.get("travel", {}).get(name, row.get("travel", 0))}
        frames += made
        at += len(made)
    for name, how in whole.get("poses", {}).items():
        made = [pose(body, one) for one in between_poses(how)]
        rows[name] = {"from": at, "frames": len(made), "seconds": how.get("seconds", 1.0), "travel": 0}
        frames += made
        at += len(made)
    np.array(frames).reshape(at, len(KEEP) * 3, 4).astype("<f2").tofile(out / f"{spec['id']}.bones.bin")
    # The head at rest, for the helmet.
    crown = [p for p in parts if p[6] == 1][0]
    on = (crown[3] == KEEP.index("Head")).any(1)
    skull = crown[0][on]
    top = skull[:, 1].max()
    high = skull[skull[:, 1] > top - 0.17]
    middle = np.array([0, top - 0.115, (high[:, 2].min() + high[:, 2].max()) / 2 - 0.004])
    wide, deep = np.abs(high[:, 0]).max() * 0.94 + 0.016, (high[:, 2].max() - high[:, 2].min()) / 2 * 0.97 + 0.016
    caps = [(helmet(top + 0.03, middle, wide, deep), 1.0)] + ([(straw_hat(top, middle), 0.5)] if spec.get("straw_hat") else [])
    total = sum(len(p[5]) for p in parts)
    index, blob = {"person": spec["id"], "clips": rows, "bones": len(KEEP), "rows": at, "height": float(top), "levels": []}, bytearray()
    for most in (NEAR, FAR):
        V, N, T, J, W, H, F, o = [], [], [], [], [], [], [], 0
        for v, n, uv, j, w, f, part in parts:
            f = simple(v, f, max(60, int(most * len(f) / total)))
            used, back = np.unique(f, return_inverse=True)
            x, y, a, b = SPOT[part]
            V.append(v[used]); N.append(n[used]); J.append(j[used]); W.append(w[used])
            T.append(np.clip(uv[used] % 1.0001, 0.002, 0.998) * [a, b] + [x, y])
            H.append(np.zeros(len(used)))
            F.append(back.reshape(-1, 3) + o)
            o += len(used)
        for (v, n, f), flag in caps:
            V.append(v); N.append(n); T.append(np.full((len(v), 2), 0.25)); H.append(np.full(len(v), flag))
            J.append(np.full((len(v), 4), KEEP.index("Head"))); W.append(np.tile([1.0, 0, 0, 0], (len(v), 1)))
            F.append(f + o)
            o += len(v)
        v, n, t, j, w, h, f = np.vstack(V), np.vstack(N), np.vstack(T), np.vstack(J), np.vstack(W), np.concatenate(H), np.vstack(F)
        w = np.round(w / np.maximum(w.sum(1, keepdims=True), 1e-9) * 255)
        w[:, 0] += 255 - w.sum(1)
        level = {"vertices": len(v), "triangles": len(f)}
        for key, a in (("position", v.astype("<f4")), ("normal", n.astype("<f4")), ("uv", t.astype("<f4")), ("joints", j.astype(np.uint8)), ("weights", w.astype(np.uint8)),
                       ("helmet", np.repeat((h * 255).astype(np.uint8)[:, None], 4, 1)), ("index", f[:, ::-1].astype("<i4"))):
            level[key] = [len(blob), a.nbytes]
            blob += np.ascontiguousarray(a).tobytes()
        index["levels"].append(level)
    (out / f"{spec['id']}.crowd.bin").write_bytes(blob)
    page(spec, here).save(out / f"{spec['id']}.page.bin", "WEBP", quality=88, method=6)
    print(spec["id"], total, "triangles to", [l["triangles"] for l in index["levels"]], at, "rows of bones,", f"{top:.2f} m high")
    return index


def main(spec, out):
    spec, out = Path(spec), Path(out)
    whole = json.loads(spec.read_text())
    out.mkdir(parents=True, exist_ok=True)
    whole["poses"] = {name: posed(how, spec.parent) for name, how in whole.get("poses", {}).items()}
    made = [person(p, whole, (spec.parent / whole.get("folder", ".")).resolve(), out) for p in whole["people"]]
    (out / "crowd.json").write_text(json.dumps({"version": 1, "credit": whole["credit"], "people": made}) + "\n")


if __name__ == "__main__": main(*sys.argv[1:3])
