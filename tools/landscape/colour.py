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

Files are found from the folder of PLAN.json. Prints the sun that it found and how well that explains the picture. Needs numpy, scipy, Pillow and shapely.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

from ..streets.build import surveyed
from ..streets.ground import Slope
from ..streets.town import Map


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


def nearest(picture, gone):
    """Whatever is gone takes the colour of what is nearest to it, a little spread."""
    at = ndimage.distance_transform_edt(gone, return_distances=False, return_indices=True)
    full = picture[tuple(at)]
    soft = np.stack([ndimage.gaussian_filter(full[..., c], 2.0) for c in range(full.shape[2])], -1)
    return np.where(gone[..., None], soft, picture)


def colour(plan):
    from PIL import Image, ImageDraw
    Image.MAX_IMAGE_PIXELS = None
    raw = np.asarray(Image.open(plan["photo"]), "f4") / 255
    (x0, z0), step = plan["area"]["at"], plan["step"]
    folder = Path(plan["map"])
    ground, water = Slope(surveyed(folder)), plan.get("water", 0.0)
    rows, columns = raw.shape[:2]
    # The light, in steps of eight metres or so.
    k = max(1, round(8 / step))
    r, c = rows // k, columns // k
    small = linear(raw[:r * k, :c * k].reshape(r, k, c, k, -1).mean((1, 3)))
    x, z = np.meshgrid(x0 + (np.arange(c) + 0.5) * k * step, z0 + (np.arange(r) + 0.5) * k * step)
    y, up = ground(x, z), ground.up(x, z)
    sun, sky, strong, fits = light(small[..., :3].mean(-1), up, y > water + 3, plan.get("sun"))
    print(f"sun {sun[0]} degrees high from {sun[1]}, fits {fits:.2f}, slopes differ to the power {strong:.2f}")
    shade = (lit(up, sun, sky) / (towards(sun)[1] + sky)) ** max(strong, 0)
    shade = ndimage.zoom(shade, (rows / r, columns / c), order=1, mode="nearest", grid_mode=True)[:rows, :columns]
    out = linear(raw[..., :3]) / shade[..., None]
    # Roads and bridges.
    if plan.get("erase") or plan.get("bridges"):
        changes = folder / "changes.json"
        town = Map(folder / "map.osm", json.loads(changes.read_text()) if changes.exists() else None)
        town.place(json.loads((folder / "map.json").read_text())["box"])
        gone = Image.new("1", (columns, rows))
        draw = ImageDraw.Draw(gone)
        for way in town.ways:
            tags = town.tags.get(way, {})
            if "highway" not in tags: continue
            wide = plan.get("bridges", 0) if tags.get("bridge", "no") != "no" else plan.get("erase", {}).get(tags["highway"], 0)
            line = [((px - x0) / step, (pz - z0) / step) for px, pz in town.line(way)]
            if wide and len(line) > 1:
                draw.line(line, fill=1, width=max(1, round(2 * wide / step)))
                for px, pz in line: draw.ellipse([px - wide / step, pz - wide / step, px + wide / step, pz + wide / step], fill=1)
        out = nearest(out, np.asarray(gone))
    top = np.percentile(out[:: k, :: k][:r, :c][y > water + 1], 99.5)
    out = np.clip(out * plan.get("reflects", 0.42) / top, 0, 1)
    done = shown(out)
    if raw.shape[2] > 3:
        red, infra = linear(raw[..., 0]), linear(raw[..., 3])
        green = np.clip(((infra - red) / (infra + red + 1e-4) - 0.15) / 0.5, 0, 1)
        done = np.concatenate([done, green[..., None]], -1)
    return np.rint(done * 255).astype("u1")


if __name__ == "__main__":
    from PIL import Image
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    plan = json.loads(Path(sys.argv[1]).read_text())
    for k in ("map", "photo"): plan[k] = str(Path(sys.argv[1]).parent / plan[k])
    got = colour(plan)
    # The colours under pixels that are not green count as well.
    Image.fromarray(got).save(sys.argv[2], quality=88, alpha_quality=60, method=3, exact=True)
    print(sys.argv[2], "x".join(map(str, got.shape[1::-1])))
