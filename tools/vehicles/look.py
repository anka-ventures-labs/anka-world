"""See a finished car, from all round and through the cameras of the photographs it was made from.

    GODOT=... python3 -m tools.vehicles.look ASSET_FOLDER OUT_FOLDER [CAMERAS.json PHOTO_FOLDER] [--only NAME,NAME]

CAMERAS is {name: {"c": [...], "size": [w, h], "photo": "file.jpg"}}, what photos.Camera.save() gives and the picture's name.
For each it writes NAME.png, and NAME_beside.jpg with the photograph on the left, the drawing on the right, and below them
the drawing's edges in red over the photograph. A camera of photos.solve's `loose` views has "page": [w, h] as well, the photograph's own size
in the same pixels, since its lens axis is not in the photograph's middle. A scooter is looked at from as much nearer as it is shorter. A drawing that only looks right from the side is not finished.
Without a screen, run it under xvfb-run. Lens distortion is not drawn: a few pixels at the corners.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .photos import Camera

HERE = Path(__file__).resolve().parent.parent.parent
ROUND = {"front": ((0, 1.2, -9), (0, 0.75, 0)), "rear": ((0, 1.2, 9), (0, 0.75, 0)), "left": ((-9, 1.0, 0), (0, 0.75, 0)), "right": ((9, 1.0, 0), (0, 0.75, 0)),
         "front_left": ((-5, 1.6, -6), (0, 0.7, 0)), "front_right": ((5, 1.6, -6), (0, 0.7, 0)), "rear_left": ((-5, 1.6, 6), (0, 0.7, 0)), "above": ((-4, 5.5, -5), (0, 0.6, 0)),
         "low": ((-2.6, 0.45, -4.2), (0, 0.7, -0.6)), "wheel": ((-2.6, 0.5, -1.4), (0, 0.4, -1.4))}


def nearer(asset):
    """The round for something shorter than a car."""
    long, _, high = json.loads((Path(asset) / "sheet.json").read_text()).get("size", (4.8, 1.9, 1.5))
    k = long / 4.8
    if k > 0.6: return ROUND
    middle = np.array([0, high * 0.5, 0])
    turn = lambda p: tuple(middle + (np.array(p) - [0, 0.75, 0]) * [k * 1.15, 1, k * 1.15] * [1, 0.75, 1])
    return {n: (turn(at), tuple(np.array(to) * [1, 0.75, k])) for n, (at, to) in ROUND.items()}


def whole(row):
    """The page round a photograph's lens axis that the photograph lies on, and where on it."""
    page, axis = np.array(row.get("page", row["size"]), float), np.array(row["size"], float) / 2
    half = np.maximum(axis, page - axis)
    return half * 2, half - axis, page


def view(name, camera, wide=1280):
    w, h = camera.size
    ahead, up = camera.sight([(w / 2, h / 2), (w / 2, 0)])
    k = min(1, wide / w)
    return dict(id=name, at=camera.place.tolist(), ahead=ahead.tolist(), up=(up - ahead * (up @ ahead)).tolist(), fov=float(np.degrees(2 * np.arctan(h / 2 / camera.focal))), size=[round(w * k), round(h * k)])


def draw(asset, out, views):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".json") as plan:
        json.dump(dict(asset=str(Path(asset).resolve()), out=str(out), views=views), plan)
        plan.flush()
        done = subprocess.run([os.environ.get("GODOT", "godot"), "--path", HERE, "--audio-driver", "Dummy", "--script", "res://tools/vehicles/look.gd", "--", plan.name], capture_output=True, text=True, timeout=float(os.environ.get("LOOK_TIMEOUT", 900)))
    said = done.stdout + done.stderr
    if done.returncode or "ERROR:" in said or said.count("LOOK ") != len(views): raise SystemExit(said[-3000:])


def beside(photo, drawn, out, row):
    from PIL import Image
    b = Image.open(drawn).convert("RGB")
    full, off, page = whole(row)
    if (full != page).any():
        k = b.width / full[0]
        b = b.crop([round(v * k) for v in (*off, *(off + page))])
    a = Image.open(photo).convert("RGB").resize(b.size)
    grey = np.asarray(b.convert("L"), float)
    edge = np.hypot(*np.gradient(grey)) > 14
    over = np.asarray(a).copy()
    over[edge] = (255, 30, 30)
    sheet = Image.new("RGB", (b.width * 2, b.height * 2))
    sheet.paste(a, (0, 0)); sheet.paste(b, (b.width, 0)); sheet.paste(Image.fromarray(over), (0, b.height))
    sheet.paste(Image.blend(a, b, 0.5), (b.width, b.height))
    sheet.save(out, quality=88)


def main(asset, out, cameras=None, folder=None, only=None):
    views = [view(name, Camera.rough(at, to, 1500, (1280, 720))) for name, (at, to) in nearer(asset).items()]
    solved = json.loads(Path(cameras).read_text()) if cameras else {}
    for name, row in solved.items():
        full, _, page = whole(row)
        views.append(view(name, Camera(row["c"], tuple(full)), 1280 * max(1, full[0] / page[0])))
    views = [v for v in views if only is None or v["id"] in only]
    draw(asset, out, views)
    for name, row in solved.items():
        if only is None or name in only: beside(Path(folder) / row["photo"], Path(out) / (name + ".png"), Path(out) / (name + "_beside.jpg"), row)


if __name__ == "__main__":
    said, only = sys.argv[1:], None
    if "--only" in said:
        i = said.index("--only")
        only = said[i + 1].split(",")
        said = said[:i] + said[i + 2:]
    if len(said) not in (2, 4): raise SystemExit(__doc__)
    main(*said, only=only)
