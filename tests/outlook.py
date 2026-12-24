"""tools/outlook on invented places: what is drawn, in what order it lies, what one sees of it from other eyes, and what a plan may say.

python3 tests/outlook.py WORK     leaves WORK/outlook/ with the views for tests/anka_outlook.gd and tests/anka_outlook_views.gd
"""

import copy
import json
import random
import re
import sys
from math import atan2, degrees
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from outlook_places import BRICK, DENSE, HIGH, TALL, rect  # noqa: E402

from tools.outlook import atlas, build, check, nearby, outlook, pictures, plan as plans, save, town  # noqa: E402

near = lambda a, b, by, what="": np.testing.assert_allclose(a, b, atol=by, rtol=0, err_msg=what)  # noqa: E731


def refused(call, *words):
    try:
        call()
    except ValueError as problem:
        for word in words:
            assert word in str(problem), f"{word!r} is not in {problem}"
        return
    raise AssertionError(f"accepted, where {words} is wrong")


# ---------- measuring neighbours in photographs ----------

SIZE = (672, 504)
EYE, TARGET, FOV = [4.0, 1.5, 5.0], [3.2, 1.4, 1.0], 86.0


def mark(point, camera):
    """Where a point of the world stands in the picture, as shares of its width and height."""
    d = np.array(point, float) - camera.eye
    z = d @ camera.forward
    return [0.5 + (d @ camera.side) / z / camera.wide / 2, 0.5 - (d @ camera.up) / z / camera.tall / 2]


def tower(camera, front=-30.0, storey=3.1, spread=(-14, 6), **more):
    runs = [{"photo": "a", "from": mark([x, 0, front], camera), "to": mark([x, 4 * storey, front], camera), "storeys": 4} for x in spread]
    return dict(name="tower", runs=runs, **more)


def measuring():
    camera = nearby.Camera(EYE, TARGET, FOV, SIZE)
    poses = [["a", EYE, TARGET, FOV], ["unused", EYE, TARGET, FOV]]
    run = lambda *buildings, **more: nearby.run(dict(buildings=list(buildings), **more), poses, {"a": SIZE}, 50)  # noqa: E731
    # A storey tells the distance.
    ends = dict(low=dict(photo="a", at=mark([-20, 3, -30], camera)), high=dict(photo="a", at=mark([9, 3, -30], camera)), top=dict(photo="a", at=mark([0, 22, -30], camera)))
    anchor, (box,), (line,) = run(tower(camera, face=1, **ends))
    assert anchor == EYE and line["guessed"] == [] and box["face"] == 1
    near(line["distance_m"], 35, 0.4)
    near(box["z"][1], -35, 0.4)
    near(box["x"], [-24, 5], 0.2)
    near(box["y"], [-51.5, 20.5], 0.2)
    # A guess is called one.
    _, (box,), (line,) = run(tower(camera))
    assert len(line["guessed"]) == 3 and box["x"][0] < -14 - 4 - 10 and box["x"][1] > 6 - 4 + 10
    # The storey sets the scale.
    one, two = (run(tower(camera), storey_m=s)[2][0]["distance_m"] for s in (3.1, 3.41))
    near(two / one, 1.1, 0.005)
    # A front that stands askew is mentioned.
    runs = [{"photo": "a", "from": mark([x, 0, z], camera), "to": mark([x, 12.4, z], camera), "storeys": 4} for x, z in ((-14, -20), (-2, -35))]
    assert degrees(atan2(15, 12)) > nearby.SKEW and "askew" in " ".join(run(dict(name="tower", runs=runs))[2][0]["guessed"])
    # Bad marks are refused.
    slanted, flat, lost = tower(camera), tower(camera), tower(camera)
    slanted["runs"][0]["to"] = mark([4, 12.4, -30], camera)
    flat["runs"][0]["to"] = flat["runs"][0]["from"]
    lost["runs"][0]["photo"] = "b"
    lost["runs"].reverse()
    for wrong, words in ((slanted, "straight up"), (flat, "coincide"), (lost, "no pose")):
        refused(lambda: run(wrong), words)  # noqa: B023
    # A court on the ground, for which the camera must look down. One of the wrong size says which height would be right.
    eye, target = [4.0, 1.5, 5.0], [0.0, -20.0, -30.0]
    camera = nearby.Camera(eye, target, 60, SIZE)
    court = [(-20, -60), (-1.7, -60), (-1.7, -23.4), (-20, -23.4)]
    marks = dict(ground=[dict(kind="court", photo="a", at=[mark([x, -40, z], camera) for x, z in court])])
    down = lambda drop: nearby.ground(marks, [["a", eye, target, 60]], {"a": SIZE}, drop, eye)  # noqa: E731
    (item,), (line,) = down(40)
    near(np.array(item["corners"]) + [4, 5], court, 0.1)
    assert line["guessed"] == [] and "the floor 40 m" in down(60)[1][0]["guessed"][0]
    marks["ground"][0]["at"][0] = [0.5, -0.2]
    refused(lambda: down(40), "below the horizon")
    try:
        from tools.vehicles.photos import Camera
    except ImportError:
        print("SKIP cameras solved elsewhere: scipy is not installed")
        return
    # A camera that the shared tools solved: the same one, then the lens bent and the marks with it.
    solved = Camera.rough(eye, target, SIZE[1] / 2 / camera.tall, SIZE)
    for bend in (0, -0.08):
        solved.c[7] = bend
        marks["ground"][0]["at"] = [(solved.project([[x, -40, z]])[0][0] / SIZE).tolist() for x, z in court]
        (item,), _ = nearby.ground(marks, dict(a=nearby.Camera.of(solved)), None, 40, eye)
        near(np.array(item["corners"]) + [4, 5], court, 0.1)


# ---------- what is drawn ----------


class Draw:
    """Notes what is drawn instead of drawing it."""

    def __init__(self):
        self.all = []

    def grid(self, group, p, uv, toward, normal=None, pull=True):
        self.all.append((np.asarray(p, float), uv, group))

    def quad(self, group, p, box, toward, normal=None, pull=True):
        self.grid(group, np.asarray(p, float).reshape(2, 2, 3), None, toward, normal, pull)


def lay(country=False, height=50, **spec):
    draw = Draw()
    town.lay(draw, spec, lambda name, *box: (0, 0, 1, 1), "near", -height, lambda p: np.asarray(p)[:, 1] < 0, town.rectangle((-5, 5), (0, 12)), country)
    return draw.all


points = lambda drawn: [p.reshape(-1, 3) for p, *_ in drawn]  # noqa: E731


def grounds():
    # Houses keep clear of what is known.
    court, box = rect(-40, -110, -20, -74), dict(x=[10, 40], z=[-90, -60], y=[-50, 30])
    drawn = [p for p in points(lay(land="city", boxes=[box], ground=[dict(kind="court", corners=court)])) if p[:, 1].max() > -48]
    middles = np.array([p.mean(0)[[0, 2]] for p in drawn])
    assert len(drawn) > 500 and np.linalg.norm(middles, axis=1).min() > 14 and middles[:, 1].max() < 8
    for shape in (court, rect(10, -90, 40, -60)):
        assert not town.within(middles, np.array(shape, float)).any()
    # A road has cars, and may stand on piers.
    road = [[-30, -150], [70, -150], [70, -136], [-30, -136]]
    cars = [p for p in points(lay(ground=[dict(kind="road", corners=road)])) if p[:, 1].min() > -49.95 and np.ptp(p[:, 0]) < 13]
    assert len(cars) > 4
    for p in cars:
        assert town.within(p[:, [0, 2]], np.array(road, float) * [1.02, 1]).all(), p
    # Each keeps to the side that the place drives on.
    for side, sign in (("right", 1), ("left", -1)):
        tops = [p for p in points(lay(ground=[dict(kind="road", corners=road)], local=dict(drives=side))) if len(p) == 4 and np.ptp(p[:, 1]) == 0 and p[0, 1] > -49]
        ahead = np.array([p[1] - p[0] for p in tops])
        beside = np.array([p.mean(0)[2] + 143 for p in tops])
        assert len(tops) > 4 and (beside * ahead[:, 0] * sign > 0).all() and len(set(np.sign(ahead[:, 0]))) == 2, side
    high = np.concatenate(points(lay(ground=[dict(kind="road", corners=road, height=9)])))[:, 1]
    assert high.min() < -49.9, "piers reach the ground"
    near(high.max(), -50 + 9 + 1.45, 1.7)
    # A yard is full of vehicles inside its fence.
    drawn = points(lay(ground=[dict(kind="yard", corners=rect(-60, -140, 0, -80))]))
    parked = [p for p in drawn if np.ptp(p[:, 0]) < 12 and np.ptp(p[:, 2]) < 12 and p[:, 1].max() > -49]
    assert len(parked) > 60 and np.concatenate(parked)[:, 0].min() > -66
    # The same town each time, and nothing that nobody asked for.
    one, two = (points(lay(land="city")) for _ in range(2))
    assert len(one) == len(two) and all(np.array_equal(a, b) for a, b in zip(one, two))
    standing = lambda *corners, kind: [p for p in points(lay(ground=[dict(kind=kind, corners=corners)])) if p[:, 1].max() > -48]  # noqa: E731
    assert lay() == [] and not standing([0, -20], [30, -20], [30, -90], kind="water") and standing([0, -20], [40, -20], [40, -90], kind="trees")
    # Pitches turn with their longer side, whichever that is.
    for kind in ("pitch", "basketball"):
        for corners in ([[0, -20], [40, -20], [40, -42], [0, -42]], [[0, -20], [22, -20], [22, -60], [0, -60]]):
            ((p, uv, _),) = lay(ground=[dict(kind=kind, corners=corners)])
            near(np.linalg.norm(p[0, -1] - p[0, 0]), 40, 1e-6)
            assert uv[0, -1, 0] - uv[0, 0, 0] == 1
    # From a low floor one sees under the trees, and there they have trunks.
    grove = dict(kind="trees", corners=rect(-40, -80, 40, -30))
    low, high = (min(p[:, 1].min() for p in points(lay(height=h, ground=[grove]))[1:]) + h for h in (6, 50))
    assert low < 0.01 and 0.1 < high < 3, (low, high)
    # What lies on the ground is there before the things that are laid on it.
    order = [uv for _, uv, group in lay(True, ground=[dict(kind="lawn", corners=rect(-40, -80, 40, -30)), grove]) if group == "ground"]
    assert len(order) > 11 and all(uv is None for uv in order[-11:-2]), "land, then the floor, then the patches"
    # The land reaches the hills, behind whatever stands on it, and is level almost to the horizon.
    drawn = lay(country=True)
    land = np.concatenate([p.reshape(-1, 3) for p, _, group in drawn if group == "ground" and p.size > 12])
    flat = np.hypot(land[:, 0], land[:, 2])
    assert flat.max() < town.BEHIND + 1e-6 and (land[flat > 1, 1] / flat[flat > 1]).max() > -50 / 2800
    rows = [p.reshape(-1, 3) for p, _, group in drawn if group == "near"]
    assert len(rows) > 60 and max(np.hypot(*build.nearer(p)[:, [0, 2]].T).max() for p in rows) < town.BEHIND - 8
    away = np.array([town.BEHIND + 1, 300, 1000, 3000.0])
    p = town.beyond(np.stack([away, -0 * away - 50, 0 * away], -1))
    np.testing.assert_allclose(p[:, 1] / p[:, 0], -50 / away)


def neighbours():
    def draw(**more):
        out = build.Planes([0, 0, 0], atlas.regions({}))
        quads = []
        out.quad = lambda group, corners, box, toward, normal=None, pull=True: quads.append((np.array(corners, float).reshape(4, 3), box, normal)) if group == "near" else None
        box = dict(x=[-60, -20], z=[-80, -60], y=[-60, -20], face=0) | more
        build.massing(out, dict(boxes=[box], faces=[dict(BRICK, storey_m=4)]), 50)
        return [p for p, *_ in quads]

    flat = draw()
    all_ = np.concatenate(flat)
    near([all_[:, 1].min(), all_[:, 1].max()], [-50, -20 + 2.6], 1e-6, "no foot below the ground, and a stair head")
    assert any(np.ptp(p[:, 1]) == 0 and abs(p[0, 1] + 20) < 1e-9 for p in flat), "a roof"
    # 30 metres are eight storeys of 4: two whole pictures, one after the other.
    assert len({round(p[:, 1].min(), 3) for p in flat if abs(np.ptp(p[:, 1]) - 15) < 1e-6}) == 2
    assert not any(np.ptp(p[:, 1]) == 0 for p in draw(y=[-50, 60])), "nobody sees the roof of a tower"
    for ridges in (1, 3):
        top = np.concatenate(draw(roof=dict(rise=5, ridges=ridges)))
        top = top[top[:, 1] > -15.01]
        near(top[:, 1].max(), -15, 1e-6)
        assert len({round(v, 3) for v in top[:, 2 if ridges == 1 else 0]}) == ridges
    # Far neighbours stay in order, in their direction, before the far ground.
    away = np.array([20, 109, 111, 150, 300, 900.0])
    p = build.nearer(np.stack([away * 0.6, away * 0.1, -away * 0.8], 1))
    far = np.linalg.norm(p[:, [0, 2]], axis=1)
    assert (np.diff(far) > 0).all() and far[-1] < 136.1
    near(p[:, 0] / p[:, 2], -0.75, 1e-9)
    near(p[:, 1] / far, 0.1, 1e-9)
    near(far[:2], away[:2], 1e-9)


def painted():
    """Faces, land and what is local change their own parts of the atlas, and nothing else."""
    plain, dressed = pictures.illustration({}), pictures.illustration(dict(faces=[BRICK]))
    city = pictures.illustration(dict(faces=[BRICK], land="city"))
    assert np.array_equal(city, pictures.illustration(dict(faces=[BRICK], land="city"))), "drawn the same each time"
    part = lambda im, at: im[at[1] : at[1] + at[3], at[0] : at[0] + at[2]]  # noqa: E731
    for name, at in atlas.REGIONS.items():
        assert np.array_equal(part(plain, at), part(dressed, at)) == (name != "wing0"), name
        assert np.array_equal(part(dressed, at), part(city, at)) == (name in ("wing0", "wing1")), name
    many = pictures.illustration(dict(faces=[BRICK] * 3, land="city"))
    assert (plain.shape[0], city.shape[0], many.shape[0]) == (1536, 1536, 2048)
    assert np.array_equal(many[1536:], city[1024:]), "what lies on the ground looks the same in any atlas"
    r, g, b = np.median(part(dressed, atlas.REGIONS["wing0"])[:256, :, :3].reshape(-1, 3), 0)
    assert r > b + 40, "bricks are red"
    at, _ = atlas.regions({})
    changed = pictures.illustration(dict(local=dict(tiles=[0.1, 0.1, 0.12], cars=[[0.9, 0.9, 0.9, 1]])))
    assert {name for name in at if not np.array_equal(part(plain, at[name]), part(changed, at[name]))} == {"roof5", *(f"car{i}" for i in range(5))}
    inside = {name: atlas.inner(at[name]) for name in at}
    boxes = [np.array([x, y, x + w, y + h]) for x, y, w, h in at.values()]
    for i, a in enumerate(boxes):
        assert (a >= 0).all() and a[2] <= 2048 and a[3] <= 1536 and all((np.minimum(a[2:], b[2:]) <= np.maximum(a[:2], b[:2])).any() for b in boxes[:i])
    assert len(inside) == len(at)


# ---------- what one sees ----------

SHADER = (ROOT / "addons/anka_world/outlook/outlook_near.gdshaderinc").read_text()


def displaced(p, eye, about):
    """Points where outlook_near.gdshaderinc puts them for an eye, both measured from the anchor."""
    r, close, room = np.hypot(p[:, 0], p[:, 2]), about["close"], about["room"]
    lying = about["drop"] * r / np.maximum(-p[:, 1], 0.01)
    standing = np.where(r < close, r, close - 160 * np.log(np.maximum(1 - (r - close) / room, 0.002)))
    truly = np.where(r > close + room + 0.1, lying, np.where(r < close, r, np.minimum(lying, standing)))
    return p + np.asarray(eye) * (1 - np.minimum(1, r / np.maximum(truly, 1e-9)))[:, None]


def triangles(view, eye, group):
    """Corners of all triangles of a group for an eye, and which piece each belongs to."""
    anchor, out, who = np.array(view.about["anchor"]), [], []
    for k, (p, _, _, i) in enumerate(view.parts[group]):
        out.append(displaced(p.astype(float) - anchor, eye, view.about)[i.reshape(-1, 3)])
        who.append(np.full(len(out[-1]), k))
    return np.concatenate(out), np.concatenate(who)


def first(corners, who, eye, ways, last=False):
    """The piece that each ray from an eye meets first, or -1, and how far off. ``last`` asks for the one that was made last."""
    a, b, c = (corners[:, k] - eye for k in range(3))
    hit, far = np.full(len(ways), -1), np.full(len(ways), np.inf)
    # Volumes of the three tetrahedra between a ray and the edges have one sign where it passes inside.
    e, f, g, n = np.cross(a, b), np.cross(b, c), np.cross(c, a), np.cross(b - a, c - a)
    for i, d in enumerate(ways):
        u, v, w = e @ d, f @ d, g @ d
        inside = (np.minimum(np.minimum(u, v), w) >= -1e-9) | (np.maximum(np.maximum(u, v), w) <= 1e-9)
        t = (n * a).sum(1) / np.where(abs(n @ d) < 1e-12, np.inf, n @ d)
        t = np.where(inside & (t > 1e-6), t, np.inf)
        k = np.where(np.isfinite(t), who, -1).argmax() if last else t.argmin()
        if np.isfinite(t[k]):
            hit[i], far[i] = who[k], t[k]
    return hit, far


def margin(points, corners):
    """How far points are from the outline of a patch."""
    away = []
    for a, b in zip(corners, np.roll(corners, -1, 0)):
        t = np.clip((points - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        away.append(np.linalg.norm(points - a - t[:, None] * (b - a), axis=1))
    return np.min(away, 0)


def sights():
    """The shader's own arithmetic, then rays: the parallax is the real one, patches lie in order, and no cars sink into their road."""
    for text in ("drop*r/max(-from_anchor.y,.01)", "r>close+room+.1", "min(lying,close-160.*log(max(1.-(r-close)/room,.002)))"):
        assert text in SHADER, f"displaced() no longer follows the shader: {text}"
    assert re.search(r"far - CLOSE\) / 160", (ROOT / "tools/outlook/build.py").read_text())
    r = np.random.default_rng(4)
    about = dict(close=build.CLOSE, room=build.ROOM, drop=48)
    # True places of things that stand, and of ground, seen from an eye 8 m to the side.
    true = np.stack([r.uniform(-900, 900, 4000), r.uniform(-48, 40, 4000), r.uniform(-900, 900, 4000)], 1)
    true = true[(np.hypot(true[:, 0], true[:, 2]) > 15) & (np.hypot(true[:, 0], true[:, 2]) < 900)]
    eye = np.array([8.0, 0.3, -2.0])
    norm = lambda v: v / np.linalg.norm(v, axis=1, keepdims=True)  # noqa: E731
    off = lambda drawn, real: degrees(np.arccos(np.clip((norm(drawn - eye) * norm(real - eye)).sum(1), -1, 1)).max())  # noqa: E731
    assert off(displaced(build.nearer(true), eye, about), true) < 0.02, "what stands moves as the real thing would"
    assert off(build.nearer(true), true) > 2, "and would not without the shader"
    lies = true * [1, 0, 1] - [0, 48, 0]
    assert off(displaced(town.beyond(lies), eye, about), lies) < 0.02, "so does the land"

    # Rays at every patch: the top one of those that lie there is seen, unless something stands before it.
    crossing = dict(HIGH, windows=HIGH["windows"][:1], ground=[
        dict(kind="lawn", corners=rect(-300, -330, 300, -60)), dict(kind="road", corners=rect(-420, -160, 420, -140)), dict(kind="road", corners=rect(20, -420, 40, -60)),
        dict(kind="water", corners=[[-200, -300], [-60, -310], [-90, -170], [-180, -180]]), dict(kind="paving", corners=rect(-30, -150, 60, -110))])  # fmt: skip
    crossing.pop("boxes")
    seen = 0
    for spec in (crossing, dict(crossing, height=9), dict(crossing, land="city")):
        view = outlook(spec)
        names, order = {}, []
        regions, (W, H) = atlas.regions(spec)
        for k, piece in enumerate(view.parts["ground"]):
            u, v = piece[2].mean(0) * [W, H]
            names[k] = next(name for name, (x, y, w, h) in regions.items() if x <= u < x + w and y <= v < y + h)
        flat = [np.array(item["corners"], float) for item in spec["ground"]]
        wanted = ["lawn", "lanes", "lanes", "water", "paving"]
        for eye in ([0, 0, 0], [8, 0, 0], [-8, 0.3, 1]):
            eye = np.array(eye, float)
            lying, standing = triangles(view, eye, "ground"), triangles(view, eye, "near")
            # Many where the near ground gives way to the far one.
            turn, out_to = r.uniform(-1.1, 1.1, 60), r.uniform(126, 150, 60)
            at = np.concatenate([r.uniform([-280, -320], [280, -65], (60, 2)), np.stack([out_to * np.sin(turn), -out_to * np.cos(turn)], 1)])
            top = np.array([max([i for i, c in enumerate(flat) if town.within([p], c)[0]], default=-1) for p in at])
            border = np.min([margin(at, c) for c in flat], 0)
            ways = norm(np.column_stack([at[:, 0], np.full(len(at), -spec["height"]), at[:, 1]]) - eye)
            hit, far = first(*lying, eye, ways, True)
            before = first(*standing, eye, ways)[1] < far
            for p, i, k, off_edge, hidden in zip(at, top, hit, border, before):
                if i < 0 or off_edge < 4:
                    continue
                name = names.get(k, "nothing")
                order.append(not hidden)
                assert name == wanted[i], f"{wanted[i]} at {p} from {eye}, {spec['height']} m up, lies under {name}"
        assert np.mean(order) > 0.2, "most patches are hidden"
        seen += sum(order)

    # Every car on a long road shows its sides down to the road: a ray at its middle, 0.4 m up, meets it or something that stands.
    view = outlook(dict(anchor=[0, 0, 0], height=60, windows=[dict(at=[0, 0], way=[0, -1])], ground=[dict(kind="road", corners=rect(-300, -90, 300, -76))]))
    cars = [k for k, p in enumerate(view.parts["near"]) if 1024 <= p[2][0, 1] * 1536 < 1280 and len(p[0]) == 4 and abs(p[1][0, 1]) < 0.1 and np.ptp(p[0][:, 1]) < 4]
    feet = [k for k in cars if np.hypot(*view.parts["near"][k][0].mean(0)[[0, 2]]) < 135]
    for eye in np.array([[0, 0, 0], [8, 0, 0], [-8, 0, 2]], float):
        # At a third of their height.
        low = np.array([view.parts["near"][k][0][view.parts["near"][k][0][:, 1].argsort()[[0, 1, 2]]].mean(0) for k in feet], float)
        ways = norm(displaced(low, eye, view.about) - eye)
        ground, car = first(*triangles(view, eye, "ground"), eye, ways)[1], first(*triangles(view, eye, "near"), eye, ways)[1]
        assert len(feet) > 30 and (car < ground).all(), "cars sink into their road"
    return seen, len(feet)


def rooms():
    """The two places: small enough, closed below the horizon from every window, nothing missing behind an eye 8 m aside, and turned as a whole."""
    made = {}
    for name, spec in (("high", HIGH), ("dense", DENSE), ("tall", TALL)):
        view = made[name] = outlook(spec)
        n = sum(view.triangles.values())
        assert view.about["remarks"] == [] and 10000 < n < 45000, (name, n)
        for group, pieces in view.parts.items():
            for p, nn, uv, i in pieces:
                # Wherever the eye is in the room, the skyline is behind everything.
                if group == "near":
                    assert np.hypot(*(p[:, [0, 2]] - np.array(spec["anchor"])[[0, 2]]).T).max() + 20 < build.RADIUS
                assert np.isfinite(p).all() and i.max() < len(p) and -1e-6 <= uv.min() and uv.max() <= 1 + 1e-6, (name, group)
    assert made["high"].about["invented"] == list(plans.LOCAL) and "drives" not in made["dense"].about["invented"] and "house" in made["dense"].about["invented"]
    # Turned: the same things, elsewhere. What only some windows see may differ, so this one looks everywhere.
    open_ = {k: v for k, v in HIGH.items() if k not in ("windows", "home")}
    a, b = outlook(open_), outlook(dict(open_, turn=90))
    p, q = (np.concatenate([piece[0] for piece in v.parts["near"]]) - open_["anchor"] for v in (a, b))
    near(np.stack([-p[:, 2], p[:, 1], p[:, 0]], 1)[:5000], q[:5000], 1e-3, "90 degrees to the right")
    assert len(p) > len(np.concatenate([piece[0] for piece in made["high"].parts["near"]])), "what no window sees is left out"
    # Windows stay with the room while the outside turns: what is drawn lies on their side.
    for turn in (0, 90, 200):
        view = outlook(dict(anchor=[0, 0, 0], height=40, turn=turn, windows=[dict(at=[0, 0], way=[1, 0])], land="city"))
        x = np.array([p[0][:, 0].mean() for p in view.parts["near"]])
        assert len(x) > 1000 and x.min() > -40, f"turned by {turn}, houses behind the window"
    # Cars seen from both ends of a wide room: walls that an eye may see are there.
    wide = dict(anchor=[0, 1.5, 0], height=6, home=rect(-30, 0, 30, 9), windows=[dict(at=[x, 0], way=[0, -1]) for x in (-28, 0, 28)], ground=[dict(kind="road", corners=rect(-90, -62, 90, -34))])
    parts = outlook(wide).parts["near"]
    ends = [p for p in parts if len(p[0]) == 4 and abs(abs(p[1][0, 0]) - 1) < 1e-3 and np.ptp(p[0][:, 1]) < 3.2 and np.ptp(p[0][:, 2]) > 1.5]
    away = [p for p in ends if 4 < p[0][:, 0].mean() * p[1][0, 0] < 25]
    toward = [p for p in ends if 4 < -p[0][:, 0].mean() * p[1][0, 0] < 25]
    assert len(toward) > 2 and len(away) > 2, "the ends of cars that only an eye far aside sees"
    return made


# ---------- what a plan may say ----------


def said():
    good = dict(anchor=[0, 1.5, 0], height=20)
    shown = re.search(r"```json\n(.*?)```", (ROOT / "tools/outlook/README.md").read_text(), re.S)[1]
    assert check(json.loads(shown)) == [], "the plan in the README"
    assert check(good) == [] and all(check(p) == [] for p in (HIGH, DENSE, TALL))
    box = dict(x=[10, 20], y=[-20, 5], z=[-30, -20])
    pitch = dict(kind="pitch", corners=rect(0, -60, 40, -38))
    for change, *words in (
        (dict(anchor=[0, 1.5]), "anchor", "3 numbers"),
        (dict(height="high"), "height", "above the ground"),
        (dict(height=0.5), "3 to 600"),
        (dict(hight=3), "hight is not known"),
        (dict(land="sea"), "land", "country, city"),
        (dict(windows=[]), "Leave it out"),
        (dict(windows=[dict(at=[0, 0], way=[0, 0])]), "nowhere"),
        (dict(boxes=[dict(box, x=[20, 10])]), "boxes 0, x", "20 is not below 10"),
        (dict(boxes=[dict(box, x=[-5, 5], z=[-5, 5])]), "stands around the anchor"),
        (dict(boxes=[dict(box, y=[-40, -30])]), "its top lies 30 m below"),
        (dict(boxes=[dict(box, face=2)]), "no face 2"),
        (dict(boxes=[dict(box, roof=dict(tone="gold"))]), "gold"),
        (dict(faces=[BRICK] * 5), "room for 4"),
        (dict(faces=[dict(BRICK, bays=[dict(kind="door", x=[0, 1])])]), "door"),
        (dict(faces=[dict(BRICK, bays=[dict(kind="window", x=[17, 19])])]), "outside the 18 metres"),
        (dict(faces=[dict(BRICK, paint=dict(wall=[300, 0, 0]))]), "0 to 255"),
        (dict(ground=[dict(pitch, kind="tennis")]), "tennis"),
        (dict(ground=[dict(pitch, corners=[[0, 0], [1, 1]])]), "at least 3 corners"),
        (dict(ground=[dict(pitch, corners=[[0, -9], [40, -40], [40, -9], [0, -40]])]), "enclose nothing"),
        (dict(ground=[dict(pitch, corners=[[0, -9], [40, -9], [10, -20], [0, -40]])]), "without a bend inwards"),
        (dict(ground=[dict(pitch, corners=rect(0, -5000, 40, -4000))]), "3000 m"),
        (dict(ground=[dict(pitch, height=4)]), "for a road"),
        (dict(local=dict(drives="middle")), "left, right"),
        (dict(local=dict(cars=[[2, 0, 0, 1]])), "0 to 1"),
        (dict(local=dict(house=dict(storeys=[4, 2]))), "the fewest and the most"),
    ):
        refused(lambda: check(good | change), *words)  # noqa: B023
    refused(lambda: check(good | dict(land="sea", height=-1)), "land", "height")
    assert "roofs flicker" in check(good | dict(boxes=[box, dict(box, x=[15, 30])]))[0]
    assert "hangs" in check(good | dict(boxes=[dict(box, y=[-10, 5])]))[0]
    # Whatever is put into a plan by accident, the answer is a sentence and not a crash.
    dice, odd = random.Random(7), (None, "x", -1, 0, [], {}, [1], [None, 2], {"x": 1}, float("nan"), True, [[0, 0], [1]])

    def places(value, way=()):
        yield way
        for k in value if isinstance(value, dict) else range(len(value)) if isinstance(value, list) else ():
            yield from places(value[k], (*way, k))

    refusals = 0
    for whole in (json.loads(json.dumps(p)) for p in (HIGH, DENSE)):
        ways = [w for w in places(whole) if w]
        for _ in range(500):
            spoiled, way = copy.deepcopy(whole), dice.choice(ways)
            inside = spoiled
            for k in way[:-1]:
                inside = inside[k]
            inside[way[-1]] = dice.choice(odd)
            try:
                check(spoiled)
            except ValueError as problem:
                assert str(problem)
                refusals += 1
    assert refusals > 700, refusals
    return refusals


if __name__ == "__main__":
    work = Path(sys.argv[1]) / "outlook"
    measuring()
    grounds()
    neighbours()
    painted()
    refusals = said()
    rays, cars = sights()
    made = rooms()
    for name, view in made.items():
        save(view, work / name)
    again = outlook(HIGH)
    save(again, work / "again")
    for ending in (".glb.bin", ".webp.bin", ".json"):
        assert (work / f"high{ending}").read_bytes() == (work / f"again{ending}").read_bytes(), "the same files each time"
    print(f"PASS outlook: {', '.join(f'{name} {sum(v.triangles.values())} triangles' for name, v in made.items())}, {rays} rays on patches in order, "
          f"{cars} cars on their road, {refusals} spoiled plans refused in words")  # fmt: skip
