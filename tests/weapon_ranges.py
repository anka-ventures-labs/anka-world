"""Sends every built weapon through its range without drawing: guns fire and reload, hand weapons swing, grenades and rockets go off. Guns
then shoot steel on the range one plays on, tools/weapons/range.gd, held, aimed and dialled as a player would.

    GODOT=/path/to/godot python3 tests/weapon_ranges.py OUT          OUT is where tools/weapons/build.py put the models
    GODOT=/path/to/godot python3 tests/weapon_ranges.py OUT ak dao   only these

A minute for all. Not part of run.sh, since the models are not in the repository. The heads of the *_range.gd scripts say how to
film one."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEETS = "addons/anka_world/weapons/sheets"


def run(name, *args):
    try:  # a script error leaves Godot running, so say which one it was
        done = subprocess.run([os.environ.get("GODOT", "godot"), "--headless", "--path", ROOT, "--audio-driver", "Dummy", *args],
                              capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired as late:
        said = ((late.stdout or b"") + (late.stderr or b"")).decode(errors="replace").splitlines()
        return f"FAULT {name}: it did not finish. {next((line for line in said if 'ERROR:' in line), '')}"
    said = done.stdout + done.stderr
    wrong = [line for line in said.splitlines() if "ERROR:" in line]
    if done.returncode or wrong or "RANGE OK" not in said:
        return f"FAULT {name}: {wrong[0] if wrong else 'it did not finish'}"


def shoot(out, name):
    sheet = json.loads((ROOT / SHEETS / f"{name}.json").read_text())
    kind = "thrown" if "throw" in sheet else "weapons" if "feed" in sheet else "blades"
    fault = run(name, "--fixed-fps", "30", "--script", f"tests/anka_{kind}_range.gd", "--", out / f"{name}.gltf", f"res://{SHEETS}/{name}.json",
                *([] if kind == "blades" else [sheet.get("sound", "shot_556")]))
    if not fault and "bc" in sheet.get("load", {}):
        fault = run(name, "--fixed-fps", "60", "--script", "tools/weapons/range.gd", "--", out, name, "--film")
    return fault


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve()
    names = sys.argv[2:] or ["bolt_300wm", *sorted(p.stem for p in (ROOT / "tools/weapons/recipes").glob("*.json"))]
    with ThreadPoolExecutor(3) as pool:
        faults = [fault for fault in pool.map(lambda name: shoot(out, name), names) if fault]
    if {"bolt_300wm", "ak"} <= set(names):  # the keys and the mouse, once
        fault = run("keys", "--fixed-fps", "60", "--script", "tests/anka_range_keys.gd", "--", out, "bolt_300wm")
        faults += [fault] if fault else []
    print("\n".join(faults) or f"PASS weapon ranges: {len(names)} weapons fired, swung or thrown")
    sys.exit(bool(faults))
