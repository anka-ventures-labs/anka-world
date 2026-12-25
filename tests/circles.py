"""No module of addons/anka_world needs itself by way of others, and what lies loose at its root needs none of them.

    python3 tests/circles.py            # fails, and names a circle for every module that is in one
    python3 tests/circles.py --who      # who needs whom

A module is a folder. It needs another if a script or shader of it names a file there, by preload, load, extends or #include. A path that leads nowhere is a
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


def faults(game, addon="addons/anka_world"):
    found, lost, _ = needs(game, addon)
    said = [f"{name}, and there is no such file" for name in lost]
    said += [f"The root needs a module: {how}" for how in found.get("", {}).values()]
    told = set()
    for way in filter(None, (circle(found, module) for module in found)):
        if frozenset(way) in told: continue
        told.add(frozenset(way))
        said.append(" > ".join(way) + "   by " + ", ".join(found[a][b] for a, b in zip(way, way[1:])))
    return said


def on_invented():
    """Each fault is seen, and what only looks like one is not."""
    clean = {"loose.gd": "extends RefCounted", "stone/a.gd": 'const B := preload("b.gd")\nconst L := preload("../loose.gd")', "stone/b.gd": 'extends "a.gd"',
        "wall/w.gd": '# preload("../roof/r.gd")\nvar why := "See ../roof/r.gd"\nvar end := "../roof" + "/r.gd"\nconst A := preload("res://addons/anka_world/stone/a.gd") # and "../roof/r.gd"\nvar said := "# not a comment"',
        "wall/w.gdshader": '// #include "../roof/r.gdshaderinc"\n/* "../roof/r.gd"\n*/ shader_type spatial;', "roof/r.gd": 'const W := preload("../wall/w.gd")', "roof/r.gdshaderinc": ""}
    wrong = {
        "a script in a circle": ({"stone/b.gd": 'const R := preload("../roof/r.gd")'}, "roof > wall > stone > roof"),
        "a shader in a circle": ({"stone/s.gdshader": '#include "../roof/r.gdshaderinc"'}, "roof > wall > stone > roof"),
        "a full path, loaded late": ({"stone/b.gd": 'func f(): load("res://addons/anka_world/wall/w.gd").new()'}, "stone > wall > stone"),
        "a script that extends one": ({"stone/b.gd": "extends '../wall/w.gd'"}, "stone > wall > stone"),
        "behind a # in a text": ({"stone/b.gd": 'var a := "#"; const W := preload("../wall/w.gd")'}, "stone > wall > stone"),
        "the root on a module": ({"loose.gd": 'const A := preload("stone/a.gd")'}, "The root needs a module: loose.gd > stone/a.gd"),
        "a file that is not there": ({"wall/w.gd": 'const A := preload("../stone/gone.gd")'}, "wall/w.gd names ../stone/gone.gd")}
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
        for module, others in found.items(): print(module or "(root)", "needs", ", ".join(others) or "nobody")
        sys.exit()
    tried, said = on_invented(), faults(here)
    if said: sys.exit("FAIL how the modules of addons/anka_world need each other\n  " + "\n  ".join(said))
    print(f"PASS {len(found) - ('' in found)} modules, none in a circle, {ends} names put together while running not followed, and {tried} invented faults seen")
