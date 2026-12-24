"""Where roads, bridges and houses of the map lie, on the grid of a picture."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..streets.town import Map


def under(folder, size, at, step, wide, houses=False):
    """True for every cell under a way, or a house. `wide(tags)` gives metres to either side of a way's middle, 0 to leave it out."""
    folder = Path(folder)
    changes = folder / "changes.json"
    town = Map(folder / "map.osm", json.loads(changes.read_text()) if changes.is_file() else None)
    town.place(json.loads((folder / "map.json").read_text())["box"])
    rows, columns = size
    out = Image.new("1", (columns, rows))
    draw = ImageDraw.Draw(out)
    for way in town.ways:
        tags = town.tags.get(way, {})
        if "highway" not in tags and not (houses and "building" in tags): continue
        line = [((x - at[0]) / step, (z - at[1]) / step) for x, z in town.line(way)]
        if "building" in tags and houses and len(line) > 2: draw.polygon(line, fill=1, outline=1)
        r = wide(tags) / step if "highway" in tags else 0
        if r <= 0 or len(line) < 2: continue
        draw.line(line, fill=1, width=max(1, round(2 * r)))
        for x, z in line: draw.ellipse([x - r, z - r, x + r, z + r], fill=1)
    return np.asarray(out)


def bridged(tags): return tags.get("bridge", "no") != "no"
