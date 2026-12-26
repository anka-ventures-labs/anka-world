#!/usr/bin/env python3
"""Brings the fonts for signs from Fontsource (npm), all under the SIL Open Font License: python3 recipes/finish/fonts.py CACHE"""
import hashlib
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "assets/finish/common/fonts"
BOOK = json.loads((HERE / "fonts.json").read_text())


def main(cache):
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rights, terms = [], ""
    for name, row in BOOK["fonts"].items():
        path = cache / f"{name}-{row['version']}.tgz"
        if not path.exists():
            url = f"https://registry.npmjs.org/@fontsource/{name}/-/{name}-{row['version']}.tgz"
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Atum World font tool"}), timeout=60) as answer: path.write_bytes(answer.read())
        found = hashlib.sha256(path.read_bytes()).hexdigest()
        if row.setdefault("sha256", found) != found: raise SystemExit(f"{path.name} is no longer what was pinned")
        with tarfile.open(path) as tar:
            read = lambda n: tar.extractfile("package/" + n).read()
            for part in ("latin", "latin-ext", "vietnamese"):
                try: data = read(f"files/{name}-{part}-{row['weight']}-normal.woff2")
                except KeyError: continue
                (OUT / f"{name}.{part}.bin").write_bytes(data)
            first, _, rest = read("LICENSE").decode().partition("\n")
            if "SIL Open Font License" not in rest: raise SystemExit(f"{name} is under other terms")
            first = "Copyright" + first.split("Copyright")[1]
            rights.append(f"- {name}: {first.strip()}")
            terms = rest
    (OUT / "CREDITS.md").write_text("# Fonts for signs\n\nWOFF2 files of [Fontsource](https://fontsource.org), unchanged, under a name that no importer touches.\n\n" + "\n".join(rights) + "\n\n" + terms.strip() + "\n")
    (HERE / "fonts.json").write_text(json.dumps(BOOK, indent=1) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    main(sys.argv[1])
