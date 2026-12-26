"""Which tools built a town: python3 -m tools.streets.stamp GAME/data/town says whether it is older than the ones that stand here.

Whoever takes a newer engine and keeps the town of the last one tests a town that nobody else gets: a fresh clone builds it with the new tools.
"""
import hashlib
import json
import sys
from pathlib import Path


def tools(folder=Path(__file__).resolve().parent):
    """A short mark of everything that shapes a town: tools/streets, and tools/solids beside it, which writes its files."""
    out = hashlib.sha256()
    for part in (Path(folder), Path(folder).parent / "solids"):
        for path in sorted(p for p in part.glob("*") if p.suffix in (".py", ".mjs", ".json") and p.name != "stamp.py"): out.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return out.hexdigest()[:16]


def older(town, folder=Path(__file__).resolve().parent):
    """Why that town should be built again, or None."""
    try: said = json.loads((Path(town) / "town.json").read_text())
    except (OSError, ValueError): return None
    if not str(said.get("made", "")).startswith("atum-world tools/streets"): return None
    if "tools" not in said: return "does not say which tools built it"
    return None if said["tools"] == tools(folder) else "was built by other tools/streets than those of this engine"


if __name__ == "__main__":
    why = older(sys.argv[1])
    print(f"{sys.argv[1]} {why}: build it again" if why else f"{sys.argv[1]} is as these tools make it")
    raise SystemExit(int(bool(why)))
