"""Pin Atum World in a place, and check that nobody edited the copy.

    python3 engine.py                               check the copy, offline
    python3 engine.py update ENGINE SHA             take a commit that is on the engine's main
    python3 engine.py candidate ENGINE SHA BRANCH   try a pushed commit of an open branch
    python3 engine.py landed ENGINE                 the pinned commit has reached main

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
    # Everything that lies where the engine's copy belongs. Godot and Python add files of their own.
    found = {}
    for place in trees.values():
        top = HERE / place
        for path in ([top] if top.is_file() else top.rglob("*") if top.is_dir() else []):
            if path.is_symlink():
                raise Pin(f"{path} is a link. The copy holds plain files only.")
            if path.is_file() and path.suffix not in (".uid", ".pyc") and path.name != ".DS_Store":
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
    git("check-ref-format", "refs/heads/" + branch)
    if subprocess.run(["git", "-C", str(engine), "merge-base", "--is-ancestor", commit,
                       "refs/remotes/origin/" + branch], capture_output=True).returncode:
        raise Pin(f"{commit[:7]} is not on origin/{branch}. Push it, or fetch first.")
    return git


def take(engine, commit, branch):
    old = verify() if LOCK.is_file() else {"trees": TREES, "files": {}, "repository": REPOSITORY}
    git = reader(engine, commit, branch, old["repository"])
    files = {}
    for source, place in old["trees"].items():
        rows = [r for r in git("ls-tree", "-rz", commit, "--", source).decode().split("\0") if r]
        if not rows:
            raise Pin(f"{commit[:7]} has no {source}")
        for row in rows:
            meta, name = row.split("\t")
            if not re.match("100(644|755) blob ", meta) or ".." in name.split("/"):
                raise Pin(f"Refused {name}")
            files[place + name[len(source):]] = git("cat-file", "blob", meta.split()[2])
    # A file of the place's own is never overwritten and never removed.
    for name in files.keys() - old["files"].keys():
        if (HERE / name).exists():
            raise Pin(f"{name} is in the way and is not the engine's")
    for name in old["files"].keys() - files.keys():
        (HERE / name).unlink()
    for name, data in files.items():
        (HERE / name).parent.mkdir(parents=True, exist_ok=True)
        (HERE / name).write_bytes(data)
    LOCK.write_text(json.dumps({
        "version": 2, "repository": old["repository"], "commit": commit, "trees": old["trees"],
        "files": {k: digest(files[k]) for k in sorted(files)}}, indent=1) + "\n")


def main(args):
    if args[:1] == ["update"] and len(args) == 3:
        take(args[1], args[2], "main")
    elif args[:1] == ["candidate"] and len(args) == 4:
        take(args[1], args[2], args[3])
    elif args[:1] == ["landed"] and len(args) == 2:
        pin = verify()
        reader(args[1], pin["commit"], "main", pin["repository"])
    elif args:
        raise Pin(__doc__)
    print("Atum World", verify()["commit"])


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Pin as error:
        sys.exit(str(error))
