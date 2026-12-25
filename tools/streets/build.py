"""A piece of a town from its map: python3 -m tools.streets.build MAP_FOLDER OUT [RULES.json] [CHANGES.json]

MAP_FOLDER is what fetch.py filled, with heights.json beside it if the ground is not level. README.md says what
comes out. The same input gives the same files.
"""
import json
import math
import os
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

from tools.solids.glb import save
from . import stamp
from .ground import Mesh, Slope, compose, kerb_line, kerbs, paint, picture
from .town import HERE, Map, buildings, cut, lanes, less, narrow, network, only, polygons, pull_back

VERSION = 1
MADE = "atum-world tools/streets"


def surveyed(folder):
    """The heights beside the map: heights.json, or else heights.npz as tools/measuring/ground.py writes it."""
    if (folder / "heights.json").exists():
        read = json.loads((folder / "heights.json").read_text())
        y, x, z, cell = np.asarray(read["y"], float).reshape(read["rows"], read["columns"]), read["x"], read["z"], read["cell"]
    elif (folder / "heights.npz").exists():
        with np.load(folder / "heights.npz") as got:
            if "at" not in got: raise SystemExit("heights.npz does not say where it lies. Make it again")
            y, (x, z), cell = got["height"].astype(float), got["at"].tolist(), float(got["step"])
    else: return None
    if not np.isfinite(y).all(): raise SystemExit(f"The heights beside the map have holes: {np.count_nonzero(~np.isfinite(y))} points know none")
    return dict(cell=cell, x=x, z=z, rows=y.shape[0], columns=y.shape[1], y=y)


def cropped(of, box):
    """The cells of it that the box touches."""
    x0, z0, x1, z1 = box
    i, j = max(math.floor((x0 - of["x"]) / of["cell"]), 0), max(math.floor((z0 - of["z"]) / of["cell"]), 0)
    y = of["y"][j:math.ceil((z1 - of["z"]) / of["cell"]) + 1, i:math.ceil((x1 - of["x"]) / of["cell"]) + 1]
    return dict(cell=of["cell"], x=of["x"] + i * of["cell"], z=of["z"] + j * of["cell"], rows=y.shape[0], columns=y.shape[1], y=y)


def merged(base, more):
    return {**base, **{k: merged(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v for k, v in more.items()}}


def fronts(houses, streets):
    """Every wall that faces a street, with the name of it: where a real house front belongs."""
    tree = STRtree([s[0] for s in streets]) if streets else None
    for house in houses:
        house["fronts"], ring = [], np.array(house["shape"].exterior.coords if house["shape"].geom_type == "Polygon" else max(house["shape"].geoms, key=lambda g: g.area).exterior.coords)
        for a, b in zip(ring, ring[1:]):
            long = np.hypot(*(b - a))
            if long < 1.5 or tree is None: continue
            middle = LineString([a, b]).centroid
            line, name, half = streets[tree.nearest(middle)]
            if line.distance(middle) > half + 12: continue
            to = np.array(line.interpolate(line.project(middle)).coords[0]) - (a + b) / 2
            out = np.array([-(b - a)[1], (b - a)[0]]) / long
            if not house["ccw"]: out = -out
            if out @ to < 0.7 * np.hypot(*to): continue
            # Seen from the street, from left to right.
            p, q = (a, b) if out @ np.array([-(b - a)[1], (b - a)[0]]) > 0 else (b, a)
            house["fronts"].append([*np.round(p, 2).tolist(), *np.round(q, 2).tolist(), name])


def grounds(town, rules, roads):
    """The outlines of schools, temples and the like with their names, for tools/grounds: whatever `plots` in the rules asks for by its tags, with the footways that the map has in them. A house that has the tag itself is no ground."""
    out, foot = [], [r.line for r in roads if r.foot and r.tags.get("footway") != "sidewalk"]
    for kind, wanted in rules.get("plots", {}).items():
        for name, tags, shape in town.areas(wanted):
            if "building" in tags or any(p["id"] == name for p in out): continue
            for p in polygons(shape.intersection(town.box)):
                if p.area < rules["plot_area"]: continue
                ring = lambda r: np.round(np.array(r.coords)[:-1], 2).tolist()
                walks = [np.round(np.array(l.coords), 2).tolist() for f in foot if f.intersects(p) for c in [f.intersection(p)] for l in getattr(c, "geoms", [c]) if l.geom_type == "LineString" and l.length > 4]
                out.append(dict(id=name, kind=kind, name=tags.get("name", ""), ring=ring(p.exterior), **({"holes": [ring(h) for h in p.interiors]} if p.interiors else {}), **({"walks": walks} if walks else {})))
    return out


def made_here(out):
    """The files of an earlier town in that folder, or None if there is none. Its own town.json says so, and names them."""
    try: plan = json.loads((out / "town.json").read_text())
    except (OSError, ValueError): return None
    if not isinstance(plan, dict) or plan.get("made") != MADE: return None
    return [p for name in ("town.json", "network.json", "buildings.json", "levels.bin", "walls.bin", *(["land.bin"] if plan.get("land") else []), *(s["id"] + ".glb.bin" for s in plan["sections"])) if (p := out / name).is_file()]


def replace(old, out, target):
    """The new files over the old ones, then away with what is left of those. town.json or bridge.json, which name the rest, come last."""
    new = sorted(out.iterdir(), key=lambda p: p.name in ("town.json", "bridge.json"))
    names = {p.name for p in new}
    for one in new: os.replace(one, target / one.name)
    for one in old:
        if one.name not in names: one.unlink()


def ready(out, folder):
    """The folder above, if a town may go there. Nothing that is not an earlier town is touched."""
    if out.resolve() == folder.resolve(): raise SystemExit("The town needs a folder of its own")
    if out.exists() and (not out.is_dir() or (any(out.iterdir()) and made_here(out) is None)): raise SystemExit(f"{out} holds something else")
    out.parent.mkdir(parents=True, exist_ok=True)
    return out.parent


def build(folder, out, more=None, changes=None):
    folder, out = Path(folder), Path(out)
    above = ready(out, folder)
    rules = merged(json.loads((HERE / "rules.json").read_text()), more or {})
    source = json.loads((folder / "map.json").read_text())
    town = Map(folder / "map.osm", changes)
    town.place(source["box"])
    heights = surveyed(folder)
    made = lanes(town, rules)
    if rules["country"]:
        if heights is None: raise SystemExit("Open country needs its heights")
        # Only this wants scipy.
        from ..landscape.heights import even, pack
        from .grade import grade
        street, land, own, _ = grade(heights, town, made, rules)
        heights["y"], land = even(street), even(land)
        packed, how = pack(land, own)
    slope = Slope(heights and cropped(heights, town.box.bounds), rules["slope_cell"])
    laser = None
    if rules["above"]:
        if not (folder / rules["above"]).is_file(): raise SystemExit(f"There is no {rules['above']} beside the map, and the rules name it for the heights of houses")
        with np.load(folder / rules["above"]) as got: laser = {k: got[k] for k in ("height", "at", "step")}
    houses = buildings(town, rules, laser)
    ground = compose(town, made, houses, rules)
    ground["whole"] = town.own
    rows = network(town, made, rules, ground["solid"])
    for _ in range(4):
        if not pull_back(made, rows): break
        rows = network(town, made, rules, ground["solid"])
    for row in rows: row.pop("on", None)
    overlap = narrow(rows)
    lines = paint(town, made, rules, ground["road"])
    for finish, shape in lines.items():
        for below in {"road", "concrete_road"} & ground["layers"].keys(): ground["layers"][below] = less(ground["layers"][below], shape)
    ground["layers"].update(lines)
    streets = [(r.line, r.name, r.half) for r in made["roads"].values() if r.line.length > 1]
    for h in houses:
        first = next(polygons(h["shape"]))
        h["ccw"] = not first.exterior.is_ccw       # as seen from above: z points south
    fronts(houses, streets)

    target, out = out, Path(tempfile.mkdtemp(prefix="town", dir=above))
    size, sections, levels, walls = rules["section"], [], b"", []
    x0, z0, x1, z1 = town.box.bounds
    for house in houses:
        c = house["shape"].centroid
        # Out of the numbers that buildings.json says, for whoever makes something for the same section.
        house["section"] = (math.floor(round(c.x, 2) / size), math.floor(round(c.y, 2) / size))
        # It stands in the lowest corner of its ground and is as high as it should be above the middle of it.
        ring = np.array([p for g in polygons(house["shape"]) for p in g.exterior.coords])
        house["foot"], house["top"] = float(slope(*ring.T).min()) - 0.3, float(slope(c.x, c.y)) + rules["kerb"] + house["height"]
    cells = {h["section"] for h in houses} | {(i, j) for i in range(math.floor(x0 / size), math.ceil(x1 / size)) for j in range(math.floor(z0 / size), math.ceil(z1 / size))}
    whole, there, at = ground, {}, None
    whole["edge"] = kerb_line(whole)
    for house in houses: there.setdefault(house["section"], []).append(house)
    for i, j in sorted(cells):
        if i != at: at, ground = i, column(whole, i * size, (i + 1) * size)
        tile, meshes, top = box(i * size, j * size, (i + 1) * size, (j + 1) * size), {}, 0.0
        for finish, shape in sorted(ground["layers"].items()):
            part = cut(shape, tile)
            up = cut(part, ground["raised"]) if finish not in ("road", "concrete_road", "water", *lines) else None
            for piece, lift in ((part, 0.0),) if up is None else ((up, rules["kerb"]), (less(part, ground["raised"]), 0.0)):
                if piece.area > 1e-3: meshes.setdefault(finish, Mesh()).level(piece, slope, lift)
        for a, b in kerbs(ground, slope, tile):
            low = [float(slope(*p)) for p in (a, b)]
            meshes.setdefault("kerb", Mesh()).wall(a, b, low, [y + rules["kerb"] for y in low])
        for a, b, low, high in getattr(town, "seams", []):
            if tile.contains(Point((a[0] + b[0]) / 2 + 1e-6, (a[1] + b[1]) / 2 + 1e-6)): meshes.setdefault("ground", Mesh()).wall(a, b, low, high)
        first = len(walls)
        for house in there.get((i, j), []):
            top = max(top, house["top"])
            for p in polygons(house["shape"]):
                # Outlines run so that the outside is on the right.
                for k, ring in enumerate((p.exterior, *p.interiors)):
                    c = np.array(ring.coords)
                    if ring.is_ccw == (k == 0): c = c[::-1]
                    for a, b in zip(c, c[1:]):
                        meshes.setdefault("wall", Mesh()).wall(a, b, [house["foot"]] * 2, [house["top"]] * 2)
                        walls.append([*b, *a, house["top"]])
                meshes.setdefault("roof", Mesh()).level(p, Slope(), house["top"])
        kept = {k: m for k, m in meshes.items() if m.count}
        if not kept: continue
        name = f"s_{i}_{j}"
        pieces = [m.piece(k) for k, m in sorted(kept.items())]
        save(out / (name + ".glb.bin"), name, [Part(p) for p in pieces])
        # A third is left of it.
        (out / (name + ".glb.bin")).write_bytes(zlib.compress((out / (name + ".glb.bin")).read_bytes(), 9))
        data = picture(ground, tile, rules["level_cell"])
        ends = np.concatenate([p[1] for p in pieces])
        sections.append(dict(id=name, at=[i * size, j * size], low=np.round(ends.min(0), 2).tolist(), high=np.round(ends.max(0), 2).tolist(),
                             finishes=[p[0] for p in pieces], triangles=int(sum(len(p[4]) for p in pieces)), levels=[len(levels), len(data)], walls=[first, len(walls) - first]))
        levels += data
    (out / "levels.bin").write_bytes(levels)
    (out / "walls.bin").write_bytes(np.array(walls, "<f4").reshape(-1, 5).tobytes())
    if rules["country"]: (out / "land.bin").write_bytes(packed)
    for row in rows:
        p = slope.along(np.asarray(row["points"]))
        row["points"] = np.round(np.column_stack([p[:, 0], slope(p[:, 0], p[:, 1]), p[:, 1]]), 3).ravel().tolist()
    write(out / "network.json", dict(version=VERSION, side=rules["side"], lanes=rows))
    write(out / "buildings.json", [dict(id=h["id"], name=h["name"], use=h["use"], height=h["height"], known=h["known"], foot=round(h["foot"], 2), top=round(h["top"], 2),
                                        middle=[round(h["shape"].centroid.x, 2), round(h["shape"].centroid.y, 2)], fronts=h["fronts"]) for h in houses])
    trees = [np.round(town.at[k[5:]], 2).tolist() for k, t in town.tags.items() if k.startswith("node/") and t.get("natural") == "tree" and town.box.contains_properly(box(*town.at[k[5:]], *town.at[k[5:]]))]
    drive = [r for r in rows if "junction" not in r]
    plots = grounds(town, rules, made["roads"].values())
    report = dict(
        **({"grounds": len(plots)} if plots else {}),
        streets=len({r["road"] for r in drive}), lanes=len(drive), turns=len(rows) - len(drive), buildings=len(houses),
        heights_known=sum(h["known"] not in ("guess", "estimate") for h in houses), heights_estimated=sum(h["known"] == "estimate" for h in houses), triangles=sum(s["triangles"] for s in sections),
        # Bridges over a street and tunnels, which are not there.
        other_levels=made["skipped"], widths_known=sum(r.known for r in made["roads"].values()),
        # The extract lacks a part of these.
        broken=sorted(town.broken),
        # A car cannot pass here. Either the outline or the width is wrong, or it is an alley.
        tight=[dict(lane=r["id"], name=r["name"], way=made["roads"][r["road"]].ways, clear=r["clear"]) for r in drive if r["clear"] < 2.2],
        # Nor round this corner, though the streets on both sides of it are wide enough.
        corners=[dict(turn=r["id"], names=[rows[r["from"]]["name"], rows[r["next"][0]]["name"]], clear=r["swept"]) for r in rows if "junction" in r and r["swept"] < 2.2 <= min(rows[r["from"]]["swept"], rows[r["next"][0]]["swept"])],
        # The map draws two streets side by side with less between them than their lanes are wide.
        overlap=overlap,
        stuck=[r["id"] for r in drive if not r["next"] and not r["leave"]])
    write(out / "town.json", dict(
        version=VERSION, made=MADE, tools=stamp.tools(), latitude=town.plane.lat, longitude=town.plane.lon, box=[round(v, 2) for v in town.box.bounds], section=size, kerb=rules["kerb"], cell=rules["level_cell"],
        packed=True, slope=None if slope.flat else dict(cell=slope.cell, x=slope.x, z=slope.z, columns=slope.y.shape[1], rows=slope.y.shape[0], **(over(slope, dict(heights, y=land)) if rules["country"] else dict(y=np.round(slope.y, 3).ravel().tolist()))),
        # The rest of the ground, for addons/anka_world/landscape: a height at every point of its grid, then a one for every cell that is drawn here.
        **(dict(land=dict(file="land.bin", **{k: heights[k] for k in ("cell", "x", "z", "columns", "rows")}, **how)) if rules["country"] else {}),
        sections=sections, trees=trees, **({"plots": plots} if plots else {}), report=report, rules=rules, changes=changes or {}, map=source))
    target.mkdir(exist_ok=True)
    old = made_here(target) or []
    if any((target / new.name).exists() and target / new.name not in old for new in out.iterdir()): raise SystemExit(f"{target} holds other files with the names of a town. The new one is in {out}")
    replace(old, out, target)
    out.rmdir()
    return report


def over(slope, land):
    """In open country a street lies on the ground, but for bridges: only where it does not is said, as numbers of points along the rows and their heights."""
    i, j = (round((a - b) / slope.cell) for a, b in ((slope.x, land["x"]), (slope.z, land["z"])))
    ground = land["y"][j:j + slope.y.shape[0], i:i + slope.y.shape[1]]
    at = np.flatnonzero(slope.y != ground)
    return dict(over="land", points=at.tolist(), y=slope.y.ravel()[at].tolist())


class Part(tuple):
    """What tools/solids writes: a finish and its points, normals, layout and triangles."""

    def __new__(cls, p):
        made = super().__new__(cls, p[1:])
        made.finish = p[0]
        return made


def column(ground, x0, x1):
    """The ground between two lines, so that a section is not cut out of the whole town. Exact, so that sections still meet."""
    _, z0, _, z1 = shapely.union_all([ground["whole"].envelope, ground["solid"].envelope]).bounds
    strip = box(x0 - 2, z0 - 2, x1 + 2, z1 + 2)
    near = lambda shape: only(shapely.intersection(shape, strip))
    return {**ground, "layers": {k: near(v) for k, v in ground["layers"].items()}, "edge": shapely.intersection(ground["edge"], strip), **{k: near(ground[k]) for k in ("raised", "road", "solid", "wet", "low")}}


def write(path, what): path.write_text(json.dumps(what, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    if not 3 <= len(sys.argv) <= 5: raise SystemExit(__doc__)
    rules, *rest = [json.loads(Path(p).read_text()) for p in sys.argv[3:]] or [{}]
    # A place whose data/place.json names a finish gets its storeys and widths too, wherever its own rules say nothing.
    try: wanted = json.loads((Path(sys.argv[2]).resolve().parent / "place.json").read_text()).get("finish")
    except (OSError, ValueError, AttributeError): wanted = None
    if wanted:
        # It needs opencv and scipy, which a bare town does not.
        from tools.finish import dress
        rules = merged(dress.pack(wanted["pack"], json.loads((Path(sys.argv[1]) / "map.json").read_text())["box"][0])[1].get("town", {}), rules)
    report = build(sys.argv[1], sys.argv[2], rules, *rest)
    print(json.dumps({k: v if not isinstance(v, list) else len(v) for k, v in report.items()}))
    if report["broken"]: print("in parts only:", ", ".join(report["broken"][:12]))
    if report["other_levels"]: print("left out, on another level:", ", ".join(report["other_levels"][:12]))
    if wanted: print("dressed with stand-ins:", json.dumps(dress.for_place(sys.argv[2]), ensure_ascii=False))
    for one in report["tight"][:12]: print(f"tight: {one['name'] or 'unnamed'} ({', '.join(one['way'])}) leaves {one['clear']} m between buildings")
