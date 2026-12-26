"""Shores and water surfaces of lakes from their outlines.

    from tools.lagoon import shores
    shores(path, [(outline, "lagoon", land)], kinds)

`outline` is a shapely polygon in metres, x east and z south, holes included. `land(x, z)` gives the height of the ground just
outside. `kinds` is {name: {"level": height of the water, "shelf": [[metres from the edge, height], ...], "depth": deepest}}.
The shelf starts at the land and goes down inside the outline, so that nothing outside it has to be cut again.
"""
import mapbox_earcut
import numpy as np
import shapely

from ..planting.mesh import Mesh, save


def _parts(shape):
    if shape.is_empty: return
    if shape.geom_type == "Polygon": yield shape
    elif hasattr(shape, "geoms"):
        for one in shape.geoms: yield from _parts(one)


def _flat(shape):
    """Corners and triangles of a polygon with holes."""
    rings = [np.array(r.coords)[:-1] for r in (shape.exterior, *shape.interiors)]
    rings = [r for r in rings if len(r) > 2]
    at = np.concatenate(rings)
    tri = np.asarray(mapbox_earcut.triangulate_float64(at, np.cumsum([len(r) for r in rings]).astype(np.uint32)), int).reshape(-1, 3)
    # Seen from above: x east, z south, so a face that looks up runs the other way round than on paper.
    a, b, c = at[tri[:, 0]], at[tri[:, 1]], at[tri[:, 2]]
    turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    tri[turn > 0] = tri[turn > 0][:, ::-1]
    return at, tri


def _belts(outline, steps, soft=0.0):
    """The outline cut into belts by distance from its edge: (belt, nearer, farther). `soft` rounds the corners that a map gives a beach."""
    now = outline
    for a, b in zip(steps, steps[1:]):
        round_ = soft * min(b / 2.0, 1.0)
        inner = outline.buffer(-b - round_, quad_segs=6).buffer(round_, quad_segs=6).simplify(0.03) if b < 1e6 else shapely.Polygon()
        inner = inner.intersection(now) if not inner.is_empty else inner
        yield now.difference(inner), a, b
        if inner.is_empty: return
        now = inner


def shores(path, lakes, kinds):
    meshes, count = {}, 0
    for n, (outline, kind, land) in enumerate(lakes):
        row = kinds[kind]
        shelf, level = np.array(row["shelf"], float), row["level"]
        outline = shapely.segmentize(outline, 6.0)
        sand, water = Mesh(), Mesh()
        edge = shapely.boundary(outline)
        # A narrow ditch has no room for the whole shelf: it is squeezed.
        width = 2 * outline.area / max(outline.length, 1e-6)
        fit = min(1.0, 0.42 * width / shelf[-1, 0])
        run, high = shelf[:, 0] * fit, shelf[:, 1]
        steps = [*np.unique(np.concatenate([run, [0]])), 1e9]
        soft = min(row.get("soft", 0.0), width / 6)
        for belt, a, b in _belts(outline, steps, soft):
            if b > 1e6: break
            for p in _parts(belt):
                if p.area < 1e-4: continue
                at, tri = _flat(p)
                off = shapely.distance(shapely.points(at), edge)
                y = np.interp(off, run, high)
                top = land(at[:, 0], at[:, 1])
                y = np.where(off < 0.02, top, np.minimum(y, top))
                steep = np.interp((a + b) / 2, (run[1:] + run[:-1]) / 2, np.diff(high) / np.maximum(np.diff(run), 1e-3))
                # Uphill is away from the water: from the spot to its nearest point on the edge.
                near = shapely.get_coordinates(shapely.shortest_line(shapely.points(at), edge)).reshape(-1, 2, 2)
                way = near[:, 1] - near[:, 0]
                size = np.linalg.norm(way, axis=1, keepdims=True)
                mid = np.array(p.representative_point().coords[0])
                way = np.where(size > 0.02, way / np.maximum(size, 1e-6), 0)
                normal = np.column_stack([way[:, 0] * steep, np.ones(len(at)), way[:, 1] * steep])
                sand.add(np.column_stack([at[:, 0], y, at[:, 1]]), normal, np.column_stack([off, y]), [1, 1, 1, 1], tri)
        # Where the shelf goes under is where the water begins. A little more, so that lapping never bares the edge.
        first = float(np.interp(-level, -high, run)) if high[-1] < level else 0.0
        begin = max(first - 0.8 * fit, 0.0)
        pond = outline.buffer(-begin, quad_segs=4) if begin > 0 else outline
        deepest, far = row["depth"], row.get("reach", 14.0)
        floor_ = lambda d: np.where(d < run[-1], np.interp(d, run, high), high[-1] - (deepest + high[-1] - level) * (1 - np.exp(-(d - run[-1]) / far * 2.2)))
        # A shelf that breaks off keeps its edge: a ring lies wherever the bed would be 20 cm off the straight line between its ends.
        breaks = [r - begin for r, y in zip(run, high) if first < r < run[-1] and abs(y - np.interp(r, [first, run[-1]], [level, high[-1]])) > 0.2]
        rings = [*breaks, 0, first - begin + 0.02, run[-1] - begin, run[-1] - begin + 2, run[-1] - begin + 5, run[-1] - begin + 10, run[-1] - begin + 18, run[-1] - begin + 30, 1e9]
        for q in _parts(pond):
            for belt, a, b in _belts(q, sorted({round(max(r, 0), 3) for r in rings})):
                for p in _parts(belt):
                    if p.area < 1e-4: continue
                    at, tri = _flat(p)
                    off = shapely.distance(shapely.points(at), edge)
                    water.add(np.column_stack([at[:, 0], np.full(len(at), level), at[:, 1]]), [0, 1, 0], np.column_stack([off - first, level - floor_(off)]), [1, 1, 1, 1], tri)
        meshes[f"{kind}_{n}"] = {kind + " shore": sand, kind: water}
        count += sand.triangles + water.triangles
    save(path, meshes)
    return count
