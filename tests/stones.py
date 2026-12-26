"""tools/measuring/lidar.py finds its way in a survey's store, stones.py measures invented stones on a slope and on a flat, and
tools/scan_model.py packs a scan whose corners are split along every edge."""
import http.client
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.measuring import lidar, stones  # noqa: E402

# A store of three depths whose index goes on in a second page.
bounds = [0, 0, 0, 1024, 1024, 1024]
pages = {
    "0-0-0-0": {"0-0-0-0": 9, "1-0-0-0": 8, "1-1-1-0": 7, "2-0-0-0": -1, "2-1-0-0": 0},
    "2-0-0-0": {"2-0-0-0": 6, "3-0-0-0": 5, "3-1-1-0": 4},
}
asked = []


def listing(key):
    asked.append(key)
    return pages[key]


found = lidar.nodes(bounds, listing, [(10, 10, 100, 100)])
assert found == {"0-0-0-0": 9, "1-0-0-0": 8, "2-0-0-0": 6, "3-0-0-0": 5}, found
assert asked == ["0-0-0-0", "2-0-0-0"]
assert lidar.nodes(bounds, listing, [(900, 900, 910, 910)]) == {"0-0-0-0": 9, "1-1-1-0": 7}
# A box that only touches a node takes it: points on the edge count as inside.
assert "1-1-1-0" in lidar.nodes(bounds, listing, [(500, 500, 512, 512)])
for url in ("http://example.org/a", "ftp://example.org/a", "file:///etc/hosts"):
    try:
        lidar.Safe().redirect_request(None, None, 302, "", {}, url)
        raise AssertionError("went on to " + url)
    except SystemExit:
        pass
# An answer that breaks off is none, one of unknown length is taken, and nobody waits for one that is too large.
class Wire:
    def __init__(self, text): self.text = text
    def makefile(self, *_): return io.BytesIO(self.text)
def answer(head, body):
    one = http.client.HTTPResponse(Wire(b"HTTP/1.1 200 OK\r\n" + head + b"\r\n\r\n" + body))
    one.begin()
    return one
assert lidar._whole("it", answer(b"Content-Length: 2", b"{}")) == b"{}" and lidar._whole("it", answer(b"Content-Length: 10", b"{}")) is None
assert lidar._whole("it", answer(b"Transfer-Encoding: chunked", b"2\r\n{}\r\n0\r\n\r\n")) == b"{}"
try: lidar._whole("it", answer(b"Content-Length: %d" % (lidar.LARGEST + 1), b""))
except SystemExit as no: assert "larger" in str(no)
else: raise AssertionError("an answer without end is waited for")
lon, lat = lidar.degrees(*lidar.mercator(-118.66, 34.037))
assert abs(lon + 118.66) < 1e-9 and abs(lat - 34.037) < 1e-9

# Ten points on a square metre, with the noise of a real survey.
luck = np.random.default_rng(4)
REAL = [(-6, 2, 2.6, 1.6, 0.9, 0.5), (0, -3, 1.8, 1.7, 0.7, 0.0), (5, 3, 3.0, 1.8, 1.1, 2.3), (9, -2, 1.5, 1.2, 0.6, 1.2)]
outline = [(-12, -8), (13, -8), (13, 8), (-12, 8)]
for steep in (0.0, 0.5):
    at = luck.uniform((-20, -16), (21, 16), (13000, 2))
    height = 3 + steep * at[:, 1] + luck.normal(0, 0.02, len(at))
    for x, z, length, breadth, tall, turn in REAL:
        d = at - (x, z)
        u = d @ (np.cos(turn), np.sin(turn)) / (length / 2)
        v = d @ (-np.sin(turn), np.cos(turn)) / (breadth / 2)
        height += tall * np.maximum(0, 1 - (u * u + v * v) ** 2)
    # A lamp post stands among them, and a stone outside the outline.
    height += np.where(np.hypot(*(at - (-10, -5)).T) < 0.35, 5.0, 0)
    height += np.where(np.hypot(*(at - (17, 0)).T) < 1.0, 1.0, 0)
    got = stones.measure(at, height, outline)
    assert len(got) == len(REAL), (steep, got)
    for x, z, length, breadth, tall, turn in REAL:
        g = min(got, key=lambda r: np.hypot(r[0] - x, r[1] - z))
        assert np.hypot(g[0] - x, g[1] - z) < 0.25, (steep, g)
        assert abs(g[2] - length) < 0.25 * length and abs(g[3] - breadth) < 0.25 * breadth, (steep, g, length, breadth)
        assert abs(g[4] - tall) < 0.2 * tall + 0.05, (steep, g, tall)
        assert abs(g[6] - 3 - steep * z) < 0.35, (steep, g)
        if length > 1.4 * breadth:
            off = (g[5] - turn + np.pi / 2) % np.pi - np.pi / 2
            assert abs(off) < 0.25, (steep, g, turn)
# In a heap, stones reach to their neighbours: four in a row, each 1.6 m wide, on ground that is not seen between them.
at = luck.uniform((-10, -8), (10, 8), (9000, 2))
across = (at[:, 0] + 3.2) / 1.6
bump = np.where((across > 0) & (across < 4) & (abs(at[:, 1]) < 0.8), 0.4 + 0.5 * np.abs(np.sin(across * np.pi)) * np.cos(at[:, 1] * np.pi / 1.6), 0)
box = [(-4, -2), (4, -2), (4, 2), (-4, 2)]
row = stones.measure(at, bump, box, heap=True, soft=0.1)
single = stones.measure(at, bump, box, soft=0.1)
assert len(row) == 4 == len(single), (row, single)
assert np.allclose(sorted(r[0] for r in row), [-2.4, -0.8, 0.8, 2.4], atol=0.2), row
assert np.mean([r[2] * r[3] for r in row]) > 1.1 * np.mean([r[2] * r[3] for r in single]), (row, single)
assert stones.measure(np.zeros((0, 2)), np.zeros(0), outline) is None
assert stones.measure(np.c_[np.arange(20) / 4, np.zeros(20)], np.zeros(20), outline) is None, "points on one line are no ground"
assert stones.measure(luck.uniform(-20, 20, (9000, 2)), np.zeros(9000), outline) == [], "bare ground has no stones"
for wrong in ([], [(0, 0), (1, 1)]):
    try:
        stones.measure(at, bump, wrong)
        raise AssertionError("took an outline without ground in it")
    except ValueError:
        pass
frame = {"at": [-118.497, 34.011], "is": [15000, 3000], "metres": [90600, 111100]}
spot = stones.place({"lon": np.array([-118.487]), "lat": np.array([34.021])}, frame)
assert np.allclose(spot, [[15906, 1889]])
print("STONES OK, measured on a flat and on a slope")

try:
    import meshoptimizer  # noqa: F401
    from PIL import Image
except ImportError:
    print("SKIP scan_model: meshoptimizer or Pillow is not installed")
    sys.exit()

# A lump of 5,000 triangles, each with corners of its own, twice as long along z as along x.
n = 50
a, b = np.meshgrid(np.linspace(0, np.pi, n + 1), np.linspace(0, 2 * np.pi, n + 1), indexing="ij")
v = np.stack([np.sin(a) * np.cos(b), np.cos(a), 2 * np.sin(a) * np.sin(b)], -1) * (1 + 0.05 * np.sin(5 * a) * np.cos(6 * b))[..., None]
uv = np.stack([a / np.pi, b / (2 * np.pi)], -1)
i = np.arange(n)[:, None] * (n + 1) + np.arange(n)
faces = np.concatenate([np.stack([i, i + 1, i + n + 1], -1), np.stack([i + 1, i + n + 2, i + n + 1], -1)]).reshape(-1, 3)
v, uv = v.reshape(-1, 3)[faces].reshape(-1, 3).astype("f4"), uv.reshape(-1, 2)[faces].reshape(-1, 2).astype("f4")
side = np.cross(v[1::3] - v[::3], v[2::3] - v[::3])
side = np.repeat(side / np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9), 3, 0).astype("f4")
with tempfile.TemporaryDirectory() as work:
    lump = Path(work) / "scans/lump"
    lump.mkdir(parents=True)
    index = np.arange(len(v), dtype="u4")
    blobs = [v, side, uv, index]
    (lump / "lump.bin").write_bytes(b"".join(x.tobytes() for x in blobs))
    starts = np.cumsum([0] + [x.nbytes for x in blobs])
    kinds = [("VEC3", 5126), ("VEC3", 5126), ("VEC2", 5126), ("SCALAR", 5125)]
    names = ["colour", "relief", "arm"]
    for name, paint in zip(names, [(180, 120, 60), (128, 128, 255), (200, 230, 0)]):
        Image.new("RGB", (64, 64), paint).save(lump / (name + ".png"))
    (lump / "lump.gltf").write_text(json.dumps({
        "buffers": [{"uri": "lump.bin"}], "nodes": [{"mesh": 0}],
        "bufferViews": [{"buffer": 0, "byteOffset": int(s), "byteLength": x.nbytes} for s, x in zip(starts, blobs)],
        "accessors": [{"bufferView": k, "type": t, "componentType": c, "count": len(x)} for k, ((t, c), x) in enumerate(zip(kinds, blobs))],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
        "images": [{"uri": x + ".png"} for x in names], "textures": [{"source": k} for k in range(3)],
        "materials": [{"normalTexture": {"index": 1}, "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 2}}}],
    }))
    # The same scan with its picture places as whole numbers in a second file reads alike. One whose data ends too soon is refused.
    from tools import scan_model

    plain = scan_model.read(lump / "lump.gltf")
    g = json.loads((lump / "lump.gltf").read_text())
    (lump / "more.bin").write_bytes(np.round(uv * 65535).astype("u2").tobytes())
    g["buffers"].append({"uri": "more.bin"})
    g["bufferViews"][2] = {"buffer": 1, "byteLength": len(uv) * 4}
    g["accessors"][2] |= {"componentType": 5123, "normalized": True}
    (lump / "other.gltf").write_text(json.dumps(g))
    for one, two in zip(plain[:4], scan_model.read(lump / "other.gltf")):
        assert np.allclose(one, two, atol=1e-4)
    for change in ({"count": len(uv) + 1}, {"sparse": {}}):
        bad = json.loads(json.dumps(g))
        bad["accessors"][2] |= change
        (lump / "bad.gltf").write_text(json.dumps(bad))
        try:
            scan_model.read(lump / "bad.gltf")
            raise AssertionError(f"read a scan with {change}")
        except SystemExit:
            pass
    out = Path(work) / "out"
    subprocess.run([sys.executable, ROOT / "tools/scan_model.py", lump.parent, out, "lump", "--triangles", "800", "--size", "32"], check=True)
    sheet = json.loads((out / "sheet.json").read_text())["lump"]
    assert 300 < sheet["triangles"] <= 800, sheet
    # Its length lies along x now, and it stands on the ground.
    assert sheet["size"][0] > 1.8 * sheet["size"][2], sheet
    body = (out / "body.glb.bin").read_bytes()
    head = json.loads(body[20 : 20 + int.from_bytes(body[12:16], "little")])
    spot = head["accessors"][head["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
    assert abs(spot["min"][1]) < 0.03 and spot["max"][1] > 1.9, spot
    assert np.allclose(sheet["tone"], [0.456, 0.188, 0.045], atol=0.02), sheet
    relief = np.asarray(Image.open(out / "lump_relief.jpg.bin"))
    assert np.allclose(relief.mean((0, 1)), [128, 128, 200], atol=3), "slope in red and green, openness in blue"
    # A shading picture for another layout: half of it is background.
    wrong = np.full((64, 64, 3), (200, 230, 0), "u1")
    wrong[:32, :, 0] = 0
    Image.fromarray(wrong).save(lump / "arm.png")
    said = subprocess.run([sys.executable, ROOT / "tools/scan_model.py", lump.parent, out, "lump", "--size", "32"], check=True, capture_output=True, text=True)
    assert "Left out" in said.stdout, said.stdout
    assert np.asarray(Image.open(out / "lump_relief.jpg.bin"))[..., 2].min() > 250
print("SCAN MODEL OK")
