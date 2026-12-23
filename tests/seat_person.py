"""Checks tools/people/seat.py on two invented people, a short and a tall one, made of blocks on a skeleton."""

import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from people import seat

BOX = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
SIDES = np.array([[0, 1, 3], [0, 3, 2], [4, 7, 5], [4, 6, 7], [0, 5, 1], [0, 4, 5], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def person(tall, bent=0.01):
    """Stands with the arms out, faces +Z, left is +X. Each bone carries one block, at its middle. Elbows and knees are off a straight line by `bent`."""
    bones = {"Pelvis": (None, [0, 1.0, 0]), "Spine": ("Pelvis", [0, 1.1, 0]), "Spine1": ("Spine", [0, 1.2, 0]), "Spine2": ("Spine1", [0, 1.33, 0]),
        "Neck": ("Spine2", [0, 1.5, 0]), "Head": ("Neck", [0, 1.58, 0.01]), "LEye": ("Head", [0.03, 1.66, 0.09]), "REye": ("Head", [-0.03, 1.66, 0.09])}  # fmt: skip
    for s, x in (("L", 1), ("R", -1)):
        bones |= {f"{s} UpperArm": ("Neck", [x * 0.18, 1.45, 0]), f"{s} Forearm": (f"{s} UpperArm", [x * 0.46, 1.45, -bent]), f"{s} Hand": (f"{s} Forearm", [x * 0.72, 1.45, 0]),
            f"{s} Thigh": ("Pelvis", [x * 0.1, 0.95, 0]), f"{s} Calf": (f"{s} Thigh", [x * 0.1, 0.52, bent]), f"{s} Foot": (f"{s} Calf", [x * 0.1, 0.09, 0])}  # fmt: skip
        for k in range(5):
            # The palms look down, the thumb is in front.
            for j, joint in enumerate(("", "1", "2")):
                at = [x * (0.74 + 0.025 * j), 1.44, 0.03 + 0.02 * j] if k == 0 else [x * (0.81 + 0.03 * j), 1.45, 0.03 - 0.02 * (k - 1)]
                bones[f"{s} Finger{k}{joint}"] = (f"{s} Finger{k}{('', '', '1')[j]}" if j else f"{s} Hand", at)
    names = list(bones)
    at = np.tile(np.eye(4), (len(names), 1, 1))
    at[:, :3, 3] = np.array([bones[n][1] for n in names]) * tall
    v = np.vstack([p + BOX * 0.01 for p in at[:, :3, 3]])
    return dict(names=np.array(["Bip01 " + n for n in names]), parent=np.array([names.index(bones[n][0]) if bones[n][0] else -1 for n in names]), at=at,
        v=v, n=np.tile(BOX / 3**0.5, (len(names), 1)), weight=np.repeat(np.eye(len(names)), 8, 0))  # fmt: skip


def where(z, v, name):
    i = list(z["names"]).index("Bip01 " + name)
    return v[i * 8 : i * 8 + 8].mean(0)


wheel = dict(at=[0, -0.31, -0.46], tilt=24, radius=0.175, tube=0.0155, hands=[-58, 58])
for tall, bent in ((0.95, 0.01), (1.08, 0.01), (1.0, 0.0), (1.0, 1e-9)):
    z = person(tall, bent)
    v, n, goes, spots, short = seat.seat(z, dict(lean=24, head=2, feet=[[-0.17, -0.86, -0.86], [0.17, -0.86, -0.86]], wheel=wheel))
    at = lambda name: where(z, v, name)
    assert np.isfinite(v).all() and np.isfinite(n).all(), "stretched limbs bend as well"
    assert np.allclose((at("LEye") + at("REye")) / 2, 0, atol=1e-6), "the origin is between the eyes"
    assert at("LEye")[0] < 0 < at("REye")[0] and at("Head")[2] > 0, "they look ahead, with the left on the left"
    assert max(short.values()) < 0.01, short
    assert at("Pelvis")[2] < at("Neck")[2] and at("Pelvis")[1] < -0.5, "the back leans back"
    # Both hands on the rim: its centre line runs through between the palm and the curled fingers.
    t = np.radians(24)
    out = np.array([0, np.sin(t), np.cos(t)])
    for s, x in (("L", -1), ("R", 1)):
        palm, tip = (at(f"{s} Finger1") + at(f"{s} Finger4")) / 2, (at(f"{s} Finger12") + at(f"{s} Finger42")) / 2
        way = (palm + tip) / 2 - wheel["at"]
        assert abs(np.dot(way, out)) < 0.04 and abs(np.linalg.norm(way) - 0.175) < 0.04, (s, way @ out, np.linalg.norm(way))
        assert way[0] * x > 0.1 and way[1] > 0.05, "each on its own side, above the middle"
        assert at(f"{s} Finger1")[1] > at(f"{s} Finger4")[1], "thumbs up"
        elbow, straight = at(f"{s} Forearm"), (at(f"{s} UpperArm") + at(f"{s} Hand")) / 2
        assert elbow[1] < straight[1], "elbows hang"
        knee, straight = at(f"{s} Calf"), (at(f"{s} Thigh") + at(f"{s} Foot")) / 2
        assert knee[1] > straight[1] and np.allclose(at(f"{s} Foot"), [x * 0.17, -0.86, -0.86], atol=0.01), "knees are up, feet at the pedals"
    # Nothing is stretched, and what faced out still does.
    for a, b in (("L UpperArm", "L Forearm"), ("R Forearm", "R Hand"), ("L Thigh", "L Calf"), ("Neck", "Head")):
        rest = np.linalg.norm(where(z, z["v"], a) - where(z, z["v"], b))
        assert abs(np.linalg.norm(at(a) - at(b)) - rest) < 1e-6, (a, b)
    block = v.reshape(-1, 8, 3)
    assert np.allclose(np.einsum("ijk,ijk->ij", block - block.mean(1, keepdims=True), n.reshape(-1, 8, 3)), 0.01 * 3**0.5), "normals turn along"
    row = lambda name: goes[list(z["names"]).index("Bip01 " + name) * 8]
    assert row("Head") == row("LEye") == 1 and row("Neck") == 0.5 and row("Spine2") == row("L Hand") == 0, "only the head turns"
    # The bars of a scooter, across and a little back. The recipe is left as it was.
    bars = dict(lean=2, head=0, feet=[[-0.12, -1.1, -0.3], [0.12, -1.1, -0.3]], grips=[dict(at=[x * 0.3, -0.5, -0.33], along=[-x, 0, -0.1], tube=0.017) for x in (-1, 1)])
    v, _, _, _, short = seat.seat(z, bars)
    assert max(short.values()) < 0.01 and len(bars["grips"]) == 2, short
    for s, x in (("L", -1), ("R", 1)):
        assert np.linalg.norm(where(z, v, f"{s} Hand") - [x * 0.3, -0.5, -0.33]) < 0.12, "hands at the grips"
        assert abs(where(z, v, f"{s} Finger1")[0]) < abs(where(z, v, f"{s} Finger4")[0]), "thumbs inside"
    # Hands on the knees, and somebody too far away says so.
    lap = dict(lean=5, feet=bars["feet"], hands=[[-0.12, -0.58, -0.25], [0.12, -0.58, -0.25]])
    v, _, _, _, short = seat.seat(z, lap)
    assert np.allclose(where(z, v, "L Hand"), [-0.12, -0.58, -0.25], atol=0.01) and max(short.values()) < 0.01, (where(z, v, "L Hand"), short)
    assert seat.seat(z, lap | dict(hands=[[-0.12, -0.58, -1.6], [0.12, -0.58, -0.25]]))[4]["L hand"] > 0.3, "it tells what is out of reach"

# Corners without a direction, or with a broken one, take that of their triangles. The others keep theirs.
away = BOX / 3**0.5
holes = away.copy()
holes[1], holes[6] = 0, np.nan
mended = seat.directions(BOX, SIDES, holes)
assert np.allclose(np.linalg.norm(mended, axis=1), 1) and np.array_equal(np.delete(mended, [1, 6], 0), np.delete(away / np.linalg.norm(away, axis=1, keepdims=True), [1, 6], 0)), mended
way = np.zeros((8, 3))
np.add.at(way, SIDES, np.cross(BOX[SIDES[:, 1]] - BOX[SIDES[:, 0]], BOX[SIDES[:, 2]] - BOX[SIDES[:, 0]])[:, None])
assert (np.einsum("ij,ij->i", mended, way)[[1, 6]] > 0).all(), "out of the triangle"

# Triangles go round as those of a block do, or the wheel and the seat would be seen from inside.
ways = []
for v, n, f in (((BOX * 0.01), BOX, SIDES), seat.ring(np.zeros(3), 24, 0.175, 0.0155), seat.cushion(np.zeros(3), [0.5, 0.68, 0.13], 24)):
    turn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    real = np.linalg.norm(turn, axis=1) > 1e-9
    faces = (turn * n[f].sum(1)).sum(1)[real]
    assert (faces < 0).all() or (faces > 0).all(), "all one way round"
    ways.append(faces[0] > 0)
assert len(set(ways)) == 1, ways

with tempfile.TemporaryDirectory() as tmp:
    Image.new("RGB", (64, 64), (200, 10, 10)).save(tmp + "/body.png")
    hair = np.zeros((64, 64, 4), np.uint8)
    hair[:32] = [90, 60, 30, 255]
    Image.fromarray(hair).save(tmp + "/hair.png")
    out = np.asarray(seat.picture([tmp + "/body.png", tmp + "/hair.png"], 32))
    assert out.shape == (48, 64, 4) and out[-4, 5].tolist() == [22, 22, 24, 255]
    assert out[10, 10].tolist() == [200, 10, 10, 255] and out[28, 40].tolist() == [90, 60, 30, 0], "cut hair keeps its colour"
print("PASS people at a wheel, on a scooter and with their hands on their knees")
