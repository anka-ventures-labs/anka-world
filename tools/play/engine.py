"""Pin Atum World in a place, and check that nobody edited the copy.

    python3 engine.py                               check the copy, offline
    python3 engine.py update ENGINE SHA             take a commit that is on the engine's main
    python3 engine.py candidate ENGINE SHA BRANCH   try a pushed commit of an open branch
    python3 engine.py landed ENGINE                 the pinned commit has reached main
    python3 engine.py add ENGINE assets/cars/model_y [PLACE]   also carry this folder of the engine
    python3 engine.py add ENGINE assets/cars/model_y assets/sounds/everyday ...   several at once
    python3 engine.py drop assets/cars/model_y      no longer carry it
    python3 engine.py fill ENGINE                   bring what the pin names and this copy lacks, as after a clone of a place that keeps its cars out of git

A folder whose sheet.json says that it builds on another one, such as a taxi on the plain car, brings that one along.

ENGINE is a clone of the engine. Files come from the commit, never from its working
tree. atum.lock.json names the commit and the hash of every file. `trees` in it says
which folder of the engine goes where. To change the engine, change the engine.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = HERE / "atum.lock.json"
REPOSITORY = "https://github.com/anka-ventures-labs/atum-world"
TREES = {
    "addons/anka_world": "game/addons/anka_world",
    "tools": "atum/tools",
    "AGENTS.md": "atum/AGENTS.md",
    "PLAYBOOK.md": "atum/PLAYBOOK.md",
    "LESSONS.md": "atum/LESSONS.md",
    "SOURCES.md": "atum/SOURCES.md",
    "LICENSE": "atum/LICENSE",
}


class Pin(Exception):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def held(trees):
    # Everything that lies where the engine's copy belongs. Godot, Python and npm add files of their own.
    found = {}
    for place in trees.values():
        top = HERE / place
        for path in ([top] if top.is_file() else top.rglob("*") if top.is_dir() else []):
            if path.is_symlink():
                raise Pin(f"{path} is a link. The copy holds plain files only.")
            if path.is_file() and path.suffix not in (".uid", ".pyc", ".import") and path.name != ".DS_Store" and "node_modules" not in path.parts:
                found[path.relative_to(HERE).as_posix()] = digest(path.read_bytes())
    return found


def verify():
    if not LOCK.is_file():
        raise Pin("No pin yet. Use update or candidate.")
    pin = json.loads(LOCK.read_text())
    if pin.get("version") != 2 or not re.fullmatch("[0-9a-f]{40}", pin["commit"]):
        raise Pin("atum.lock.json is not a pin this tool can read.")
    now = held(pin["trees"])
    odd = sorted(k for k in now.keys() | pin["files"].keys() if now.get(k) != pin["files"].get(k))
    if odd:
        raise Pin("The engine's copy was changed: " + ", ".join(odd[:8]) + (" …" if len(odd) > 8 else "")
                  + "\nMake the change in Atum World and take a new pin.")
    return pin


def reader(engine, commit, branch, repository):
    def git(*args):
        return subprocess.run(["git", "-C", str(engine), *args], check=True, capture_output=True).stdout
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise Pin("Give the full commit.")
    url = git("remote", "get-url", "origin").decode().strip().removesuffix(".git")
    if url.replace("git@github.com:", "https://github.com/") != repository:
        raise Pin(f"{engine} is a clone of {url}, not of {repository}")
    if branch:
        git("check-ref-format", "refs/heads/" + branch)
    if branch and subprocess.run(["git", "-C", str(engine), "merge-base", "--is-ancestor", commit,
                       "refs/remotes/origin/" + branch], capture_output=True).returncode:
        raise Pin(f"{commit[:7]} is not on origin/{branch}. Push it, or fetch first.")
    return git


def beneath(source, sheet):
    # The folder beside it that a folder builds on, or None: addons/anka_world/vehicles/folder.gd.
    name = json.loads(sheet).get("base") if sheet else None
    if name is not None and not re.fullmatch(r"[\w-]+", str(name)):
        raise Pin(f"{source} builds on {name!r}, which is no folder beside it")
    return name and source.rpartition("/")[0] + "/" + name


def apart(place, trees):
    for held_place in trees.values():
        if (place + "/").startswith(held_place + "/") or (held_place + "/").startswith(place + "/"):
            raise Pin(f"{place} overlaps {held_place}")


def write(old, commit, trees, files):
    LOCK.write_text(json.dumps({"version": 2, "repository": old["repository"], "commit": commit, "trees": trees,
                                "files": {k: files[k] for k in sorted(files)}}, indent=1) + "\n")


def take(engine, commit, branch, trees=None):
    old = verify() if LOCK.is_file() else {"trees": TREES, "files": {}, "repository": REPOSITORY}
    trees = dict(trees or old["trees"])
    git = reader(engine, commit, branch, old["repository"])
    files = {}
    todo = list(trees)
    while todo:
        source = todo.pop(0)
        place = trees[source]
        rows = [r for r in git("ls-tree", "-rz", commit, "--", source).decode().split("\0") if r]
        if not rows:
            raise Pin(f"{commit[:7]} has no {source}")
        for row in rows:
            meta, name = row.split("\t")
            if not re.match("100(644|755) blob ", meta) or ".." in name.split("/"):
                raise Pin(f"Refused {name}")
            files[place + name[len(source):]] = git("cat-file", "blob", meta.split()[2])
        under = beneath(source, files.get(place + "/sheet.json"))
        if under:
            beside = beneath(place, files[place + "/sheet.json"])
            if under not in trees:
                if not git("ls-tree", commit, "--", under):
                    raise Pin(f"{source} builds on {under}, which {commit[:7]} has not got")
                apart(beside, trees)
                trees[under] = beside
                todo.append(under)
                print(f"{source} builds on {under}, which comes along")
            elif trees[under] != beside:
                raise Pin(f"{source} builds on {under}, which must lie beside it at {beside}, not at {trees[under]}")
    # A file of the place's own is never overwritten and never removed.
    for name in files.keys() - old["files"].keys():
        if (HERE / name).exists():
            raise Pin(f"{name} is in the way and is not the engine's")
    for name in old["files"].keys() - files.keys():
        (HERE / name).unlink()
    for name, data in files.items():
        (HERE / name).parent.mkdir(parents=True, exist_ok=True)
        (HERE / name).write_bytes(data)
    write(old, commit, trees, {k: digest(v) for k, v in files.items()})
    # This file is the only one outside the pin. It goes along with the engine that it checks.
    newer = files.get("atum/tools/play/engine.py")
    if newer: Path(__file__).write_bytes(newer)


def add(engine, wanted):
    pin = verify()
    trees = dict(pin["trees"])
    for source, place in wanted:
        source = source.strip("/")
        for path in (source, place):
            if not path or path.startswith("/") or ".." in path.split("/"):
                raise Pin(f"Refused {path}")
        apart(place, trees)
        trees[source] = place
    take(engine, pin["commit"], None, trees)


def fill(engine):
    # Only what is missing. A file that differs, or one that is not the engine's, is refused as ever.
    pin = json.loads(LOCK.read_text()) if LOCK.is_file() else {}
    if pin.get("version") != 2: raise Pin("No pin that this tool can read.")
    now = held(pin["trees"])
    odd = sorted(k for k in now if now[k] != pin["files"].get(k))
    if odd: raise Pin("The engine's copy was changed: " + ", ".join(odd[:8]) + (" …" if len(odd) > 8 else ""))
    lacks = [k for k in pin["files"] if k not in now]
    git = reader(engine, pin["commit"], None, pin["repository"])
    if lacks and subprocess.run(["git", "-C", str(engine), "cat-file", "-e", pin["commit"] + "^{commit}"], capture_output=True).returncode:
        raise Pin(f"{engine} has not got {pin['commit'][:7]} yet: git -C {engine} fetch origin")
    for name in lacks:
        source, place = max(((s, p) for s, p in pin["trees"].items() if (name + "/").startswith(p + "/")), key=lambda one: len(one[1]))
        data = git("show", f"{pin['commit']}:{source}{name[len(place):]}")
        if digest(data) != pin["files"][name]: raise Pin(f"{name} is not what the pin says")
        (HERE / name).parent.mkdir(parents=True, exist_ok=True)
        (HERE / name).write_bytes(data)
    print(f"{len(lacks)} files brought")


def drop(source):
    pin = verify()
    source = source.strip("/")
    if source in TREES or source not in pin["trees"]:
        raise Pin(f"{source} is not something that was added")
    for other in pin["trees"]:
        sheet = HERE / pin["trees"][other] / "sheet.json"
        if other != source and sheet.is_file() and beneath(other, sheet.read_bytes()) == source:
            raise Pin(f"{other} builds on {source}. Drop that one first")
    place = pin["trees"].pop(source) + "/"
    for name in [n for n in pin["files"] if n.startswith(place)]:
        (HERE / name).unlink()
        del pin["files"][name]
    write(pin, pin["commit"], pin["trees"], pin["files"])


def main(args):
    if args[:1] == ["update"] and len(args) == 3:
        take(args[1], args[2], "main")
    elif args[:1] == ["candidate"] and len(args) == 4:
        take(args[1], args[2], args[3])
    elif args[:1] == ["landed"] and len(args) == 2:
        pin = verify()
        reader(args[1], pin["commit"], "main", pin["repository"])
    elif args[:1] == ["add"] and len(args) == 4 and not args[3].startswith("assets/"):
        add(args[1], [(args[2], args[3].strip("/"))])
    elif args[:1] == ["add"] and len(args) > 2:
        add(args[1], [(a, "game/" + a.strip("/")) for a in args[2:]])
    elif args[:1] == ["fill"] and len(args) == 2:
        fill(args[1])
    elif args[:1] == ["drop"] and len(args) == 2:
        drop(args[1])
    elif args:
        raise Pin(__doc__)
    print("Atum World", verify()["commit"])


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Pin as error:
        sys.exit(str(error))
