"""The scans of walls and roofs in assets/walls/coast: python3 recipes/walls/coast/make.py SCANS

SCANS is a folder that `tools/polyhaven.py` filled with what polyhaven.json beside this file names. Each picture is stored again at 1024 pixels, and the
mean linear colour of each is written down: that is `mean` of a skin (fronts/README.md), without which paint does not keep the colour it was given.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "assets/walls/coast"


def main(scans):
    book, sheet = json.loads((HERE / "polyhaven.json").read_text()), {}
    for name, row in book.items():
        (OUT / name).mkdir(parents=True, exist_ok=True)
        for part in ("diff", "nor_gl"):
            file = f"{name}_{part}.jpg"
            raw = (scans / name / file).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == row["files"][file]["sha256"], file + " is not the scan that was looked at"
            picture = Image.open(scans / name / file).convert("RGB")
            if picture.size != (1024, 1024): picture = picture.resize((1024, 1024), Image.LANCZOS)
            picture.save(OUT / name / f"{name}_{part}.bin", "JPEG", quality=82, subsampling=0, optimize=True)
            if part == "diff":
                v = np.asarray(picture, "f8") / 255
                mean = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).mean((0, 1))
                sheet[name] = {"title": row["title"], "metres": row["metres"][0], "mean": [round(float(m), 3) for m in mean]}
    (OUT / "sheet.json").write_text(json.dumps(sheet, indent=1) + "\n")
    lines = "\n".join(f"| {r['title']} | {', '.join(r['by'])} | {r['page']} | `{n}` |" for n, r in book.items())
    (OUT / "CREDITS.md").write_text("# Credits\n\nPublic domain (CC0 1.0). No credit has to be shown, and the makers deserve one.\n\n| Scan | Made by | Address | Folder |\n| --- | --- | --- | --- |\n" + lines + "\n\nStored again at 1024 pixels for Atum World. Addresses and hashes of the originals: `recipes/walls/coast/polyhaven.json`.\n")


if __name__ == "__main__": main(Path(sys.argv[1]))
