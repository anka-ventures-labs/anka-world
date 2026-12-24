"""Start a place, run its own checks, change its engine copy, upgrade it, and judge pictures."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tools/play"))
import check
import package_mac


def run(*words, cwd=None, bad=None):
    done = subprocess.run([str(w) for w in words], cwd=cwd, capture_output=True, text=True)
    text = done.stdout + done.stderr
    assert (done.returncode != 0) == (bad is not None), text
    assert bad is None or bad in text, f"expected {bad!r} in: {text}"
    return text.strip()


def git(folder, *words):
    return run("git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
               "-c", "core.hooksPath=/dev/null", *words)


with tempfile.TemporaryDirectory() as work:
    work = Path(work).resolve()
    engine = work / "engine"
    # The working tree as a commit of its own, so that the test sees what is about to be committed.
    names = run("git", "-C", HERE, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    for name in filter(None, names):
        # Large bodies and pictures say nothing here, and each step of a pin reads every file again.
        if (HERE / name).is_file() and not name.endswith(".import") and not (name.startswith(("assets/cars/", "assets/people/", "assets/bikes/", "assets/finish/", "assets/sounds/")) and (HERE / name).stat().st_size > 200_000):
            (engine / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(HERE / name, engine / name)

    def commit(ref):
        git(engine, "add", "-A")
        git(engine, "commit", "-qm", "test")
        head = git(engine, "rev-parse", "HEAD")
        git(engine, "update-ref", "refs/remotes/origin/" + ref, head)
        return head
    run("git", "init", "-q", engine)
    git(engine, "remote", "add", "origin", "git@github.com:anka-ventures-labs/atum-world.git")
    # Two invented cars: a taxi that builds on the plain one, and one that builds on a car nobody has.
    for name, sheet in (("plain", {"id": "plain"}), ("taxi", {"id": "taxi", "base": "plain"}), ("lost", {"id": "lost", "base": "nowhere"}), ("sly", {"id": "sly", "base": "../../tools"})):
        (engine / "assets/try" / name).mkdir(parents=True)
        (engine / "assets/try" / name / "sheet.json").write_text(json.dumps(sheet))
    first = commit("main")

    place = work / "place"
    # The clone has moved on since. A place takes everything from the commit that it pins.
    main = engine / "starter/place/game/main.gd"
    whole = main.read_text()
    main.write_text("later")
    run(sys.executable, engine / "starter/new.py", "Đồi Gió 2", place)
    assert (place / "game/main.gd").read_text() == whole
    main.write_text(whole)
    run(sys.executable, engine / "starter/new.py", "Again", place, bad="is not empty")
    # What dresses a town comes along, and who walks in it.
    assert (place / "game/assets/finish/common/streaks.bin").exists() and (place / "game/assets/people/walkers_summer/crowd.json").exists()
    assert json.loads((place / "game/data/place.json").read_text())["finish"]["pack"] == "by latitude"
    project = (place / "game/project.godot").read_text()
    assert 'config/name="Đồi Gió 2"' in project
    # Half a gigabyte on the card goes to probes that nobody has, unless a place says how many it needs.
    assert "reflection_atlas/reflection_count=2" in project
    assert "worker_pool/max_threads=16" in project.split("[threading]")[1].split("\n[")[0]
    assert "world.atum.doi-gio-2" in (place / "game/export_presets.cfg").read_text()
    left = [p for p in place.rglob("*") if p.is_file() and "atum" not in p.parts and b"__NAME__" in p.read_bytes()]
    assert not left, left
    assert first in run(sys.executable, place / "engine.py")
    run(sys.executable, place / "engine.py", "landed", engine)

    # The copy is the engine's. An edit, a missing file and an extra one are all noticed.
    addon = place / "game/addons/anka_world"
    kept = (addon / "LICENSE").read_text()
    for spoil in (lambda: (addon / "LICENSE").write_text(kept + " "), lambda: (addon / "LICENSE").unlink(),
                  lambda: (addon / "mine.gd").write_text("extends Node\n")):
        spoil()
        run(sys.executable, place / "engine.py", bad="was changed")
        run(sys.executable, place / "engine.py", "update", engine, first, bad="was changed")
        (addon / "LICENSE").write_text(kept)
        (addon / "mine.gd").unlink(missing_ok=True)
    (addon / "lab/frame.gd.uid").write_text("uid://a")
    (place / "atum/tools/streets/node_modules/a").mkdir(parents=True)
    (place / "atum/tools/streets/node_modules/a/index.js").write_text("")
    run(sys.executable, place / "engine.py")

    # A newer engine drops a file and brings one. A file of the place that stands in the way is safe.
    (engine / "addons/anka_world/lab/pace.gd").unlink()
    (engine / "addons/anka_world/lab/new.gd").write_text("extends RefCounted\n")
    (engine / "tools/play/engine.py").write_text((engine / "tools/play/engine.py").read_text() + "# newer\n")
    second = commit("feat/next")
    run(sys.executable, place / "engine.py", "update", engine, second, bad="is not on origin/main")
    git(engine, "remote", "set-url", "origin", "https://github.com/somebody/atum-world")
    run(sys.executable, place / "engine.py", "candidate", engine, second, "feat/next", bad="is a clone of")
    git(engine, "remote", "set-url", "origin", "https://github.com/anka-ventures-labs/atum-world.git")
    run(sys.executable, place / "engine.py", "candidate", engine, second, "feat/next")
    assert (place / "engine.py").read_text().endswith("# newer\n")
    assert (addon / "lab/new.gd").exists() and not (addon / "lab/pace.gd").exists()
    run(sys.executable, place / "engine.py", "landed", engine, bad="is not on origin/main")
    run(sys.executable, place / "engine.py", "update", engine, first)
    assert (addon / "lab/pace.gd").exists() and not (addon / "lab/new.gd").exists()

    # Assets come one at a time, stay with the pin and leave without a trace.
    pin = ("engine.py", "add", engine)
    run(sys.executable, place / "engine.py", "drop", "assets/skies/decks")
    run(sys.executable, place / pin[0], *pin[1:], "assets/skies/decks", "assets/stones/boulders")
    assert (place / "game/assets/stones/boulders").is_dir()
    run(sys.executable, place / "engine.py", "drop", "assets/stones/boulders")
    decks = place / "game/assets/skies/decks"
    assert (decks / "CREDITS.md").exists() and (decks / "low.webp").read_bytes() == (engine / "assets/skies/decks/low.webp").read_bytes()
    (decks / "low.webp.import").write_text("Godot writes this")
    run(sys.executable, place / "engine.py", "update", engine, first)
    run(sys.executable, place / pin[0], *pin[1:], "assets/skies/none", bad="has no assets/skies/none")
    run(sys.executable, place / pin[0], *pin[1:], "assets/skies/decks", "game/addons/anka_world/lab", bad="overlaps")
    run(sys.executable, place / pin[0], *pin[1:], "assets/skies/decks", "../out", bad="Refused")
    (decks / "low.webp").write_bytes(b"0")
    run(sys.executable, place / "engine.py", bad="was changed")
    shutil.copy(engine / "assets/skies/decks/low.webp", decks / "low.webp")
    run(sys.executable, place / "engine.py", "drop", "assets/skies/decks")
    run(sys.executable, place / "engine.py", "drop", "tools", bad="is not something that was added")
    assert not (decks / "low.webp").exists() and (addon / "LICENSE").exists()
    # After a clone without what git leaves out, the rest is brought, and only that.
    streaks = place / "game/assets/finish/common/streaks.bin"
    whole = streaks.read_bytes()
    streaks.unlink()
    run(sys.executable, place / "engine.py", bad="was changed")
    assert "1 files brought" in run(sys.executable, place / "engine.py", "fill", engine) and streaks.read_bytes() == whole
    streaks.write_bytes(b"0")
    run(sys.executable, place / "engine.py", "fill", engine, bad="was changed")
    streaks.write_bytes(whole)
    assert "0 files brought" in run(sys.executable, place / "engine.py", "fill", engine)
    # A car that builds on another brings that one, and neither is left without the other.
    said = run(sys.executable, place / pin[0], *pin[1:], "assets/try/taxi", "game/assets/cars/taxi")
    assert "builds on assets/try/plain, which comes along" in said and (place / "game/assets/cars/plain/sheet.json").exists(), said
    run(sys.executable, place / "engine.py", "update", engine, first)
    run(sys.executable, place / "engine.py", "drop", "assets/try/plain", bad="assets/try/taxi builds on assets/try/plain")
    run(sys.executable, place / "engine.py", "drop", "assets/try/taxi")
    run(sys.executable, place / pin[0], *pin[1:], "assets/try/taxi", "game/assets/taxis/taxi", bad="must lie beside it")
    run(sys.executable, place / "engine.py", "drop", "assets/try/plain")
    run(sys.executable, place / pin[0], *pin[1:], "assets/try/lost", bad="builds on assets/try/nowhere, which " + first[:7] + " has not got")
    run(sys.executable, place / pin[0], *pin[1:], "assets/try/sly", bad="is no folder beside it")
    assert not (place / "game/assets/try").exists() and not (place / "game/assets/cars/plain/sheet.json").exists()
    run(sys.executable, place / "engine.py")
    print("PASS a new place, its pin, edits to the copy and an upgrade there and back")

    # The place's own tests, and tests that must not pass.
    tool = place / "atum/tools/play/check.py"
    checks = place / "tests/checks.json"
    assert "1 checks passed" in run(sys.executable, tool, checks)
    # Somebody who has only a clone plays it with one command. There is no screen here, so Godot gets one word more.
    shown = work / "shown"
    shown.write_text(f'#!/bin/sh\n[ "$1" = --version ] && exec "{os.environ.get("GODOT", "godot")}" --version\necho "$@" >>"{work / "asked"}"\nexec "{os.environ.get("GODOT", "godot")}" --headless --quit-after 5 "$@"\n')
    shown.chmod(0o755)
    before = os.environ.get("GODOT", "godot")
    os.environ["GODOT"] = str(shown)
    said = run("sh", place / "tools/try.sh", cwd=work)
    assert "ERROR" not in said, said
    assert (work / "asked").read_text().strip().endswith(f"--path {place / 'game'} -- --middle"), (work / "asked").read_text()
    run("sh", place / "tools/try.sh", "best", bad="sh tools/try.sh")
    os.environ["GODOT"] = before
    # The views of its drive, measured without a screen: the same words as with one.
    quick = ("--settle", "2", "--seconds", "0.1", "--frames", "5")
    program = [before, "--headless", "--path", place / "game", "--script"]
    said = run(*program, place / "atum/tools/play/numbers.gd", "--", "--level", "cheap", "--cheap", *quick)
    book = (place / "numbers.txt").read_text()
    assert "ERROR" not in said and "NUMBERS DONE" in said and all(v["says"] in book for v in json.loads((place / "game/data/drive.json").read_text())["views"]) and "   cheap   " in book, said
    said = run(*program, place / "atum/tools/play/numbers.gd", "--", "--only", "drive-night", *quick)
    book = (place / "numbers.txt").read_text()
    assert book.count("start, night") == 2 and book.count("start, morning") == 1, book
    if Path("/proc/self/stat").exists():
        said = run(*program, place / "atum/tools/play/cpu.gd", "--", *quick)
        assert "ERROR" not in said and said.count("main thread") == 3 and "CPU DONE" in said, said
    run(*program, place / "atum/tools/play/numbers.gd", "--", "--only", "nothing", bad="No views to stand in")
    print("PASS a clone is played and measured with one command")
    scripts = {
        "quiet": "\tquit(0)", "code": "\tprint('OK')\n\tquit(3)", "error": "\tprint('OK')\n\tpush_error('no')\n\tquit(0)",
        "hang": "\tprint('OK')", "save": "\tprint(OS.get_user_data_dir())\n\tprint('OK')\n\tquit(0)"}
    for name, body in scripts.items():
        (place / f"tests/{name}.gd").write_text("extends SceneTree\nfunc _initialize():\n" + body + "\n")
    spec = {"project": "../game", "tests": [{"name": n, "passed": "^OK", **({"seconds": 8} if n == "hang" else {})} for n in scripts]}
    checks.write_text(json.dumps(spec))
    # GODOT may be a script around Godot. Whoever hangs is gone afterwards, and not only the script.
    around, seen, own = work / "around", work / "seen", os.environ.get("GODOT", "godot")
    around.write_text(f'#!/bin/sh\n"{own}" "$@" &\necho $! >>"{seen}"\nwait $!\n')
    around.chmod(0o755)
    os.environ["GODOT"] = str(around)
    text = run(sys.executable, tool, checks, bad="Failed: quiet, code, error, hang")
    os.environ["GODOT"] = own
    # Nor does anything go on when somebody ends the tests themselves, one after the other or side by side.
    checks.write_text(json.dumps({**spec, "tests": [{"name": "hang", "passed": "^OK", "seconds": 60}]}))
    for more in ([], ["--together", "2"]):
        begun = len(seen.read_text().split())
        one = subprocess.Popen([sys.executable, str(tool), str(checks), *more], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "GODOT": str(around)})
        # The import, then the test that hangs.
        until = time.time() + 60
        while len(seen.read_text().split()) < begun + (4 if more else 2) - bool(more) and time.time() < until: time.sleep(0.2)
        time.sleep(1)
        one.terminate()
        one.wait(20)
        time.sleep(0.5)
    checks.write_text(json.dumps(spec))
    # A busy machine takes its time to clear away who has ended.
    def alive(): return [n for n in seen.read_text().split() if subprocess.run(["ps", "-o", "stat=", "-p", n], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")]
    until = time.time() + 10
    while alive() and time.time() < until: time.sleep(0.2)
    left = alive()
    assert len(seen.read_text().split()) > 4 and not left, ("a test that hung still runs", left)
    # Each for its own reason, however long this machine takes.
    for name, why in {"quiet": "never said", "code": "left with 3", "error": "printed an error", "hang": "ran out of time"}.items():
        assert re.search(rf"^FAIL {name} \d+ s: {why}", text, re.M), f"{name}: {why}, in: {text}"
    # Side by side: every test once, and a failure in any part is a failure.
    text = run(sys.executable, tool, checks, "--together", 2, bad="Failed: ")
    assert all(text.count(f"FAIL {n} ") == 1 for n in ("quiet", "code", "error", "hang")) and text.count("ok   save ") == 1, text
    rows = [{"name": n} for n in "aabcadb"]
    parts = [check.chosen(rows, f"{i}/3") for i in (1, 2, 3)]
    assert sum(map(len, parts)) == len(rows)
    assert not {r["name"] for r in parts[0]} & {r["name"] for r in parts[1]}
    print("PASS tests that fail silently, by code, by error and by time")

    # A file the preset forgets is named before an app is made without it.
    game = place / "game"
    preset = (game / "export_presets.cfg").read_text()
    assert package_mac.left_out(game, preset) == []
    (game / "data/roads.png.bin").write_bytes(b"1")
    (game / "data/sound.ogg.raw").write_bytes(b"1")
    (game / "assets/cars/one").mkdir(parents=True)
    (game / "assets/cars/one/CREDITS.md").write_text("Whose it is")
    assert package_mac.left_out(game, preset) == ["data/sound.ogg.raw"]
    assert "assets/cars/one/CREDITS.md" in package_mac.left_out(game, preset.replace(",*CREDITS.md", ""))
    # Whoever plays can read whose work it is, without opening the app.
    (place / "CREDITS.md").write_text("Where the map is from")
    (game / "tests").mkdir(exist_ok=True)
    (game / "tests/CREDITS.md").write_text("Not in the app")
    said = package_mac.notices(game)
    assert said.index("Where the map is from") < said.index("Whose it is") and (addon / "LICENSE").read_text().strip() in said, said
    assert "Not in the app" not in said
    print("PASS files that an app would lack, and its notices")

    try:
        from PIL import Image
        import verify_views
    except ImportError:
        print("SKIP judged pictures: Pillow is not installed")
        raise SystemExit
    shots = work / "shots"
    shots.mkdir()
    (shots / "views.json").write_text(json.dumps([{"id": "a", "hour": 9}, {"id": "b", "hour": 21}]))

    def picture(name, colours, record):
        image = Image.new("RGB", (64, 48))
        image.putdata([colours[(x // 8 + y // 8) % len(colours)] for y in range(48) for x in range(64)])
        image.save(shots / (name + ".png"))
        samples, mean = verify_views.sample_luma(image)
        luma = sorted(round(0.2126 * r + 0.7152 * g + 0.0722 * b) for r, g, b in colours)
        return {**record, "lab": {"pixels": [64, 48], "display": {
            "samples": samples, "mean_y": mean, "black_fraction": 0.0, "p5_y": luma[0], "p95_y": luma[-1]}}}

    def judge(bad=None, **change):
        good = {"a": picture("a", [(90, 120, 200), (40, 60, 20)], {"hour": 9, "trees": {"drawn": 4}}),
                "b": picture("b", [(20, 20, 50), (200, 160, 90)], {"hour": 21, "trees": {"drawn": 2}})}
        good.update(change)
        good = {k: v for k, v in good.items() if v}
        (shots / "metrics.json").write_text(json.dumps(good))
        try:
            verify_views.verify(shots / "views.json", shots, ["trees.drawn"])
        except ValueError as error:
            assert bad and bad in str(error), error
        else:
            assert not bad, bad
    judge()
    judge("Capture IDs", b=None)
    judge("unexpected hour", b=picture("b", [(20, 20, 50), (200, 160, 90)], {"hour": 20, "trees": {"drawn": 2}}))
    judge("missing measurement", b=picture("b", [(20, 20, 50), (200, 160, 90)], {"hour": 21}))
    flat = picture("b", [(9, 9, 9)], {"hour": 21, "trees": {"drawn": 2}})
    good = {"a": picture("a", [(90, 120, 200), (40, 60, 20)], {"hour": 9, "trees": {"drawn": 4}}), "b": flat}
    (shots / "metrics.json").write_text(json.dumps(good))
    try:
        verify_views.verify(shots / "views.json", shots)
        raise SystemExit("a flat picture passed")
    except ValueError as error:
        assert "flat" in str(error)
    shutil.copy(shots / "a.png", shots / "b.png")
    good["b"] = {**good["a"], "hour": 21}
    (shots / "metrics.json").write_text(json.dumps(good))
    try:
        verify_views.verify(shots / "views.json", shots)
        raise SystemExit("one picture passed as two")
    except ValueError as error:
        assert "same picture" in str(error)
    print("PASS pictures that are flat, swapped, missing or unmeasured")

    # What a change moved: one view on purpose, one not.
    compare = HERE / "tools/play/compare_views.py"
    for side, colours in (("before", (90, 90, 90)), ("after", (90, 130, 93))):
        (work / side).mkdir()
        for name, grey in zip("abc", colours):
            Image.new("RGB", (64, 36), (grey,) * 3).save(work / side / f"{name}.png")
    text = run(sys.executable, compare, work / "before", work / "after", "--sheet", work / "sheet.png", "--expect", "b", bad="Moved without being meant to: c")
    assert " 40.00 of 255 100.00% of points" in text and "2 views on" in text, text
    assert Image.open(work / "sheet.png").size == (1600, 900)
    run(sys.executable, compare, work / "before", work / "after", "--expect", "b", "c")
    (work / "after/c.png").unlink()
    run(sys.executable, compare, work / "before", work / "after", bad="Not the same views in both: ['c.png']")
    print("PASS what a change did to the fixed views")
