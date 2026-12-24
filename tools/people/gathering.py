"""Makes a day at a place of what an aerial photograph shows of one: who sits, stands and lies where, and with what.

    python3 -m tools.people.gathering plan.json gathering.json

The photograph says where, how many, how large, of what colour and who stands. It does not say what a small dark spot is, nor who somebody is. That the plan
settles by shares and a seed, and it says so:
  marks   the file of tools/measuring/scattered.py, and `line`, the plan they were measured by. Or the marks themselves, and the points of the line with `from` and `zero` as there
  looks   [x, z], where most look: the sea, a stage
  sun     [x, z], towards the sun at midday, where a parasol leans and away from which its shade lies
  sitters, standers   folders under assets/people. Those in `standers` who can talk do so in pairs
  low     what a small thing with a small shadow is, as shares: {"sitter": 0.4, "chair": 0.1, "box": 0.1, "towel": 0.2, "nothing": 0.2}
  cloths  colours for what the photograph shows too small to tell
  sand    what share of light the ground gives back, as in scattered.py. Something smaller than two pixels is mixed with it, and gets unmixed
  colours [{"near": [s, off], "colours": ["2f6fb0", ...]}, ...], what one can see and the tool cannot: the panels of a parasol
  seed    another number is another day
  people, things   more of them, as gathering.gd wants them

The same plan always makes the same day. gathering.gd puts it into a game.
"""
import json
import math
import random
import sys
from pathlib import Path

from tools.measuring.along import line_of, places
from tools.measuring.scattered import light, srgb

ALONE = {"stand": 3, "look": 2, "look2": 2, "picture": 1}
TALKING = {"talk": 3, "listen": 3, "stand": 1}
SITTING = {"sit": 3, "rest": 3, "look": 2, "ease": 2}
CHATTING = {"sit": 1, "rest": 1, "talk": 2, "look": 1}


def heading(way): return math.atan2(-way[0], -way[1])


def unmixed(colour, size, sand):
    """What is as small as a pixel is seen half as sand. The dye is what remains without it."""
    share = min(1.0, 0.35 + 0.3 * min(size))
    return srgb([min(0.9, max(0.02, (float(c) - g) / share + g)) for c, g in zip(light([int(colour[i:i + 2], 16) for i in (1, 3, 5)]), sand)])[1:]


def day(plan, here):
    marks = json.loads((here / plan["marks"]).read_text()) if isinstance(plan["marks"], str) else plan["marks"]
    # The same line as the marks were measured on, with its beginning and its direction.
    own, beside = plan, here
    if isinstance(plan["line"], str):
        own, beside = json.loads((here / plan["line"]).read_text()), (here / plan["line"]).parent
        # A file of nothing but points.
        if isinstance(own, list): own = {"line": own}
    line = line_of(own, beside)
    dice = random.Random(plan.get("seed", 1))
    looks, sun, sand = heading(plan["looks"]), plan["sun"], plan["sand"]
    far = math.hypot(*sun)
    sun = [v / far for v in sun]
    people, things, last = [], [], []

    def who(shelf):
        """Whoever was not seen for longest, so that no twins sit side by side."""
        fresh = [one for one in shelf if one not in last[-(len(shelf) - 2):]] or shelf
        last.append(dice.choice(fresh))
        return last[-1]

    def cloth(): return dice.choice(plan["cloths"])

    party = 0

    def add(kind, at, yaw, since, **more):
        kind.append({"at": [round(at[0], 2), round(at[1], 2)], "yaw": round((yaw + math.pi) % math.tau - math.pi, 3), "from": since, "party": party} | more)

    def seat(at, yaw, since, habits, taken=True):
        add(things, at, yaw, since, what="chair", colours=[cloth()])
        if taken: add(people, at, yaw, since, who=who(plan["sitters"]), habits=habits)

    placed = places(line, marks)
    for known in plan.get("colours", []):
        near = [row for mark, row in zip(marks, placed) if row["kind"] == "parasol" and math.dist(known["near"], [mark["s"], mark["off"]]) < 1.0]
        if not near: raise SystemExit(f"No parasol at {known['near']} to colour")
        near[0]["panels"] = known["colours"]
    shades = [row for row in placed if row["kind"] == "parasol"]
    alone = []
    for row in placed:
        at, since = row["at"], round(dice.random(), 2)
        party += 1
        dye = [unmixed(row["colour"], row["size"], sand)] if "colour" in row and "size" in row else [cloth()]
        # What lies at the foot of a parasol belongs to whoever sits there.
        if row["kind"] in ("low", "towel") and any(math.dist(at, one["at"]) < 1.3 for one in shades): continue
        if row["kind"] == "parasol":
            across = max(1.7, row["size"][0])
            dye = row.get("panels") or (dye + ["f0ede4"] if dice.random() < 0.35 else dye)
            add(things, at, heading(sun) + dice.uniform(-0.4, 0.4), since, what="parasol", across=round(across, 2), lean=round(dice.uniform(0.05, 0.25), 2), colours=dye)
            # In its shade, away from the sun, side by side and looking the way everybody looks.
            n = dice.choice([1, 2, 2]) if across < 2.6 else dice.choice([2, 3])
            for i in range(n):
                aside = (i - (n - 1) / 2) * 0.85 + (0.35 if n == 1 else 0)
                out = 0.42 + dice.uniform(0, 0.12)
                spot = [at[0] - sun[0] * out + math.cos(looks) * aside, at[1] - sun[1] * out - math.sin(looks) * aside]
                seat(spot, looks + dice.uniform(-0.18, 0.18) + 0.12 * aside, since, CHATTING if n > 1 else SITTING, dice.random() < 0.8)
            if dice.random() < 0.3:
                side = dice.choice([-1, 1]) * (n * 0.43 + 0.45)
                add(things, [at[0] - sun[0] * 0.5 + math.cos(looks) * side, at[1] - sun[1] * 0.5 - math.sin(looks) * side], looks + dice.uniform(-0.5, 0.5), since, what="box", colours=[cloth()])
        elif row["kind"] == "board":
            add(things, at, row["yaw"], since, what="board", long=round(min(3.0, max(1.8, row["size"][0])), 2), wide=0.55, colours=dye + ([cloth()] if dice.random() < 0.5 else []))
        elif row["kind"] == "towel":
            long, wide = min(2.4, max(1.5, row["size"][0])), min(2.0, max(0.75, row["size"][1]))
            plain = dice.random() < 0.6
            add(things, at, row["yaw"], since, what="towel", long=round(long, 2), wide=round(wide, 2), colours=dye if plain else (dye + ["efe9dc"]) * 3 + dye)
        elif row["kind"] == "stands": alone.append((at, since))
        else:
            what = dice.choices(list(plan["low"]), list(plan["low"].values()))[0]
            # Not all look the same way: some face the sun, some each other.
            turn = looks + dice.gauss(0, 0.45)
            if what in ("sitter", "chair"): seat(at, turn, since, SITTING, what == "sitter")
            elif what == "box": add(things, at, turn, since, what="box", colours=dye)
            elif what == "towel": add(things, at, row["yaw"], since, what="towel", long=1.6, wide=0.8, colours=dye)
    while alone:
        at, since = alone.pop(0)
        party += 1
        near = min(alone, key=lambda other: math.dist(at, other[0]), default=None)
        if near and math.dist(at, near[0]) < 2.5 and plan.get("talkers"):
            alone.remove(near)
            for me, you in ((at, near[0]), (near[0], at)):
                add(people, me, heading([you[0] - me[0], you[1] - me[1]]), since, who=who(plan["talkers"]), habits=TALKING)
        else: add(people, at, looks + dice.gauss(0, 0.7), since, who=who(plan["standers"]), habits=ALONE)
    out = {"about": plan.get("about", ""), "people": people + plan.get("people", []), "things": things + plan.get("things", [])}
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    source = Path(sys.argv[1])
    made = day(json.loads(source.read_text()), source.parent)
    row = lambda one: json.dumps(one, separators=(", ", ": "))
    Path(sys.argv[2]).write_text("{\n" + f'"about": {json.dumps(made["about"])},\n' + ",\n".join(f'"{k}": [\n' + ",\n".join(map(row, made[k])) + "\n]" for k in ("people", "things")) + "\n}\n")
    kinds = [one["what"] for one in made["things"]]
    print(len(made["people"]), "people,", ", ".join(f"{kinds.count(k)} {k}" for k in sorted(set(kinds))))
