"""Drives down a road that was built, with a ruler: python3 -m tools.streets.profile ROAD.json SOURCES STRETCHES KEY=VALUE [--steep 0.15]

Names whatever is missing of it and where it is steeper over eight metres than a road can be. Both are faults of a map or of a tool that nobody sees on a picture from the wrong side: a bridge that
was left out, or one whose end hangs over the slope below its bank. Then it asks whether the lanes lead from one line to the next, both ways. Ends with 1 if there is anything wrong.

ROAD.json is the list of onward.py, SOURCES/ID/map the maps of its stretches with their corrections, STRETCHES/ID/town what build.py made of them. KEY=VALUE is the tag that the road's ways have on
the map, as "ref=CA 1".
"""
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point

from .bridge import grids
from .town import Map


def beside(lanes, drawn, at):
    """The lanes of the road at a place. Photographs move it some metres off its line on the map: it is the nearest one, with its other side and the lanes that touch it, and not another road beside it."""
    lines, sides = [LineString(p) for p in drawn], {}
    off = [line.distance(at) for line in lines]
    for k in sorted(range(len(lines)), key=off.__getitem__):
        if off[k] >= min(12, min(off) + 5): break
        s = lines[k].project(at)
        a, b = (np.array(lines[k].interpolate(max(v, 0)).coords[0][:2]) for v in (s - 1, s + 1))
        way = (b - a) / max(np.hypot(*(b - a)), 1e-9)
        if not sides: ahead = way
        # What crosses it there is neither side of it.
        if abs(way @ ahead) < 0.7: continue
        same = sides.setdefault(bool(way @ ahead > 0), [])
        if same:
            own = lines[same[0]]
            if own.interpolate(own.project(at)).distance(lines[k]) > (lanes[k]["width"] + lanes[same[0]]["width"]) / 2 + 0.3: continue
        same.append(k)
    return {lanes[k]["id"] for some in sides.values() for k in some}


def profile(row, source, town, tag, steep=0.15):
    """One stretch: metres of road on its own ground, the steepest place as (rise, way, [x, z]), and what is wrong."""
    key, value = tag
    changes = source / "map/changes.json"
    streets = Map(source / "map/map.osm", json.loads(changes.read_text()) if changes.exists() else None)
    streets.place(json.loads((source / "map/map.json").read_text())["box"])
    lost = json.loads((town / "town.json").read_text())["report"]["other_levels"]
    high, _ = grids(town)
    west, north, east, south = row["own"]
    long, worst, wrong = 0, (0.0, None, None), []
    for way, nodes in sorted(streets.ways.items()):
        tags = streets.tags.get(way, {})
        if tags.get(key) != value or tags.get("tunnel", "no") != "no": continue
        spots = streets.line(way)
        if len(spots) < 2: continue
        line = LineString(spots)
        s = np.arange(0, line.length, 2.0)
        p = np.array([line.interpolate(t).coords[0][:2] for t in s])
        here = (p[:, 0] > west) & (p[:, 0] < east) & (p[:, 1] > north) & (p[:, 1] < south)
        if not here.any(): continue
        long += 2 * int(here.sum())
        if way in lost: wrong.append(f"{row['id']}: {way} is missing, {here.sum() * 2} m of it")
        if len(s) < 5: continue
        h = high(p[:, 0], p[:, 1])
        rise = np.where(here[4:] & here[:-4], np.abs(h[4:] - h[:-4]) / 8, 0)
        k = int(rise.argmax())
        if rise[k] > worst[0]: worst = (round(float(rise[k]), 3), way, p[k + 2].round(1).tolist())
        if rise[k] > steep: wrong.append(f"{row['id']}: {way} rises {rise[k]:.0%} at {p[k + 2].round(1).tolist()}")
    # And whether a car finds its way from one end to the other, both ways.
    if len(row.get("on", [])) == 2:
        lanes = json.loads((town / "network.json").read_text())["lanes"]
        drawn = [np.array(l["points"]).reshape(-1, 3)[:, [0, 2]] for l in lanes]
        near = [beside(lanes, drawn, Point(at)) for at in row["on"]]
        after = {l["id"]: l["next"] for l in lanes}
        for a, b, name in ((0, 1, "first to the last"), (1, 0, "last to the first")):
            seen, todo = set(near[a]), list(near[a])
            while todo:
                for two in after[todo.pop()]:
                    if two not in seen: seen.add(two); todo.append(two)
            if not seen & near[b]: wrong.append(f"{row['id']}: no lane leads from its {name} end")
    return long, worst, wrong


if __name__ == "__main__":
    args, steep = sys.argv[1:], 0.15
    if "--steep" in args:
        k = args.index("--steep")
        steep = float(args[k + 1])
        del args[k:k + 2]
    if len(args) != 4 or "=" not in args[3]: raise SystemExit(__doc__)
    bad = []
    for row in json.loads(Path(args[0]).read_text()):
        long, worst, wrong = profile(row, Path(args[1]) / row["id"], Path(args[2]) / row["id"] / "town", args[3].split("=", 1), steep)
        print(f"{row['id']}: {long} m, at most {worst[0]:.1%} over 8 m, at {worst[2]} on {worst[1]}")
        bad += wrong
    print("\n".join(bad) or "All of it is there, and nowhere is it too steep")
    sys.exit(bool(bad))
