"""Seat a rigged person at given points: a driver at the wheel, a rider on a scooter, a guest on a chair.

    BLENDER=... python3 tools/people/seat.py RECIPE.json SOURCES OUT

The recipe names the person's files (with their SHA-256) below SOURCES, and the pose. All points are metres from the point between the
eyes, X right, Y up, -Z ahead, as in a car. Writes OUT/person.glb.bin, one still mesh with its shade baked, and OUT/person.webp.bin, its
one picture. COLOR_0.r is the open sky, COLOR_0.g how far a corner goes with the head: people/seated.gd turns the head with it.

    "pose": {"lean": 24, "head": 4, "feet": [[-0.17, -0.9, -0.9], [0.17, -0.9, -0.9]],
             "wheel": {"at": [0, -0.3, -0.51], "tilt": 24, "radius": 0.175, "tube": 0.0155, "hands": [-62, 62]}}

`lean` tips the back, in degrees from upright, and `head` what is left of it at the head. `hands` are where they hold the wheel, in degrees from the top.
Instead of a wheel, `"grips": [{"at": [x, y, z], "along": [x, y, z], "tube": 0.017}, ...]` holds bars, left and right, `along` pointing to the
thumb. Leave both out and give `"hands": [[x, y, z], ...]` for hands that lie on something.
`"chair": true` adds a car seat as a part of its own. `"below"` drops what is deeper than that under the eyes: nobody sees a driver's legs.
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vehicles import pack

# In a person's own frame at rest: faces +Z, left is +X.
FLIP = np.array([-1.0, 1.0, -1.0])
SIDES = (("L", 1), ("R", -1))
unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)


def read(source, name, tmp):
    out = Path(tmp) / (name + ".npz")
    script = Path(__file__).resolve().parent / "read_fbx.py"
    command = [os.environ.get("BLENDER", "blender"), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script), "--", str(source), str(out)]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    z = dict(np.load(out))
    z["n"] = directions(z["v"], z["f"], z["n"])
    return z


def directions(v, f, n):
    """Some corners come without a direction, or with one that is no number. They take that of their triangles."""
    size = np.linalg.norm(n, axis=1, keepdims=True)
    flat = np.zeros_like(n)
    np.add.at(flat, f, np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, None])
    n = np.where(size > 1e-6, n, flat)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def about(axis, angle):
    x, y, z = unit(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k


def frame(ahead, side):
    """Columns: along the bone, across it as near to `side` as can be, and the third."""
    a = unit(ahead)
    b = unit(np.asarray(side) - a * np.dot(a, side))
    return np.c_[a, b, np.cross(a, b)]


class Rig:
    """Bones that are turned one after another, from the hips out. `turn[i]` and `at[i]` are where bone i has got to."""

    def __init__(self, z):
        self.names = [str(n).removeprefix("Bip01 ") for n in z["names"]]
        self.parent, self.rest = z["parent"], z["at"][:, :3, 3].copy()
        self.turn, self.at = np.tile(np.eye(3), (len(self.names), 1, 1)), self.rest.copy()

    def of(self, name):
        return self.names.index(name)

    def below(self, i):
        out = [i]
        for k in range(len(self.names)):
            if self.parent[k] in out and k not in out:
                out.append(k)
        return out

    def set(self, name, turn):
        """Turn a bone to `turn` from its rest, and everything that hangs on it along with it."""
        i = self.of(name)
        by = turn @ self.turn[i].T
        for k in self.below(i):
            self.at[k] = self.at[i] + by @ (self.at[k] - self.at[i])
            self.turn[k] = by @ self.turn[k]

    def reach(self, bones, target, pole):
        """Two bones to a point, bent towards `pole`. Returns how far short they fall."""
        a, b, c = (self.of(n) for n in bones)
        upper, lower = np.linalg.norm(self.rest[b] - self.rest[a]), np.linalg.norm(self.rest[c] - self.rest[b])
        way = target - self.at[a]
        far = np.clip(np.linalg.norm(way), abs(upper - lower) + 1e-3, (upper + lower) * 0.998)
        ahead = unit(way)
        bend = unit(pole - ahead * np.dot(ahead, pole))
        along = (upper**2 + far**2 - lower**2) / (2 * far)
        knee = self.at[a] + ahead * along + bend * np.sqrt(max(upper**2 - along**2, 0))
        end = self.at[a] + ahead * far
        # The way it bends at rest stays the inside of the elbow or knee.
        hinge = np.cross(self.rest[b] - self.rest[a], self.rest[c] - self.rest[b])
        if np.linalg.norm(hinge) < 1e-4 * upper * lower:
            # Stretched at rest. Elbows are behind the arm and knees ahead of the leg, as `pole` is.
            hinge = np.cross([0, 0, np.sign(pole[2])], self.rest[c] - self.rest[a])
        now = np.cross(knee - self.at[a], end - knee)
        self.set(bones[0], frame(knee - self.at[a], now) @ frame(self.rest[b] - self.rest[a], hinge).T)
        self.set(bones[1], frame(end - knee, now) @ frame(self.rest[c] - self.rest[b], hinge).T)
        return np.linalg.norm(way) - far

    def pose(self, v, n, weight):
        w = weight[:, :, None]
        there = np.zeros_like(v)
        way = np.zeros_like(n)
        for i in np.flatnonzero(weight.max(0) > 0):
            there += w[:, i] * ((v - self.rest[i]) @ self.turn[i].T + self.at[i])
            way += w[:, i] * (n @ self.turn[i].T)
        return there, way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)


def hold(rig, side, way, at, along, out, tube, curl=1.0):
    """The hand on a bar at `at`. `along` runs to the thumb, `out` is where the palm comes from. `way` is 1 for the left hand."""
    hand = f"{side} Hand"
    p = lambda n: rig.rest[rig.of(f"{side} {n}")]
    # At rest: from the wrist to the knuckles, and across them to the thumb.
    knuckles = (p("Finger1") + p("Finger4")) / 2
    ahead, across = knuckles - p("Hand"), p("Finger1") - p("Finger4")
    along = unit(along)
    out = unit(out - along * np.dot(out, along))
    # The bar lies across the palm, just under the knuckles, and the fingers go on over it. Which way that is follows from the thumb.
    over = np.cross(along, out) * -way
    turn = frame(over, along) @ frame(ahead, across).T
    size = np.linalg.norm(ahead)
    wrist = at + out * (tube + 0.017) - unit(over) * size * 0.82
    pole = np.array([way * 0.55, -1.0, -0.25])
    short = rig.reach([f"{side} UpperArm", f"{side} Forearm", f"{side} Hand"], wrist, pole)
    # Half of the hand's roll is taken by the forearm, as the two bones in it do.
    arm = rig.turn[rig.of(f"{side} Forearm")]
    axis = unit(rig.at[rig.of(hand)] - rig.at[rig.of(f"{side} Forearm")])
    roll = turn @ arm.T
    angle = np.arctan2(np.dot(axis, [roll[2, 1] - roll[1, 2], roll[0, 2] - roll[2, 0], roll[1, 0] - roll[0, 1]]), np.trace(roll) + 1)
    rig.set(f"{side} Forearm", about(axis, angle) @ arm)
    rig.set(hand, turn)
    # Fingers close round the bar about its own line.
    for finger in "1234":
        for joint, bend in (("", 48), ("1", 62), ("2", 42)):
            name = f"{side} Finger{finger}{joint}"
            rig.set(name, about(along, -way * np.radians(bend * curl)) @ rig.turn[rig.of(name)])
    for joint, bend in (("", 14), ("1", 22), ("2", 24)):
        name = f"{side} Finger0{joint}"
        rig.set(name, about(along, -way * np.radians(bend * curl)) @ rig.turn[rig.of(name)])
    return short


def seat(z, pose):
    """The person's corners and directions in the pose, in the car's frame, and how far each goes with the head."""
    rig = Rig(z)
    lean, head = np.radians(pose.get("lean", 0)), np.radians(pose.get("head", 0))
    # Leaning back is a turn that takes up towards -Z. The back straightens on the way up.
    for k, name in enumerate(("Pelvis", "Spine", "Spine1", "Spine2")):
        rig.set(name, about([1, 0, 0], -lean * (1 + 0.1 * (1 - k))))
    rig.set("Neck", about([1, 0, 0], -(lean + head) / 2))
    rig.set("Head", about([1, 0, 0], -head))
    eyes = (rig.at[rig.of("LEye")] + rig.at[rig.of("REye")]) / 2
    rig.at -= eyes
    there = lambda p: np.asarray(p, float) * FLIP
    short = {}
    grips = list(pose.get("grips", []))
    if ring := pose.get("wheel"):
        tilt = np.radians(ring["tilt"])
        # The wheel's own axes: to its top, and out of it to the driver.
        top, face = np.array([0, np.cos(tilt), np.sin(tilt)]), np.array([0, np.sin(tilt), -np.cos(tilt)])
        for angle, way in zip(np.radians(ring["hands"]), (1, -1)):
            r = top * np.cos(angle) + np.array([-1, 0, 0]) * np.sin(angle)
            up = -top * np.sin(angle) + np.array([-1, 0, 0]) * np.cos(angle)
            grips.append(dict(at=(there(ring["at"]) + r * ring["radius"]) * FLIP, along=up * way * FLIP, tube=ring["tube"], out=(r * 0.75 + face * 0.65) * FLIP))
    for (side, way), row in zip(SIDES, grips):
        out = there(row.get("out", [0, 0.4, 1]))
        short[side + " hand"] = hold(rig, side, way, there(row["at"]), there(row["along"]), out, row["tube"])
    for (side, way), at in zip(SIDES, pose.get("hands", [])):
        short[side + " hand"] = rig.reach([f"{side} UpperArm", f"{side} Forearm", f"{side} Hand"], there(at), np.array([way * 0.6, -1.0, -0.4]))
    for (side, way), at in zip(SIDES, pose["feet"]):
        short[side + " foot"] = rig.reach([f"{side} Thigh", f"{side} Calf", f"{side} Foot"], there(at), np.array([way * 0.12, 1.0, 0.35]))
        rig.set(f"{side} Foot", about([1, 0, 0], np.radians(pose.get("toes", -20))))
    v, n = rig.pose(z["v"], z["n"], z["weight"])
    goes = z["weight"][:, rig.below(rig.of("Head"))].sum(1) + z["weight"][:, rig.of("Neck")] * 0.5
    spots = {k: rig.at[rig.of(k)] * FLIP for k in ("Neck", "Pelvis", "Spine2", "Head")}
    return v * FLIP, n * FLIP, np.clip(goes, 0, 1), spots, short


def ring(at, tilt, radius, tube, around=40, section=8):
    """A steering wheel with its spokes and boss, plain and dark."""
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, around, False), np.linspace(0, 2 * np.pi, section, False), indexing="ij")
    out = np.stack([np.sin(a), np.cos(a), a * 0], -1)
    n = out * np.cos(b)[..., None] + np.array([0, 0, 1]) * np.sin(b)[..., None]
    v = out * radius + n * tube
    i = np.arange(around * section).reshape(around, section)
    q = [np.stack([i, np.roll(i, -1, 0), np.roll(np.roll(i, -1, 0), -1, 1), np.roll(i, -1, 1)], -1).reshape(-1, 4)]
    f = np.vstack([np.vstack(q)[:, [0, 2, 1]], np.vstack(q)[:, [0, 3, 2]]])
    V, N, F = [v.reshape(-1, 3)], [n.reshape(-1, 3)], [f]
    for x, y, sx, sy in ((0, 0, 0.06, 0.045), (-radius / 2, 0, radius / 2, 0.018), (radius / 2, 0, radius / 2, 0.018), (0, -radius / 2, 0.018, radius / 2)):
        o = sum(map(len, V))
        V.append(np.array([[x + i * sx, y + j * sy, 0.004] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
        N.append(np.tile([0.0, 0, 1], (4, 1)))
        F.append(np.array([[0, 1, 2], [0, 2, 3]]) + o)
        V.append(V[-1] - [0, 0, 0.012]), N.append(-N[-1]), F.append(np.array([[0, 2, 1], [0, 3, 2]]) + o + 4)
    t = np.radians(tilt)
    turn = np.array([[1, 0, 0], [0, np.cos(t), np.sin(t)], [0, -np.sin(t), np.cos(t)]])
    return np.vstack(V) @ turn.T + at, np.vstack(N) @ turn.T, np.vstack(F)


def cushion(at, size, lean, square=0.35, steps=(20, 12)):
    """A padded block: the back of a car seat, or what the head leans on."""
    a, b = np.meshgrid(np.linspace(-np.pi, np.pi, steps[0], False), np.linspace(-np.pi / 2, np.pi / 2, steps[1]), indexing="ij")
    p = lambda t, e: np.sign(t) * np.abs(t) ** e
    ball = lambda e: np.stack([p(np.cos(b), e) * p(np.cos(a), e), p(np.sin(b), e), p(np.cos(b), e) * p(np.sin(a), e)], -1).reshape(-1, 3)
    half = np.array(size) / 2
    v, n = ball(square) * half, ball(2 - square) / half
    i = np.arange(steps[0] * steps[1]).reshape(steps)
    j = np.roll(i, -1, 0)
    f = np.vstack([np.stack([i[:, :-1], i[:, 1:], j[:, 1:]], -1).reshape(-1, 3), np.stack([i[:, :-1], j[:, 1:], j[:, :-1]], -1).reshape(-1, 3)])
    turn = about([1, 0, 0], np.radians(lean))
    return v @ turn.T + at, n / np.linalg.norm(n, axis=1, keepdims=True) @ turn.T, f


def padded(im):
    """Black where nothing was painted shows as a hole wherever a corner reaches a little too far. Such places take the colour beside them."""
    from scipy import ndimage

    a = np.asarray(im.convert("RGBA")).copy()
    bare = ndimage.binary_opening(a[..., :3].max(2) <= 6, iterations=2)
    painted = ~ndimage.binary_dilation(bare, iterations=2) & (a[..., 3] > 200)
    if bare.any() and painted.any():
        near = ndimage.distance_transform_edt(~painted, return_distances=False, return_indices=True)
        a[bare, :3] = a[..., :3][tuple(near)][bare]
    return Image.fromarray(a) if im.mode == "RGBA" else Image.fromarray(a[..., :3])


def picture(files, texels, pad=False):
    """The person's pictures side by side, and a dark strip under them for what is not the person."""
    out = Image.new("RGBA", (texels * len(files), texels + 16), (22, 22, 24, 255))
    for k, path in enumerate(files):
        im = padded(Image.open(path)) if pad else Image.open(path)
        clear = im.mode == "RGBA"
        im = im.convert("RGBA")
        if clear:
            # Hair keeps its colour where it is cut away, or its edges would be drawn with the backdrop's.
            a = np.asarray(im).astype(float)
            solid = a[..., 3] > 200
            a[~solid, :3] = a[solid, :3].mean(0)
            im = Image.fromarray(a.astype(np.uint8))
        # Colour and cut apart: resized together, whatever is cut away would turn black.
        small = im.convert("RGB").resize((texels, texels), Image.LANCZOS)
        small.putalpha(im.getchannel("A").resize((texels, texels), Image.LANCZOS))
        out.paste(small, (texels * k, 0))
    return out


def main(recipe_path, sources, out, tmp="/tmp/seat"):
    recipe = json.loads(Path(recipe_path).read_text())
    files = {k: Path(sources) / Path(row["path"]).name for k, row in recipe["files"].items()}
    for k, row in recipe["files"].items():
        held = hashlib.sha256(files[k].read_bytes()).hexdigest()
        if held != row["sha256"]:
            raise SystemExit(f"{files[k]} is not the file that the recipe was written for: {held}")
    Path(tmp).mkdir(exist_ok=True)
    z = read(files["model"], recipe["id"], tmp)
    pose = recipe["pose"]
    v, n, goes, spots, short = seat(z, pose)
    print(recipe["id"], {k: p.round(2).tolist() for k, p in spots.items()}, {k: round(float(q), 3) for k, q in short.items() if q > 0.01} or "reaches everything")
    # Hair on cards is a part of its own. Cropped hair has none.
    order = [next((i for i, m in enumerate(z["materials"]) if str(m).endswith(k)), -1) for k in ("body", "head", "opacity")]
    legs = z["weight"][:, [i for i, name in enumerate(z["names"]) if "Thigh" in str(name) or "Calf" in str(name) or "Foot" in str(name) or "Toe" in str(name)]].sum(1)
    texels = recipe.get("texels", 384)
    wide, high = texels * len([k for k in files if k != "model"]), texels + 16
    dark = [0.5, 1 - 8 / high, 0]
    groups = []
    for k, m in enumerate(order):
        f = z["f"][z["of"] == m]
        if "below" in pose:
            f = f[(v[f][:, :, 1].max(1) > -pose["below"]) & (legs[f].max(1) < 0.6)]
        if not len(f):
            continue
        uv = z["uv"] % 1.0001
        uv = np.c_[(k + np.clip(uv[:, 0], 0.002, 0.998)) * texels / wide, np.clip(1 - uv[:, 1], 0.002, 0.998) * texels / high]
        groups.append((v, n, f, np.c_[uv, goes]))
    if w := pose.get("wheel"):
        a, b, c = ring(np.array(w["at"]), w["tilt"], w["radius"], w["tube"])
        groups.append((a, b, c, np.tile(dark, (len(a), 1))))
    groups = {("person", "person"): groups}
    if pose.get("chair"):
        # A car seat behind the back that leans on it, and what the head would lean on.
        up = unit(spots["Spine2"] - spots["Pelvis"])
        behind = np.cross([1, 0, 0], up)
        lean = np.degrees(np.arctan2(up[2], up[1]))
        back = cushion(spots["Pelvis"] + up * 0.27 + behind * 0.2, [0.5, 0.68, 0.13], lean)
        rest = cushion(spots["Pelvis"] + up * 0.72 + behind * 0.17, [0.27, 0.19, 0.1], lean * 0.8, 0.5)
        groups["chair", "person"] = [(a, b, c, np.tile(dark, (len(a), 1))) for a, b, c in (back, rest)]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    count = pack.write(groups, str(out / "person.glb.bin"), usual=recipe.get("error", 0.0015), turn=dict(person=0.02), mapped=("person",),
        shade=dict(reach=0.5, clear=[], ground=[-0.6, -0.6, 0.6, 0.6]), tmp=f"{tmp}/{recipe['id']}")  # fmt: skip
    picture([files[k] for k in ("body", "head", "hair") if k in files], texels).save(out / "person.webp.bin", "WEBP", quality=86, method=6, exact=True)
    return count


if __name__ == "__main__":
    main(*sys.argv[1:4])
