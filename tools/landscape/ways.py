"""Where roads, bridges and houses of the map lie, on the grid of a picture."""
import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

from ..streets.town import Map, Plane


def under(folder, size, at, step, wide, houses=False, also=None):
    """True for every cell whose middle lies under a way, or in a house, or in an area that `also(tags)` gives metres for. The middle of the first cell is `at`. `wide(tags)`
    gives metres to either side of a way's middle, 0 to leave it out, and `also` metres around the area, None to leave it out."""
    folder = Path(folder)
    changes = folder / "changes.json"
    town = Map(folder / "map.osm", json.loads(changes.read_text()) if changes.is_file() else None)
    town.place(json.loads((folder / "map.json").read_text())["box"])
    out = np.zeros(size, bool)
    def fill(shape):
        x0, z0, x1, z1 = shape.bounds
        i0, j0 = max(math.ceil((x0 - at[0]) / step), 0), max(math.ceil((z0 - at[1]) / step), 0)
        i1, j1 = min(math.floor((x1 - at[0]) / step) + 1, size[1]), min(math.floor((z1 - at[1]) / step) + 1, size[0])
        if i0 >= i1 or j0 >= j1: return
        x, z = np.meshgrid(at[0] + np.arange(i0, i1) * step, at[1] + np.arange(j0, j1) * step)
        out[j0:j1, i0:i1] |= shapely.intersects_xy(shape, x, z)
    for way in town.ways:
        tags = town.tags.get(way, {})
        if "highway" not in tags and not (houses and "building" in tags): continue
        line = town.line(way)
        if "building" in tags and houses and len(line) > 2: fill(shapely.make_valid(Polygon(line)))
        r = wide(tags) if "highway" in tags else 0
        if r > 0 and len(line) > 1: fill(LineString(line).buffer(r))
    # Areas in several pieces and with holes are relations, and may have no tag on any of their ways.
    areas = {name: also(tags) for name, tags in town.tags.items() if not name.startswith("node/")} if also else {}
    # An outline may have the tag as well, and knows nothing of the holes.
    outlines = {way for name in areas if areas[name] is not None for way, role in town.relations.get(name, []) if role != "inner"}
    for name, more in areas.items():
        if name in outlines: continue
        shape = town.area(name) if more is not None else None
        if shape is not None: fill(shape.buffer(more) if more else shape)
    return out


def beyond(folder, size, at, step, wide, most):
    """How far the middle of every cell lies beyond the strips that `under` fills, in metres: 0 in them, and `most` for all that is as far or farther."""
    folder = Path(folder)
    changes = folder / "changes.json"
    town = Map(folder / "map.osm", json.loads(changes.read_text()) if changes.is_file() else None)
    town.place(json.loads((folder / "map.json").read_text())["box"])
    out = np.full(size, float(most))
    for way in town.ways:
        tags, line = town.tags.get(way, {}), town.line(way)
        r = wide(tags) if "highway" in tags else 0
        if not r > 0 or len(line) < 2: continue
        # Piece by piece: a long road has few cells beside it and many in the box around it.
        for a, b in zip(line, line[1:]):
            low, high = np.minimum(a, b) - r - most, np.maximum(a, b) + r + most
            i0, j0 = (max(math.ceil((low[k] - at[k]) / step), 0) for k in (0, 1))
            i1, j1 = (min(math.floor((high[k] - at[k]) / step) + 1, size[1 - k]) for k in (0, 1))
            if i0 >= i1 or j0 >= j1: continue
            x, z = np.meshgrid(at[0] + np.arange(i0, i1) * step - a[0], at[1] + np.arange(j0, j1) * step - a[1])
            u, v = b[0] - a[0], b[1] - a[1]
            t = np.clip((x * u + z * v) / max(u * u + v * v, 1e-12), 0, 1)
            out[j0:j1, i0:i1] = np.minimum(out[j0:j1, i0:i1], np.maximum(np.hypot(x - t * u, z - t * v) - r, 0))
    return out


def drawn(folder, ground, houses=(), lines=()):
    """Writes a map folder for a place that has no map of its own, out of what it does have, so that growth.py and its like can work there. `ground` is an .npz with `height`, `at` and `step`,
    `houses` rings and `lines` (kind of road, points), all in the place's metres, z to the south."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    box = [-0.05, -0.05, 0.05, 0.05]
    plane = Plane(0.0, 0.0)
    nodes, ways = [], []
    def way(points, tags):
        first = len(nodes) + 1
        for x, z in points:
            nodes.append(f'<node id="{len(nodes) + 1}" lat="{plane.lat - z / plane.north:.9f}" lon="{plane.lon + x / plane.east:.9f}"/>')
        refs = list(range(first, len(nodes) + 1)) + ([first] if "building" in tags else [])
        ways.append(f'<way id="{len(ways) + 1}">' + "".join(f'<nd ref="{n}"/>' for n in refs) + "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags.items()) + "</way>")
    for ring in houses:
        ring = [tuple(p[:2]) for p in ring]
        way(ring[:-1] if ring[0] == ring[-1] else ring, {"building": "yes"})
    for kind, points in lines: way(points, {"highway": kind})
    (folder / "map.osm").write_text("<osm>\n" + "\n".join(nodes + ways) + "\n</osm>\n")
    (folder / "map.json").write_text(json.dumps({"source": "tools/landscape/ways.py, drawn()", "box": box}) + "\n")
    with np.load(ground) as got: np.savez_compressed(folder / "heights.npz", height=got["height"], at=got["at"], step=got["step"])


def bridged(tags): return tags.get("bridge", "no") != "no"
