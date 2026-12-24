"""Data that goes into a store and comes back, and everything that must not: python3 tests/store.py"""
import hashlib
import io
import json
import lzma
import os
import shutil
import sys
import tarfile
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.play import store  # noqa: E402


def say(*words):
    with redirect_stdout(io.StringIO()) as out: code = store.main([str(w) for w in words])
    return code, out.getvalue()


def refused(words, *call):
    try: say(*call)
    except (store.Trouble, OSError, tarfile.TarError, lzma.LZMAError) as wrong: assert words in str(wrong), (words, str(wrong))
    else: raise AssertionError(f"{call[0]} was not refused: {words}")


def tree(at): return {p.relative_to(at).as_posix(): p.read_bytes() for p in sorted(at.rglob("*")) if p.is_file()}


def forged(shelf, book, entries, **more):
    """A pack that says it is right, with whatever inside."""
    data = io.BytesIO()
    with lzma.open(data, "wb") as z, tarfile.open(fileobj=z, mode="w") as tar:
        for name, body, kind in entries:
            one = tarfile.TarInfo(name)
            one.type, one.size, one.linkname = kind, len(body) if kind == tarfile.REGTYPE else 0, body.decode() if kind != tarfile.REGTYPE else ""
            tar.addfile(one, io.BytesIO(body))
    raw = data.getvalue()
    sha = hashlib.sha256(raw).hexdigest()
    file = f"bad-{sha[:12]}.tar.xz"
    (shelf / file).write_bytes(raw)
    book.write_text(json.dumps({"version": 1, "packs": {"bad": {"file": file, "bytes": len(raw), "sha256": sha, "contents": "0", "files": len(entries), "size": 1000, "holds": ["data/one"], "leave": [], **more}}}))


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    here, there, shelf = t / "here", t / "there", t / "My Drive ü"
    for at in (here / "data/one/deep", here / "sources", there, shelf): at.mkdir(parents=True)
    dice = os.urandom(200_000)
    (here / "data/one/ground.bin").write_bytes(dice)
    (here / "data/one/deep/ö name.json").write_text("{}")
    (here / "data/one/empty").write_bytes(b"")
    (here / "data/one/big.npz").write_bytes(b"made again by a tool")
    (here / "data/one/.DS_Store").write_bytes(b"where a window stood")
    (here / "sources/map.osm").write_text("<osm/>" * 9000)
    book = here / "store.json"
    os.environ.pop("ATUM_STORE", None)
    refused("Which store", "put", book, "one", "data/one")
    refused("not there", "put", book, "one", "data/one", "--store", t / "unplugged")
    code, said = say("put", book, "one", "data/one", "sources/map.osm", "--leave", "data/one/*.npz", "--store", shelf)
    text = book.read_text()
    assert code == 0 and "4 files" in said and str(t) not in text and "Drive" not in text, (said, text)
    assert say("check", book) == (0, "one: there\n")
    # Once more is no work and no second file.
    assert "already" in say("put", book, "one", "data/one", "sources/map.osm", "--leave", "data/one/*.npz", "--store", shelf)[1] and len(list(shelf.iterdir())) == 1 and book.read_text() == text
    pack = json.loads(text)["packs"]["one"]
    assert pack["bytes"] < pack["size"] and pack["file"].startswith("one-")

    # Somebody else's copy of the place has the list only.
    other = there / "store.json"
    shutil.copy(book, other)
    assert say("check", other) == (1, "one: not here\n")
    os.environ["ATUM_STORE"] = str(shelf)
    assert say("get", other) == (0, "one: 4 files brought\n") and say("get", other) == (0, "one: there\n") and say("check", other)[0] == 0
    want = tree(here)
    for name in ("data/one/big.npz", "data/one/.DS_Store"): want.pop(name)
    assert tree(there) == want, "other bytes came back"
    # A part that is missing comes back, and what is in no pack stays.
    (there / "data/one/empty").unlink()
    (there / "sources/mine.txt").write_text("mine")
    assert say("get", other)[1] == "one: 1 files brought\n" and (there / "sources/mine.txt").read_text() == "mine"
    # Work of one's own is not written over by chance.
    (there / "data/one/ground.bin").write_bytes(b"better")
    (there / "data/one/empty").unlink()
    assert say("check", other) == (1, "one: not as in the list\n")
    refused("Keep yours", "get", other)
    assert (there / "data/one/ground.bin").read_bytes() == b"better" and not (there / "data/one/empty").exists(), "half of it was written"
    assert say("get", other, "--over")[1] == "one: 2 files brought\n" and (there / "data/one/ground.bin").read_bytes() == dice

    # A new state gets a file of its own. The older list still finds what it names.
    (here / "data/one/ground.bin").write_bytes(dice[::-1])
    say("put", book, "one", "data/one", "sources/map.osm", "--leave", "data/one/*.npz")
    assert len(list(shelf.iterdir())) == 2 and say("get", other)[0] == 0
    # A damaged one, one that is cut short, and one that is gone.
    now = shelf / json.loads(book.read_text())["packs"]["one"]["file"]
    good = now.read_bytes()
    shutil.copy(book, other)
    for bad in (good[:-1] + bytes([good[-1] ^ 1]), good[:1000], good + b"more"):
        now.write_bytes(bad)
        refused("not the file of the list", "get", other, "--over")
    assert (there / "data/one/ground.bin").read_bytes() == dice
    # And put lays it down whole again.
    assert "already" not in say("put", book, "one", "data/one", "sources/map.osm", "--leave", "data/one/*.npz")[1] and now.read_bytes() == good
    now.unlink()
    refused("has no one-", "get", other, "--over")
    refused("lists no two", "get", other, "two")
    refused("a folder", "put", book, "one", "data/one", "--store", "https://example.org/x")

    # Packs that lie: out of the place, beside what was named, links, too large, twice.
    file = tarfile.REGTYPE
    for entries in ([("../out", b"x", file)], [("/tmp/out", b"x", file)], [("data/two/x", b"x", file)], [("data/one/../../out", b"x", file)], [("data/one/x", b"/etc/passwd", tarfile.SYMTYPE)],
                    [("data/one/x", b"y" * 1001, file)], [("data/one/x", b"1", file), ("data/one/x", b"2", file)]):
        forged(shelf, other, entries)
        before = tree(there)
        try: say("get", other, "--over")
        except store.Trouble: pass
        else: raise AssertionError(f"{entries[0][0]} was taken")
        assert tree(there) == before and not (t / "out").exists(), entries[0][0]
    for wrong in ({"file": "../../x.tar.xz"}, {"holds": ["../here"]}, {"holds": ["/"]}):
        forged(shelf, other, [("data/one/x", b"x", file)], **wrong)
        refused("no ", "get", other)
    # A folder here that leads elsewhere.
    forged(shelf, other, [("data/one/x", b"x", file)])
    shutil.rmtree(there / "data")
    (t / "elsewhere/one").mkdir(parents=True)
    (there / "data").symlink_to(t / "elsewhere")
    refused("link", "get", other)
    assert not (t / "elsewhere/one/x").exists() and not list(there.glob(".store*")), "something was left behind"
    (here / "data/one/way").symlink_to("/etc")
    refused("is a link", "put", book, "one", "data/one")
print("PASS a store: there and back, other states, damage, lies and links")
