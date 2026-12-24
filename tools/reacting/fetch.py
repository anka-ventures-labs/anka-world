"""Brings what make.gd needs: python3 tools/reacting/fetch.py WORK

People and their walk from Microsoft Rocketbox (MIT), hurt walks and get-ups from the CMU motion capture database (free to use and change) as
BVH by Bruce Hahne. Pictures are made smaller. Checked against fetched.tsv, which `--write` makes anew. Needs Pillow."""
import hashlib
import io
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
RECIPE = json.loads((HERE / "people.json").read_text())
BOX = f"https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/{RECIPE['rocketbox']}/"
CMU = f"https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/{RECIPE['cmu']}/data/"


def wanted():
    for who in RECIPE["people"].values():
        yield who["avatar"], BOX + who["avatar"]
        folder = who["avatar"].split("/Export/")[0] + "/Textures/"
        for part in ("body", "head", "opacity"):
            yield f"{who['pictures']}_{part}.png", BOX + folder + f"{who['pictures']}_{part}_color.tga"
    for clip in RECIPE["clips"].values():
        name = clip["from"].removeprefix("cmu ")
        yield name, (CMU + f"{int(name.split('_')[0]):03d}/{name}" if name.endswith(".bvh") else BOX + name)


def get(work, name, url):
    to = work / Path(name).name
    if not to.exists():
        data = urllib.request.urlopen(urllib.parse.quote(url, safe=":/"), timeout=120).read()
        if to.suffix == ".png":
            picture = Image.open(io.BytesIO(data)).convert("RGBA" if "opacity" in name else "RGB").resize((1024, 1024), Image.LANCZOS)
            raw = hashlib.sha256(data).hexdigest()
            picture.save(to)
            to.with_suffix(".sum").write_text(raw)
        else:
            to.write_bytes(data)
    mark = to.with_suffix(".sum")
    return Path(name).name, mark.read_text() if mark.exists() else hashlib.sha256(to.read_bytes()).hexdigest(), url


def main():
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        got = sorted(pool.map(lambda w: get(work, *w), dict(wanted()).items()))
    sums = "".join("\t".join(row) + "\n" for row in got)
    if "--write" in sys.argv:
        (HERE / "fetched.tsv").write_text(sums)
    elif sums != (HERE / "fetched.tsv").read_text():
        raise SystemExit("Not what it was: compare with fetched.tsv")
    print(f"{len(got)} files")


main()
