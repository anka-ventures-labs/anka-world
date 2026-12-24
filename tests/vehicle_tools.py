"""Checks tools/vehicles on made-up shapes with known answers."""

import contextlib
import io
import json
import shutil
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np
import shapely
import shapely.geometry as sg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from vehicles import blend, carve, crease, pack, panels, photos, shapes, skim, tuck, upholstery, wheels
from vehicles import far as light_copy
from vehicles import variant
from vehicles.sheet import Sheet

rng = np.random.default_rng(7)


def wound(v, n, f):
    """Share of triangles that face the way their corners do."""
    f = np.asarray(f, int)
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return ((g * n[f].sum(1)).sum(1) > 0).mean()


# Photographs. Marks on an invented van, seen by four cameras that are then lost.
half = {"lamp": (0.7, 0.8, -2.0), "sill": (0.8, 0.3, -1.0), "seam": (0.85, 0.9, 0.0), "roof": (0.6, 1.8, 0.3),
        "tail": (0.75, 1.0, 1.9), "glass": (0.62, 1.7, -0.9), "arch": (0.86, 0.35, -0.7), "hinge": (0.84, 1.2, 0.9)}  # fmt: skip
true = {k + "_r": np.array(p) for k, p in half.items()}
true |= {k + "_l": np.array(p) * [-1, 1, 1] for k, p in half.items()}
true["badge"] = np.array((0, 0.75, -2.1))
size = (3000, 2000)
stand = dict(left=((-5, 1.6, -4), 3200), front=((0.8, 1.4, -7), 3600), right=((5.5, 1.9, -3), 3000), high=((-3, 3.4, -5), 2800))  # fmt: skip
real = {}
for v, (at, focal) in stand.items():
    c = photos.Camera.rough(at, (0, 0.9, -0.3), focal, size)
    c.c[7:] = -0.06, 0.01
    real[v] = c
some = rng.uniform((-0.8, 0.3, -2), (0.8, 1.8, 2), (40, 3))
way = real["left"].sight(real["left"].project(some)[0])
ideal = some - real["left"].place
assert ((way * ideal).sum(1) / np.linalg.norm(ideal, axis=1)).min() > 1 - 1e-10, "sight undoes project"

rough = {k: p + rng.normal(0, 0.06, 3) for k, p in true.items()}
marks = {
    k: (rough[k], {v: c.project(p)[0][0] + rng.normal(0, 0.5, 2) for v, c in real.items()})
    for k, p in true.items()
}
guess = {
    v: photos.Camera.rough(np.add(at, rng.normal(0, 0.3, 3)), (0.1, 0.8, -0.2), focal * 1.08, size)
    for v, (at, focal) in stand.items()
}
twins = [(k + "_l", k + "_r") for k in half]
spec = [("lamp_l", "tail_l", float(np.linalg.norm(true["lamp_l"] - true["tail_l"])))]
# One mark is on the wrong thing in one photo.
marks["roof_l"][1]["high"] += [60, -45]
cameras, points, miss = photos.solve(marks, guess, twins, spec, {"badge": true["badge"]})
off = {k: np.linalg.norm(points[k] - p) for k, p in true.items()}
# What no mark can tell: the whole car sliding or tipping about the badge. Take that out.
P, Q = np.array([points[k] for k in true]), np.array(list(true.values()))
U, _, Vt = np.linalg.svd((P - P.mean(0)).T @ (Q - Q.mean(0)))
turn = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt
left = np.linalg.norm((P - P.mean(0)) @ turn + Q.mean(0) - Q, axis=1)
assert left.max() < 0.006, f"marks come back within 6 mm: {left.max():.4f}"
assert np.degrees(np.arccos((np.trace(turn) - 1) / 2)) < 90
worst = max((e, v, k) for v, m in miss.items() for k, e in m.items())
assert worst[1:] == ("high", "roof_l"), f"the wrong mark stands out: {worst}"
for wrong in ({"mark": (np.zeros(3), {"nobody": (1, 1)})}, {k: marks[k] for k in ("badge", "roof_l")}):
    try:
        photos.solve(wrong, guess, (), spec)
        raise SystemExit("solve took marks it cannot use")
    except ValueError:
        pass

X, gap = photos.meet({v: c.project(some[:1])[0] for v, c in real.items()}, real)
assert np.linalg.norm(X - some[0]) < 1e-5 and gap < 1e-5, "sight lines meet"

t = np.linspace(0, 1, 200)
arch = np.c_[
    0.85 + 0.03 * np.sin(np.pi * t), 0.35 + 0.42 * np.sin(np.pi * t), -1.3 - 0.42 * np.cos(np.pi * t)
]
traces = {v: real[v].project(arch[5:-5:12])[0] + rng.normal(0, 0.4, (16, 2)) for v in ("right", "front")}
traces["left"] = real["left"].project(arch[5:-5:12] * [-1, 1, 1])[0]
found, missed = photos.line(traces, real, arch[[0, 50, 100, 150, 199]] + [0.03, -0.02, 0.02], mirrored=True)
d = np.linalg.norm(found[:, None] - arch[None], axis=2).min(1)
assert d[12:-12].max() < 0.004 and max(missed.values()) < 1.5, f"an arch in space: {d.max():.4f} {missed}"

# A wall painted with its own ruler reads the same once laid flat.
small = photos.Camera(np.r_[real["left"].c[:6], np.log(320), -0.06, 0.01], (300, 200))
x, y = np.meshgrid(np.arange(300) + 0.5, np.arange(200) + 0.5)
ray = small.sight(np.c_[x.ravel(), y.ravel()])
hit = small.place + ray * ((-0.8 - small.place[0]) / ray[:, 0])[:, None]
photo = np.clip(np.c_[120 + 60 * hit[:, 2], 40 + 100 * hit[:, 1]], 0, 255).reshape(200, 300, 2)
flat = photos.flatten(photo, small, (-0.8, 0, 0), (0, 0, 1), (0, 1, 0), (-0.8, 0.8), (0.3, 1.3), 100)
a, b = -0.8 + np.arange(160) / 100, 1.3 - np.arange(100) / 100
assert np.abs(flat[..., 0] - (120 + 60 * a)).max() < 3 and np.abs(flat[..., 1].T - (40 + 100 * b)).max() < 3
print("PASS cameras, marks, lines and flat drawings from photographs")

# A bonnet: a sheet over scattered points, cut along a line into two panels.
crown = lambda x, z: 0.9 - 0.12 * x**2 - 0.05 * (z + 1.5) ** 2
cloud = rng.uniform((0, -2), (0.8, -1), (900, 2))
cloud = np.c_[cloud[:, 0], crown(*cloud.T), cloud[:, 1]]
s = Sheet(np.linspace(0, 0.8, 5), np.linspace(-2, -1, 5), lambda u, v: np.c_[u, 0.8 + 0 * u, v], 60, 60)
missed = s.fit(cloud + rng.normal(0, 0.0005, cloud.shape), centre=("u0",))
s.sign = int(np.sign(s.frame(np.array([0.4]), np.array([-1.5]))[2][0, 1])) * s.sign
s.grid()
assert (s.N[:, 1] > 0.9).all() and np.abs(s.P[:, 1] - crown(s.P[:, 0], s.P[:, 2])).max() < 0.0015
edge = s.frame(np.zeros(20), np.linspace(-1.95, -1.05, 20))
assert np.abs(s.eval(np.zeros(20), np.linspace(-2, -1, 20))[:, 0]).max() < 1e-4, "it reaches the centre plane"
assert np.abs(edge[2][:, 0]).max() < 1e-3, "and crosses it squarely"
f = panels.Flat(s)
assert f.sym == [(0, 0.0)]
x = np.linspace(0, 0.8, 60)
shut = panels.on(s, f, np.c_[x, crown(x, -1.45 + 0.1 * x), -1.45 + 0.1 * x], ext=0.02)
rim = [[(f.pu[a], f.pv[b]) for a, b in q] for q in (((0, 0), (-1, 0)), ((-1, 0), (-1, -1)), ((-1, -1), (0, -1)), ((0, -1), (0, 0)))]  # fmt: skip
F = panels.faces([*rim, shut])
assert len(F) == 2
two = [panels.cut(s, f, panels.face(F, p), gap=0.004) for p in ((0.4, 0.2), (0.4, 0.8))]
for v, n, tri in two:
    assert wound(v, n, tri) > 0.999 and np.abs(np.linalg.norm(n[tri], axis=2) - 1).max() < 1e-6
    assert v[:, 0].min() > -1e-3
    face = n[:, 1] > 0.9
    assert np.abs(v[face, 1] - crown(v[face, 0], v[face, 2])).max() < 0.004
face = [v[n[:, 1] > 0.35] for v, n, _ in two]
face = [v[(v[:, 0] > 0.1) & (v[:, 0] < 0.7)] for v in face]
apart = np.linalg.norm(face[0][:, None] - face[1][None], axis=2).min()
assert 0.0035 < apart < 0.0055, f"the shut gap is even: {apart:.4f}"
eye = np.array([1.0, 3.0, -4.0])
aim = np.array([[0.3, crown(0.3, -1.4), -1.4], [0.6, crown(0.6, -1.7), -1.7]])
way = (aim - eye) / np.linalg.norm(aim - eye, axis=1, keepdims=True)
place = s.eval(*panels.lay(eye, way, s).T)
assert np.linalg.norm(place - aim, axis=1).max() < 0.002, "a photo's pixel lands on the sheet"
print("PASS a fitted sheet, its shut line and its panels")

# Two flat sheets that meet at a ridge become one curve; a lip on one of them follows.
z, r = np.linspace(-0.3, 0.3, 61), np.linspace(0, 0.06, 25)
grids = [np.stack([np.broadcast_to(k * r, (61, 25)), np.broadcast_to(-0.8 * r * (k > 0), (61, 25)), np.broadcast_to(z[:, None], (61, 25))], -1) for k in (0.6, -1.0)]  # fmt: skip
fade = np.clip((0.2 - np.abs(z)) / 0.1, 0, 1)
b = blend.Blend(*[blend.steps(q, 25, 0.055) for q in grids], fade)
mid = b.new[30]
bend = np.degrees(np.arccos(np.clip((shapes.nrm(np.diff(mid, axis=0))[1:] * shapes.nrm(np.diff(mid, axis=0))[:-1]).sum(1), -1, 1)))  # fmt: skip
assert bend.max() < 4, f"no crease: {bend.max():.1f}"
assert (
    np.abs(b.new[[0, -1]] - b.old[[0, -1]]).max() < 1e-4
    and np.abs(b.new[:, [0, -1]] - b.old[:, [0, -1]]).max() < 1e-9
)
d = np.r_[0, 0.01, 0.03, 0.054, 0.08]
up = np.tile([[0.0, 1.0, 0.0]], (5, 1))
flat = np.c_[-d, 0 * d, 0 * d]
moved, way = b.carry(flat, up, 1, np.full(5, 30.0), d, up)
lip, _ = b.carry(flat - up * 0.01, up, 1, np.full(5, 30.0), d, up)
slope = shapes.nrm(np.array([[0.8, 0.6, 0.0]]))
under, other = b.carry(np.zeros((1, 3)), slope, -1, np.array([30.0]), np.zeros(1), slope)
assert np.allclose(moved[0], under[0]) and (way[0] * other[0]).sum() > 0.9999, "one seam, one direction"
assert np.allclose(np.linalg.norm(lip - moved, axis=1), 0.01) and np.allclose(moved[-1], flat[-1])
assert moved[0, 1] < -0.004 and np.abs(moved[3] - flat[3]).max() < 2e-4
print("PASS a crease becomes a curve")

# Wheels.
v, n, tri = wheels.orient(wheels.tyre(235, 45, 18, 0.203, -0.11), lambda v: np.c_[v[:, 0] * 0, v[:, 1:]])
reach = np.hypot(v[:, 1], v[:, 2])
assert abs(reach.max() * 2 - (18 * 0.0254 + 2 * 0.235 * 0.45)) < 0.001, "a tyre's size is on its wall"
assert abs(np.ptp(v[:, 0]) - 0.235) < 0.002 and wound(v, n, tri) > 0.98
star = sg.Point(0, 0).buffer(0.05).union(sg.box(0, -0.02, 0.2, 0.02))
v, n, tri = wheels.relief(star, lambda q: -0.1 * np.hypot(*q.T), wall=0.03)
assert abs(v[:, 0].max()) < 2e-3 and v[:, 0].min() < -0.045 and wound(v, n, tri) > 0.99
v, n, tri = wheels.disc()
assert abs(np.hypot(v[:, 1], v[:, 2]).max() - 0.1775) < 1e-6
print("PASS tyre, spoke and disc")

# Trim and covers.
path = np.c_[np.linspace(-0.5, 0.5, 40), 0.9 + 0.05 * np.cos(np.linspace(-1.5, 1.5, 40)), np.zeros(40)]
v, n, tri = shapes.tube(path, shapes.oval(0.01, 0.006))
assert wound(v, n, tri) > 0.999
v, n, tri = shapes.plate(sg.box(0, 0, 0.1, 0.06), lambda p, h: np.c_[p[:, 0], h, -p[:, 1]], 0.01)
assert abs(np.ptp(v[:, 1]) - 0.01) < 1e-6 and abs(np.ptp(v[:, 0]) - 0.1) < 1e-4
assert n[np.argmax(v[:, 1]), 1] > 0.99 and wound(v, n, tri) > 0.999
ring = sg.box(0, 0, 0.1, 0.06).difference(sg.box(0.03, 0.02, 0.07, 0.04))
v, n, tri = shapes.plate(ring, lambda p, h: np.c_[p[:, 0], h, -p[:, 1]], 0.01)
wall = np.abs(v[:, 1] + 0.01) < 1e-9
hole = wall & (np.abs(v[:, 0] - 0.05) < 0.03) & (np.abs(v[:, 2] + 0.03) < 0.015)
assert abs(np.ptp(v[wall, 0]) - 0.1) < 1e-4 and abs(np.ptp(v[hole, 0]) - 0.04) < 1e-4, "edges roll outwards"
dome = lambda p: np.c_[p[:, 0], 0.5 - 0.4 * (p**2).sum(1), p[:, 1]]
cover = upholstery.Cover(
    sg.box(-0.25, -0.2, 0.25, 0.2), dome, [dict(line=np.array([[0, -0.3], [0, 0.3]]), twin=0.006)]
)
cover.face(np.zeros((1, 2)), (0, 2, 0))
pieces = cover.panels()
assert len(pieces) == 2
for piece in pieces:
    v, n, tri, p = cover.mesh(piece)
    assert wound(v, n, tri) > 0.99 and n[:, 1].min() > 0.3
    up = v[:, 1] - dome(p)[:, 1]
    assert (
        up[np.abs(p[:, 0]) < 1e-6].max() < -0.002 < 0.003 < up[np.abs(np.abs(p[:, 0]) - 0.12) < 0.02].min()
    ), "a tuck and a puff"
v, n, tri = cover.thread()
rows = np.abs(v[:, 0])
assert len(v) > 1500 and 0.004 < rows.min() and rows.max() < 0.008, "two rows beside the seam"
print("PASS trim, covers, seams and thread")

# A rounded box carved from its outlines alone, one photograph misplaced by 5 mm.
R, box = 0.02, np.array([0.10, 0.06, 0.04])
hull = lambda d: (np.abs(d) * (box - R)).sum(1) + R
middle = np.array([-0.9, 1.1, -0.6])
origin, normal, photo = [], [], []
slip = np.array([0.0, 0.005, 0.0])
for i, way in enumerate(rng.normal(size=(14, 3))):
    way /= np.linalg.norm(way)
    a = np.cross(way, [0.0, 1.0, 0.0])
    a /= np.linalg.norm(a)
    turn = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    d = np.cos(turn)[:, None] * a + np.sin(turn)[:, None] * np.cross(way, a)
    origin.append(middle + d * hull(d)[:, None] + (slip if i == 4 else 0))
    normal.append(d)
    photo += [f"p{i}"] * len(d)
u, reach, miss, moves = carve.fit(np.vstack(origin), np.vstack(normal), photo, middle, slack=0.004, bend=1e-6)
looked = (u @ np.vstack(normal).T).max(1) > np.cos(0.05)
off = np.abs(reach - hull(u))[looked].max()
assert off < 0.004, f"the box comes back where a photograph looked: {off:.4f}"
assert np.argmax([np.linalg.norm(m) for m in moves.values()]) == 4, "and the misplaced photograph is named"
v, n, tri = carve.Body(middle, u, reach).mesh(k=5)
assert wound(v, n, tri) > 0.999 and np.abs(np.ptp(v, axis=0) - 2 * box).max() < 0.008
cap, tray = [
    carve.piece(v, n, tri, [((lambda q, s=s: s * (q[:, 1] - middle[1]) - 0.0015), 0.002)]) for s in (1, -1)
]
assert abs(cap[0][:, 1].min() - tray[0][:, 1].max() - 0.003) < 1e-3, "a 3 mm gap between two halves"
assert wound(*cap) > 0.98 and wound(*tray) > 0.98
six = np.vstack([np.eye(3), -np.eye(3)])
u, reach = carve.opened(six, np.tile(box, 2), R)
assert np.abs(reach - hull(u)).max() < 1e-6, "planes alone give a box with one edge radius"
print("PASS a part carved from outlines")

# Nothing inside pokes through the skin.
u, w = np.meshgrid(np.linspace(0, np.pi, 90), np.linspace(0, 2 * np.pi, 180), indexing="ij")
ball = np.stack([np.sin(u) * np.cos(w), np.cos(u), np.sin(u) * np.sin(w)], -1)
v, n, tri = shapes.face(shapes.grid(ball), (0, 0, 0))
v, n, tri = v, v / np.linalg.norm(v, axis=1, keepdims=True), tri
skin = tuck.Skin([(v, n, tri, 0.01)], step=0.02, middle=(0, 0, 0))
way = rng.normal(size=(300, 3))
way /= np.linalg.norm(way, axis=1, keepdims=True)
inside = way * rng.uniform(0.5, 0.97, 300)[:, None]
kept, moved = skin.tuck(inside)
assert np.abs(kept - inside).max() < 1e-12 and moved == 0
outside, moved = skin.tuck(way * rng.uniform(0.995, 1.05, 300)[:, None])
assert np.linalg.norm(outside, axis=1).max() < 0.992 and moved > 0.04
print("PASS the skin holds its inside")

# Packing: weld, thin, mend, shade, write.
g = np.linspace(-0.5, 0.5, 60)
a, b = np.meshgrid(g, g, indexing="ij")
floor = shapes.face(shapes.grid(np.stack([a, a * 0, b], -1)), (0, 1, 0))
wall = shapes.face(shapes.grid(np.stack([a, b + 0.5, a * 0 - 0.5], -1)), (0, 0.5, 1))
v, n, tri = floor
hem = np.abs(v[:, 0]) > 0.499
bent = n.copy()
bent[hem] = shapes.nrm(np.c_[np.sign(v[hem, 0]) * 2, np.ones(hem.sum()), np.zeros(hem.sum())])
half = tri.reshape(2, -1, 3)
joined = pack.join([(v, n, half[0]), (v, n, half[1])])
assert len(joined[0]) == 3600 and len(joined[2]) == len(tri), "pieces weld"
v, bent, tri = v.astype(np.float32), bent.astype(np.float32), tri.astype(np.uint32)
kept = pack.thin(v, bent, tri, np.ones(len(v), np.float32), 0.0005, 0.0)
assert len(kept) < tri.size / 10
spot = np.exp(-((np.hypot(v[:, 0], v[:, 2]) / 0.12) ** 2)).astype(np.float32)
size = [len(pack.thin(v, bent, tri, spot, 0.0005, 0.0, tone)) for tone in (0.0005, 0.02)]
assert size[1] > 2 * size[0], f"tone keeps a soft shadow round: {size}"
corner, way = pack.mend(v, bent, tri, kept)
assert (way[..., 1] > 0.98).all(), "a thinned face keeps its own direction, not its hem's"

# A corner under another part takes its shade from outside, not from its darkness.
under = np.hypot(v[:, 0], v[:, 2]) < 0.05
dark = np.where(under, 0.0, 0.8)[:, None] * np.ones(2)
lit = pack._uncover(v, n, dark, under)
assert np.allclose(lit, 0.8), "no stain round a part that lies on it"
assert np.allclose(pack._uncover(v, -n, dark, under & False), dark), "nothing hidden, nothing changed"
far = pack._uncover(np.vstack([v, v]), np.vstack([n, -n]), np.vstack([dark, dark * 0.25]), np.tile(under, 2))
assert np.allclose(far[len(v) :], 0.2, atol=0.02), "each side of a sheet asks its own side"

with tempfile.TemporaryDirectory() as folder:
    tmp = folder + "/t"
    groups = {("body", "paint"): [floor, wall], ("door", "glass"): [(*wall[:2], wall[2])]}
    blender = shutil.which("blender")
    if not blender:
        raw = {k: pack.join(q) for k, q in sorted(groups.items())}
        np.savez(tmp + "-open.npz", **{"paint.body": np.full(len(raw["body", "paint"][0]), 0.5, np.float32)})
    with contextlib.redirect_stdout(io.StringIO()):
        count = pack.write(groups, folder + "/a.glb", shade=dict(reach=0.6, samples=48, clear=["glass"]), kept=not blender, tmp=tmp)  # fmt: skip
    data = Path(folder + "/a.glb").read_bytes()
    magic, version, length = struct.unpack("<4sII", data[:12])
    size = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20 : 20 + size])
    assert magic == b"glTF" and length == len(data)
    assert [q["name"] for q in doc["nodes"]] == ["body_paint", "door_glass"] == list(count)
    tints = [("COLOR_0" in q["primitives"][0]["attributes"]) for q in doc["meshes"]]
    assert tints == [True, False], "glass is not shaded"
    box = doc["accessors"][doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
    assert np.allclose(box["min"], [-0.5, 0, -0.5], atol=1e-3) and np.allclose(
        box["max"], [0.5, 1, 0.5], atol=1e-3
    )
    if blender:
        raw = np.load(tmp + "-raw.npz")
        seen, at = np.load(tmp + "-open.npz")["paint.body"], raw["paint.body_v"]
        up = raw["paint.body_n"][:, 1] > 0.9
        mid = np.abs(at[:, 0]) < 0.3
        foot, open_ = seen[up & mid & (at[:, 2] < -0.45)].mean(), seen[up & mid & (at[:, 2] > 0.4)].mean()
        assert foot < 0.75 and open_ > 0.93, f"a corner is dark: {foot:.2f} {open_:.2f}"
        # A room with one window: the sill sees sky, the far floor little.
        shell = {}
        for name, (a, b, c) in dict(back=((-0.5, 0, 0.5), (1, 0, 0), (0, 1, 0)), left=((-0.5, 0, -0.5), (0, 0, 1), (0, 1, 0)), right=((0.5, 0, -0.5), (0, 0, 1), (0, 1, 0)), top=((-0.5, 1, -0.5), (1, 0, 0), (0, 0, 1)), pane=((-0.5, 0, -0.5), (1, 0, 0), (0, 1, 0))).items():  # fmt: skip
            a, b, c = map(np.array, (a, b, c))
            shell[name + "_v"], shell[name + "_f"] = (
                np.array([a, a + b, a + b + c, a + c], float),
                np.array([[0, 1, 2], [0, 2, 3]]),
            )
        np.savez(folder + "/shell.npz", **shell)
        raw = {("room", "carpet"): pack.join([(floor[0] * 0.98 + [0, 0.01, 0], floor[1], floor[2])])}
        plan = dict(colour={"carpet": [0.1, 0.1, 0.1]}, passes={"pane": 0.7}, samples=48)
        lit = pack.daylight(raw, folder + "/shell.npz", plan, tmp)["room", "carpet"]
        z = raw["room", "carpet"][0][:, 2]
        near, far = lit[z < -0.35, 0].mean(), lit[z > 0.35, 0].mean()
        assert 0.1 < near < 0.4 and far < near / 2, f"daylight falls away from a window: {near:.2f} {far:.2f}"
        assert lit[:, 1].max() < lit[:, 0].max() / 3, (
            "a floor below the sill gets little light from the ground"
        )
    else:
        print("SKIP traced shade: Blender is not installed")
print("PASS packing and traced light")
# A roof known only by its edge and by its outline in three photographs from one side.
roof = lambda x, z: 1.4 - 0.25 * x**2 - 0.12 * z**2 + 0.03 * np.sin(2 * z)
half = Sheet(np.linspace(-1.5, 1.5, 8), np.linspace(0, 0.8, 5), lambda u, v: np.c_[v, 1.2 + 0 * u, u])
z = np.linspace(-1.4, 1.4, 30)
rim = np.c_[0 * z + 0.75, roof(0.75, z), z]
g = np.stack(np.meshgrid(np.linspace(-0.8, 0.8, 300), np.linspace(-1.5, 1.5, 600)), -1).reshape(-1, 2)
seen = []
for at in ((-6, 1.1, 0.3), (-5, 1.2, -4), (-4, 1.0, 6)):
    eye = photos.Camera.rough(at, (0, 1.2, 0), 1500, (1500, 1000))
    q = eye.project(np.c_[g[:, 0], roof(*g.T), g[:, 1]])[0]
    across = np.arange(q[:, 0].min() + 60, q[:, 0].max() - 60, 30)
    seen.append(skim.planes(eye, [[x, q[np.abs(q[:, 0] - x) < 4, 1].min()] for x in across], (750, 900)))
miss, past = skim.fit(half, rim, planes=seen, stiff=1e-2, centre=("v0",))
ridge = half.P[(half.P[:, 0] < 0.02) & (np.abs(half.P[:, 2]) < 1.2)]
off = np.abs(ridge[:, 1] - roof(ridge[:, 0], ridge[:, 2])).max()
assert miss.max() < 0.004 and max(np.nanmax(np.abs(p)) for p in past) < 0.012 and off < 0.012, f"a ridge from outlines alone: {off:.3f}"
print("PASS a sheet that touches outlines")

# A door with one crease that dies away: smooth beside it, folded on it, and cut like any sheet.
door = Sheet(np.linspace(0, 1, 6), np.linspace(0, 0.6, 5), lambda u, v: np.c_[0.9 - 0.1 * (v - 0.3) ** 2, v + 0.4, u], 160, 90)
lay_ = panels.Flat(door)
fold = crease.Creased(door, [dict(line=lay_.to(np.linspace(0.1, 0.9, 9), np.full(9, 0.3)), high=[0.008] * 7 + [0.004, 0], wide=(0.1, 0.2), sharp=0.002)])
u, v = np.full(5, 0.4), np.array([0.05, 0.295, 0.3, 0.305, 0.45])
up = np.linalg.norm(fold.eval(u, v) - door.eval(u, v), axis=1)
assert np.allclose(up[[0, 2, 4]], [0, 0.008, 0], atol=2e-4), up
turn = lambda a, b: np.degrees(np.arccos((fold.frame(np.array([0.4]), np.array([a]))[2] * fold.frame(np.array([0.4]), np.array([b]))[2]).sum()))
assert 11 < turn(0.293, 0.307) < 15 and turn(0.44, 0.454) < 0.5, "it turns on its line and nowhere else"
u1, v1, d1 = fold.foot(fold.eval(u, v) + fold.frame(u, v)[2] * 0.004)
assert np.abs(d1 - 0.004).max() < 2e-4
m = panels.cut(fold, panels.Flat(fold), sg.box(0.05, 0.05, 0.6, 0.5), cell=0.02)
wound(*m)
few = panels.bare(fold, panels.Flat(fold), sg.box(0.05, 0.05, 0.6, 0.5), cell=0.2, step=0.15)
wound(*few)
assert len(few[2]) < 40 < len(m[2]) and np.abs(np.ptp(few[0], axis=0)[1:] - np.ptp(m[0], axis=0)[1:]).max() < 0.02, "a light copy of the same panel"
print("PASS a crease on a sheet")

# A light copy for the distance: what is shut in goes, the outside stays where it is.
def ball(radius, at, n=60):
    a, b = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n), indexing="ij")
    way = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
    k = (np.arange(n - 1)[:, None] * 2 * n + np.arange(2 * n - 1)).ravel()
    return way * radius + at, way, np.r_[np.c_[k, k + 1, k + 2 * n], np.c_[k + 1, k + 2 * n + 1, k + 2 * n]]


with tempfile.TemporaryDirectory() as folder:
    lay_ = lambda part, finish, radius, at: (part, finish, *ball(radius, at), None, np.ones(7200, np.float32), None)
    pack.glb([lay_("body", "paint", 0.8, (0, 1, 0)), lay_("body", "engine", 0.4, (0, 1, 0)), lay_("body", "cover", 0.95, (0, 1, 0)), lay_("ball", "trim", 0.1, (0, 0.1, 1.5))], str(Path(folder) / "body.glb.bin"))
    looks = {"paint": {"kind": "paint"}, "engine": {"kind": "trim"}, "cover": {"kind": "glass", "lamp": True}, "trim": {"kind": "trim"}}
    (Path(folder) / "sheet.json").write_text(json.dumps({"finishes": looks, "size": [10, 2, 2]}))      # as large as a bus, for its grid is the coarsest
    with contextlib.redirect_stdout(io.StringIO()):
        light_copy.main(folder, dict(mid=9000, far=2000))
    for level, most in (("mid", 9000), ("far", 2000)):
        left = {r[1]: r for r in light_copy.rows(Path(folder) / f"{level}.glb.bin")}
        assert set(left) == {"paint", "trim"} and {r[0] for r in left.values()} == {"far"}, f"what nobody sees is gone, and the clear cover: {set(left)}"
        t = left["paint"][2][left["paint"][4]]
        shown_ = t.mean(1)[:, 1] > 0.6      # nobody sees it from below
        off = np.abs(np.linalg.norm(t.mean(1) - (0, 1, 0), axis=1) - 0.8).max()
        # What is drawn in the middle of a triangle looks away from the ball's own middle, as the ball itself does there.
        turned_ = np.degrees(np.arccos(np.clip((shapes.nrm(left["paint"][3][left["paint"][4]].sum(1)) * shapes.nrm(t.mean(1) - (0, 1, 0))).sum(1), -1, 1)))[shown_]
        assert off < 0.02 and sum(len(r[4]) for r in left.values()) <= most and np.percentile(turned_, 90) < 2, f"{level}: {off:.3f} m off, turned by {np.percentile(turned_, [50, 90])}"

    # A box of two panels with a gap of 8 mm between them, dark in the gap and on its walls, a stripe laid on one, and a dark block that fills them. Afterwards it is one flat top in plain
    # light: no gap, no dark spread out from it, the stripe a finish of the skin, and nothing from below.
    def slab(x0, x1, finish="paint", top=1.0, z=1.0, foot=0.4):
        rim = 0.004
        x = np.r_[x0, x0, x0 + rim, np.linspace(x0 + 0.01, x1 - 0.01, 12), x1 - rim, x1, x1]
        y = np.r_[foot, top - rim, top, np.full(12, top), top, top - rim, foot]
        way = shapes.nrm(np.r_[[(-1, 0), (-1, 0.4), (-0.4, 1)], np.tile([(0, 1)], (12, 1)), [(0.4, 1), (1, 0.4), (1, 0)]].astype(float))
        dark = np.r_[0.05, 0.1, 0.3, np.ones(12), 0.3, 0.1, 0.05]
        zs = np.linspace(-z, z, 21)
        v = np.array([(a, b, c) for a, b in zip(x, y) for c in zs])
        n = np.repeat(np.c_[way, np.zeros(18)], 21, 0)
        f = np.array([q for i in range(17) for j in range(20) for a in [i * 21 + j] for q in ((a, a + 1, a + 22), (a, a + 22, a + 21))])
        return "body", finish, v, n, f, None, np.repeat(dark, 21).astype(np.float32), None

    looks = {"paint": {"kind": "paint"}, "stripe": {"kind": "trim"}, "within": {"kind": "trim", "pigment": "#000000"}}
    (Path(folder) / "sheet.json").write_text(json.dumps({"finishes": looks}))
    stripe_ = list(slab(0.2, 0.5, "stripe", 1.001, 0.6, 1.0005))
    stripe_[6] = np.ones(len(stripe_[2]), np.float32)
    ends_ = np.array([(x, y, z) for x in (-0.89, 0.89) for y in (0.4, 0.98) for z in (-0.99, 0.99)])
    sides_ = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ways_ = np.repeat([(-1.0, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1)], 4, 0)
    core_ = "body", "within", ends_[sides_.ravel()], ways_, np.array([(k, k + 1, k + 2, k, k + 2, k + 3) for k in range(0, 24, 4)]).reshape(-1, 3), None, np.ones(24, np.float32), None
    pack.glb([slab(-0.9, -0.004), ("door", *slab(0.004, 0.9)[1:]), tuple(stripe_), core_], str(Path(folder) / "body.glb.bin"))
    with contextlib.redirect_stdout(io.StringIO()): light_copy.main(folder, dict(mid=800, far=400))
    for level in ("mid", "far"):
        left = list(light_copy.rows(Path(folder) / f"{level}.glb.bin"))
        flat_, stripes, poor, all_ = [], [], 0.0, 0.0
        for _, finish, v, n, f, seen in left:
            t = v[f]
            g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            up = (g[:, 1] > 0.9 * np.linalg.norm(g, axis=1)) & (t[:, :, 1].min(1) > 0.96)
            polygons = [sg.Polygon(q[:, [0, 2]]).buffer(1e-4) for q in t[up]]
            flat_ += polygons
            if finish == "stripe": stripes += polygons
            inner = (np.abs(t[up].mean(1)[:, 0]) < 0.8) & (np.abs(t[up].mean(1)[:, 2]) < 0.9)
            size_ = np.linalg.norm(g[up][inner], axis=1)
            all_ += size_.sum()
            poor += size_[(shapes.nrm(n[f][up][inner].sum(1))[:, 1] < np.cos(np.radians(6))) | (seen[f][up][inner].mean(1) < 0.85)].sum()
        top_ = shapely.union_all(flat_)
        assert top_.area > 1.7 * 1.9 and top_.intersection(sg.box(-0.02, -0.9, 0.02, 0.9)).area > 0.98 * 0.04 * 1.8, f"{level}: the gap is closed: {top_.area:.2f}"
        assert not any((np.abs(r[2][r[4]].mean(1) / (0.9, 1, 1) - (0, 1, 0)) < (0.95, 0.1, 0.95)).all(1).any() for r in left if r[1] == "within") and abs(shapely.union_all(stripes).area / (0.3 * 1.2) - 1) < 0.12, f"{level}: a stripe in the skin of {shapely.union_all(stripes).area:.2f} m2, and nothing from below"
        assert poor < 0.02 * all_, f"{level}: flat and light beside the gap too, but for {poor / all_:.1%}"
print("PASS a light copy")

# A taxi made as a whole car, turned into a folder that brings its sign and its wheel covers and takes the rest from the plain one.
with tempfile.TemporaryDirectory() as shelf:
    shelf = Path(shelf)
    lay_ = lambda part, finish, radius, at: (part, finish, *ball(radius, at, 24), None, np.ones(1152, np.float32), None)
    body, rim, badge = lay_("body", "paint", 0.8, (0, 1, 0)), lay_("wheel-fl", "rim", 0.3, (-0.7, 0.3, -1.2)), lay_("body", "badge", 0.1, (0, 1, 0.8))
    sign, cover = lay_("body", "sign", 0.2, (0, 1.9, 0)), lay_("wheel-fl", "cover", 0.31, (-0.7, 0.3, -1.2))
    made = {"plain": [body, rim, badge], "full": [body, cover, sign]}
    looks = {"paint": {"kind": "paint"}, "rim": {"kind": "trim"}, "badge": {"kind": "trim"}}
    sheets = {"plain": dict(finishes=looks, share=1.0, size=[3, 2, 2], paints=["#ffffff"]), "full": dict(finishes={**looks, "sign": {"kind": "lamp"}, "cover": {"kind": "trim"}}, share=0.5, size=[3, 2, 2], paints=["#00b0b0"])}
    for name, parts in made.items():
        (shelf / name).mkdir()
        pack.glb(parts, str(shelf / name / "body.glb.bin"))
        (shelf / name / "sheet.json").write_text(json.dumps({"id": name, **sheets[name]}))

    def turned(*nodes, without=()):
        with contextlib.redirect_stdout(io.StringIO()):
            try: variant.main(shelf / "full", shelf / "plain", shelf / "taxi", nodes, without)
            except SystemExit as why: return str(why)

    assert "body_badge" in turned("body_sign", "wheel-*_cover", without=["wheel-*_rim"]), "a part that would come from the wrong car is told"
    assert "has no body_horn" in turned("body_horn")
    assert turned("body_sign", "wheel-*_cover", without=["wheel-*_rim", "body_badge"]) is None
    sheet = json.loads((shelf / "taxi/sheet.json").read_text())
    assert sheet == dict(version=1, id="taxi", base="plain", without=["wheel-*_rim", "body_badge"], finishes={"sign": {"kind": "lamp"}, "cover": {"kind": "trim"}}, share=0.5, paints=["#00b0b0"]), sheet
    assert {p.name for p in (shelf / "taxi").iterdir()} == {"sheet.json", "extra.glb.bin"}, "no body of its own"
    whole, together, own = light_copy.folder(shelf / "taxi")
    assert own == {"body_sign", "wheel-fl_cover"} and {r[0] + "_" + r[1] for r in whole} == own | {"body_paint"} and set(together["finishes"]) == {*looks, "sign", "cover"}
    sheet["size"] = [10, 2, 2]
    (shelf / "taxi/sheet.json").write_text(json.dumps(sheet))
    with contextlib.redirect_stdout(io.StringIO()): light_copy.main(shelf / "taxi", dict(mid=1500, far=600))
    for level, most in (("mid", 1500), ("far", 600)):
        left = {r[1]: len(r[4]) for r in light_copy.rows(shelf / f"taxi/{level}.glb.bin")}
        assert set(left) == {"paint", "sign", "cover"} and sum(left.values()) <= most and not (shelf / f"plain/{level}.glb.bin").exists(), f"a whole copy of its own: {left}"
print("PASS a car that builds on another")

# What a cabin is put together from.
from vehicles import cabin

for hand in (1, -1):
    v, n, f = cabin.plate(cabin.rounded(0.2, 0.1, 0.02), lambda p, h: np.c_[p[:, 0] * hand, p[:, 1], np.reshape(h, -1) * np.ones(len(p))], 0.02, 0.004)
    p = v - v.mean(0)
    assert wound(v, n, f) > 0.99 and np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) > 0, "a slab has its outside out on either side of the car"
place, along = cabin.cushion([(0, 0.5), (0.2, 0.52), (0.45, 0.55), (0.5, 0.45)], [(0, 0.25), (1, 0.25)], [(0, 0.15), (1, 0.15)], [(0, 0.04), (1, 0.04)], [(0, 0.03), (1, 0.03)], [(0, 0.01), (1, 0.01)], 1)
q = place(np.array([(0, 0.2), (0.2, 0.2), (-0.2, 0.2), (0.3, 0.2)]))
assert abs(q[0, 0]) < 1e-9 and q[1, 1] > q[0, 1] + 0.03 and np.allclose(q[1] * [-1, 1, 1], q[2]) and q[3, 1] < q[1, 1], f"a hollow middle, raised edges, the same on both sides, falling away outside: {q}"
line = cabin.across([(-0.6, 1.0, -0.4), (0, 1.1, -0.5), (0.6, 1.0, -0.4)], np.linspace(-0.9, 0.9, 19))
assert np.allclose(line[9], (0, 1.1, -0.5)) and np.allclose(line[0, 1:], (1.0, -0.4)) and line[:, 1].max() <= 1.1 + 1e-9, "a line across the car does not swing past its places"
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "cabin.glb"
    pack.glb([("seat", "cloth", *ball(0.2, (-0.3, 0.6, 0.3), 12), None, None, None), ("cabin", "dash", *ball(0.2, (0, 1, -0.5), 12), None, None, None)], str(file))
    file.write_bytes(cabin._to_origin(file.read_bytes(), "seat", (-0.3, 0, 0.3)))
    middles = {r[0]: (r[2].min(0) + r[2].max(0)) / 2 for r in light_copy.rows(file)}
assert np.allclose(middles["seat"], (0, 0.6, 0), atol=0.01) and np.allclose(middles["cabin"], (0, 1, -0.5), atol=0.01), f"only the seat is counted from its own place: {middles}"

class Heap_(dict):
    def put(self, part, finish, *meshes, mirror=True):
        for m in meshes:
            self.setdefault((part, finish), []).append(m)
            if mirror: self[part, finish].append((np.asarray(m[0]) * [-1, 1, 1], np.asarray(m[1]) * [-1, 1, 1], np.asarray(m[2])[:, ::-1]))


from vehicles import linings, seats

every = lambda heap: [m for ms in heap.values() for m in ms]
seat, bare_ = seats.front(), seats.front(dict(yoke="in-hide"), triangles=False)
v = np.vstack([m[0] for m in every(seat)])
assert np.isfinite(v).all() and np.allclose(v[:, 0].min(), -v[:, 0].max(), atol=0.01) and 0.25 < v[:, 1].min() < 0.40 and 1.35 < v[:, 1].max() < 1.45, "a seat is as wide to the left as to the right, stands on its rails and has a headrest"
assert "in-yoke" in seat and "in-yoke" not in bare_ and len(bare_["in-hide"]) < len(seat["in-hide"]) + len(seat["in-yoke"]), "colour and pattern are the recipe's choice"
assert all(len(m) == 4 for m in seat["in-perf"]) and np.ptp(seat["in-perf"][0][3], axis=0).min() > 0.05, "punched hide knows its places in the pattern"
# An invented glasshouse: twice as far forward and a little wider, the floor follows and the pillars stay with the glass.
z = np.linspace(-0.85, 1.4, 30)
glass_ = dict(ws_low=np.array([(0, 1.1, -1.2), (0.5, 1.09, -1.1), (0.78, 1.08, -0.98)]), ws_top=np.array([(0, 1.5, -0.42), (0.4, 1.49, -0.40), (0.62, 1.47, -0.34)]), belt=np.c_[np.full(30, 0.83), 1.10 + 0.03 * z, z], rail=np.c_[np.full(30, 0.65), np.interp(z, [-0.85, -0.3, 0.6, 1.4], [1.13, 1.46, 1.54, 1.42]), z],
    roof=np.c_[np.zeros(30), np.full(30, 1.58), np.linspace(-0.4, 1.8, 30)], rg_low=np.array([(0, 1.15, 2.1), (0.3, 1.15, 2.08), (0.55, 1.16, 2.0)]), rg_top=np.array([(0, 1.48, 1.75), (0.3, 1.48, 1.73), (0.5, 1.46, 1.68)]))
rooms = []
for k in (dict(), dict(wide=1.05, ahead=-0.05)):
    heap = Heap_(); N_ = linings.Linings(heap, glass_, **k); N_.ground(), N_.pedals(); low_ = np.vstack([m[0] for m in every(heap)])
    heap = Heap_(); N_.H = N_.M = heap; N_.pillars(), N_.headliner(), N_.back(); seen_ = N_.mirror(); rooms.append((low_, np.vstack([m[0] for m in every(heap)])))
assert np.allclose(rooms[1][0][:, 0].max(), 1.05 * rooms[0][0][:, 0].max()) and np.allclose(rooms[1][0][:, 2].min(), rooms[0][0][:, 2].min() - 0.05), "the floor fits a wider car whose pedals are further ahead"
assert np.allclose(rooms[0][1], rooms[1][1]) and np.abs(rooms[0][1][:, 0]).max() < 0.86 and rooms[0][1][:, 1].max() < 1.62 and seen_["part"] == "lens-c", "what hangs on the glass does not move with the floor, and stays within a thumb of the roof, under which `write` holds it"
heap = Heap_(); card_ = linings.Card(heap, "door-fr", glass_["belt"], -0.84, 0.2); card_.panel("in-low", cabin.rounded(0.4, 0.3, 0.02).buffer(0)); card_.panel("in-hide", linings.affinity.translate(cabin.rounded(0.5, 0.2, 0.02), -0.3, 0.8))
assert set(heap) == {("door-fr", "in-low"), ("door-fr", "in-hide")} and all(0.6 < np.abs(m[0][:, 0]).max() < 0.83 for m in heap["door-fr", "in-hide"]), "a door card lies a little inside its door"
print("PASS a cabin's parts, seats and linings")

import shapely.geometry as sg

from vehicles import glance, outside, panels, survey
from vehicles.crease import Creased
from vehicles.relief import Relief

# A side of a car in one piece: a level fold in an otherwise quiet bow, found again from points on it. Then the same method on a surface that lies flat and ends on the car's middle.
side_ = Relief(lambda u, v: (np.c_[np.full(len(u), 0.8), v, u], np.tile([1.0, 0, 0], (len(u), 1))), np.linspace(-1, 1, 60), np.linspace(0.3, 1.0, 50), (0, 0.6, 0))
bow_ = lambda z, y: 0.05 * (1 - z**2) - 0.10 * np.abs(y - 0.7)
g_ = np.stack(np.meshgrid(np.linspace(-0.95, 0.95, 20), np.linspace(0.32, 0.98, 15)), -1).reshape(-1, 2)
away_ = side_.fit(np.c_[0.8 + bow_(*g_.T), g_[:, 1], g_[:, 0]], 40.0, folds=[(np.c_[np.linspace(-1, 1, 30), np.full(30, 0.7)], 0.01, 0.02)])
assert away_.max() < 0.004, f"a relief goes through its points: {away_.max()}"
n_ = side_.frame(np.zeros(2), np.array([0.64, 0.76]))[2]
assert (n_[:, 0] > 0.9).all() and n_[1, 1] - n_[0, 1] > 0.12, f"faces out, and bends at its fold: {n_}"
lid_ = Relief(lambda u, v: (np.c_[v, np.full(len(u), 1.4), u], np.tile([0.0, 1, 0], (len(u), 1))), np.linspace(-0.5, 1.5, 40), np.linspace(0, 0.6, 30), (0, 0, 0))
lid_.square = 2e3
lid_.fit(np.array([(0.5, 1.45, z) for z in np.linspace(-0.4, 1.4, 9)] + [(0.2, 1.5, z) for z in np.linspace(-0.4, 1.4, 9)]), 4.0, centre=("v0",))
assert np.abs(lid_.frame(np.linspace(-0.3, 1.2, 9), np.zeros(9))[2][:, 0]).max() < 0.02, "level across the car's middle"

# One line through two photographs of either side, clicked a pixel or two off, with a lens axis off the middle.
cams_ = {}
for name_, at_ in (("left", (-4, 1.0, -4)), ("right", (4.5, 1.8, -1))):
    c_ = photos.Camera.rough(at_, (0, 0.7, 0), 1500, (1600, 1000)); cams_[name_] = survey.Cam(c_.c, (1600, 1000), (12, -7))
a_ = np.linspace(0.1, np.pi - 0.1, 200)      # an arch: a level line seen from two cameras of one height would leave its depth open
true_ = np.c_[0.8 - 0.1 * np.cos(a_) ** 2, 0.35 + 0.4 * np.sin(a_), -0.4 * np.cos(a_)]
rng_ = np.random.default_rng(3)
clicks_ = {k: c.project(true_ * [np.sign(c.place[0]), 1, 1])[0][::5] + rng_.normal(0, 0.6, (40, 2)) for k, c in cams_.items()}
found_, miss_ = survey.fit(cams_, clicks_, true_[::40] + [0.05, 0.05, 0], knots=9, n=100)
off_ = np.linalg.norm(found_[:, None] - true_[None], axis=2).min(1)
assert np.median(off_) < 0.004 and max(miss_.values()) < 0.005, f"a line in space from two sides: {np.median(off_)}, {miss_}"
assert np.allclose(cams_["left"].sight(cams_["left"].project(true_[:3])[0]), (true_[:3] - cams_["left"].place) / np.linalg.norm(true_[:3] - cams_["left"].place, axis=1)[:, None], atol=1e-6), "sight undoes project"

# The outside made on those two unlike surfaces: both sides, wound outwards, with a fold whose triangles follow it.
for surface_, box_, up_ in ((Creased(side_, [dict(line=[(0.4, 0.5), (1.6, 0.5)], high=0.01, wide=(0.08, 0.08))]), sg.box(0.3, 0.1, 1.7, 0.6), (1, 0, 0)), (lid_, sg.box(0.3, 0.05, 1.7, 0.5), (0, 1, 0))):
    sk_, H_ = outside.Skin(surface_), outside.Heap()
    outside.panel(H_, sk_, "door-fr", "paint", box_, gap=0.004, cell=0.03, step=0.015)
    outside.raised(H_, sk_, "door-fr", "chrome", sg.Point(1, 0.3).buffer(0.05), 0.006)
    outside.lamp(H_, sk_, "body", "turn-fr", sg.Point(0.6, 0.3).buffer(0.05), outside.bowl(sg.Point(0.6, 0.3).buffer(0.05), 0.02))
    outside.word(H_, sk_, "name", "chrome", "MINIO GREEN", (0.5, 0.2), (1.0, 0.2), 0.03)
    assert {("door-fl", "paint"), ("door-fr", "paint"), ("body", "turn-fl"), ("body", "turn-fr"), ("door-fl", "black")} <= set(H_) and len(H_["name", "chrome"]) == 10, "left and right by name, a word only once"
    v, n, f = H_["door-fr", "paint"][0]
    assert wound(v, n, f) > 0.99 and np.median(n @ up_) > 0.8 and np.allclose(H_["door-fl", "paint"][0][0], v * [-1, 1, 1]), "outwards on either side"
    up_by = lambda m: ((m[0] - surface_.eval(*surface_.foot(m[0])[:2])) * surface_.frame(*surface_.foot(m[0])[:2])[2]).sum(1)
    assert 0.0055 < up_by(H_["door-fr", "chrome"][0]).max() < 0.0065 and up_by(H_["body", "turn-fr"][0]).min() < -0.018, "trim stands out, a lamp has a depth"
    cam_ = photos.Camera.rough(np.multiply(up_, 6) + [0.01, 0.7, 0.2], (0, 0.7, 0.2) if up_[0] else (0, 0, 0.21), 700, (300, 300)); im_ = glance.paint(H_, cam_, (300, 300), dict(paint=(10, 10, 200)))
    assert (im_[..., 2] > im_[..., 0] + 20).sum() > 500, "seen in the quick picture"
    p_ = cam_.project(H_["door-fr", "chrome"][0][0].mean(0, keepdims=True))[0]
    assert np.linalg.norm(sk_.lay(cam_, p_)[0] - [1, 0.3]) < 0.01, "a place in a photograph is laid back where it came from"
# Parts that every car needs, at two sizes.
for size_, steel_ in ((0.62, 0.165), (0.72, 0.2286)):
    H_ = outside.Heap(); z_ = np.linspace(-0.5, 0.5, 40) * size_; arch_ = np.c_[np.full(40, 0.8), 0.3 + np.sqrt((0.55 * size_) ** 2 - z_**2), z_]
    outside.arch(H_, np.vstack([[(0.8, 0.2, z_[0])], arch_, [(0.8, 0.2, z_[-1])]]), arch_, 0.0, 0.3)
    v, n, f = H_["body", "within"][0]
    assert wound(v, n, f) > 0.99 and ((np.array([0.6, 0.3, 0]) - v)[:, 1:] * n[:, 1:]).sum(1).mean() > 0 and v[:, 0].min() < 0.41, "a wheel's tunnel faces the wheel and goes in"
    told_ = outside.mirror(H_, "door-fr", (0.95, 1.2, -0.6), 0.25 * size_, 0.17 * size_, 0.1 * size_, foot=(0.8, 1.1, -0.6), square=2.5 + 5 * (size_ > 0.7))
    shell_ = np.vstack([m[0] for m in H_["door-fr", "gloss"]])
    assert np.isclose(np.ptp(shell_[:, 1]) + 0.02, 0.17 * size_, atol=0.04) and told_["part"] == "door-fr" and told_["center"][2] > -0.6 and H_["door-fr", "mirror"][0][1][:, 2].mean() > 0 and ("door-fl", "mirror") in H_, "a mirror has its size, and its glass looks back"
    for name, m in [*wheels.pressed(steel_), ("rubber", wheels.tread(0.18, size_ / 2, steel_, 0.13))]:
        assert wound(*(np.asarray(q) for q in m[:3])) > 0.98 and np.hypot(*np.asarray(m[0])[:, 1:].T).max() <= size_ / 2 + 1e-6, f"{name} within the tyre's radius"
    assert np.asarray(wheels.pressed(steel_)[0][1][1])[:, 0].mean() > 0, "a wheel shows its face"
ridge_ = outside.Heap(); outside.ridged(ridge_, outside.Skin(lid_), "body", "chrome", sg.box(0.5, 0.2, 0.9, 0.24), [(0.5, 0.22), (0.9, 0.22)], 0.004, 0.012)
v = ridge_["body", "chrome"][0][0]; up_ = v[:, 1] - lid_.eval(*lid_.foot(v)[:2])[:, 1]
assert 0.0105 < up_.max() < 0.0125 and np.ptp(v[up_ > 0.0115][:, 0]) < 0.012, f"highest along its spine: {up_.max()}"
assert len(outside.each(sg.MultiPolygon([sg.box(0, 0, 1, 1), sg.box(2, 0, 2.001, 1), sg.box(3, 0, 3.001, 0.001)]))) == 1, "no slivers and crumbs"
plain_, along_ = (panels.mesh2d(np.array([(0, 0), (1, 0), (1, 1), (0, 1.0)]), [], 0.1, k)[0] for k in ((), ([(0.1, 0.53), (0.9, 0.53)],)))
assert np.abs(plain_[4:, 1] - 0.53).min() > 0.01 and (np.abs(along_[:, 1] - 0.53) < 1e-9).sum() > 50, "triangles follow a line that is named"
print("PASS a survey, a relief, and an outside on it")

from vehicles import shows

for size in ((1.45, 0.271), (0.97, 0.175)):
    lit = shows.dots("*OCP1* OCEAN PARK *01*", size)
    assert lit.shape == (32, round(32 * size[0] / size[1])) and lit.any(1).sum() < 24, "a sign fills its display and leaves air above and below"
    assert abs(np.flatnonzero(lit.any(0))[0] - (lit.shape[1] - 1 - np.flatnonzero(lit.any(0))[-1])) <= 1, "in its middle"
assert shows.dots("*A*", (1, 1)).sum() > 2 * shows.dots("A", (1, 1)).sum(), "words between stars are taller and thicker"
assert not (shows.dots("Ổ", (1, 1)) == shows.dots("O", (1, 1))).all() and shows.dots("đ", (1, 1)).sum() > shows.dots("d", (1, 1)).sum(), "marks of Vietnamese"
try:
    shows.dots("FAR TOO LONG A NAME FOR SO SMALL A SIGN", (0.3, 0.2))
    raise AssertionError("a sign that does not fit is refused")
except SystemExit:
    pass
seen = np.asarray(shows.picture("1", (0.4, 0.2)))
assert seen.shape[2] == 4 and seen[..., 3].min() == 0 and seen[..., 3].max() == 255, "clear between its dots"
print("PASS the sign of a bus")

print("VEHICLE TOOLS OK")
