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
ORIGINS = {"clear": set(), "silent": set()}


def check(ok, what):
    if not ok:
        faults.append(what)


def numbers(value, at=""):
    """Every number in a sheet with the names that lead to it."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from numbers(inner, f"{at}.{key}" if at else key)
    elif isinstance(value, (int, float)) and not isinstance(value, bool) or isinstance(value, list) and any(True for v in value for _ in numbers(v, "x")):
        yield at
    elif at in ("sound", "shot", "loop"):  # a recording says what it is, or what it stands in for
        yield at


def sourced(sheet, name):
    """Each number is named under `sources`, by itself or by the block it stands in."""
    names = [part.strip() for key in sheet["sources"] for part in key.split(",")]
    said = set(names)
    check(len(names) == len(said), f"{name}: two sources for {', '.join(sorted({n for n in names if names.count(n) > 1}))}")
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


def rights(model, source, name):
    """The credit is that of the very file, and somebody read what its maker says of where it comes from."""
    credit = source["credit"]
    if source.get("made"):  # in place of a listed model
        check("this repository" in credit and "file" not in source, f"{name}: made here, or not?")
        return
    check(re.fullmatch("[0-9a-f]{64}", source.get("sha256", "")), f"{name}: no hash")
    check(model.get("sha256") == source["sha256"], f"{name}: another file than the one listed")
    check(source["file"] == models["mirror"] + model["path"], f"{name}: another address than the one listed")
    # The page is that of the very file, the maker the one it was listed under, and the licence no other.
    told = re.fullmatch(r'"(.+)" \((https://sketchfab\.com/3d-models/\S+)\) by (.+?) \(https://sketchfab\.com/(\S+)\), '
                        r"CC BY 4\.0 \(http://creativecommons\.org/licenses/by/4\.0/\)\. Changed: .+", credit)
    check(told, f"{name}: the credit is not whole: title, page, maker, licence and what was changed")
    check(set(re.findall(r"licenses/([\w./-]+?)[).]*(?:\s|$)", credit)) <= {"by/4.0/", "by/4.0"}, f"{name}: the credit names another licence")
    if told:
        check(told[1] == model["title"], f"{name}: the credit has another title")
        check(told[2].split("/")[-1].split("-")[-1] == Path(model["path"]).stem == model["page"].split("/")[-1], f"{name}: the credit has another page")
        check(told[4].lower() == model["author"].lower(), f"{name}: the credit has another maker")
    # models.json says at its head what the words mean.
    origin, note = model.get("origin"), model.get("note", "")
    check(origin in ORIGINS, f"{name}: its origin is {origin or 'not looked at'}, so it must not be used")
    ORIGINS.get(origin, set()).add(name)
    check("Its maker" in note, f"{name}: no note of what its maker says")
    check(origin != "clear" or re.search(r"'[^']{4,}'", note), f"{name}: called clear without the maker's own words")


banks = json.loads((root / "assets/sounds/guns/sounds.json").read_text())["clips"]
rows, missing = [], []
rights(next(m for m in models["models"] if m["id"] == "bolt_300wm"), json.loads((root / "tools/weapons/chassis_rifle.json").read_text())["source"], "bolt_300wm")
for model in models["models"]:
    name = model["id"]
    if name in SPARE:
        continue
    plans = [recipes / f"{own}.json" for own in model.get("recipes", [name])]
    missing += [plan.stem for plan in plans if not plan.exists()]
    plans = [plan for plan in plans if plan.exists()]
    for plan in plans:
        recipe, name = json.loads(plan.read_text()), plan.stem
        source = recipe["source"]
        credit = source["credit"]
        rights(model, source, name)
        check(recipe["name"] not in ("", None) and len(recipe.get("about", "").split()) > 8, f"{name}: says nothing about its size")
        # A box says where; it must be one, lowest corner first.
        boxes = [b for node in recipe["nodes"].values() for b in node.get("loose", ())] + recipe.get("glass", {}).get("loose", [])
        boxes = [b for b in boxes if isinstance(b, dict)]
        check(all(all(l < h for l, h in zip(b["low"], b["high"])) for b in boxes), f"{name}: a box with its corners the wrong way round")
        if not (sheets / f"{name}.json").exists():
            check(False, f"{name}: no sheet")
            continue
        sheet = json.loads((sheets / f"{name}.json").read_text())
        check("Scope" not in recipe.get("nodes", {}) or "scope" in sheet, f"{name}: one looks through its scope as through a pipe, the sheet says no power")
        sourced(sheet, name)
        tracks(sheet, name)
        if "feed" in sheet:
            gun(sheet, name)
            check("Muzzle" in recipe["nodes"] and "Eye" in recipe["nodes"], f"{name}: no muzzle or no eye")
        check(sheet.get("sound") is None or sheet["sound"] in banks, f"{name}: no recording {sheet.get('sound')}")
        maker = re.match(r'"(.+?)"', credit)
        rows.append((model["role"], name, sheet["title"], credit, maker[1] if maker else ""))


def line(role, name, title, credit):
    link = re.search(r"https://sketchfab.com/3d-models/[^ )]+", credit)
    maker = re.search(r"\) by (.+?) \((https://sketchfab.com/[^)]+)\)", credit)
    by = f"[{re.match(chr(34) + '(.+)' + chr(34) + ' [(]', credit)[1].replace('|', '/')}]({link[0]}) by [{maker[1]}]({maker[2]})" if link and maker else credit
    return f"| {role} | `{name}` | {title} | {by} |"


if sys.argv[1:] == ["table"]:
    print("\n".join(line(*row[:4]) for row in rows))
    sys.exit()
listed = [row for row in (root / "tools/weapons/ROSTER.md").read_text().splitlines() if re.match(r"\| .+ \| `\w+` \| .+ \| .+ \|", row)]
check(listed == [line(*row[:4]) for row in rows], "ROSTER.md says something else. Paste the output of `table`")
told = {word: set(re.findall(r"`(\w+)`", "".join(re.findall(rf"^\| \*\*{word.title()}\..*", (root / "tools/weapons/ROSTER.md").read_text(), re.M)))) for word in ORIGINS}
check(told == ORIGINS, f"ROSTER.md has other origins than models.json: {' '.join(sorted(set().union(*(told[w] ^ ORIGINS[w] for w in ORIGINS))))}")
check(not missing, f"missing: {' '.join(missing)}")
known = {row[1] for row in rows}
for plan in recipes.glob("*.json"):
    check(plan.stem in known, f"{plan.stem}: a recipe for nothing in models.json")
for fault in faults:
    print("FAULT", fault)
if faults:
    sys.exit(1)
print(f"PASS weapon roster: {len(rows)} weapons with recipe, sheet and credit")
