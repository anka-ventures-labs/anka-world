"""The walking grid against a walker that is moved point by point, in two unlike places.

python3 tests/walking.py WORK     writes WORK/walking.json for the Godot test
"""

import json
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from walking import decode, walk_grid  # noqa: E402


def block(name, x, z, w, d, turn=0.0, kind="wall"):
    out = dict(id=name, at=[x, 1.0, z], size=[w, 2.0, d], kind=kind)
    return dict(out, rotation=turn) if turn else out


def flat():
    """Two rooms, a door between them, a table and a cupboard that nobody can enter."""
    return dict(
        floors=[dict(id="hall", min=[0, 0], max=[4, 3]), dict(id="study", min=[4, 0], max=[7, 3])],
        blocks=[block("north", 3.5, -0.05, 7, 0.1), block("south", 3.5, 3.05, 7, 0.1), block("west", -0.05, 1.5, 0.1, 3), block("east", 7.05, 1.5, 0.1, 3),
                block("left", 4, 0.5, 0.1, 1), block("right", 4, 2.45, 0.1, 1.1), block("leaf", 4.0, 1.45, 0.04, 0.9, kind="door"),
                block("table", 1.8, 1.4, 1, 0.8, kind="furniture"), block("cupboard", 6.7, 2.6, 0.6, 0.05), block("cupboard side", 6.4, 2.8, 0.05, 0.4)],
        moving=["leaf"], start=(0.5, 0.5), radius=0.184, step=0.2, cell=0.05,
    )  # fmt: skip


def yard():
    """Outdoors, left of the origin: a terrace one step up, a ledge that only the terrace leads to, a platform too high to climb, a turned crate."""
    return dict(
        floors=[dict(id="ledge", min=[-15, -2.9], max=[-14, -1.2], y=0.4), dict(id="platform", min=[-13, -4], max=[-11, -2], y=0.6), dict(id="terrace", min=[-20, -9], max=[-14, 3], y=0.2),
                dict(id="grass", min=[-14, -9], max=[-5, 3], y=0.0)],
        blocks=[block("crate", -9, -3, 3, 0.8, 0.7, "furniture"), block("gate", -14, 1, 0.1, 4, kind="slider"), block("hedge", -14, -6, 0.5, 6)],
        moving=["gate"], start=(-6, 2), radius=0.3, step=0.2, cell=0.1,
    )  # fmt: skip


def on(f, x, z):
    return all(f["min"][k] - 1e-4 <= v <= f["max"][k] + 1e-4 for k, v in enumerate((x, z)))


def stands(place, x, z):
    """The height of the floor where a body fits, else None. Written apart from the tool."""
    y = next((f.get("y", 0.0) for f in place["floors"] if on(f, x, z)), None)
    for b in place["blocks"]:
        if b["id"] in place["moving"] or y is None:
            continue
        # The corners of the box, by angle, and the distance to its sides along their own directions.
        a = b.get("rotation", 0.0)
        out = [abs((x - b["at"][0]) * u + (z - b["at"][2]) * v) for u, v in ((math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a)))]
        if out[0] < b["size"][0] / 2 + place["radius"] + 1e-4 and out[1] < b["size"][2] / 2 + place["radius"] + 1e-4:
            return None
    return y


def against_a_walker(place):
    grid = walk_grid(**place)
    mask, room, floor = decode(grid)
    w, h = grid["dims"]
    c, (ox, oz) = grid["cell"], grid["origin"]
    height = {(i, j): stands(place, ox + i * c, oz + j * c) for i in range(w) for j in range(h)}
    todo = deque([(round((place["start"][0] - ox) / c), round((place["start"][1] - oz) / c))])
    seen = set(todo)
    while todo:
        i, j = todo.popleft()
        for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if n not in seen and height.get(n) is not None and abs(height[n] - height[i, j]) < place["step"] + 0.001:
                seen.add(n)
                todo.append(n)
    want = np.zeros((h, w), bool)
    for i, j in seen:
        want[j, i] = True
    assert (mask == want).all(), f"{(mask != want).sum()} cells differ from the walker"
    assert not (mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any()), "The rim stays shut"
    ids = [f["id"] for f in grid["floors"]]
    for j, i in np.argwhere(mask)[::7]:
        f = next(f for f in place["floors"] if on(f, ox + i * c, oz + j * c))
        assert ids[floor[j, i] - 1] == f["id"]
        shut = np.argwhere(~np.pad(mask, 15)) - 15
        near = min(15, np.hypot(*(shut - [j, i]).T).min())
        assert room[j, i] == max(1, math.floor(near + 1e-9)), (room[j, i], near)
    assert (floor[~mask] == 0).all() and (room[~mask] == 0).all()
    return grid, {ids[k - 1] for k in np.unique(floor[mask])}


def refused():
    good = flat()
    for why, change in (
        ("start", dict(start=(1.8, 1.4))), ("start", dict(start=(90, 0))), ("No such block", dict(moving=["gate"])),
        ("floors", dict(floors=[])), ("radius", dict(radius=0.01)), ("cell", dict(cell=0)),
    ):  # fmt: skip
        try:
            walk_grid(**{**good, **change})
        except ValueError as problem:
            assert why in str(problem), (why, str(problem))
        else:
            raise AssertionError(f"Accepted: {change}")


if __name__ == "__main__":
    out = {}
    for name, make, reached in (("flat", flat, {"hall", "study"}), ("yard", yard, {"ledge", "terrace", "grass"})):
        place = make()
        grid, ids = against_a_walker(place)
        assert ids == reached, ids
        out[name] = dict(place, grid=grid)
    refused()
    (Path(sys.argv[1]) / "walking.json").write_text(json.dumps(out))
    print("PASS walking grid: two rooms and a yard with steps and turned blocks, cell by cell")
