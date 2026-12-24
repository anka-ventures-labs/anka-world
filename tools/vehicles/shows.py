"""The lit signs of a bus: a text in dots, as a clear picture for `shows` in addons/anka_world/vehicles/car.gd.

    python3 tools/vehicles/shows.py FONT OUT.png "OCP1  OCEAN PARK 01" [--size 1.45 0.271] [--rows 24] [--colour "#fff4d6"] [--plain]

--size is that of the display in the bus's sheet, in metres. --rows is how many dots stand one over another. --plain draws smooth letters, for a number that is
painted on. The text is squeezed if it is too wide for the display.
"""

import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def picture(font, text, size, rows=24, colour="#fff4d6", plain=False):
    """RGBA. In dots, 8 pixels for each."""
    high = 192 if plain else rows
    wide = max(1, round(high * size[0] / size[1]))
    fine = 8 if not plain else 2
    face = ImageFont.truetype(str(font), round(high * fine * 0.9))
    box = face.getbbox(text)
    ink = Image.new("L", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(ink).text((-box[0], -box[1]), text, 255, font=face)
    k = min(0.76 * high / ink.height, 10)
    ink = ink.resize((max(1, min(round(wide * 0.94), round(ink.width * k))), max(1, round(ink.height * k))), Image.LANCZOS)
    page = Image.new("L", (wide, high))
    page.paste(ink, ((wide - ink.width) // 2, (high - ink.height) // 2))
    seen = np.asarray(page)
    if not plain:
        a = (np.arange(8) - 3.5) / 3.4
        dot = np.hypot(*np.meshgrid(a, a)) < 0.9
        seen = np.kron(seen > 110, dot).astype(np.uint8) * 255
    tone = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return Image.fromarray(np.dstack([np.full_like(seen, c) for c in tone] + [seen]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("font")
    p.add_argument("out")
    p.add_argument("text")
    p.add_argument("--size", nargs=2, type=float, default=[1.45, 0.271])
    p.add_argument("--rows", type=int, default=24)
    p.add_argument("--colour", default="#fff4d6")
    p.add_argument("--plain", action="store_true")
    a = p.parse_args()
    picture(a.font, a.text, a.size, a.rows, a.colour, a.plain).save(a.out)
