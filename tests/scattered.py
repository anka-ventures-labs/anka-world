"""Two invented places from above, sand by a bent line and a meadow in other light: tools/measuring/scattered.py finds what lies there, and tools/people/gathering.py makes a day of it."""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.measuring import along, scattered  # noqa: E402
from tools.people import gathering  # noqa: E402

failed = []


def check(ok, what):
    if not ok: failed.append(what), print("FAIL", what)


def drawn(line, ground, things, shade):
    """A photographer: anything asked for, painted at an eighth of a metre and seen at the step."""
    at = {id(one): along.along(line, one["s"]) for one in things}

    def photo(plan):
        (x0, z0), (wide, deep), step, fine = plan["area"]["at"], plan["area"]["size"], plan["step"], 4
        v = lambda n, a: a + (np.arange(round(n / step) * fine) + 0.5) * step / fine
        x, z = np.meshgrid(v(wide, x0), v(deep, z0))
        out = np.tile(np.array(ground, float), (*x.shape, 1)) + np.random.default_rng(3).normal(0, 3, x.shape)[..., None]
        lie = []
        for one in things:
            (p,), (way,) = at[id(one)]
            p, side = p + along.left_of(way) * one["off"], along.left_of(way)
            c, s = math.cos(math.radians(one.get("turn", 0))), math.sin(math.radians(one.get("turn", 0)))
            long, broad = way * c + side * s, -way * s + side * c
            dx, dz = x - p[0], z - p[1]
            u, w = dx * long[0] + dz * long[1], dx * broad[0] + dz * broad[1]
            if one["what"] == "parasol":
                hx, hz = dx - shade[0] * 1.9, dz - shade[1] * 1.9
                out[np.hypot(hx, hz) < one["wide"] / 2] = [40, 42, 50]
                lie.append((np.hypot(dx, dz) < one["wide"] / 2, one["dye"]))
            elif one["what"] == "person":
                far = math.hypot(*shade)
                t = np.clip((dx * shade[0] + dz * shade[1]) / far**2, 0, 1.7)
                out[np.hypot(dx - t * shade[0], dz - t * shade[1]) < 0.24] = [40, 42, 50]
            else: lie.append(((abs(u) < one["long"] / 2) & (abs(w) < one["wide"] / 2), one["dye"]))
        for mask, dye in lie: out[mask] = dye
        out = out.reshape(round(deep / step), fine, round(wide / step), fine, 3).mean((1, 3))
        return np.clip(out, 0, 255).astype("u1")
    return photo


def judge(name, points, ground, bright, shade):
    things = [dict(what="parasol", s=12, off=9, wide=2.2, dye=[40, 90, 190]), dict(what="parasol", s=31, off=12, wide=3.0, dye=[235, 235, 230]), dict(what="towel", s=20, off=7, long=2.0, wide=1.2, turn=30, dye=[200, 60, 60]),
              dict(what="board", s=26, off=6, long=3.0, wide=0.6, turn=-50, dye=[240, 236, 215]), dict(what="person", s=39, off=8), dict(what="person", s=40.3, off=8.6), dict(what="person", s=6, off=11)]
    plan = {"photo": "none", "step": 0.3, "line": points, "shade": shade, "bright": bright, "ground": [[[2, 3], [46, 3], [46, 16], [2, 16]]], "add": [{"s": 20.1, "off": 13.5, "kind": "towel", "size": [1.8, 0.9]}]}
    line = along.line_of(plan, Path("."))
    marks, sheets = scattered.found(plan, Path("."), drawn(line, ground, things, shade))
    kind = {"person": "stands"}
    for one in things:
        near = [m for m in marks if math.dist((m["s"], m["off"]), (one["s"], one["off"])) < 0.6 and m["kind"] == kind.get(one["what"], one["what"])]
        check(len(near) == 1, f"{name}: {one['what']} at {one['s']} was found {len(near)} times among {marks}")
        if not near: continue
        if one["what"] == "parasol": check(abs(near[0]["size"][0] - one["wide"]) < 0.45, f"{name}: a parasol of {one['wide']} m measures {near[0]['size']}")
        if one["what"] in ("towel", "board"): check(abs((near[0]["turn"] - one["turn"] + 90) % 180 - 90) < 12 and abs(near[0]["size"][0] - one["long"]) < 0.5, f"{name}: {one} was measured as {near[0]}")
        if one["what"] == "person": check(1.3 < near[0]["tall"] < 2.1, f"{name}: somebody is {near[0]['tall']} m tall")
    check(sum(m["kind"] != "low" for m in marks) == len(things) + 1, f"{name}: more was found than is there: {marks}")
    blue = next(m for m in marks if m["kind"] == "parasol" and m["s"] < 20)["colour"]
    check(int(blue[5:7], 16) > int(blue[1:3], 16) + 40, f"{name}: a blue parasol is {blue}")
    # What is known there replaces what was found there, and no more than that.
    again, _ = scattered.found(plan | {"add": [{"s": 12.2, "off": 9.1, "kind": "parasol", "size": [2.0, 2.0], "colour": "#123456"}], "drop": [[26, 6]]}, Path("."), drawn(line, ground, things, shade))
    check([m["colour"] for m in again if m["kind"] == "parasol" and m["s"] < 20] == ["#123456"] and not any(m["kind"] == "board" for m in again) and len(again) == len(marks) - 2, f"{name}: added and dropped, {again}")

    wish = {"marks": marks, "line": points, "looks": [0.4, 0.9], "sun": [-shade[0], -shade[1]], "sitters": ["a", "b", "c"], "standers": ["d", "e", "f"], "talkers": ["e", "f"], "low": {"sitter": 1},
            "cloths": ["224466"], "sand": bright, "colours": [{"near": [12, 9], "colours": ["ff0000", "00ff00"]}], "seed": 5, "people": [{"at": [0, 0], "yaw": 0, "who": "g"}]}
    day = gathering.day(wish, Path("."))
    check(json.dumps(day) == json.dumps(gathering.day(wish, Path("."))) and json.dumps(day) != json.dumps(gathering.day(wish | {"seed": 6}, Path("."))), f"{name}: one plan makes two days, or two make one")
    chairs, shades = ([t for t in day["things"] if t["what"] == k] for k in ("chair", "parasol"))
    sit = [p for p in day["people"] if p["who"] in "abc"]
    check(sit and all(any(c["at"] == p["at"] and c["from"] == p["from"] and c["yaw"] == p["yaw"] for c in chairs) for p in sit), f"{name}: somebody sits on nothing")
    check(all(any(math.dist(c["at"], p["at"]) < 1.6 and c["from"] == p["from"] for p in shades) for c in chairs), f"{name}: a chair is out in the sun")
    middle = lambda one: (one["at"][0] - one["pole"][0]) * shade[0] + (one["at"][1] - one["pole"][1]) * shade[1]
    check(all(middle(c | {"pole": min(shades, key=lambda p: math.dist(p["at"], c["at"]))["at"]}) > 0 for c in chairs), f"{name}: a chair stands on the sunny side of its parasol")
    check(all(math.dist(a["at"], b["at"]) > 0.6 for i, a in enumerate(chairs) for b in chairs[:i]), f"{name}: chairs stand in each other")
    check(all(any(p["party"] == c["party"] for p in shades) for c in chairs), f"{name}: a chair is of another party than its parasol")
    check(["ff0000", "00ff00"] in [p["colours"] for p in shades], f"{name}: the known colours are lost")
    talk = [p for p in day["people"] if p.get("habits") == gathering.TALKING]
    check(len(talk) == 2 and talk[0]["who"] != talk[1]["who"] and abs(abs(math.remainder(talk[0]["yaw"] - talk[1]["yaw"], math.tau)) - math.pi) < 0.01, f"{name}: two who stand together do not face each other: {talk}")
    check(day["people"][-1]["who"] == "g" and sum(p["who"] in "def" for p in day["people"]) == 3, f"{name}: {day['people']}")


judge("sand by a bent line", [[0, 0], [20, 3], [50, 14]], [226, 212, 184], [0.42, 0.36, 0.27], [0.5, -0.8])
judge("a meadow", [[300, -50], [298, -110]], [150, 168, 104], [0.09, 0.12, 0.05], [-0.7, -0.35])
# A line that begins elsewhere and runs the other way means the same places to both tools.
line = {"line": [[0, 0], [20, 0]], "from": [20, 0], "zero": [15, 0]}
marks = [{"s": 2, "off": 1, "kind": "stands"}]
wish = {"marks": marks, "looks": [0, 1], "sun": [0, 1], "sand": [0.4] * 3, "standers": ["a", "b", "c"], "cloths": ["888888"]}
there = along.places(along.line_of(line, Path(".")), marks)[0]["at"]
with tempfile.TemporaryDirectory() as at:
    (Path(at) / "map").mkdir()
    (Path(at) / "map/plan.json").write_text(json.dumps(line))
    for own in (line, {"line": "map/plan.json"}):
        got = gathering.day(wish | own, Path(at))["people"][0]["at"]
        check(got == there == [13, 1], f"a mark at {there} became somebody at {got}")
    (Path(at) / "map/points.json").write_text(json.dumps(line["line"]))
    got = gathering.day(wish | {"line": "map/points.json"}, Path(at))["people"][0]["at"]
    check(got == [2, -1], f"by a file of points somebody is at {got}")
try:
    gathering.day({"marks": [], "line": [[0, 0], [1, 0]], "looks": [0, 1], "sun": [0, 1], "sand": [0.4] * 3, "colours": [{"near": [1, 1], "colours": []}]}, Path("."))
    check(False, "a parasol that is not there was coloured")
except SystemExit: pass
if failed: raise SystemExit(1)
print("PASS two invented places read from above, and a day made of each")
