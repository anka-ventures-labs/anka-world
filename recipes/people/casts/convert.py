#!/usr/bin/env python3
"""Bodies, heads and pictures of Microsoft Rocketbox (MIT) for the casts beside this: python3 recipes/people/casts/convert.py CHECKOUT FBX2GLTF CLIPS OUT

    GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --filter=blob:none https://github.com/microsoft/Microsoft-Rocketbox CHECKOUT     commit 0943055db6ec570bcef9f2c8b41c9e5467c808f9
    FBX2GLTF  the program in the npm package fbx2gltf 0.9.7
    CLIPS     a folder with clip_f_walk.bin and the other three, as the head of tools/people/crowd.py describes them

OUT/rocketbox is what summer.json and west.json ask for. Copy one into OUT and run: python3 -m tools.people.crowd OUT/summer.json assets/people/walkers_summer. Needs Pillow.
"""
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

PEOPLE = {"f03": "Adults/Female_Adult_03", "f05": "Adults/Female_Adult_05", "f08": "Adults/Female_Adult_08", "f17": "Adults/Female_Adult_17", "fs2": "Professions/Sports_Female_02", "m01": "Adults/Male_Adult_01",
          "m09": "Adults/Male_Adult_09", "m10": "Adults/Male_Adult_10", "m11": "Adults/Male_Adult_11", "m16": "Adults/Male_Adult_16", "ms4": "Professions/Sports_Male_04",
          "f01": "Adults/Female_Adult_01", "f13": "Adults/Female_Adult_13", "f14": "Adults/Female_Adult_14", "m06": "Adults/Male_Adult_06", "m12": "Adults/Male_Adult_12", "m14": "Adults/Male_Adult_14"}


def main(checkout, tool, clips, out):
    out = Path(out) / "rocketbox"
    out.mkdir(parents=True, exist_ok=True)
    for key, name in PEOPLE.items():
        at = Path(checkout) / "Assets/Avatars" / name
        subprocess.run([tool, "--binary", "-i", at / "Export" / (at.name + ".fbx"), "-o", out / key], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for part in ("body", "head", "opacity"):
            for file in (at / "Textures").glob(f"*_{part}_color.tga"):
                Image.open(file).convert("RGBA" if part == "opacity" else "RGB").resize((1024, 1024), Image.LANCZOS).save(out / f"{key}_{part}_color.webp", quality=92)
    for clip in ("f_walk", "f_idle", "m_walk", "m_idle"): shutil.copy(Path(clips) / f"clip_{clip}.bin", out)


if __name__ == "__main__":
    if len(sys.argv) != 5: raise SystemExit(__doc__)
    main(*sys.argv[1:])
