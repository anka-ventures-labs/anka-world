"""No module of addons/anka_world needs itself by way of others or one of a later layer, and what lies loose at its root needs none of them.

    python3 tests/circles.py            # fails, and names what is wrong
    python3 tests/circles.py --who      # who needs whom, layer by layer

The layers are the headings of addons/anka_world/README.md, from the bottom up, and each module has a row under one of them. A module is a folder. It needs another if a script or shader of it names a file there, by preload, load, extends or #include. A path that leads nowhere is a
fault of its own. One that is put together while the game runs cannot be followed: those are counted, and whoever writes one keeps to the own folder. Data files, scenes, uid:// and class_name
are not followed, and the addon has no scene, uid:// or class_name."""
import pathlib
import re
import sys
import tempfile

KINDS = (".gd", ".gdshader", ".gdshaderinc")
# A text or a comment, whichever begins first, so that neither is found inside the other.
SCRIPT = re.compile(r'"""(?:.|\n)*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|#[^\n]*')
SHADER = re.compile(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*(?:.|\n)*?\*/')


def named(file):
    """The scripts and shaders that a file names outside its comments, and how many names are only the end of one."""
    texts = (SCRIPT if file.suffix == ".gd" else SHADER).findall(file.read_text())
    paths = [t.strip("\"'") for t in texts if t[0] in "\"'"]
    paths = [p for p in paths if p.endswith(KINDS) and re.fullmatch(r"[\w./:%-]+", p)]
    whole = [p for p in paths if not p.startswith("/") and p not in KINDS and "%" not in p]
    return whole, len(paths) - len(whole)


def needs(game, addon):
    """module -> {module it needs: "the file > the file there"}, with "" for what lies at the root, the names that lead nowhere, and how many are ends."""
    root, found, lost, ends = (game / addon).resolve(), {}, [], 0
    for file in sorted(f for f in root.rglob("*") if f.suffix in KINDS):
        own = file.relative_to(root).parts
        found.setdefault(own[0] if len(own) > 1 else "", {})
        names, more = named(file)
        ends += more
        for name in names:
            there = (game / name[6:] if name.startswith("res://") else file.parent / name).resolve()
            if not there.is_file(): lost.append(f"{'/'.join(own)} names {name}")
            if root not in there.parents: continue
            other = there.relative_to(root).parts
            if len(other) > 1 and other[0] != own[0]:
                found[own[0] if len(own) > 1 else ""].setdefault(other[0], f"{'/'.join(own)} > {'/'.join(other)}")
    return found, lost, ends


def circle(found, start):
    """The shortest way from a module back to itself, or None."""
    before, waiting = {start: None}, [start]
    while waiting:
        at = waiting.pop(0)
        for other in found.get(at, {}):
            if other == start:
                way = [at]
                while before[way[-1]] is not None: way.append(before[way[-1]])
                return way[::-1] + [start]
            if other not in before:
                before[other] = at
                waiting.append(other)
    return None


def layers(page):
    """[(layer, {module: its link or ""})] from the bottom up, one for each table that begins with | Module |, and what cannot be read of it."""
    out, said, heading, reading = [], [], "", False
    for number, line in enumerate(page.splitlines(), 1):
        line = line.strip()
        if line.startswith("#"): heading = line
        if re.match(r"\| *Module *\|", line):
            name = re.fullmatch(r"## (\w.*)", heading)
            if not name: said.append(f"The table in line {number} has no heading of its own like ## Things, but {heading or 'none'}")
            out.append((name[1] if name else "?", {}))
            heading, reading = "", True
        elif not line.startswith("|"): reading = False
        elif reading and not re.fullmatch(r"[|\s:-]+", line):
            row = re.fullmatch(r"\| *(?:\[(\w+)\]\((.+?)\)|(\w+)) *\| *\S.*\|", line)
            if not row: said.append(f"Line {number} should read | [name](name/README.md) | What it is |, and reads {line}")
            elif any((row[1] or row[3]) in rows for _, rows in out): said.append(f"{row[1] or row[3]} has more than one row, the second in line {number}")
            else: out[-1][1][row[1] or row[3]] = row[2] or ""
    return out, said


def misplaced(root, found):
    """What the page of the layers and the folders do not agree about, and who needs a later layer."""
    if not (root / "README.md").is_file(): return ["README.md is gone, which says what layer each module is of"]
    page = (root / "README.md").read_text()
    table, said = layers(page)
    at = {module: (high, name) for high, (name, rows) in enumerate(table) for module in rows}
    links = {module: link for _, rows in table for module, link in rows.items()}
    # What Git leaves behind of a module of another branch is none.
    folders = {f.name for f in root.iterdir() if f.is_dir() and not f.name.startswith((".", "__")) and any(g.is_file() and g.suffix not in (".uid", ".import", ".pyc") and not g.name.startswith(".") for g in f.rglob("*"))}
    said += [f"{m} has no row. The first lines of the page say what layer is whose" for m in sorted(folders - set(at))]
    said += [f"{m} has a row and is no folder" for m in sorted(set(at) - folders)]
    said += [f"The row of {m} should lead to {m}/README.md" for m in sorted(folders & set(at)) if links[m] != (f"{m}/README.md" if (root / m / "README.md").is_file() else "")]
    said += [f"{f.name} lies loose, and the page does not say what it is" for f in sorted(root.iterdir()) if f.suffix in KINDS and f"`{f.name}`" not in page]
    said = ["addons/anka_world/README.md: " + one for one in said]
    for module, others in found.items():
        for other, how in others.items():
            if module in at and other in at and at[other][0] > at[module][0]: said.append(f"{module}, one of the {at[module][1]}, needs {other}, one of the {at[other][1]}: {how}")
    return said


def faults(game, addon="addons/anka_world"):
    found, lost, _ = needs(game, addon)
    said = [f"{name}, and there is no such file" for name in lost]
    said += [f"The root needs a module: {how}" for how in found.get("", {}).values()]
    told = set()
    for way in filter(None, (circle(found, module) for module in found)):
        if frozenset(way) in told: continue
        told.add(frozenset(way))
        said.append(" > ".join(way) + "   by " + ", ".join(found[a][b] for a, b in zip(way, way[1:])))
    return said + misplaced(game / addon, found)


def on_invented():
    """Each fault is seen, and what only looks like one is not."""
    clean = {"loose.gd": "extends RefCounted", "stone/a.gd": 'const B := preload("b.gd")\nconst L := preload("../loose.gd")', "stone/b.gd": 'extends "a.gd"',
        "wall/w.gd": '# preload("../roof/r.gd")\nvar why := "See ../roof/r.gd"\nvar end := "../roof" + "/r.gd"\nconst A := preload("res://addons/anka_world/stone/a.gd") # and "../roof/r.gd"\nvar said := "# not a comment"',
        "wall/w.gdshader": '// #include "../roof/r.gdshaderinc"\n/* "../roof/r.gd"\n*/ shader_type spatial;', "roof/r.gd": 'const W := preload("../wall/w.gd")', "roof/r.gdshaderinc": "", "town/t.gd": 'const R := preload("../roof/r.gd")', "sky/s.gd": "", "stone/README.md": "", "roof/README.md": "", "sky/README.md": "", "left/behind.gd.uid": "", "left/.DS_Store": "", "left/deep/a.pyc": "",
        "README.md": "# Of all\n`loose.gd` is shared.\n## Low\n| Module | Is |\n| --- | --- |\n| [stone](stone/README.md) | wall |\n| wall | x |\n| [roof](roof/README.md) | x |\n## High\n| Module | Is |\n| --- | --- |\n| town | x |\n| [sky](sky/README.md) | x |\n## None\nNo table."}
    page, PAGE = clean["README.md"], "addons/anka_world/README.md: "
    wrong = {
        "a script in a circle": ({"stone/b.gd": 'const R := preload("../roof/r.gd")'}, "roof > wall > stone > roof"),
        "a shader in a circle": ({"stone/s.gdshader": '#include "../roof/r.gdshaderinc"'}, "roof > wall > stone > roof"),
        "a full path, loaded late": ({"stone/b.gd": 'func f(): load("res://addons/anka_world/wall/w.gd").new()'}, "stone > wall > stone"),
        "a script that extends one": ({"stone/b.gd": "extends '../wall/w.gd'"}, "stone > wall > stone"),
        "behind a # in a text": ({"stone/b.gd": 'var a := "#"; const W := preload("../wall/w.gd")'}, "stone > wall > stone"),
        "the root on a module": ({"loose.gd": 'const A := preload("stone/a.gd")'}, "The root needs a module: loose.gd > stone/a.gd"),
        "a file that is not there": ({"wall/w.gd": 'const A := preload("../stone/gone.gd")'}, "wall/w.gd names ../stone/gone.gd"),
        "one of a later layer": ({"stone/b.gd": 'const S := preload("../sky/s.gd")'}, "stone, one of the Low, needs sky, one of the High: stone/b.gd > sky/s.gd"),
        "a module that nobody wrote down": ({"tower/t.gd": ""}, PAGE + "tower has no row"),
        "one that is gone": ({"README.md": page.replace("| wall | x |", "| wall | x |\n| tower | x |")}, PAGE + "tower has a row"),
        "one that is written down twice": ({"README.md": page.replace("| wall | x |", "| wall | x |\n| wall | y |")}, PAGE + "wall has more than one row"),
        "a loose file that nobody explains": ({"more.gd": ""}, PAGE + "more.gd lies loose"),
        "a heading of the wrong kind": ({"README.md": page.replace("## High", "### High")}, PAGE + "The table in line 10 has no heading"),
        "a heading that is gone": ({"README.md": page.replace("## High\n", "")}, PAGE + "The table in line 9 has no heading"),
        "a row that cannot be read": ({"README.md": page.replace("| wall | x |", "| wall | x |\n| **tower** | x |")}, PAGE + "Line 8 should read"),
        "a row that says nothing": ({"README.md": page.replace("| wall | x |", "| wall | x |\n| tower | |")}, PAGE + "Line 8 should read"),
        "a row that leads elsewhere": ({"README.md": page.replace("sky/README", "stone/README")}, PAGE + "The row of sky should lead to sky/README.md")}
    for what, (more, expected) in {"nothing wrong": ({}, None), **wrong}.items():
        with tempfile.TemporaryDirectory() as folder:
            for name, text in {**clean, **more}.items():
                file = pathlib.Path(folder, "addons/anka_world", name)
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(text)
            said = faults(pathlib.Path(folder))
            assert (not said) if expected is None else (len(said) == 1 and said[0].startswith(expected)), (what, said)
    return len(wrong)


if __name__ == "__main__":
    here = pathlib.Path(__file__).resolve().parent.parent
    found, _, ends = needs(here, "addons/anka_world")
    if "--who" in sys.argv:
        for layer, modules in layers((here / "addons/anka_world/README.md").read_text())[0]:
            print(layer)
            for module in modules: print("  " + module, "needs", ", ".join(found.get(module, {})) or "nobody")
        sys.exit()
    tried, said = on_invented(), faults(here)
    if said: sys.exit("FAIL how the modules of addons/anka_world need each other\n  " + "\n  ".join(said))
    print(f"PASS {len(found) - ('' in found)} modules in {len(layers((here / 'addons/anka_world/README.md').read_text())[0])} layers, no circle and nobody needs a later one, {ends} names put together while running not followed, and {tried} invented faults seen")
