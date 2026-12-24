"""tools/interior: every thing it can draw, two invented places unlike each other, and wrong descriptions.

python3 tests/interior.py WORK     leaves WORK/interior/flat.* and cabin.* for tests/anka_interior.gd

The flat is 2.7 m high and lies along the axes, the ship's cabin 2.15 m and lengthwise the other way.
"""

import json
import multiprocessing
import os
import signal
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # the vessels are checked side by side
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.interior import ARCHETYPES, Invalid, bake, catalog, describe, draw, gltf, openings, read, save, surface, unreached, validate  # noqa: E402
from tools.interior.place import footprint  # noqa: E402
from tools.interior.scene import CLEAR  # noqa: E402
from tools.solids import check  # noqa: E402

# Every seventh ray finds a hole as well, over so many bodies. The package has a function of the module's name.
solid_check = import_module("tools.solids.check")
ALL_RAYS = solid_check.mouth_rays
solid_check.mouth_rays = lambda *a, **k: tuple(v[::7] for v in ALL_RAYS(*a, **k))

EXAMPLES = ROOT / "tools/interior/examples"
FLAT, CABIN = (read(EXAMPLES / f"{name}.json") for name in ("flat", "cabin"))
HERE = (14.0, 24.0)
CUBE = dict(parts=[dict(shape="box", role="joinery.white", size=[0.1, 0.1, 0.1])])
work = Path(sys.argv[1]) / "interior"


def named(items, name):
    return next(i for i in items if i["id"] == name)


def hall(height=2.8, **more):
    """One large room, for things to be looked at by themselves."""
    return dict(shell=dict(ceiling_height=height), rooms=[dict(id="hall", min=[10, 20], max=[18, 28])], **more)


def one(height=2.8, **thing):
    """The scene with one fixture or prop, called ``it``."""
    thing = dict(id="it", room="hall", pos=list(HERE)) | thing
    kind = "props" if ARCHETYPES[thing["type"]].kind == "prop" else "fixtures"
    return draw(hall(height, **{kind: [thing]}))[0]


def mine(s, *owners, finish=None):
    return [q for _, m, q, _ in s.walk() if q.owner in (owners or ("it",)) and finish in (None, m)]


def corners(pieces):
    return np.concatenate([q[0] for q in pieces]).astype("f8")


def triangles(pieces):
    return np.concatenate([q[0][q[3].reshape(-1, 3)] for q in pieces]).astype("f8")


def near(got, want, off, what):
    assert np.all(np.abs(np.asarray(got, float) - want) <= off), f"{what}: {got}, not {want}"


def kinds(*wanted):
    """Each archetype of some kinds in each of its styles, as a placement."""
    for item in ARCHETYPES.values():
        if item.kind in wanted and item.id not in ("landing", "curtain"):
            for style in item.styles:
                yield item, style, dict(type=item.id, style=style, **(dict(params=CUBE) if item.id == "assembly" else {}))


# ---------- everything there is ----------


def sound(pieces, what):
    """No point at infinity, no empty triangle and no face inside out."""
    assert pieces and all(np.isfinite(q[0]).all() for q in pieces), what
    wrong = whole = 0.0
    for q in pieces:
        f = q[3].reshape(-1, 3)
        t = q[0].astype("f8")[f]
        face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        area = np.linalg.norm(face, axis=1)
        assert area.min() > 1e-9, (*what, "an empty triangle")
        whole += area.sum()
        wrong += area[(face * q[1][f].mean(1)).sum(1) <= 0].sum()
    # A few square millimetres where a bar turns sharply.
    assert wrong < 1e-3 * whole, (*what, f"{wrong / whole:.0%} inside out")


def every_thing():
    """Every style of everything is sound, props and openings too. What stands in a room keeps to its footprint and the floor."""
    count = 0
    for item, style, thing in kinds("fixture", "part", "prop"):
        s = one(**thing)
        pieces, what = mine(s), (item.id, style)
        sound(pieces, what)
        p = corners(pieces)
        # Handles and cloth stand out by up to 10 cm. Leaves and lamps on stems do so too, and a part belongs to something larger.
        if item.kind == "fixture":
            w, d = footprint(thing)
            out = max(abs(p[:, 0] - HERE[0]).max() - w / 2, abs(p[:, 2] - HERE[1]).max() - d / 2)
            assert out < 0.1, (*what, f"{out:.3f} m beyond its footprint")
        assert p[:, 1].max() < 2.801 and (item.kind == "prop" or p[:, 1].min() > -0.01), what
        count += 1
    for kind in (item for item in ARCHETYPES.values() if item.kind == "opening"):
        for style in kind.styles:
            for cloth in (ARCHETYPES["curtain"].styles if kind.id in ("window", "slider") else [None]):
                more = dict(curtain=dict(style=cloth)) if cloth else dict(landing={}) if kind.id == "door" else {}
                for axis, at, middle in (("x", 18, 24), ("z", 20, 14)):
                    opening = dict(id="it", kind=kind.id, style=style, wall_axis=axis, wall_coord=at, center=middle, width=2, from_room="hall", **more)
                    place = hall(openings=[opening])
                    place["shell"]["cornice"] = dict(height=0.09)
                    s, *_ = draw(place)
                    # An arch without a head or a casing is only a gap in the wall.
                    if kind.id != "arch":
                        sound(mine(s), (kind.id, style, cloth, axis))
                    sound(mine(s, None), ("the room round", kind.id, style, axis))
            count += 1
    assert count > 150
    return count


def hollow(thing):
    """Problems of everything in one placed thing that is open at the top, and how many there are."""
    item, s, seen = ARCHETYPES[thing["type"]], one(**thing), []
    for body, pieces in s.bodies():
        own = {id(q) for q in pieces}
        rest = [q for q in mine(s) if id(q) not in own]
        others = triangles(rest) if rest and body.get("clear") else None
        if others is not None and body["label"] == "basin":
            # The drain lies flat on the floor.
            others = others[others.mean(1)[:, 1] > body["floor"][1] + 0.006]
        seen += [text for _, text in check(body, pieces, others)[0]] or [None]
    want = sum(item.expects(item.fill(thing["style"])).values())
    if len(seen) != want:
        seen.append(f"{len(seen)} vessels, not {want}")
    return [text for text in seen if text], want


def vessels():
    """What is open at the top is one watertight body with a real wall, turned, mirrored and squeezed, and empty."""
    jobs = []
    for item, style, thing in kinds("fixture", "prop"):
        if item.expects(item.fill(style)):
            jobs.append(thing)
            # A fixture may also be mirrored and made smaller.
            if item.kind == "fixture" and style == next(iter(item.styles)):
                for yaw, mirror, small in ((90, True, 1), (180, False, 0.86)):
                    at = dict(thing, yaw_deg=yaw, mirror_x=mirror)
                    jobs.append(dict(at, size=[round(v * small, 3) for v in footprint(at)]))
    with ProcessPoolExecutor(min(4, os.cpu_count())) as pool:
        found = list(pool.map(hollow, jobs))
    for thing, (problems, _) in zip(jobs, found):
        assert not problems, (thing, problems)
    count = sum(n for _, n in found)
    assert count > 40
    return count


def sides():
    """A feature lies on the side that the registry says, however the thing is turned and mirrored."""
    tried = 0
    for item, style, thing in kinds("fixture"):
        for feature, at in item.features(item.fill(style)).items():
            for yaw in (0, 90, 180, 270):
                for mirror in (False, True):
                    s = one(**thing, yaw_deg=yaw, mirror_x=mirror)
                    centre = s.centre("it", feature)
                    assert centre is not None, (item.id, feature)
                    right = np.array([np.cos(np.radians(yaw)), -np.sin(np.radians(yaw))])
                    along = (centre[[0, 2]] - HERE) @ right
                    assert along * at * (-1 if mirror else 1) > 0.01, (item.id, style, feature, yaw, mirror)
                    tried += 1
    assert tried > 100
    return tried


def blinds():
    """A zebra blind covers as much of the window as it is told, and its cloth closes when the layers are shifted."""
    def cloth(**params):
        place = dict(shell=dict(ceiling_height=2.6), rooms=[dict(id="a", min=[0, 0], max=[4, 3])], openings=[
            dict(id="w", kind="window", wall_axis="z", wall_coord=0, center=2, width=1.6, from_room="a", sill=0.8, height=2.2,
                 curtain=dict(style="zebra", params=params))])  # fmt: skip
        s, _, _ = draw(place)
        boxes = [q[0][:, 1] for _, m, q, _ in s.walk() if m == "textile.curtain"]
        spans = sorted({(round(float(y.min()), 3), round(float(y.max()), 3)) for y in boxes if np.ptp(y) > 0.02})
        return sum(b - a for a, b in spans), min((a for a, _ in spans), default=9)

    open_, shut, half = cloth(drop=1), cloth(drop=1, overlap=1), cloth(drop=0.5)
    assert 0.4 < open_[0] / shut[0] < 0.7, (open_, shut)
    # From the foot of the blind, 6 cm above the sill, to the cassette over the head of the window.
    assert abs(shut[0] - (2.2 - 0.045 - 0.858)) < 0.01 and abs(half[1] - (0.8 + 2.2) / 2) < 0.12, (shut, half)
    assert cloth(drop=0.02)[0] == 0


# ---------- whole places ----------


def quarter(place):
    """The same place turned by 90 degrees: x goes to z, and z to minus x."""
    place = deepcopy(place)

    def spin(p):
        return [-p[1], p[0]]

    def box(r):
        r["min"], r["max"] = [-r["max"][1], r["min"][0]], [-r["min"][1], r["max"][0]]

    for room in place["rooms"]:
        for r in room.get("rects", [room]) + room.get("soffits", []):
            box(r)
        light = room.get("lighting", {})
        if isinstance(light.get("downlights"), list):
            light["downlights"] = [spin(p) for p in light["downlights"]]
        for strip in light.get("strips", []):
            for end in ("from", "to"):
                x, y, z = strip[end]
                strip[end] = [-z, y, x]
        for q in room.get("accents", []):
            if q["axis"] == "x":
                q.update(axis="z")
                ends = {a: -q[b] for a, b in (("from", "to"), ("to", "from")) if b in q}
                q.pop("from", None), q.pop("to", None)
                q.update(ends)
            else:
                q.update(axis="x", at=-q["at"])
    for op in place["openings"]:
        if op["wall_axis"] == "x":
            # Along the wall one now counts the other way.
            op.update(wall_axis="z", center=-op["center"])
            for end in ("hinge", "active"):
                if end in op or end in ARCHETYPES[op["kind"]].params:
                    op[end] = -op.get(end, ARCHETYPES[op["kind"]].params[end]["default"])
            stack = op.get("curtain", {}).get("params", {})
            if "stack" in stack:
                stack["stack"] = dict(low="high", high="low").get(stack["stack"], stack["stack"])
        else:
            op.update(wall_axis="x", wall_coord=-op["wall_coord"])
            if op["kind"] == "door":
                op["swing_dir"] = -op.get("swing_dir", 1)
    for fx in place["fixtures"]:
        size = footprint(fx)
        fx.update(pos=spin(fx["pos"]), yaw_deg=(fx.get("yaw_deg", 0) + 270) % 360, size=size[::-1])
    for item in place["props"]:
        if "pos" in item:
            item.update(pos=spin(item["pos"]), yaw_deg=item.get("yaw_deg", 0) - 90)
    if "start" in place:
        place["start"] = spin(place["start"])
    return place


def turned():
    """A place that is turned as a whole comes out turned as a whole, and works the same."""
    for place in (FLAT, CABIN):
        one, other = (describe(s, r, p) for p in (place, quarter(place)) for s, r, _ in [draw(p)])
        assert len(one["blocks"]) == len(other["blocks"])

        def spots(data, turn):
            """Where everything is that one uses or walks into, however it is listed."""
            found = []
            for item in data["interactions"]:
                for key in ("at", "handle", "pivot", "eye", "target", "start", "end", "delta"):
                    if key in item:
                        x, y, z = item[key]
                        found.append((item["kind"] + key, *((-z, y, x) if turn else (x, y, z)), item.get("angle", 0)))
            for b in data["blocks"].values():
                (x, y, z), (w, h, d) = b["at"], b["size"]
                found.append(("block" + b["kind"], *((-z, y, x) if turn else (x, y, z)), (d if turn else w) + 10 * (w if turn else d)))
            return sorted((k, *np.round(v, 3) + 0.0) for k, *v in found)

        a, b = spots(one, True), spots(other, False)
        assert [q[0] for q in a] == [q[0] for q in b]
        # Sorting may pair near equal rows differently, so look for the nearest of the same kind. A sash runs on the
        # same track in every wall, seen along its axis, so its handle may lie 7 cm further in or out.
        for name, *v in a:
            off = 0.08 if name == "windowat" else 3e-3
            assert min(np.abs(np.array(w) - v).max() for k, *w in b if k == name) < off, (name, v)
        assert unreached(one) == unreached(other) == []


def cloth():
    """Curtains hang on the room's side, meet in the middle, end at the wall and take the ceiling over them."""
    for place in (FLAT, CABIN, quarter(FLAT), quarter(CABIN)):
        s, rects, _ = draw(place)
        data = describe(s, rects, place)
        for c in data["curtains"]:
            along, across = (0, 2) if c["axis"] == "x" else (2, 0)
            at = np.array(s.copies[c["name"][:-1]][0])
            op = min(place["openings"], key=lambda o: abs(o["center"] - at[along]) + 9 * (o["wall_coord"] != at[across]) + 9 * ("curtain" not in o))
            r = next(r for r in rects if r["id"] == op["from_room"] and op["wall_coord"] in (r["min"][across // 2], r["max"][across // 2]))
            assert (r["min"][across // 2] + r["max"][across // 2]) / 2 * c["front"] > at[across] * c["front"], "It hangs outside"
            sheet = corners(q for m in s.parts[c["name"][:-1]].values() for q in m)
            assert (sheet[:, across] * c["front"] > 0.05).all() and (sheet[:, along] * c["side"] < 0.02).all(), "Cloth on the wrong side"
            half = place["shell"]["wall_thickness"] / 2
            assert r["min"][along // 2] + half <= at[along] <= r["max"][along // 2] - half, "It ends in a wall"
            if op["curtain"].get("params", {}).get("stack") is None:
                near(at[along] - c["side"] * c["span"], op["center"], 1e-6, "Drawn, the two meet in the middle")
    # A room so narrow that the rail would run into the wall, and a box under the ceiling that lowers it.
    pane = dict(id="pane", kind="window", wall_axis="z", wall_coord=0, center=1.2, width=1.8, from_room="hall")
    for soffit, high in ((None, 2.6), (2.3, 2.3)):
        place = dict(shell=dict(ceiling_height=2.6), rooms=[dict(id="hall", min=[0, 0], max=[2.4, 3])], openings=[dict(pane, height=2.1, curtain=dict(params=dict(beyond=1.2)))])
        if soffit:
            place["rooms"][0]["soffits"] = [dict(min=[0, 0], max=[2.4, 0.5], height=soffit)]
        s, *_ = draw(place)
        assert {c["height"] for c in s.spec["curtains"]} == {high}
        ends = sorted(s.copies[c["name"][:-1]][0][0] for c in s.spec["curtains"])
        near(ends, [0.08, 2.32], 1e-6, "The rail ends 2 cm before the walls")
    np.testing.assert_allclose(openings.held(np.array([0, 0.42, 1])), [0.75, 0.46, 1])


def heights():
    """A low ceiling takes from the cupboards and leaves the worktop, and a box over a thing counts as its ceiling."""
    for ceiling in (2.15, 2.43, 2.67, 2.8, 3.05):
        for thing, slot, want in (("kitchen_run", "stone.counter", 0.876), ("fridge", "appliance.steel", 1.95)):
            s = one(ceiling, type=thing)
            near(corners(mine(s, finish=slot))[:, 1].max(), want, 0.01, f"{thing} under {ceiling}")
            top = corners(mine(s))[:, 1].max()
            assert ceiling - 0.02 < top < ceiling, (thing, ceiling, top)
    place = hall(2.7, fixtures=[dict(id=n, type="wall_panel", room="hall", pos=[x, 24]) for n, x in (("under", 12), ("beside", 16))])
    place["rooms"][0].update(soffits=[dict(min=[10, 20], max=[14, 28], height=2.4)], lighting=dict(downlights=[[12, 22], [16, 22]]))
    s, *_ = draw(place)
    near(corners(mine(s, "under"))[:, 1].max() / corners(mine(s, "beside"))[:, 1].max(), 2.4 / 2.7, 0.01, "Panels")
    near(sorted(p[1] for p in s.spec["spots"]), [2.4 - 0.056, 2.7 - 0.056], 1e-3, "Lamps")


def walls():
    """No slit behind a thing, no hole at a corner, no wall over a rail, and tile that goes on under a window."""
    half = 0.06
    for yaw, spot in ((0, lambda g: [14, 20 + half + 0.11 + g]), (180, lambda g: [14, 28 - half - 0.11 - g]),
                      (90, lambda g: [10 + half + 0.11 + g, 24]), (270, lambda g: [18 - half - 0.11 - g, 24])):  # fmt: skip
        across, wall = (0 if yaw % 180 else 2), {0: 20 + half, 180: 28 - half, 90: 10 + half, 270: 18 - half}[yaw]
        for gap, want in ((0, 0), (0.005, 0), (0.029, 0), (0.04, 0.04)):
            drawn = corners(mine(one(type="split_ac", pos=spot(gap), yaw_deg=yaw)))
            near(abs(drawn[:, across] - wall).min(), want, 2e-3, f"Behind it, turned {yaw}, {gap} off")
    angle = dict(shell=dict(ceiling_height=2.5), rooms=[dict(id="hall", rects=[dict(min=[0, 0], max=[4, 2]), dict(min=[0, 2], max=[2, 4])])])
    s, *_ = draw(angle)
    found = [q[0] for _, _, q, _ in s.walk() if (q[0].min(0)[[0, 2]] > 2 - half - 1e-3).all() and (q[0].max(0)[[0, 2]] < 2.002).all() and np.ptp(q[0][:, 1]) > 1]
    near(np.concatenate(found).min(0), [2 - half, 0, 2 - half], 1e-3, "The corner between two walls")
    for kind, closed in (("balcony_rail", False), ("window", True)):
        opening = dict(id="gap", kind=kind, wall_axis="z", wall_coord=20, center=14, width=2, from_room="hall")
        place = hall(openings=[opening])
        place["rooms"][0]["finishes"] = dict(walls="tile.cool")
        s, *_ = draw(place)
        there = [(q[0][:, 1].min(), q[0][:, 1].max()) for _, m, q, _ in s.walk() if m == "tile.cool" and abs(q[0][:, 2] - 20).max() < 0.2
                 and q[0][:, 0].min() > 12.99 and q[0][:, 0].max() < 15.01]  # fmt: skip
        assert any(low > 1.4 for low, _ in there) == closed, (kind, there)
        assert any(high < 0.7 for _, high in there) == closed, (kind, there)


def leaves():
    """Doors: hinged where they say, clear of the wall when folded back, a second leaf at the other end."""
    door = dict(id="gap", kind="door", wall_axis="x", wall_coord=18, center=24, width=0.9, from_room="hall")
    for hinge in (-1, 1):
        for swing in (-1, 1):
            two = hall(openings=[dict(door, to_room="next", hinge=hinge, swing_dir=swing)])
            two["rooms"].append(dict(id="next", min=[18, 20], max=[22, 28]))
            s, rects, _ = draw(two)
            item = describe(s, rects, two)["interactions"][0]
            assert item["shut"] is False
            near(item["pivot"][2] - 24, hinge * (0.45 - 0.0305), 1e-3, "The hinge")
            leaf = s.spec["colliders"][-1]
            assert leaf["id"] == item["block"] and (leaf["at"][0] - 18) * swing > 0.3, "It opens to its side"
            # Shut again by its angle, it fills the opening.
            x, z = leaf["at"][0] - item["pivot"][0], leaf["at"][2] - item["pivot"][2]
            c, k = np.cos(item["angle"]), np.sin(item["angle"])
            near([item["pivot"][0] + c * x + k * z, item["pivot"][2] - k * x + c * z], [18, 24], 2e-3, "Shut")
            two["openings"][0]["folds_back"] = True
            leaf = draw(two)[0].spec["colliders"][-1]
            off = (leaf["at"][0] - 18) * swing
            assert 0.05 < off - leaf["size"][0] / 2 < 0.25 and abs(leaf["at"][2] - 24) > 0.45, "Folded back"
        s, *_ = draw(hall(openings=[dict(door, width=1.3, side_leaf=0.35, hinge=hinge)]))
        assert hinge * (corners(mine(s, "gap", finish="glass"))[:, 2].mean() - 24) < -0.3
    for count, active in ((2, 1), (3, -1), (3, 1), (4, -1), (4, 1)):
        s, *_ = draw(hall(openings=[dict(door, kind="slider", style=f"balcony_{count}panel", width=3, active=active)]))
        item = s.spec["interactions"][0]
        near(item["delta"][2] * active, 3 / count - 0.08, 1e-3, "The panel's way")


def light_through():
    """Glass lets light through and shows none, obscured glass glows, and lamps and strips are told to the bake."""
    s, *_ = draw(FLAT)
    pane = next(m for m in s.materials if s.look(m).get("name") == "frosted")
    assert s.materials[pane][6] > 0 and s.passes(pane) and s.passes("glass") and not s.passes("wall.paint") and not s.shaded(pane)
    patches, lit, structure = s.patches()
    assert len(patches) == len(lit) == len(structure) and not any(p.finish in CLEAR for p in patches)
    assert {p.group for p in patches if p.scope != "static"} == {g for g in s.parts if g.startswith("Part")}
    assert not any(p.group.startswith("Curtain") for p in patches)
    assert len(s.spec["spots"]) >= 7 and len(s.spec["strips"]) >= 1


def grouped():
    """Each room is a node of its own, a thing is never torn apart, and what is picked up or opened is its own node."""
    s, rects, _ = draw(FLAT)
    assert [g for g in s.parts if g.startswith("Interior")] == ["Interior_Main_a", "Interior_Main_b", "Interior_Bed_a", "Interior_Bath_a"]
    for fx in FLAT["fixtures"]:
        assert len({g for g, _, q, _ in s.walk() if q.owner == fx["id"]}) == 1, fx["id"]
    assert set(s.props.values()) == {"vase", "cup", "soap"}
    spans = s.owners()
    assert set(spans) >= {fx["id"] for fx in FLAT["fixtures"]} and "sink" in spans["kitchen"]


# ---------- descriptions ----------


def refused():
    """Each slip is told in words that name the place and the way out."""

    def sets(path, **new):
        def change(p):
            *way, last = path.split("/")
            for step in way:
                p = p.setdefault(step, {}) if isinstance(p, dict) else named(p, step)
            (p[last] if isinstance(p, dict) else named(p, last)).update(new)

        return change

    def adds(to, **new):
        return lambda p: p[to].append(new)

    window = dict(kind="window", wall_axis="z", wall_coord=0, from_room="bed")
    cases = [
        (lambda p: p.pop("rooms"), "missing rooms"),
        (lambda p: p.update(walls=[]), "unknown field walls"),
        (sets("shell", ceiling_height="2.7"), "expected number, got text"),
        (sets("shell", ceiling_height=1.5), "1.5 is below 2"),
        (sets("fixtures/sofa", type="soffa"), "no type 'soffa'. Did you mean sofa"),
        (sets("fixtures/sofa", style="gilded"), "'gilded' is not one of"),
        (sets("fixtures/sofa", yaw_deg=45), "45 is not one of"),
        (sets("fixtures/sofa", pos=[1, True]), "expected number, got true or false"),
        (sets("fixtures/sofa", id="My sofa"), "is not an id such as front_door"),
        (sets("fixtures/media/params", widht=1), "unknown field widht. Did you mean width"),
        (sets("fixtures/sofa", room="attic"), "sofa: there is no room attic"),
        (sets("fixtures/sofa", pos=[0.2, 1.6]), "sofa: it covers x"),
        (sets("fixtures/sofa", id="coffee_table"), "are called coffee_table"),
        (sets("props/vase", on="coffee_table.cellar"), "coffee_table has no support cellar. It has top"),
        (sets("props/vase", on="tabel.top"), "no fixture tabel"),
        (sets("props/vase", pos=[1, 1], room="main"), "on a support with on, or on the floor"),
        (adds("props", id="it", type="assembly", room="main", pos=[1, 1]), "it: give its parts"),
        (sets("rooms/bed/finishes", floor="floor.lava"), "bed: there is no finish floor.lava"),
        (lambda p: p["finishes"].update({"jonery.dark": dict(same_as="metal.black")}), "Did you mean joinery.dark"),
        (lambda p: p["finishes"].update({"accent.x": dict(same_as="accent.x")}), "does not reach a finish"),
        (lambda p: p.update(maps=dict(art=dict(recipe="picture", motif="hills"))), "picture needs ground, colours"),
        (sets("rooms/bed", min=[5.0, 0]), "bed and main overlap by 0.20 x 4.00 m"),
        (sets("rooms/bed", rects=[dict(min=[5.2, 0], max=[8.6, 4])]), "either min and max, or rects"),
        (lambda p: named(p["rooms"], "main")["rects"][1].update(min=[0, 4.5]), "touches no other"),
        (sets("rooms/bed", soffits=[dict(min=[0, 0], max=[1, 1], height=2.3)]), "lies outside its room"),
        (sets("rooms/bed", soffits=[dict(min=[6, 1], max=[7, 2], height=5)]), "below the ceiling"),
        (sets("rooms/bed", accents=[dict(axis="x", at=6, finish="tile.cool")]), "none at x 6, only at"),
        (sets("openings/bed_door", wall_coord=5.3), "main has no wall at x 5.3"),
        (sets("openings/bed_door", center=3.8), "it runs from 3.390 to 4.210"),
        (sets("openings/bed_door", to_room="exterior"), "bed lies behind it"),
        (sets("openings/bed_door", landing={}), "a landing lies outside"),
        (sets("openings/balcony", height=2.69), "2.69 m high, and the ceiling 2.7 m"),
        (sets("openings/bed_window", active=0), "active is -1 or 1"),
        (sets("openings/bed_window", sill=2, height=2.2), "leaves no window"),
        (adds("openings", id="more", center=6, width=1, **window), None),
        (lambda p: p["openings"].extend(dict(window, id=n, center=x, width=1) for n, x in (("a", 6), ("b", 6.5))), "b overlaps a"),
        (lambda p: p["openings"].extend(dict(window, id=n, center=x, width=1) for n, x in (("a", 6), ("b", 7.02))), "leave a post"),
        (lambda p: p.update(start=[20, 20]), "lies in no room"),
    ]
    count = 0
    for change, text in cases:
        place = deepcopy(FLAT)
        change(place)
        try:
            validate(place)
        except Invalid as problem:
            assert text and text in str(problem), f"{problem} does not say: {text}"
            count += 1
        else:
            assert text is None, f"Accepted: {text}"
    for text, want in (('{"a": 1, "a": 2}', "given twice"), ('{"a": NaN}', "not a number"), ('{"a" 1}', "line 1")):
        path = work / "broken.json"
        path.write_text(text)
        try:
            read(path)
            raise AssertionError(f"Read {text}")
        except Invalid as problem:
            assert want in str(problem), problem
        path.unlink()
        count += 1
    # A room without a door is no fault, and is told.
    shut = deepcopy(FLAT)
    shut["openings"] = [op for op in shut["openings"] if op["id"] != "bed_door"]
    s, rects, _ = draw(shut)
    assert unreached(describe(s, rects, shut)) == ["bed"]
    return count


def readme():
    """The room and the archetype that the README shows."""
    text = (ROOT / "tools/interior/README.md").read_text()
    room = json.loads(text.split("```json\n")[1].split("```")[0])
    s, rects, _ = draw(room)
    assert unreached(describe(s, rects, room)) == [] and len(s.spec["curtains"]) == 2 and set(s.props.values()) == {"mug"}
    exec(next(b for b in text.split("```python\n") if b.startswith("from tools.interior import archetype")).split("```")[0], {})
    try:
        near(np.ptp(corners(mine(one(type="crate", params=dict(height=0.5)))), axis=0), [0.6, 0.5, 0.4], 1e-5, "The crate")
        told = deepcopy(FLAT)
        named(told["fixtures"], "sofa")["pos"][0] = 0.2
        try:
            validate(told)
        except Invalid as problem:
            assert str(problem) in " ".join(text.split()), problem
    finally:
        del ARCHETYPES["crate"]


# ---------- finishes and light ----------


def pictures():
    """Maps come out the same twice, repeat without a seam, keep their colour, and say what stands in."""
    maps = draw(CABIN)[2]
    wood = {name: spec for name, spec in maps.items() if spec["recipe"] in ("scan", "stone")}
    from PIL import Image

    bytes_ = []
    for folder in (work / "maps_a", work / "maps_b"):
        assert sorted(surface.render(wood, folder)) == sorted(wood)
        assert surface.render(wood, folder) == [], "Drawn again without a change"
        bytes_.append({p.name: p.read_bytes() for p in folder.glob("*.jpg")})
    assert bytes_[0] == bytes_[1]
    for name in wood:
        a = np.asarray(Image.open(work / "maps_a" / f"{name}.jpg"), float)
        for axis in (0, 1):
            inside = np.abs(np.diff(a, axis=axis)).mean()
            seam = np.abs(a.take(0, axis) - a.take(-1, axis)).mean()
            # The grout of a tile runs along the edge, so allow it that.
            assert seam < 4 * inside + 2, (name, axis, seam, inside)
    assert surface.missing(wood) == ["cotton_jersey", "natural_walnut_veneer"]
    s = draw(CABIN)[0]
    dark = s.materials["joinery.dark"]
    a = np.asarray(Image.open(work / "maps_a" / f"{dark[3]}.jpg"), float).mean((0, 1))
    near(a, CABIN["finishes"]["joinery.dark"]["base_rgb"], 4, "The stand-in has the colour that was asked for")
    # Given a scan, it is used.
    scans = work / "scans" / "natural_walnut_veneer"
    scans.mkdir(parents=True)
    for kind, colour in (("diff", (137, 126, 114)), ("nor_gl", (128, 128, 255))):
        Image.new("RGB", (64, 64), colour).save(scans / f"natural_walnut_veneer_{kind}.jpg")
    found = surface.scans(work / "scans")
    assert surface.missing(wood, found) == ["cotton_jersey"]
    assert surface.render({dark[3]: wood[dark[3]]}, work / "maps_a", found) == [dark[3]]
    assert np.asarray(Image.open(work / "maps_a" / f"{dark[3]}.jpg"), float).std((0, 1)).max() < 1


def baked():
    """A small room with one window, baked: bright under the window, and a desk under the lamp keeps its light off the floor."""
    place = dict(
        shell=dict(ceiling_height=2.4),
        rooms=[dict(id="den", min=[0, 0], max=[3, 4], lighting=dict(downlights=[[1.5, 3.2]]))],
        openings=[dict(id="pane", kind="window", style="fixed", wall_axis="z", wall_coord=0, center=1.5, width=1.6, height=2.1, from_room="den", pelmet=False)],
        fixtures=[dict(id="table", type="desk", room="den", pos=[1.5, 3.2])],
        props=[dict(id="mug", type="cup", on="table.top", movable=True)],
    )

    def reader(place):
        """The baked numbers at a point of the floor."""
        s, *_ = draw(place)
        made = bake(s, draft=True, say=lambda _: None)
        c = next(c for c in made.charts if c.patch.finish in s.floors and c.patch.flat and np.ptp(c.patch.p[:, 0]) > 2)
        p, uv = c.patch.p, made.uv("web", c.patch.piece).astype("f8")
        turn = np.linalg.lstsq(np.c_[p[:, [0, 2]], np.ones(len(p))], uv, rcond=None)[0]
        return made, lambda x, z: made.read(c.page, np.array([[x, z, 1.0]]) @ turn)[0]

    made, at = reader(place)
    _, bare = reader(dict(place, fixtures=[], props=[]))
    assert at(1.5, 0.5)[3] > 2 * at(1.5, 3.2)[3] > 0, "Daylight falls off from the window"
    assert bare(1.5, 3.2)[5] > 0.1 > 0.02 > max(bare(1.5, 0.5)[5], at(1.5, 3.2)[5]), "The lamp shines below itself, and not through a desk"
    assert {"Part0_"} < set(made.page), "The mug has light of its own"
    return len(made.charts)


def files():
    """Both places as files, twice the same, the cabin with its light."""
    for name, place, light in (("flat", FLAT, None), ("cabin", CABIN, "draft" if find_spec("embreex") else None)):
        data = save(place, work, name, light)
        assert json.loads((work / f"{name}.json").read_text()) == json.loads(json.dumps(data))
        assert data["sha256"] == save(place, work / "again", name)["sha256"] or light
        assert unreached(data) == []
        kept = {i["kind"] for i in data["interactions"]}
        assert kept >= {"door", "sit" if name == "flat" else "shower", "move", "tap", "lie"}, kept
        assert set(data["moving"]) <= set(data["blocks"])
        doc, _ = gltf.read(work / f"{name}.glb")
        nodes = {n["name"] for n in doc["nodes"]}
        assert nodes == set(data["nodes"]), nodes ^ set(data["nodes"])
        assert {i["node"] for i in data["interactions"] if i["kind"] in ("door", "slider", "window", "move")} <= nodes
        assert {c["name"] for c in data["curtains"]} <= nodes
        assert any("TEXCOORD_1" in p["attributes"] for m in doc["meshes"] for p in m["primitives"]) == (light is not None), "Places on the light page"


def stop(*_):
    for child in multiprocessing.active_children():
        child.kill()
    os._exit(1)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    assert catalog.PATH.read_text() == catalog.render(), "CATALOG.md is stale: python3 -m tools.interior.catalog"
    work.mkdir(parents=True, exist_ok=True)
    told = {}
    for test in (every_thing, vessels, sides, blinds, turned, cloth, heights, walls, leaves, light_through, grouped, refused, readme, pictures, files):
        clock = time.time()
        told[test.__name__] = test()
        if "-v" in sys.argv:
            print(f"{test.__name__}: {time.time() - clock:.1f} s")
    print("PASS interior: {every_thing} things in all styles, {vessels} hollow bodies, {sides} sides, 2 places turned, {refused} slips told".format(**told))
    if find_spec("embreex"):
        print(f"PASS baked interior: {baked()} charts")
    else:
        print("SKIP baked interior: embreex is not installed")
