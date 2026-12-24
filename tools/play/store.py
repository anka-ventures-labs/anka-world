"""Large data of a place outside Git: packed, listed with its hash, and brought back the same.

    python3 store.py put LIST NAME PATH... [--leave GLOB]   pack files and folders of the place under a name, and lay the pack into the store
    python3 store.py get LIST [NAME...] [--over]            bring back what is not there, of all names or of these
    python3 store.py check LIST [NAME...]                   does what is there match the list? Asks no store

LIST is a file such as store.json in the place's folder and belongs in Git: for each name the file, its size and SHA-256, and what it holds. Paths count from the folder that LIST
lies in. The store is a folder, such as one that Google Drive or a disk shows, or for `get` an https address. It is named by --store, or else by ATUM_STORE, or else by "store" in LIST.
A folder of your own stays out of LIST: its path may hold your name.

A pack is never changed in the store: new contents get a new file, so an older state of the place still finds its own. `put` lists what went into the pack, and nothing if the files changed
meanwhile. `get` looks at the hash before it opens anything, and at all of the contents before it writes. It takes plain files only, those of the list and no others, goes through no links, and
writes nothing if a file here is another one, unless you say --over. Files of your own that are in no pack are left alone and told: `check` counts them as a difference, since it cannot know
which they are. The game reads the files that `get` wrote and never the store.
"""
import argparse
import contextlib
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
import unicodedata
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


def left(path, leave):
    """Whether that stays out. What lies in a folder that stays out does so too."""
    parts = PurePosixPath(path).parts
    ways = ["/".join(parts[:k]) for k in range(1, len(parts) + 1)]
    return any(fnmatch.fnmatchcase(part, g) for g in NEVER for part in parts) or any(fnmatch.fnmatchcase(way, g) for g in leave for way in ways)


def own(home, path):
    """Where that lies, if no link leads there."""
    at = home
    for part in PurePosixPath(plain(path)).parts:
        if at != home and at.exists() and not at.is_dir(): raise Trouble(f"{at.relative_to(home)} is a file, and {path} would lie in it")
        at = at / part
        if at.is_symlink(): raise Trouble(f"{at.relative_to(home)} is a link. Neither a pack nor the place goes through one")
    return at


def files(home, holds, leave):
    """All files that belong to a pack, as they are here."""
    found = set()

    def look(at):
        name = at.relative_to(home).as_posix()
        if left(name, leave): return
        if at.is_symlink(): raise Trouble(f"{name} is a link. A pack holds files")
        if at.is_dir():
            for one in sorted(at.iterdir()): look(one)
        elif at.is_file(): found.add(name)
    for top in holds: look(own(home, top))
    return sorted(found)


def apart(names):
    """Names that every disk keeps apart: a Mac takes A for a, and a file is no folder."""
    spelt, whole = {}, set(names)
    for name in names:
        parts = PurePosixPath(name).parts
        for k in range(1, len(parts) + 1):
            path = "/".join(parts[:k])
            if spelt.setdefault(unicodedata.normalize("NFC", unicodedata.normalize("NFC", path).casefold()), path) != path or (k < len(parts) and path in whole):
                raise Trouble(f"{name} and another file cannot lie on one disk")


def together(sums):
    """One hash for all of them, names and bytes, out of the hash of each."""
    return hashlib.sha256("".join(f"{sums[name]}  {name}\n" for name in sorted(sums)).encode()).hexdigest()


def contents(home, names): return together({name: digest(home / name) for name in names})


def publish(at, fill):
    """A new file in one step: under a name of its own until it is whole."""
    handle, coming = tempfile.mkstemp(prefix=".coming-", dir=at.parent)
    os.close(handle)
    coming = Path(coming)
    try:
        fill(coming)
        coming.chmod(0o644)
        os.replace(coming, at)
    finally:
        if coming.exists(): coming.unlink()


def read(book, new=False):
    if new and not book.exists(): return {"version": 1, "packs": {}}
    if not book.is_file(): raise Trouble(f"There is no list {book.name} there")
    try: said = json.loads(book.read_text())
    except ValueError: raise Trouble(f"{book} is no JSON")
    if said.get("version") != 1: raise Trouble(f"{book} is of a version that this tool does not know")
    for name, pack in said["packs"].items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+-[0-9a-f]{12}\.tar\.xz", pack["file"]): raise Trouble(f"{name}: {pack['file']!r} is no name of a pack")
        for path in pack["holds"]: plain(path)
    return said


def write(book, said): publish(book, lambda at: at.write_text(json.dumps(said, indent=1, ensure_ascii=False, sort_keys=True) + "\n"))


def folder(where):
    if where.startswith("https://"): raise Trouble("An address on the web only gives. Lay the pack there yourself, or name a folder")
    at = Path(where).expanduser()
    if not at.is_dir(): raise Trouble("The store is not there. Is the disk or the drive connected?")
    return at


def put(book, name, holds, leave, where):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name): raise Trouble(f"{name!r}: a name has letters, digits, _ and - only")
    home, store, said = book.parent, folder(where), read(book, new=True)
    for path in holds:
        if not own(home, path).exists(): raise Trouble(f"There is no {path}")
    names = files(home, holds, leave)
    if not names: raise Trouble("Nothing to pack")
    for path in names: plain(path)
    apart(names)
    old = said["packs"].get(name)
    if old and (old["holds"], old["leave"]) == (holds, leave) and old["contents"] == contents(home, names) and (store / old["file"]).is_file() and digest(store / old["file"]) == old["sha256"]:
        return old, False
    with tempfile.TemporaryDirectory(prefix="store") as work:
        made, sums, size = Path(work) / "pack", {}, 0
        with lzma.open(made, "wb", preset=6) as z, tarfile.open(fileobj=z, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for path in names:
                data = (home / path).read_bytes()
                # The list tells of these very bytes, whatever the file holds a moment later.
                sums[path], size = hashlib.sha256(data).hexdigest(), size + len(data)
                # Nothing of this computer or its owner goes along.
                one = tarfile.TarInfo(path)
                one.size, one.mode = len(data), 0o644
                tar.addfile(one, io.BytesIO(data))
        same = together(sums)

        def still():
            if contents(home, files(home, holds, leave)) != same: raise Trouble("Somebody changed the files meanwhile. Once more, please")
        still()
        sha = digest(made)
        file = f"{name}-{sha[:12]}.tar.xz"

        def lay(at):
            shutil.copyfile(made, at)
            if digest(at) != sha: raise Trouble("The store does not give back what was put there")
        publish(store / file, lay)
        # A drive may take its time. Then the pack lies there, right and in no list.
        still()
        pack = {"file": file, "bytes": made.stat().st_size, "sha256": sha, "contents": same, "files": len(names), "size": size, "holds": holds, "leave": leave}
    # The list may have got another pack in the meantime.
    said = read(book, new=True)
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


def unpack(pack, packed, work):
    """The files of a pack by name, each lying in `work` under a number, with the hash of each. All of it is what the list says, or nothing is."""
    came, sums, size = {}, {}, 0
    with lzma.open(packed) as z, tarfile.open(fileobj=z, mode="r|") as tar:
        for one in tar:
            path = plain(one.name)
            size += one.size
            if not one.isreg() or path in came or len(came) == pack["files"] or size > pack["size"] or left(path, pack["leave"]) or not any(path == top or path.startswith(top + "/") for top in pack["holds"]):
                raise Trouble(f"{pack['file']} holds {path}, which does not belong there")
            came[path] = work / str(len(came))
            with open(came[path], "wb") as out: shutil.copyfileobj(tar.extractfile(one), out)
            sums[path] = digest(came[path])
    apart(sorted(came))
    if len(came) != pack["files"] or size != pack["size"] or together(sums) != pack["contents"]: raise Trouble(f"{pack['file']} does not hold what the list says")
    return came, sums


@contextlib.contextmanager
def inside(home, path):
    """The folder of that file, made if need be and held open: nobody can put a link in its way any more."""
    at = os.open(home, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in PurePosixPath(path).parts[:-1]:
            with contextlib.suppress(FileExistsError): os.mkdir(part, dir_fd=at)
            try: way = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=at)
            except OSError: raise Trouble(f"{part} on the way to {path} is a link or a file")
            os.close(at)
            at = way
        yield at
    finally: os.close(at)


def lay_new(came, name, at):
    """In the open folder `at`, if nothing is there. Whatever somebody has saved there a moment ago stays."""
    try:
        try: os.link(came, name, dst_dir_fd=at)
        except FileExistsError: raise
        except OSError:
            # A disk without second names for one file.
            mine = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=at)
            with open(mine, "wb") as out, open(came, "rb") as data:
                try: shutil.copyfileobj(data, out)
                except BaseException:
                    # Half a file goes again, unless somebody has laid another one in its place.
                    with contextlib.suppress(OSError):
                        if os.path.samestat(os.fstat(out.fileno()), os.stat(name, dir_fd=at, follow_symlinks=False)): os.unlink(name, dir_fd=at)
                    raise
    except FileExistsError: raise Trouble(f"{name} has come here meanwhile, and stays. Once more, please")


def like(home, names, pack):
    """Whether these files are the pack's: as many, as large, and the same."""
    return len(names) == pack["files"] and sum((home / n).stat().st_size for n in names) == pack["size"] and contents(home, names) == pack["contents"]


def get(book, name, pack, where, over=False):
    """How many files it brought, and how many there are here besides that are in no pack."""
    home = book.parent
    names = files(home, pack["holds"], pack["leave"])
    if like(home, names, pack): return 0, 0
    # Beside the place, so that a file goes to where it belongs in one step.
    with tempfile.TemporaryDirectory(prefix=".store", dir=home) as work:
        work = Path(work)
        bring(pack, where, work / "pack")
        came, sums = unpack(pack, work / "pack", work)
        new, other = [], []
        for path in came:
            at = own(home, path)
            if at.is_dir(): raise Trouble(f"{path} is a folder here")
            if not at.exists(): new.append(path)
            elif digest(at) != sums[path]: other.append(path)
        if other and not over: raise Trouble(f"{len(other)} files here are not those of the list, such as {other[0]}. Keep yours with `put`, or take the list's with --over")
        for path in new + other:
            came[path].chmod(0o644)
            name = PurePosixPath(path).name
            with inside(home, path) as at:
                if path in new: lay_new(came[path], name, at)
                else: os.replace(came[path], name, dst_dir_fd=at)
    return len(new) + len(other), len(set(names) - set(came))


def state(home, pack):
    names = files(home, pack["holds"], pack["leave"])
    if not names: return "missing"
    return "there" if like(home, names, pack) else "other"


def main(words):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("what", choices=["put", "get", "check"])
    ask.add_argument("list", type=Path)
    ask.add_argument("names", nargs="*")
    ask.add_argument("--store")
    ask.add_argument("--leave", action="append", default=[])
    ask.add_argument("--over", action="store_true")
    a = ask.parse_args(words)
    if a.list.is_symlink(): raise Trouble(f"{a.list.name} is a link. Name the list itself, since paths count from where it lies")
    book = a.list.resolve()
    said = read(book, new=a.what == "put")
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
            many, more = get(book, name, pack, where, a.over)
            print(f"{name}: " + (f"{many} files brought" if many else "there") + (f". {more} more here are in no pack" if more else ""))
        else:
            how = state(book.parent, pack)
            bad += how != "there"
            print(f"{name}: {dict(there='there', missing='not here', other='not as in the list, or there is more')[how]}")
    return 1 if bad else 0


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except (Trouble, OSError, tarfile.TarError, lzma.LZMAError) as wrong: raise SystemExit(f"{wrong}")
