#!/usr/bin/env python3
"""Leaves, sprays and flowers cut out of photographs, for vegetation/kit.gd to build plants from.

    python3 tools/sprigs.py RECIPE.json PHOTOS OUT [--sheet LOOK.png]

A plant photographed on bare ground in even light is its own material: the ground tells the leaf's outline, and because everybody knows how
bright that ground is, it tells the leaf's colour as well. Take photographs under cloud or in open shade. Sun paints its shadows into the leaf.

RECIPE  {"cell": [256, 512], "columns": 8, "photos": {NAME: {
           "file", "by", "license", "page",
           "url", "sha256",                                              optional: fetched when it is not in PHOTOS, and refused if it is another
           "ground": [[x0, y0, x1, y1], ...], "plant": [the same],       boxes of nothing but one of them, in pixels
           "ground_albedo": [r, g, b],                                   linear, what that ground reflects
           "sprigs": [{"plant": KIND, "root": [x, y], "tip": [x, y], "width": PIXELS}, ...]}}}
        "whole": true  no holes, for a flower whose middle has another colour
        "foot": 0.3    how wide the cut is at the root, as a share of its width

OUT     atlas.webp.bin   the sprigs side by side, each with its root at the foot of its cell. Colours are reflectance, sRGB-coded
        sheet.json       {"plants": {KIND: [{"root", "tip", "width"}, ...]}, "credits": [...]}, ready as a kit's `sprigs` with the plate [0, 0, 1, 1]

Needs numpy, scipy and pillow.
"""
import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def coded(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def bring(folder, photo):
    path = Path(folder, photo["file"])
    if not path.is_file() and photo.get("url", "").startswith("https://"):
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(photo["url"], headers={"User-Agent": "Atum World sprig tool"}), timeout=60) as answer:
            path.write_bytes(answer.read())
    if "sha256" in photo and hashlib.sha256(path.read_bytes()).hexdigest() != photo["sha256"]:
        raise SystemExit(f"{path} is not the photograph that was measured")
    return linear(np.asarray(ImageOps.exif_transpose(Image.open(path)).convert("RGB")) / 255.0)


def boxes(picture, rows):
    return np.concatenate([picture[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in rows])


def telling(ground, plant):
    """A direction in colour that separates the two, 0 at the ground's edge and 1 at the plant's."""
    # Shares of the light and its amount apart, so a shadow on the ground stays ground.
    a, b = features(ground), features(plant)
    spread = np.cov(a.T) + np.cov(b.T) + np.eye(3) * 1e-5
    w = np.linalg.solve(spread, b.mean(0) - a.mean(0))
    low, high = np.percentile(a @ w, 97), np.percentile(b @ w, 12)
    if high <= low:
        low, high = np.percentile(a @ w, 85), np.percentile(b @ w, 30)
    if high <= low:
        raise SystemExit("The plant has the colours of the ground here")
    return w, low, high


def features(c):
    s = c.sum(-1, keepdims=True) + 1e-3
    return np.concatenate([c[..., :1] / s, c[..., 2:] / s, 0.25 * np.log(s)], -1)


def cut(photo, told, lit, row, cell, margin=0.06):
    """One sprig upright in its cell: linear colour, alpha, and where its root, tip and width came to lie."""
    w, low, high = told
    root, tip = np.array(row["root"], float), np.array(row["tip"], float)
    axis = tip - root
    length = np.hypot(*axis)
    up, side = axis / length, np.array([-axis[1], axis[0]]) / length
    scale = max(length / ((1 - 2 * margin) * cell[1]), row["width"] / ((1 - 2 * margin) * cell[0]))
    x, y = np.meshgrid((np.arange(cell[0]) + 0.5 - cell[0] / 2) * scale, (cell[1] * (1 - margin) - np.arange(cell[1]) - 0.5) * scale)
    at = root + up * y[..., None] + side * x[..., None]
    soft = [ndimage.gaussian_filter(photo[..., k], max(0.6, 0.45 * scale)) for k in range(3)]
    colour = np.stack([ndimage.map_coordinates(s, [at[..., 1], at[..., 0]], order=1, mode="nearest") for s in soft], -1)
    alpha = np.clip((features(colour) @ w - low) / (high - low), 0, 1)
    alpha = alpha * alpha * (3 - 2 * alpha)
    # Dead leaves and the dark under the plant are neither ground nor leaf.
    alpha *= np.clip((colour.sum(-1) / lit - 0.14) / 0.12, 0, 1)
    # Whatever crowds round the foot belongs to other sprigs.
    foot = row.get("foot", 0.3)
    wide = row["width"] / 2 * np.clip(foot + (1 - foot) * y / (0.3 * length), foot, 1)
    beyond = np.maximum(np.abs(x) - wide, np.maximum(-y - 0.02 * length, y - length * 1.03)) / scale
    alpha *= np.clip(1 - beyond / 3, 0, 1)
    # What hangs together with the axis is the sprig. The rest are neighbours and grains.
    solid = ndimage.binary_opening(alpha > 0.5, iterations=1)
    parts, count = ndimage.label(solid)
    near = (np.abs(x) < 0.1 * row["width"] + 2 * scale) & (y > 0) & (y < length)
    # Of these the one that has most of the axis: a neighbour's leaf may cross it.
    held = [((parts == k) & near).sum() for k in range(1, count + 1)]
    if not held or max(held) == 0:
        raise SystemExit(f"Nothing of the plant along the axis of {row}")
    touched = [k + 1 for k, n in enumerate(held) if n > 0.25 * max(held)]
    kept = np.isin(parts, touched)
    if row.get("whole"):
        filled = ndimage.binary_fill_holes(kept)
        alpha = np.maximum(alpha, filled & ndimage.binary_erosion(filled, iterations=2))
        kept = filled
    alpha *= ndimage.binary_dilation(kept, iterations=2)
    # The colour at an edge is half ground: take it from further in, and carry it out past the edge for the smaller copies.
    inside = ndimage.binary_erosion(alpha > 0.8, iterations=2) if (alpha > 0.8).sum() > 500 else alpha > 0.8
    if not inside.any():
        raise SystemExit(f"Nothing to cut at {row}")
    _, (iy, ix) = ndimage.distance_transform_edt(~inside, return_indices=True)
    colour = colour[iy, ix]
    return colour, alpha, {"root": [0.5, 1 - margin], "tip": [0.5, 1 - margin - length / scale / cell[1]], "width": row["width"] / scale / cell[0]}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recipe"), p.add_argument("photos"), p.add_argument("out"), p.add_argument("--sheet")
    a = p.parse_args()
    recipe = json.loads(Path(a.recipe).read_text())
    cell, columns = recipe["cell"], recipe["columns"]
    cuts, credits = [], []
    for name, photo in recipe["photos"].items():
        picture = bring(a.photos, photo)
        ground, plant = boxes(picture, photo["ground"]), boxes(picture, photo["plant"])
        told, lit = telling(ground, plant), min(ground.mean(0).sum(), plant.mean(0).sum())
        gain = np.array(photo["ground_albedo"]) / ground.mean(0)
        shown = (plant.mean(0) * gain).round(3).tolist()
        print(f"{name}: the plant reflects {shown}, {plant.mean() / ground.mean():.2f} of what its ground does")
        credits.append({k: photo[k] for k in ("by", "license", "page")})
        for row in photo["sprigs"]:
            colour, alpha, lies = cut(picture, told, lit, row, cell)
            cuts.append((row["plant"], colour * gain, alpha, lies))
    rows = -(-len(cuts) // columns)
    atlas = np.zeros((rows * cell[1], columns * cell[0], 4))
    plants = {}
    size = np.array([atlas.shape[1], atlas.shape[0]])
    for i, (kind, colour, alpha, lies) in enumerate(cuts):
        x, y = i % columns * cell[0], i // columns * cell[1]
        atlas[y:y + cell[1], x:x + cell[0]] = np.concatenate([coded(colour), alpha[..., None]], -1)
        put = lambda q: ((np.array([x, y]) + np.array(q) * cell) / size).round(5).tolist()
        # A kit counts along and across a plate that may not be square.
        plants.setdefault(kind, []).append({"root": put(lies["root"]), "tip": put(lies["tip"]), "width": round(lies["width"] * cell[0] / size[0], 5)})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    image = Image.fromarray((atlas * 255).round().astype("u1"), "RGBA")
    image.save(out / "atlas.webp.bin", format="WEBP", quality=88, alpha_quality=90, exact=True, method=6)
    (out / "sheet.json").write_text(json.dumps({"size": size.tolist(), "plants": plants, "credits": credits}, indent="\t") + "\n")
    if a.sheet:
        back = Image.new("RGBA", image.size, (150, 130, 110, 255))
        back.alpha_composite(image)
        back.convert("RGB").save(a.sheet)
    print({k: len(v) for k, v in plants.items()}, size.tolist(), (out / "atlas.webp.bin").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
