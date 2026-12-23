"""Every weapon of the roster has a recipe that credits its maker and a sheet the engine can use. Needs no model and no package.

    python3 tests/weapon_roster.py          checks, and says which roles are still open
    python3 tests/weapon_roster.py table    the roster as a table for tools/weapons/ROSTER.md
"""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
recipes, sheets = root / "tools/weapons/recipes", root / "addons/anka_world/weapons/sheets"
models = json.loads((root / "tools/weapons/models.json").read_text())
SPARE = {"carbine2", "ak2"}
NODES = {"Body", "Bolt", "Slide", "Pump", "Lever", "Cylinder", "Hammer", "Barrels", "Magazine", "Trigger", "Selector"}
faults = []


def check(ok, what):
    if not ok:
        faults.append(what)


def numbers(value, at=""):
    """Every number in a sheet with the names that lead to it."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from numbers(inner, f"{at}.{key}" if at else key)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield at


def sourced(sheet, name):
    """Each number is named under `sources`, by itself or by the block it stands in."""
    said = {part.strip() for key in sheet["sources"] for part in key.split(",")}
    for path in numbers({k: v for k, v in sheet.items() if k != "sources"}):
        pieces = path.split(".")
        check(any(".".join(pieces[:n]) in said for n in range(1, len(pieces) + 1)), f"{name}: no source for {path}")
    check(all(str(v).strip() for v in sheet["sources"].values()), f"{name}: an empty source")


def gun(sheet, name):
    load, feed, body = (sheet.get(k, {}) for k in ("load", "feed", "body"))
    if "throw" not in sheet:
        for key in ("mass", "speed", "bc", "drag", "powder"):
            check(key in load, f"{name}: load.{key} is missing")
        check(load.get("drag") in ("G1", "G7"), f"{name}: load.drag")
        energy = .5 * load.get("mass", 0) * load.get("pellets", 1) * load.get("speed", 0) ** 2
        check(1 <= energy <= 20000, f"{name}: {energy:.0f} J leave the muzzle")
    for key in ("rounds", "bolt_time", "reload_time"):
        check(feed.get(key, 0) > 0, f"{name}: feed.{key} is missing")
    check(all(m == int(m) and m >= 0 for m in feed.get("modes", [1])), f"{name}: feed.modes")
    check(not (feed.get("chambers") and feed.get("tube")), f"{name}: chambers and tube")
    check(0.05 < body.get("length", 0) < 2 and 0.1 < body.get("mass", 0) < 40, f"{name}: body")
    check("sound" in sheet, f"{name}: no sound")
    select = sheet.get("moves", {}).get("select")
    check(select is None or len(select) == len(feed.get("modes", [1])), f"{name}: a place of the selector for each mode")


def tracks(sheet, name):
    for part, rows in sheet.get("moves", {}).get("parts", {}).items():
        for track in rows:
            check(track.get("on") in ("bolt", "reload", "trigger", "open", "shots", "barrels", "empty", "mode"), f"{name}: {part} follows nothing")
            check(track.get("on") not in ("bolt", "reload", "empty") or "out" in track, f"{name}: {part} does not say when")


banks = json.loads((root / "assets/sounds/guns/sounds.json").read_text())["clips"]
rows, missing = [], []
for model in models["models"]:
    name = model["id"]
    if name in SPARE:
        continue
    plans = [recipes / f"{name}.json"] if (recipes / f"{name}.json").exists() else sorted(recipes.glob(f"{name}_*.json"))
    if not plans:
        missing.append(name)
        continue
    for plan in plans:
        recipe, name = json.loads(plan.read_text()), plan.stem
        source = recipe["source"]
        credit = source["credit"]
        if source.get("made"):  # in place of a listed model
            check("this repository" in credit and "file" not in source, f"{name}: made here, or not?")
        else:
            check(re.fullmatch("[0-9a-f]{64}", source.get("sha256", "")), f"{name}: no hash")
            check(model.get("sha256", source["sha256"]) == source["sha256"], f"{name}: another file than the one listed")
            check(source["file"] == models["mirror"] + model["path"], f"{name}: another address than the one listed")
            check("https://sketchfab.com/" in credit and "creativecommons.org/licenses/by/4.0" in credit and "Changed:" in credit,
                  f"{name}: the credit lacks page, licence or what was changed")
        check(recipe["name"] not in ("", None) and recipe.get("about"), f"{name}: says nothing about its size")
        # A box says where; it must be one, lowest corner first.
        boxes = [b for node in recipe["nodes"].values() for b in node.get("loose", ())] + recipe.get("glass", {}).get("loose", [])
        boxes = [b for b in boxes if isinstance(b, dict)]
        check(all(all(l < h for l, h in zip(b["low"], b["high"])) for b in boxes), f"{name}: a box with its corners the wrong way round")
        if not (sheets / f"{name}.json").exists():
            check(False, f"{name}: no sheet")
            continue
        sheet = json.loads((sheets / f"{name}.json").read_text())
        sourced(sheet, name)
        tracks(sheet, name)
        if "feed" in sheet:
            gun(sheet, name)
            check("Muzzle" in recipe["nodes"] and "Eye" in recipe["nodes"], f"{name}: no muzzle or no eye")
        check(sheet.get("sound") is None or sheet["sound"] in banks, f"{name}: no recording {sheet.get('sound')}")
        maker = re.match(r'"(.+?)"', credit)
        rows.append((model["role"], name, sheet["title"], credit, maker[1] if maker else ""))


def model_name(credit):
    return re.match(r'"(.+?)" \(', credit)[1].replace("|", "/")


if sys.argv[1:] == ["table"]:
    for role, name, title, credit, _ in rows:
        link = re.search(r"https://sketchfab.com/3d-models/[^ )]+", credit)
        maker = re.search(r"\) by (.+?) \((https://sketchfab.com/[^)]+)\)", credit)
        by = f"[{model_name(credit)}]({link[0]}) by [{maker[1]}]({maker[2]})" if link and maker else credit
        print(f"| {role} | `{name}` | {title} | {by} |")
    sys.exit()
listed = (root / "tools/weapons/ROSTER.md").read_text()
for role, name, title, credit, _ in rows:
    check(f"| {role} | `{name}` | {title} |" in listed, f"{name}: ROSTER.md says something else. Paste the output of `table`")
for fault in faults:
    print("FAULT", fault)
if faults:
    sys.exit(1)
print(f"PASS weapon roster: {len(rows)} weapons with recipe, sheet and credit" + (f", {len(missing)} still open: {' '.join(missing)}" if missing else ""))
