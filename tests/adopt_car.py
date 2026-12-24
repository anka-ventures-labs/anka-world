"""Checks tools/vehicles/adopt.py on an invented van in somebody else's frame, names and measure."""

import contextlib
import hashlib
import io
import json
import shutil
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from vehicles import adopt, pack


def box(at, size):
    """Six faces with corners of their own, normals and a flat pattern."""
    v, n, f = [], [], []
    for axis in range(3):
        for side in (-1, 1):
            a, b = (axis + 1) % 3, (axis + 2) % 3
            q = np.zeros((4, 3))
            q[:, axis], q[:, a], q[:, b] = side / 2, np.array([-1, 1, 1, -1]) / 2, np.array([-1, -1, 1, 1]) / 2
            f += [[len(v) + i for i in t] for t in ([(0, 1, 2), (0, 2, 3)] if side > 0 else [(0, 2, 1), (0, 3, 2)])]
            v += list(q * size + at)
            n += [np.eye(3)[axis] * side] * 4
    return np.array(v), np.array(n), np.array(f)


def wheel(at, radius, half):
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ring = np.c_[a * 0, np.sin(a), np.cos(a)]
    v = np.vstack([ring * radius + [half * s, 0, 0] for s in (-1, 1)] + [[[-half, 0, 0], [half, 0, 0]]]) + at
    f = []
    for i in range(48):
        j = (i + 1) % 48
        f += [[i, j, 48 + i], [j, 48 + j, 48 + i], [i, 96, j], [48 + i, 48 + j, 97]]
    f = np.array(f)
    n = np.vstack([ring, ring, [[-1, 0, 0], [1, 0, 0]]])
    turn = (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * n[f].sum(1)).sum(1) < 0
    f[turn] = f[turn, ::-1]
    return v, n, f


# The real one is 5.0 long, 1.9 wide and 2.0 high, with 3.0 between its axles. The model faces +Z, is drawn in centimetres, stands 40 cm
# up, off centre, and is 10% too low and too narrow. All y are over the ground.
LOW, THIN = 0.9, 0.9
tall = lambda y: 0.35 + (y - 0.35) * LOW
parts = {
    "Shell_01|carpaint": [box([0, (tall(2.0) + tall(1.2)) / 2, -0.1], [1.9 * THIN, tall(2.0) - tall(1.2), 4.8]), box([0, 0.8, 0], [1.9 * THIN, 0.8, 5.0])],
    "Seat|cloth": [box([0.4, 0.9, 0.3], [0.5, 0.5, 0.5])],
    "Side|window": [(v, n, f) for s in (-1, 1) for v, n, f in [box([s * 0.96 * THIN, 1.55, 0], [0.01, 0.4, 2.6])]],
    "Lamps|lens": [box([s * 0.7 * THIN, 0.8, z], [0.2, 0.12, 0.05]) for s in (-1, 1) for z in (2.52, -2.52)],
    "Mast|carpaint2": [box([0.5, 2.3, 0], [0.01, 0.8, 0.01])],
    "Number|plate": [box([0, 0.6, z], [0.4, 0.12, 0.01]) for z in (2.53, -2.53)],
    "Spare|tyre": [wheel([0, 1.3, -2.55], 0.33, 0.1)],
    "Tyres|tyre": [wheel([s * 0.8 * THIN, 0.35, z], 0.35, 0.11) for s in (-1, 1) for z in (1.5, -1.5)],
    "Caliper_FL|iron": [box([0.95 * THIN, 0.3, 1.6], [0.05, 0.1, 0.1])],
}  # fmt: skip


def model(path):
    """As a GLB, each mesh in Sketchfab's own node under the named one, with a lens picture: amber ahead, red and amber behind."""
    data, J = bytearray(), dict(asset=dict(version="2.0"), scene=0, nodes=[dict(name="root", children=[], matrix=[100, 0, 0, 0, 0, 100, 0, 0, 0, 0, 100, 0, 7, 40, -30, 1])], meshes=[], materials=[], accessors=[], bufferViews=[], scenes=[dict(nodes=[0])])  # fmt: skip

    def put(a, **more):
        J["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes))
        data.extend(a.tobytes() + b"\0" * (-a.nbytes % 4))
        J["accessors"].append(dict(bufferView=len(J["bufferViews"]) - 1, count=len(a), **more))
        return len(J["accessors"]) - 1

    for label, pieces in parts.items():
        name, material = label.split("|")
        v, n, f, o = [], [], [], 0
        for a, b, c in pieces:
            v.append(a), n.append(b), f.append(c + o)
            o += len(a)
        v, n, f = np.vstack(v), np.vstack(n), np.vstack(f)
        has = dict(POSITION=put(v.astype("<f4"), type="VEC3", componentType=5126), NORMAL=put(n.astype("<f4"), type="VEC3", componentType=5126))
        look = dict(name=material, pbrMetallicRoughness=dict(baseColorFactor=[0.8, 0.8, 0.8, 1]))
        if material == "lens":
            uv = np.c_[np.where(v[:, 2] > 0, 0.1, np.where(v[:, 0] > 0, 0.5, 0.9)), v[:, 0] * 0 + 0.5]
            has["TEXCOORD_0"] = put(uv.astype("<f4"), type="VEC2", componentType=5126)
            look["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=0)
        J["materials"].append(look)
        J["meshes"].append(dict(primitives=[dict(attributes=has, indices=put(f.astype("<u4").ravel(), type="SCALAR", componentType=5125), material=len(J["materials"]) - 1)]))
        J["nodes"] += [dict(name=name, children=[len(J["nodes"]) + 1]), dict(name=f"{name}_{material}_0", mesh=len(J["meshes"]) - 1)]
        J["nodes"][0]["children"].append(len(J["nodes"]) - 2)
    picture = Image.new("RGB", (30, 4), (230, 120, 10))
    picture.paste((190, 10, 8), (10, 0, 20, 4))
    out = io.BytesIO()
    picture.save(out, "PNG")
    J["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=out.tell()))
    data.extend(out.getvalue() + b"\0" * (-out.tell() % 4))
    J |= dict(images=[dict(bufferView=len(J["bufferViews"]) - 1, mimeType="image/png")], textures=[dict(source=0)], buffers=[dict(byteLength=len(data))])
    j = json.dumps(J).encode()
    j += b" " * (-len(j) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(data), b"BIN\0") + data)


def names(path):
    data = path.read_bytes()
    doc = json.loads(data[20 : 20 + struct.unpack("<I", data[12:16])[0]])
    at = lambda q, k: np.array(doc["accessors"][doc["meshes"][q["mesh"]]["primitives"][0]["attributes"]["POSITION"]][k])
    return {q["name"]: (at(q, "min"), at(q, "max")) for q in doc["nodes"]}


kind = lambda k, **more: dict(kind=k, pigment="#808080") | more
recipe = dict(
    id="van", source=dict(title="A Van", author="somebody", page="https://example.org/van", licence="CC-BY-4.0"), forward="+z", wheelbase=3.0, size=[5.0, 1.9, 2.0], fit="xy", drop=["Spare"],
    rules=[["carpaint", "paint"], ["cloth", "cloth"], ["window", "tint"], ["lens$", dict(red="tail", amber="turn")], ["plate", "plate"], ["tyre", "rubber"], ["iron", "metal"]],
    tyres="tyre", turns="tyre", still="Caliper", lights=dict(own_turns=["f"]), measured="paint", slack=0.02,
    finishes=dict(paint=kind("paint"), cloth=kind("trim"), tint=dict(kind="glass", passes=0.5), tail=kind("lamp"), rubber=kind("trim"), metal=kind("trim"), unused=kind("trim")) | {"turn-" + k: kind("lamp") for k in ("fl", "fr", "rl", "rr")},
)  # fmt: skip
recipe["rules"].insert(0, ["carpaint2", "metal"])
traced = shutil.which("blender")
if not traced:
    pack.openness = lambda raw, tmp, shade, *_: {k: np.full(len(q[0]), 0.6, np.float32) for k, q in raw.items() if k[1] not in shade.get("clear", ())}

with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    model(folder / "van.glb")
    recipe["source"]["sha256"] = hashlib.sha256((folder / "van.glb").read_bytes()).hexdigest()
    (folder / "recipe.json").write_text(json.dumps(recipe))

    def make(**changed):
        (folder / "other.json").write_text(json.dumps(recipe | changed))
        with contextlib.redirect_stdout(io.StringIO()):
            return adopt.main(folder / "other.json", folder / "van.glb", folder / "out", str(folder / "t"))

    def refused(why, **changed):
        try:
            make(**changed)
        except adopt.Refused as error:
            assert why in str(error), error
        else:
            raise AssertionError("taken in spite of: " + why)

    refused("licence", source=recipe["source"] | dict(licence="CC-BY-NC-4.0"))
    refused("Another file", source=recipe["source"] | dict(sha256="0" * 64))
    refused("No rule", rules=recipe["rules"][:-1])
    refused("Not the size", size=[5.6, 1.9, 2.0])
    refused("No tyres", tyres="hoops")
    whole = (folder / "van.glb").read_bytes()

    def spoilt(why, data):
        """The same file with something wrong in it, and a recipe that expects it."""
        (folder / "bad.glb").write_bytes(data)
        try:
            adopt.Model(folder / "bad.glb")
        except adopt.Refused as error:
            assert why in str(error), error
        else:
            raise AssertionError("read in spite of: " + why)

    def said(change):
        """The van with another JSON part."""
        size = struct.unpack("<I", whole[12:16])[0]
        J = json.loads(whole[20 : 20 + size])
        change(J)
        j = json.dumps(J).encode()
        j += b" " * (-len(j) % 4)
        return whole[:8] + struct.pack("<II", len(whole) - size + len(j), len(j)) + b"JSON" + j + whole[20 + size :]

    first = lambda J: J["meshes"][0]["primitives"][0]
    spoilt("Not a GLB", b"PK" + whole[2:])
    spoilt("cut short", whole[:-40])
    spoilt("no whole BIN", said(lambda J: None).replace(b"BIN\0", b"NIB\0", 1))
    spoilt("in triangles", said(lambda J: first(J).update(mode=5)))
    spoilt("compression", said(lambda J: first(J).update(extensions=dict(KHR_draco_mesh_compression={}))))
    spoilt("past its data", said(lambda J: J["accessors"][0].update(count=10**6)))
    spoilt("past its data", said(lambda J: J["bufferViews"][0].update(byteLength=10**9)))
    spoilt("makes no sense", said(lambda J: J["accessors"][0].update(byteOffset=-400)))
    # A step back out of its own view would read what lies before it.
    spoilt("makes no sense", said(lambda J: J["accessors"][1].update(byteOffset=-12)))
    spoilt("less data than it says", said(lambda J: J["buffers"][0].update(byteLength=10**9)))
    spoilt("View 0 reaches past", said(lambda J: J["buffers"][0].update(byteLength=12)))
    spoilt("inside the GLB", said(lambda J: J["buffers"].append(dict(byteLength=4))))
    spoilt("View 0 makes no sense", said(lambda J: J["bufferViews"][0].update(buffer=9)))
    spoilt("no view -1", said(lambda J: J["accessors"][0].update(bufferView=-1)))
    spoilt("no accessor -1", said(lambda J: first(J).update(indices=-1)))
    spoilt("without corners", said(lambda J: first(J).update(attributes=J["meshes"][-1]["primitives"][0]["attributes"])))
    spoilt("sparse", said(lambda J: J["accessors"][0].update(sparse={})))
    # The least signed number stands for -1 as the one after it does.
    some = adopt.Model.__new__(adopt.Model)
    some.data, some.j = memoryview(np.array([-128, -127, 127], "i1").tobytes()), dict(bufferViews=[dict(buffer=0, byteLength=3)], accessors=[dict(bufferView=0, count=3, type="SCALAR", componentType=5120, normalized=True)])
    assert some._read(0).ravel().tolist() == [-1, -1, 1]
    sheet = make()
    got = names(folder / "out" / "body.glb.bin")

assert np.allclose(sheet["size"], [5.0, 1.9, 2.0], atol=0.12), sheet["size"]
wheels = {k: q for k, q in sheet["parts"].items() if q["role"] == "wheel"}
assert set(wheels) == {"wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"}
# Left is -X and ahead is -Z, whichever way the model faced. The track grew with the body, and the wheels stayed round.
for key, q in wheels.items():
    want = [0.8 * (-1 if key[-1] == "l" else 1), 0.35, 1.5 * (-1 if key[-2] == "f" else 1)]
    assert np.allclose(q["pivot"], want, atol=0.004) and abs(q["radius"] - 0.35) < 0.002, (key, q)
    lo, hi = got[key + "_rubber"]
    assert np.allclose((hi - lo)[1:], 0.7, atol=0.006) and abs(lo[1]) < 0.003, f"a round wheel on the ground: {lo} {hi}"
assert sheet["parts"]["hub-fl"]["role"] == "hub" and "hub-fl_metal" in got, "the caliper does not turn, and is on the left"
assert abs(got["body_paint"][1][1] - 2.0) < 0.004 and abs(got["body_paint"][1][0] - 0.95) < 0.004, "as high and wide as the real one"
assert got["body_turn-fl"][1][0] < 0 < got["body_turn-fr"][0][0] and got["body_turn-fl"][1][2] < -2.4, "indicators by side"
assert got["body_tail"][0][2] > 2.4 and got["body_turn-rr"][0][0] > 0 and "body_turn-rl" not in got, "the picture tells red from amber"
assert "rubber" not in [k.split("_")[1] for k in got if k.startswith("body")], "no spare"
front, rear = sheet["plates"]
assert front["front"] and not rear["front"] and front["center"][2] < -2.5 < 2.5 < rear["center"][2]
assert sheet["lights"]["own_turns"] == ["f"] and "unused" not in sheet["finishes"]
assert sheet["credit"] == '"A Van" by somebody, example.org/van, CC BY 4.0 (creativecommons.org/licenses/by/4.0), changed'
assert np.allclose(sheet["ends"], [2.53, 2.53], atol=0.02), sheet["ends"]
for path in Path(__file__).resolve().parent.parent.glob("recipes/cars/*/recipe.json"):
    known = json.loads((path.parents[3] / "assets/cars" / path.parent.name / "sheet.json").read_text())
    recipe = json.loads(path.read_text())
    # A model that somebody else made is credited as its licence asks. A car measured here has no such file, and says in its own words where it is from.
    if "file" in recipe["source"]: assert known["credit"] == adopt.credit(recipe["source"]), path
    else: assert known["credit"] == recipe["credit"] and "sha256" not in recipe["source"] and (path.parent / "photographs.json").exists(), path
# One lens that is red at both ends of a car, with three times as many triangles behind: ahead they are indicators.
ahead, behind = box([-0.7, 0.8, -2.4], [0.2, 0.1, 0.1]), [box([x, 0.8, 2.4], [0.2, 0.1, 0.1]) for x in (-0.7, 0, 0.7)]
v, n, f = (np.vstack([q[i] + (24 * k if i == 2 else 0) for k, q in enumerate([ahead, *behind])]) for i in range(3))
split_up, _ = adopt.part_out([["lens", "tail", v, n, f]], {}, {})
assert {k[1]: sum(len(q[2]) for q in L) for k, L in split_up.items()} == {"tail": 36, "turn-fl": 12}
assert "body_within" in got and 1.3 < got["body_within"][1][1] < 1.47, "a dark cabin up to the windows"
# Doors that stand 24 cm in from the arches and windows still hide it.
a = {("body", "paint"): [box([s * 0.7, 0.8, 0], [0.04, 0.9, 3.0]) for s in (-1, 1)], ("body", "tint"): [box([s * 0.94, 1.5, 0], [0.01, 0.4, 2.6]) for s in (-1, 1)]}
adopt.cabin(a, dict(recipe["finishes"]), {"fl": (np.array([-0.8, 0.35, -1.5]), 0.35, 0.1), "rl": (np.array([-0.8, 0.35, 1.5]), 0.35, 0.1)})
assert 0.6 < a["body", "within"][0][0][:, 0].max() < 0.68, "the dark cabin comes through the doors"

# A rim drawn inside out, and one that is right: as much sky as the real ones have.
real, sky = pack.openness, iter((0.43, 0.9, 0.75, 0.02))
pack.openness = lambda raw, *_: (lambda a: {k: np.full(len(q[0]), a) for k, q in raw.items()})(next(sky))
square = np.array([[0, 0, 0], [0, 0.05, 0], [0, 0.05, 0.05], [0, 0, 0.05]]), np.tile([1.0, 0, 0], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]])
for way in (-1, 1):
    with contextlib.redirect_stdout(io.StringIO()):
        ((w, m, g),) = adopt.outside({("wheel-rl", "metal"): [square]}, recipe["finishes"], "")["wheel-rl", "metal"]
    assert (m[:, 0] == way).all() and (np.cross(w[g[:, 1]] - w[g[:, 0]], w[g[:, 2]] - w[g[:, 0]])[:, 0] * way > 0).all()
# A scrap inside a wall that a few rays reach goes, and one just as dim that belongs to the panel beside it stays.
sky = iter((0.1, 0.0))
far = square[0] + [0, 1, 0], *square[1:]
pack.openness = lambda raw, *_: (lambda a: {k: np.where((q[0][:, 1] < 0.5) | (q[0][:, 1] > 0.99 + 0.049), a, a * 5) for k, q in raw.items()})(next(sky))
with contextlib.redirect_stdout(io.StringIO()):
    ((w, m, g),) = adopt.outside({("body", "metal"): [square, far]}, recipe["finishes"], "")["body", "metal"]
assert w[g][..., 1].min() > 0.99 and len(g) == 4, "scraps"
pack.openness = real

# A plate leans with the panel, and nothing sticks through it.
v, n, f = box([0, 0.5, 0], [1.6, 0.6, 4.0])
v[:, 2] -= (v[:, 1] - 0.5) * 0.1 * np.sign(v[:, 2])
knob = box([0.1, 0.52, 2.0], [0.02, 0.02, 0.02])
for front, z in ((True, -2.004), (False, 2.018)):
    row = adopt.lay({("body", "paint"): [(v, n, f), knob]}, [0, 0.5], front)
    assert abs(row["center"][2] - z) < 0.006 and abs(row["tilt"] + np.arctan(0.1)) < 0.03, row
    assert adopt.lay({("body", "paint"): [(v, n, f)]}, [0, 0.5], front, [0.52, 0.11])["size"] == [0.52, 0.11], "of another country"

# A tube drawn in flat faces turns round, with its rims still sharp.
v, n, f = wheel([0, 1, 0], 0.35, 0.11)
face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
flat = np.repeat(face / np.linalg.norm(face, axis=1, keepdims=True), 3, 0)
w, m, g = adopt.weld(v[f.ravel()], flat, np.arange(f.size).reshape(-1, 3))
assert len(g) == len(f) and len(w) == 48 * 4 + 2, len(w)
out = np.abs(m[:, 0]) < 0.5
assert out.sum() == 96 and np.allclose(m[out], (w[out] - [0, 1, 0]) * [0, 1, 1] / 0.35, atol=0.03)
w, m, g = adopt.weld(*box([0, 0, 0], [1, 1, 1]))
assert len(w) == 24 and np.isclose(np.abs(m).max(1), 1).all(), "a box keeps its edges"
if traced:
    assert "body_cloth" not in got, "nobody sees the seat"
else:
    print("SKIP hidden parts: Blender is not installed")

# Splitting keeps the surface and its edges.
v, n, f = box([0, 0, 0], [2.0, 0.3, 1.0])
w, m, g = adopt.split(v, n, f, 0.11)
area = lambda v, f: np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() / 2
face = np.cross(w[g[:, 1]] - w[g[:, 0]], w[g[:, 2]] - w[g[:, 0]])
assert abs(area(v, f) - area(w, g)) < 1e-9 and (np.einsum("ij,ij->i", face, m[g[:, 0]]) > 0).all()
assert max(np.linalg.norm(w[g[:, i]] - w[g[:, i - 1]], axis=1).max() for i in range(3)) <= 0.11
_, weld = np.unique(np.round(w, 9), axis=0, return_inverse=True)
g = weld.ravel()[g]
_, count = np.unique(np.sort(np.vstack([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), 1), axis=0, return_counts=True)
assert (count == 2).all(), "no crack where a long edge met a short one"
print("ADOPTED CAR OK")
