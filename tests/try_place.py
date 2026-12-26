"""tools/play/try.py on an invented place, with a Godot, a node and a Tailscale that only write down what they are asked: made once, made again after something new, never in a workshop."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def git(folder, *words):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *words],
                          check=True, capture_output=True, text=True).stdout.strip()


def program(path, text):
    path.write_text("#!/bin/sh\n" + text)
    path.chmod(0o755)


with tempfile.TemporaryDirectory() as work:
    work = Path(work).resolve()
    # An engine of one file, as a repository that a place can fetch from.
    engine = work / "far/engine"
    engine.mkdir(parents=True)
    git(engine, "init", "-q")
    (engine / "said.txt").write_text("engine 1")
    git(engine, "add", "-A")
    git(engine, "commit", "-qm", "1")
    log, bin_ = work / "log", work / "bin"
    bin_.mkdir()
    # Packing leaves its book, as pack.gd does.
    program(bin_ / "godot", f'''[ "$1" = --version ] && {{ echo "${{SAYS:-4.7.2.stable}}"; exit; }}
echo "godot $*" >>"{log}"
case "$*" in
  *--import*) mkdir -p "$3/.godot"; exit 1;;
  *pack.gd*) mkdir -p "$3/data/pictures"; echo '{{"from": {{}}}}' >"$3/data/pictures/packed.json";;
esac
''')
    program(bin_ / "node", f'echo "node $*" >>"{log}"\n')
    program(bin_ / "ffmpeg", "exit 0\n")
    program(bin_ / "tailscale", '''echo '{"Self": {"DNSName": "mini.net.ts.net."}}'\n''')

    place = work / "place"
    for name, text in {
        "atum.lock.json": json.dumps({"commit": git(engine, "rev-parse", "HEAD"), "repository": str(engine)}),
        ".gitignore": "/build/\n/game/data/made/\n/game/data/pictures/\n/game/assets/cars/\n.godot/\n",
        "sources/map.txt": "map 1",
        "game/data/kept.json": "{}",
        "tools/all.sh": '[ ! -e sources/broken ] || exit 3\nmkdir -p game/data/made\n[ -e sources/lazy ] || { git -C "$ENGINE" show "$(cut -d\\" -f4 atum.lock.json):said.txt"; cat sources/map.txt; } >game/data/made/town\necho "built with $(basename "$GODOT")" >>"$LOG"\n',
        "try.json": json.dumps({"name": "Doi Gio", "level": "middle", "build": {"run": "tools/all.sh", "makes": "game/data/made/town", "from": ["sources", "tools"], "clean": ["game/assets", "game/data"], "needs": ["node"], "minutes": 1},
                                "browser": {"port": 8123, "https": 8457, "touch": "E:Use"}}),
    }.items():
        (place / name).parent.mkdir(parents=True, exist_ok=True)
        (place / name).write_text(text)
    (place / "atum/tools").mkdir(parents=True)
    (place / "atum/tools/play").symlink_to(HERE / "tools/play")
    (place / "tools/try.sh").write_text((HERE / "starter/place/tools/try.sh").read_text())
    git(place, "init", "-q")
    git(place, "add", "-A")
    git(place, "commit", "-qm", "1")

    def go(*words, bad=None, **more):
        log.write_text("")
        env = {k: v for k, v in os.environ.items() if k not in ("ENGINE", "PYTHON", "PORT", "GODOT", "PLACE")}
        env |= {"PATH": f"{bin_}:{env['PATH']}", "GODOT": str(bin_ / "godot"), "LOG": str(log), **more}
        # From anywhere, as somebody types it.
        done = subprocess.run(["sh", str(place / "tools/try.sh"), *words], capture_output=True, text=True, env=env, cwd=work)
        text = done.stdout + done.stderr
        assert (done.returncode != 0) == (bad is not None), text
        assert bad is None or bad in text, f"expected {bad!r} in: {text}"
        return log.read_text(), text

    def new(name, text):
        (place / name).write_text(text)
        git(place, "add", "-A")
        git(place, "commit", "-qm", "new")

    town, cars = place / "game/data/made/town", place / "game/assets/cars/old"
    did, said = go()
    assert did.count("built with godot") == 1 and town.read_text() == "engine 1map 1", (did, town.read_text())
    assert did.count("--import") == 1 and did.count("pack.gd") == 1 and did.strip().endswith("game -- --middle"), did
    did, said = go("full")
    assert did.strip() == f"godot --path {place / 'game'}", did
    go("best", bad="sh tools/try.sh")
    go("full", "twice", bad="sh tools/try.sh")

    # Something that is not in Git changes nothing. A new commit does, and what the old state made is gone. What Git keeps stays, and so do files that it neither keeps nor ignores.
    (place / "sources/map.txt").write_text("map 1")
    (place / "sources/note.txt").write_text("mine")
    cars.parent.mkdir(parents=True)
    cars.write_text("")
    (place / "game/data/mine.txt").write_text("mine")
    assert "built" not in go()[0] and cars.exists()
    (place / "sources/map.txt").write_text("map 2")
    git(place, "commit", "-qam", "2")
    did, said = go()
    assert "something new" in said and did.count("built") == 1 and did.count("--import") == 1 and did.count("pack.gd") == 1, (did, said)
    assert town.read_text() == "engine 1map 2" and not cars.exists() and (place / "game/data/kept.json").exists() and (place / "game/data/mine.txt").exists()
    # A pin that moves on is new as well, and the clone is brought along.
    (engine / "said.txt").write_text("engine 2")
    git(engine, "commit", "-qam", "2")
    new("atum.lock.json", json.dumps({"commit": git(engine, "rev-parse", "HEAD"), "repository": str(engine)}))
    go("build")
    assert town.read_text() == "engine 2map 2"

    # A tool that fails leaves nothing that looks made, nor does one that made nothing.
    new("sources/broken", "")
    go(bad="This did not work: sh tools/all.sh")
    go(bad="This did not work: sh tools/all.sh")
    (place / "sources/broken").unlink()
    new("sources/lazy", "")
    go(bad="did not make game/data/made/town")
    (place / "sources/lazy").unlink()
    new("sources/map.txt", "map 3")
    assert go("build")[0].count("built") == 1 and town.read_text() == "engine 2map 3"

    # Where the engine is somebody's own clone nothing is ever thrown away.
    (place / "build/atum-world").rename(work / "own")
    new("sources/map.txt", "map 4")
    cars.parent.mkdir(parents=True, exist_ok=True)
    cars.write_text("")
    assert "built" not in go()[0] and cars.exists() and town.read_text() == "engine 2map 3"
    town.unlink()
    assert "built" in go(ENGINE=str(work / "own"))[0] and cars.exists() and town.read_text() == "engine 2map 4"

    # What is new comes with `update`. This build writes a file that Git holds: only that is put back, and only as the build left it.
    (work / "own").rename(place / "build/atum-world")
    new("tools/all.sh", (place / "tools/all.sh").read_text() + "cat sources/map.txt >game/data/kept.json\n")
    far = work / "far/place"
    git(work, "clone", "-q", "--bare", str(place), str(far))
    git(place, "remote", "add", "origin", str(far))
    git(place, "fetch", "-q")
    git(place, "branch", "-q", "--set-upstream-to=origin/" + git(place, "branch", "--show-current"))
    other = work / "other"
    git(work, "clone", "-q", str(far), str(other))

    def published(name, text):
        (other / name).write_text(text)
        git(other, "add", "-A")
        git(other, "commit", "-qm", "new")
        git(other, "push", "-q")

    kept, dirty = place / "game/data/kept.json", lambda: git(place, "status", "--porcelain", "--untracked-files=no")
    go("build")
    assert kept.read_text() == "map 4" and dirty() == "M game/data/kept.json", dirty()
    published("sources/map.txt", "map 5")
    published("game/data/kept.json", "map 0")
    did, said = go("update")
    assert "Putting back 1 files" in said and "Fetched" in said and did.count("built") == 1 and town.read_text() == "engine 2map 5" and kept.read_text() == "map 5", (did, said)
    assert "nothing new" in go("update")[1] and "built" not in log.read_text()
    # Touched since: it is somebody's own now. So is what he changed anywhere else, also if the build wrote over it. All of it stays, and nothing is fetched.
    published("sources/map.txt", "map 6")
    kept.write_text("mine")
    head = git(place, "rev-parse", "HEAD")
    go("update", bad="game/data/kept.json")
    assert kept.read_text() == "mine" and git(place, "rev-parse", "HEAD") == head
    town.unlink()
    go("build")
    go("update", bad="game/data/kept.json")
    git(place, "checkout", "-q", "--", "game/data/kept.json")
    (place / "sources/map.txt").write_text("my map")
    go("update", bad="sources/map.txt")
    assert (place / "sources/map.txt").read_text() == "my map"
    git(place, "add", "sources/map.txt")
    go("update", bad="sources/map.txt")
    git(place, "reset", "-q", "--hard")
    # Whoever has laid something out for a commit is in the middle of something, even with what the build wrote.
    town.unlink()
    go("build")
    git(place, "add", "game/data/kept.json")
    go("update", bad="game/data/kept.json")
    git(place, "reset", "-q", "--hard")
    # Two histories that have parted are for a person.
    new("sources/own.txt", "mine")
    go("update", bad="could not fetch")
    git(place, "reset", "-q", "--hard", "HEAD~1")
    go("update")
    assert town.read_text() == "engine 2map 6" and dirty() == "M game/data/kept.json"

    did, said = go("browser")
    assert "https://mini.net.ts.net:8457" in said and "never" in said.lower() and "http://localhost:8123" in said, said
    assert "--port 8123" in did and "--host mini.net.ts.net" in did and "--touch E:Use -- --middle" in did and "--name Doi Gio" in did, did
    assert "--host other.ts.net" in go("browser", "other.ts.net", PORT="9001")[0] and "--port 9001" in log.read_text()
    program(bin_ / "tailscale", "exit 1\n")
    did, said = go("browser")
    assert "has to be on Tailscale" in said and "--host" not in did, (did, said)
    go(bad="wants Godot 4.7, and here is 4.6.1", SAYS="4.6.1.stable")
    go(bad="Godot 4.7 is missing", GODOT=str(work / "nowhere"))

    did = go("numbers", "cheap")[0].strip()
    assert did.endswith("numbers.gd -- --level cheap --cheap") and "--resolution 1920x1080" in did, did
    assert go("numbers")[0].strip().endswith("-- --level middle --middle")
    go("numbers", "best", bad="No quality called best. There are: full, middle, cheap")
    assert go("pictures")[0].strip().endswith(f"-- --views res://data/drive.json --capture {place / 'pictures'} --size 1920x1080") and (place / "pictures").is_dir()

    # A place that has nothing to make plays at once.
    (place / "try.json").unlink()
    assert go()[0].strip() == f"godot --path {place / 'game'}"
print("PASS a place is made once, again after something new, and never in a workshop")
