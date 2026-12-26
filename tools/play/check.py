"""Run a place's Godot tests on a copy that shares nothing with anybody's saved game.

    GODOT=... python3 check.py tests/checks.json              all of them
    GODOT=... python3 check.py tests/checks.json --shard 1/3  a third, for three at once
    GODOT=... python3 check.py tests/checks.json --only walk  one
    GODOT=... python3 check.py tests/checks.json --together 4 all, in four shards side by side

checks.json:
    {"project": "../game",
     "tests": [{"name": "walk", "args": ["--slow"], "passed": "^WALK OK"}],
     "seconds": 240}

Every row is `tests/NAME.gd` beside the json, or, if there is none, NAME.gd of checks/ beside this file (water, stands), a SceneTree script that ends with quit(0) or
quit(1). `passed` is a line it must print. A row fails on its exit code, on a missing line,
when time runs out, and on any ERROR that Godot prints, because a script error does not
change the exit code. All rows run even if one fails. Rows with one name stay in one
shard and in order, since one may write the save that the next reads.
A town in data/ that was built by other tools/streets than those beside this file fails too.
"""
import argparse
import concurrent.futures
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def chosen(tests, shard="1/1", only=None):
    names = list(dict.fromkeys(row["name"] for row in tests))
    if only:
        if only not in names:
            raise SystemExit(f"No test named {only}")
        return [row for row in tests if row["name"] == only]
    part, parts = map(int, shard.split("/"))
    if not 1 <= part <= parts:
        raise SystemExit("Use --shard 1/3")
    return [row for row in tests if names.index(row["name"]) % parts == part - 1]


def ended(command, seconds):
    """Its words and its exit code. Whoever runs out of time goes with everything it started: GODOT may be a script around Godot."""
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True) as one:
        try:
            out, _ = one.communicate(timeout=seconds)
        except BaseException as why:
            os.killpg(one.pid, signal.SIGKILL)
            out, _ = one.communicate()
            if not isinstance(why, subprocess.TimeoutExpired): raise
            return out, None
        return out, one.returncode


def run(godot, project, folder, row, seconds):
    # The place's own test, or one that every place may name.
    shared = Path(__file__).resolve().parent / "checks" / f"{row['name']}.gd"
    script = f"res://tests/{row['name']}.gd" if (folder / f"{row['name']}.gd").exists() or not shared.exists() else str(shared)
    command = [godot, "--headless", "--path", str(project), "--script", script,
               "--", *row.get("args", [])]
    out, code = ended(command, row.get("seconds", seconds))
    if code is None:
        return out, "ran out of time"
    if "ERROR:" in out:
        return out, "printed an error"
    if code:
        return out, f"left with {code}"
    if not re.search(row.get("passed", ""), out, re.M):
        return out, f"never said {row['passed']}"
    return out, None


def together(parts, checks, project=None):
    """All shards at once, each in a copy of its own. Their words come out one after the other. 1 if any of them failed."""
    command = [sys.executable, __file__, str(checks), *(["--project", str(project)] if project else [])]
    running = [subprocess.Popen([*command, "--shard", f"{i + 1}/{parts}"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
               for i in range(parts)]
    with concurrent.futures.ThreadPoolExecutor(parts) as pool:
        try:
            for said, _ in pool.map(lambda one: one.communicate(), running):
                print(said, end="", flush=True)
        except BaseException:
            for one in running: one.terminate()
            raise
    return int(any(one.returncode for one in running))


def towns(project):
    """Towns in the game's data that another state of tools/streets built: whoever tests one of those tests what no fresh clone gets."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    try: from tools.streets import stamp
    except ImportError: return []
    out = []
    for plan in sorted((project / "data").glob("*/town.json")):
        why = stamp.older(plan.parent)
        if why: print(f"{'FAIL' if 'other tools' in why else 'note'} data/{plan.parent.name} {why}. Build it again, then all that is made from it.", flush=True)
        if why and "other tools" in why: out.append(f"data/{plan.parent.name}")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("checks", type=Path)
    parser.add_argument("--project", type=Path, help="a built project to use in place of the one in the json")
    parser.add_argument("--shard", default="1/1")
    parser.add_argument("--only")
    parser.add_argument("--together", type=int, default=1, help="how many shards at once; each holds the whole place in memory")
    args = parser.parse_args()
    # Whoever ends this ends what it started, and no folder of its own stays behind.
    for name in (signal.SIGTERM, signal.SIGHUP): signal.signal(name, lambda which, _: sys.exit(128 + which))
    if args.together > 1 and not args.only and args.shard == "1/1":
        raise SystemExit(together(args.together, args.checks, args.project))
    spec = json.loads(args.checks.read_text())
    folder = args.checks.resolve().parent
    project = (args.project or folder / spec["project"]).resolve()
    rows = chosen(spec["tests"], args.shard, args.only)
    godot = os.environ.get("GODOT", "godot")
    failed = towns(project) if args.shard.startswith("1/") else []
    with tempfile.TemporaryDirectory(prefix="atum-check-") as work:
        copy = Path(work) / "game"
        # A clone where the disk can do that, so that gigabytes of scenery cost nothing.
        clone = ["cp", "-Rc" if sys.platform == "darwin" else "-R", str(project), str(copy)]
        subprocess.run(clone, check=True)
        shutil.copytree(folder, copy / "tests", dirs_exist_ok=True)
        settings = (copy / "project.godot").read_text()
        # Another name is another user:// folder, so a test can never touch a real trip.
        settings = re.sub(r"(?m)^(config/name|config/custom_user_dir_name|config/use_custom_user_dir)=.*\n", "", settings)
        settings = settings.replace("[application]\n", f'[application]\nconfig/name="{Path(work).name}"\n', 1)
        if Path(work).name not in settings:
            raise SystemExit("project.godot has no [application] section")
        (copy / "project.godot").write_text(settings)
        # Pictures and models load only after Godot has imported them.
        said, code = ended([godot, "--headless", "--path", str(copy), "--import"], 600)
        if code is None: raise SystemExit("The import ran out of time\n" + said[-6000:])
        for row in rows:
            began = time.time()
            out, why = run(godot, copy, folder, row, spec.get("seconds", 240))
            label = " ".join([row["name"], *row.get("args", [])])
            print(f"{'FAIL' if why else 'ok  '} {label} {time.time() - began:.0f} s" + (f": {why}" if why else ""), flush=True)
            if why:
                print(out[-6000:], flush=True)
                failed.append(label)
    user = Path.home() / ("Library/Application Support/Godot/app_userdata" if sys.platform == "darwin"
                          else ".local/share/godot/app_userdata") / Path(work).name
    if Path(work).name.startswith("atum-check-") and user.is_dir():
        shutil.rmtree(user)
    if failed:
        raise SystemExit("Failed: " + ", ".join(failed))
    print(f"{len(rows)} checks passed")


if __name__ == "__main__":
    main()
