"""The aerial photograph of a place on the grid that the place draws: what colour the ground really has, and where things really are.

    python3 aerial.py plan.json out.webp

plan.json:
  photo   any file or address that rasterio opens, or a list of them. The first that knows a point gives it
  sign    an address that hands out { "token": ... } for them, if they want one, as Microsoft's Planetary Computer does without asking who you are
  frame   {"at": [lon, lat], "is": [x, z], "metres": [per degree east, per degree north]}, as in ground.py
  area    {"at": [x, z], "size": [metres across, metres down]}, z to the south
  step    metres a pixel
  bands   which of the photograph's bands, [1, 2, 3] for its colours. Four of them give the last, infrared in NAIP, as alpha
  sea     {"heights": "heights.npz", "water": 0.9}: nobody photographs the open sea. What no photograph knows takes the colour of the water that one knows, if all of it lies below `water`
          in what ground.py made. Land that no photograph knows is refused all the same

NAIP of the United States Department of Agriculture is in the public domain, 0.6 m a pixel, all of the country every two or three years. Addresses:
https://planetarycomputer.microsoft.com/api/stac/v1/search with {"collections": ["naip"], "bbox": [west, south, east, north]}, and `sign` is
https://planetarycomputer.microsoft.com/api/sas/v1/token/naip. A photograph holds the shadows of its own hour: see landscape/README.md.
Needs numpy, scipy, rasterio and Pillow.
"""
import json
import math
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage

if not __package__: sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.measuring.network import NETWORK, patiently


def photograph(plan):
    """Rows from north to south, one byte a band."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import transform
    from rasterio.windows import Window

    (lon, lat), (fx, fz), (east, north) = (plan["frame"][k] for k in ("at", "is", "metres"))
    (x0, z0), (wide, deep), step, bands = plan["area"]["at"], plan["area"]["size"], plan["step"], plan.get("bands", [1, 2, 3])
    # The middle of every pixel.
    x, z = x0 + (np.arange(round(wide / step)) + 0.5) * step, z0 + (np.arange(round(deep / step)) + 0.5) * step
    out, open_ = np.zeros((len(z), len(x), len(bands)), "u1"), np.ones((len(z), len(x)), bool)
    key = patiently(lambda: json.load(urllib.request.urlopen(plan["sign"], timeout=60)), plan["sign"])["token"] if plan.get("sign") else None

    def read(one):
        """Where every pixel lies in that photograph, and the part of it that is needed. The wait is for the network: all are fetched at once."""
        name = "/vsicurl/" + one if one.startswith("http") else one
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="TRUE", **NETWORK), rasterio.open(name + ("?" + key if key else "")) as d:
            # The way from the grid to the photograph is smooth: every 50th point tells it to a hair.
            kx, kz = (np.unique(np.r_[np.arange(0, len(v), 50), len(v) - 1]) for v in (x, z))
            gx, gz = np.meshgrid(x[kx], z[kz])
            e, n = map(np.asarray, transform("EPSG:4326", d.crs, (lon + (gx.ravel() - fx) / east).tolist(), (lat - (gz.ravel() - fz) / north).tolist()))
            c, r = (v.reshape(gx.shape) for v in ~d.transform * (e, n))
            c0, r0, c1, r1 = max(0, math.floor(c.min()) - 2), max(0, math.floor(r.min()) - 2), min(d.width, math.ceil(c.max()) + 2), min(d.height, math.ceil(r.max()) + 2)
            if c0 >= c1 or r0 >= r1: return None
            thin = max(1.0, step / (abs(d.transform.a) * (east if d.crs.is_geographic else 1)))
            shape = max(1, round((r1 - r0) / thin)), max(1, round((c1 - c0) / thin))
            got = d.read(bands, window=Window(c0, r0, c1 - c0, r1 - r0), out_shape=(len(bands), *shape), resampling=Resampling.average)
            return kx, kz, c, r, c0, r0, shape[1] / (c1 - c0), shape[0] / (r1 - r0), got

    names = plan["photo"] if isinstance(plan["photo"], list) else [plan["photo"]]
    with ThreadPoolExecutor(4) as pool:
        for found in pool.map(lambda one: patiently(lambda: read(one), one), names):
            if found is None or not open_.any(): continue
            kx, kz, c, r, c0, r0, sx, sy, got = found
            # Black in every band is where the photograph ends.
            there = got.any(0)
            for k in range(0, len(z), 256):
                part = slice(k, min(k + 256, len(z)))
                pz, px = np.meshgrid(np.interp(np.arange(part.start, part.stop), kz, np.arange(len(kz))), np.interp(np.arange(len(x)), kx, np.arange(len(kx))), indexing="ij")
                at = [(ndimage.map_coordinates(r, (pz, px), order=1) - r0) * sy - 0.5, (ndimage.map_coordinates(c, (pz, px), order=1) - c0) * sx - 0.5]
                take = open_[part] & (ndimage.map_coordinates(there.astype("f4"), at, order=1, cval=0) > 0.999)
                if not take.any(): continue
                for b in range(len(bands)):
                    out[part, :, b][take] = np.rint(ndimage.map_coordinates(got[b].astype("f4"), [a[take] for a in at], order=1)).astype("u1")
                open_[part] &= ~take
    if open_.any() and plan.get("sea"):
        sheet = np.load(plan["sea"]["heights"])
        low, at, grid = sheet["height"] < plan["sea"]["water"], sheet["at"], float(sheet["step"])
        k, i = (np.rint((v - a) / grid).astype(int) for v, a in ((z, at[1]), (x, at[0])))
        if min(k.min(), i.min()) >= 0 and k.max() < low.shape[0] and i.max() < low.shape[1]:
            low = low[np.ix_(k, i)]
            # A few thousand points of the water tell its colour. The middle one is no wave and no boat.
            water = out[::8, ::8][(low & ~open_)[::8, ::8]]
            if low[open_].all() and len(water):
                print(f"{open_.mean():.1%} of the area is sea that no photograph knows")
                out[open_] = np.median(water, 0).astype("u1")
                return out
    if open_.any():
        # Sheets that lie edge to edge leave a hair between them, for the last half pixel of each has no neighbour. It takes the colour beside it. A gap of three pixels is a gap.
        hair = open_ & ~ndimage.binary_opening(np.pad(open_, 2, mode="edge"), np.ones((3, 3)))[2:-2, 2:-2]
        if hair.any() and not (open_ & ~hair).any():
            near = ndimage.distance_transform_edt(open_, return_distances=False, return_indices=True)
            out[open_] = out[near[0][open_], near[1][open_]]
            return out
    if open_.any(): raise SystemExit(f"No photograph knows {open_.mean():.1%} of the area")
    return out


if __name__ == "__main__":
    from PIL import Image
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    with open(sys.argv[1]) as f: plan = json.load(f)
    if plan.get("sea"): plan["sea"]["heights"] = str(Path(sys.argv[1]).parent / plan["sea"]["heights"])
    got = photograph(plan)
    Image.fromarray(got[..., 0] if got.shape[2] == 1 else got).save(sys.argv[2], quality=90)
    print(sys.argv[2], "x".join(map(str, got.shape[1::-1])))
