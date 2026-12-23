"""Baked room light against cases whose answer is known without a computer.

python3 tests/roomlight.py WORK     writes WORK/roomlight.json and its pages for the Godot test
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from roomlight import SPOT, Hidden, Patch, atlas, bake, lightmap  # noqa: E402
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


def light(found, draft=True, **options):
    options.setdefault("tiers", DRAFT if draft else SMALL)
    return lightmap(found, [True] * len(found), [q.flat for q in found], WHITE, draft=draft, say=lambda _: None, **options)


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
    near(at(made, 0, [[1.5, 0, 1.5]])[0, :3], [0.4, 0.7, 1], 0.02, "The colour of the sky")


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


if __name__ == "__main__":
    work = Path(sys.argv[1])
    checks = (give, window, round_tower, open_ground, white_in_fog, lamp, bounce, moving, joints, atlas_rules)
    with ProcessPoolExecutor(3) as pool:
        for job in [pool.submit(check, *([work] if check is give else [])) for check in checks]:
            job.result()
    print("PASS room light: sky, window, lamp, bounce, moving parts, joints, a round tower")
