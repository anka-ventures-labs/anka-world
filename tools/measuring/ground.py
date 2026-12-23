"""The ground of a place, dry and under water, out of a published height model, on the grid that the place draws.

    python3 ground.py plan.json out.npz

plan.json, all in the place's own metres, z to the south:
  model   any file or address that rasterio opens, such as /vsicurl/https://.../model.vrt. Only the part you need is read
  frame   {"at": [lon, lat], "is": [x, z], "metres": [per degree east, per degree north]}, as in stones.py
  grid    {"at": [x, z], "step": 4, "size": [across, down]}   its first point lies at `at`
  water   the height of still water in the model's own datum, or leave it out

Saves `height`, in the model's datum and metres, and with `water` also `shore`: how far each point lies from the water's edge, less than nothing on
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


def sample(model, frame, x, z):
    """Heights of a height model at every crossing of x and z. Nothing is filled in: where the model has no data this refuses."""
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window

    (lon, lat), (fx, fz), (east, north) = frame["at"], frame["is"], frame["metres"]
    gx, gz = np.meshgrid(x, z)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_TIMEOUT="60"), rasterio.open(model) as d:
        e, n = map(np.asarray, transform("EPSG:4326", d.crs, (lon + (gx.ravel() - fx) / east).tolist(), (lat - (gz.ravel() - fz) / north).tolist()))
        col, row = ~d.transform * (e, n)
        c0, r0 = int(np.floor(col.min())) - 2, int(np.floor(row.min())) - 2
        c1, r1 = int(np.ceil(col.max())) + 2, int(np.ceil(row.max())) + 2
        if c0 < 0 or r0 < 0 or c1 > d.width or r1 > d.height:
            raise ValueError("the grid reaches out of the model")
        # A coarse grid takes a copy that is no finer than half its step.
        thin = max(1, int(min((c1 - c0) / len(x), (r1 - r0) / len(z)) / 2))
        shape = (-(-(r1 - r0) // thin), -(-(c1 - c0) // thin))
        window = Window(c0, r0, shape[1] * thin, shape[0] * thin)
        part = d.read(1, window=window, out_shape=shape, masked=True, boundless=True, resampling=rasterio.enums.Resampling.average)
    got = ndimage.map_coordinates(part.astype("f8").filled(np.nan), [(row - r0) / thin - 0.5, (col - c0) / thin - 0.5], order=1, mode="nearest")
    if np.isnan(got).any():
        raise ValueError(f"{np.isnan(got).mean():.1%} of the grid has no data in the model")
    return got.reshape(gx.shape)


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
