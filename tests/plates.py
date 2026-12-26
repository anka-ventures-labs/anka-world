"""Checks tools/vehicles/plates.py on a made-up country's plate."""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import PIL.ImageFont as fonts
from vehicles import plates

with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    (folder / "any.ttf").write_bytes(fonts.load_default(20).font_bytes)
    layout = dict(size=[330, 165], colour="#ffffff", edge=dict(colour="#000000", width=2), count=9, holes=[[20, 20]], lines=[
        dict(text="AB", font="any.ttf", at=[165, 40], height=30, colour="#ff0000"),
        dict(number="9[XY]-AA999", font="any.ttf", at=[165, 110], height=60, wide=280, colour="#0000ff"),
    ])  # fmt: skip
    (folder / "layout.json").write_text(json.dumps(layout))
    words = plates.numbers(layout)
    assert words == plates.numbers(layout) and len({w for _, w in words}) == 9
    assert all(a == "AB" and b[0].isdigit() and b[1] in "XY" and b[2] == "-" and b[5:].isdigit() for a, b in words)
    plates.main(folder / "layout.json", folder / "out")
    assert json.loads((folder / "out/plates.json").read_text()) == {"size": [0.33, 0.165], "count": 9}
    sheet = np.asarray(Image.open(folder / "out/plates.png.bin").convert("RGB")).astype(int)
    assert sheet.shape == (330 * 9, 660, 3)
    one = sheet[:330]
    y, x = np.where((one[..., 2] > 150) & (one[..., 0] < 90))
    assert abs(x.min() - 50) < 10 and abs(x.max() - 610) < 10 and abs(y.min() - 160) < 6 and abs(y.max() - 280) < 6, "as wide and high as asked, in its place"
    layout["fine"], layout["front"] = 1, dict(size=[520, 110], lines=[dict(same="{1} {0}", font="any.ttf", at=[260, 55], height=60, wide=440, colour="#00aa00")])
    (folder / "layout.json").write_text(json.dumps(layout))
    plates.main(folder / "layout.json", folder / "both")
    assert json.loads((folder / "both/plates.json").read_text()) == {"size": [0.33, 0.165], "count": 9, "front": [0.52, 0.11]}
    front = np.asarray(Image.open(folder / "both/front.png.bin").convert("RGB")).astype(int)
    assert front.shape == (110 * 9, 520, 3) and np.asarray(Image.open(folder / "both/plates.png.bin")).shape == (165 * 9, 330)
    x = np.where((front[:110, :, 1] > 130) & (front[:110, :, 0] < 90))[1]
    assert abs(x.min() - 40) < 6 and abs(x.max() - 480) < 6, "the front one has a shape of its own"
    assert len({front[i * 110:i * 110 + 110].tobytes() for i in range(9)}) == 9, "and the number of its car"
    try:
        plates.numbers(dict(layout, lines=[dict(number="[AB]")]))
    except SystemExit:
        pass
    else:
        raise AssertionError("nine plates of two numbers")
print("PLATES OK")
