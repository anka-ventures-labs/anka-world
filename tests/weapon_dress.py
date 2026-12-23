"""tools/weapons/dress.py on a painted block made here: parts, sizes, the brand and the wear."""
import hashlib
import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/weapons"))
import dress  # noqa: E402

work = Path(sys.argv[1])
TAN, WHITE = (186, 164, 139), (250, 250, 250)

# A block 2 x 0.4 x 0.4 along the source's X, each face in its own cell of a 3 x 2 atlas.
spot, normal, tangent, uv, face = [], [], [], [], []
for index in range(6):
    axis, sign = index // 2, 1 - 2 * (index % 2)
    out, side = np.eye(3)[axis] * sign, np.eye(3)[(axis + 1) % 3]
    over = np.cross(out, side)
    cell = np.array([index % 3, index // 3])
    for k, (a, b) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        spot.append((out + side * a + over * b) * (1, .2, .2))
        normal.append(out)
        tangent.append([*side, 1])
        uv.append((cell + .5 + np.array([a, b]) * .45) / (3, 2))
    face += [[index * 4 + k for k in row] for row in ((0, 1, 2), (0, 2, 3))]
colour = np.full((256, 256, 3), TAN, "u1")
colour[50:70, 30:60] = WHITE  # a brand on the first face
bump = np.full((256, 256, 3), (128, 128, 255), "u1")
bump[50:70, 30:60:2] = (180, 128, 230)  # and pressed into it
images = []
for picture in (colour, np.full((256, 256, 3), (255, 120, 255), "u1"), bump):
    raw = io.BytesIO()
    Image.fromarray(picture).save(raw, "PNG")
    images.append(raw.getvalue())

blob, views, items = b"", [], []
for array, kind, code, wide in ((spot, "<f4", 5126, "VEC3"), (normal, "<f4", 5126, "VEC3"), (tangent, "<f4", 5126, "VEC4"),
                                (uv, "<f4", 5126, "VEC2"), (np.ravel(face), "<u4", 5125, "SCALAR")):
    raw = np.asarray(array).astype(kind).tobytes()
    items.append(dict(bufferView=len(views), componentType=code, count=len(array), type=wide))
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw)))
    blob += raw
for raw in images:
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw)))
    blob += raw + bytes(-len(raw) % 4)
prim = dict(attributes=dict(POSITION=0, NORMAL=1, TANGENT=2, TEXCOORD_0=3), indices=4, material=0)
doc = dict(asset=dict(version="2.0"), scenes=[dict(nodes=[0])], meshes=[dict(primitives=[prim])],
           nodes=[dict(children=[1, 2]), dict(name="stock", mesh=0),
                  dict(name="handle", mesh=0, translation=[0, 1, 0], scale=[-.1, .5, .5])],
           materials=[dict(name="Paint", normalTexture=dict(index=2), pbrMetallicRoughness=dict(
               baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1)))],
           textures=[dict(source=i) for i in range(3)], images=[dict(bufferView=5 + i) for i in range(3)],
           accessors=items, bufferViews=views, buffers=[dict(byteLength=len(blob))])
text = json.dumps(doc).encode()
text += b" " * (-len(text) % 4)
source = work / "block.glb"
source.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text
                   + struct.pack("<I4s", len(blob), b"BIN\0") + blob)

recipe = dict(
    name="Block", source=dict(credit="made here", sha256=hashlib.sha256(source.read_bytes()).hexdigest()),
    scale=.1, turn=[[0, 0, -1], [0, 1, 0], [1, 0, 0]], origin=[0, 0, .02], reach=.0014, dirt=[70, 59, 46], rest="Body",
    nodes=dict(Bolt=dict(parts=["handle"], at=[0, .1, 0]), Tube=dict(parts=["Tube"]), Muzzle=dict(at=[0, 0, -.12])),
    turned=[dict(name="Tube", finish="tan", centre=[0, .01], profile=[[-.1, .02], [-.2, .02], [-.2, .01]])],
    finishes=dict(tan={"from": TAN, "colour": [150, 125, 100], "rough": .6, "metal": 0, "worn": dict(
        colour=[128, 128, 128], rough=.4, metal=1, bend=300, much=1)}),
    materials=dict(Paint=dict(size=512, finishes=["tan"], blank=[[28, 48, 62, 72]]), Tube=dict(size=64, finishes=["tan"])))
plan = work / "block.json"
plan.write_text(json.dumps(recipe))
dress.main(plan, source, work / "gun/block.gltf")

made = json.loads((work / "gun/block.gltf").read_text())
nodes = {node["name"]: node for node in made["nodes"]}
assert list(nodes) == ["Block", "Body", "Bolt", "Tube", "Muzzle"] and "mesh" not in nodes["Muzzle"]
assert made["asset"]["copyright"] == "made here"

# Interleaved rows stay within their own view, even when the next view holds more data.
layout = dict(accessors=[dict(items[0], count=2, byteOffset=4)], bufferViews=[dict(byteLength=32, byteStride=16)])
assert dress.accessor(layout, blob, 0).shape == (2, 3)
for length, stride in [(31, 16), (32, -4)]:
    layout["bufferViews"][0].update(byteLength=length, byteStride=stride)
    with np.testing.assert_raises(ValueError):
        dress.accessor(layout, blob, 0)

# Read back the mirrored handle and the turned tube. The triangle faces out and
# cross(normal, tangent) * w points along increasing texture V on both.
binary = (work / "gun/block.bin").read_bytes()
for name in ("Body", "Bolt", "Tube"):
    surface = made["meshes"][nodes[name]["mesh"]]["primitives"][0]
    pos, n, t, tex = [dress.accessor(made, binary, surface["attributes"][k])
                      for k in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0")]
    i, j, k = dress.accessor(made, binary, surface["indices"]).reshape(-1, 3).T
    assert (np.sum(np.cross(pos[j] - pos[i], pos[k] - pos[i]) * n[i], axis=1) > 0).all(), name
    over = np.cross(n[i], t[i, :3]) * t[i, 3:]
    for other in (j, k):
        dv = tex[other, 1] - tex[i, 1]
        assert ((np.sum(over * (pos[other] - pos[i]), axis=1) * dv)[dv != 0] > 0).all(), name


def box(name):
    item = made["accessors"][made["meshes"][nodes[name]["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
    return np.array([item["min"], item["max"]])


# The source's X became the gun's length, in metres from the origin given, and a part turns about its own.
assert np.allclose(box("Body"), [[-.02, -.02, -.12], [.02, .02, .08]], atol=1e-6)
assert np.allclose(box("Bolt"), [[-.01, -.01, -.03], [.01, .01, -.01]], atol=1e-6)
assert np.allclose(box("Tube"), [[-.02, -.01, -.2], [.02, .03, -.1]], atol=1e-6)
# The lathe's triangles face the way its normals do: outward.
tube = dress.turned(recipe["turned"][0])
a, b, c = (tube["spot"][tube["face"][:, k]] for k in range(3))
way = np.cross(b - a, c - a)
assert ((way * tube["normal"][tube["face"][:, 0]]).sum(1) >= 0).all()
assert (tube["normal"][:48, :2] * (tube["spot"][:48, :2] - [0, .01])).sum(1).min() > 0

picture = {tag: np.asarray(Image.open(work / f"gun/block_paint_{tag}.jpg")).astype(float) for tag in ("colour", "surface", "normal")}
brand, bare = np.s_[104:136, 64:116], np.s_[150:200, 64:116]
for tag in picture:
    assert abs(picture[tag][brand].mean((0, 1)) - picture[tag][bare].mean((0, 1))).max() < 4, tag
    assert picture[tag][brand].std((0, 1)).max() < 8, tag
# Paint leaves the outside corners and stays on the flats. The first cell ends at u .95/3.
metal = picture["surface"][..., 2]
assert metal[60:200, 40:130].mean() < 5 and metal[60:200, 160:163].mean() > 100

# A ball of 2 mm turns by 500/m outward, and the same seen from within by as much inward.
rng = np.random.default_rng(1)
way = dress.unit(rng.standard_normal((128, 128, 3)))
owner = np.zeros((128, 128), int)
assert abs(np.median(dress.bend(way * .002, way, owner, .001, 0)) - 500) < 10
assert abs(np.median(dress.bend(way * .002, -way, owner, .001, 0)) + 500) < 10

recipe["nodes"]["Bolt"]["parts"].append("absent")
plan.write_text(json.dumps(recipe))
with np.testing.assert_raises_regex(SystemExit, "absent"):
    dress.main(plan, source, work / "gun/block.gltf")
recipe["nodes"]["Bolt"]["parts"].pop()
plan.write_text(json.dumps(recipe))
source.write_bytes(source.read_bytes() + b"\0")
try:
    dress.main(plan, source, work / "gun/block.gltf")
except SystemExit:
    pass
else:
    raise AssertionError("painted a file the recipe does not know")
print("PASS weapon model: parts, metres, brand and wear")
