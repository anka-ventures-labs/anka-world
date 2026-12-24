"""Hills beyond the ground that is walked on, as far as one sees: python3 -m tools.landscape.far PLAN.json OUT

  heights   made by tools/measuring/ground.py on a coarse grid, 60 metres or so. Below `sea` (1.5) metres its ground counts as sea bed 30 metres deep
  photo     made by tools/measuring/aerial.py on the same grid, from a satellite: Sentinel-2's TCI pictures, which grow evenly with the light. `area` and `step` as there
  near      {"frame": [x, z, wide, deep], "picture": "game/data/ground.webp", "area": [x, z, wide, deep]}: the ground that is drawn already. Its cells stay open, whole cells of
            this grid, and its colours are the measure for the satellite's. Without `frame` nothing stays open: along a road the finer ground changes, and onward/road.gd tells the hills
            where to give way

OUT.bin, OUT.webp and OUT.json, for addons/anka_world/landscape/land.gd and ground.gd. Around the opening this ground runs on below the other for one cell, so no gap shows.
Needs numpy, scipy and Pillow.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from ..polyhaven import told
from .heights import pack
from .colour import light, linear, lit, shown, towards

UNDER = 25.0


def far(plan):
    read = np.load(plan["heights"])
    y, (x0, z0), cell = read["height"].astype(float), read["at"], float(read["step"])
    rows, columns = y.shape
    sea = plan.get("sea", 1.5)
    wet = y < sea
    y = np.where(wet, -30.0, y)
    own = np.zeros((rows - 1, columns - 1), "u1")
    if "frame" in plan["near"]:
        (nx, nz, wide, deep) = plan["near"]["frame"]
        i0, j0, i1, j1 = ((v - o) / cell for v, o in ((nx, x0), (nz, z0), (nx + wide, x0), (nz + deep, z0)))
        if any(abs(v - round(v)) > 1e-6 for v in (i0, j0, i1, j1)): raise SystemExit("The ground that is drawn already does not end at lines of this grid")
        i0, j0, i1, j1 = (round(v) for v in (i0, j0, i1, j1))
        y[j0 + 1:j1, i0 + 1:i1] -= UNDER
        own[j0 + 1:j1 - 1, i0 + 1:i1 - 1] = 1
    # The colour: evenly growing with the light, less the light of its own hour, and as bright in each band as the nearer picture says.
    raw, step = np.asarray(Image.open(plan["photo"]).convert("RGB"), "f4") / 255, plan["step"]
    px, pz = plan["area"]["at"]
    x, z = (np.arange(raw.shape[1]) + 0.5) * step + px, (np.arange(raw.shape[0]) + 0.5) * step + pz
    gz, gx = np.meshgrid((z - z0) / cell, (x - x0) / cell, indexing="ij")
    at = lambda v: ndimage.map_coordinates(v, [gz, gx], order=1, mode="nearest")
    plain = np.where(wet, 0, read["height"]).astype(float)
    up = np.dstack([-np.gradient(plain, cell, axis=1), np.ones_like(plain), -np.gradient(plain, cell, axis=0)])
    up /= np.linalg.norm(up, axis=-1, keepdims=True)
    up, land = np.dstack([at(up[..., k]) for k in range(3)]), at(wet.astype(float)) < 0.2
    some = max(1, min(raw.shape[:2]) // 400)
    sun, sky, strong, fits = light(raw[::some, ::some].mean(-1), up[::some, ::some], land[::some, ::some], plan.get("sun"))
    print(f"sun {sun[0]} degrees high from {sun[1]}, fits {fits:.2f}, slopes differ to the power {strong:.2f}")
    out = raw / ((lit(up, sun, sky) / (towards(sun)[1] + sky)) ** max(strong, 0))[..., None]
    nx, nz, wide, deep = plan["near"]["area"]
    seen = np.asarray(Image.open(plan["near"]["picture"]).convert("RGB").resize((round(wide / step), round(deep / step)), Image.BOX), "f4") / 255
    j, i = round((nz - pz) / step), round((nx - px) / step)
    part, there = out[j:j + seen.shape[0], i:i + seen.shape[1]], land[j:j + seen.shape[0], i:i + seen.shape[1]]
    out = out * (linear(seen)[there].mean(0) / part[there].mean(0))
    # Water in the picture must not run up the shore.
    near = ndimage.distance_transform_edt(~land, return_distances=False, return_indices=True)
    out = np.where(land[..., None], out, out[tuple(near)])
    # As green as leaves are in what light a satellite's three bands have.
    green = np.clip((out[..., 1] - out[..., 0]) / (out.sum(-1) + 1e-4) * 6 + 0.45, 0, 1)
    picture = np.rint(np.dstack([shown(np.clip(out, 0, 1)), green]) * 255).astype("u1")
    sheet = {"cell": cell, "x": float(x0), "z": float(z0), "columns": columns, "rows": rows, "frame": [px, pz, raw.shape[1] * step, raw.shape[0] * step]}
    data, how = pack(y, own)
    return {**sheet, **how}, data, picture


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    home, out = Path(sys.argv[1]).parent, Path(sys.argv[2])
    plan = json.loads(Path(sys.argv[1]).read_text())
    for k in ("heights", "photo"): plan[k] = str(home / plan[k])
    plan["near"]["picture"] = str(home / plan["near"]["picture"])
    sheet, data, picture = far(plan)
    out.with_suffix(".bin").write_bytes(data)
    Image.fromarray(picture).save(out.with_suffix(".webp"), quality=85, method=4, exact=True)
    told(out.with_suffix(".webp"), fine=True)
    out.with_suffix(".json").write_text(json.dumps({"file": out.name + ".bin", **sheet}) + "\n")
    print(out, f"{sheet['columns']} by {sheet['rows']} points, picture {picture.shape[1]} by {picture.shape[0]}")
