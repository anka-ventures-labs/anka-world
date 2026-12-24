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


def glb(doc, blob):
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text
            + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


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
source = work / "block.glb"
source.write_bytes(glb(doc, blob))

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

# Display pieces beside a gun are left out, by the start of their names. One that is not there is refused.
recipe["leave"] = ["handle"]
part = recipe["nodes"].pop("Bolt")
plan.write_text(json.dumps(recipe))
dress.main(plan, source, work / "gun/left.gltf")
left = json.loads((work / "gun/left.gltf").read_text())
assert [node["name"] for node in left["nodes"]] == ["Block", "Body", "Tube", "Muzzle"]
assert left["accessors"][left["meshes"][0]["primitives"][0]["indices"]]["count"] == 36
recipe["leave"] = ["hondle"]
plan.write_text(json.dumps(recipe))
with np.testing.assert_raises_regex(SystemExit, "hondle"):
    dress.main(plan, source, work / "gun/left.gltf")
del recipe["leave"]
recipe["nodes"]["Bolt"] = part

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
# A second gun, painted well by its maker and joined into one mesh: a body with a small bolt and a magazine that share its
# material. Its own pictures stay, brands go, and the pieces are found by where they lie.
rng = np.random.default_rng(3)
own = np.repeat(np.clip(rng.normal(70, 6, (256, 256, 1)), 0, 255), 3, 2)
own[:, 128:] += 60  # two tones that no list of finishes knows
own = own.astype("u1")
own[50:70, 30:60] = WHITE
rough = np.zeros((128, 128, 3), "u1")  # red is empty: this maker keeps no shade there
rough[..., 1], rough[..., 2] = np.linspace(80, 200, 128)[None], 230
rough[25:35, 15:30, 1] = 255  # the brand again, in a picture half the size
places = [((0, 0, 0), (1, 1, 1)), ((.3, .5, 0), (.1, .4, .4)), ((-.2, -.7, 0), (.2, 1, .5))]
rows = [(np.concatenate([np.array(spot) * size + at for at, size in places]), "<f4", 5126, "VEC3"),
        (np.tile(normal, (3, 1)), "<f4", 5126, "VEC3"), (np.tile(tangent, (3, 1)), "<f4", 5126, "VEC4"),
        (np.tile(uv, (3, 1)), "<f4", 5126, "VEC2"),
        (np.concatenate([np.array(face) + 24 * k for k in range(3)]).ravel(), "<u4", 5125, "SCALAR")]
blob, views, items = b"", [], []
for array, kind, code, wide in rows:
    raw = np.asarray(array).astype(kind).tobytes()
    items.append(dict(bufferView=len(views), componentType=code, count=len(array), type=wide))
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw)))
    blob += raw
for picture in (own, rough, bump):
    raw = io.BytesIO()
    Image.fromarray(picture).save(raw, "PNG")
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw.getvalue())))
    blob += raw.getvalue() + bytes(-len(raw.getvalue()) % 4)
joined = dict(doc, nodes=[dict(name="Joined", mesh=0)], accessors=items, bufferViews=views, buffers=[dict(byteLength=len(blob))],
              materials=[dict(name="Own", normalTexture=dict(index=2), pbrMetallicRoughness=dict(
                  baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1), roughnessFactor=.5))])
source = work / "joined.glb"
source.write_bytes(glb(joined, blob))
second = dict(
    name="Joined", source=dict(credit="made here", sha256=hashlib.sha256(source.read_bytes()).hexdigest()),
    scale=.1, turn=[[0, 0, -1], [0, 1, 0], [1, 0, 0]], origin=[0, 0, 0], rest="Body",
    nodes=dict(Bolt=dict(loose=[{"from": "Joined", "low": [-.02, .03, .01], "high": [.02, .07, .05]}], at=[0, .05, .03]),
               Magazine=dict(loose=[{"from": "Joined", "low": [-.03, -.1, -.05], "high": [.03, -.04, .01]}])),
    materials=dict(Own=dict(blank=[[28, 48, 62, 72]])))
plan = work / "joined.json"
plan.write_text(json.dumps(second))
dress.main(plan, source, work / "gun/joined.gltf")
made = json.loads((work / "gun/joined.gltf").read_text())
nodes = {node["name"]: node for node in made["nodes"]}
assert np.allclose(box("Bolt"), [[-.008, -.008, -.01], [.008, .008, .01]], atol=1e-6)
assert np.allclose(box("Magazine"), [[-.01, -.09, -.04], [.01, -.05, 0]], atol=1e-6)
assert np.allclose(box("Body"), [[-.02, -.02, -.1], [.02, .02, .1]], atol=1e-6)
assert sum(made["accessors"][made["meshes"][nodes[n]["mesh"]]["primitives"][0]["indices"]]["count"] for n in ("Body", "Bolt", "Magazine")) == 108
kept = {tag: np.asarray(Image.open(work / f"gun/joined_own_{tag}.jpg")).astype(float) for tag in ("colour", "surface", "normal")}
assert kept["colour"].shape[0] == 256 and kept["surface"].shape[0] == 128  # each at its own size
assert abs(kept["colour"][90:] - own[90:]).mean() < 4 and kept["colour"][90:, 140:].mean() - kept["colour"][90:, :120].mean() > 55
assert kept["colour"][48:72, 28:62].max() < 110 and kept["normal"][50:70, 30:60, 0].max() < 140  # the brand, in colour and shape
assert kept["surface"][..., 0].min() > 250  # no shade given is no shade, not darkness
assert kept["surface"][25:35, 15:30, 1].max() < 70
assert abs(kept["surface"][:, 100, 1] - rough[:, 100, 1] * .5).max() < 4  # the maker's factor is worked in

# A piece can be glass, whatever its maker painted on it, and stays with its part.
second["glass"] = dict(colour=[.1, .2, .2, .1], loose=[{"from": "Joined", "low": [-.03, -.1, -.05], "high": [.03, -.04, .01]}])
plan.write_text(json.dumps(second))
dress.main(plan, source, work / "gun/joined.gltf")
clear = json.loads((work / "gun/joined.gltf").read_text())
nodes = {node["name"]: node for node in clear["nodes"]}
look = {name: clear["materials"][clear["meshes"][nodes[name]["mesh"]]["primitives"][0]["material"]] for name in ("Magazine", "Body")}
assert look["Magazine"]["alphaMode"] == "BLEND" and look["Magazine"]["pbrMetallicRoughness"]["baseColorFactor"][3] == .1
assert "alphaMode" not in look["Body"] and len(clear["meshes"][nodes["Body"]["mesh"]]["primitives"]) == 1
second["glass"]["loose"][0]["low"][1] = -.05
plan.write_text(json.dumps(second))
with np.testing.assert_raises_regex(SystemExit, "glass"):
    dress.main(plan, source, work / "gun/joined.gltf")
del second["glass"]

# An optional lift multiplies light, not the number in the picture.
second["materials"]["Own"]["lift"] = 2
plan.write_text(json.dumps(second))
dress.main(plan, source, work / "gun/joined.gltf")
lifted = np.asarray(Image.open(work / "gun/joined_own_colour.jpg")).astype(float)
assert abs(dress.linear(lifted[90:, :120]).mean() / dress.linear(kept["colour"][90:, :120]).mean() - 2) < .05
second["nodes"]["Bolt"]["loose"][0]["high"][1] = .045  # cuts through the bolt: nothing lies wholly inside
plan.write_text(json.dumps(second))
with np.testing.assert_raises_regex(SystemExit, "Bolt"):
    dress.main(plan, source, work / "gun/joined.gltf")
# A third source with everything the others lack: no tangents, no pictures, the older way to write a material, a pane that is
# half clear and a lamp that glows, a part shown apart and turned, and a bolt fused to its neighbour.
block = [np.array(spot), np.array(normal), np.array(uv), np.array(face)]
piece = dict(name="b", material="m", spot=block[0], normal=block[1], uv=block[2], face=block[3])
found = dress.along(piece)
assert np.allclose(found, np.array(tangent), atol=1e-6)
piece["uv"] = block[2] * (-1, 1)  # a mirrored texture turns both
assert np.allclose(dress.along(piece), -np.array(tangent), atol=1e-6)
piece["uv"] = block[2] * 0
assert np.allclose(np.linalg.norm(dress.along(piece)[:, :3], axis=1), 1) and abs((dress.along(piece)[:, :3] * block[1]).sum(1)).max() < 1e-9


one = dict(spot=np.eye(3), normal=np.eye(3), tangent=np.c_[np.eye(3), np.ones(3)])
assert np.allclose(dress.moved(one, dict(turn=[0, 0, 90], by=[0, 0, 1]))["spot"], [[0, 1, 1], [-1, 0, 1], [0, 0, 2]])
assert np.allclose(dress.moved(one, dict(turn=[90, 90, 0]))["normal"], [[0, 0, -1], [1, 0, 0], [0, -1, 0]]), "about x first, then y"


def third(change=None, build=True):
    rng = np.random.default_rng(5)
    paint = np.zeros((32, 32, 3), "u1") + np.array([90, 60, 40], "u1")
    paint[:, 16:] = 0  # left is paint, right is metal: no colour of its own, a bright mirror
    mirror = np.zeros((32, 32, 4), "u1") + np.array([56, 56, 56, 102], "u1")
    mirror[:, 16:] = (200, 170, 100, 204)
    lamp = np.zeros((16, 16, 3), "u1") + 200
    clear = np.full((16, 16, 4), 128, "u1")
    long = np.array([[x, y, z] for x in np.linspace(-1, 1, 41) for y, z in ((-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2))])
    side = np.array([[4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + k] for i in range(40) for k in range(4)]
                    + [[4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k] for i in range(40) for k in range(4)])
    out = dress.unit(long * (0, 1, 1))
    flat = np.c_[(long[:, 0] + 1) / 2, np.tile([0, .3, .6, .9], 41)]
    rows = [(long, "<f4", 5126, "VEC3"), (out, "<f4", 5126, "VEC3"), (flat, "<f4", 5126, "VEC2"), (side.ravel(), "<u4", 5125, "SCALAR"),
            (block[0], "<f4", 5126, "VEC3"), (block[1], "<f4", 5126, "VEC3"), (block[2], "<f4", 5126, "VEC2"), (block[3].ravel(), "<u4", 5125, "SCALAR")]
    blob, views, items = b"", [], []
    for array, kind, code, wide in rows:
        raw = np.asarray(array).astype(kind).tobytes()
        items.append(dict(bufferView=len(views), componentType=code, count=len(array), type=wide))
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw)))
        blob += raw
    for picture in (paint, mirror, lamp, clear):
        raw = io.BytesIO()
        Image.fromarray(picture).save(raw, "PNG")
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw.getvalue())))
        blob += raw.getvalue() + bytes(-len(raw.getvalue()) % 4)
    mesh = lambda first, material: dict(primitives=[dict(attributes=dict(POSITION=first, NORMAL=first + 1, TEXCOORD_0=first + 2),
                                                        indices=first + 3, material=material)])
    old = dict(diffuseTexture=dict(index=0), specularGlossinessTexture=dict(index=1))
    doc = dict(asset=dict(version="2.0"), scenes=[dict(nodes=[0, 1, 2, 3])], meshes=[mesh(0, 0), mesh(4, 1), mesh(4, 2), mesh(4, 3)],
               nodes=[dict(name="Rail", mesh=0), dict(name="Lamp", mesh=1, translation=[0, 3, 0]),
                      dict(name="Pane", mesh=2, translation=[0, 6, 0]), dict(name="Spare", mesh=3, translation=[0, 9, 0])],
               materials=[dict(name="Old", extensions=dict(KHR_materials_pbrSpecularGlossiness=old)),
                          dict(name="Lit", emissiveFactor=[1, .5, 0], emissiveTexture=dict(index=2), pbrMetallicRoughness=dict(baseColorFactor=[.2, .2, .2, 1], roughnessFactor=.5, metallicFactor=0)),
                          dict(name="Clear", alphaMode="BLEND", pbrMetallicRoughness=dict(baseColorTexture=dict(index=3), baseColorFactor=[1, 1, 1, .5])),
                          dict(name="Unused")],
               textures=[dict(source=i) for i in range(4)], images=[dict(bufferView=8 + i) for i in range(4)],
               accessors=items, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    source = work / "third.glb"
    source.write_bytes(glb(doc, blob))
    recipe = dict(name="Third", source=dict(credit="made here", sha256=hashlib.sha256(source.read_bytes()).hexdigest()),
                  scale=.1, turn=np.eye(3).tolist(), origin=[0, 0, 0], rest="Body", only=["Rail", "Lamp", "Pane"],
                  moved=[dict(pick="Lamp", about=[0, .3, 0], turn=[0, 90, 0], by=[0, -.2, 0])],
                  materials=dict(Clear=dict(alpha="BLEND"), Lit=dict(double=True)),
                  nodes=dict(Bolt=dict(loose=[{"from": "Rail", "low": [.0499, -1, -1], "high": [1, 1, 1], "faces": True}]), Lamp=dict(parts=["Lamp"])))
    recipe.update(change or {})
    (work / "third.json").write_text(json.dumps(recipe))
    dress.main(work / "third.json", source, work / "gun/third.gltf")
    made = json.loads((work / "gun/third.gltf").read_text())
    return made, {node["name"]: node for node in made["nodes"]}


made, nodes = third()
assert [m["name"] for m in made["materials"]] == ["Old", "Lit", "Clear"], "an unused material is left out"
assert np.allclose(box("Bolt"), [[.05, -.02, -.02], [.1, .02, .02]], atol=1e-6)  # a quarter of the fused rail
assert np.allclose(box("Lamp"), [[-.02, .08, -.1], [.02, .12, .1]], atol=1e-6)  # turned about its own middle, then brought near
count = {n: sum(made["accessors"][p["indices"]]["count"] // 3 for p in made["meshes"][nodes[n]["mesh"]]["primitives"]) for n in ("Body", "Bolt", "Lamp")}
assert count == dict(Body=240 + 12, Bolt=80, Lamp=12), count
old = {tag: np.asarray(Image.open(work / f"gun/third_old_{tag}.jpg")).astype(float) for tag in ("colour", "surface", "normal")}
assert old["surface"][:, :12, 2].max() < 12 and old["surface"][:, 20:, 2].min() > 240, "paint is no metal, and metal is"
assert abs(old["surface"][:, :12, 1] - 153).max() < 6 and abs(old["surface"][:, 20:, 1] - 51).max() < 6, "gloss is roughness upside down"
assert abs(old["colour"][16, 26] - (200, 170, 100)).max() < 6 and abs(old["colour"][16, 5] - (90, 60, 40)).max() < 6
assert abs(old["normal"] - (128, 128, 255)).max() < 3, "no relief is flat"
lit, clear = made["materials"][1:]
assert lit["doubleSided"] and "doubleSided" not in clear and "doubleSided" not in made["materials"][0]
assert lit["emissiveFactor"] == [1, .5, 0] and "emissiveTexture" in lit and "emissiveTexture" not in clear
assert clear["alphaMode"] == "BLEND" and "alphaMode" not in lit
pane = Image.open(work / "gun" / made["images"][made["textures"][clear["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["uri"])
assert pane.mode == "RGBA" and np.asarray(pane)[..., 3].max() == 64
assert "emissiveFactor" not in third(dict(materials=dict(Lit=dict(glow=False))))[0]["materials"][1]
made, nodes = third(dict(copied=[dict(pick="Lamp", by=[0, .1, 0]), dict(pick="Lamp", by=[0, .2, 0])]))
assert np.allclose(box("Lamp"), [[-.02, .08, -.1], [.02, .32, .1]], atol=1e-6), "two more, each from the first"
assert made["accessors"][made["meshes"][nodes["Lamp"]["mesh"]]["primitives"][0]["indices"]]["count"] == 3 * 36
for change, word in ((dict(only=["Rale"]), "only"), (dict(copied=[dict(pick="Spare", by=[0, 0, 0])]), "copied"), (dict(moved=[dict(pick="Spare", by=[0, 0, 0])]), "moved"),
                     (dict(materials=dict(Cleer={})), "Cleer")):
    with np.testing.assert_raises_regex(SystemExit, word):
        third(change)
# Lettering so dense that smoothing would keep it is filled from outside alone, and a material gets a name of our own.
page = np.full((200, 200, 3), 90, "u1") + np.random.default_rng(2).integers(0, 6, (200, 200, 3), "u1")
page[60:140, 40:160] = 240
same = page.copy()
dress.heal(page, [38, 58, 162, 142, "out"])
assert page[58:142, 38:162].max() < 100 and (page[:50] == same[:50]).all()
made, nodes = third(dict(materials=dict(Lit=dict(called="Lamp"))))
assert [m["name"] for m in made["materials"]] == ["Old", "Lamp", "Clear"] and not any("lit" in i["uri"] for i in made["images"])

# A download that is cut short is tried again, a wrong file in the folder is replaced, and what cannot be had leaves nothing behind.
import http.server  # noqa: E402
import threading  # noqa: E402
import build  # noqa: E402

good, asked = b"model" * 500, []


class Server(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        asked.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", str(len(good)))
        self.end_headers()
        self.wfile.write(good if self.path == "/late.glb" and len(asked) > 2 else good[:100])

    def log_message(self, *_):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
threading.Thread(target=server.serve_forever, daemon=True).start()
shelf = work / "shelf"
shelf.mkdir(exist_ok=True)
(shelf / "late.glb").write_bytes(b"cut")
want = dict(file=f"http://127.0.0.1:{server.server_port}/late.glb", sha256=hashlib.sha256(good).hexdigest())
assert build.fetched(want, shelf, wait=0).read_bytes() == good and len(asked) == 3
assert not build.fetched(dict(want, file=want["file"].replace("late", "never")), shelf, wait=0).exists()
server.shutdown()

# Boxes made here, one turned: closed, facing outward, of the size asked for, and a recipe that needs no source at all.
for size, turn in (((.1, .04, .2), (0, 0, 0)), ((.01, .03, .02), (0, 0, 90))):
    crate = dress.block(dict(name="Crate", size=size, round=.003, at=[.01, .02, .03], turn=turn))
    want = np.array(size) if turn[2] == 0 else np.array(size)[[1, 0, 2]]
    assert np.allclose(np.ptp(crate["spot"], axis=0), want) and np.allclose(crate["spot"].min(0) + want / 2, [.01, .02, .03])
    a, b, c = (crate["spot"][crate["face"][:, k]] for k in range(3))
    way = np.cross(b - a, c - a)
    whole = np.linalg.norm(way, axis=1) > 1e-12
    assert ((way * crate["normal"][crate["face"][:, 0]]).sum(1)[whole] > 0).all()
    volume = ((a - [.01, .02, .03]) * np.cross(b - [.01, .02, .03], c - [.01, .02, .03])).sum() / 6
    assert .9 * np.prod(size) < volume < np.prod(size), "closed, less its rounded edges"
own = dict(name="Own", source=dict(made=True, credit="Made for this repository."), rest="Body", reach=.002, dirt=[60, 50, 40],
           blocks=[dict(name="Crate", finish="green", size=[.1, .04, .2], at=[0, 0, 0])], nodes=dict(Middle=dict(at=[0, 0, 0])),
           finishes=dict(green={"from": [0, 200, 0], "colour": [60, 90, 50], "rough": .7, "metal": 0}), materials=dict(Crate=dict(size=128, finishes=["green"])))
(work / "own.json").write_text(json.dumps(own))
dress.main(work / "own.json", "-", work / "gun/own.gltf")
made = json.loads((work / "gun/own.gltf").read_text())
nodes = {node["name"]: node for node in made["nodes"]}
assert np.allclose(box("Body"), [[-.05, -.02, -.1], [.05, .02, .1]], atol=1e-6)
try:
    import meshoptimizer  # noqa: F401
except ImportError:
    print("SKIP fewer triangles: meshoptimizer is not installed")
else:
    # A curved sheet cut into two objects of one material: thinned together, both still end in the same points along the cut.
    x, y = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(-1, 1, 41))
    bowl = np.stack([x, y, .3 * np.sin(3 * x) * np.cos(4 * y)], -1).reshape(-1, 3)
    grid = np.array([[41 * r + c + k for k in q] for r in range(40) for c in range(40) for q in ((0, 1, 41), (1, 42, 41))])
    whole = dict(name="s", material="m", spot=bowl, normal=bowl * 0 + [0, 0, 1], tangent=np.c_[bowl * 0 + [1, 0, 0], np.ones(len(bowl))], uv=bowl[:, :2], face=grid)
    left = bowl[grid][:, :, 0].mean(1) < 0
    halves = dress.fewer([dress.kept(whole, grid[left]), dress.kept(whole, grid[~left])], 500)
    assert sum(len(h["face"]) for h in halves) <= 500
    edge = [{tuple(np.round(p, 6)) for p in h["spot"] if abs(p[0]) < 1e-9} for h in halves]
    assert edge[0] == edge[1] and len(edge[0]) > 2, "a crack along the cut"
    made, nodes = third(dict(most=120, nodes={}, only=["Rail"], moved=[], materials={}))
    left = made["accessors"][made["meshes"][0]["primitives"][0]["indices"]]["count"] // 3
    assert left <= 120 and np.allclose(box("Body"), [[-.1, -.02, -.02], [.1, .02, .02]], atol=1e-6), left

print("PASS weapon model: parts, metres, brand, wear, own paint, loose pieces and every kind of source")

# Limbs: bodies along a line. Two unlike ones, a thin round bar with a bend and a stout square one: closed, facing outward, of the thickness asked for.
import limbs  # noqa: E402

bar = dict(name="Bar", finish="wood", path=[[0, 0, 0], [0, .01, -.3], [0, 0, -.6]], size=[.02, .02, .02], ends=[.002, .002], knots=[[.3, 90, .012, .002]])
post = dict(name="Post", finish="iron", path=[[0, 0, 0], [0, .2, 0], [0, .4, 0]], size=[[.05, .03]] * 3, corner=8, sides=32)
hoop = dict(name="Hoop", finish="iron", path=[[.05 * np.cos(a), .05 * np.sin(a), 0] for a in np.linspace(0, 2 * np.pi, 13)], size=[.01] * 13, step=.01)


def body(piece):
    """Its volume, once it is sure that every edge has two sides that agree which way is out."""
    _, weld = np.unique(np.round(piece["spot"], 7) + 0., axis=0, return_inverse=True)
    face = weld.ravel()[piece["face"]]
    face = face[(face[:, 0] != face[:, 1]) & (face[:, 1] != face[:, 2]) & (face[:, 2] != face[:, 0])]
    edges = np.concatenate([face[:, [0, 1]], face[:, [1, 2]], face[:, [2, 0]]])
    assert len(np.unique(edges, axis=0)) == len(edges) and {tuple(e) for e in edges} == {tuple(e[::-1]) for e in edges}, piece["name"] + " is open or folded"
    a, b, c = (piece["spot"][piece["face"][:, k]] for k in range(3))
    way = np.cross(b - a, c - a)
    whole = np.linalg.norm(way, axis=1) > 1e-10
    assert ((way * piece["normal"][piece["face"]].sum(1)).sum(1)[whole] > 0).all(), piece["name"] + " faces inward"
    return (a * np.cross(b, c)).sum() / 6


grown = [limbs.limb(bar), limbs.limb(post), limbs.limb(hoop)]
for piece, want in zip(grown, (np.pi * .01 ** 2 * .601, .05 * .03 * .4, np.pi * .005 ** 2 * np.pi * .1)):
    assert .92 * want < body(piece) < 1.02 * want, (piece["name"], body(piece) / want)
assert np.allclose(np.ptp(grown[1]["spot"], axis=0), [.05, .4, .03], atol=1e-5) or np.allclose(np.ptp(grown[1]["spot"], axis=0), [.03, .4, .05], atol=1e-5)
swollen = np.linalg.norm(grown[0]["spot"] - [0, .01, -.3], axis=1)
assert .0115 < swollen[abs(grown[0]["spot"][:, 2] + .3) < .002].max() < .0125, "a knot stands out as far as it was told"

# Unrolled: every strip its own place in the picture, at one scale, and still the same bodies.
packed = limbs.pack(grown)
size, taken = 512, np.zeros((512, 512), int)
for number, piece in enumerate(packed):
    assert piece["uv"].min() > 0 and piece["uv"].max() < 1 and np.isclose(body(piece), body(grown[number]))
    for part in dress.loose({**piece, "tangent": piece["spot"], "spot": np.c_[piece["uv"], np.zeros(len(piece["uv"]))]}):
        low, high = (part["uv"].min(0) * size).astype(int), np.ceil(part["uv"].max(0) * size).astype(int)
        assert not taken[low[1]:high[1], low[0]:high[0]].any(), "two strips on one place"
        taken[low[1]:high[1], low[0]:high[0]] = 1
scales = [np.linalg.norm(p["uv"][p["face"][:, 1]] - p["uv"][p["face"][:, 0]], axis=1).sum() / np.linalg.norm(p["spot"][p["face"][:, 1]] - p["spot"][p["face"][:, 0]], axis=1).sum()
          for p in packed]
assert max(scales) / min(scales) < 1.15, scales

# A relief leans the way it rises, whichever way the texture runs: a slope up to +X looks to -X.
x, y = np.meshgrid(np.arange(32) * .001, np.arange(32) * .001)
flat = np.stack([x, y, 0 * x], -1)
for sign, w in ((1, 1), (1, -1), (-1, 1)):
    side, up = np.zeros((32, 32, 4)) + [sign, 0, 0, w], np.zeros((32, 32, 3)) + [0, 0, 1]
    lean = limbs.slopes(.1 * x + .2 * y, flat, side, up, np.zeros((32, 32), int))[5:-5, 5:-5]
    world = side[5:-5, 5:-5, :3] * lean[..., :1] + np.cross(up, side[..., :3])[5:-5, 5:-5] * w * lean[..., 1:]
    assert np.allclose(world, [-.1, -.2, 0], atol=1e-6)
assert (limbs.slopes(.1 * x, flat, side, up, (x > .015).astype(int))[:, 15:17] == 0).all(), "no slope across the gap between two strips"

# Through the whole tool: the grain runs along the shaft and a knot is dark, the hammer leaves marks, a joint is dark, and only then.
own.update(blocks=[], limbs=[dict(bar, material="Bar"), dict(post, material="Post")], nodes={}, materials=dict(
    Bar=dict(size=512, finishes=["wood"]), Post=dict(size=256, finishes=["iron"], close=.01)))
own["finishes"] = dict(
    wood={"from": [200, 180, 150], "colour": [200, 180, 150], "rough": .5, "metal": 0, "mottle": 0, "wood": dict(dark=[90, 60, 30], hands=[[-.5, .05, 1]])},
    iron={"from": [90, 90, 90], "colour": [90, 90, 90], "rough": .4, "metal": 1, "forged": dict(scale=[40, 40, 40], rust=[90, 50, 30], bright=[200, 200, 200], ground=[[0, .4, 0, .06]])})


def grow():
    (work / "own.json").write_text(json.dumps(own))
    dress.main(work / "own.json", "-", work / "gun/own.gltf")
    return {f"{m}_{tag}": np.asarray(Image.open(work / f"gun/own_{m}_{tag}.jpg")).astype(float) for m in ("bar", "post") for tag in ("colour", "surface", "normal")}


seen = grow()
piece = limbs.pack([limbs.limb(own["limbs"][0])])[0]
place, normal, _, owner = dress.spread([{**piece, "tangent": dress.along(piece)}], 512)
tone, on = seen["bar_colour"].mean(-1), owner >= 0
eye = np.linalg.norm(place - np.array(piece["knots"][0][0]), axis=-1)
assert tone[on & (eye < .003)].mean() < .75 * tone[on & (eye > .03)].mean(), "a knot is dark"
rows = tone[8:-8, 8:-8]
assert np.abs(rows[:, 8:] - rows[:, :-8])[on[8:-8, 16:-8] & on[8:-8, 8:-16]].mean() < .6 * np.abs(rows[8:] - rows[:-8])[on[16:-8, 8:-8] & on[8:-16, 8:-8]].mean(), "along the shaft it changes little"
held = abs(place[..., 2] + .5) < .02
assert seen["bar_surface"][..., 1][on & held].mean() < seen["bar_surface"][..., 1][on & (place[..., 2] > -.25)].mean() - 20, "a hand has polished it"
piece = limbs.pack([limbs.limb(own["limbs"][1])])[0]
place, normal, _, owner = dress.spread([{**piece, "tangent": dress.along(piece)}], 256)
on, tone = owner >= 0, seen["post_colour"].mean(-1)
assert seen["post_normal"][on][:, :2].std() > 5, "the hammer left marks"
assert tone[on & (place[..., 1] > .39)].mean() > 1.6 * tone[on & (place[..., 1] < .3) & (place[..., 1] > .1)].mean(), "ground bright at the end"
shade = seen["post_surface"][..., 0]
assert shade[on & (np.linalg.norm(place, axis=-1) < .018)].mean() < 160 and shade[on & (place[..., 1] > .1)].min() > 220, "the shaft that meets it darkens it, and only there"
for finish in ("wood", "iron"):
    own["finishes"][finish].pop(dict(wood="wood", iron="forged")[finish])
plain = grow()
assert plain["post_normal"][on][:, :2].std() < 2 and plain["bar_colour"][dress.spread([{**(p := limbs.pack([limbs.limb(own["limbs"][0])])[0]), "tangent": dress.along(p)}], 512)[3] >= 0].std(0).max() < 12
own["blocks"] = [dict(name="Crate", material="Post", finish="iron", size=[.1, .04, .2], at=[0, 0, 0])]
with np.testing.assert_raises_regex(SystemExit, "Crate"):
    grow()
print("PASS weapon limbs: grown, unrolled, painted")
