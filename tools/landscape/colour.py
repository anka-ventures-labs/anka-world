"""The colour of open ground out of its aerial photograph: python3 -m tools.landscape.colour PLAN.json OUT.webp

A photograph is ground times sunlight, with roads, cars and the shadows of bridges on it. This takes the light off again, puts what grows beside a road where the
road was, since roads are drawn on their own, and brings the colours to what such ground reflects. Fine grain comes from scans, close to the eye.

  photo    made by tools/measuring/aerial.py. With its fourth band, infrared, alpha of the result says how much of the ground is green, from 0 to 1
  area, step  as given there
  map      the folder of the streets, with heights.npz and changes.json
  erase    metres beside each kind of road that go: {"primary": 6}. The photograph may lie some metres off
  bridges  metres beside bridges that go, with their shadows: 14
  sun      where the light came from, [height above the horizon, direction from north by east], in degrees. Without it, it is worked out from how slopes differ
  reflects how bright the brightest ground is, 0.42 of all light for dry sand. Photographs of the air are stretched for the eye, and come out twice as bright
  shade    ground that is darker than this, of all light, and where `high` knows no plant of a metre, lies in a deep shadow, of which a photograph tells nothing.
           It takes the colour of the nearest ground in the light: 0.04, a third of what dry soil reflects. Without it the shadow stays
  high     how high plants stand there, as for growth.py. The infrared of a photograph cannot tell: in deep shadow bare rock is green to it

Files are found from the folder of PLAN.json. Prints the sun that it found and how well that explains the picture. Needs numpy, scipy, Pillow and shapely.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

from ..polyhaven import told
from ..streets.build import surveyed
from ..streets.ground import Slope
from .ways import bridged, under


def linear(v): return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def shown(v): return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - 0.055)


def towards(sun):
    high, way = np.radians(sun)
    return np.array([np.cos(high) * np.sin(way), np.sin(high), -np.cos(high) * np.cos(way)])


def lit(up, sun, sky): return np.maximum(up @ towards(sun), 0) + sky


def light(bright, up, land, sun=None):
    """How the light went: (sun, sky, how strongly, how well it fits). Each place is compared with what is around it, since plants keep to their own slopes."""
    wide = max(6, min(bright.shape) // 50)
    share = np.maximum(ndimage.gaussian_filter(land.astype(float), wide), 1e-3)
    own = lambda v: (v - ndimage.gaussian_filter(np.where(land, v, 0), wide) / share)[land]
    want, best = own(np.log(bright + 1e-3)), None
    for high in range(30, 80, 8) if sun is None else [sun[0]]:
        for way in range(75, 290, 15) if sun is None else [sun[1]]:
            for sky in (0.15, 0.4):
                have = own(np.log(lit(up, (high, way), sky)))
                fits = float(np.corrcoef(have, want)[0, 1])
                if best is None or fits > best[3]: best = ((high, way), sky, float(have @ want / (have @ have)), fits)
    return best


def nearest(picture, gone, useless=None):
    """Whatever is gone takes the colour of what is nearest to it, a little spread. What is useless stays, and nothing takes its colour. If nothing else is there, all stays as it is."""
    useless = gone if useless is None else gone | useless
    if useless.all(): return picture.copy()
    at = ndimage.distance_transform_edt(useless, return_distances=False, return_indices=True)
    out = picture.copy()
    for c in range(picture.shape[2]): out[gone, c] = ndimage.gaussian_filter(picture[..., c][tuple(at)], 2.0)[gone]
    return out


def bare(high, columns, rows):
    """Where no plant of a metre stands, at the metres `columns` by `rows`."""
    read = np.load(high)
    of = lambda v, k: np.clip(np.rint((v - read["at"][k]) / float(read["step"])).astype(int), 0, read["height"].shape[1 - k] - 1)
    return (read["height"] < 1)[of(rows, 1)][:, of(columns, 0)]


def colour(plan):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    # A picture of 34 million spots is more than a small computer holds in numbers of eight bytes, three bands at once. It stays in bytes until a band is worked on.
    raw = np.asarray(Image.open(plan["photo"]))
    table = linear(np.arange(256, dtype="f4") / 255)
    (x0, z0), step = plan["area"]["at"], plan["step"]
    folder = Path(plan["map"])
    ground, water = Slope(surveyed(folder)), plan.get("water", 0.0)
    rows, columns = raw.shape[:2]
    # The light, in steps of eight metres or so.
    k = max(1, round(8 / step))
    r, c = rows // k, columns // k
    small = linear(raw[:r * k, :c * k].reshape(r, k, c, k, -1).mean((1, 3), dtype="f4") / 255)
    x, z = np.meshgrid(x0 + (np.arange(c) + 0.5) * k * step, z0 + (np.arange(r) + 0.5) * k * step)
    y, up = ground(x, z), ground.up(x, z)
    sun, sky, strong, fits = light(small[..., :3].mean(-1), up, y > water + 3, plan.get("sun"))
    print(f"sun {sun[0]} degrees high from {sun[1]}, fits {fits:.2f}, slopes differ to the power {strong:.2f}")
    shade = (lit(up, sun, sky) / (towards(sun)[1] + sky)) ** max(strong, 0)
    shade = ndimage.zoom(shade.astype("f4"), (rows / r, columns / c), order=1, mode="nearest", grid_mode=True)[:rows, :columns]
    out = np.empty((rows, columns, 3), "f4")
    for band in range(3): out[..., band] = table[raw[..., band]] / shade
    del shade
    brightest = lambda: np.percentile(out[:: k, :: k][:r, :c][y > water + 1], 99.5)
    # Roads and bridges, and what lies in deep shadow.
    gone, dark, useless = np.zeros((rows, columns), bool), None, None
    if plan.get("erase") or plan.get("bridges"):
        wide = lambda tags: plan.get("bridges", 0) if bridged(tags) else plan.get("erase", {}).get(tags["highway"], 0)
        gone |= under(folder, (rows, columns), (x0 + step / 2, z0 + step / 2), step, wide)
    if plan.get("shade"):
        # The sea is dark by itself.
        land = ndimage.zoom((y > water + 1).astype("u1"), (rows / r, columns / c), order=0, mode="nearest", grid_mode=True)[:rows, :columns] > 0
        free = land & bare(plan["high"], x0 + (np.arange(columns) + 0.5) * step, z0 + (np.arange(rows) + 0.5) * step)
        dark = free & (out.mean(-1) < plan["shade"] * brightest() / plan.get("reflects", 0.42))
        print(f"{dark.sum() / max(free.sum(), 1):.1%} of the open ground lies in deep shadow")
        # Its edge is half in the light. A crown beside it says nothing about the ground.
        useless = ~free | ndimage.binary_dilation(dark, iterations=max(1, round(1 / step)))
        dark = useless & free
        gone |= dark
        # Colour and green come from the same places. Where no open ground lies in the light at all, a crown is better than nothing.
        useless |= gone
        if useless.all(): useless = gone.copy()
        del land, free
    if gone.any(): out = nearest(out, gone, useless)
    top = brightest()
    done = np.empty((rows, columns, min(raw.shape[2], 4)), "u1")
    byte = lambda v: np.rint(v * 255).astype("u1")
    for band in range(3): done[..., band] = byte(shown(np.clip(out[..., band] * np.float32(plan.get("reflects", 0.42) / top), 0, 1)))
    del out
    if raw.shape[2] > 3:
        red, infra = table[raw[..., 0]], table[raw[..., 3]]
        green = np.clip(((infra - red) / (infra + red + 1e-4) - 0.15) / 0.5, 0, 1)
        del red, infra
        done[..., 3] = byte(green if dark is None else nearest(green[..., None], dark, useless)[..., 0])
    return done


if __name__ == "__main__":
    from PIL import Image
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    plan = json.loads(Path(sys.argv[1]).read_text())
    for k in {"map", "photo", "high"} & set(plan): plan[k] = str(Path(sys.argv[1]).parent / plan[k])
    got = colour(plan)
    # The colours under pixels that are not green count as well.
    Image.fromarray(got).save(sys.argv[2], quality=88, alpha_quality=60, method=3, exact=True)
    told(Path(sys.argv[2]), fine=True)
    print(sys.argv[2], "x".join(map(str, got.shape[1::-1])))
