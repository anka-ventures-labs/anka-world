"""tools/solids: every builder makes a closed body, and the check notices each way to break one.
Leaves mug.glb in the work folder for tests/solids.gd."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.solids import (Piece, ball, check, describe, disc, fan_faces, hollow_lathe, prism, save, tube)  # noqa: E402

VASE = [(0.034, 0), (0.05, 0.05), (0.071, 0.13), (0.066, 0.2), (0.069, 0.27)]
MUG = [(0.036, 0), (0.04, 0.01), (0.041, 0.095)]


def codes(body, pieces, others=None):
    return {code for code, _ in check(body, pieces, others)[0]}


def flipped(piece):
    return Piece(piece[0], -piece[1], piece[2], piece[3].reshape(-1, 3)[:, ::-1].ravel(), role=piece.role)


# Solids and hollow bodies pass.
turn = np.linspace(0, 2 * np.pi, 37)
ring = np.c_[0.04 * np.cos(turn), 0.04 * np.sin(turn), 0.006 * np.sin(2 * turn)]
for name, pieces in dict(
    ball=ball(0.02, 0.05, 0.02), disc=disc(0.042, 0.008), spout=tube([[0, 0, 0], [0.06, 0.06, 0]], [0.023, 0.011], 12),
    loop=tube(ring, 0.009, 8), board=prism(0.4, 0.03, 0.6, (0, 0.07, 0, 0)),
    pillar=prism(0.4, 0.8, 0.6, (0.05, 0.07, 0.05, 0.05), upright=True),
).items():
    found = check(dict(label=name, kind="solid"), pieces)[0]
    assert not found, found
for name, shape in dict(
    vase=dict(m="glaze", outer=VASE, detail=4), foot=dict(m="glaze", outer=VASE, foot=0.003),
    lined=dict(m="glaze", outer=VASE, liner="white"), oval=dict(m="glaze", outer=VASE, ratio=0.7),
    cup=dict(m="glaze", outer=[(0.022, 0), (0.035, 0.042)], wall=0.0035), mug=dict(m="glaze", outer=MUG, wall=0.0035),
).items():
    pieces, vessel = hollow_lathe(**shape)
    found = check(describe(name, vessel), pieces)[0]
    assert not found, found

# Each way to break a vase is noticed, and for the right reason.
whole, vessel = hollow_lathe("glaze", VASE, detail=4)
body = describe("vase", vessel)
hole = [Piece(p[0], p[1], p[2], np.delete(p[3].reshape(-1, 3), 70, 0).ravel(), role=p.role)
        if p.role == "liner" else p for p in whole]
rim = np.c_[0.0655 * np.cos(-turn), turn * 0 + 0.262, 0.0655 * np.sin(-turn)]
lid = Piece(np.r_[[[0, 0.262, 0]], rim], np.tile([0.0, 1, 0], (38, 1)), np.zeros((38, 2)), fan_faces(37, True), role="liner")
for name, pieces, want in (
    ("no floor", [p for p in whole if p.role != "floor"], {"S1", "S2"}),
    ("no liner", [p for p in whole if p.role != "liner"], {"S1", "S2"}),
    ("liner inside out", [flipped(p) if p.role == "liner" else p for p in whole], {"S1", "S2"}),
    ("all inside out", [flipped(p) for p in whole], {"S1", "S2"}),
    ("one triangle missing", hole, {"S2"}),
    ("closed mouth", whole + [lid], {"S3"}),
):
    assert want <= codes(body, pieces), (name, codes(body, pieces))
# A ball that fills it looks fine from outside.
stone = np.concatenate([p[0][p[3].reshape(-1, 3)] for p in ball(0.05, 0.1, 0.05)]) + [0, 0.12, 0]
assert codes(body, whole, stone) == {"S1"}
assert codes(body, whole, stone + [1, 0, 0]) == set()


def triangles(pieces):
    return np.concatenate([p[0][p[3].reshape(-1, 3)] for p in pieces])


def moved(pieces, *offset, T=np.eye(3)):
    return [p.placed(T, np.array(offset, float), 1, None) for p in pieces]


# Neither a rod that crosses the cavity with both ends outside nor a lid of another body goes unseen.
cup, vessel = hollow_lathe("glaze", [(0.04, 0), (0.04, 0.1)])
body = describe("cup", vessel)
table = triangles(prism(1, 0.02, 1, [0] * 4)) - [0, 0.02, 0]
assert codes(body, cup, table) == set()
for name, other in (("rod", tube([[-0.1, 0.05, 0], [0.1, 0.05, 0]], 0.009)), ("thread", tube([[-0.1, 0.05, 0.011], [0.1, 0.05, 0.011]], 0.0004)),
                    ("lid", moved(disc(0.045, 0.004), 0, 0.1, 0)), ("thick lid", moved(disc(0.045, 0.03), 0, 0.1, 0))):
    assert codes(body, cup, triangles(other)) == {"S1"}, name
# A wall that thins toward the floor is measured where it is thinnest.
thin, vessel = hollow_lathe("glaze", [(0.04, 0), (0.04, 0.1)], inner=[(0.036, 0.1), (0.0395, 0.006)])
problems, measured = check(describe("thin", vessel), thin)
assert {c for c, _ in problems} == {"S3"} and abs(measured["min_wall_mm"] - 0.5) < 0.05, (problems, measured)
# So is one that thins at a ridge, and a sharp lip on parallel walls is no fault.
ridge, vessel = hollow_lathe("glaze", [(0.04, 0), (0.04, 0.1)], inner=[(0.02, 0.1), (0.02, 0.055), (0.0395, 0.05), (0.02, 0.045), (0.02, 0.006)])
problems, measured = check(describe("ridge", vessel), ridge)
assert {c for c, _ in problems} == {"S3"} and abs(measured["min_wall_mm"] - 0.5) < 0.05, (problems, measured)
cone, vessel = hollow_lathe("glaze", [(0.04, 0), (0.02, 0.1)], inner=[(0.016, 0.1), (0.0348, 0.006)])
problems, measured = check(describe("cone", vessel), cone)
assert not problems and 3.6 < measured["min_wall_mm"] < 4, (problems, measured)
# Two bodies in one, the second inside out.
pair = disc(0.04, 0.1) + [flipped(p) for p in moved(ball(0.002, 0.002, 0.002), 0.1, 0, 0)]
assert codes(dict(label="pair", kind="solid"), pair) == {"S2"}
# A basin of five boards holds. Without its walls or with a gap it does not, whatever lies below.
size = dict(mouth=[0, 0.2, 0], floor=[0, 0.02, 0], along=[0.25, 0, 0], across=[0, 0, 0.15])
floor = moved(prism(0.6, 0.02, 0.4, [0] * 4), 0, 0.01, 0)
walls = [moved(prism(w, 0.2, d, [0] * 4), x, 0.1, z) for w, d, x, z in
         ((0.05, 0.4, 0.275, 0), (0.05, 0.4, -0.275, 0), (0.6, 0.05, 0, 0.175), (0.6, 0.05, 0, -0.175))]
basin = dict(label="basin", kind="receptacle", **size)
assert codes(basin, sum(walls, floor)) == set(), check(basin, sum(walls, floor))
assert codes(basin, floor) == {"S1"}
assert codes(basin, sum(walls[1:], floor)) == {"S1"}
assert codes(basin, floor + [flipped(p) for p in walls[0]] + sum(walls[1:], [])) == {"S1"}
assert codes(basin, sum(walls, floor) + [flipped(p) for p in moved(ball(0.01, 0.01, 0.01), 1, 0, 0)]) == {"S2"}

# Placing keeps the outside outside, however often, mirrored or squeezed, and whatever faces a piece has.
mirror, squeeze = np.diag([-1.0, 1, 1]), np.diag([1.2, 1, 0.8])
for T in ((mirror,), (mirror, np.eye(3)), (mirror, mirror), (squeeze, mirror, squeeze)):
    for pieces in (disc(0.04, 0.02), whole, tube([[0, 0, 0], [0.06, 0.06, 0]], 0.01)):
        for step in T:
            pieces = moved(pieces, 0.1, 0, 0, T=step)
        found = check(dict(label=str(T), kind="solid"), pieces)[0]
        assert not found, found
assert "S2" in codes(dict(label="hole", kind="solid"), moved(hole, 0, 0, 0, T=mirror))
# A bar that turns into its own side keeps whole normals.
for p in tube([[0, 0, 0], [0.04, 0, 0], [0, 0.04, 0]], 0.005):
    assert np.allclose(np.linalg.norm(p[1], axis=1), 1, atol=1e-5)

# A builder refuses what cannot be made.
for shape in (dict(outer=VASE, wall=0.001), dict(outer=[(0.03, 0), (0.03, 0.005)]),
              dict(outer=VASE, inner=[(0.05, 0.27), (0, 0.001)]), dict(outer=VASE, inner=[(0.06, 0.27), (0, 0.01)])):
    try:
        hollow_lathe("glaze", **shape)
    except ValueError:
        continue
    raise AssertionError(f"accepted {shape}")
try:
    tube([[0, 0, 0], [0.04, 0, 0], [0, 0, 0], [0.04, 0, 0]], 0.005)
    raise AssertionError("accepted a path that turns straight back")
except ValueError:
    pass

mug, vessel = hollow_lathe("glaze", MUG, wall=0.0035, liner="white")
save(Path(sys.argv[1]) / "mug.glb", "Mug", mug, dict(glaze=(0.1, 0.2, 0.4, 0.3, 0), white=(0.8, 0.8, 0.78, 0.3, 0)))
print("PASS solids: 6 solid and 6 hollow bodies, 19 broken ones noticed, 5 refused")
