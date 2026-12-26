"""A long road cut into stretches that a game draws one after another without a stop: python3 -m tools.landscape.onward PLAN.json OUT [COUNT]

Each stretch gets a folder OUT/ID with the plans of all the steps in README.md, filled in with the surveys and photographs that know this ground. Nothing is drawn by hand and nothing is
asked of anybody: a place in the list is enough. `sh rebuild.sh ID` of a place then makes it. addons/anka_world/onward/ plays them.

  line     what tools/streets/route.py wrote, from the first stretch on
  first    {"id", "box": the box of its map in degrees, "own": [x0, z0, x1, z1]}: the ground that the first stretch draws, in metres from the middle of that box. The next begins where the road
           leaves it
  names    ids for the stretches after the first, in their order
  long     metres of ground along the road that one stretch draws, 3840
  over     metres that each knows beyond its ends, so that wheels, traffic and plants never see an edge, 704
  beside   [on the sea's side or the right hand of one who drives from the first, on the other]: metres of ground beside the road, [1152, 1408]
  more     {"ID": {"west": 1152}}: ground that a stretch draws beyond that on a side, in steps of 64, for a landmark that stands off the road. Not on a side through which the road goes on
  models   height models for all of them, the best first, as in tools/measuring/ground.py. Sheets of the USGS at 10 metres are added for what these leave open
  style    {"ground": {}, "rules": {}, "roads": {}, "colour": {}, "growing": {}, "shore": {}, "houses": {}}: what goes into the plans of those tools for every stretch. A part that is missing is not planned
           "summers": 2 reads the yellow line out of so many summers of photographs, and not of the newest alone: trees that hide it in one may show it in the next, `older` in
           tools/streets/straighten.py. Each takes a minute or two to fetch. Give neighbours the same number, or they meet with a kink
  hills    {"day": "2024-05-03"}: hills beyond the ground of the stretches, tools/landscape/far.py, in the colours that Sentinel-2 saw on a day with a clear sky. They end 24 km from their
           middle, so wherever the road has come that far another sheet begins: far_ground.json, far_photo.json and far.json in that stretch's folder. The first stretch has its own
  water    height of still water
  build, game   where the steps leave their work and what the game reads, seen from OUT/ID: "../../../build/ID" and "../../../game/data/stretches/ID"
  each     {"ID": {"growing": {...}, ...}}: what differs in one stretch, laid over the style

Ends lie on lines of 64 metres, and the middles of all stretches whole times 192 metres apart. Sections of streets, pieces of ground and tiles of plants thus never overlap, and moving
from one to the next is adding a whole number of metres. North is up in all of them. Two flat pieces of a round earth fit exactly where the road crosses, and within a metre 1.5 km beside it.

OUT/../stretches.json lists what was cut, [{"id", "at": [x, z] of its middle seen from that of the first, "own": [x0, z0, x1, z1], "ends": sides through
which the road goes on, 0 west, 1 north, 2 east, 3 south, "on": a point of the road beyond each of these, "box"}]. Photographs and laser surveys are found at Microsoft's
Planetary Computer: NAIP and USGS 3DEP, both public domain. Outside the United States it cuts the road, but finds
no photograph and stops: another source of them has to be added first.
"""
import json
import math
import sys
import urllib.request
from pathlib import Path

import numpy as np

from tools.streets.build import merged
from tools.streets.town import Plane

SIDES = ("west", "north", "east", "south")
GRID = 64
# Middles lie this far apart, or some times as far: tiles of plants, 48 and 192 metres wide, then stay whole as well.
APART = 192
# Metres beyond an end to where a car that drives itself is sent. All of it lies within `over`.
ON = 500
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
NAIP = "https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"
POINTS = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/"
SPACE = "https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a"
# Hills reach so far from their middle, a whole number of their cells, and the picture a cell less.
REACH = 24064
BEYOND = 8000
LASER = "https://planetarycomputer.microsoft.com/api/sas/v1/token/usgslidareuwest/usgs-3dep-cogs"


def crossing(line, own, begin):
    """Where the line, from point `begin` on, first leaves the box: (index of the point before, share of the way to the next, side), or None. Sides: 0 west, 1 north, 2 east, 3 south."""
    x0, z0, x1, z1 = own
    for i in range(begin, len(line) - 1):
        (ax, az), (bx, bz) = line[i], line[i + 1]
        best = None
        for side, (a, b, at) in enumerate(((ax, bx, x0), (az, bz, z0), (ax, bx, x1), (az, bz, z1))):
            if (a - at) * (b - at) <= 0 and a != b and (b < a) == (side < 2):
                t = (at - a) / (b - a)
                if best is None or t < best[0]: best = (t, side)
        if best: return i, best[0], best[1]
    return None


def further(line, i, start, metres):
    """The point on a line some metres after `start`, which lies behind its point `i`."""
    rest = np.vstack([start, line[i + 1:]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(rest, axis=0).T))]
    return [round(float(np.interp(metres, s, rest[:, k])), 1) for k in (0, 1)]


def beyond(line, i, start, own):
    """Half a kilometre along a line from `start`, or as far as that gets into the ground `own`: a road may turn back over the end once more."""
    x0, z0, x1, z1 = own
    for metres in range(ON, 0, -20):
        x, z = further(line, i, start, metres)
        if x0 < x < x1 and z0 < z < z1: return [x, z]
    raise SystemExit(f"The road does not get into the next stretch at {[round(float(v)) for v in start]}")


def for_good(line, own, begin, long):
    """The last time that a line leaves the box before it stays outside for the length of a stretch, as crossing() tells it."""
    found = crossing(line, own, begin)
    x0, z0, x1, z1 = own
    while found:
        i, t, side = found
        start = line[i] + t * (line[i + 1] - line[i])
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([start, line[i + 1:]]), axis=0).T))][1:]
        back = np.flatnonzero((s < long) & (line[i + 1:, 0] > x0) & (line[i + 1:, 0] < x1) & (line[i + 1:, 1] > z0) & (line[i + 1:, 1] < z1))
        # The point after the end lies on its line now and then.
        if not len(back) or back[0] == 0 and len(back) == 1: return found
        more = crossing(line, own, i + 1 + int(back[-1]))
        if more is None or more == found: return found
        found = more
    return None


def onto(v, up): return int((math.ceil if up else math.floor)(v / GRID) * GRID)


def ahead(line, i, start, side, long, beside, before):
    """The box of the next stretch and the side through which the road leaves it, in the metres of the one before. It begins at the line that was crossed."""
    ends = []
    flow = {0: (-1, 0), 1: (0, -1), 2: (1, 0), 3: (0, 1)}
    rest = np.vstack([start, line[i + 1:]])
    far = np.hypot(*(rest - start).T)
    within = rest[: int(np.argmax(far > long * 3)) or len(rest)]
    for out in range(4):
        # Not back through the end by which it came.
        if out == (side + 2) % 4: continue
        fx, fz = flow[out]
        gone = (within - start) @ (fx, fz)
        there = np.flatnonzero(gone >= long)
        if len(there): ends.append((there[0], out))
    if not ends: return None
    last, out = min(ends)
    part = within[: last + 1]
    # The sea lies to the right of whoever goes south on a west coast. With a change of course it still does.
    fx, fz = flow[out]
    lows, highs = part.min(0), part.max(0)
    right, left = beside
    grow = {"x0": 0, "z0": 0, "x1": 0, "z1": 0}
    names = ("x0", "z0", "x1", "z1")
    for hand, wide in (((-fz, fx), right), ((fz, -fx), left)):
        edge = names[0 if hand[0] < 0 else 2] if hand[0] else names[1 if hand[1] < 0 else 3]
        grow[edge] = wide
    box = [onto(lows[0] - grow["x0"], False), onto(lows[1] - grow["z0"], False), onto(highs[0] + grow["x1"], True), onto(highs[1] + grow["z1"], True)]
    start_, end = (start[0] if out in (0, 2) else start[1]), None
    if out in (0, 2): end = start_ + (long if out == 2 else -long)
    else: end = start_ + (long if out == 3 else -long)
    box[out] = int(round(end / GRID) * GRID)
    box[(side + 2) % 4] = int(before[side])
    return box, out


def outer(own, came, leaves, over, others):
    """Where a road comes in through one side and leaves round a corner, the outer side of that bend lies right at the road, for `beside` counts across the way out. Its map reaches as far as
    beyond the end, since the middle of a map is where its metres begin. So all of that is drawn, but for the edge that something leans over and what `others` draw."""
    k = (leaves + 2) % 4
    if k == came: return own
    known, step = (abs(own[leaves]) + over - GRID) // GRID * GRID, GRID if k > 1 else -GRID
    out = list(own)
    while abs(out[k]) + GRID <= known:
        out[k] += step
        if any(min(out[2], o[2]) > max(out[0], o[0]) and min(out[3], o[3]) > max(out[1], o[1]) for o in others):
            out[k] -= step
            break
    return out


def cut(line, first, long, beside, names, more={}, over=704):
    """The stretches, and for each the line of the road in its own metres."""
    south, west, north, east = first["box"]
    plane = Plane((south + north) / 2, (west + east) / 2)
    out = [{"id": first["id"], "at": [0, 0], "own": list(first["own"]), "box": list(first["box"]), "ends": [], "on": []}]
    own, at, begin, planes, turns = first["own"], (0, 0), 0, [plane], []
    for name in names:
        here = np.array([plane.metres(*p) for p in line])
        inside = (here[:, 0] >= own[0]) & (here[:, 0] <= own[2]) & (here[:, 1] >= own[1]) & (here[:, 1] <= own[3])
        if len(out) == 1: begin = int(np.argmax(inside)) if inside.any() else 0
        left = for_good(here, own, begin, long)
        if left is None: break
        i, t, side = left
        start = here[i] + t * (here[i + 1] - here[i])
        found = ahead(here, i, start, side, long, beside, own)
        if found is None: break
        box, leaves = found
        for where, wide in more.get(name, {}).items():
            k = SIDES.index(where)
            if k in (leaves, (side + 2) % 4): raise SystemExit(f"The road goes on through the {where} of {name}. `more` cannot move that end")
            if wide < 0 or wide % GRID: raise SystemExit(f"{wide} metres more in the {where} of {name} are no steps of {GRID}")
            box[k] += int(wide) if k > 1 else -int(wide)
        # Whoever drives along it has ground everywhere, also where it goes over the end more than once.
        way = here[begin + 1:i + 1]
        lost = ~np.any([(way >= b[:2]).all(1) & (way <= b[2:]).all(1) for b in (np.array(own), np.array(box))], axis=0)
        if lost.any(): raise SystemExit(f"The road leaves the ground of {out[-1]['id']} at {line[begin + 1 + int(lost.argmax())]}. Make `beside` wider or `long` another length")
        middle = [round((box[k] + box[k + 2]) / 2 / APART) * APART for k in (0, 1)]
        # Its middle on the round earth, so that the road crosses at the same place in both.
        lon, lat = line[i][0] + t * (line[i + 1][0] - line[i][0]), line[i][1] + t * (line[i + 1][1] - line[i][1])
        x, z = start[0] - middle[0], start[1] - middle[1]
        new = Plane(lat + z / plane.north, lon)
        for _ in range(4): new = Plane(lat + z / new.north, lon - x / new.east)
        before = [v - middle[k % 2] for k, v in enumerate(own)]
        plane, at, begin = new, (at[0] + middle[0], at[1] + middle[1]), i
        own = [v - middle[k % 2] for k, v in enumerate(box)]
        turns.append((len(out), (side + 2) % 4, leaves))
        planes.append(plane)
        # Half a kilometre on, each way: where whoever drives by itself is going, and so comes over the end.
        out[-1]["ends"].append(side)
        out[-1]["on"].append(beyond(here, i, start, box))
        there = np.array([plane.metres(*p) for p in line])
        entry = np.array(plane.metres(lon, lat))
        out.append({"id": name, "at": [int(v) for v in at], "own": [int(v) for v in own], "ends": [(side + 2) % 4], "on": [beyond(there[::-1], len(line) - 2 - i, entry, before)], "box": None})
    # Not before all have theirs: a road may come back along itself, and whoever crosses the ground first keeps it.
    for n, came, leaves_ in turns:
        others = [[v + m["at"][k % 2] - out[n]["at"][k % 2] for k, v in enumerate(m["own"])] for m in out if m is not out[n]]
        out[n]["own"] = [int(v) for v in outer(out[n]["own"], came, leaves_, over, others)]
    # Two that own one ground would both draw it, with all that grows there.
    edges = [[v + m["at"][k % 2] for k, v in enumerate(m["own"])] for m in out]
    for k, a in enumerate(edges):
        for l, b in enumerate(edges[:k]):
            if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]):
                raise SystemExit(f"{out[l]['id']} and {out[k]['id']} would draw the same ground. Give them less of it with `more` or `beside`, or make `long` another length")
    if len(out) > 1:
        # The last goes on as well, one day. Until then its road ends short of there.
        left = for_good(there, own, begin, long)
        out[-1]["ends"].append(leaves)
        out[-1]["on"].append(further(there, left[0], there[left[0]] + left[1] * (there[left[0] + 1] - there[left[0]]), ON) if left else out[-1]["on"][0])
    return out, planes


def sheets(collection, box, day=None, server=STAC):
    south, west, north, east = box
    found, body = [], {"collections": [collection], "bbox": [west, south, east, north], "limit": 250, **({"datetime": f"{day}T00:00:00Z/{day}T23:59:59Z"} if day else {})}
    request = urllib.request.Request(server, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "Atum World map tool"})
    with urllib.request.urlopen(request, timeout=90) as answer: found = json.load(answer)["features"]
    return found


def part(sheet, box):
    """What a sheet knows of the box, in degrees: inside its outline, which may lie aslant, or where the server names none within its bounds."""
    from shapely import make_valid
    from shapely.geometry import box as square, shape
    south, west, north, east = box
    if sheet.get("geometry"): return make_valid(shape(sheet["geometry"])).intersection(square(west, south, east, north))
    w, s, e, n = sheet["bbox"][:2] + sheet["bbox"][-2:] if len(sheet["bbox"]) == 4 else (sheet["bbox"][0], sheet["bbox"][1], sheet["bbox"][3], sheet["bbox"][4])
    return square(w, s, e, n).intersection(square(west, south, east, north))


def covers(box, *sheets):
    """Square degrees of the box that all of them know together. Sheets overlap."""
    from shapely import union_all
    return union_all([part(one, box) for one in sheets]).area


def photographs(box, ask=sheets, summers=1):
    """The newest summers of NAIP that know this box, [(photographs, their days)], in each those that show most of it first. An older one only if it shows as much as the newest."""
    years, whole = {}, (box[2] - box[0]) * (box[3] - box[1])
    for f in ask("naip", box):
        if covers(box, f) > 0: years.setdefault(f["properties"]["datetime"][:4], []).append(f)
    shows = {y: min(covers(box, *found) / whole, 1) for y, found in years.items()}
    order = sorted(years, reverse=True)
    out = []
    for y in [y for y in order if shows[y] > shows[order[0]] - 0.01][:summers]:
        found = sorted(years[y], key=lambda f: (-covers(box, f), f["id"]))
        out.append(([f["assets"]["image"]["href"].split("?")[0] for f in found], sorted({f["properties"]["datetime"][:10] for f in found})))
    return out


def plants(box, ask=sheets):
    """How high plants stand, by the newest laser first: addresses, names of the surveys, names of the sheets."""
    found = [f for f in ask("3dep-lidar-hag", box) if covers(box, f) > 0]
    when = lambda f: f["properties"].get("end_datetime") or f["properties"].get("datetime") or ""
    found.sort(key=lambda f: (when(f), covers(box, f), f["id"]), reverse=True)
    return ["sign:" + f["assets"]["data"]["href"].split("?")[0] for f in found], list(dict.fromkeys(f["id"].split("-hag")[0] for f in found)), [f["id"] for f in found]


def coarse(box):
    """Sheets of the USGS at a third of an arc second, a degree wide, named by their north-western corner. None outside the United States without Alaska."""
    south, west, north, east = box
    if south < 17 or north > 50 or west < -161 or east > -64: return []
    out = []
    for lat in range(math.floor(south) + 1, math.floor(north) + 2):
        for lon in range(math.floor(west), math.floor(east) + 1):
            name = f"n{lat:02d}w{-lon:03d}"
            out.append(f"/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{name}/USGS_13_{name}.tif")
    return out


def plans(one, plane, line, plan, ask=sheets):
    """Every plan of one stretch, by the name of its file."""
    over, water = plan.get("over", 704), plan["water"]
    build, game = (plan.get(k, usual).replace("ID", one["id"]) for k, usual in (("build", "../../../build/ID"), ("game", "../../../game/data/stretches/ID")))
    x0, z0, x1, z1 = one["own"]
    here = np.array([plane.metres(*p) for p in line])
    # The ground beyond is needed where the road goes on, and beside it only as far as something leans over the edge. The middle of the map is where its metres begin, so it is as wide on
    # either side.
    far = [abs(v) + (over if k in one["ends"] else GRID) for k, v in enumerate((x0, z0, x1, z1))]
    bx, bz = max(far[0], far[2]), max(far[1], far[3])
    ax, az = -bx, -bz
    box = [round(float(v), 9) for v in (plane.lat - bz / plane.north, plane.lon + ax / plane.east, plane.lat - az / plane.north, plane.lon + bx / plane.east)]
    one["box"] = box
    frame = {"at": [plane.lon, plane.lat], "is": [0, 0], "metres": [plane.east, plane.north]}
    grid = {"at": [ax, az], "step": 2, "size": [(bx - ax) // 2 + 1, (bz - az) // 2 + 1]}
    area = {"at": [ax, az], "size": [bx - ax, bz - az]}
    style = merged(plan.get("style", {}), plan.get("each", {}).get(one["id"], {}))
    if moved := style.get("ground", {}).get("moved"):
        # Only what was moved in this stretch, or so near that its slope reaches in.
        from shapely.geometry import LineString, box as square
        near = lambda one: LineString([plane.metres(*p[:2]) for p in one["line"]]).distance(square(ax, az, bx, bz)) <= one.get("reach", 200)
        if here_ := [one for one in moved if near(one)]: style["ground"] = {**style["ground"], "moved": here_}
        else: style["ground"] = {k: v for k, v in style["ground"].items() if k != "moved"}
    summers = photographs(box, ask, style.get("summers", 1))
    laser, surveys, sheet = plants(box, ask)
    # The surface as each of those sheets saw it, in the same order. With one of another survey a tree that is new would pass for rock, so it is all or none.
    twin = {f["id"]: "sign:" + f["assets"]["data"]["href"].split("?")[0] for f in ask("3dep-lidar-dsm", box)} if laser else {}
    tops = [twin.get(i.replace("-hag", "-dsm")) for i in sheet]
    if not all(tops): tops = []
    if not summers: raise SystemExit(f"{one['id']}: no photograph knows it")
    near = here[(here > (ax, az)).all(1) & (here < (bx, bz)).all(1)]
    low, high = np.floor((near.min(0) - 60) / 20) * 20, np.ceil((near.max(0) + 60) / 20) * 20
    low, high = np.maximum(low, (ax, az)).tolist(), np.minimum(high, (bx, bz)).tolist()
    naip = [{"about": f"NAIP, {' and '.join(days)}, United States Department of Agriculture, public domain, from Microsoft's Planetary Computer", "photo": photo, "sign": NAIP, "frame": frame,
             # Off a coast there are squares of sea that nobody photographs.
             **({"sea": {"heights": "map/heights.npz", "water": water}} if "shore" in style else {})} for photo, days in summers]
    fine = {"area": {"at": low, "size": [high[0] - low[0], high[1] - low[1]]}, "step": 0.4, "bands": [1, 2, 3]}
    older = {f"aerial_fine_{days[0][:4]}": one for one, (_, days) in zip(naip[1:], summers[1:])}
    out = {
        "ground.json": merged({"model": plan.get("models", []) + coarse(box), "frame": frame, "grid": grid}, style.get("ground", {})),
        "aerial.json": {**naip[0], "area": area, "step": 1, "bands": [1, 2, 3, 4]},
        "aerial_fine.json": {**naip[0], **fine},
        **{name + ".json": {**one, **fine} for name, one in older.items()},
        "map/rules.json": {**style.get("rules", {}), **({"above": f"../{build}/growth.npz"} if laser and "growing" in style else {})},
        "roads.json": merged({"map": "map", "photo": build + "/aerial.png", "area": {"at": area["at"]}, "step": 1, "houses": {"clear": 1.0, "most": 8}, "paint": {"photo": build + "/aerial_fine.png", "area": {"at": low}, "step": 0.4, "roads": ["primary"], **({"older": [f"{build}/{name}.png" for name in older]} if older else {})}}, style.get("roads", {})),
        "colour.json": merged({"photo": build + "/aerial.png", "area": {"at": area["at"]}, "step": 1, "map": "map", "water": water, **({"high": build + "/growth.npz"} if laser and "growing" in style and "shade" in style.get("colour", {}) else {})}, style.get("colour", {})),
    }
    out["crossings.json"] = merged({"map": "map", "changes": "map/changes.json", "heights": "map/heights.npz", "roads": ["primary"], **({"above": build + "/growth.npz"} if laser else {})}, style.get("crossings", {}))
    if laser and "growing" in style:
        out["growth.json"] = {"about": f"How high plants and houses stand on the ground: USGS 3DEP, {', '.join(sorted(surveys))}, public domain, worked out by Microsoft's Planetary Computer",
                              "model": laser, "sign": LASER, "frame": frame, "grid": grid, "fit": False, "else": 0}
        if tops: out["tops.json"] = {"about": f"The highest that lasers saw, plants, roofs and rock alike, for tools/landscape/crags.py: USGS 3DEP, {', '.join(sorted(surveys))}, public domain, worked out by Microsoft's Planetary Computer",
                                     "model": tops, "sign": LASER, "frame": frame, "grid": grid, "fit": False, "else": 9999}
        out["growing.json"] = merged({"high": build + "/growth.npz", "colour": game + "/ground.webp", "area": {"at": area["at"]}, "pixel": 1, "map": "map", "water": water}, style["growing"])
    # Without a survey of the plants nobody knows a dark wood from a shadow.
    elif "shade" in out["colour.json"]: del out["colour.json"]["shade"]
    # The same surveys as points, the newest first, which tell a gable from a flat roof.
    if laser and "houses" in style:
        out["houses.json"] = merged({"map": "map", "town": game + "/town", "surveys": [POINTS + name for name in surveys], "points": build + "/houses.npz",
                                     "photo": {"file": build + "/aerial_fine.png", "area": {"at": low}, "step": 0.4}}, style["houses"])
    if "shore" in style: out["shore.json"] = merged({"town": game + "/town", "level": water}, style["shore"])
    return out


def with_hills(made):
    """The ids of those that bring a sheet of hills, beside the first, which has its own: whichever has ground that the last sheet does not reach, and where the road ends for now the last one,
    if there are less than BEYOND metres of hills left behind it."""
    def left(one, sheet):
        by = [a - b for a, b in zip(one["at"], sheet["at"])]
        return REACH - GRID - max(abs(v + by[k % 2]) for k, v in enumerate(one["own"]))
    sheets_ = [made[0]]
    for one in made[1:]:
        if left(one, sheets_[-1]) < (BEYOND if one is made[-1] else 0): sheets_.append(one)
    return [one["id"] for one in sheets_[1:]]


def hills(one, plane, plan, ask=sheets):
    build, game = (plan.get(k, usual).replace("ID", one["id"]) for k, usual in (("build", "../../../build/ID"), ("game", "../../../game/data/stretches/ID")))
    inner, day = REACH - GRID, plan["hills"]["day"]
    box = [plane.lat - REACH / plane.north, plane.lon - REACH / plane.east, plane.lat + REACH / plane.north, plane.lon + REACH / plane.east]
    frame = {"at": [plane.lon, plane.lat], "is": [0, 0], "metres": [plane.east, plane.north]}
    found = sorted((f for f in ask("sentinel-2-l2a", box, day) if covers(box, f) > 0), key=lambda f: (-covers(box, f), f["id"]))
    if not found: raise SystemExit(f"{one['id']}: Sentinel-2 took no picture of its hills on {day}")
    photo = {"about": f"Sentinel-2, {day}, contains modified Copernicus Sentinel data {day[:4]}", "photo": [f["assets"]["visual"]["href"].split("?")[0] for f in found], "sign": SPACE,
             "frame": frame, "area": {"at": [-inner, -inner], "size": [2 * inner, 2 * inner]}, "step": 20, "bands": [1, 2, 3]}
    # The ground that is walked on, whose colours are the measure for the satellite's.
    south, west, north, east = one["box"]
    ax, az = round((west - plane.lon) * plane.east), round((plane.lat - north) * plane.north)
    return {
        "far_ground.json": {"about": "Hills out to 24 km, USGS 3DEP 1/3 arc second, public domain", "model": coarse(box), "frame": frame,
                            "grid": {"at": [-REACH, -REACH], "step": GRID, "size": [2 * REACH // GRID + 1] * 2}, "else": -30},
        "far_photo.json": photo,
        "far.json": {"heights": build + "/far_ground.npz", "photo": build + "/far.png", "area": {"at": photo["area"]["at"]}, "step": photo["step"],
                     "near": {"picture": game + "/ground.webp", "area": [ax, az, -2 * ax, -2 * az]}},
    }


def onward(plan, out, count=None, ask=sheets):
    names, more = plan["names"][:count], plan.get("more", {})
    if lost := set(more) - set(plan["names"]): raise SystemExit(f"`more` names {', '.join(sorted(lost))}, which is no stretch after the first")
    made, planes = cut([tuple(p) for p in plan["line"]], plan["first"], plan.get("long", 3840), plan.get("beside", [1152, 1408]), names, {k: v for k, v in more.items() if k in names}, plan.get("over", 704))
    far = with_hills(made) if "hills" in plan else []
    for one, plane in zip(made[1:], planes[1:]):
        folder = out / one["id"]
        files = plans(one, plane, plan["line"], plan, ask)
        if one["id"] in far: files.update(hills(one, plane, plan, ask))
        # Left from an earlier run it would be the surface of another survey.
        for name in ("tops.json", "far_ground.json", "far_photo.json", "far.json"):
            if name not in files: (folder / name).unlink(missing_ok=True)
        for name, what in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(json.dumps(what, ensure_ascii=False, indent=1) + "\n")
    return made


if __name__ == "__main__":
    if not 3 <= len(sys.argv) <= 4: raise SystemExit(__doc__)
    home, out = Path(sys.argv[1]).parent, Path(sys.argv[2])
    plan = json.loads(Path(sys.argv[1]).read_text())
    plan["line"] = json.loads((home / plan["line"]).read_text())["line"]
    made = onward(plan, out, int(sys.argv[3]) if len(sys.argv) > 3 else None)
    out.parent.mkdir(parents=True, exist_ok=True)
    (out.parent / "stretches.json").write_text(json.dumps(made, indent=1) + "\n")
    for one in made: print(one["id"], one["at"], one["own"], one["box"])
