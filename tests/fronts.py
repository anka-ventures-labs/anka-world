# Fronts from an invented quarter: a row of brick houses on a slope beside a canal, and a glass slab with a yard inside it, turned.
#   python3 tests/fronts.py WORK TOWN ...   only gives fronts to towns that tests/streets.py has made there
#   python3 tests/fronts.py WORK   writes WORK/fronts-a, WORK/fronts-b and WORK/fronts-styles.json for tests/anka_fronts.gd
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from tools.fronts.bake import FIELDS, Bake, bake, outlines, tidy

STYLES = {
    "skins": {"brick": {"metres": 1.0, "rough": 0.9}, "bright": {"rough": 0.3}},
    "palettes": {"red": {"wall": ["#803020", "brick"], "trim": ["#ffffff", "bright"], "glass": ["#ffffff", 0.7]}, "cold": {"like": "red", "wall": ["#334455", "bright"]}},
    "kinds": {
        "blank": {"back": "blind"},
        "sash": {"left": 0.4, "right": 0.4, "sill": 0.8, "head": 0.4, "deep": 0.1, "panes": 2, "transom": 1.7},
        "door": {"left": 0.5, "right": 0.5, "head": 0.9, "arch": 0.5, "deep": 0.3, "back": "shutter", "hood": 0.1},
        "pane": {"deep": 0.05, "spandrel": 0.9, "panes": 2, "fin": 0.1, "fin_out": 0.3},
        "shelf": {"left": 0.2, "right": 0.2, "head": 0.3, "deep": 0.2, "out": 1.4, "rail": "glass", "ac": 0.5},
        "coping": {"back": "blind", "band": 0.2, "line_top": 0.1},
        "bay": {"left": 0.4, "right": 0.4, "sill": 0.8, "head": 0.4, "deep": 0.1, "proud": 0.6, "line": 0.15}, "sail": {"back": "blind", "pleat": 1.6}, "dots": {"deep": 0.05, "led_wide": 1.5, "led_high": 4.0},
        "gable": {"body": "hip", "inset": 0.0}, "steep": {"body": "hip", "inset": 0.4}, "vat": {"body": "tank"},
        "temple": {"left": 0.8, "right": 0.8, "sill": 0.9, "head": 1.0, "deep": 0.2, "surround": 0.15, "crown": "triangle", "pilaster": 0.4, "capital": 0.3, "plinth": 0.4, "cornice": 0.4, "dentil": 0.1, "course_at": 0.5, "course_high": 0.12},
        "bow": {"left": 0.8, "right": 0.8, "sill": 0.9, "head": 1.0, "deep": 0.2, "surround": 0.15, "crown": "arch", "quoin": 0.35, "out": 0.6, "rail": "iron", "bracket": 0.3},
        "ribbed": {"back": "blind", "ribs": 3, "rib": 0.3, "rib_wide": 1.7, "capital": 0.3, "cornice": 0.3},
        "stall": {"left": 0.2, "right": 0.2, "head": 1.0, "deep": 0.2, "awning": 1.2, "hood": 0.14, "hood_out": 1.2, "arms": 0.35},
        "sheet": {"left": 0.2, "right": 0.2, "head": 1.2, "deep": 0.2, "course_at": 2.4, "course_high": 0.15, "course_out": 1.2, "course_slot": "frame", "arms": 0.35},
        "lean to": {"body": "lean"}, "panels": {"left": 0.2, "right": 0.2, "head": 0.4, "deep": 0.1, "back": "shutter", "slats": 0.5}, "attic": {"body": "mansard"}, "eye": {"body": "dormer"}, "tent": {"body": "cone"}},
    "usual": "terrace",
    "styles": {
        "terrace": {"storey": 2.9, "palettes": ["red"], "unit": 5.0, "face": "wide",
                    "zones": [{"floors": 1, "height": 3.2, "rows": {"front": {"repeat": [["door", 1.8], ["sash", 2.4]], "plain": "blank"}, "side": "blank", "party": "blank"}},
                              {"rows": {"front": {"repeat": [["sash", 2.1]], "plain": "blank"}, "side": "blank", "party": "blank"}}],
                    "roof": [{"kind": "hip", "pitch": 40, "over": 0.3}, {"kind": "gable", "faces": True, "wide": 0.5, "deep": 0.5, "high": 1.5, "x": 0.2, "on": "top"}]},
        "slab": {"storey": 4.0, "parapet": 1.2, "palettes": ["cold"], "zones": [{"rows": {"front": {"walls": [{"long": 18.5, "cells": [["bay", 3.0], ["sail", 4.0], ["dots", 6.0], ["blank", 5.5]]}], "ends": [["blank", 0.5]], "repeat": [["pane", 1.5], ["pane", 1.5], ["shelf", 3.0]], "mirror": True, "plain": "blank"}}}],
                 "crown": {"front": "coping"}, "roof": [{"kind": "attic", "high": 2.4}, {"kind": "eye", "every": 4.0, "wide": 1.1, "deep": 1.2, "high": 1.4, "z": 0.05, "lift": 0.4}, {"kind": "vat", "wide": 3.0, "deep": 1.5, "high": 2.0}]}}}


def town(folder, houses):
    """The files that tools/streets would have written, for outlines given here."""
    folder.mkdir(parents=True, exist_ok=True)
    walls, sections, rows, there = [], [], [], {}
    for k, h in enumerate(houses): there.setdefault((math.floor(h["shape"].centroid.x / 64), math.floor(h["shape"].centroid.y / 64)), []).append(k)
    for (i, j), some in sorted(there.items()):
        first = len(walls)
        for k in some:
            h = houses[k]
            for n, ring in enumerate((h["shape"].exterior, *h["shape"].interiors)):
                c = np.array(ring.coords)
                if ring.is_ccw == (n == 0): c = c[::-1]
                walls += [[*b, *a, h["top"]] for a, b in zip(c, c[1:])]
        sections.append(dict(id=f"s_{i}_{j}", walls=[first, len(walls) - first]))
    for k, h in enumerate(houses): rows.append(dict(id=f"way/{k}", name="", use="yes", height=h["top"] - h["foot"] - 0.3, foot=h["foot"], top=h["top"], middle=[h["shape"].centroid.x, h["shape"].centroid.y], fronts=h["fronts"]))
    (folder / "walls.bin").write_bytes(np.array(walls, "<f4").reshape(-1, 5).tobytes())
    (folder / "town.json").write_text(json.dumps(dict(version=1, sections=sections)))
    (folder / "buildings.json").write_text(json.dumps(rows))


def turned(points, by, to=(0, 0)):
    c, s = math.cos(by), math.sin(by)
    return [(x * c - z * s + to[0], x * s + z * c + to[1]) for x, z in points]


def check(folder, houses, out, chosen):
    index = json.loads((out / "index.json").read_text())
    records, flats = np.fromfile(out / "records.bin", "<f4").reshape(-1, FIELDS), np.fromfile(out / "roofs.bin", "<f4").reshape(-1, 4)
    strips = np.concatenate([records[s["strips"][0]:s["strips"][0] + s["strips"][1]] for s in index["sections"]])
    whole = [h["shape"] for h in houses]
    # The strips cover the walls: as wide as they are long, at every height, and no more.
    area = float((strips[:, 16] * strips[:, 17] * strips[:, 14]).sum())
    want = sum((sum(r.length for r in (h["shape"].exterior, *h["shape"].interiors))) * (h["top"] - h["foot"]) for h in houses)
    assert abs(area / want - 1) < 1e-3, (area, want)
    for r in strips:
        along, out_, foot = r[[0, 8]], r[[2, 10]], r[[3, 11]]
        assert abs(np.hypot(*along) - 1) < 1e-4 and abs(along @ out_) < 1e-4
        middle = foot + along * r[16] / 2
        # In front of a wall is the open, behind it a house. Another house may stand against it.
        assert any(s.covers(Point(middle - out_ * 0.12)) for s in whole), "nothing behind a strip"
        own = next(s for s in whole if s.covers(Point(middle - out_ * 0.12)))
        assert not own.covers(Point(middle + out_ * 0.12)), "a strip looks into its own house"
        # Seen from outside, along runs to the right: up is right-handed with the way out.
        assert along[0] * out_[1] - along[1] * out_[0] > 0.99
    # The roofs lie on the houses, face up, and are as large.
    p = flats.reshape(-1, 3, 4)
    cross = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 2] - p[:, 0, 2]) - (p[:, 1, 2] - p[:, 0, 2]) * (p[:, 2, 0] - p[:, 0, 0])
    assert (cross >= 0).all() and abs(cross.sum() / 2 / sum(s.area for s in whole) - 1) < 1e-3
    for s in index["sections"]:
        rows = records[s["strips"][0]:s["strips"][0] + s["strips"][1]]
        assert (np.diff(rows[:, 12]) >= 0).all(), "kinds do not lie together"
    return len(strips)


def names():
    """Two rows of shops along a road, which draw their names by chance: none twice within sight, as far as the road lets one see."""
    styles = {"palettes": {"red": {}}, "kinds": {"shop": {"hood": 0.6, "hood_slot": "sign", "room": 9.0}}}
    signs = [{"say": f"name {k}"} for k in range(24)]
    said = lambda seed: min(int(seed * 3 % 1 * len(signs) * 0.9999), len(signs) - 1)
    def nearest(sight):
        dice, work = np.random.default_rng(3), Bake(styles, styles["kinds"])
        for k in range(60):
            for z in (0, 30): work.strip(f"s_{k // 12}_{z // 30}", "shop", "red", (k * 11.0, z), 0.0, (1.0, 0.0), 5.0, 3.0, 1, float(dice.random()))
        if sight: work.neighbours(signs, sight)
        hung = [(r[3], r[11], said(r[19])) for rows in work.strips.values() for r in rows]
        return min(math.dist(p[:2], q[:2]) for i, p in enumerate(hung) for q in hung[:i] if p[2] == q[2])
    try: nearest(-1)
    except SystemExit as wrong: assert "metres" in str(wrong)
    else: raise AssertionError("a sight of less than nothing")
    assert nearest(None) < 40 <= nearest(40) and nearest(100) >= 100, [nearest(s) for s in (None, 40, 100)]


def main(work):
    names()
    work = Path(work)
    row = []
    for k in range(18):
        shape = Polygon([(x, z) for x, z in [(k * 5.2, 0), (k * 5.2 + 5.2, 0), (k * 5.2 + 5.2, 9.5), (k * 5.2, 9.5)]])
        foot = -0.3 + 0.4 * (k % 6)
        row.append(dict(shape=shape, foot=foot, top=foot + 0.3 + 6.2 + (k % 3) * 2.9, fronts=[[k * 5.2, 9.5, k * 5.2 + 5.2, 9.5, "Canal"]]))
    town(work / "town-a", row)
    ring, hole = [(0, 0), (60, 0), (60, 18), (59.9, 18.1), (30, 18), (30, 40), (0, 40)], [(8, 8), (22, 8), (22, 30), (8, 30)]
    slab = [dict(shape=Polygon(turned(ring, 0.6, (-150, 90)), [turned(hole, 0.6, (-150, 90))]), foot=1.7, top=60.0, fronts=[]),
            dict(shape=Polygon(turned([(0, 0), (1, 0), (1, 1), (0, 1)], 1.1, (-200, 40))), foot=0, top=3.0, fronts=[])]
    town(work / "town-b", slab)
    chosen = {"way/0": {"style": "slab", "palette": "cold"}, "way/1": "terrace"}
    for name, houses, choice in (("a", row, {}), ("b", slab, chosen)):
        out = work / f"fronts-{name}"
        first = bake(work / f"town-{name}", STYLES, choice, out)
        bytes_ = (out / "records.bin").read_bytes()
        assert bake(work / f"town-{name}", STYLES, choice, out) == first and (out / "records.bin").read_bytes() == bytes_, "not the same twice"
        # What throws the shadow of a house from far off: every wall as high as the house, half a metre inside it.
        boxes = np.fromfile(out / "boxes.bin", "<f4").reshape(-1, 6)
        for x0, z0, x1, z1, top, foot in boxes:
            long = math.hypot(x1 - x0, z1 - z0)
            p = Point((x0 + x1) / 2 - (z1 - z0) / long * 0.05, (z0 + z1) / 2 + (x1 - x0) / long * 0.05)
            assert any(h["shape"].contains(p) and abs(h["top"] - top) < 0.01 and abs(h["foot"] - foot) < 0.01 for h in houses), ("a box beside its house", x0, z0, x1, z1, top)
        assert abs(sum(math.hypot(b[2] - b[0], b[3] - b[1]) for b in boxes) / sum(h["shape"].length for h in houses) - 1) < 0.02, ("walls without a box", sum(math.hypot(b[2] - b[0], b[3] - b[1]) for b in boxes), [round(h["shape"].length, 1) for h in houses], len(boxes))
        print(name, first["houses"], "houses,", check(work / f"town-{name}", houses, out, choice), "strips,", first["cells"], "cells")
    # Houses of a row do not look into each other: a wall against a taller neighbour has no window.
    index, records = json.loads((work / "fronts-a/index.json").read_text()), np.fromfile(work / "fronts-a/records.bin", "<f4").reshape(-1, FIELDS)
    open_ = {index["kinds"].index(k) for k in ("sash", "door")}
    between = [r for r in [r for s in index["sections"] for r in records[s["strips"][0]:s["strips"][0] + s["strips"][1]]] if int(r[12]) in open_ and abs(r[2]) > 0.9]
    assert not between, "a window in a party wall"
    assert sum(int(r[12]) == index["kinds"].index("door") for r in records) == 18
    assert len(tidy(np.array(ring, float))) == 6
    # A wall as long as one that was read off a photograph has its bays, in its order and stretched to fit. The others repeat.
    index, records = json.loads((work / "fronts-b/index.json").read_text()), np.fromfile(work / "fronts-b/records.bin", "<f4").reshape(-1, FIELDS)
    bays = [r for r in records if int(r[12]) == index["kinds"].index("bay")]
    assert np.allclose(sorted(float(b[16]) for b in bays), [3 * w / 18.5 for w in (18.1, 22, 22, 22)], atol=0.02), [float(b[16]) for b in bays]
    (work / "fronts-styles.json").write_text(json.dumps(STYLES))
    print("PASS fronts of two quarters")


def dress(work, towns):
    """Fronts for towns of tests/streets.py, for tests/anka_ruins.gd and to play in: WORK/dressed/fronts-styles.json and a folder for each town, with its styles."""
    out = Path(work) / "dressed"
    out.mkdir(exist_ok=True)
    (out / "fronts-styles.json").write_text(json.dumps(STYLES))
    for name in towns:
        bake(Path(work) / name, STYLES, {}, out / name)
        (out / name / "styles.json").write_text(json.dumps(STYLES))


if __name__ == "__main__":
    if len(sys.argv) > 2: dress(sys.argv[1], sys.argv[2:])
    else: main(sys.argv[1])
