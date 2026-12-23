"""The ground of a place, dry and under water, out of a published height model, on the grid that the place draws.

    python3 ground.py plan.json out.npz

plan.json, all in the place's own metres, z to the south:
  model   any file or address that rasterio opens, such as /vsicurl/https://.../model.vrt. Only the part you need is read
  frame   {"at": [lon, lat], "is": [x, z], "metres": [per degree east, per degree north]}, as in stones.py
  grid    {"at": [x, z], "step": 4, "size": [across, down]}   its first point lies at `at`
  water   the height of still water in the model's own datum, or leave it out

Saves `height`, in the model's datum and in metres whatever the model's unit, and with `water` also `shore`: how far each point lies from the water's edge, less than nothing on
land. Only the largest water counts, so pools and river mouths behind a bar are land. `shore` is good to about half a metre.

Models that join land and seabed, public domain: CoNED of the United States Geological Survey at 1 m and CUDEM of NOAA at 3 m, both under
https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/dem/. EMODnet has Europe's seas, GEBCO the world at 400 m.
Datums differ. Mean sea level lies at 0.8 m in NAVD88 at Santa Monica: look it up at the nearest tide gauge.
Needs numpy, scipy and rasterio.
"""
import argparse
import json

import numpy as np
from scipy import ndimage


def points(grid, finer=1):
    """x and z of the grid's points, or of `finer` times as many each way. The last ones stay on the grid."""
    (x, z), step, (nx, nz) = grid["at"], grid["step"], grid["size"]
    if step <= 0 or nx < 2 or nz < 2:
        raise ValueError("a grid needs a step and two points each way")
    return x + np.arange((nx - 1) * finer + 1) * step / finer, z + np.arange((nz - 1) * finer + 1) * step / finer


def shore(height, water, step):
    """Metres to the edge of the largest water, positive in it."""
    names, count = ndimage.label(height < water)
    if not count:
        raise ValueError("no point lies below the water")
    wet = names == np.bincount(names.ravel())[1:].argmax() + 1
    if wet.all():
        raise ValueError("no point lies above the water")
    # Each side measures to the middle of the other's nearest point, and the edge runs half way between.
    out = np.where(wet, ndimage.distance_transform_edt(wet) - 0.5, 0.5 - ndimage.distance_transform_edt(~wet))
    return out * step


FEET = {"ft": 0.3048, "foot": 0.3048, "feet": 0.3048, "us-ft": 1200 / 3937, "ussurveyfoot": 1200 / 3937, "ussurveyfeet": 1200 / 3937}


def metres(unit):
    """How many metres one of the model's units is. A model that says nothing is taken to be in metres, as nearly all are."""
    name = (unit or "m").lower().replace("_", "").replace(" ", "").replace(".", "")
    if name in ("m", "metre", "metres", "meter", "meters"):
        return 1.0
    if name not in FEET:
        raise ValueError(f"heights in {unit!r}")
    return FEET[name]


def sample(model, frame, x, z):
    """Heights in metres of a height model at every crossing of x and z. Where the model has no data this refuses.

    A grid much coarser than the model takes means over about half its step. A mean needs data under half of it at least: smaller holes count as filled.
    """
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import transform
    from rasterio.windows import Window

    (lon, lat), (fx, fz), (east, north) = frame["at"], frame["is"], frame["metres"]
    env = {"GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_TIMEOUT": "60"}
    if str(model).startswith(("/vsi", "http")):
        # Do not list a whole bucket to look for a mask beside the file. Asking for it by name still finds it.
        env["GDAL_DISABLE_READDIR_ON_OPEN"] = "TRUE"
    with rasterio.Env(**env), rasterio.open(model) as d:
        unit, scale, offset = metres(d.units[0]), d.scales[0], d.offsets[0]
        col, row = np.empty((2, len(z), len(x)))
        for k in range(0, len(z), 100):  # rasterio makes lists of numbers, which take ten times the room
            gx, gz = np.meshgrid(x, z[k:k + 100])
            e, n = map(np.asarray, transform("EPSG:4326", d.crs, (lon + (gx.ravel() - fx) / east).tolist(), (lat - (gz.ravel() - fz) / north).tolist()))
            c, r = ~d.transform * (e, n)
            col[k:k + 100], row[k:k + 100] = c.reshape(gx.shape), r.reshape(gx.shape)
        thin = max(1, int(min(np.ptp(col) / len(x), np.ptp(row) / len(z)) / 2))
        # From here the middle of a cell counts, and between the outermost middles and the model's edge there is half a cell of its own.
        rim = (thin - 1) / 2
        if col.min() < rim or row.min() < rim or col.max() > d.width - rim or row.max() > d.height - rim:
            raise ValueError("the grid reaches out of the model")
        c0, r0 = (max(0, int(v.min()) - 2 * thin) for v in (col, row))
        c1, r1 = (min(size, int(np.ceil(v.max())) + 2 * thin) for v, size in ((col, d.width), (row, d.height)))
        shape = (-(-(r1 - r0) // thin), -(-(c1 - c0) // thin))
        window = Window(c0, r0, c1 - c0, r1 - r0)
        part = d.read(1, window=window, out_shape=shape, masked=True, resampling=Resampling.average).astype("f8")
        there = d.read_masks(1, window=window, out_shape=shape, resampling=Resampling.average) >= 128
    there &= ~np.ma.getmaskarray(part) & np.isfinite(part.filled(0))
    at = [(row - r0) * shape[0] / (r1 - r0) - 0.5, (col - c0) * shape[1] / (c1 - c0) - 0.5]
    missing = ndimage.map_coordinates((~there).astype("f8"), at, order=1, mode="nearest") > 1e-6
    if missing.any():
        raise ValueError(f"{missing.mean():.1%} of the grid has no data in the model")
    return (ndimage.map_coordinates(np.where(there, part.filled(0), 0), at, order=1, mode="nearest") * scale + offset) * unit


def ground(plan):
    grid, water = plan["grid"], plan.get("water")
    # The water's edge wants to be known better than a coarse grid says.
    finer = max(1, round(grid["step"])) if water is not None else 1
    fine = sample(plan["model"], plan["frame"], *points(grid, finer))
    out = {"height": fine[::finer, ::finer].astype("f4")}
    if water is not None:
        out["shore"] = shore(fine, water, grid["step"] / finer)[::finer, ::finer].astype("f4")
    return out


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("plan")
    ask.add_argument("out")
    a = ask.parse_args()
    with open(a.plan) as f:
        plan = json.load(f)
    try:
        got = ground(plan)
    except ValueError as wrong:
        raise SystemExit(f"{a.plan}: {wrong}")
    np.savez_compressed(a.out, **got)
    print(a.out, "x".join(map(str, plan["grid"]["size"])), f"heights {got['height'].min():.1f} to {got['height'].max():.1f} m")
