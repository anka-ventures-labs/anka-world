"""Heights for buildings that the map leaves without: python3 -m tools.streets.raster FOLDER OUT.json [CHANGES.json]

Reads Google's Open Buildings 2.5D (CC BY 4.0, a height for every half metre, from Sentinel-2 at 10 m, Africa,
Latin America, South and South-East Asia, 2016 to 2023) under each outline of FOLDER/map.osm, and writes
corrections that build.py takes: `height`, with `height:from` saying that it is an estimate. CHANGES are
corrections with known heights: they are kept. Needs rasterio and pyproj.

An estimate is good for a skyline, not for a house that somebody stands in front of. The report compares it with every
height in metres that the map knows. In Hanoi the middle of 23 was right within 3 %, while one in ten was half and one
in ten 1.6 times the truth. It stops near 100 m, so all towers look alike: those are listed and left alone.
Heights are compared, not storeys: a lecture hall and a house differ by half in what a storey measures.

Outlines under SMALL are too small for it: kiosks, vents and stair heads stand there with the height of the tower beside
them. Around 1400 of them in Hanoi the open ground had 0.85 of the height of the outline itself, in the middle. Those that
small() finds get HUT and a `height:why`; a narrow house in a row of its like keeps what the raster says.
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely

from .town import Map, number

BUCKET = "https://storage.googleapis.com/open-buildings-temporal-data/v1"
# Above this the raster no longer tells heights apart.
FULL = 80.0
# Below this there was no house yet, or it is too small to see.
LEAST = 2.2
# Square metres. The pictures behind the raster have pixels of 100.
SMALL = 60.0
# What such a thing is given: a kiosk, a guard's room, a transformer.
HUT = 3.0
# No house is higher than this many times its width, unless it leans on another.
SLENDER = 3.0


def tiles(box, year=2023):
    """The rasters that cover the box, as (address, zone)."""
    import re
    import urllib.request
    from pyproj import Transformer
    south, west, north, east = box
    zone = int((west + east) / 2 // 6) + 31 + (32600 if south >= 0 else 32700)
    a, b = Transformer.from_crs(4326, zone, always_xy=True).transform((west, east), (south, north))
    found, marker = [], ""
    get = lambda url: urllib.request.urlopen(url, timeout=60).read().decode()
    names = []
    while True:
        page = get(f"{BUCKET.rsplit('/', 1)[0]}/?prefix=v1/manifests/&marker={marker}")
        names += re.findall(rf"<Key>(v1/manifests/\w+_EPSG_{zone}_{year}_\d\d_\d\d\.json)</Key>", page)
        marker = "".join(re.findall("<NextMarker>(.*?)</NextMarker>", page))
        if not marker: break
    for name in names:
        plan = json.loads(get(f"{BUCKET.rsplit('/', 1)[0]}/{name}"))
        for one in (s for t in plan["tilesets"] for s in t["sources"]):
            at, size = one["affineTransform"], one["dimensions"]
            x0, y1 = at["translateX"], at["translateY"]
            x1, y0 = x0 + size["width"] * at["scaleX"], y1 + size["height"] * at["scaleY"]
            if x0 < a[1] and x1 > a[0] and y0 < b[1] and y1 > b[0]: found.append((plan["uriPrefix"].replace("gs://open-buildings-temporal-data/v1", BUCKET) + one["uris"][0], zone))
    return found


def read(shapes, sources):
    """The middle height and the share of the outline that looks built, for each shape in degrees, or None."""
    import rasterio
    from pyproj import Transformer
    from rasterio.features import geometry_mask
    from rasterio.windows import from_bounds
    told = [None] * len(shapes)
    for address, zone in sources:
        turn = Transformer.from_crs(4326, zone, always_xy=True).transform
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open(address if not str(address).startswith("http") else "/vsicurl/" + address) as d:
            own = [shapely.transform(s, lambda p: np.column_stack(turn(p[:, 0], p[:, 1]))) for s in shapes]
            whole = shapely.box(*d.bounds).intersection(shapely.box(*shapely.total_bounds(own)))
            if whole.is_empty: continue
            w = from_bounds(*whole.bounds, d.transform).round_offsets().round_lengths()
            data, at = d.read((2, 3), window=w), d.window_transform(w)
            for i, s in enumerate(own):
                q = from_bounds(*s.bounds, at).round_offsets().round_lengths()
                (r0, r1), (c0, c1) = q.toranges()
                if told[i] or r0 < 0 or c0 < 0 or r1 > data.shape[1] or c1 > data.shape[2] or r1 - r0 < 2 or c1 - c0 < 2: continue
                inside = ~geometry_mask([s], (r1 - r0, c1 - c0), rasterio.windows.transform(q, at))
                high, there = data[0, r0:r1, c0:c1][inside], data[1, r0:r1, c0:c1][inside]
                keep = high > -1
                if keep.sum() >= 8: told[i] = (float(np.median(high[keep])), float(there[keep].mean()))
    return told


def compare(known):
    """How the raster stands to heights that somebody measured, from (raster, truth)."""
    share = [m / t for m, t in known if t < FULL]
    if not share: return dict(compared=0)
    return dict(compared=len(share), **dict(zip(("tenth", "middle", "ninth_tenth"), np.percentile(share, (10, 50, 90)).round(2).tolist())))


def small(shapes, told, around, stands):
    """Why the raster's height cannot be that of the outline, for each that is too small to be seen, or None.

    shapes in metres, told and around as from read() for the outlines and for the open ground round them, stands: heights known otherwise, or None.
    """
    tree, why = shapely.STRtree(shapes), [None] * len(shapes)
    high = [k or (v[0] if v else 0.0) for k, v in zip(stands, told)]
    for i, s in enumerate(shapes):
        if s.area >= SMALL or stands[i]: continue
        if not told[i] or told[i][0] < LEAST:
            why[i] = "small, and the raster sees nothing there"
            continue
        near = [int(j) for j in tree.query(s, "dwithin", 20.0) if j != i]
        # In a row: wall to wall with something about as high.
        if any(s.distance(shapes[j]) < 0.6 and high[j] >= 0.8 * high[i] and shapes[j].area >= s.area for j in near): continue
        a, b, c = map(np.array, shapely.minimum_rotated_rectangle(s).exterior.coords[:3])
        if high[i] > SLENDER * min(np.hypot(*(b - a)), np.hypot(*(c - b))): why[i] = f"small, and {high[i]:.1f} m would be over {SLENDER:g} times its width"
        elif around[i] and around[i][0] >= 0.8 * high[i] and any(shapes[j].area >= 2 * s.area and high[j] >= 1.3 * high[i] for j in near):
            why[i] = f"small, and its {high[i]:.1f} m are those of a taller neighbour: the open ground around has {around[i][0]:.1f}"
    return why


def heights(folder, changes=None, sources=None):
    folder, changes = Path(folder), json.loads(json.dumps(changes or {}))
    box = json.loads((folder / "map.json").read_text())["box"]
    town = Map(folder / "map.osm", changes)
    town.place(box)
    plane, sources = town.plane, sources or tiles(box)
    globe = lambda s: shapely.transform(s, lambda p: np.column_stack((p[:, 0] / plane.east + plane.lon, plane.lat - p[:, 1] / plane.north)))
    rows = [(n, t, s) for n, t, s in town.areas(["building"]) if s.intersects(town.box)]
    shapes = [r[2] for r in rows]
    told, tree = read([globe(s) for s in shapes], sources), shapely.STRtree(shapes)
    # Open ground within six metres of what is small, a metre clear of every outline.
    rings = {i: s.buffer(6).difference(shapely.union_all([shapes[j].buffer(1) for j in tree.query(s, "dwithin", 8.0)])) for i, s in enumerate(shapes) if s.area < SMALL}
    rings = {i: r for i, r in rings.items() if r.area > 25}
    around = dict(zip(rings, read([globe(r) for r in rings.values()], sources) if rings else []))
    stands = [number(t.get("height")) or (number(t.get("building:levels")) or 0) * 3.3 or None for _, t, _ in rows]
    odd = small(shapes, told, [around.get(i) for i in range(len(rows))], stands)
    out, tall, unseen, count = changes.setdefault("tags", {}), [], 0, 0
    for (name, tags, _), v, why in zip(rows, told, odd):
        if number(tags.get("building:levels")) or number(tags.get("height")): continue
        if why: out.setdefault(name, {}).update({"height": str(HUT), "height:from": "estimate", "height:why": why})
        elif not v or v[0] < LEAST: unseen += 1
        elif v[0] >= FULL: tall.append(name)
        else:
            out.setdefault(name, {}).update({"height": str(round(v[0], 1)), "height:from": "estimate"})
            count += 1
    known = [(v[0], number(t["height"])) for (_, t, _), v in zip(rows, told) if v and v[0] >= LEAST and number(t.get("height")) and "height:from" not in t]
    changes["raster"] = {**compare(known), "estimated": count, "unseen": unseen, "small": sum(w is not None for w in odd), "tall": sorted(tall), "source": BUCKET, "licence": "CC BY 4.0"}
    return changes


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4): raise SystemExit(__doc__)
    made = heights(sys.argv[1], json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) == 4 else None)
    Path(sys.argv[2]).write_text(json.dumps(made, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(made["raster"], ensure_ascii=False))
