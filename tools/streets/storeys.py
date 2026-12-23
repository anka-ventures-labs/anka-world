"""Storeys for buildings that the map leaves without: python3 -m tools.streets.storeys FOLDER OUT.json [CHANGES.json]

Reads Google's Open Buildings 2.5D (CC BY 4.0, a height for every half metre, from Sentinel-2 at 10 m, Africa,
Latin America, South and South-East Asia, 2016 to 2023) under each outline of FOLDER/map.osm, and writes
corrections that build.py takes: `building:levels`, with `height:from` saying that it is an estimate. CHANGES are
corrections with counted storeys: they are kept, and they calibrate too. Needs rasterio and pyproj.

The raw numbers must not be used. They stop near 100 m, so every tower looks alike, and a neighbour's height bleeds
into a low house. What a storey measures is therefore read off the buildings on the same map whose storeys are known,
and the report says how wrong the answer is when each of those is left out in turn.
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
# Storeys that calibrate, and the most that an answer can be.
LOW = (1, 12)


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


def calibrate(known):
    """Metres of raster to a storey from (metres, storeys), and how far off that is for each when left out."""
    known = [(m, s) for m, s in known if LOW[0] <= s <= LOW[1] and 1.5 < m < FULL]
    if len(known) < 8: return None
    fit = lambda rows: float(np.median([m / s for m, s in rows]))
    off = [max(1, round(m / fit(known[:k] + known[k + 1:]))) - s for k, (m, s) in enumerate(known)]
    return dict(metres_a_storey=round(fit(known), 2), from_buildings=len(known), exact=round(float(np.mean([o == 0 for o in off])), 2),
                within_one=round(float(np.mean([abs(o) <= 1 for o in off])), 2), middle_error=round(float(np.mean(off)), 2))


def storeys(folder, changes=None, sources=None):
    folder, changes = Path(folder), json.loads(json.dumps(changes or {}))
    box = json.loads((folder / "map.json").read_text())["box"]
    town = Map(folder / "map.osm", changes)
    town.place(box)
    plane = town.plane
    rows = [(n, t, shapely.transform(s, lambda p: np.column_stack((p[:, 0] / plane.east + plane.lon, plane.lat - p[:, 1] / plane.north)))) for n, t, s in town.areas(["building"]) if s.intersects(town.box)]
    told = read([r[2] for r in rows], sources or tiles(box))
    count = lambda t: number(t.get("building:levels"))
    fit = calibrate([(v[0], count(t)) for (_, t, _), v in zip(rows, told) if v and count(t)])
    if not fit: raise SystemExit("Fewer than eight buildings with known storeys: count some first, and give them as CHANGES")
    out, tall, unseen = changes.setdefault("tags", {}), [], 0
    for (name, tags, _), v in zip(rows, told):
        if count(tags) or number(tags.get("height")): continue
        if not v or v[0] < 1.5: unseen += 1
        elif v[0] >= FULL: tall.append(name)
        else: out.setdefault(name, {}).update({"building:levels": str(int(np.clip(round(v[0] / fit["metres_a_storey"]), *LOW))), "height:from": "estimate"})
    # Nobody could count these from here.
    changes["storeys"] = {**fit, "estimated": sum("height:from" in t for t in out.values()), "unseen": unseen, "tall": sorted(tall), "source": BUCKET, "licence": "CC BY 4.0"}
    return changes


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4): raise SystemExit(__doc__)
    made = storeys(sys.argv[1], json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) == 4 else None)
    Path(sys.argv[2]).write_text(json.dumps(made, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(made["storeys"], ensure_ascii=False))
