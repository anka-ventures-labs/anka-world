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
    body = describe(name, vessel)
    body["across"] = [0, 0, vessel.bore * shape.get("ratio", 1)]
    found = check(body, pieces)[0]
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

# A builder refuses what cannot be made.
for shape in (dict(outer=VASE, wall=0.001), dict(outer=[(0.03, 0), (0.03, 0.005)]),
              dict(outer=VASE, inner=[(0.05, 0.27), (0, 0.001)])):
    try:
        hollow_lathe("glaze", **shape)
    except ValueError:
        continue
    raise AssertionError(f"accepted {shape}")

mug, vessel = hollow_lathe("glaze", MUG, wall=0.0035, liner="white")
save(Path(sys.argv[1]) / "mug.glb", "Mug", mug, dict(glaze=(0.1, 0.2, 0.4, 0.3, 0), white=(0.8, 0.8, 0.78, 0.3, 0)))
print("PASS solids: 6 solid and 6 hollow bodies, 7 broken ones noticed, 3 refused")
