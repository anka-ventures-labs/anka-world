"""Compare wheel bands in originals or camera-matched renders. No photo data is written."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation


def sample(camera, centre, width, wheel):
    # Ranges in metres, sampled around the wheel, including spoke gaps.
    radius = np.arange(185, 361, 5)[:, None] / 1000.
    angle = np.arange(240)[None, :] * (np.pi / 120)
    points = np.stack([np.zeros((len(radius), 240)), radius * np.cos(angle), radius * np.sin(angle)], axis=2)
    q = Rotation.from_rotvec(camera[:3]).apply(points.reshape(-1, 3) + centre - camera[3:6])
    if camera[9] or (q[:, 2] <= 0).any():
        raise ValueError("This view needs a lens correction or a different camera")
    uv = (q[:, :2] / q[:, 2:] * np.exp(camera[6]) + camera[7:9]) * (wheel.shape[1] / width)
    x, y = np.rint(uv).astype(int).T
    if min(x.min(), y.min()) < 0 or x.max() >= wheel.shape[1] or y.max() >= wheel.shape[0]:
        raise ValueError("Wheel outside the frame")
    values = wheel[y, x].reshape(-1, 240)
    return [float(np.median(values[(radius[:, 0] >= a) & (radius[:, 0] < b)]))
            for a, b in ((.300, .340), (.195, .270))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    data = json.loads((here / "measured/joint.json").read_text())
    sheet = json.loads((here.parents[2] / "assets/cars/model_y/sheet.json").read_text())
    print("view  tyre  spokes   source")
    for key, part, x in [("103", "wheel-fl", -.935), ("104", "wheel-rl", -.942)]:
        pivot = sheet["parts"][part]["pivot"]
        centre = np.array([x, pivot[1], pivot[2]])
        width, height = data["size"][key]
        for folder in args.folders:
            file = folder / (key + ".png")
            if not file.exists():
                file = folder / (key + ".jpg")
            with Image.open(file) as image:
                if abs(image.height - image.width * height / width) > 1:
                    raise ValueError(f"Unexpected crop in {file}")
                tyre, spokes = sample(np.array(data["cams"][key]), centre, width, np.asarray(image.convert("L")))
                print(f"{key}   {tyre:4.1f}  {spokes:4.1f}   {file}")
