"""The lit sign of a bus: a line of text in dots, as a clear picture for `shows` in addons/anka_world/vehicles/car.gd.

    python3 tools/vehicles/shows.py OUT.png "*OCP1* OCEAN PARK *01*" [--size 1.45 0.271] [--rows 32] [--colour "#eef6e0"]
    python3 tools/vehicles/shows.py OUT.png "99X-000.00" --font FONT --size 1.0 0.235 --colour "#f2f3f4"

Words between stars are taller and two dots thick, as the number of a route is. Capitals, figures and - . : / & with all marks of Vietnamese; small letters become
capitals. The letters are strokes of our own. --size is that of the display in the bus's sheet, in metres, and --rows how many dots it has from top to bottom. What is too
wide is squeezed as far as its letters stay apart, then refused. With --font the letters are smooth, for a number that is painted on.
"""

import argparse
import re
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFont

DOT = 8  # pixels
# How wide a letter is for its height, and its strokes in a field of 1 by 1 whose origin is below on the left.
LETTERS = {
    "A": (0.70, [[(0, 0), (0.5, 1), (1, 0)], [(0.17, 0.33), (0.83, 0.33)]]),
    "B": (0.62, [[(0, 0), (0, 1), (0.7, 1), (1, 0.85), (1, 0.65), (0.7, 0.5), (0, 0.5)], [(0.7, 0.5), (1, 0.35), (1, 0.15), (0.7, 0), (0, 0)]]),
    "C": (0.62, [[(1, 0.8), (0.75, 1), (0.25, 1), (0, 0.8), (0, 0.2), (0.25, 0), (0.75, 0), (1, 0.2)]]),
    "D": (0.62, [[(0, 0), (0, 1), (0.65, 1), (1, 0.75), (1, 0.25), (0.65, 0), (0, 0)]]),
    "E": (0.55, [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 0.5), (0.8, 0.5)]]),
    "F": (0.55, [[(1, 1), (0, 1), (0, 0)], [(0, 0.5), (0.8, 0.5)]]),
    "G": (0.62, [[(1, 0.8), (0.75, 1), (0.25, 1), (0, 0.8), (0, 0.2), (0.25, 0), (0.75, 0), (1, 0.2), (1, 0.45), (0.6, 0.45)]]),
    "H": (0.62, [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]]),
    "I": (0.0, [[(0, 0), (0, 1)]]),
    "J": (0.5, [[(1, 1), (1, 0.2), (0.7, 0), (0.3, 0), (0, 0.2)]]),
    "K": (0.62, [[(0, 0), (0, 1)], [(1, 1), (0, 0.4)], [(0.35, 0.6), (1, 0)]]),
    "L": (0.52, [[(0, 1), (0, 0), (1, 0)]]),
    "M": (0.78, [[(0, 0), (0, 1), (0.5, 0.4), (1, 1), (1, 0)]]),
    "N": (0.62, [[(0, 0), (0, 1), (1, 0), (1, 1)]]),
    "O": (0.62, [[(0.25, 0), (0, 0.2), (0, 0.8), (0.25, 1), (0.75, 1), (1, 0.8), (1, 0.2), (0.75, 0), (0.25, 0)]]),
    "P": (0.62, [[(0, 0), (0, 1), (0.75, 1), (1, 0.85), (1, 0.6), (0.75, 0.45), (0, 0.45)]]),
    "Q": (0.62, [[(0.25, 0), (0, 0.2), (0, 0.8), (0.25, 1), (0.75, 1), (1, 0.8), (1, 0.2), (0.75, 0), (0.25, 0)], [(0.6, 0.3), (1, 0)]]),
    "R": (0.62, [[(0, 0), (0, 1), (0.75, 1), (1, 0.85), (1, 0.6), (0.75, 0.45), (0, 0.45)], [(0.5, 0.45), (1, 0)]]),
    "S": (0.62, [[(1, 0.82), (0.75, 1), (0.25, 1), (0, 0.85), (0, 0.65), (0.25, 0.5), (0.75, 0.5), (1, 0.35), (1, 0.15), (0.75, 0), (0.25, 0), (0, 0.18)]]),
    "T": (0.62, [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]]),
    "U": (0.62, [[(0, 1), (0, 0.2), (0.25, 0), (0.75, 0), (1, 0.2), (1, 1)]]),
    "V": (0.66, [[(0, 1), (0.5, 0), (1, 1)]]),
    "W": (0.9, [[(0, 1), (0.25, 0), (0.5, 0.7), (0.75, 0), (1, 1)]]),
    "X": (0.62, [[(0, 0), (1, 1)], [(0, 1), (1, 0)]]),
    "Y": (0.66, [[(0, 1), (0.5, 0.5), (1, 1)], [(0.5, 0.5), (0.5, 0)]]),
    "Z": (0.6, [[(0, 1), (1, 1), (0, 0), (1, 0)]]),
    "0": (0.55, [[(0.25, 0), (0, 0.2), (0, 0.8), (0.25, 1), (0.75, 1), (1, 0.8), (1, 0.2), (0.75, 0), (0.25, 0)]]),
    "1": (0.25, [[(0, 0.8), (1, 1), (1, 0)]]),
    "2": (0.55, [[(0, 0.8), (0.25, 1), (0.75, 1), (1, 0.8), (1, 0.6), (0, 0), (1, 0)]]),
    "3": (0.55, [[(0, 0.85), (0.25, 1), (0.75, 1), (1, 0.85), (1, 0.65), (0.7, 0.5), (1, 0.35), (1, 0.15), (0.75, 0), (0.25, 0), (0, 0.15)], [(0.4, 0.5), (0.7, 0.5)]]),
    "4": (0.58, [[(0.8, 0), (0.8, 1), (0, 0.3), (1, 0.3)]]),
    "5": (0.55, [[(1, 1), (0, 1), (0, 0.55), (0.7, 0.55), (1, 0.4), (1, 0.15), (0.75, 0), (0.25, 0), (0, 0.15)]]),
    "6": (0.55, [[(1, 0.85), (0.75, 1), (0.25, 1), (0, 0.8), (0, 0.2), (0.25, 0), (0.75, 0), (1, 0.15), (1, 0.4), (0.75, 0.55), (0, 0.55)]]),
    "7": (0.55, [[(0, 1), (1, 1), (0.35, 0)]]),
    "8": (0.55, [[(0.25, 0.5), (0, 0.65), (0, 0.85), (0.25, 1), (0.75, 1), (1, 0.85), (1, 0.65), (0.75, 0.5), (0.25, 0.5), (0, 0.35), (0, 0.15), (0.25, 0), (0.75, 0), (1, 0.15), (1, 0.35), (0.75, 0.5)]]),
    "9": (0.55, [[(0, 0.15), (0.25, 0), (0.75, 0), (1, 0.2), (1, 0.8), (0.75, 1), (0.25, 1), (0, 0.85), (0, 0.6), (0.25, 0.45), (1, 0.45)]]),
    "-": (0.35, [[(0, 0.5), (1, 0.5)]]),
    ".": (0.0, [[(0, 0), (0, 0)]]),
    ":": (0.0, [[(0, 0.2), (0, 0.2)], [(0, 0.75), (0, 0.75)]]),
    "/": (0.45, [[(0, 0), (1, 1)]]),
    "&": (0.66, [[(1, 0), (0.15, 0.75), (0.25, 1), (0.55, 1), (0.6, 0.8), (0, 0.35), (0, 0.12), (0.2, 0), (0.6, 0), (1, 0.4)]]),
}  # fmt: skip
# Marks in dots from the letter's middle and from its upper edge, or its lower one for the dot below. A second mark stands to the right of a roof.
MARKS = {
    "\u0300": [[(-1, 4), (1, 2)]], "\u0301": [[(-1, 2), (1, 4)]], "\u0303": [[(-3, 2), (-1, 3), (1, 2), (3, 3)]], "\u0309": [[(-1, 4), (1, 4), (1, 3), (0, 2)]],
    "\u0302": [[(-2, 2), (0, 4), (2, 2)]], "\u0306": [[(-2, 4), (-1, 2), (1, 2), (2, 4)]], "\u031b": [], "\u0323": [],
}  # fmt: skip


def letters(text, high, thick, page, x, base):
    """Draws a word whose lower left dot is at x, base and says where the next may begin."""
    pen = ImageDraw.Draw(page)
    for sign in re.findall(r".[\u0300-\u036f]*", unicodedata.normalize("NFD", text.upper().replace("\u0110", "D\u0335"))):
        if sign == " ":
            x += round(high * 0.45)
            continue
        if sign[0] not in LETTERS:
            raise SystemExit(f"No letter for {sign[0]!r}. There are {''.join(LETTERS)}")
        wide, strokes = LETTERS[sign[0]]
        wide = round(wide * high)
        lines = [[(x + a * wide, base - b * high) for a, b in s] for s in strokes]
        top, roof = base - high - (thick - 1), any(m in sign for m in "\u0302\u0306")
        for mark in sign[1:]:
            if mark == "\u0335":
                lines.append([(x - 2, base - high / 2), (x + wide * 0.45, base - high / 2)])
            elif mark == "\u031b":
                lines.append([(x + wide, base - high), (x + wide + 2, base - high - 1), (x + wide + 2, base - high - 2)])
            elif mark == "\u0323":
                lines.append([(x + wide / 2, base + 3)] * 2)
            elif mark in MARKS:
                aside = 4 if roof and mark not in "\u0302\u0306" else 0
                lines += [[(x + wide / 2 + aside + a, top - b) for a, b in s] for s in MARKS[mark]]
            else:
                raise SystemExit(f"No such mark: {unicodedata.name(mark)}")
        for line in lines:
            line = [(round(a), round(b)) for a, b in line]
            for i in range(thick):
                pen.line([(a + i, b) for a, b in line], 255)
                if thick > 1:
                    pen.line([(a + i, b - 1) for a, b in line], 255)
        x += wide + thick + 2
    return x


def dots(text, size, rows=32):
    """Which dots are lit, as an array of rows by columns."""
    wide = round(rows * size[0] / size[1])
    tall, low = round(rows * 0.5), round(rows * 0.38)
    page = Image.new("L", (wide * 4, rows))
    x, base = 0, rows // 2 + tall // 2
    for bold, thin in re.findall(r"\*([^*]+)\*|([^*]+)", text):
        x = letters(bold or thin.strip(), tall if bold else low, 2 if bold else 1, page, x, base) + round(rows * 0.12)
    lit = np.asarray(page) > 0
    used = np.flatnonzero(lit.any(0))
    lit = lit[:, used[0] : used[-1] + 1]
    # Too wide: columns between letters go first.
    while lit.shape[1] > wide:
        empty = np.flatnonzero(~lit.any(0))
        double = empty[1:][np.diff(empty) == 1]
        if not len(double):
            raise SystemExit(f"{text!r} needs {lit.shape[1]} columns, and the display has {wide}")
        lit = np.delete(lit, double[np.linspace(0, len(double) - 1, min(len(double), lit.shape[1] - wide)).astype(int)], 1)
    left = (wide - lit.shape[1]) // 2
    return np.pad(lit, ((0, 0), (left, wide - lit.shape[1] - left)))


def smooth(text, size, font, high=192):
    fine = ImageFont.truetype(str(font), high * 2)
    box = fine.getbbox(text)
    ink = Image.new("L", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(ink).text((-box[0], -box[1]), text, 255, font=fine)
    wide = round(high * size[0] / size[1])
    tall = round(high * 0.76)
    ink = ink.resize((min(round(wide * 0.94), round(ink.width * tall / ink.height)), tall), Image.LANCZOS)
    page = Image.new("L", (wide, high))
    page.paste(ink, ((wide - ink.width) // 2, (high - tall) // 2))
    return np.asarray(page)


def picture(text, size, rows=32, colour="#eef6e0", font=None):
    """RGBA, clear where nothing is lit."""
    if font:
        seen = smooth(text, size, font)
    else:
        a = (np.arange(DOT) - (DOT - 1) / 2) / (DOT / 2)
        seen = np.kron(dots(text, size, rows), np.hypot(*np.meshgrid(a, a)) < 0.85).astype(np.uint8) * 255
    tone = [int(colour[i : i + 2], 16) for i in (1, 3, 5)]
    return Image.fromarray(np.dstack([np.full_like(seen, c) for c in tone] + [seen]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out")
    p.add_argument("text")
    p.add_argument("--size", nargs=2, type=float, default=[1.45, 0.271])
    p.add_argument("--rows", type=int, default=32)
    p.add_argument("--colour", default="#eef6e0")
    p.add_argument("--font")
    a = p.parse_args()
    picture(a.text, a.size, a.rows, a.colour, a.font).save(a.out)
