"""tools/sprigs.py on invented photographs: a grey-green leaf of a known colour on sand of a known colour, in two lights."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sprigs  # noqa: E402

SAND, LEAF, FLOWER = np.array([0.38, 0.33, 0.26]), np.array([0.16, 0.24, 0.14]), np.array([0.7, 0.6, 0.72])
rng = np.random.default_rng(3)


def photo(path, light):
    """600 x 500. A leaf from (300, 420) up to (300, 120), 100 wide in its middle. One beside it, a flower, and grains."""
    y, x = np.mgrid[0:500, 0:600] + 0.5
    c = np.broadcast_to(SAND, (500, 600, 3)) * rng.normal(1, 0.05, (500, 600, 1))
    t = np.clip((420 - y) / 300, 0, 1)
    leaf = np.abs(x - 300) < 50 * np.sin(np.pi * t) ** 0.7
    beside = np.hypot((x - 420) / 40, (y - 260) / 90) < 1
    flower = np.hypot(x - 90, y - 110) < 40
    eye = np.hypot(x - 90, y - 110) < 9
    for where, colour in ((leaf, LEAF), (beside, LEAF), (flower, FLOWER), (eye, SAND)):
        c = np.where(where[..., None], colour * rng.normal(1, 0.03, (500, 600, 1)), c)
    Image.fromarray((sprigs.coded(c * light) * 255).round().astype("u1")).save(path)
    return leaf


def recipe(**more):
    return {"cell": [128, 192], "columns": 2, "photos": {
        "leaf": {"file": "leaf.png", "by": "A", "license": "CC0", "page": "https://example.org/1", "ground_albedo": SAND.tolist(),
                 "ground": [[10, 300, 200, 480]], "plant": [[280, 220, 320, 320]], "sprigs": [
                     {"plant": "weed", "root": [300, 420], "tip": [300, 120], "width": 130}, {"plant": "weed", "root": [420, 350], "tip": [420, 170], "width": 90}], **more},
        "flower": {"file": "leaf.png", "by": "B", "license": "CC0", "page": "https://example.org/2", "ground_albedo": SAND.tolist(),
                   "ground": [[10, 300, 200, 480]], "plant": [[65, 100, 78, 120]], "sprigs": [
                       {"plant": "bloom", "root": [90, 150], "tip": [90, 70], "width": 84, "whole": True, "foot": 1.0}]}}}


def run(work, said, bad=None):
    (work / "recipe.json").write_text(json.dumps(said))
    done = subprocess.run([sys.executable, ROOT / "tools/sprigs.py", work / "recipe.json", work, work / "out"], capture_output=True, text=True)
    if bad:
        assert done.returncode and bad in done.stderr, done.stderr
        return None
    assert done.returncode == 0, done.stderr
    return np.asarray(Image.open(work / "out/atlas.webp.bin")).astype(float) / 255, json.loads((work / "out/sheet.json").read_text())


with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    # A dull and a warm light, and the leaf has the same colour: the ground takes the light out.
    for light in (np.array([0.9, 0.9, 0.9]), np.array([1.5, 1.1, 0.7])):
        leaf = photo(work / "leaf.png", light)
        atlas, sheet = run(work, recipe())
        assert atlas.shape == (384, 256, 4) and [len(v) for v in sheet["plants"].values()] == [2, 1] and sheet["size"] == [256, 384]
        first = atlas[:192, :128]
        solid = first[..., 3] > 0.9
        assert np.abs(sprigs.linear(first[solid][:, :3]).mean(0) / LEAF - 1).max() < 0.08, sprigs.linear(first[solid][:, :3]).mean(0)
        # Its size: pixels of the photograph for one of the atlas, from the length.
        row = sheet["plants"]["weed"][0]
        scale = 300 / ((row["root"][1] - row["tip"][1]) * 384)
        assert abs(row["width"] * 256 * scale - 130) < 1 and abs((first[..., 3] > 0.5).sum() * scale ** 2 / leaf.sum() - 1) < 0.06
        # Nothing of the neighbour, and beyond the leaf still its colour, for the smaller copies.
        assert first[:, 100:, 3].max() < 0.05 and np.abs(sprigs.linear(first[..., :3]).mean((0, 1)) / LEAF - 1).max() < 0.1
        # The eye of the flower has the colour of sand and stays in it.
        bloom = atlas[192:, :128]
        at = sheet["plants"]["bloom"][0]
        y = round(((at["root"][1] + at["tip"][1]) / 2) * 384) - 192
        assert bloom[y - 4:y + 4, 60:68, 3].min() > 0.9
    assert [c["by"] for c in sheet["credits"]] == ["A", "B"]
    # What must not pass: another photograph than was measured, a leaf no other than its ground, an axis beside the plant.
    digest = hashlib.sha256((work / "leaf.png").read_bytes()).hexdigest()
    run(work, recipe(sha256=digest))
    run(work, recipe(sha256="0" * 64), "not the photograph")
    run(work, recipe(plant=[[30, 320, 150, 460]]), "colours of the ground")
    run(work, recipe(sprigs=[{"plant": "weed", "root": [200, 480], "tip": [200, 300], "width": 40}]), "Nothing of the plant")
print("SPRIGS OK, colour, outline and size out of a photograph")
