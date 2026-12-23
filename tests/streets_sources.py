"""Maps and heights from open buckets, on invented rows and an invented raster. No network."""
import json
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.streets import build, overture, raster as heights
from tools.streets.town import Map, Plane

LAT, LON = -33.0, 18.5


def rows(plane):
    at = lambda x, z: (LON + x / plane.east, LAT - z / plane.north)
    wkb = lambda shape: shapely.to_wkb(shapely.transform(shape, lambda p: np.array([at(*q) for q in p])))
    osm = lambda name: [dict(dataset="OpenStreetMap", record_id=name)]
    square = lambda x, z, w, d: shapely.box(x, z, x + w, z + d)
    denied = lambda **when: [dict(access_type="denied", when=dict(when), between=None)]
    street = lambda i, name, points, **more: dict(id=i, subtype="road", sources=osm(name), names=dict(primary="Long Road"), geometry=wkb(shapely.LineString(points)), **{"class": "residential", **more})
    houses = []
    for k in range(12):
        # Heights are known for ten, and the raster shows a tenth too much. A tower is beyond it.
        n = 1 + k % 5
        houses.append(dict(id=f"h{k}", sources=osm(f"w{100 + k}@1"), height=n * 5 / 1.1 if k < 10 else None, geometry=wkb(square(-150 + 25 * k, 20, 14, 14)), metres=5.0 * n, **{"class": "house"}))
    houses.append(dict(id="tower", sources=[dict(dataset="Google Open Buildings", record_id="x")], geometry=wkb(square(0, -60, 20, 20)), metres=99.0))
    houses.append(dict(id="cellar", sources=osm("w900@1"), is_underground=True, geometry=wkb(square(60, -60, 20, 20)), metres=0.0))
    return dict(
        segment=[street("a", "w7@2", [(-200, 0), (0, 0)], speed_limits=[dict(max_speed=dict(value=30, unit="km/h"))]), street("b", "w7@2", [(0, 0), (200, 0)], access_restrictions=denied(heading="backward")),
                 street("c", "w8@1", [(0, 0), (0, 90)], width_rules=[dict(value=5.5, between=None)]), dict(id="rail", subtype="rail", sources=osm("w9@1"), geometry=wkb(shapely.LineString([(0, 0), (9, 9)])))],
        building=houses, land=[dict(id="t", sources=osm("n5@1"), source_tags=dict(natural="tree"), geometry=wkb(shapely.Point(-30, -30)))],
        # A river as long as a country, with an island.
        water=[dict(id="r", sources=osm("r3@1"), source_tags=dict(natural="water"), geometry=wkb(square(-9e4, -150, 2e5, 60).difference(square(-20, -140, 20, 20))))], land_use=[])


def raster(path, plane, given):
    import rasterio
    from pyproj import Transformer
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    turn = Transformer.from_crs(4326, 32734, always_xy=True).transform
    shapes = [(shapely.transform(shapely.from_wkb(h["geometry"]), lambda p: np.column_stack(turn(p[:, 0], p[:, 1]))), h["metres"]) for h in given["building"]]
    x, y = turn(LON, LAT)
    at = from_origin(x - 300, y + 300, 0.5, 0.5)
    high = rasterize(shapes, (1200, 1200), transform=at, dtype="float32")
    with rasterio.open(path, "w", driver="GTiff", width=1200, height=1200, count=3, dtype="float32", crs=32734, transform=at) as d: d.write(np.stack([high * 0, high, (high > 0).astype("float32")]))


if __name__ == "__main__":
    work, plane = Path(tempfile.mkdtemp()), Plane(LAT, LON)
    box, given = (LAT - 0.0018, LON - 0.0021, LAT + 0.0018, LON + 0.0021), rows(plane)
    data, makers = overture.osm(given, box)
    assert makers == {"OpenStreetMap": 12, "Google Open Buildings": 1}, makers
    # The order in which a bucket answers changes nothing.
    assert data == overture.osm({k: v[::-1] for k, v in given.items()}, box)[0]
    (work / "map.osm").write_bytes(data)
    (work / "map.json").write_text(json.dumps(dict(box=box, credit="nobody")))
    town = Map(work / "map.osm")
    town.place(box)
    ways = {t["osm"]: (n, t) for n, t in town.tags.items() if "osm" in t and "highway" in t}
    assert "way/7" not in town.ways and ways["way/8"][0] == "way/8", "a street in two pieces must not claim one name"
    pieces = [t for t in town.tags.values() if t.get("osm") == "way/7"]
    assert len(pieces) == 2 and [p.get("oneway") for p in pieces].count("yes") == 1 and [p.get("maxspeed") for p in pieces].count("30") == 1, pieces
    assert ways["way/8"][1]["width"] == "5.5" and town.tags["way/100"]["height"].startswith("4.54")
    ends = [set(town.ways[n]) for n, t in town.tags.items() if "highway" in t]
    assert len(set.intersection(*ends)) == 1, "streets must share the point where they meet"
    river = next(s for n, t, s in town.areas(["natural=water"]))
    assert river.interiors and river.bounds[2] - river.bounds[0] < 1200, river.bounds
    assert sum(t.get("natural") == "tree" for t in town.tags.values()) == 1

    made = None
    try: import rasterio, pyproj
    except ImportError: print("SKIP heights: rasterio or pyproj is missing")
    else:
        raster(work / "high.tif", plane, given)
        made = heights.heights(work, sources=[(work / "high.tif", 32734)])
        told = made["raster"]
        assert told["compared"] == 10 and told["middle"] == told["tenth"] == 1.1, told
        assert made["tags"] == {"way/110": {"height": "5.0", "height:from": "estimate"}, "way/111": {"height": "10.0", "height:from": "estimate"}}, made["tags"]
        assert len(told["tall"]) == 1, "a height beyond the raster must be counted by somebody, not guessed"
        assert heights.compare([(99, 110)]) == dict(compared=0)
    if len(sys.argv) > 1:
        report = build.build(work, work / "town", dict(side="left"), made)
        assert report["buildings"] == 13 and report["heights_known"] == 10 and report["heights_estimated"] == (2 if made else 0), report
    print("PASS street sources: shared points, split ways, long rivers, heights compared and refused beyond the raster")
