"""Whether the pictures of a place are packed for graphics cards, and still made from what lies in its folders: python3 packed.py game

Prints one line. Leaves with 1 if tools/play/pack.gd should run, so that a script can say: packed.py game || godot ... pack.gd
"""
import hashlib
import json
import sys
from pathlib import Path


def told(game):
    """What is wrong, or nothing."""
    game = Path(game)
    book = game / "data/pictures/packed.json"
    if not book.exists(): return "The pictures are not packed: the graphics card holds four times as much of them."
    made = json.loads(book.read_text())["from"]
    here = lambda path: game / path[6:] if path.startswith("res://") else Path(path)
    for path, md5 in made.items():
        file = here(path)
        if not file.exists(): return f"{path} is gone since the pictures were packed."
        if hashlib.md5(file.read_bytes()).hexdigest() != md5: return f"{path} has changed since the pictures were packed."
    # Something new beside them, such as another person or another shelf of goods.
    known, kinds = {here(p) for p in made}, (".page.bin", ".shelves.bin", ".leaf.bin")
    for folder in {p.parent for p in known if p.name.endswith(kinds)}:
        for file in sorted(folder.iterdir()):
            # The same picture under two names is packed once and noted under one of them.
            if file.name.endswith(kinds) and file not in known and hashlib.md5(file.read_bytes()).hexdigest() not in made.values(): return f"{file.relative_to(game)} is new since the pictures were packed."
    return None


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    wrong = told(sys.argv[1])
    print(wrong or "The pictures are packed.")
    raise SystemExit(bool(wrong))
