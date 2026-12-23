"""tools/solids: bodies from rules, measures from photographs, and shading that stays at its seam."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Solids from rules: closed, facing out, and of the right size, also where the steps along one side are finer.
from tools.solids.field import bar, bare, cut, join, mesh, slab, steps  # noqa: E402
from tools.solids.tube import cable  # noqa: E402


def volume(v, f):
    return np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6


def outward(v, n, f):
    return (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * n[f].sum(1)).sum(1)


def closed(f):
    edges = np.sort(f[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    return (np.unique(edges, axis=0, return_counts=True)[1] == 2).all()


# No stretch of fine steps is stepped over, also where a step ends right at its start.
for at in (0.5, 0.45, 0.61):
    s = steps(0, 1, 0.25, [(at, 0.125, 0.025)])
    assert np.diff(s[(s > at - 0.126) & (s < at + 0.126)]).max() < 0.026 and np.diff(s).max() < 0.2501, s
ball_rule = lambda x, y, z: np.sqrt(x * x + y * y + z * z) - 0.1  # noqa: E731
for fine in ((), [(1, 0.05, 0.02, 0.001)]):
    v, n, f = mesh(ball_rule, (-0.12,) * 3, (0.12,) * 3, 0.006, fine=fine)
    assert closed(f) and (outward(v, n, f) >= -1e-12).all()
    assert abs(volume(v, f) / (4 / 3 * np.pi * 0.1**3) - 1) < 0.005, volume(v, f)
high = v[:, 1]
assert ((high > 0.03) & (high < 0.07)).sum() > 2.5 * ((high < -0.03) & (high > -0.07)).sum(), "fine steps where they were asked for"
box = lambda x, y, z: cut(cut(abs(x) - 0.1, abs(y) - 0.2, 0.02), abs(z) - 0.05, 0.02)  # noqa: E731
v, n, f = mesh(box, (-0.11, -0.21, -0.06), (0.11, 0.21, 0.06), (0.005, 0.02, 0.005))
assert closed(f) and np.allclose(np.abs(v).max(0), (0.1, 0.2, 0.05), atol=5e-4)
two = mesh(lambda x, y, z: join(box(x, y, z), box(x - 0.15, y, z), 0.03), (-0.11, -0.21, -0.06), (0.26, 0.21, 0.06), 0.006)
assert closed(two[2]) and np.isclose(two[0][:, 0].max(), 0.25, atol=1e-3)
half = bare((v, n, f), lambda x, y, z: x < 0)
assert 0.4 < len(half[2]) / len(f) < 0.6
try:
    mesh(ball_rule, (-0.05,) * 3, (0.12,) * 3, 0.006)
    raise SystemExit("a body that reaches out of its box went unnoticed")
except ValueError:
    pass
square = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
assert np.isclose(slab(square, 0.0, 0.0), -1) and np.isclose(slab(square, 1.5, 0.0), 0.5)
v, n, f = bar(square, 0.1, [0, 0.5, 2])
assert (outward(v, n, f) > 0).all() and np.allclose([v[:, 0].max(), v[:, 1].max(), v[:, 2].min()], [1, 2, -1])
for v, n, f in cable([(0, 0, 0), (0, 1, 0), (0.4, 1.4, 0)], [0.02, 0.03, 0.02]):
    assert (outward(v, n, f) > 0).all()

# Measures from pictures: two made-up photographs of a box of known height give back the rest of it and where they were taken.
from tools.solids.measured import flat, solve  # noqa: E402
from tools.vehicles.photos import Camera  # noqa: E402


def corners(m):
    return {f"{'ab'[i]}{'cd'[j]}{'ef'[k]}": ((2 * i - 1) * m["half"], j * m["high"], (2 * k - 1) * m["deep"]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}


truth, rng = dict(half=0.4, high=1.7, deep=0.12), np.random.default_rng(4)
eyes = dict(left=Camera.rough((-1.2, 1.5, -2.4), (0, 0.9, 0), 1500, (1500, 2000)), right=Camera.rough((1.6, 1.4, -2.2), (0, 0.8, 0), 1480, (1500, 2000)))
shots = {}
for k, eye in eyes.items():
    spots = eye.project(list(corners(truth).values()))[0] + rng.normal(0, 1, (8, 2))
    shots[k] = {"size": [1500, 2000], "focal": 1490, "from": [eye.place[0] * 1.3, 1.6, eye.place[2] * 1.3], "at": [0, 1, 0], "marks": dict(zip(corners(truth), spots.tolist()))}
got = solve(shots, corners, dict(half=0.5, high=1.5, deep=0.2), held=dict(high=(1.7, 0.001)))
assert all(abs(got.measures[k] - truth[k]) < 0.01 for k in truth), got.report()
assert all(np.linalg.norm(got.cameras[k].place - eyes[k].place) < 0.1 for k in eyes), got.report()
picture = np.zeros((2000, 1500, 3), np.uint8)
x, y = np.round(eyes["left"].project([(0.2, 1.2, -0.12)])[0][0]).astype(int)
picture[y - 3 : y + 4, x - 3 : x + 4] = 255
drawing = flat(picture, eyes["left"], [-1, 0, 0], [0, 1, 0], [0, 0, -0.12], [-0.4, 0, 0.4, 1.7], 500)
found = np.argwhere(drawing[..., 0] > 128).mean(0)
assert np.allclose(found, [(1.7 - 1.2) * 500, (0.4 - 0.2) * 500], atol=1.5), found
# The same from the original of twice the size, and not from another crop.
larger = flat(picture.repeat(2, 0).repeat(2, 1), eyes["left"], [-1, 0, 0], [0, 1, 0], [0, 0, -0.12], [-0.4, 0, 0.4, 1.7], 500)
assert np.allclose(np.argwhere(larger[..., 0] > 128).mean(0), found, atol=0.5)
try:
    flat(picture[:1500], eyes["left"], [-1, 0, 0], [0, 1, 0], [0, 0, -0.12], [-0.4, 0, 0.4, 1.7], 500)
    raise SystemExit("another crop of the photograph went unnoticed")
except ValueError:
    pass

# Shading: a plate whose rim is dark and which is thinned to two triangles stays light up to its rim, and a wide dark place stays dark.
from tools.vehicles import pack  # noqa: E402

g = np.linspace(0, 1, 51)
v = np.array([(x, 0, z) for x in g for z in g])
n = np.tile([0.0, 1, 0], (len(v), 1))
rim = np.minimum(v[:, [0, 2]], 1 - v[:, [0, 2]]).min(1)
two = np.array([[0, 50, 2550], [50, 2600, 2550]])
near = n[two]
assert pack.inside(v, n, np.where(rim < 0.01, 0.1, 0.9), two, near, 0.05).min() > 0.75
assert pack.inside(v, n, np.where(rim < 0.2, 0.1, 0.9), two, near, 0.05).max() < 0.15
# A finish of a single triangle has fewer neighbours than are asked for.
assert np.allclose(pack.inside(v[:3], n[:3], np.full(3, 0.7), np.array([[0, 1, 2]]), n[:3][None], 0.05), 0.7)
print("PASS measured solids: rules, bars, cables, cameras and seams")
