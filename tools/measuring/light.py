#!/usr/bin/env python3
"""How bright the parts of a street are on photographs, beside each other, and on a picture of your own: road, wall, sky, or whatever you name.

    python3 tools/measuring/light.py light.json PHOTOGRAPHS [--picture OURS.png] [--gain 1.15] [--white 2.5] [--contrast 1.35]

PHOTOGRAPHS is a folder with the files that light.json names. It holds where they come from and where to read, so a photograph that may not be passed on need not lie in the repository:

    {"photographs": [{"file": "bus.jpg", "page": "https://...", "wide": 660, "boxes": {"road": [40, 420, 170, 485], "wall": [570, 20, 658, 170], "sky": [10, 20, 180, 120]}}],
     "ours": {"wide": 960, "boxes": {"road": [10, 330, 100, 420], "wall": [110, 10, 700, 90], "sky": [780, 10, 930, 60]}},
     "plain": ["wall"], "against": "road"}

A box is left, top, right, bottom in the picture scaled to `wide`. Each part gives the middle of its box, as linear luminance: the sRGB curve undone and nothing else. One in `plain` is a grey or white
surface with other things before it, windows and leaves: it gives the upper quarter of what is grey there. Each is also said in shares of `against`, which is what to compare: the exposure of a camera
falls out of it, its own tone curve does not. Among three photographs of one morning the wall still had from 2.8 to 3.7 times the light of the road, so take several.

`--gain` and `--white` reckon what your picture would be with that much more light and that white point (`tonemap_white` of lighting/light_rig.gd), before anything is drawn again. It takes greys through Godot's
AgX curve and back, so colours are near and not exact, and light that a change of the scene would bring is not in it.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722])
GREY = 0.18
# As lighting/light_rig.gd sets them.
WHITE, CONTRAST = 16.29, 1.35


def linear(path, wide):
    from PIL import Image

    with Image.open(path) as im:
        a = np.asarray(im.convert("RGB").resize((wide, round(im.height * wide / im.width)), Image.LANCZOS)) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def read(a, boxes, plain=()):
    """{part: luminance}"""
    out = {}
    for part, (left, top, right, bottom) in boxes.items():
        c = a[top:bottom, left:right].reshape(-1, 3)
        if not len(c) or right > a.shape[1] or bottom > a.shape[0]: raise SystemExit(f"The box of {part} does not lie in a picture of {a.shape[1]} by {a.shape[0]}")
        y = c @ LUMA
        if part in plain:
            y = y[c.max(1) - c.min(1) < 0.22 * c.max(1)]
            if not len(y): raise SystemExit(f"Nothing in the box of {part} is grey")
        out[part] = float(np.percentile(y, 75) if part in plain else np.median(y))
    return out


def curve(x, contrast=CONTRAST, white=WHITE):
    """Godot 4.7's AgX for a grey of that much light."""
    x = np.asarray(x, float)
    toe = (1 / GREY - 1) * GREY**contrast
    slope = contrast * GREY ** (contrast - 1) * toe / (GREY**contrast + toe) ** 2
    room, top = white - GREY, 1 - GREY
    bend, s = slope * room * room / top, x - GREY
    low = np.maximum(x, 1e-9) ** contrast
    return np.where(x < GREY, low / (low + toe), slope * s * (1 + s / bend) / (1 + slope * s / top) + GREY)


def shown(a, gain=1.0, contrast=CONTRAST, white=WHITE):
    """A picture drawn with the usual curve, as it would be with more light through another."""
    light = np.geomspace(1e-5, WHITE, 4000)
    y = a @ LUMA
    then = curve(np.interp(y, curve(light), light) * gain, contrast, white)
    return np.clip(a * (then / np.maximum(y, 1e-6))[..., None], 0, 1)


def say(name, got, against):
    print(f"{name[:26]:26s} " + "   ".join(f"{part} {v:.3f}" + (f" ({v / got[against]:.2f})" if against in got and part != against else "") for part, v in got.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("list", type=Path)
    parser.add_argument("photographs", type=Path)
    parser.add_argument("--picture", type=Path)
    parser.add_argument("--gain", type=float, default=1.0)
    parser.add_argument("--white", type=float, default=WHITE)
    parser.add_argument("--contrast", type=float, default=CONTRAST)
    args = parser.parse_args()
    book = json.loads(args.list.read_text())
    plain, against = book.get("plain", []), book.get("against", "road")
    got, missing = [], []
    for row in book["photographs"]:
        file = args.photographs / row["file"]
        if not file.exists():
            missing.append(row)
            continue
        got.append(read(linear(file, row["wide"]), row["boxes"], plain))
        say(row.get("name", file.stem), got[-1], against)
    for row in missing: print(f"Not there: {row['file']}, from {row.get('page', 'nobody says where')}")
    if not got: raise SystemExit("No photograph to read")
    parts = [p for p in got[0] if all(p in g for g in got)]
    say(f"middle of {len(got)}", {p: float(np.median([g[p] for g in got])) for p in parts}, against)
    if args.picture:
        a, ours = linear(args.picture, book["ours"]["wide"]), book["ours"]["boxes"]
        say("ours", read(a, ours, plain), against)
        if (args.gain, args.white, args.contrast) != (1.0, WHITE, CONTRAST):
            say(f"x {args.gain}, white {args.white:g}", read(shown(a, args.gain, args.contrast, args.white), ours, plain), against)


if __name__ == "__main__":
    sys.exit(main())
