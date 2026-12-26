#!/usr/bin/env python3
"""Makes assets/finish again from CC0 scans: python3 recipes/finish/make.py CACHE [common|PACK ...]

Brings each scan from Poly Haven or ambientCG into CACHE, holds it against the SHA-256 in scans.json, and packs it. Then the plants of
each pack grow out of scanned leaves (plants/PACK.json). `--pin` writes the sums of what came instead of checking them.
Needs numpy and opencv. About 250 MB and four minutes.
"""
import hashlib
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent.parent
sys.path.insert(0, str(ENGINE))
from tools import scan_pack  # noqa: E402
from tools.planting import grow  # noqa: E402

OUT = ENGINE / "assets/finish"
LOCK = HERE / "scans.json"
HAVEN = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/{size}/{id}/{id}_{part}_{size}.jpg"
CG = "https://ambientcg.com/get?file={id}_{size}-JPG.zip"


def bring(cache, held, pin, row):
    """The folder with a scan's pictures."""
    folder = cache / row["id"]
    folder.mkdir(parents=True, exist_ok=True)
    files = [(f"{row['id']}_{part}.jpg", HAVEN.format(id=row["id"], size=row["size"], part=part)) for part in row["parts"]] if row["from"] == "polyhaven" else [(row["id"] + ".zip", CG.format(**row))]
    for name, url in files:
        path = folder / name
        if not path.exists():
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Atum World scan tool"}), timeout=120) as answer: path.write_bytes(answer.read())
        found = hashlib.sha256(path.read_bytes()).hexdigest()
        if pin: held.setdefault(row["id"], {})[name] = found
        elif held.get(row["id"], {}).get(name) != found: raise SystemExit(f"{name} is no longer what was pinned")
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as z:
                for one in z.namelist():
                    if one.endswith(".jpg") and "/" not in one and ".." not in one: (folder / one).write_bytes(z.read(one))
    return folder


def picture(folder, *ends):
    return cv2.imread(str(next(p for p in sorted(folder.glob("*.jpg")) if any(p.stem.endswith(e) for e in ends))))


def jpg(path, image, quality):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])[1].tobytes())
    print(path.relative_to(ENGINE), path.stat().st_size // 1024, "KB")


def main(args):
    pin = "--pin" in args
    args = [a for a in args if a != "--pin"]
    if not args: raise SystemExit(__doc__)
    cache, wanted = Path(args[0]), args[1:]
    book = json.loads(LOCK.read_text())
    held = {} if pin else book["sums"]
    if not wanted or "common" in wanted:
        for row in book["ground"]:
            folder = bring(cache, held, pin, row)
            jpg(OUT / "common" / (row["as"] + ".scan.bin"), scan_pack.pack(picture(folder, "_diff", "_Color"), picture(folder, "_nor_gl", "_NormalGL"), row.get("pack", 1024), row.get("calm", 0.5)), row.get("quality", 85))
        for row in book["walls"]:
            folder = bring(cache, held, pin, row)
            colour, relief, arm = (cv2.resize(picture(folder, e), (1024, 1024), interpolation=cv2.INTER_AREA) for e in ("_diff", "_nor_gl", "_arm"))
            for image, part in ((colour, "diff"), (relief, "nor_gl")): jpg(OUT / "common/walls" / row["id"] / f"{row['id']}_{part}.bin", image, 82)
            mean = ((colour[:, :, ::-1].astype(float) / 255) ** 2.2).mean((0, 1))
            row["mean"], row["rough"] = np.round(mean, 3).tolist(), round(float(arm[:, :, 1].mean() / 255), 2)
        # Where rain has run down a wall: how dark, from the edge at the top of the picture.
        row = book["streaks"]
        a = cv2.cvtColor(picture(bring(cache, held, pin, row), "_Opacity"), cv2.COLOR_BGR2GRAY)
        jpg(OUT / "common/streaks.bin", cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA), 85)
        makers = [f"- `{r['as'] if 'as' in r else r['id']}`: [{r['id']}]({r['page']}), {'Poly Haven' if r['from'] == 'polyhaven' else 'ambientCG'}, CC0 1.0, {r['metres']} m across. Scaled and repacked." for r in [*book["ground"], *book["walls"], book["streaks"]]]
        (OUT / "common/CREDITS.md").write_text("# Scans in this folder\n\nAll are in the public domain (CC0 1.0). `recipes/finish/make.py` brings them again and checks their sums.\n\n" + "\n".join(makers) + "\n")
    for sheet in sorted((HERE / "plants").glob("*.json")):
        if wanted and sheet.stem not in wanted: continue
        for name in {p["leaf"]["scan"] for p in json.loads(sheet.read_text())["plants"].values()}: bring(cache, held, pin, {"id": name, "from": "ambientcg", "size": "1K"})
        grow.main(sheet, cache, OUT / sheet.stem / "plants")
        (OUT / sheet.stem / "CREDITS.md").write_text("# Plants in this folder\n\nGrown by `tools/planting` out of leaves scanned by [ambientCG](https://ambientcg.com), CC0 1.0: " + ", ".join(sorted({p["leaf"]["scan"] for p in json.loads(sheet.read_text())["plants"].values()})) + ". Shapes and sizes are stand-ins, as each sheet in `recipes/finish/plants` says.\n")
    for name, what in {"common": "Scans of ground and walls that every finish pack uses, packed by `tools/scan_pack.py`. `streaks.bin` is where rain has run down a wall, photographed.",
                       **{p.stem: f"The plants of the finish pack `{p.stem}`, grown by `tools/planting` from `recipes/finish/plants/{p.name}`. Kinds, heights and crowns are stand-ins: nobody has measured the trees of your street yet." for p in (HERE / "plants").glob("*.json")}}.items():
        (OUT / name / "README.md").write_text(f"# {name}\n\n{what}\n\n`addons/anka_world/finish/finish.gd` reads it. Made by `recipes/finish/make.py`.\n")
    if pin: book["sums"] = {**book.get("sums", {}), **held}
    LOCK.write_text(json.dumps(book, indent=1) + "\n")


if __name__ == "__main__": main(sys.argv[1:])
