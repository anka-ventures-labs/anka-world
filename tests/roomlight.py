"""Baked room light against cases whose answer is known without a computer.

python3 tests/roomlight.py WORK     writes WORK/roomlight.json and its pages for the Godot test
"""

import json
import multiprocessing
import os
import signal
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from roomlight import KNEE, SPOT, Hidden, Patch, atlas, bake, check, hue, lightmap  # noqa: E402
from roomlight.boxes import neighbours  # noqa: E402
from solids import Piece, ball, tube  # noqa: E402

SMALL = dict(web=dict(size=512, gutter=2), native=dict(size=1024, gutter=4))
DRAFT = dict(web=dict(size=1024, gutter=2))
WHITE = dict(wall=[1.0] * 3, black=[0.0] * 3, grey=[0.5] * 3, red=[0.7, 0.1, 0.1])


def quad(at, u, v, wall=0.0, body=None):
    """A flat piece from a corner along two sides. It faces u x v."""
    at, u, v = (np.array(x, float) for x in (at, u, v))
    p = np.array([at, at + u, at + v, at + u + v])
    n = np.tile(atlas.norm(np.cross(u, v)), (4, 1))
    uv = np.array([[0, 0], [1, 0], [0, 1], [1, 1.0]])
    return Piece(p.astype("f4"), n.astype("f4"), uv.astype("f4"), np.array([0, 1, 2, 1, 3, 2]), width=2, wall=wall, body=body)


def box(low, high):
    (a, b, c), (d, e, f) = low, high
    x, y, z = [d - a, 0, 0], [0, e - b, 0], [0, 0, f - c]
    thin, body = min(d - a, e - b, f - c), {}
    return [quad(*q, wall=thin, body=body) for q in (
        ((a, b, f), x, y), ((d, b, c), [a - d, 0, 0], y), ((d, b, f), [0, 0, c - f], y),
        ((a, b, c), z, y), ((a, e, f), x, [0, 0, c - f]), ((a, b, c), x, z),
    )]  # fmt: skip


def patches(*parts):
    """(pieces, finish, group, moving) as patches."""
    return [Patch(q, group, finish, moving) for pieces, finish, group, moving in parts for q in pieces]


def light(found, draft=True, structure=None, **options):
    options.setdefault("tiers", DRAFT if draft else SMALL)
    return lightmap(found, [True] * len(found), structure or [q.flat for q in found], WHITE, draft=draft, say=lambda _: None, **options)


def at(made, k, places):
    """Baked (tint, sky, lamp, pool) of chart k at world points, read the way a shader reads it."""
    c = made.charts[k]
    tier = next(iter(made.tiers))
    uv = c.uv(tier, made.tiers[tier]["size"]).astype("f8")
    p = c.patch.p
    flat = [a for a in range(3) if np.ptp(p[:, a]) > 1e-6]
    turn = np.linalg.lstsq(np.c_[p[:, flat], np.ones(len(p))], uv, rcond=None)[0]
    places = np.array(places, float)
    return made.read(c.page, np.c_[places[:, flat], np.ones(len(places))] @ turn, tier)


def cap(radius, y, sides=16):
    """A round lid that faces up."""
    turn = np.r_[0, np.linspace(0, 2 * np.pi, sides + 1)]
    p = np.stack([radius * np.sin(turn), turn * 0 + y, radius * np.cos(turn)], 1)
    p[0], p[-1] = [0, y, 0], p[1]
    n, j = np.tile([0, 1, 0], (len(p), 1)), np.arange(1, sides + 1)
    return Piece(p.astype("f4"), n.astype("f4"), np.zeros((len(p), 2), "f4"), np.stack([j * 0, j, j + 1], 1).ravel(), width=0)


def fog(d):
    return np.ones_like(d, dtype="f4")


def near(got, want, share, what):
    got = np.asarray(got, float)
    assert (abs(got - want) <= share * np.maximum(abs(np.asarray(want, float)), 1e-9)).all(), f"{what}: {got}, not {want}"


def open_ground():
    floor = patches(([quad((0, 0, 3), [3, 0, 0], [0, 0, -3])], "grey", "Floor", False))
    made, _ = light(floor)
    # A cloudy sky after the CIE gives 7/9 of what a uniform one gives.
    near(at(made, 0, [[1, 0, 1], [2, 0, 2]])[:, 3], 7 / 9, 0.02, "Under a cloudy sky")
    made, _ = light(floor, sky=fog)
    near(at(made, 0, [[1.5, 0, 1.5]])[:, 3], 1, 0.005, "Under a white sky")
    made, _ = light(floor, sky=lambda d: fog(d) * np.array([0.4, 0.7, 1], "f4"))
    got = at(made, 0, [[1.5, 0, 1.5]])[0]
    near(got[:3] * got[3], [0.4, 0.7, 1], 0.02, "The colour of the sky, at full strength")
    made, _ = light(floor, sky=lambda d: fog(d) * np.array([0, 0, 1], "f4"))
    got = at(made, 0, [[1.5, 0, 1.5]])[0]
    assert abs(got[:3] * got[3] - [0, 0, 1]).max() < 0.01, ("Pure blue", got)


def white_in_fog():
    """White things in white fog vanish: every point sends out what it gets."""
    scene = patches((box((0, 0, 0), (2, 0.1, 2)), "wall", "Floor", False), (box((0.7, 0.1, 0.7), (1.2, 0.6, 1.2)), "wall", "Floor", False),
                    (ball(0.12, 0.12, 0.12), "wall", "Floor", False))  # fmt: skip
    _, (made, _, _) = light(scene, sky=fog)
    values, good, *_ = made["web"]
    sky = values[good][:, atlas.SKY]
    assert good.mean() > 0.5 and np.percentile(sky, 2) > 0.95 and sky.max() < 1.02, (sky.min(), sky.max())
    # What stands on the floor covers it. Nothing was measured there, and no dark spot shows at the rim.
    top = next(k for k, q in enumerate(scene) if q.flat and q.n[0, 1] > 0.9 and q.p[0, 1] < 0.2)
    _, _, starts, shapes = made["web"]
    h, w = shapes[top]
    under = good[starts[top] : starts[top + 1]].reshape(h, w)[int(h * 0.45) : int(h * 0.55), int(w * 0.42) : int(w * 0.52)]
    assert not under.any(), "A covered floor counted as measured"


def share_of_window(d, w, h):
    """How much of a floor point's view a window fills that starts on the floor straight ahead."""
    r = np.hypot(h, d)
    return (np.arctan(w / d) - d / r * np.arctan(w / r)) / (2 * np.pi)


def room(window=True):
    """Black, 3 x 3 x 2.4 m, one side open or shut."""
    walls = [quad((0, 0, 3), [3, 0, 0], [0, 0, -3]), quad((0, 2.4, 0), [3, 0, 0], [0, 0, 3]), quad((0, 0, 0), [3, 0, 0], [0, 2.4, 0]),
             quad((0, 0, 3), [0, 0, -3], [0, 2.4, 0]), quad((3, 0, 0), [0, 0, 3], [0, 2.4, 0])]  # fmt: skip
    return walls + ([] if window else [quad((3, 0, 3), [-3, 0, 0], [0, 2.4, 0])])


def window():
    made, _ = light(patches((room(), "black", "Room", False)), draft=False, sky=fog)
    for z in (2.2, 1.5, 0.6):
        want = 2 * share_of_window(3 - z, 1.5, 2.4)
        near(at(made, 0, [[1.5, 0, z]])[0, 3], want, 0.05, f"Window from {3 - z:.1f} m")
    made, _ = light(patches((room(False), "grey", "Room", False)), sky=fog)
    assert at(made, 0, [[1.5, 0, 1.5]])[0, 3] == 0, "No sky in a closed room"


def lamp():
    scene = patches((room(False), "grey", "Room", False))
    made, (kept, _, _) = light(scene, spots=[[1.5, 2.43, 1.5]])
    under = at(made, 0, [[1.5, 0, 1.5]])[0]
    near(under[5], (1 - (2.4 / SPOT["range"]) ** 4) ** 2 / 2.4**2, 0.03, "Under a downlight")
    assert under[4] > 0.05 * under[5] and under[3] == 0, "Its bounce is kept apart"
    assert at(made, 1, [[1.5, 2.4, 2.8]])[0, 5] == 0 < at(made, 1, [[1.5, 2.4, 2.8]])[0, 4], "The ceiling gets bounce alone"
    # Closed and grey all over: what arrives in all is the direct light over 1 - 0.5, so as much bounces as is direct.
    area, values = np.array([c.patch.size.prod() for c in made.charts]), kept["web"][0]
    starts = kept["web"][2]
    pool, rest = (sum(a * values[starts[k] : starts[k + 1], c].mean() for k, a in enumerate(area)) for c in (atlas.POOL, atlas.LAMP))
    near(rest / pool, 1, 0.06, "No light is lost or won")
    table = patches((box((1.2, 1, 1.2), (1.8, 1.05, 1.8)), "grey", "Room", False))
    shaded, _ = light([*scene, *table], spots=[[1.5, 2.43, 1.5]])
    assert at(shaded, 0, [[1.5, 0, 1.5]])[0, 5] == 0 < at(shaded, 0, [[1.5, 0, 1.5]])[0, 4], "Its table keeps the lamp off"
    narrow, _ = light(scene, spots=[[1.5, 2.43, 1.5]], spot=dict(SPOT, angle=20.0))
    assert at(narrow, 0, [[2.8, 0, 1.5]])[0, 5] == 0 < at(made, 0, [[2.8, 0, 1.5]])[0, 5], "A narrow cone ends sooner"
    strip = dict(facing=[0, -1, 0], reach=2.0, power=1.0) | {"from": [0.5, 2.0, 0.1], "to": [2.5, 2.0, 0.1]}
    made, _ = light(scene, strips=[strip])
    low, high = at(made, 2, [[1.5, 0.4, 0], [1.5, 1.7, 0]])[:, 4]
    assert high > 3 * low > 0, "A strip lights the wall below it"


def turned(pieces, turn):
    """The same pieces, turned about the upright axis."""
    way = np.array([[np.cos(turn), 0, np.sin(turn)], [0, 1, 0], [-np.sin(turn), 0, np.cos(turn)]])
    return [Piece((q[0] @ way.T).astype("f4"), (q[1] @ way.T).astype("f4"), q[2], q[3], width=q.width, wall=q.wall, body=q.body)
            for q in pieces], way  # fmt: skip


def cove():
    """A cabin that stands askew, with an amber line hidden on a board, shining up at the ceiling."""
    shell = [quad((0, 0, 3), [3, 0, 0], [0, 0, -3]), quad((0, 2.4, 0), [1.4, 0, 0], [0, 0, 3]), quad((1.4, 2.4, 0), [1.6, 0, 0], [0, 0, 3]),
             quad((0, 0, 0), [1.4, 0, 0], [0, 2.4, 0]), quad((1.4, 0, 0), [1.6, 0, 0], [0, 2.4, 0]), quad((3, 0, 3), [-3, 0, 0], [0, 2.4, 0]),
             quad((0, 0, 3), [0, 0, -3], [0, 2.4, 0]), quad((3, 0, 0), [0, 0, 3], [0, 2.4, 0])]  # fmt: skip
    pieces, way = turned([*shell, *box((0.2, 2.2, 0), (2.8, 2.22, 0.16)), *box((0, 0, 1), (0.5, 1.2, 2.2))], 0.5)
    scene = patches((pieces, "grey", "Room", False))
    line = {"from": way @ [0.3, 2.24, 0.08], "to": way @ [2.7, 2.24, 0.08], "facing": [0, 1, 0], "reach": 2.0, "power": 3.0}
    structure = [k < len(shell) for k in range(len(scene))]
    amber = dict(line, hue="#ffb060")
    white, plain = (light(scene, structure=structure, strips=[item])[1][0]["web"][0] for item in (dict(line, hue=[1, 1, 1]), line))
    near(white, plain, 1e-5, "White by name is white")
    tinted = light(scene, structure=structure, strips=[amber])[1][0]["web"][0]
    near(tinted[:, atlas.LAMP], plain[:, atlas.LAMP], 1e-4, "A colour takes no light away")
    # Grey walls change no colour, so whatever arrives, straight or after six bounces, is as amber as the line.
    lit = tinted[:, atlas.LAMP] > 1e-3
    near(tinted[lit, :3] / (tinted[lit, :3] @ atlas.LUMA)[:, None], hue("#ffb060"), 0.002, "Amber all over the room")

    made, (kept, _, pairs) = light(scene, draft=False, structure=structure, strips=[amber])
    eyes = [way @ e for e in ([1.5, 1.5, 1.5], [2.5, 1.5, 2.5], [2.5, 1.5, 0.5], [0.8, 1.5, 0.5], [1.5, 2.3, 2.5])]
    look = lambda: check(made, scene, WHITE, eyes, pairs, [amber])  # noqa: E731
    problems, report = look()
    assert [kind for kind, _ in problems] == ["code"], problems
    for tier, (values, _, starts, _) in kept.items():
        made.pages[tier] = atlas.repaint(made.charts, values, starts, tier, made.tiers[tier], made.plan["pages"])
    problems, better = look()
    assert not problems and better["seams"]["seen"] == 2, (problems, better)
    assert better["code"]["lamp"] < 0.5 * report["code"]["lamp"], "Bent glare leaves the ceiling its codes"
    # What the three faults look like, put in by hand.
    ceiling, page = made.charts[1], made.pages["web"][0]["light"]
    (x, y), (w, h) = ceiling.rect["web"], ceiling.web
    whole = page.copy()
    page[y : y + h, x : x + w, 1] = page[y : y + h, x : x + w, 1] * 0.95
    assert [kind for kind, _ in look()[0]] == ["seam"], "One half of the ceiling a tenth darker"
    page[:] = whole
    floor = made.charts[0]
    (x, y), (w, h) = floor.rect["web"], floor.web
    page[y + h - 8 : y + h, x + w // 2 : x + w // 2 + 20, 1] //= 2
    assert [kind for kind, _ in look()[0]] == ["wedge"], "A dark place at the foot of a wall"
    page[:] = whole
    # A draft is baked with a knee as a whole bake is.
    drafts = [light(scene, structure=structure, strips=[amber], knee=knee) for knee in (None, KNEE)]
    (values, _, starts, _), old = drafts[0][1][0]["web"], drafts[0][0]
    want = atlas.repaint(old.charts, values, starts, "web", DRAFT["web"], old.plan["pages"])[0]["light"]
    assert (drafts[1][0].pages["web"][0]["light"] == want).all() and (want != old.pages["web"][0]["light"]).any()


def glare():
    """Bent glare keeps its order and its colour, and a mix of two codes is right on the whole."""
    values = np.ones((400, 7), "f4")
    values[:, atlas.LAMP] = values[:, atlas.POOL] = np.linspace(0.001, 60, 400)
    bent = atlas.tame(values)
    for channel, (start, limit) in KNEE.items():
        below = values[:, channel] <= start
        near(bent[below, channel], values[below, channel], 1e-6, "Under the knee")
        assert (np.diff(bent[:, channel]) > 0).all() and limit * 0.97 < bent[-1, channel] < limit
    amber = values.copy()
    amber[:, :3] = hue("#ffb060")
    assert (atlas.tame(amber)[:, :3] == amber[:, :3]).all() and atlas.brightest(atlas.tame(amber))[:, atlas.LAMP].max() < KNEE[atlas.LAMP][1]
    wall = [atlas.Chart(q, True) for q in patches(([quad((0, 0, 0), [1, 0, 0], [0, 1, 0])], "grey", "Room", False))]
    spec = dict(size=256, gutter=2)
    atlas.arrange(wall, dict(web=spec), fine=False)
    (w, h), (x, y) = wall[0].web, wall[0].rect["web"]
    dim = np.ones((w * h, 7), "f4") * 0.1
    dim[0, 3:6] = 1
    # 0.1 is 80.64 of 255 codes, which rounding makes 81 all over.
    painted, mixed = (f(wall, dim, [0, w * h], "web", spec, 1, *more)[0]["light"][y : y + h, x : x + w, :3].astype(float)
                      for f, *more in ((atlas.paint,), (atlas.repaint, {})))  # fmt: skip
    assert (painted[2:-2, 2:-2] == 81).all() and set(np.unique(mixed[2:-2, 2:-2])) == {80, 81}
    assert abs(mixed[1:-1, 1:-1].mean((0, 1)) - 255 * np.sqrt(0.1)).max() < 0.03
    assert (mixed[0] == painted[0]).all() and (mixed[:, -1] == painted[:, -1]).all(), "The rim is rounded, as its neighbour's is"


def bounce():
    """A red wall colours the floor beside it, and what is far from it less."""
    walls = room()
    scene = patches((walls[:3], "grey", "Room", False), (walls[3:4], "red", "Room", False), (walls[4:], "grey", "Room", False))
    made, _ = light(scene, sky=fog)
    close, far = at(made, 0, [[0.15, 0, 1], [2.85, 0, 1]])[:, :3]
    assert close[1] < far[1] - 0.05 and close[0] > 0.99, (close, far)


def moving():
    """A door leaves no shadow on the room, and has light of its own."""
    door = box((0.02, 0, 1), (0.06, 2, 1.8))
    alone, _ = light(patches((room(), "grey", "Room", False)))
    parts = patches((room(), "grey", "Room", False), (door, "grey", "Door", True))
    made, _ = light(parts)
    # Its look must not change by a door that may stand elsewhere.
    for k in range(5):
        assert abs(made.charts[k].patch.p - alone.charts[k].patch.p).max() == 0
    where = [[0, 1, 1.4], [0, 1, 0.4]]
    near(at(made, 3, where)[:, 3], at(alone, 3, where)[:, 3], 0.05, "The wall behind the door")
    fixed, _ = light(patches((room(), "grey", "Room", False), (door, "grey", "Room", False)))
    assert at(fixed, 3, where)[0, 3] < 0.5 * at(alone, 3, where)[0, 3], "A fixed one does shade it"
    assert at(made, 7, [[0.06, 1, 1.4]])[0, 3] > 0.05, "The door is lit"
    # A moving thing does shade itself: between two of its own boards it is dark.
    boards = [quad((1, 1, 2), [1, 0, 0], [0, 0, -1]), quad((1, 1.04, 1), [1, 0, 0], [0, 0, 1])]
    cart, _ = light(patches((room(), "grey", "Room", False), (boards, "grey", "Cart", True)))
    assert at(cart, 5, [[1.5, 1, 1.5]])[0, 3] < 0.02, "Light between closed boards"
    try:
        light(patches((door, "grey", "Door", True)))
    except ValueError as problem:
        assert "stands still" in str(problem)
    else:
        raise AssertionError("A room of moving parts was lit")


def tower():
    """Round, with a hole in the roof: curved charts close on themselves without a step."""
    ring = np.linspace(0, 2 * np.pi, 33)
    side = np.stack([np.sin(ring), np.cos(ring)], 1)
    p = np.array([[[1.5 * x, y, 1.5 * z] for x, z in side] for y in (0, 1.5, 3)])
    n = np.array([[[-x, 0, -z] for x, z in side]] * 3)
    i = np.arange(99).reshape(3, 33)[:-1, :-1].reshape(-1, 1)
    faces = (i + [0, 1, 33, 1, 34, 33]).ravel()
    inward = (np.cross(p[0, 1] - p[0, 0], p[1, 0] - p[0, 0]) * n[0, 0]).sum() > 0
    if not inward:
        p, n = p[:, ::-1], n[:, ::-1]
    wall = Piece(p.reshape(-1, 3).astype("f4"), n.reshape(-1, 3).astype("f4"), np.zeros((99, 2), "f4"), faces, width=33)
    floor = quad((-1.6, 0, 1.6), [3.2, 0, 0], [0, 0, -3.2])
    roof = [quad((-1.6, 3, z), [3.2, 0, 0], [0, 0, 1.1]) for z in (-1.6, 0.5)]
    pipe = tube([[0.8, 0, 0.8], [0.8, 1, 0.8], [0.5, 1.4, 0.8]], 0.05)
    scene = patches(([wall, floor, *roof, *pipe], "grey", "Tower", False))
    made, (kept, _, pairs) = light(scene, draft=False)
    values, good, starts, shapes = kept["web"]
    drum = values[starts[0] : starts[1]].reshape(*shapes[0], -1)[..., atlas.SKY]
    assert good[starts[0] : starts[1]].mean() > 0.9
    assert abs(drum[:, 0] - drum[:, -1]).max() < 1e-4, "The drum's own seam"
    assert any(a == b == 0 for a, _, _, b, _, _ in pairs)
    near(at(made, 1, [[0, 0, 0.9]])[0, 3], at(made, 1, [[0, 0, -0.9]])[0, 3], 0.05, "Both sides of the hole")
    return light(scene)[0], scene


def roof():
    """A thin black board over the ground takes its exact share of a white sky."""
    side = 0.5
    share = 4 / np.pi * side / np.hypot(1, side) * np.arctan(side / np.hypot(1, side))
    ground = [quad((-1, 0, 1), [2, 0, 0], [0, 0, -2])]
    board = box((-0.5, 1, -0.5), (0.5, 1.004, 0.5))
    for group, moving, want in (("Room", False, 1 - share), ("static", True, 1.0)):
        # The name of a moving group must not matter, not even this one.
        made, _ = light(patches((ground, "black", "Room", False), (board, "black", group, moving)), sky=fog)
        near(at(made, 0, [[0, 0, 0]])[0, 3], want, 0.02, f"Under a board, moving: {moving}")


def beam():
    """A lamp too narrow for the coarse samples is found all the same."""
    ground = patches(([quad((0, 0, 1), [1, 0, 0], [0, 0, -1])], "grey", "Room", False))
    for place in ([0.5078, 0.18, 0.5078], [0.313, 0.23, 0.707]):
        kept = [light(ground, spots=[place], spot=dict(SPOT, angle=5.0), adaptive=a)[1][0]["web"][0][:, atlas.POOL] for a in (True, False)]
        assert kept[1].max() > 1, "The lamp shines"
        near(kept[0].max(), kept[1].max(), 0.01, "A narrow beam")
    # Nor may it hide between the samples of a grid that widens, or on a steep board.
    p = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 1], [1, 0, 2.0]], "f4")
    fanned = Piece(p, np.tile([0, 1, 0], (4, 1)).astype("f4"), p[:, :2], np.array([1, 0, 2, 3, 1, 2]), width=2)
    for piece, place in ((fanned, [0.17032968, 0.101, 0.16015625]), (quad((0, 0, 0), [0, 0, 1], [1, 0.04, 0]), [0.5078, 0.2, 0.5078]),
                         (quad((0, 0, 1), [1, 0, 0], [0, 1, -0.04]), [0.5078, 1.1, 0.98])):  # fmt: skip
        scene = patches(([piece], "grey", "Room", False))
        kept = [light(scene, spots=[place], spot=dict(SPOT, angle=5.0), draft=False, adaptive=a)[1][0]["native"][0][:, atlas.POOL]
                for a in (True, False)]  # fmt: skip
        assert kept[1].max() > 1, "The lamp shines"
        near(kept[0].max(), kept[1].max(), 0.01, "A narrow beam")
    made, _ = light(patches(([quad((0, 0, 3), [3, 0, 0], [0, 0, -3])], "grey", "Room", False)), sky=fog)
    assert made.facts["traced"] < 0.5 * made.facts["texels"], "Plain floors take few samples"


def lids():
    """A lid so small that all its samples lie beside the rim gets its light, unless it is covered."""
    for radius, draft in ((0.004, False), (0.024, True)):
        lid = patches(([cap(radius, 0.15)], "grey", "Pin", False))
        _, (made, _, _) = light(lid, draft=draft, structure=[False], sky=fog, spots=[[0, 0.58, 0]])
        for values, *_ in made.values():
            assert len(values) <= 4, "Too large to miss the lid"
            near(values[:, atlas.SKY], 1, 0.01, "On a small lid")
            near(values[:, atlas.POOL], 1 / 0.4**2, 0.03, "Its lamp")
        _, (made, _, _) = light(lid + patches((box((-1, 0, -1), (1, 1, 1)), "grey", "Block", False)), draft=draft, structure=[False] * 7, sky=fog)
        assert all(not good[: starts[1]].any() for _, good, starts, _ in made.values()), "A covered lid counted as measured"


def coloured_lamp():
    """The pages of a closed red room hold as much bounce as they must."""
    scene = [Patch(q, "Room", "half", False) for q in room(False)]
    made, _ = lightmap(scene, [True] * 6, [True] * 6, dict(half=[0.5, 0.05, 0.05]), spots=[[1.5, 2.43, 1.5]], draft=True, tiers=DRAFT, say=lambda _: None)
    k = (np.arange(40) + 0.5) / 40
    x, y = (v.ravel()[:, None] for v in np.meshgrid(k, k))
    pool = bounced = 0
    for c in made.charts:
        a, b, d, _ = c.uv("web", 1024).astype("f8")
        got = made.read(c.page, a + (b - a) * x + (d - a) * y, "web")
        area = c.patch.size.prod()
        pool, bounced = pool + area * got[:, 5].mean(), bounced + area * (got[:, :3] * got[:, 4:5]).mean(0)
    near(bounced[0] / pool, 1, 0.08, "Red that bounces")
    near(bounced[1] / pool, 0.05 / 0.95, 0.12, "Green that bounces")


def uneven():
    """Two floors whose corners lie unevenly meet at the same places, whichever way their rows run."""
    for back in (False, True):
        uneven_floors(back)


def uneven_floors(back):
    def grid(x, zs, back=False):
        if back:
            p = np.array([[a, 0, z] for zz in list(zip(*zs))[::-1] for a, z in zip(x, zz)], "f4")
            return Piece(p, np.tile([0, 1, 0], (6, 1)).astype("f4"), np.zeros((6, 2), "f4"), np.array([0, 1, 2, 1, 3, 2, 2, 3, 4, 3, 5, 4]), width=2)
        p = np.array([[a, 0, z] for zz in zip(*zs) for a, z in zip(x, zz)], "f4")
        return Piece(p, np.tile([0, 1, 0], (6, 1)).astype("f4"), np.zeros((6, 2), "f4"), np.array([1, 0, 2, 3, 1, 2, 3, 2, 4, 5, 3, 4]), width=2)

    parts = [grid((-1, 0), ([0, 0.8, 1], [0, 0.2, 1])), grid((0, 1), ([0, 0.2, 1], [0, 0.2, 1]), back)]
    scene = patches((parts, "grey", "Room", False))
    _, (made, _, pairs) = light(scene, spots=[[0, 0.43, 0.2]])
    assert len(pairs) == 1
    values, _, starts, shapes = made["web"]
    i, side, k, j, other, l = pairs[0]
    places = []
    for chart, end, run in ((i, side, k), (j, other, l)):
        q, run = scene[chart], np.asarray(run)
        s, t = {0: (run, 0), 1: (run, 1), 2: (0, run), 3: (1, run)}[end]
        places.append(q.at(s * q.size[0] + 0 * run, t * q.size[1] + 0 * run)[0])
    assert abs(places[0] - places[1]).max() < 1e-5, ("Knots lie apart", *places)
    lines = []
    for chart, end, run in ((i, side, k), (j, other, l)):
        line = values[starts[chart] + atlas.side_index(shapes[chart], end), atlas.POOL]
        lines.append(np.interp(np.interp([0.1, 0.2, 0.35, 0.5, 0.7, 0.9], np.linspace(0, 1, len(run)) if len(run) == 2 else [0, 0.2, 1], run),
                               np.linspace(0, 1, len(line)), line))  # fmt: skip
    near(lines[0], lines[1], 0.05, "The same place on both sides")
    d = np.hypot(0.4, 0.3)
    fall = (1 - (d / SPOT["range"]) ** 4) ** 2 / d**2 * (1 - (1 - 0.4 / d) / (1 - np.cos(np.radians(SPOT["angle"]))))
    near(lines[0][3], fall * 0.4 / d, 0.05, "And the lamp's own light there")


def boxes():
    """Reflection boxes know those of their own room that they touch, the longest joint first."""
    probe = lambda x, z, w, d: dict(pos=[x + w / 2, 1.3, z + d / 2], size=[w, 2.6, d])  # noqa: E731
    flat = [probe(0, 0, 4, 3), probe(0, 3, 2, 3), probe(4, 0, 2, 3), probe(2, 3, 2, 3)]
    neighbours(flat, ["living", "living", "bath", "living"])
    assert [p.get("beside") for p in flat] == [[1, 3], [3, 0], None, [1, 0]], flat
    hall = [probe(0, 0, 9, 3), *(probe(2 * k, 3, 1 + 0.2 * k, 2) for k in range(4)), probe(9, 3, 2, 2)]
    neighbours(hall, ["hall"] * 6)
    assert hall[0]["beside"] == [4, 3, 2] and hall[1]["beside"] == [0], "No more than three, and a corner is no joint"
    assert "beside" not in hall[5]


def openness():
    """Alpha tells how near things stand."""
    scene = patches(([quad((0, 0, 3), [3, 0, 0], [0, 0, -3])], "grey", "Room", False), (box((1, 0, 1), (2, 1, 2)), "grey", "Room", False))
    made, _ = light(scene)
    c = made.charts[0]
    size = made.tiers["web"]["size"]
    (x, y), (w, h) = c.rect["web"], c.web
    alpha = made.pages["web"][0]["light"][y : y + h, x : x + w, 3] / 255
    assert size == 1024 and alpha[1, 1] > 0.98 and alpha[h // 2, int(w * 0.31)] < 0.8, (alpha[1, 1], alpha[h // 2, int(w * 0.31)])


def refused():
    """What would bake to a wrong light says why instead."""
    good = quad((0, 0, 1), [1, 0, 0], [0, 0, -1])
    p, n, uv, i = good

    def bad(why, **change):
        parts = dict(p=p, n=n, i=i, width=2) | change
        piece = Piece(parts["p"], parts["n"], uv, parts["i"], width=parts["width"])
        expect(why, lambda: Patch(piece, "Room", "grey"))

    def expect(why, act):
        try:
            act()
        except ValueError as problem:
            assert why in str(problem), (why, str(problem))
        else:
            raise AssertionError(f"Accepted: {why}")

    bad("length one", n=n * 0)
    bad("not a number", p=p * np.nan)
    bad("origin", p=p + 200000)
    bad("origin", p=p + np.array([1500, 0, 1500], "f4"))
    bad("does not fit", i=np.array([0, 1, 2, 1, 3, -2]))
    bad("not those of a grid", i=np.array([0, 1, 3, 0, 3, 2]))
    bad("no grid", width=3)
    bad("not those of a fan", width=0)
    Patch(Piece(p, n, uv, i.reshape(-1, 3), width=2), "Room", "grey")
    # The same triangles in another order are the same piece.
    lid = cap(0.1, 0)
    for faces in (lid[3].reshape(-1, 3)[:, [2, 0, 1]], lid[3].reshape(-1, 3)[::-1]):
        Patch(Piece(*lid[:3], faces.ravel(), width=0), "Room", "grey")
    expect("not those of a fan", lambda: Patch(Piece(*lid[:3], lid[3][3:], width=0), "Room", "grey"))
    one = patches(([good], "grey", "Room", False))
    whole = dict(web=dict(size=256, gutter=2))
    for why, options in (
        ("as many", dict(lit_=[True, True])), ("rho of grey", dict(rho={})), ("rho of grey", dict(rho=dict(grey=[2, 0, 0]))),
        ("tier web alone", dict(draft=True, tiers=SMALL)), ("web and native", dict(tiers=whole)),
        ("gutter", dict(draft=True, tiers=dict(web=dict(size=256, gutter=0)))), ("even size", dict(draft=True, tiers=dict(web=dict(size=255, gutter=2)))),
        ("angle", dict(spot=dict(SPOT, angle=4.999))), ("angle", dict(spot=dict(SPOT, range=np.inf))), ("three finite", dict(spots=[[0, 1]])),
        ("facing", dict(strips=[{"from": [0, 1, 0], "to": [1, 1, 0], "facing": [0, 0, 0], "reach": 1, "power": 1}])),
        ("power", dict(strips=[{"from": [0, 1, 0], "to": [1, 1, 0], "facing": [0, -1, 0], "reach": 1, "power": np.nan}])),
        ("hue", dict(strips=[{"from": [0, 1, 0], "to": [1, 1, 0], "facing": [0, -1, 0], "reach": 1, "power": 1, "hue": [0, 0, 0]}])),
        ("hue", dict(strips=[{"from": [0, 1, 0], "to": [1, 1, 0], "facing": [0, -1, 0], "reach": 1, "power": 1, "hue": [1, -1, 1]}])),
        ("knee", dict(knee={atlas.LAMP: (1.5, 0.6)})),
    ):  # fmt: skip
        settings = dict(lit_=[True], structure=[True], rho=WHITE, say=lambda _: None) | options
        expect(why, lambda settings=settings: lightmap(one, **settings))


def readme():
    """The example in the README runs as it stands."""
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    code = (root / "tools/roomlight/README.md").read_text().split("```python\n")[1].split("```")[0]
    with tempfile.TemporaryDirectory() as folder:
        found = dict(pieces=[quad((0, 0, 1), [1, 0, 0], [0, 0, -1])], folder=Path(folder))
        exec(code, found)
        assert (Path(folder) / "light0.png").exists() and len(found["uv2"]) == 1


def atlas_rules():
    rng = np.random.default_rng(3)
    sizes = [(3, 2.8), (1, 0.4), (0.02, 2), (4, 0.1), *(rng.random((60, 2)) ** 2 * 2 + 0.05)]
    found = patches(*(([quad((5 * k, 0, 0), [w, 0, 0], [0, h, 0])], "grey", f"g{k}", False) for k, (w, h) in enumerate(sizes)))
    charts = [atlas.Chart(q, True) for q in found]
    atlas.arrange(charts, atlas.TIERS)
    for tier, spec in atlas.TIERS.items():
        used = np.zeros((spec["size"],) * 2, int)
        for c in charts:
            (x, y), (w, h), g = c.rect[tier], c.samples(tier), spec["gutter"]
            assert min(x, y) >= g
            used[y - g : y + h + g, x - g : x + w + g] += 1
            uv = c.uv(tier, spec["size"]) * spec["size"] - 0.5 - [x, y]
            assert abs(uv - [[0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1]]).max() < 1e-3, "Corners lie on texel centres"
        assert used.max() == 1, "Charts overlap"
    assert all(b == 2 * a - 1 for c in charts for a, b in zip(c.web, c.fine)), "Every second native texel is a web texel"
    try:
        big = patches(([quad((0, 0, 0), [400, 0, 0], [0, 100, 0])], "grey", "Big", False))
        atlas.arrange([atlas.Chart(big[0], True)], dict(web=dict(size=256, gutter=2)), fine=False)
    except ValueError as problem:
        assert "does not fit" in str(problem)
    else:
        raise AssertionError("A field fitted on a stamp")
    # The web tier is a quarter, a half and a quarter of the native texels around it.
    spike = np.zeros((1, 9, 1))
    spike[0, 4] = 1
    assert np.allclose(atlas.halve(spike, 5, 1)[0, :, 0], [0, 0, 0.5, 0, 0]) and np.allclose(atlas.halve(np.roll(spike, 1, 1), 5, 1)[0, :, 0], [0, 0, 0.25, 0.25, 0])
    small = np.arange(6.0).reshape(2, 3, 1)
    wide = atlas.pad(small, 2, (8, 6))[..., 0]
    assert wide.shape == (6, 8) and (wide[:3, :3] == 0).all() and (wide[3:, 4:] == 5).all(), "The rim is repeated around"
    values = rng.random((4000, 7)).astype("f4") * np.array([1, 1, 1, 1.4, 1, 9, 1], "f4")
    scale = atlas.scales(values)
    back = atlas.decode(atlas.encode(values, scale), np.zeros((4000, 3), "u1"), scale)
    assert abs(np.sqrt(back[:, 3:6] / scale) - np.sqrt(values[:, 3:6] / scale)).max() < 0.51 / 255
    for spoil in (np.nan, np.inf, 99.0, -1.0):
        wrong = values.copy()
        wrong[7, 4] = spoil
        try:
            atlas.encode(wrong, scale)
        except ValueError:
            continue
        raise AssertionError(f"{spoil} was encoded")
    # A face may only be dropped if nobody can ever see it.
    proof = Hidden([((0, 0, -1), (1, 1, 0), None)], [((-2, 0, 0.5), (2, 2, 2))])
    face = quad((0.2, 0.2, 0), [0.5, 0, 0], [0, 0.5, 0])
    p, n = np.array(face[0], float), np.array(face[1], float)
    assert proof.buried(p - [0, 0, 0.5], n, None) and not proof.buried(p, n, None)
    assert not proof.buried(p + [0.6, 0, -0.5], n, None), "Half covered is not covered"
    assert proof.behind(p, -n) and not proof.behind(p, n)
    bent = p.copy()
    bent[3, 2] = -1
    assert not proof.behind(bent, -n), "A bent face shows its side"


def joints():
    """A wall in three pieces beside a door shows no step where they meet."""
    walls = [quad((0, 0, 0), [1, 0, 0], [0, 2.4, 0]), quad((1, 0, 0), [1, 0, 0], [0, 1, 0]), quad((1, 1, 0), [1, 0, 0], [0, 1.4, 0])]
    floor = quad((0, 0, 3), [3, 0, 0], [0, 0, -3])
    made, (kept, _, pairs) = light(patches(([*walls, floor], "grey", "Room", False)))
    flat = [p for p in pairs if 3 not in (p[0], p[3])]
    assert len(flat) == 3
    left, right = at(made, 0, [[1, 0.6, 0], [1, 1.8, 0]])[:, 3], [at(made, k, [[1, y, 0]])[0, 3] for k, y in ((1, 0.6), (2, 1.8))]
    near(left, right, 0.02, "Across a joint")


def again(made, scene):
    second, _ = light(scene)
    for tier in made.pages:
        for one, two in zip(made.pages[tier], second.pages[tier]):
            assert (one["light"] == two["light"]).all() and (one["tint"] == two["tint"]).all(), "The same room, other light"


def give(work):
    """A lit corner for Godot: corners, UV2, and what some of them must read."""
    scene = patches((room(), "grey", "Room", False), (box((1, 0, 1), (1.6, 0.8, 1.6)), "red", "Room", False))
    made, _ = light(scene, draft=False, spots=[[1.5, 2.43, 1.5]])
    made.save(work / "roomlight", "web")
    faces = []
    for q in scene:
        uv = made.uv("web", q.piece)
        middle = uv.mean(0, keepdims=True)
        faces.append(dict(finish=q.finish, p=np.round(q.p, 6).ravel().tolist(), n=q.n.ravel().tolist(), uv2=uv.astype(float).ravel().tolist(),
                          i=q.faces.ravel().tolist(), middle=made.read(0, middle, "web")[0].astype(float).tolist()))  # fmt: skip
    (work / "roomlight.json").write_text(json.dumps(dict(made.public(), colours=WHITE, faces=faces)))


def round_tower():
    again(*tower())


def stop(*_):
    for child in multiprocessing.active_children():
        child.kill()
    os._exit(1)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    work = Path(sys.argv[1])
    checks = (give, window, round_tower, open_ground, white_in_fog, lamp, cove, glare, bounce, moving, joints, roof, beam, lids, coloured_lamp, uneven, openness, boxes, refused, readme,
              atlas_rules)  # fmt: skip
    with ProcessPoolExecutor(3) as pool:
        for job in [pool.submit(check, *([work] if check is give else [])) for check in checks]:
            job.result()
    print("PASS room light: sky, window, lamps, a coloured cove, glare, what check finds, roof, bounce, moving parts, joints, a round tower, what is refused")
