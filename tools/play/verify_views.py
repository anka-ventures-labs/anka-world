"""Check that a folder of captured views holds real pictures that match what was recorded.

    python3 verify_views.py views.json CAPTURES [--require landscape.crowns ...]

views.json is a list of {"id": ...}. CAPTURES holds ID.png and metrics.json, one record for
each ID with `lab` from lab/frame.gd camera_record(). Blank, flat, missing and swapped
pictures are refused, and so is a record whose --require field is not a number above zero.
"""
import argparse
import json
import math
from pathlib import Path

from PIL import Image


def sample_luma(image):
    # Match Frame.measure's origin, stride, RGB coefficients and rounding.
    pixels = image.load()
    total = count = 0
    for y in range(0, image.height, 4):
        for x in range(0, image.width, 4):
            r, g, b = pixels[x, y]
            total += int(0.2126*r + 0.7152*g + 0.0722*b + 0.5)
            count += 1
    return count, total / count


def verify_view(image, lab, name):
    stats = lab["display"]
    if list(image.size) != lab["pixels"]:
        raise ValueError(f"{name} unexpected size")
    pixels = image.convert("L")
    black = pixels.histogram()[0] / (image.width * image.height)
    low, high = pixels.getextrema()
    if (black >= .99 or low == high
            or not 0 <= stats["black_fraction"] < .99
            or not 0 < stats["mean_y"] < 255
            or not 0 <= stats["p5_y"] < stats["p95_y"] <= 255):
        raise ValueError(f"{name} blank or flat frame")
    count, mean = sample_luma(image)
    # Allow CPU float rounding at half-code boundaries.
    if count != stats["samples"] or not math.isclose(mean, stats["mean_y"], abs_tol=.01):
        raise ValueError(f"{name} image does not match recorded luma")


def field(record, path):
    for key in path.split("."):
        record = record.get(key, {}) if isinstance(record, dict) else {}
    return record


def verify(manifest, folder, require=()):
    views = json.loads(manifest.read_text())
    report = json.loads((folder / "metrics.json").read_text())
    expected = [view["id"] for view in views]
    if not expected or len(set(expected)) != len(expected) or set(expected) != set(report):
        raise ValueError("Capture IDs differ from the view manifest")
    seen = {}
    for view in views:
        name = view["id"]
        record = report[name]
        for path in require:
            value = field(record, path)
            if type(value) not in (int, float) or value <= 0:
                raise ValueError(f"{name} missing measurement: {path}")
        for key in ("hour", "rain"):
            if key in view and record.get(key) != view[key]:
                raise ValueError(f"{name} unexpected {key}")
        with Image.open(folder / (name + ".png")) as source:
            image = source.convert("RGB")
        verify_view(image, record["lab"], name)
        twin = seen.setdefault(image.tobytes(), name)
        if twin != name:
            raise ValueError(f"{name} is the same picture as {twin}")
    return len(expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--require", nargs="*", default=[])
    args = parser.parse_args()
    try:
        count = verify(args.manifest, args.folder, args.require)
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
    print(f"{count} views are real pictures and match their records")
