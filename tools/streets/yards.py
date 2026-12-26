"""Yards along a road: what lies between its pavement and its houses, drawn roughly over an aerial photograph and fitted to what stands there.

    python3 -m tools.streets.yards yards.json plan.json          the plan, which tools/streets/lot.py cuts:
    python3 -m tools.streets.lot make plan.json none.json lot.json

Metres along a line and out from it to one side, as in lot.py. A yard is drawn as a few corners, over its houses and into the hill. This takes the houses out of it, the hill that rises over it and
the trees that grow in it, leads its entrances over the pavement down to the road, sets a low wall where it was dug into the hill, and leaves out every stall in which a car would stand in one of them.

yards.json:
  line, side     as in lot.py
  pavement       [kerb, back]   metres out. Yards begin at its back
  apron          [-0.25, 0.45]   metres from the kerb between which an entrance comes down to the road: into a pavement that is drawn with its kerb lowered. [-0.45, 0] for one whose kerb runs through
  high           {"yard": 0.085, "road": 0.004, "wall": 0.5}   over the line. The wall over the yard, 0 for none
  yards          [{"name", "finish", "outline": [[along, out], ...], "entrances": [[a, b], ...], "rows": as in lot.py without a sheet, "drive": true, "tone"}]
                 An entrance is 5 m wide or more. A yard without one is walked on and not driven into. Of two that lie on each other the first keeps the place.
                 `tone`: how light it is against its finish, 1 as it is
  fronts         {"finish", "deep": 5, "of": [[x, z, x, z], ...]}   shop fronts in the world, feet of their two ends: the ground from the pavement to each is paved, if it is no deeper
  rings          [[[x, z], ...], ...]   outlines of what stands there, in the world
  ground         {"height": [[...]], "at": [x, z], "step"} or the name of an .npz with these   the ground that is drawn, rows to the south. Without it the yards end where they were drawn
  trunks         [[x, z, radius], ...]   each gets a pit of bare ground, 0.5 m wider
  car            [5.3, 2.1]   metres that the longest one takes up in its stall, with some to stand askew
  grain          as in lot.py

Needs numpy, scipy, shapely and mapbox_earcut.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from tools.streets.lot import Line, polygons, stalls

LEAST = 6.0     # square metres of a yard, and
NARROW = 1.2    # metres: what is smaller or narrower is a sliver between a house and its neighbour
DEEP = 5.0      # metres that somebody who turns in should have before them


def flat(line, points):
    along, out = line.back(*np.asarray(points, float).T)
    return np.stack([along, out], -1)


def outline(line, ring):
    """A ring of the world along and out, or None for one that lies nowhere along the line. A long wall bends with the road."""
    at = np.asarray(Polygon(ring).buffer(0).segmentize(4.0).exterior.coords) if Polygon(ring).is_valid else np.asarray(ring, float)
    at = flat(line, at)
    if not np.isfinite(at).all(): return None
    shape = Polygon(at).buffer(0)
    return None if shape.is_empty else shape


def risen(line, ground, over, within):
    """Where the drawn ground stands higher than `over` metres over the line, in squares of half a metre."""
    from scipy.ndimage import map_coordinates

    if isinstance(ground, str): ground = dict(np.load(ground))
    high, (x0, z0), step = np.asarray(ground["height"], float), ground["at"], float(ground["step"])
    west, south, east, north = within.bounds
    s, d = np.meshgrid(np.arange(west, east + 0.5, 0.5), np.arange(south, north + 0.5, 0.5))
    inside = shapely.contains_xy(within.buffer(0.8), s, d)
    s, d = s[inside], d[inside]
    x, z = line.world(s, d).T
    up = map_coordinates(high, [(z - z0) / step, (x - x0) / step], order=1, mode="nearest") - line.height(s)
    cells = shapely.box(s - 0.25, d - 0.25, s + 0.25, d + 0.25)[up > over]
    # A little wider, and then straight past the steps of its squares: a wall along it has few corners.
    return unary_union(cells).buffer(0.45, join_style="mitre").simplify(0.6).buffer(0) if len(cells) else Polygon()


def tidy(shape):
    """Without slivers and splinters."""
    shape = shape.buffer(-NARROW / 2, join_style="mitre").buffer(NARROW / 2, join_style="mitre").intersection(shape).simplify(0.08)
    return unary_union([p for p in polygons(shape) if p.area > LEAST])


def whole(shape):
    """Its polygons with corners at whole millimetres, and none that this folds over itself."""
    return polygons(shapely.set_precision(shape, 0.001))


def rings(shape):
    return {"outline": np.round(shape.exterior.coords[:-1], 3).tolist(), "holes": [np.round(r.coords[:-1], 3).tolist() for r in shape.interiors]}


def bodies(row, line, car):
    """What a car takes up in each stall of a row, in the world: on the inside of a bend a metre along is less than one."""
    middles, nose, _ = stalls(row)
    out = []
    for s, d in middles:
        here, way, away = line.frame(s)
        ahead = way * nose[0] + away * nose[1]
        ahead /= np.linalg.norm(ahead)
        aside = np.array([-ahead[1], ahead[0]])
        out.append(Polygon([here + away * d + ahead * a * car[0] / 2 + aside * b * car[1] / 2 for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]))
    return out


def runs(row, room, line, car, stood):
    """The row in pieces of stalls that a car has room in, whole ones only, and beside those that are in `stood` already. Theirs are added."""
    fits = []
    for body in bodies(row, line, car):
        there = outline(line, body.exterior.coords)
        good = there is not None and room.covers(there) and not any(body.intersection(other).area > 0.02 for other in stood)
        if good: stood.append(body)
        fits.append(good)
    first, out = "across" if "across" in row else "along", []
    for k, good in enumerate(fits):
        if not good: continue
        if k and fits[k - 1]: out[-1]["count"] += 1
        else: out.append({**{a: b for a, b in row.items() if a != "closed"}, first: round(row[first] + k * row["pitch"], 3), "count": 1})
        if k in row.get("closed", []): out[-1].setdefault("closed", []).append(out[-1]["count"] - 1)
    return out, len(fits)


def depth(a, b, foot, back, free, stood, wide):
    """How far behind the pavement a car comes that turns straight in at the best place of an entrance, past everything that stands there."""
    best = 0.0
    for s in np.linspace(a + wide / 2 + 0.1, b - wide / 2 - 0.1, max(2, math.ceil((b - a) / 0.25))):
        lane = box(s - wide / 2, foot, s + wide / 2, back + 30)
        held = [lane.difference(free.buffer(0.02))] + [lane.intersection(one) for one in stood]
        best = max(best, min([one.bounds[1] for one in held if one.area > 0.01], default=back + 30) - back)
    return best


def lay(plan):
    line = Line(plan["line"], plan.get("side", 1))
    kerb, back = plan["pavement"]
    foot, crown = (kerb + a for a in plan.get("apron", (-0.25, 0.45)))
    high = {"yard": 0.085, "road": 0.004, "wall": 0.5, **plan.get("high", {})}
    houses = unary_union([shape for shape in (outline(line, ring) for ring in plan.get("rings", [])) if shape is not None])
    fronts = plan.get("fronts", {})
    paved = []
    for x0, z0, x1, z1 in fronts.get("of", []):
        (a, c), (b, d) = flat(line, [[x0, z0], [x1, z1]])
        if not np.isfinite([a, b, c, d]).all() or max(c, d) > back + fronts.get("deep", 5) or min(c, d) < back + 0.2: continue
        paved.append(Polygon([(a, back), (b, back), (b, d), (a, c)]).buffer(0))
    drawn = [{**one, "shape": Polygon(one["outline"])} for one in plan["yards"]]
    for one in drawn:
        if not one["shape"].is_valid: raise SystemExit(f"The outline of {one.get('name', 'a yard')} crosses itself")
        for a, b in one.get("entrances", []):
            if b - a < 5: raise SystemExit(f"An entrance of {one.get('name', 'a yard')} is {b - a:.1f} m wide, and a car needs 5")
    if paved: drawn.append({"name": "fronts", "finish": fronts["finish"], "shape": unary_union(paved).buffer(0.4, join_style="mitre").buffer(-0.4, join_style="mitre")})
    before = LineString([(-1e5, 0), (1e5, 0)]).buffer(back, cap_style="flat")
    trunks = [Point(*at).buffer(r + 0.5, quad_segs=3) for at, r in zip(flat(line, [t[:2] for t in plan["trunks"]]), [t[2] for t in plan["trunks"]]) if np.isfinite(at).all()] if plan.get("trunks") else []
    pits = shapely.STRtree(trunks) if trunks else None
    car = plan.get("car", (5.3, 2.1))
    parked = []
    taken, out, told = Polygon(), {"areas": [], "faces": [], "rows": []}, []
    for one in drawn:
        shape = one["shape"].difference(before).difference(houses).difference(taken)
        hill = risen(line, plan["ground"], high["yard"] - 0.05, shape) if plan.get("ground") is not None and not shape.is_empty else Polygon()
        shape = tidy(shape.difference(hill))
        if shape.is_empty:
            told.append((one.get("name"), 0, 0, 0))
            continue
        taken = taken.union(shape)
        holes = unary_union([trunks[k] for k in pits.query(shape, "intersects")]) if pits else Polygon()
        room = shape.difference(holes)
        # The wall stands on the edge that the hill comes to, just inside of it.
        wall = Polygon()
        if high["wall"] > 0 and not hill.is_empty:
            wall = tidy_wall(shape.difference(shape.buffer(-0.22, join_style="mitre")).intersection(hill.buffer(0.45, join_style="mitre")))
            room = room.difference(wall)
        gates = [(a, b) for a, b in one.get("entrances", []) if shape.buffer(0.1).intersects(box(a, back, b, back + 1))]
        # An entrance goes round what stands in it as a yard does, and only what hangs together with the road leads anywhere.
        ways = []
        for a, b in gates:
            way = box(a, foot, b, back).difference(houses)
            if pits: way = way.difference(unary_union([trunks[k] for k in pits.query(way, "intersects")]))
            ways.append(unary_union([p for p in whole(way) if p.bounds[1] < foot + 0.01 and p.area > 0.5]))
        for piece in whole(room):
            if piece.area < 0.5: continue
            # Only what a car comes to from an entrance is driven on.
            reached = bool(one.get("drive", True)) and any(piece.buffer(0.05).intersection(way).length > 1 for way in ways)
            out["areas"].append({"finish": one["finish"], "sheet": "yard", **rings(piece), "drive": reached, "walk": True, **({"tone": float(one["tone"])} if "tone" in one else {})})
        # In two pieces, or the ramp would run on to the next line of the grain.
        for way in ways:
            for near, far_ in ((foot, crown), (crown, back)):
                out["areas"].extend({"finish": one.get("ramp", "concrete"), "sheet": "way", **rings(piece), "drive": True, "walk": True, "tone": False} for piece in whole(way.intersection(box(-1e5, near, 1e5, far_))) if piece.area > 0.01)
        for piece in whole(wall):
            if piece.area < 0.1: continue
            out["areas"].append({"finish": "wall", "sheet": "wall", **rings(piece), "drive": False, "walk": False})
            # Upright faces are seen from the left of their line: round the outside clockwise, round a hole the other way.
            piece = shapely.geometry.polygon.orient(piece, -1)
            for ring in (piece.exterior, *piece.interiors): out["faces"].append({"finish": "wall", "line": np.round(ring.coords, 3).tolist(), "top": "wall", "bottom": high["wall"] + 0.3})
        many, of, own = 0, 0, []
        for row in one.get("rows", []):
            some, all_ = runs({"paint": "white", **row, "sheet": "yard"}, room, line, car, parked)
            out["rows"] += some
            many, of = many + sum(r["count"] for r in some), of + all_
            own += [outline(line, body.exterior.coords) for piece in some for k, body in enumerate(bodies(piece, line, car)) if k not in piece.get("closed", [])]
        for (a, b), way in zip(gates, ways):
            deep = depth(a, b, foot, back, room.union(way), own, car[1])
            if one.get("drive", True) and deep < DEEP: print(f"{one.get('name')}: who turns in between {a} and {b} comes {deep:.1f} m far", file=sys.stderr)
        told.append((one.get("name"), round(shape.area), many, of))
    if not out["areas"]: raise SystemExit("Nothing is left of any yard")
    far = float(line.along[-1])
    sheets = {"road": {"level": high["road"]}, "yard": {"level": high["yard"]}, "wall": {"level": high["yard"] + high["wall"]},
              "way": {"level": high["yard"], "meets": [{"sheet": "road", "along": [-1e4, far + 1e4], "out": [foot, crown]}]}}
    return {"line": plan["line"], "side": plan.get("side", 1), "sheets": sheets, "grain": plan.get("grain", [4.0, 2.0]), **out}, told


def tidy_wall(shape):
    shape = shape.buffer(0.05, join_style="mitre").buffer(-0.05, join_style="mitre").simplify(0.03)
    return unary_union([p for p in polygons(shape) if p.area > 0.4])


def main():
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    plan, told = lay(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(plan, separators=(",", ":")) + "\n")
    for name, area, many, of in told: print(f"{name}: {area} square metres, {many} of {of} stalls" if area else f"{name}: nothing is left of it")


if __name__ == "__main__": main()
