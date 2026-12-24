"""Large data of a place outside Git: packed, listed with its hash, and brought back the same.

    python3 store.py put LIST NAME PATH... [--leave GLOB]   pack files and folders of the place under a name, and lay the pack into the store
    python3 store.py get LIST [NAME...] [--over]            bring back what is not there, of all names or of these
    python3 store.py check LIST [NAME...]                   does what is there match the list? Asks no store

LIST is a file such as store.json in the place's folder and belongs in Git: for each name the file, its size and SHA-256, and what it holds. Paths count from the folder that LIST
lies in. The store is a folder, such as one that Google Drive or a disk shows, or for `get` an https address. It is named by --store, or else by ATUM_STORE, or else by "store" in LIST.
A folder of your own stays out of LIST: its path may hold your name.

A pack is never changed in the store: new contents get a new file, so an older state of the place still finds its own. `put` reads the pack back before it goes into the list. `get` looks
at the hash before it opens anything, takes plain files only and only below what the list says, and writes nothing if a file here is another one, unless you say --over. Files that are
there and in no pack are left alone. The game reads the files that `get` wrote and never the store.
"""
import argparse
import fnmatch
import hashlib
import io
import json
import lzma
import os
import re
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath

NEVER = [".DS_Store", "__pycache__", "*.pyc", "Icon\r"]
AGENT = "Atum World store tool"


class Trouble(Exception):
    pass


def digest(path):
    sum_ = hashlib.sha256()
    with open(path, "rb") as f:
        while data := f.read(1 << 20): sum_.update(data)
    return sum_.hexdigest()


def plain(path):
    """A path below the place, written one way only."""
    p = PurePosixPath(path)
    if not path or "\\" in path or p.is_absolute() or ".." in p.parts or str(p) != path or path == ".": raise Trouble(f"{path!r} is no path below the place")
    return path


def left(path, leave): return any(fnmatch.fnmatch(part, g) for g in NEVER for part in PurePosixPath(path).parts) or any(fnmatch.fnmatch(path, g) for g in leave)


def files(home, holds, leave):
    """All files that belong to a pack, as they are here."""
    found = set()
    for top in holds:
        at = home / plain(top)
        for p in [at] if at.is_file() or at.is_symlink() else sorted(at.rglob("*")):
            name = p.relative_to(home).as_posix()
            if left(name, leave): continue
            if p.is_symlink(): raise Trouble(f"{name} is a link. A pack holds files")
            if p.is_file(): found.add(name)
    return sorted(found)


def contents(home, names):
    """One hash for all of them, names and bytes."""
    sum_ = hashlib.sha256()
    for name in names: sum_.update(f"{digest(home / name)}  {name}\n".encode())
    return sum_.hexdigest()


def read(book):
    if not book.exists(): return {"version": 1, "packs": {}}
    try: said = json.loads(book.read_text())
    except ValueError: raise Trouble(f"{book} is no JSON")
    if said.get("version") != 1: raise Trouble(f"{book} is of a version that this tool does not know")
    for name, pack in said["packs"].items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+-[0-9a-f]{12}\.tar\.xz", pack["file"]): raise Trouble(f"{name}: {pack['file']!r} is no name of a pack")
        for path in pack["holds"]: plain(path)
    return said


def write(book, said):
    new = book.with_name(book.name + ".new")
    new.write_text(json.dumps(said, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(new, book)


def folder(where):
    if where.startswith("https://"): raise Trouble("An address on the web only gives. Lay the pack there yourself, or name a folder")
    at = Path(where).expanduser()
    if not at.is_dir(): raise Trouble("The store is not there. Is the disk or the drive connected?")
    return at


def put(book, name, holds, leave, where):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name): raise Trouble(f"{name!r}: a name has letters, digits, _ and - only")
    home, store, said = book.parent, folder(where), read(book)
    for path in holds:
        if not (home / plain(path)).exists(): raise Trouble(f"There is no {path}")
    names = files(home, holds, leave)
    if not names: raise Trouble("Nothing to pack")
    same = contents(home, names)
    old = said["packs"].get(name)
    if old and (old["contents"], old["holds"], old["leave"]) == (same, holds, leave) and (store / old["file"]).is_file() and digest(store / old["file"]) == old["sha256"]:
        return old, False
    with tempfile.TemporaryDirectory(prefix="store") as work:
        made = Path(work) / "pack"
        with lzma.open(made, "wb", preset=6) as z, tarfile.open(fileobj=z, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for path in names:
                data = (home / path).read_bytes()
                # Nothing of this computer or its owner goes along.
                one = tarfile.TarInfo(path)
                one.size, one.mode = len(data), 0o644
                tar.addfile(one, io.BytesIO(data))
        sha = digest(made)
        file = f"{name}-{sha[:12]}.tar.xz"
        # Under another name until it is whole: whoever looks meanwhile finds nothing.
        coming = store / (file + ".part")
        shutil.copyfile(made, coming)
        if digest(coming) != sha: raise Trouble("The store does not give back what was put there")
        os.replace(coming, store / file)
        if contents(home, files(home, holds, leave)) != same: raise Trouble("Somebody changed the files meanwhile. Once more, please")
        pack = {"file": file, "bytes": made.stat().st_size, "sha256": sha, "contents": same, "files": len(names), "size": sum((home / p).stat().st_size for p in names), "holds": holds, "leave": leave}
    said["packs"][name] = pack
    write(book, said)
    return pack, True


def bring(pack, where, to):
    """The pack as a file of its own that has the right bytes."""
    if where.startswith("https://"):
        ask = urllib.request.Request(where.rstrip("/") + "/" + pack["file"], headers={"User-Agent": AGENT})
        with urllib.request.urlopen(ask, timeout=60) as answer, open(to, "wb") as out:
            if not answer.geturl().startswith("https://"): raise Trouble("The store sends us to an address without https")
            rest = pack["bytes"] + 1
            while rest > 0 and (data := answer.read(min(1 << 20, rest))):
                out.write(data)
                rest -= len(data)
    else:
        at = folder(where) / pack["file"]
        if not at.is_file(): raise Trouble(f"The store has no {pack['file']}")
        shutil.copyfile(at, to)
    if to.stat().st_size != pack["bytes"] or digest(to) != pack["sha256"]: raise Trouble(f"{pack['file']} is not the file of the list. Nothing was taken from it")


def get(book, name, pack, where, over=False):
    home = book.parent.resolve()
    if contents(home, files(home, pack["holds"], pack["leave"])) == pack["contents"]: return 0
    # Beside the place, so that a file goes to where it belongs in one step.
    with tempfile.TemporaryDirectory(prefix=".store", dir=home) as work:
        work = Path(work)
        bring(pack, where, work / "pack")
        seen, size = {}, 0
        with lzma.open(work / "pack") as z, tarfile.open(fileobj=z, mode="r|") as tar:
            for one in tar:
                path = plain(one.name)
                size += one.size
                if not one.isreg() or path in seen or size > pack["size"] or not any(path == top or path.startswith(top + "/") for top in pack["holds"]): raise Trouble(f"{pack['file']} holds {path}, which does not belong there")
                seen[path] = work / str(len(seen))
                with open(seen[path], "wb") as out: shutil.copyfileobj(tar.extractfile(one), out)
        new, other = [], []
        for path, came in seen.items():
            at = home / path
            # A folder here that is a link would lead out of the place.
            if not at.parent.resolve().is_relative_to(home) or at.is_symlink() or at.is_dir(): raise Trouble(f"{path} here is a link or a folder")
            if not at.exists(): new.append(path)
            elif digest(at) != digest(came): other.append(path)
        if other and not over: raise Trouble(f"{len(other)} files here are not those of the list, such as {other[0]}. Keep yours with `put`, or take the list's with --over")
        for path in new + other:
            (home / path).parent.mkdir(parents=True, exist_ok=True)
            os.replace(seen[path], home / path)
    return len(new) + len(other)


def state(home, pack):
    names = files(home, pack["holds"], pack["leave"])
    if not names: return "missing"
    return "there" if contents(home, names) == pack["contents"] else "other"


def main(words):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("what", choices=["put", "get", "check"])
    ask.add_argument("list", type=Path)
    ask.add_argument("names", nargs="*")
    ask.add_argument("--store")
    ask.add_argument("--leave", action="append", default=[])
    ask.add_argument("--over", action="store_true")
    a = ask.parse_args(words)
    book = a.list.resolve()
    said = read(book)
    where = a.store or os.environ.get("ATUM_STORE") or said.get("store")
    if a.what != "check" and not where: raise Trouble("Which store? Name it with --store or in ATUM_STORE")
    if a.what == "put":
        if len(a.names) < 2: raise Trouble("put needs a name and what to pack")
        pack, new = put(book, a.names[0], sorted(a.names[1:]), sorted(a.leave), where)
        print(f"{a.names[0]}: {pack['files']} files, {pack['size'] / 1e6:.1f} MB, {pack['bytes'] / 1e6:.1f} packed" + ("" if new else ", as in the store already"))
        return 0
    if lost := set(a.names) - set(said["packs"]): raise Trouble(f"{book.name} lists no {', '.join(sorted(lost))}")
    bad = 0
    for name in a.names or sorted(said["packs"]):
        pack = said["packs"][name]
        if a.what == "get":
            many = get(book, name, pack, where, a.over)
            print(f"{name}: {many} files brought" if many else f"{name}: there")
        else:
            how = state(book.parent, pack)
            bad += how != "there"
            print(f"{name}: {dict(there='there', missing='not here', other='not as in the list')[how]}")
    return 1 if bad else 0


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except (Trouble, OSError, tarfile.TarError, lzma.LZMAError) as wrong: raise SystemExit(f"{wrong}")
