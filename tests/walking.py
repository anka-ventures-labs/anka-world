"""The walking grid against a walker that is moved point by point, in unlike places.

python3 tests/walking.py WORK     writes WORK/walking.json for the Godot test
"""

import json
import math
import random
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
        floors=[dict(id="ledge", min=[-15, -2.9], max=[-14, -1.2], y=0.44), dict(id="platform", min=[-13, -4], max=[-11, -2], y=0.6), dict(id="terrace", min=[-20, -9], max=[-14, 3], y=0.22),
                dict(id="grass", min=[-14, -9], max=[-5, 3], y=0.0)],
        blocks=[block("crate", -9, -3, 3, 0.8, 0.7, "furniture"), block("gate", -14, 1, 0.1, 4, kind="slider"), block("hedge", -14, -6, 0.5, 6)],
        moving=["gate"], start=(-6, 2), radius=0.3, step=0.25, cell=0.1,
    )  # fmt: skip


def cracks(turned=False):
    """Far from the origin: a crack in the floor with a bridge, and a kerb thinner than any cell with a way round."""
    x, z = 700, -900

    def floor(id, a, c, b, d, y=0.0):
        a, b = ((c, a), (d, b)) if turned else ((a, c), (b, d))
        return dict(id=id, min=[x + a[0], z + a[1]], max=[x + b[0], z + b[1]], y=y)

    return dict(
        floors=[floor("kerb", 3.003, 0.8, 3.018, 2, 0.4), floor("near", 0, 0, 1, 2), floor("bridge", 0.9, 0, 1.1, 0.5), floor("moat", 4.503, 0, 4.518, 2, 0.4), floor("far", 1.035, 0, 4.503, 2), floor("island", 4.518, 0, 5.5, 2)],
        blocks=[], moving=[], start=(x + 1, z + 0.5) if turned else (x + 0.5, z + 1), radius=0.184, step=0.2, cell=0.05,
    )  # fmt: skip


def narrow(turned=False):
    """A corridor that only the tip of a turned board closes, between two cells."""
    board = block("board", 0.135, 1.471, 0.02, 0.44, 0.79) if turned else block("board", 1.48, 0.168, 0.02, 0.5, 0.72)
    size, start = ([0.58, 3], (0.29, 0.5)) if turned else ([3, 0.62], (0.5, 0.31))
    return dict(floors=[dict(id="corridor", min=[0, 0], max=size)], blocks=[board], moving=[], start=start, radius=0.184, step=0.2, cell=0.05)


def lone(floors, blocks=(), moving=(), start=(0.5, 1.0)):
    return dict(floors=floors, blocks=list(blocks), moving=list(moving), start=start, radius=0.184, step=0.2, cell=0.05)


def chance(seed):
    """A world that nobody thought of: floors with odd edges, steps, cracks and a bridge, boxes at any angle."""
    r = random.Random(seed)
    cuts = [0, *sorted(round(r.uniform(0.8, 4.2), 3) for _ in range(r.randint(1, 3))), 5]
    floors = [dict(id="bridge", min=[0, 3.4], max=[5, 4], y=0.1)] if r.random() < 0.6 else []
    for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
        gap = r.choice((0, 0, 0.004, 0.02, 0.06)) if n else 0
        floors.append(dict(id=f"floor {n}", min=[a + gap, 0], max=[b, 4], y=r.choice((0, 0, 0.1, 0.2, 0.35))))
    boxes = [block(f"box {n}", round(r.uniform(0, 5), 3), round(r.uniform(0, 4), 3), round(r.choice((0.04, r.uniform(0.2, 1.2))), 3), round(r.uniform(0.3, 1.4), 3),
                   round(r.choice((0, r.uniform(0.1, 3))), 3), r.choice(("wall", "furniture"))) for n in range(r.randint(2, 7))]  # fmt: skip
    boxes.append(block("door", 0, -9, 0.04, 1, kind="door"))
    return dict(floors=floors, blocks=boxes, moving=["door"], radius=r.choice((0.184, 0.25)), step=r.choice((0.12, 0.2)), cell=r.choice((0.05, 0.08)))


def worlds(count):
    found, seed = [], 0
    while len(found) < count:
        seed += 1
        place = chance(seed)
        r = random.Random(-seed)
        for _ in range(20):
            try:
                start = (r.uniform(0, 5), r.uniform(0, 4))
                grid = walk_grid(**place, start=start)
            except ValueError:
                continue
            if sum(grid["mask"][1::2]) * grid["cell"] ** 2 > 2:
                found.append(dict(place, start=start, grid=grid, seed=seed))
                break
    return found


def small():
    """One case each, only for the player."""
    room = [dict(id="room", min=[0, 0], max=[3, 3])]
    return dict(
        panel=lone(room, [block("panel", 2.5, 0.1, 0.04, 1, kind="slider")], ["panel"]),
        three=lone(room, [block("stuck", 1.5, 0.5, 0.04, 1, kind="slider"), block("wall", 1.5, 1.5, 0.1, 1), block("door", 1.5, 2.5, 0.04, 1, kind="door")], ["stuck", "door"]),
        step=lone([dict(id="up", min=[1, 0], max=[3, 2], y=0.2), dict(id="down", min=[0, 0], max=[1, 2])]),
        hair=lone([dict(id="left", min=[0, 0], max=[1.01, 2]), dict(id="right", min=[1.015, 0], max=[2, 2]), dict(id="bridge", min=[1, 0], max=[1.02, 0.5])]),
        ledge=lone([dict(id="low", min=[0, 0], max=[1.01, 2]), dict(id="high", min=[1.01, 0], max=[3, 2], y=0.4)], start=(1.02, 1)),
        gate=lone([dict(id="room", min=[0, 0], max=[3, 2])], [block("gate", 1.5, 9, 0.04, 2, kind="door")], ["gate"]),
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


def joined(place, height, a, b, at):
    """Walks from one cell to the next. Where the floors are cut up, a millimetre at a time."""
    if height.get(a) is None or height.get(b) is None:
        return False
    spots = np.linspace(at(a), at(b), 51 if place["floors"][0]["id"] in ("kerb", "corridor") else 2)
    ys = [stands(place, *p) for p in spots]
    return all(p is not None and q is not None and abs(p - q) < place["step"] + 0.001 for p, q in zip(ys, ys[1:]))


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
            if n not in seen and joined(place, height, (i, j), n, lambda c_: (ox + c_[0] * c, oz + c_[1] * c)):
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
        ("start", dict(start=(1.8, 1.4))), ("start", dict(start=(90, 0))), ("start", dict(start=(1.12, 1.4))), ("No such block", dict(moving=["gate"])),
        ("floors", dict(floors=[])), ("radius", dict(radius=0.01)), ("cell", dict(cell=0)), ("too narrow", dict(floors=[dict(id="slot", min=[0.51, 0], max=[0.54, 3])], blocks=[], moving=[], start=(0.52, 1))),
        ("1000 m", dict(floors=[dict(id="hall", min=[1200, 0], max=[1204, 3])])),
    ):  # fmt: skip
        try:
            walk_grid(**{**good, **change})
        except ValueError as problem:
            assert why in str(problem), (why, str(problem))
        else:
            raise AssertionError(f"Accepted: {change}")


if __name__ == "__main__":
    out = {}
    for name, make, reached in (("flat", flat, {"hall", "study"}), ("yard", yard, {"ledge", "terrace", "grass"}), ("cracks", cracks, {"near", "bridge", "far"}),
                                ("cracks turned", lambda: cracks(True), {"near", "bridge", "far"}), ("narrow", narrow, {"corridor"}), ("narrow turned", lambda: narrow(True), {"corridor"})):  # fmt: skip
        place = make()
        grid, ids = against_a_walker(place)
        assert ids == reached, ids
        assert not name.startswith("narrow") or decode(grid)[0].sum() < 400, "Round the board"
        out[name] = dict(place, grid=grid)
    for name, place in small().items():
        out[name] = dict(place, grid=walk_grid(**place))
    # A place where one can stand, though not in the cell it rounds to.
    assert decode(walk_grid(**dict(flat(), start=(6.19, 2.8))))[0].sum() == decode(out["flat"]["grid"])[0].sum()
    out["worlds"] = worlds(30)
    refused()
    (Path(sys.argv[1]) / "walking.json").write_text(json.dumps(out))
    print("PASS walking grid: two rooms, a yard with steps and turned blocks, and cracks far away, cell by cell")
