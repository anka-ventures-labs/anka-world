"""Is this place still bare? Lays its fixed street views beside those of the best earlier place, and lists what is measurably missing.

    python3 atum/tools/play/bar.py game build/views [--sheet build/bar.jpg] [--photos MINE.json]

It warns and lists. It does not say whether a picture is beautiful or right: noise would pass, and a true white wall in even light may not. Every number
and what it can and cannot tell is in README.md, with the pictures that it was tried on. Leaves with 1 only with --strict.
Needs Pillow, numpy, opencv. The rows of MINE.json are pictures of the real street: {"file", "kind", "time", "tiles": [[what, metres, x0, y0, x1, y1], ...]}, x and
y from 0 to 1. They stay with you: only numbers are printed.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
TILE = 20
WIDE = 1280
# Metres from the eye: at your feet, across the pavement, across the street. At 15 m a square holds kerbs, posts and shadows too: a street of plain colours
# got as much there as Malibu. So that band is printed and never judged.
BANDS = {"2 m": (1.0, 3.3), "5 m": (3.7, 7.5), "15 m": (11.0, 21.0)}


def read(path):
    """The picture as grey, 0 to 1, as the screen shows it, always equally wide."""
    image = cv2.imread(str(path))
    if image is None: raise SystemExit(f"Unreadable picture {path}")
    return cv2.resize(image, (WIDE, round(image.shape[0] * WIDE / image.shape[1])), interpolation=cv2.INTER_AREA if image.shape[1] > WIDE else cv2.INTER_CUBIC)


def tiles(image):
    """For every square of the picture: how light, how strong its fine and its broad detail are against that, both in percent."""
    grey = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    soft, wide = cv2.GaussianBlur(grey, (0, 0), 1.6), cv2.GaussianBlur(grey, (0, 0), 9)
    h, w = grey.shape[0] // TILE, grey.shape[1] // TILE
    cut = lambda a: a[:h * TILE, :w * TILE].reshape(h, TILE, w, TILE).swapaxes(1, 2).reshape(h, w, -1)
    mean = cut(grey).mean(2)
    return dict(light=mean, fine=cut(grey - soft).std(2) / (mean + 0.03) * 100, broad=cut(soft - wide).std(2) / (mean + 0.03) * 100)


def seen(land, lab, shape):
    """What each square looks at, by the plan of the town, and how far away it is. Trees, cars and lamps are not in the plan."""
    eye, ahead, up = (np.array(lab[k], float) for k in ("eye_m", "forward", "up"))
    right = np.cross(ahead, up)
    tall = math.tan(math.radians(lab["fov_degrees"]) / 2)
    h, w = shape
    y, x = np.mgrid[0:h, 0:w]
    sy, sx = 1 - (y + 0.5) * TILE * 2 / (WIDE * lab["pixels"][1] / lab["pixels"][0]), (x + 0.5) * TILE * 2 / WIDE - 1
    d = ahead + sx[..., None] * right * tall * lab["pixels"][0] / lab["pixels"][1] + sy[..., None] * up * tall
    flat = np.hypot(d[..., 0], d[..., 2])
    base = float(land.base(eye[0], eye[2]))
    ground = np.where(d[..., 1] < -1e-4, (eye[1] - base) / np.maximum(-d[..., 1], 1e-4) * flat, 1e9)
    what, far = np.full(shape, "sky", object), np.full(shape, 1e9)
    names = {"road": "road", "pavement": "pavement", "path": "pavement", "ground": "ground", "grass": "green", "wood": "green", "sand": "ground"}
    for r in np.arange(0.5, 120, 0.25):
        open_ = far > 1e8
        if not open_.any(): break
        px, pz = eye[0] + d[..., 0] / flat * r, eye[2] + d[..., 2] / flat * r
        i, j, inside = land.index(px, pz)
        wall = open_ & inside & land.house[j, i] & (eye[1] + d[..., 1] / flat * r < land.top[j, i])
        what[wall], far[wall] = "wall", r
        hit = open_ & ~wall & (ground <= r)
        far[hit] = r
        what[hit] = [names.get(land.names[k], "") if ok else "" for k, ok in zip(land.what[j[hit], i[hit]], inside[hit])]
    return what, far


def measure(image, what, far):
    """{"road 5 m": {fine, broad, plain}, ..., "sky": ...} of one picture. The middle of many squares, so that a post or a line does not decide."""
    t, out = tiles(image), {}
    for name in ("road", "pavement", "wall"):
        for band, (low, high) in BANDS.items():
            here = (what == name) & (far > low) & (far < high)
            if here.sum() < 12: continue
            fine, broad = t["fine"][here], t["broad"][here]
            # A square in which nothing can be seen at all.
            out[f"{name} {band}"] = dict(fine=round(float(np.median(fine)), 2), broad=round(float(np.median(broad)), 2), plain=round(float(((fine < 0.6) & (broad < 0.6)).mean()), 2), squares=int(here.sum()))
    sky = what == "sky"
    if sky.sum() > 60:
        # What is left once the even fall of light is taken out.
        y, x = np.nonzero(sky)
        v = t["light"][sky]
        # Roofs, trees and wires stand before it: only the lighter part is sky.
        keep = v > np.percentile(v, 90) * 0.55
        a = np.column_stack([np.ones(len(x)), x, y, x * y, x * x, y * y]).astype(float)[keep]
        rest = v[keep] - a @ np.linalg.lstsq(a, v[keep], rcond=None)[0]
        out["sky"] = dict(cloud=round(float(rest.std() / v[keep].mean() * 100), 2), squares=int(keep.sum()))
    grey = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(float) / 255
    out["whole"] = dict(black=round(float((grey < 0.05).mean()), 2), bright=round(float((grey > 0.35).mean()), 3))
    return out


def by_hand(row, shape):
    """The same out of rectangles that somebody drew."""
    what, far = np.full(shape, "", object), np.full(shape, 1e9)
    for name, metres, x0, y0, x1, y1 in row["tiles"]:
        part = slice(round(y0 * shape[0]), round(y1 * shape[0])), slice(round(x0 * shape[1]), round(x1 * shape[1]))
        what[part], far[part] = name, metres
    return what, far


def judge(got, time, bar):
    """[(what, number, the least that the bar asks)] that fall short in one picture."""
    out = []
    for name, row in got.items():
        for key, least in bar.get(name, {}).items():
            if key.startswith("night "):
                if time != "night": continue
                key = key[6:]
            elif time not in ("day", "rain") : continue
            if key == "black":
                if row[key] > least: out.append((name, key, row[key], least))
            elif row.get(key) is not None and row[key] < least: out.append((name, key, row[key], least))
    return out


WORDS = {"fine": "no grain", "broad": "one even tone, no patches, stains or joints", "cloud": "an empty sky", "black": "most of the picture is black at night", "bright": "nothing shines at night"}


def counted(game, land):
    """What stands along the pavements, and how often a front looks like the one beside it. Out of the data, not out of pictures."""
    out = {}
    data = Path(game) / "data"
    edge = float((cv2.morphologyEx(land.road.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3))) * (land.raised > 0)).sum() * land.cell)
    found = data / "finish/things.json"
    if found.is_file() and edge > 1:
        things = json.loads(found.read_text())
        plants = sum(v[1] for v in json.loads((data / "finish/finish.json").read_text())["plants_at"].values())
        many = sum(len(v) for k, v in things.items() if k not in ("litter", "wires", "drain", "manhole", "pit")) + plants
        out["things for every ten metres of kerb"] = round(many / edge * 10, 2)
    records = next((p for p in (data / "finish/fronts", data / "fronts") if (p / "index.json").is_file()), None)
    if records:
        index = json.loads((records / "index.json").read_text())
        strips = np.fromfile(records / "records.bin", "<f4").reshape(-1, index["fields"])
        middle = strips[:, [3, 11]] + strips[:, [0, 8]] * strips[:, 16:17] / 2
        looks, streets = {}, {}
        from scipy.spatial import cKDTree
        tree = cKDTree(middle)
        for house in land.houses:
            for f in house["fronts"]:
                a, b = np.array(f[:2]), np.array(f[2:4])
                near = [k for k in tree.query_ball_point((a + b) / 2, np.hypot(*(b - a)) / 2 + 0.3) if strips[k, 7] < house["top"]]
                look = tuple(sorted((int(strips[k, 12]), int(strips[k, 13]), int(strips[k, 14])) for k in near))
                if look: streets.setdefault(f[4], []).append((*((a + b) / 2), look))
        same = every = 0
        for rows in streets.values():
            p = np.array([r[:2] for r in rows])
            for k, r in enumerate(rows):
                d = np.hypot(*(p - p[k]).T)
                d[k] = 1e9
                n = int(d.argmin())
                if d[n] < 14: every += 1; same += rows[n][2] == r[2]
        if every: out["share of fronts that look like the one beside them"] = round(same / every, 2)
    return out


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("game", type=Path)
    ask.add_argument("shots", type=Path)
    ask.add_argument("--sheet", type=Path)
    ask.add_argument("--photos", type=Path)
    ask.add_argument("--best", type=Path, help="a folder with pictures of an earlier place of yours, called KIND-TIME.png")
    ask.add_argument("--strict", action="store_true")
    ask.add_argument("--json", type=Path)
    a = ask.parse_args()
    from tools.finish.land import FINISH, Land
    bar = json.loads((HERE / "bar/bar.json").read_text())
    town = a.game / "data/town"
    if not (town / "town.json").is_file(): raise SystemExit("No mapped town in data/town: there is no street to judge yet")
    land = Land(town, 0.5)
    land.names, land.top = FINISH, land.tops()
    said, all_, mine, short = [], {}, {}, {}
    metrics = json.loads((a.shots / "metrics.json").read_text())
    for finish in sorted({f for r in metrics.values() for f in r.get("plain", [])}): said.append(f"The finish `{finish}` is still a plain colour")
    for name, record in metrics.items():
        path = a.shots / (name + ".png")
        image = read(path)
        time = "rain" if record.get("rain", 0) > 0.3 or name.endswith("rain") else "night" if not 5.5 < record["hour"] < 18.6 else "dusk" if not 7 < record["hour"] < 17.3 else "day"
        got = measure(image, *seen(land, record["lab"], (image.shape[0] // TILE, image.shape[1] // TILE)))
        all_[name], mine[name] = got, image
        for what, key, number, least in judge(got, time, bar["least"]): short.setdefault((what, key, least), []).append((number, name))
    for (what, key, least), rows in short.items():
        far = max(rows) if key == "black" else min(rows)
        said.append(f"{'' if what == 'whole' else what + ': '}{WORDS[key]}, in {len(rows)} of {len(metrics)} views. {key} is {far[0]} in {far[1]}, and the bar {least}")
    count = counted(a.game, land)
    for what, number in count.items():
        row = bar["counted"].get(what)
        if row and ("least" in row and number < row["least"] or "most" in row and number > row["most"]): said.append(f"{what}: {number}, the bar is {row.get('least', row.get('most'))}")
    if a.photos:
        for row in json.loads(a.photos.read_text()):
            image = read(a.photos.parent / row["file"])
            all_["photo " + row["file"]] = measure(image, *by_hand(row, (image.shape[0] // TILE, image.shape[1] // TILE)))
    for name, got in all_.items():
        print(name + ": " + "; ".join(f"{k} " + " ".join(f"{n}={v}" for n, v in row.items() if n != "squares") for k, row in got.items()))
    for what, number in count.items(): print(f"{what}: {number}")
    print()
    if said: print(f"{len(said)} things fall short of the best earlier place:")
    for one in said: print("  - " + one)
    if not said: print("Nothing measurable falls short. Now look at the pictures beside photographs of the real street.")
    if a.json: a.json.write_text(json.dumps({"views": all_, "counted": count, "short": said}, indent=1) + "\n")
    if a.sheet: sheet(a.sheet, mine, [(p, dict(zip(("kind", "time"), p.stem.partition("-")[::2]))) for p in sorted(a.best.glob("*-*.*"))] if a.best else [(HERE / "bar" / r["file"], r) for r in bar["pictures"]], [(a.photos.parent / r["file"], r) for r in json.loads(a.photos.read_text())] if a.photos else [])
    if a.strict and said: raise SystemExit(1)


def sheet(out, mine, best, photos):
    """One row for each view: this place, the best earlier one, the real street."""
    wide, high = 640, 360
    rows = []
    fit = lambda image: cv2.resize(image, (wide, high), interpolation=cv2.INTER_AREA)
    def like(some, kind, time):
        return next((p for p, r in some if r["kind"] == kind and r["time"] == time), None) or next((p for p, r in some if r["time"] == time), None)
    for name, image in mine.items():
        kind, _, time = name.partition("-")
        row = [fit(image)]
        for some in (best, photos):
            path = like(some, kind, time)
            cell = fit(read(path)) if path else np.full((high, wide, 3), 40, np.uint8)
            cv2.putText(cell, path.stem if path else "no picture of this kind", (8, 20), 0, 0.5, (0, 0, 0), 3)
            cv2.putText(cell, path.stem if path else "no picture of this kind", (8, 20), 0, 0.5, (255, 255, 255), 1)
            row.append(cell)
        cv2.putText(row[0], name, (8, 20), 0, 0.5, (0, 0, 0), 3)
        cv2.putText(row[0], name, (8, 20), 0, 0.5, (255, 255, 255), 1)
        rows.append(np.hstack(row if photos else row[:2]))
    cv2.imwrite(str(out), np.vstack(rows))


if __name__ == "__main__": main()
