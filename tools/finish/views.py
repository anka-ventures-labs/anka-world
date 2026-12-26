"""Fixed street views of a town, chosen by rules, so that every place is judged by the same kinds of picture.

    python3 -m tools.finish.views TOWN VIEWS.json

From the wheel on the largest street with houses, from its pavement, at a house front, down at the kerb, in a narrow street, at a corner:
by day, at dusk, at night and in rain. The same town gives the same views. Edit them once somebody has stood there.
"""
import json
import sys
from pathlib import Path

import numpy as np

from .land import CODE, Land, points, walk

DAY, DUSK, NIGHT = 9.5, 18.1, 20.0


def ahead(land, at, way, most=60.0):
    """Metres free of houses along a ray."""
    s = np.arange(0.5, most, 0.5)
    hit = np.flatnonzero(np.isin(land.at(at[0] + way[0] * s, at[1] + way[1] * s), [CODE["house"], 0]))
    return float(s[hit[0]]) if len(hit) else most


def beside(land, at, way, width):
    """The pavement on the right of a lane: a spot a body fits on, and how far it is."""
    side = np.array([-way[1], way[0]])
    if land.plan["rules"]["side"] == "left": side = -side
    for o in np.arange(width / 2, width / 2 + 9, 0.25):
        p = at + side * o
        if land.at(*p) == CODE["house"]: return None
        if land.at(*p) in (CODE["pavement"], CODE["path"]) and land.off(land.off_road, *p) > 0.7 and land.off(land.off_house, *p) > 0.45: return p
    return None


def turned(way, a): return np.array([way[0] * np.cos(a) - way[1] * np.sin(a), way[0] * np.sin(a) + way[1] * np.cos(a)])


def hidden(eye, way, posts):
    """How much of the picture posts, trunks, tables and cars close by would fill, about the share of its width. `posts`: x, z, radius."""
    if not len(posts): return 0.0
    d = posts[:, :2] - eye
    far, aside_ = d @ way, d @ np.array([-way[1], way[0]])
    near = np.hypot(*d.T)
    fills = np.where((far > 0) & (near < 9) & (np.abs(aside_) < 0.95 * far + posts[:, 2]), posts[:, 2] / np.maximum(near, 0.3), 0.0)
    return float(np.where(fills > 0.012, fills, 0).sum() + (near < posts[:, 2] + 0.5).sum() * 5)


def aside(land, eye, target, posts):
    """The same view from a step or two away, if something stands in it."""
    e, way = np.array([eye[0], eye[2]]), np.array([target[0] - eye[0], target[2] - eye[2]])
    way = way / max(np.hypot(*way), 1e-6)
    side, kind = np.array([-way[1], way[0]]), int(land.at(*e))
    best, move = hidden(e, way, posts), np.zeros(2)
    for s in (0.6, -0.6, 1.2, -1.2, 1.8, -1.8, 0.0):
        for f in (0.0, 1.5, -1.5, 3.0, -3.0, 5.0, -5.0):
            m = side * s + way * f
            if int(land.at(*(e + m))) != kind or land.off(land.off_house, *(e + m)) < 0.45: continue
            much = hidden(e + m, way, posts) + 0.004 * np.hypot(*m)
            if much < best - 0.01: best, move = much, m
    up = float(land.height(*(e + move)) - land.height(*e))
    shift = lambda p: [round(p[0] + float(move[0]), 2), round(p[1] + up, 2), round(p[2] + float(move[1]), 2)]
    return shift(eye), shift(target)


def choose(land, posts=()):
    """{kind: (eye, target)} in metres, x y z. `posts`: what stands about and could hide the view, [[x, z, radius], ...]."""
    spots = _choose(land)
    posts = np.array(posts, float).reshape(-1, 3)
    return {k: aside(land, *v, posts) for k, v in spots.items()} if len(posts) else spots


def _choose(land):
    turns = [points(l) for l in land.lanes if "junction" in l]
    turns = np.concatenate(turns) if turns else np.full((1, 2), 1e6)
    spots, middle = {}, np.array([(land.box[0] + land.box[2]) / 2, (land.box[1] + land.box[3]) / 2])
    see = lambda p, way, high, down, far=20.0: ([*np.round([p[0], land.height(*p) + high, p[1]], 2).tolist()], [*np.round([p[0] + way[0] * far, land.height(*p) + high - down * far, p[1] + way[1] * far], 2).tolist()])
    kept = {}
    for road, lanes in sorted(land.streets().items()):
        if not any("car" in l["who"] for l in lanes): continue
        width = sum(l["width"] for l in lanes)
        for lane in lanes:
            line = points(lane)
            at, way = walk(line, 4.0, 6.0)
            for p, w in zip(at, way):
                free = ahead(land, p, w)
                if free < 30 or land.off(land.off_house, *p) < 1.2 or not land.box[0] + 40 < p[0] < land.box[2] - 40 or not land.box[1] + 40 < p[1] < land.box[3] - 40: continue
                # Houses on both sides of what is seen, and not at the edge of the map.
                q = p + np.outer(np.arange(4, 40, 4.0), w)
                close = float((land.off(land.off_house, q[:, 0], q[:, 1]) < width + 7).mean())
                # A street, not a junction: walls and pavement beside whoever stands there.
                open_ = min(np.hypot(*(turns - p).T).min(), np.hypot(*(turns - p - 8 * w).T).min())
                score = close * min(free, 60) / 60 + 0.5 * min(open_, 14) / 14 - 0.0006 * np.hypot(*(p - middle))
                foot = beside(land, p, w, lane["width"])
                big = score + min(width, 14) / 14 + (0.6 if foot is not None else 0) - 0.05 * lane["rank"]
                small = score - abs(width - 4.5) / 6 if width < 8 else -9
                for kind, value in (("drive", big), ("lane", small)):
                    if value > kept.get(kind, (-9,))[0]: kept[kind] = (value, p, w, lane, foot)
    if "drive" in kept:
        _, p, w, lane, foot = kept["drive"]
        spots["drive"] = see(p, w, 1.35, 0.02)
        if foot is not None:
            side = 1 if (foot - p) @ np.array([-w[1], w[0]]) > 0 else -1
            spots["pavement"] = see(foot, turned(w, 0.10 * side), 1.6, 0.05)
            spots["kerb"] = see(foot - w * 1.0, turned(w, -0.25 * side), 1.6, 0.42, 3.8)
    if "lane" in kept:
        _, p, w, *_ = kept["lane"]
        spots["lane"] = see(p, w, 1.6, 0.03)
    best = -9
    for house in land.houses:
        for f in house["fronts"]:
            a, b = np.array(f[:2]), np.array(f[2:4])
            long = np.hypot(*(b - a))
            if long < 3.5: continue
            m, along = (a + b) / 2, (b - a) / long
            for out in (np.array([-along[1], along[0]]), np.array([along[1], -along[0]])):
                eye = m + out * 5.0 - along * 2.2
                if land.at(*(m + out * 0.7)) == CODE["house"] or land.off(land.off_house, *eye) < 1.5: continue
                score = min(house["height"], 14) / 14 + min(long, 8) / 12 - 0.002 * np.hypot(*(m - middle))
                if "drive" in kept: score -= 0.004 * np.hypot(*(m - kept["drive"][1]))
                if score > best: best, spots["front"] = score, see(eye, (m + along * 0.6 - eye) / np.hypot(*(m + along * 0.6 - eye)), 1.6, -0.12, 5.0)
    return spots


def rows(spots):
    when = [("drive", "day"), ("pavement", "day"), ("front", "day"), ("kerb", "day"), ("lane", "day"), ("drive", "dusk"), ("lane", "dusk"), ("pavement", "night"), ("lane", "night"), ("drive", "rain"), ("kerb", "rain")]
    out = []
    for kind, time in when:
        if kind not in spots: continue
        row = {"id": f"{kind}-{time}", "at": spots[kind][0], "look": spots[kind][1], "hour": {"dusk": DUSK, "night": NIGHT}.get(time, DAY)}
        if time == "rain": row["rain"] = 0.8
        out.append(row)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    made = rows(choose(Land(sys.argv[1])))
    Path(sys.argv[2]).write_text("[\n" + ",\n".join("  " + json.dumps(r) for r in made) + "\n]\n")
    print(len(made), "views in", sys.argv[2])
