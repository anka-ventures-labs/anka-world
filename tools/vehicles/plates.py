"""Number plates of a country, for the cars on its roads.

    python3 tools/vehicles/plates.py LAYOUT.json OUT

LAYOUT describes one plate, in millimetres from its upper left corner:

  size      [305, 152]
  colour    of the plate, and `edge` {"colour", "width", "inset", "radius"} for a frame line
  lines     each with `at` (its middle), `height` of a capital, `font` (a file beside the layout or from the working folder), `colour`, and `wide` to
            squeeze or stretch it to that width. Either `text`, the same on all, or `number`, a pattern: 9 a digit, A a letter,
            [KLM] one of these, anything else as it stands
  holes     [[x, y], ...] of the screws
  count     how many plates, and `seed`
  fine      pixels a millimetre, 2 if not said, which is sharp to a metre away. A country with several kinds of plate does with 1
  front     where the front one has another shape: a layout of its own with `size`, `lines` and so on, whose lines have `same`, a text in which
            {0} is what the first line of the other says and {1} the second. What it leaves out is as on the other

Choose a pattern that is never issued, so that no plate is somebody's. OUT gets plates.png.bin, one below the other, plates.json, and front.png.bin if there is a `front`. In the
game `Fleet.plates("res://data/plates")` reads them. Fonts stay where they are: only drawn letters go into the picture.
"""

import json
import random
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

def number(pattern, dice):
    out = ""
    for some, digit, letter, other in re.findall(r"\[(\w+)\]|(9)|(A)|(.)", pattern):
        out += dice.choice(some or (digit and "0123456789") or (letter and "ABCDEFGHJKLMNPRSTUVWXYZ") or other)
    return out


def numbers(layout):
    """For each plate the text of each line. No two plates are the same."""
    dice, seen, out = random.Random(layout.get("seed", 1)), set(), []
    for _ in range(layout["count"] * 50):
        row = tuple(line["text"] if "text" in line else number(line["number"], dice) for line in layout["lines"])
        if row not in seen:
            seen.add(row)
            out.append(row)
        if len(out) == layout["count"]:
            return out
    raise SystemExit("The pattern has not enough numbers")


def draw(layout, words, folder):
    rough = 3  # drawn larger and brought down, for smooth edges
    k = layout.get("fine", 2.0) * rough
    wide, high = (round(n * k) for n in layout["size"])
    plate = Image.new("RGB", (wide, high), layout["colour"])
    pen = ImageDraw.Draw(plate)
    if edge := layout.get("edge"):
        i = edge.get("inset", 2) * k
        pen.rounded_rectangle([i, i, wide - i, high - i], edge.get("radius", 6) * k, outline=edge["colour"], width=round(edge["width"] * k))
    for line, text in zip(layout["lines"], words):
        path = folder / line["font"] if (folder / line["font"]).exists() else Path(line["font"])
        font = ImageFont.truetype(str(path), 400)
        cap = font.getbbox("H", anchor="ls")
        left, top, right, bottom = font.getbbox(text, anchor="ls")
        # Room for what hangs below the line, with the middle of a capital in the middle.
        above, below = max(-top, -cap[1]), max(bottom, 0)
        half = max(above + cap[1] / 2, below - cap[1] / 2)
        ink = Image.new("L", (right - left, round(half * 2)))
        ImageDraw.Draw(ink).text((-left, half - cap[1] / 2), text, 255, font, anchor="ls")
        s = line["height"] * k / -cap[1]
        ink = ink.resize((round(line["wide"] * k if "wide" in line else ink.width * s), round(ink.height * s)), Image.Resampling.LANCZOS)
        plate.paste(line["colour"], (round(line["at"][0] * k - ink.width / 2), round(line["at"][1] * k - ink.height / 2)), ink)
    for x, y in layout.get("holes", []):
        pen.ellipse([(x - 3) * k, (y - 3) * k, (x + 3) * k, (y + 3) * k], fill="#8a8d90")
    return plate.resize((wide // rough, high // rough), Image.Resampling.LANCZOS)


def keep(rows, path):
    sheet = Image.new("RGB", (rows[0].width, rows[0].height * len(rows)))
    for i, row in enumerate(rows):
        sheet.paste(row, (0, i * row.height))
    sheet.quantize(64, dither=Image.Dither.NONE).save(path, "PNG", optimize=True)


def main(layout_path, out):
    layout, folder = json.loads(Path(layout_path).read_text()), Path(layout_path).parent
    words = numbers(layout)
    rows = [draw(layout, w, folder) for w in words]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    keep(rows, out / "plates.png.bin")
    about = {"size": [n / 1000 for n in layout["size"]], "count": len(rows)}
    if "front" in layout:
        front = {**layout, "holes": [], **layout["front"]}
        keep([draw(front, [line["same"].format(*w) for line in front["lines"]], folder) for w in words], out / "front.png.bin")
        about["front"] = [n / 1000 for n in front["size"]]
    (out / "plates.json").write_text(json.dumps(about) + "\n")
    return rows


if __name__ == "__main__":
    main(*sys.argv[1:])
