"""A car that differs from another one in a few parts, as a folder that builds on it: a taxi with its sign, the same car with other wheels.

    python3 -m tools.vehicles.variant WHOLE BASE OUT NODE [NODE ...] [--without NODE,NODE]

WHOLE is a finished folder of the variant with a body of its own, BASE the folder of the car that it is built on, OUT the new folder, which must lie beside BASE.
NODE names what the variant brings, such as body_sign or wheel-*_cover, taken from WHOLE's body.glb.bin and far.glb.bin with their traced shade. `--without`
names nodes of BASE to leave out. Nodes that only one of the two has and that nobody named are an error, and so is a name that fits nothing: say what they are.
Nodes of one name that differ in size are told, since two builds of one body are never the same to the triangle, but a painted edge that moved is worth knowing.
The sheet keeps the keys that are not BASE's. addons/anka_world/vehicles/folder.gd puts the two together again.
"""
import argparse
import json
from fnmatch import fnmatchcase
from pathlib import Path

from .far import rows
from .pack import glb

BY_ENTRY = ("finishes", "parts", "lights")
FILES = {"body.glb.bin": "extra.glb.bin", "far.glb.bin": "far_extra.glb.bin"}


def fits(name, wanted): return any(fnmatchcase(name, w) for w in wanted)


def differs(own, base):
    """What the variant's sheet has to say itself."""
    out = {}
    for key, value in own.items():
        if key in ("units", "version") or base.get(key) == value: continue
        out[key] = {k: v for k, v in value.items() if base[key].get(k) != v} if key in BY_ENTRY and key in base else value
    return {k: v for k, v in out.items() if v != {}}


def main(whole, base, out, nodes, without=()):
    whole, base, out = Path(whole), Path(base), Path(out)
    if out.resolve().parent != base.resolve().parent: raise SystemExit(f"{out} must lie beside {base}")
    a, b = ({r[0] + "_" + r[1]: r for r in rows(p / "body.glb.bin")} for p in (whole, base))
    for name in nodes:
        if not any(fnmatchcase(n, name) for n in a): raise SystemExit(f"{whole} has no {name}")
    for name in without:
        if not any(fnmatchcase(n, name) for n in b): raise SystemExit(f"{base} has no {name} to leave out")
    odd = [n for n in a if n not in b and not fits(n, nodes)] + [n for n in b if n not in a and not fits(n, without)]
    if odd: raise SystemExit("Name what the variant brings or leaves out: " + ", ".join(odd))
    for n in a:
        if n in b and not fits(n, nodes) and len(a[n][4]) != len(b[n][4]): print(f"{n}: {len(a[n][4])} triangles in {whole.name}, {len(b[n][4])} in {base.name}, whose own is taken")
    out.mkdir(exist_ok=True)
    # What the variant brings stands in for the base's of that name. Where one of its files has none, as when a small part is gone from the far copy, the base's must not show through.
    without = list(without)
    for file in FILES:
        there, under = ({r[0] + "_" + r[1] for r in rows(p / file)} for p in (whole, base))
        for n in sorted(under - there):
            if fits(n, nodes) and not fits(n, without): without.append(n); print(f"{n}: not in {whole.name}'s {file}, so {base.name}'s is left out")
    for file, extra in FILES.items():
        # part, finish, places, directions, triangles, no pattern, shade, no daylight
        picked = [(p, f, v, n, t, None, seen, None) for p, f, v, n, t, seen in rows(whole / file) if fits(p + "_" + f, nodes)]
        if picked: print(out / extra, glb(picked, str(out / extra)) // 1024, "KB")
    own, under = (json.loads((p / "sheet.json").read_text()) for p in (whole, base))
    worn = {r[1] for n, r in b.items() if not fits(n, without)} | {r[1] for n, r in a.items() if fits(n, nodes)}
    sheet = dict(version=own.get("version", 1), id=out.name, base=base.name)
    if without: sheet["without"] = without
    sheet.update({k: v for k, v in differs(own, under).items() if k != "id"})
    lacks = worn - {*under["finishes"], *sheet.get("finishes", {})}
    if lacks: raise SystemExit(f"No finish called {sorted(lacks)}")
    (out / "sheet.json").write_text(json.dumps(sheet, indent=1) + "\n")
    print(out, "says itself:", ", ".join(sheet))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    for name in ("whole", "base", "out"): a.add_argument(name)
    a.add_argument("nodes", nargs="+")
    a.add_argument("--without", type=lambda q: q.split(","), default=[])
    a = a.parse_args()
    main(a.whole, a.base, a.out, a.nodes, a.without)
