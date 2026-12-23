"""What is printed and shown on the dispenser: python3 picture.py OUT_FOLDER [PLACE.json]

face is everything on the black front, crown and panel the two boards that carry a station's colours. They end in .webp.bin, so that Godot
leaves them alone. Places come off the
flattened photographs (build.py). A PLACE has its own, and gives them to fixture.gd as `pictures`:

    {"number": "3", "grades": [["87", "Regular", 4.79], ...], "sale": 48.52, "ink": "#1d5c4a", "paper": "#f2efe6", "name": "MOONBUCKS"}

No real station's name or mark belongs in here. Where alpha is below 1 the picture gives light of its own.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FACE = (-0.4625, 0.700, 0.925)  # Left and bottom in metres, seen from the front, and how wide and high it is.
FONTS = "/System/Library/Fonts/Supplemental/"
USUAL = dict(number="1", grades=[["87", "Regular", 4.79], ["89", "Plus", 4.99], ["91", "Premium", 5.19]], sale=48.52, ink="#27506b", paper="#eef0ee", name="")
SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def drawn(x, y):
    """Metres from a place on the flattened drawing at 1.359 mm a pixel."""
    return (x - 456) * 0.001359, 2.72 - 0.001359 * y


class Sheet:
    def __init__(self, wide, high, left, bottom, across, ground, finer=2):
        self.k, self.left, self.top = wide * finer / across, left, bottom + across * high / wide
        self.size = (wide, high)
        self.ink = Image.new("RGB", (wide * finer, high * finer), ground)
        self.lit = Image.new("L", self.ink.size, 0)
        self.d, self.l = ImageDraw.Draw(self.ink), ImageDraw.Draw(self.lit)

    def at(self, x, y):
        return (x - self.left) * self.k, (self.top - y) * self.k

    def box(self, x0, y0, x1, y1, colour, r=0.0, glow=0.0, line=None, wide=0.0008):
        """Corners in drawing pixels."""
        (a, b), (c, d) = self.at(*drawn(x0, y0)), self.at(*drawn(x1, y1))
        self.d.rounded_rectangle((a, b, c, d), r * self.k, fill=colour, outline=line, width=max(1, int(wide * self.k)) if line else 0)
        if glow:
            self.l.rounded_rectangle((a, b, c, d), r * self.k, fill=int(255 * glow))

    def text(self, x, y, words, tall, colour="white", face="Arial Bold", anchor="mm"):
        """`tall` is the height of a capital in millimetres."""
        font = ImageFont.truetype(FONTS + face + ".ttf", max(4, int(tall * 1e-3 * self.k / 0.716)))
        self.d.multiline_text(self.at(*drawn(x, y)), words, font=font, fill=colour, anchor=anchor, align="center" if anchor[0] == "m" else "left", spacing=tall * 0.6e-3 * self.k)

    def digits(self, right, y, words, tall, colour):
        """Seven-segment figures, ending at `right`. `tall` in millimetres."""
        h = tall * 1e-3 * self.k
        w, t = h * 0.52, h * 0.09
        x, y = self.at(*drawn(right, y))
        lean = lambda px, py: (px - (py - y) * 0.07, py)
        for c in reversed(words):
            if c == ".":
                x -= t * 1.4
                self.d.ellipse((x - t * 0.6, y + h / 2 - t, x + t * 0.6, y + h / 2 + t * 0.2), fill=colour)
                continue
            x -= w + t * 1.8
            if c == " ":
                continue
            x0, x1, y0, y1 = x, x + w, y - h / 2, y + h / 2
            across, down = {"a": y0, "g": y, "d": y1}, {"f": (x0, y0, y), "b": (x1, y0, y), "e": (x0, y, y1), "c": (x1, y, y1)}
            g, s = t * 0.16, t / 2
            for q in SEGMENTS[c]:
                if q in across:
                    v = across[q]
                    p = [(x0 + g, v), (x0 + g + s, v - s), (x1 - g - s, v - s), (x1 - g, v), (x1 - g - s, v + s), (x0 + g + s, v + s)]
                else:
                    u, a, b = down[q]
                    p = [(u, a + g), (u + s, a + g + s), (u + s, b - g - s), (u, b - g), (u - s, b - g - s), (u - s, a + g + s)]
                self.d.polygon([lean(*z) for z in p], fill=colour)

    def save(self, path):
        a = Image.merge("RGBA", (*self.ink.split(), self.lit.point(lambda v: 255 - v)))
        a.resize(self.size, Image.LANCZOS).save(path, "WEBP", quality=88, method=6, exact=True)


def words(s, x, y, wide, lines, tall, colour, seed):
    """Small print that nobody can read from where they stand: grey bars as long as words."""
    rng = np.random.default_rng(seed)
    for i in range(lines):
        u = x
        while u < x + wide - 3:
            w = min(rng.uniform(2, 9), x + wide - u)
            s.box(u, y + i * tall * 1.9, u + w, y + i * tall * 1.9 + tall, colour)
            u += w + 1.4


def front(place):
    s = Sheet(2048, 2048, *FACE[:2], FACE[2], "#141517")
    glass, dark = "#cfe2f4", "#1c2430"
    s.box(302, 820, 610, 1462, "#17181b", 0.02)
    # What was sold.
    s.box(372, 862, 548, 950, "#0b0c0e", 0.004)
    s.box(396, 873, 518, 938, glass, 0.002, 0.85)
    gallons = place["sale"] / (place["grades"][0][2] + 0.009)
    s.digits(515, 891, f"{place['sale']:.2f}", 28, dark)
    s.digits(503, 923, f"{gallons:.3f}", 18, dark)
    s.text(456, 868, "This Sale", 3.2, "#9a9da2", "Arial")
    s.text(457, 944, "Gallons", 3.4)
    s.text(385, 888, "$", 9)
    for x in (320, 564):
        for i in range(7):
            s.box(x, 880 + i * 9, x + 31, 884 + i * 9, "#050506", 0.002)
    # The screen and its keys.
    s.box(316, 958, 597, 1128, "#1b1c1f", 0.004)
    s.box(340, 977, 575, 1115, "#121316", 0.004)
    s.box(383, 990, 532, 1103, "#e9eef2", 0.001, 0.8)
    s.box(383, 990, 532, 1010, place["ink"], 0, 0.8)
    s.text(457, 1000, (place["name"] or "WELCOME"), 9)
    s.text(457, 1046, "Insert, swipe or tap card\nor pay inside", 6.6, "#1b2733")
    s.text(457, 1086, "Regular 87 is on the left", 4.2, "#53626f", "Arial")
    for y in (1014, 1040, 1066, 1092):
        for x in (359, 556):
            s.box(x - 7, y - 6.5, x + 7, y + 6.5, "#dfe1e0", 0.002)
    s.box(340, 1117, 578, 1126, "#f1f1ee")
    s.text(384, 1121.5, "CHIP CARDS", 4, "#b3261c")
    s.text(495, 1121.5, "Leave your card in until prompted to remove", 3.6, "#b3261c", "Arial")
    # Keys, readers and the receipt.
    s.box(304, 1135, 608, 1270, "#1a1b1e", 0.003)
    s.box(310, 1172, 360, 1212, "#0b0b0c", 0.001, line="#c9cac8")
    for i in range(4):
        for x in (313, 347):
            s.box(x, 1180 + i * 7.6, x + 10, 1185.6 + i * 7.6, "#e8e8e6", 0.001)
    s.box(326, 1181, 344, 1206, "#e8e8e6")
    s.text(335, 1193, "SEE\nSCREEN\nABOVE", 2.2, "#111")
    s.text(354, 1262, "RECEIPT", 4)
    s.box(398, 1138, 496, 1262, "#0d0e10", 0.004)
    s.box(424, 1180, 478, 1235, "#a9aba8", 0.002)
    for i, row in enumerate(("123\u2715", "456\u25c0", "789?", "\u20220#\u25cb")):
        for j, c in enumerate(row):
            x, y = 431.5 + j * 13, 1187.5 + i * 13.4
            s.box(x - 5.4, y - 5.2, x + 5.4, y + 5.2, "#c9cbc7" if j < 3 else ("#b8493c", "#d2b545", "#8f9390", "#4c9a5b")[i], 0.001, line="#6d6f6c", wide=0.0004)
            s.text(x, y, c, 4.4, "#17181a", "Arial Unicode" if ord(c) > 127 else "Arial Bold")
    s.box(528, 1150, 576, 1188, "#0a0b0d", 0.003, line="#8d9092")
    x, y = s.at(*drawn(546, 1169))
    for i in range(4):
        q = (4 + i * 3.6) * 0.00136 * s.k
        for d, c in ((s.d, "#58a9ff"), (s.l, 220)):
            d.arc((x - q, y - q, x + q, y + q), -42, 42, fill=c, width=int(0.0022 * s.k))
    s.box(498, 1191, 600, 1202, "#efefec")
    for i, c in enumerate(("#2c4a8c", "#c23b2e", "#2f7f9e", "#d98e2b", "#3b3f45")):
        s.box(530 + i * 13, 1193, 540 + i * 13, 1200, c)
    s.box(492, 1205, 566, 1262, "#8f9191", 0.004)
    s.box(508, 1217, 550, 1255, "#1b1c1e", 0.003)
    s.box(516, 1217, 542, 1240, "#5e6061", 0.003)
    s.box(553, 1222, 557, 1226, "#64ff8a", 0.001, 0.9)
    s.box(572, 1226, 602, 1244, "#1a1b1e", 0.002, line="#d8d8d5")
    s.box(572, 1230, 602, 1234, "#d8d8d5")
    s.text(587, 1254, "INSERT", 3)
    # The grades.
    s.box(300, 1275, 615, 1432, "#101113", 0.003)
    for (grade, name, price), x in zip(place["grades"], (358, 461, 564)):
        s.text(x, 1290, name, 7)
        s.text(x - 25, 1310, "$", 5)
        s.box(x - 19, 1302, x + 19, 1319, glass, 0.001, 0.85)
        s.digits(x + 17, 1310.5, f"{price:.2f}9", 14, dark)
        s.text(x, 1327, "Price per gallon, all taxes included", 1.7, "#c5c6c4", "Arial")
        s.text(x, 1343, "Unleaded Gasoline", 4, "#e6e6e3", "Arial")
        s.box(x - 23, 1364, x + 23, 1412, "#f7d713", 0.008, line="#15120a", wide=0.0012)
        s.text(x, 1371, "MINIMUM OCTANE RATING", 1.7, "#15120a")
        s.text(x, 1375.5, "(R+M)/2 METHOD", 1.7, "#15120a")
        s.text(x, 1390, grade, 17, "#15120a")
        s.text(x, 1405.5, "P R E S S", 2.6, "#15120a")
    # What is stuck on beside them.
    s.box(640, 866, 704, 958, "#f3f3f0", 0.006)
    s.text(672, 884, "PUMP", 10, "#111")
    s.text(672, 925, str(place["number"]), 40, "#111", "Arial Black")
    s.box(720, 868, 778, 916, "#f3f3f0", 0.003, line="#111")
    s.text(749, 892, "Contains\nup to 10%\nEthanol", 5, "#111")
    s.box(640, 970, 714, 1078, "#f3f3f0", 0.002)
    s.box(640, 970, 714, 986, "#b8231b", 0.002)
    s.text(677, 978, "WARNING", 7.4)
    for i in range(3):
        s.text(677, 994 + i * 28, ("NO SMOKING", "STOP ENGINE", "FILL NO CANS IN TRUCKS")[i], 3.1, "#b8231b")
        words(s, 644, 1000 + i * 28, 66, 5, 2.0, "#8a8c8b", i)
    s.text(668, 1298, "INSTRUCTIONS", 4.4)
    s.text(668, 1316, "1 Pay\n2 Remove nozzle\n3 Select grade", 3.6, "#e2e2df", "Arial")
    s.text(668, 1340, "\u25c0", 9, "#f7d713", "Arial Unicode")
    s.box(150, 880, 262, 950, "#f3f3f0", 0.003)
    s.text(206, 892, "VAPOR RECOVERY", 5.2, "#1d4f8c")
    words(s, 156, 902, 100, 9, 2.2, "#8a8c8b", 9)
    return s


def boards(place):
    crown = Sheet(2048, 512, -0.70, 2.20, 1.40, place["paper"])
    a = crown.at(0, 2.293)[1]
    crown.d.rectangle((0, a, crown.ink.width, crown.ink.height), fill=place["ink"])
    panel = Sheet(1024, 672, -0.4625, 0.105, 0.925, place["paper"])
    b = panel.at(0, 0.25)[1]
    panel.d.rectangle((0, b, panel.ink.width, panel.ink.height), fill=place["ink"])
    if place["name"]:
        for s, y, tall in ((crown, 2.40, 80), (panel, 0.47, 62)):
            font = ImageFont.truetype(FONTS + "Arial Black.ttf", int(tall * 1e-3 * s.k / 0.716))
            s.d.text(s.at(0, y), place["name"], font=font, fill=place["ink"], anchor="mm")
    return crown, panel


def write(folder, place={}):
    place, folder = {**USUAL, **place}, Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    crown, panel = boards(place)
    for name, s in (("face", front(place)), ("crown", crown), ("panel", panel)):
        s.save(folder / f"{name}.webp.bin")


if __name__ == "__main__":
    write(sys.argv[1], json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else {})
