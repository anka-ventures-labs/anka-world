"""The shapes round the plots of a town that tools/streets has built, exact: what tools/grounds/plan.py asks for."""
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

from tools.finish.land import SAME, Land, points, section
from tools.fronts import bake

from .plan import Around, plan


def shapes(land, area):
    """{finish: shape} of what the town has drawn on the ground within `area`, out of its triangles."""
    size, found = land.plan["section"], {}
    x0, z0, x1, z1 = area.bounds
    for row in land.plan["sections"]:
        x, z = row["at"]
        if x > x1 or z > z1 or x + size < x0 or z + size < z0: continue
        for finish, parts in section(land.folder / (row["id"] + ".glb.bin")).items():
            name = SAME.get(finish, finish)
            if name in ("wall", "house"): continue
            for at, corners in parts:
                flat = at[corners]
                e, f = flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0]
                up = np.cross(e, f)
                flat = flat[np.abs(up[:, 1]) > np.maximum(0.5 * np.linalg.norm(up, axis=1), 1e-6)]
                found.setdefault(name, []).append(shapely.polygons(flat[:, :, [0, 2]].astype(float)))
    # Triangles meet to a hair, and a union of them has cracks as wide.
    out = {}
    for name, parts in found.items():
        parts = np.concatenate(parts)
        parts = parts[shapely.intersects(parts, area)]
        out[name] = shapely.union_all(shapely.buffer(parts, 0.004, join_style="mitre")).buffer(-0.004, join_style="mitre") if len(parts) else Polygon()
    return out


def around(land, plots, posts=()):
    """All that lies about these plots."""
    area = shapely.union_all([p["shape"].envelope.buffer(45) for p in plots]) if plots else Polygon()
    houses = [(r["shape"], row["id"], r["top"]) for row, r in bake.outlines(land.folder)[1] if r["shape"].intersects(area)]
    streets = []
    for lanes in land.streets().values():
        line = LineString(points(lanes[0]))
        if not line.intersects(area): continue
        # The lanes of a street lie beside each other, some the other way round. Its middle is that of all of them.
        if len(lanes) > 1:
            at = np.linspace(0, 1, max(8, int(line.length / 8)))
            line = LineString(np.mean([shapely.get_coordinates(shapely.line_interpolate_point(LineString(points(l)), at if same(lanes[0], l) else 1 - at, True)) for l in lanes], axis=0))
        streets.append((line, sum(l["width"] for l in lanes) / 2, lanes[0].get("kind") or "residential", lanes[0].get("name") or ""))
    parts = [shapes(land, p["shape"].buffer(30)) for p in plots]
    taken = shapely.union_all([s.buffer(0) for v in parts for k, s in v.items() if k in ("road", "pavement", "kerb", "water")])
    asphalt = shapely.union_all([v["road"].buffer(0) for v in parts if "road" in v])
    return Around(houses, streets, taken, posts, asphalt=asphalt)


def same(a, b):
    p, q = points(a), points(b)
    return (p[-1] - p[0]) @ (q[-1] - q[0]) >= 0


def spelled(rows):
    """`plots` as town.json has them, with shapes."""
    out = []
    for r in rows:
        shape = Polygon(r["ring"], r.get("holes", []))
        out.append({**r, "shape": shape if shape.is_valid else shape.buffer(0)})
    return out


class Bare:
    """As much of a built town as a plan needs, read at once: Land without its picture from above."""
    streets = Land.streets

    def __init__(self, folder):
        self.folder = Path(folder)
        self.plan, self.lanes = json.loads((self.folder / "town.json").read_text()), json.loads((self.folder / "network.json").read_text())["lanes"]


def planned(land, how, posts=None):
    """The plots of a built town, planned by `grounds` of a pack with the place's own words over it. Each has dice of its own, so it comes out the same whoever asks and whenever."""
    kinds = {k: v for k, v in how.get("kinds", {}).items() if v}
    rows = [r for r in [*land.plan.get("plots", []), *how.get("plots", [])] if r["kind"] in kinds]
    # What a place knows of one of them, by its number on the map or its name.
    known = {k: v for k, v in how.get("named", {}).items() if k != "about"}
    if lost := [k for k in known if not any(k in (r.get("id"), r.get("name")) for r in rows)]: raise SystemExit("No ground called " + ", ".join(lost))
    rows = spelled([{**r, "own": known.get(r.get("id")) or known.get(r.get("name"))} for r in rows])
    # A gate keeps clear of the trees that the map has.
    return plan(rows, around(land, rows, land.plan.get("trees", []) if posts is None else posts), kinds) if rows else []
