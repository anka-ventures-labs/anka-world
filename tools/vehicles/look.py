"""See a finished car, from all round and through the cameras of the photographs it was made from.

    GODOT=... python3 -m tools.vehicles.look ASSET_FOLDER OUT_FOLDER [CAMERAS.json PHOTO_FOLDER]

CAMERAS is {name: {"c": [...], "size": [w, h], "photo": "file.jpg"}}, what photos.Camera.save() gives and the picture's name.
For each it writes NAME.png, and NAME_beside.jpg with the photograph on the left, the drawing on the right, and below them
the drawing's edges in red over the photograph. A drawing that only looks right from the side is not finished.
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
        done = subprocess.run([os.environ.get("GODOT", "godot"), "--path", HERE, "--audio-driver", "Dummy", "--script", "res://tools/vehicles/look.gd", "--", plan.name], capture_output=True, text=True, timeout=900)
    said = done.stdout + done.stderr
    if done.returncode or "ERROR:" in said or said.count("LOOK ") != len(views): raise SystemExit(said[-3000:])


def beside(photo, drawn, out):
    from PIL import Image
    b = Image.open(drawn).convert("RGB")
    a = Image.open(photo).convert("RGB").resize(b.size)
    grey = np.asarray(b.convert("L"), float)
    edge = np.hypot(*np.gradient(grey)) > 14
    over = np.asarray(a).copy()
    over[edge] = (255, 30, 30)
    sheet = Image.new("RGB", (b.width * 2, b.height * 2))
    sheet.paste(a, (0, 0)); sheet.paste(b, (b.width, 0)); sheet.paste(Image.fromarray(over), (0, b.height))
    sheet.paste(Image.blend(a, b, 0.5), (b.width, b.height))
    sheet.save(out, quality=88)


def main(asset, out, cameras=None, folder=None):
    views = [view(name, Camera.rough(at, to, 1500, (1280, 720))) for name, (at, to) in ROUND.items()]
    solved = json.loads(Path(cameras).read_text()) if cameras else {}
    views += [view(name, Camera(row["c"], row["size"])) for name, row in solved.items()]
    draw(asset, out, views)
    for name, row in solved.items(): beside(Path(folder) / row["photo"], Path(out) / (name + ".png"), Path(out) / (name + "_beside.jpg"))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5): raise SystemExit(__doc__)
    main(*sys.argv[1:])
