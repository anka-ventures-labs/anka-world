"""sizes.py OUT.json [EARLIER.json]: from the root of the engine. Triangles and bytes of every light copy, and the sums; with an earlier file what changed most."""
import json
import sys
from pathlib import Path

from tools.vehicles import far

out = {}
for p in sorted([*Path("assets/cars").iterdir(), *Path("assets/bikes").iterdir()]):
    if (p / "sheet.json").exists():
        out[p.name] = {k: (sum(len(r[4]) for r in far.rows(p / f"{k}.glb.bin")), (p / f"{k}.glb.bin").stat().st_size) for k in ("mid", "far")}
json.dump(out, open(sys.argv[1], "w"), indent=1)
for name, book in (("now", out), *((("earlier", json.load(open(sys.argv[2]))),) if len(sys.argv) > 2 else ())):
    print(name, len(book), {k: (sum(v[k][0] for v in book.values()), round(sum(v[k][1] for v in book.values()) / 1e6, 2)) for k in ("mid", "far")})
