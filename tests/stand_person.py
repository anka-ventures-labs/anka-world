"""Checks tools/people/stand.py: motions of one invented person carried over to a taller one, and what comes out bent as standing.gdshader bends it."""

import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from people import stand

from block_person import person, where

RATE = 30


def recorded(z, moves):
    """What read_motion.py gives: for each move, bones turned on the way of a function of time, {bone: (axis, degrees(t))}, hung on each other."""
    names, parent, at = [str(n)[6:] for n in z["names"]], z["parent"], z["at"][:, :3, 3]
    out = {"names": z["names"]}
    # Arms hang in the stance: as far as the motions know, that is how everybody stands.
    hang = {"L UpperArm": ([0, 0, 1], lambda t: -80), "R UpperArm": ([0, 0, 1], lambda t: 80)}
    for k, (seconds, turns, sway) in enumerate(moves):
        n = int(seconds * RATE) + 1
        whole, there = np.zeros((n, len(names), 3, 3)), np.zeros((n, len(names), 3))
        for f in range(n):
            for i in stand.under(parent, 0):
                own = np.eye(3)
                for more in (hang, turns):
                    if names[i] in more:
                        axis, how = more[names[i]]
                        own = Rotation.from_rotvec(np.radians(how(f / RATE)) * np.array(axis, float)).as_matrix() @ own
                above = whole[f, parent[i]] if i else np.eye(3)
                whole[f, i] = above @ own
                there[f, i] = at[0] + [sway(f / RATE), 0, 0] if i == 0 else there[f, parent[i]] + above @ (at[i] - at[parent[i]])
        out[f"turn_{k}"], out[f"at_{k}"], out[f"rate_{k}"] = whole, there, RATE
    return out


def bent(body, rows, f):
    """The mesh as the shader draws it at row f, which may lie between two."""
    a, on = int(f), f % 1
    if on: return bent(body, rows, a) * (1 - on) + bent(body, rows, a + 1) * on
    turn, way = Rotation.from_quat(rows[a][:, 0]).as_matrix(), rows[a][:, 1, :3]
    return sum(body["share"][:, k, None] * (np.einsum("cij,cj->ci", turn[body["most"][:, k]], body["v"]) + way[body["most"][:, k]]) for k in range(4))


small, tall = person(0.95), person(1.1)
wave = lambda seconds, most: lambda t: most * np.sin(np.pi * t / seconds) ** 2
still = lambda t: 0.0
moves = {"stand": (2.0, {}, still), "sway": (3.0, {"Spine2": ([0, 1, 0], wave(3, 40))}, wave(3, 0.05)), "wave": (4.0, {"L Forearm": ([1, 0, 0], wave(4, -100))}, still),
    "grasp": (4.0, {"R Forearm": ([1, 0, 0], wave(4, -100)), "L Forearm": ([1, 0, 0], wave(4, -100)), "R Finger1": ([1, 0, 0], lambda t: -30), "R Hand": ([0, 1, 0], lambda t: 25)}, still)}  # fmt: skip
clips = recorded(small, moves.values())
body, rows, places, apart = stand.stand(tall, clips, moves)
v, names = body["v"], body["bones"]
at = lambda v, name: where(tall, v, name)
# The finger is 30 degrees off, on a hand that is 25 off about another axis.
assert 35 < np.degrees(apart) < 42, ("it says how far a motion begins off the stance", np.degrees(apart))
assert abs(v[:, 1].min()) < 0.01 and 1.7 < v[:, 1].max() < 1.9, "feet on the ground, and as tall as this person is"
assert at(v, "Head")[2] < at(v, "Neck")[2] and at(v, "L Hand")[0] < 0 < at(v, "R Hand")[0], "-Z is ahead, the left on the left"
assert at(v, "L Hand")[1] < at(v, "L Forearm")[1] < at(v, "L UpperArm")[1], "arms hang"
assert set(names) & {"LEye", "REye"} == set() and np.allclose(body["share"].sum(1), 1), "small bones go with the next"
assert [places[k]["first"] for k in moves] == [0, 25, 62, 111] and len(rows) == 160 and all(p["rate"] == 12 for p in places.values()), places

# Any motion may follow any: all begin and end in the stance, and nothing jumps on the way. Turns take the short way round.
for name, p in places.items():
    for f in (p["first"], p["first"] + p["frames"] - 1):
        assert np.abs(bent(body, rows, f) - v).max() < 2e-3, (name, "ends off the stance")
    piece = rows[p["first"] : p["first"] + p["frames"]]
    assert (np.einsum("fbk,fbk->fb", piece[1:, :, 0], piece[:-1, :, 0]) > 0.7).all(), name
    # Halfway between two frames an arm is a little short, as the chord of its arc is. tests/anka_visitors_views.gd looks at the shader itself.
    for f in range(p["first"], p["first"] + p["frames"] - 1):
        long = [np.linalg.norm(at(bent(body, rows, g), "L Hand") - at(bent(body, rows, g), "L Forearm")) for g in (f, f + 0.5)]
        assert long[1] > 0.97 * long[0], (name, f, long)

# In the middle everything is where the recording had it, on longer bones: the same directions, their own lengths.
said = [str(n)[6:] for n in clips["names"]]
for k, name in enumerate(moves):
    p = places[name]
    now = bent(body, rows, p["first"] + (p["frames"] - 1) / 2)
    seen = clips[f"at_{k}"][(len(clips[f"at_{k}"]) - 1) // 2] * [-1, 1, -1]
    for a, b in (("L Forearm", "L Hand"), ("R Forearm", "R Hand"), ("Spine2", "Neck"), ("Neck", "L UpperArm"), ("L Thigh", "L Calf")):
        mine, theirs = at(now, b) - at(now, a), seen[said.index(b)] - seen[said.index(a)]
        assert np.abs(mine / np.linalg.norm(mine) - theirs / np.linalg.norm(theirs)).max() < 0.02, (name, a, b, mine, theirs)
        assert abs(np.linalg.norm(mine) / np.linalg.norm(theirs) - 1.1 / 0.95) < 0.02, (name, a, b)
sway = bent(body, rows, places["sway"]["first"] + 18)
assert abs((at(sway, "Pelvis") - at(v, "Pelvis"))[0] + 0.05 * 1.1 / 0.95) < 2e-3, "longer legs sway further, and to the same side"

# What a hand holds: between both hands in the middle of its motion, and in the grip of that hand in every other.
body, rows, places, _ = stand.stand(tall, clips, moves, {"in": "grasp"})
c, n, f, hand = stand.held(body, rows, places, {"in": "grasp", "size": [0.3, 0.07, 0.01]})
assert names[hand] == "R Hand" and np.allclose(np.linalg.norm(n, axis=1), 1) and np.ptp(c, 0).max() < 0.32, "a thing keeps its size"
one = body | dict(v=c, most=np.full((24, 4), hand), share=np.tile([1.0, 0, 0, 0], (24, 1)))
middle = places["grasp"]["first"] + places["grasp"]["frames"] // 2
now, up = bent(body, rows, middle), bent(one, rows, middle)
tips = [(at(now, f"{s} Finger02") + at(now, f"{s} Finger12")) / 2 for s in "LR"]
assert np.linalg.norm(up.mean(0) - sum(tips) / 2) < 0.005, "between the hands"
long = up[np.argmax(up @ (tips[1] - tips[0]))] - up[np.argmin(up @ (tips[1] - tips[0]))]
assert abs(np.dot(long, tips[1] - tips[0])) / np.linalg.norm(tips[1] - tips[0]) > 0.29, "wide from one to the other"
finger = lambda f: at(bent(body, rows, f), "R Finger12") - at(bent(body, rows, f), "R Hand")
assert abs(np.linalg.norm(finger(0)) - np.linalg.norm(finger(middle))) < 2e-3, "the grip stays"

# Lower hips: the feet stay, bones keep their lengths, and a leg that is straight for a moment bends the way it bends in the next.
order, parent = [str(n)[6:] for n in small["names"]], list(small["parent"])
hip, knee, foot = (order.index(f"L {part}") for part in ("Thigh", "Calf", "Foot"))
seen = np.repeat(small["at"][None, :, :3, 3], 3, axis=0)
for f, ahead in ((0, 0.0), (1, 0.2), (2, 0.0)):
    for s in "LR":
        top, mid, end = (order.index(f"{s} {part}") for part in ("Thigh", "Calf", "Foot"))
        seen[f, mid] = (seen[f, top] + seen[f, end]) / 2 + [0, 0, ahead]
by, there = stand.lower(np.tile(np.eye(3), (3, len(order), 1, 1)), seen.copy(), order, parent, 0.12)
assert np.isfinite(by).all() and np.isfinite(there).all(), "a straight leg goes nowhere"
assert np.allclose(there[:, foot], seen[:, foot]) and np.allclose(there[:, hip], seen[:, hip] - [0, 0.12, 0])
for a, b in ((hip, knee), (knee, foot)):
    assert np.allclose(np.linalg.norm(there[:, a] - there[:, b], axis=1), np.linalg.norm(seen[:, a] - seen[:, b], axis=1)), "a bone changes its length"
assert (there[:, knee, 2] > seen[:, knee, 2] + 0.05).all(), ("the knee stays in front", there[:, knee, 2])
try:
    stand.lower(np.tile(np.eye(3), (1, len(order), 1, 1)), seen[:1].copy(), order, parent, 0.12)
except SystemExit:
    pass
else:
    raise AssertionError("a knee that nothing is known of")

# Nobody stands in a way that the motions do not know.
less = {k: (a[:, 1:] if k[:3] in ("tur", "at_") else a) for k, a in clips.items()} | {"names": clips["names"][1:]}
try:
    stand.stand(tall, less, moves)
except (SystemExit, ValueError):
    pass
else:
    raise AssertionError("a motion without hips")
print("PASS somebody stands about: longer bones, ends that meet, and a thing in the hand")
