"""Photographs of roads that nobody built, for the tests of tools that read roads off photographs."""
import numpy as np
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString

from tools.measuring.along import along, left_of

DICE = np.random.default_rng(3)


def srgb(light):
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055) * 255


def photographed(file, line, frame, step, draw, width):
    """A picture of the ground, north up, with the road that `draw(s, off)` says: light and warmth by the metre. Grass beyond."""
    (lon, lat), (fx, fz), (east, north) = frame["at"], frame["is"], frame["metres"]
    line = LineString(line)
    x0, z0, x1, z1 = line.bounds
    x0, z0, x1, z1 = x0 - 30, z0 - 30, x1 + 30, z1 + 30
    x, z = np.meshgrid(np.arange(x0, x1, step) + step / 2, np.arange(z0, z1, step) + step / 2)
    s = np.arange(0, line.length, 0.5)
    at, way = along(line, s)
    _, near = cKDTree(at).query(np.c_[x.ravel(), z.ravel()])
    d = np.c_[x.ravel(), z.ravel()] - at[near]
    along_ = (s[near] + (d * way[near]).sum(1)).reshape(x.shape)
    off = (d * left_of(way[near])).sum(1).reshape(x.shape)
    light, warm = draw(along_, off)
    grass = np.abs(off) > width
    rgb = np.stack([light * np.exp(warm / 2), light, light * np.exp(-warm / 2)], -1)
    rgb[grass] = np.array([0.1, 0.16, 0.05])
    rgb = np.clip(np.rint(srgb(rgb)), 1, 255).astype("u1")
    with rasterio.open(file, "w", driver="GTiff", width=x.shape[1], height=x.shape[0], count=3, dtype="uint8", crs="EPSG:4326", transform=from_origin(lon + (x0 - fx) / east, lat - (z0 - fz) / north, step / east, step / north)) as d:
        d.write(np.moveaxis(rgb, -1, 0))


def grain(shape): return ndimage.gaussian_filter(DICE.normal(0, 1, shape), 1.0) * 0.12
