"""tools/people/crowd.py on a made-up body of sticks: python3 tests/crowd.py WORK"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.people import crowd

# Bone, what carries it, and where it is on somebody who stands with hanging arms and looks along +Z. Left is +X.
BONES = [("Pelvis", None, (0, 0.92, 0)), ("Spine", "Pelvis", (0, 1.02, 0)), ("Spine1", "Spine", (0, 1.14, 0)), ("Spine2", "Spine1", (0, 1.27, 0)), ("Neck", "Spine2", (0, 1.45, 0)), ("Head", "Neck", (0, 1.53, 0))]
for side, x in (("L", 1), ("R", -1)):
    BONES += [(f"{side} Clavicle", "Neck", (0.05 * x, 1.42, 0)), (f"{side} UpperArm", f"{side} Clavicle", (0.18 * x, 1.41, 0)), (f"{side} Forearm", f"{side} UpperArm", (0.2 * x, 1.13, 0)),
              (f"{side} Hand", f"{side} Forearm", (0.21 * x, 0.88, 0.02)), (f"{side} Finger2", f"{side} Hand", (0.21 * x, 0.79, 0.02)), (f"{side} Finger21", f"{side} Finger2", (0.205 * x, 0.75, 0.02)), (f"{side} Finger22", f"{side} Finger21", (0.195 * x, 0.72, 0.02)),
              (f"{side} Finger1", f"{side} Hand", (0.21 * x, 0.79, 0.045)), (f"{side} Finger4", f"{side} Hand", (0.21 * x, 0.79, -0.015)), (f"{side} Finger0", f"{side} Hand", (0.2 * x, 0.85, 0.045)), (f"{side} Finger01", f"{side} Finger0", (0.195 * x, 0.81, 0.06)), (f"{side} Thigh", "Pelvis", (0.09 * x, 0.9, 0)),
              (f"{side} Calf", f"{side} Thigh", (0.09 * x, 0.49, 0.01)), (f"{side} Foot", f"{side} Calf", (0.09 * x, 0.08, -0.02)), (f"{side} Toe0", f"{side} Foot", (0.09 * x, 0.03, 0.12))]


def model(path):
    names = ["Bip01"] + ["Bip01 " + b[0] for b in BONES]
    at = {"Bip01": np.array([0, 0.92, 0.0])} | {"Bip01 " + b[0]: np.array(b[2], float) for b in BONES}
    up = {"Bip01 " + b[0]: "Bip01 " + b[1] if b[1] else "Bip01" for b in BONES}
    nodes = [{"name": n, "translation": (at[n] - at.get(up.get(n), np.zeros(3))).tolist(), "children": [i for i, c in enumerate(names) if up.get(c) == n]} for n in names]
    for n in nodes:
        if not n["children"]: del n["children"]
    data, acc, views = bytearray(), [], []

    def put(a, kind, form, normalized=False):
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes))
        data.extend(a.tobytes() + b"\0" * (-a.nbytes % 4))
        acc.append(dict(bufferView=len(views) - 1, componentType=form, count=a.size if kind == "SCALAR" else len(a), type=kind, **({"normalized": True} if normalized else {})))
        return len(acc) - 1

    bind = np.tile(np.eye(4), (len(names), 1, 1))
    for i, n in enumerate(names): bind[i, :3, 3] = -at[n]
    inverse = put(bind.transpose(0, 2, 1).astype("<f4"), "MAT4", 5126)
    parts = []
    for part in ("body", "head", "opacity"):
        V, F, J = [], [], []
        for i, n in enumerate(names):
            if (n == "Bip01 Head") != (part != "body"): continue
            size = 0.09 if part != "body" else 0.02
            box = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * size + at[n] + [0, 0.09 if part != "body" else 0, 0]
            F += [[a + len(V) for a in t] for t in ([0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3])]
            V += box.tolist()
            J += [[i, 0, 0, 0]] * 8
        v = np.array(V, "<f4")
        parts.append(dict(material=len(parts), indices=put(np.array(F, "<u2").ravel(), "SCALAR", 5123), attributes=dict(
            POSITION=put(v, "VEC3", 5126), NORMAL=put(np.tile(np.array([[0, 0, 1]], "<f4"), (len(v), 1)), "VEC3", 5126), TEXCOORD_0=put(np.full((len(v), 2), 0.5, "<f4"), "VEC2", 5126),
            JOINTS_0=put(np.array(J, np.uint8), "VEC4", 5121), WEIGHTS_0=put(np.tile(np.array([[1, 0, 0, 0]], "<f4"), (len(v), 1)), "VEC4", 5126))))
    plan = dict(asset=dict(version="2.0"), nodes=nodes, meshes=[dict(primitives=parts)], materials=[dict(name="x_" + p) for p in ("body", "head", "opacity")], skins=[dict(joints=list(range(len(names))), inverseBindMatrices=inverse)],
                accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(data))])
    j = json.dumps(plan).encode()
    j += b" " * (-len(j) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(data), b"BIN\0") + bytes(data))
    return names


def main(work):
    work = Path(work) / "crowd"
    work.mkdir(parents=True, exist_ok=True)
    names = model(work / "stick.glb")
    # A clip in which the whole body rises by 5 cm half way, and nothing turns.
    frames = 9
    root = np.tile(np.array([0, 0.92, 0], "<f4"), (frames, 1))
    root[4, 1] += 0.05
    (work / "hop.bin").write_bytes(struct.pack("<II", frames, 1) + root.tobytes() + np.tile(np.array([0, 0, 0, 32767], "<i2"), (frames, 1)).tobytes())
    for name in ("a", "b", "c"): Image.new("RGBA", (64, 64), (200, 30, 30, 255)).save(work / f"{name}.webp")
    ride = {"hip": [0, 0.86, 0.1], "hands": [0.2, 1.0, -0.26], "feet": [0.12, 0.36, -0.15], "lean": 8}
    spec = {"credit": "nobody", "clips": {"hop": {"seconds": 1.0, "frames": 8, "travel": 0.0}}, "poses": {"ride": ride, "ride-hopper": "hopper.json#rider", "hold": {**ride, "hands": [0, 0, 0], "grips": [0.27, 1.0, -0.24], "bar": [1, 0, 0.2]},
            "wave": {**ride, "seconds": 3.0, "frames": 8, "keys": [[0, {"right": [0.2, 1.0, -0.26]}], [0.5, {"right": [0.25, 1.3, -0.3], "nod": 10}]]}},
            "people": [{"id": "stick", "model": "stick.glb", "clips": {"hop": "hop.bin"}, "bones": {"hop": ["Bip01"]}, "maps": {"body": "a.webp", "head": "b.webp", "opacity": "c.webp"}}]}
    # A scooter that brings its own points in its sheet.
    lower = {**ride, "hip": [0, 0.80, 0.12]}
    (work / "hopper.json").write_text(json.dumps({"id": "hopper", "rider": lower}))
    (work / "spec.json").write_text(json.dumps(spec))
    crowd.main(work / "spec.json", work / "out")
    made = json.loads((work / "out/crowd.json").read_text())["people"][0]
    bones = np.frombuffer((work / "out/stick.bones.bin").read_bytes(), "<f2").reshape(made["rows"], made["bones"], 3, 4).astype(float)
    at = {b[0]: np.array(b[2], float) for b in BONES}
    where = lambda row, bone: bones[row, crowd.KEEP.index(bone)] @ np.r_[at[bone], 1]
    # At rest everybody looks along -Z: what was in front of the body, +Z, is behind it now.
    toe = where(made["clips"]["hop"]["from"], "L Toe0")
    assert np.allclose(toe, [-0.09, 0.03, -0.12], atol=0.002), toe
    lift = where(made["clips"]["hop"]["from"] + 4, "Head")[1] - at["Head"][1]
    assert abs(lift - 0.05) < 0.002, lift
    row = made["clips"]["ride"]["from"]
    for bone, want in (("Pelvis", ride["hip"]), ("R Hand", ride["hands"]), ("L Hand", [-0.2, *ride["hands"][1:]]), ("R Foot", ride["feet"]), ("L Foot", [-0.12, *ride["feet"][1:]])):
        off = np.linalg.norm(where(row, bone) - want)
        assert off < 0.012, f"{bone} is {off * 100:.1f} cm off"
    for bone, want in (("Pelvis", lower["hip"]), ("R Hand", lower["hands"]), ("L Foot", [-0.12, *lower["feet"][1:]])):
        off = np.linalg.norm(where(made["clips"]["ride-hopper"]["from"], bone) - want)
        assert off < 0.012, f"{bone} is {off * 100:.1f} cm off the scooter's own point"
    # A pose that moves goes from one point to the other and back, one hand of it only.
    wave = made["clips"]["wave"]
    assert wave["frames"] == 8 and wave["seconds"] == 3.0
    for k, high in ((0, 1.0), (4, 1.3), (6, 1.15), (2, 1.15)):
        assert abs(where(wave["from"] + k, "R Hand")[1] - high) < 0.02 and abs(where(wave["from"] + k, "L Hand")[1] - 1.0) < 0.012, (k, where(wave["from"] + k, "R Hand"))
    # Nothing was stretched to get there, and the knees are in front of the hips.
    for a, b in (("R UpperArm", "R Forearm"), ("R Forearm", "R Hand"), ("L Thigh", "L Calf"), ("L Calf", "L Foot")):
        assert abs(np.linalg.norm(where(row, a) - where(row, b)) - np.linalg.norm(at[a] - at[b])) < 0.004, (a, b)
    assert where(row, "R Calf")[2] < where(row, "R Thigh")[2] - 0.2
    # A bar in each fist: the fingers' three joints go round it, no nearer than its skin and no farther than a finger is thick, and the last lies on the far side.
    row = made["clips"]["hold"]["from"]
    for side, x in (("R", 1), ("L", -1)):
        on, along = np.array([0.27 * x, 1.0, -0.24]), np.array([x, 0, 0.2]) / np.hypot(1, 0.2)
        away = {j: (lambda q: q - along * (q @ along))(where(row, f"{side} {j}") - on) for j in ("Hand", "Finger2", "Finger21", "Finger22")}
        for j in ("Finger2", "Finger21", "Finger22"): assert 0.015 < np.linalg.norm(away[j]) < 0.055, (side, j, away[j])
        assert away["Finger22"] @ away["Hand"] < 0 and away["Hand"][1] > 0, (side, away)
        assert (where(row, f"{side} Finger01") - where(row, f"{side} Finger2")) @ along < -0.01, "the thumb's side is inboard"
    blob = (work / "out/stick.crowd.bin").read_bytes()
    for level in made["levels"]:
        n = level["vertices"]
        assert level["position"][1] == n * 12 and level["weights"][1] == n * 4 and level["index"][0] + level["index"][1] <= len(blob)
        w = np.frombuffer(blob, np.uint8, n * 4, level["weights"][0]).reshape(-1, 4)
        assert (w.astype(int).sum(1) == 255).all()
        i = np.frombuffer(blob, "<i4", level["index"][1] // 4, level["index"][0])
        assert i.max() < n
        hat = np.frombuffer(blob, np.uint8, n * 4, level["helmet"][0]).reshape(-1, 4)[:, 0] == 255
        top = np.frombuffer(blob, "<f4", n * 3, level["position"][0]).reshape(-1, 3)
        assert hat.any() and top[hat, 1].max() > top[~hat, 1].max(), "the helmet is over the head"
    print("PASS crowd: rest, clip, reach, lengths, a bar in the fist and helmet on a body of sticks")


if __name__ == "__main__": main(sys.argv[1])
