"""Read a front off a photograph: python3 -m tools.fronts.read VIEW.json OUT [--photos FOLDER]

A photograph and corners of buildings that the map knows give the camera. The camera lays each wall flat to scale. All
storeys and all bays of the wall are laid on one another, which wipes out curtains, laundry and trees, and what is left
gives the storey height, the widths, the openings and the colours. README.md says how to mark a picture.

    view = json.load(open("view.json"))
    camera, unknown, miss = solve(view)
    flat = lay(photo, camera, view["walls"][0], unknown)
    said = grid(flat, view["walls"][0])

World: metres, x east, y up, z south, as tools/streets writes a town. Pixels run right and down from the top left.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from tools.vehicles.photos import Camera, flatten

SCALE = 20                  # pixels a metre in a wall laid flat


def camera_of(at, yaw, pitch, roll, focal, size, bend=0.0):
    """yaw in degrees by the compass, pitch up, roll to the right. bend: the first term of barrel distortion."""
    y, p, r = np.radians([yaw, pitch, roll])
    ahead = np.array([np.sin(y) * np.cos(p), np.sin(p), -np.cos(y) * np.cos(p)])
    right = np.array([np.cos(y), 0, np.sin(y)])
    up = np.cross(right, ahead)
    right, up = right * np.cos(r) + up * np.sin(r), up * np.cos(r) - right * np.sin(r)
    return Camera(np.r_[Rotation.from_matrix(np.stack([right, -up, ahead])).as_rotvec(), at, np.log(focal), bend, 0], size)


def solve(view):
    """The camera of one photograph, from marks on the map.

    view: {"size": [w, h], "guess": [[x, y, z, yaw, pitch, focal], ...], "unknown": {name: [guess, sigma]},
           "marks": [[px, py, x, y, z], ...], "plumb": [[px, py, px, py], ...], "level": [[px, py, px, py, dx, dz], ...],
           "eye": [height, sigma], "lens": [focal px, sigma]}
    A place in a mark is a number, or a sum with the names of unknowns in it: "roof + 1.2". A null pixel says nothing.
    "bend": sigma lets straight lines bow, as phones and wide lenses bow them.
    `plumb` are upright edges, `level` are level ones that run along dx, dz on the map. Several guesses are all tried.

    Returns the camera, {name: value} and the miss in pixels of every mark, plumb line and level line."""
    first = dict(view.get("unknown", {}), **({"bend": [0.0, view["bend"]]} if "bend" in view else {}))
    size, names = tuple(view["size"]), list(first)
    value = lambda v, u: float(eval(v, {"__builtins__": {}}, u)) if isinstance(v, str) else float(v)
    marks, sigma = view["marks"], view.get("sigma", 4.0)
    edges = [(e, (0, 1, 0)) for e in view.get("plumb", [])]
    edges += [(e[:4], (e[4] / math.hypot(*e[4:6]), 0, e[5] / math.hypot(*e[4:6]))) for e in view.get("level", [])]

    def misses(q):
        u = dict(zip(names, q[7:]))
        camera = camera_of(q[:3], *q[3:7], size, u.get("bend", 0.0))
        places = np.array([[value(v, u) for v in m[2:5]] for m in marks], float)
        p, depth = camera.project(places)
        out = [[(a - b) if b is not None else 0.0 for a, b in zip(one, m[:2])] for one, m in zip(p, marks)]
        R = Rotation.from_rotvec(camera.c[:3])
        lines = []
        for (x0, y0, x1, y1), way in edges:
            # The eye and an edge span a plane, and the edge's direction lies in it.
            a, b = R.apply(camera.sight([(x0, y0), (x1, y1)]))
            n = np.cross(a, b)
            lines.append(float(n / np.linalg.norm(n) @ R.apply(way)) * camera.focal * 0.25)
        return np.array(out).ravel(), np.array(lines), np.minimum(depth - 0.5, 0)

    def residual(q):
        p, lines, behind = misses(q)
        more = [q[5] / view.get("roll", 2.0)] + [(v - first[n][0]) / first[n][1] for v, n in zip(q[7:], names)]
        for key, k in (("eye", 1), ("lens", 6)):
            if key in view: more.append((q[k] - view[key][0]) / view[key][1])
        return np.r_[p / sigma, lines / sigma, behind * 10, more]

    low = np.r_[[-1e5, -1e3, -1e5, -720, -89, -20, size[0] * 0.3], np.full(len(names), -np.inf)]
    high = np.r_[[1e5, 3e3, 1e5, 720, 89, 20, size[0] * 8], np.full(len(names), np.inf)]
    best = None
    for g in view["guess"]:
        start = np.r_[g[:5], 0.0, g[5], [first[n][0] for n in names]].astype(float)
        one = least_squares(residual, start, x_scale=np.r_[10, 5, 10, 2, 2, 1, 50, np.ones(len(names))], loss="soft_l1", max_nfev=300, bounds=(low, high))
        if best is None or one.cost < best.cost: best = one
    q = best.x
    p, lines, _ = misses(q)
    miss = dict(marks=np.round(np.hypot(*p.reshape(-1, 2).T), 1).tolist(), lines=np.round(np.abs(lines), 1).tolist())
    camera = camera_of(q[:3], *q[3:7], size, dict(zip(names, q[7:])).get("bend", 0.0))
    camera.said = dict(at=np.round(q[:3], 2).tolist(), yaw=round(float(q[3]) % 360, 2), pitch=round(float(q[4]), 2), roll=round(float(q[5]), 2), focal=round(float(q[6]), 1), size=list(size))
    return camera, {n: round(float(v), 3) for n, v in zip(names, q[7:])}, miss


def lay(photo, camera, wall, scale=SCALE):
    """A wall of the map as a drawing to scale. wall: {"from": [x, z], "to": [x, z], "low": y, "high": y}, left to right as seen."""
    a, b = np.array(wall["from"], float), np.array(wall["to"], float)
    long = float(np.hypot(*(b - a)))
    return flatten(photo, camera, [a[0], 0, a[1]], [b[0] - a[0], 0, b[1] - a[1]], [0, 1, 0], (0, long), (wall["low"], wall["high"]), scale)


def grain(camera, wall, at=0.5, up=0.5):
    """How many centimetres of the wall one pixel of the photograph covers there: along and up. Nothing smaller was seen."""
    a, b = np.array(wall["from"], float), np.array(wall["to"], float)
    along = (b - a) / np.hypot(*(b - a))
    p = np.array([*(a + (b - a) * at), wall["low"] + (wall["high"] - wall["low"]) * up])
    place = np.array([p[0], p[2], p[1]])
    q, _ = camera.project(np.array([place, place + [along[0], 0, along[1]], place + [0, 1, 0]]))
    return tuple(round(100 / max(float(np.hypot(*(q[k] - q[0]))), 1e-6), 1) for k in (1, 2))


def light(image):
    """sRGB, 0 to 255, to linear light."""
    v = np.asarray(image, float) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def hexed(linear):
    v = np.clip(np.asarray(linear, float), 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return "#" + "".join(f"{round(float(c) * 255):02x}" for c in v)


def turn(profile, least, most):
    """The period of a row of numbers between two bounds, with a fraction, and how sure it is (1 is a perfect repeat)."""
    p = profile - gaussian_filter1d(profile, most)
    p = p - p.mean()
    n = len(p)
    if n < 2 * least: return None, 0.0
    lags = np.arange(max(2, int(least)), min(int(most) + 2, n - 2))
    score = np.array([float((p[:-k] * p[k:]).sum() / max(np.sqrt((p[:-k] ** 2).sum() * (p[k:] ** 2).sum()), 1e-9)) for k in lags])
    k = int(score.argmax())
    lag = float(lags[k])
    # The same period seen over many turns is known to a small part of a pixel.
    for many in range(2, int(n / lag / 1.5) + 1):
        around = np.arange(max(2, round(lag * many - lag * 0.2)), min(n - 4, round(lag * many + lag * 0.2)) + 1)
        if len(around) < 3: break
        s = np.array([float((p[:-j] * p[j:]).sum() / max(np.sqrt((p[:-j] ** 2).sum() * (p[j:] ** 2).sum()), 1e-9)) for j in around])
        j = int(s.argmax())
        if j in (0, len(s) - 1): break
        bend = s[j - 1] - 2 * s[j] + s[j + 1]
        lag = float(around[j] + (0.5 * (s[j - 1] - s[j + 1]) / bend if bend else 0)) / many
    return lag, round(float(score[k]), 2)


def folded(flat, step, start=0.0, axis=0, only=None):
    """All turns of a repeat laid on each other: the median of what each pixel was."""
    flat = np.moveaxis(np.asarray(flat, float), axis, 0)
    high = int(round(step))
    turns = []
    for k in range(int((len(flat) - start) / step)):
        if only and not only[0] <= k < only[1]: continue
        rows = start + k * step + np.arange(high) * step / high
        i = np.floor(rows).astype(int)
        t = (rows - i).reshape(-1, *[1] * (flat.ndim - 1))
        if i[-1] + 1 >= len(flat): break
        turns.append(flat[i] * (1 - t) + flat[i + 1] * t)
    return np.moveaxis(np.median(turns, 0), 0, axis), len(turns)


def openings(cell, scale=SCALE, least=0.25):
    """[(left, right, sill, top)] in metres of what is darker than the wall in one storey laid flat, floor at the bottom."""
    y = light(cell).mean(-1)
    # Two kinds of pixel, wall and hole: the split that parts them best (Otsu).
    v = np.sqrt(y).ravel()
    edges = np.linspace(v.min(), v.max(), 129)
    count, _ = np.histogram(v, edges)
    mid = (edges[1:] + edges[:-1]) / 2
    left, total = np.cumsum(count), count.sum()
    mean = np.cumsum(count * mid)
    with np.errstate(divide="ignore", invalid="ignore"): between = (mean[-1] * left / total - mean) ** 2 / (left * (total - left))
    cut = mid[int(np.nanargmax(between[:-1]))]
    dark = median_filter((np.sqrt(y) < cut).astype(np.uint8), 5).astype(bool)
    out, high = [], len(dark)
    # An opening is a run of columns in which a good part of the storey is dark.
    share = dark.mean(0)
    open_ = share > 0.22
    at = np.flatnonzero(np.diff(np.r_[0, open_.astype(int), 0]))
    for a, b in zip(at[::2], at[1::2]):
        if (b - a) / scale < least: continue
        rows = dark[:, a:b].mean(1) > 0.5
        run = np.flatnonzero(np.diff(np.r_[0, rows.astype(int), 0]))
        if not len(run): continue
        top, low = max(zip(run[::2], run[1::2]), key=lambda r: r[1] - r[0])
        out.append(tuple(round(float(v) / scale, 2) for v in (a, b, high - low, high - top)))
    return out, dark


def white(photo, box, reflects=0.8):
    """What to divide linear light by so that a patch known to be white, `reflects` of it, comes out right. box: [x0, y0, x1, y1]."""
    x0, y0, x1, y1 = box
    patch = light(np.asarray(photo)[y0:y1, x0:x1, :3]).reshape(-1, 3)
    return np.median(patch, 0) / reflects


def read(flat, wall, scale=SCALE, by=None):
    """What a wall laid flat says: {"storey", "sure", "turns", "openings", "wall", "hole"}. wall may name the bounds `storey: [least, most]`
    and `first`, the height of a floor. by: the white of white()."""
    least, most = wall.get("storey", [2.6, 5.0])
    y = np.sqrt(light(flat).mean(-1))
    profile = np.median(np.abs(np.diff(y, axis=0)), 1) if wall.get("edges") else np.mean(y, 1)
    if least == most: step, sure = least * scale, 1.0
    else: step, sure = turn(profile, least * scale, most * scale)
    if not step: return None
    # A storey begins at a floor. Where none was marked, it is where the wall under the windows is brightest.
    up = profile[::-1]
    if "first" in wall: start = (wall["first"] - wall["low"]) * scale
    else:
        phase = [np.mean([up[int(s + k * step)] for k in range(int((len(up) - s) / step))]) for s in range(int(step))]
        start = float(np.argmax(phase))
    upside = np.asarray(flat)[::-1]
    for again in range(2):
        cell, turns = folded(upside, step, start % step)
        cell = cell[::-1]
        holes, dark = openings(cell, scale)
        # Where no floor was marked, the door that starts lowest starts on it.
        gap = min((h[2] for h in holes), default=0.0)
        if again or "first" in wall or not 0.04 < gap < 0.6: break
        start += gap * scale
    lit = light(cell) / (by if by is not None else 1.0)
    return dict(storey=round(step / scale, 3), sure=sure, turns=turns, first=round(wall["low"] + (start % step) / scale, 2), openings=holes,
                wall=hexed(np.median(lit[~dark], 0)) if (~dark).any() else None, hole=hexed(np.median(lit[dark], 0)) if dark.any() else None, cell=cell)


def bays(said, wide, usual="window", gap=0.02):
    """The openings of one storey as rows and kinds of a style: ([[kind, width]...], {kind: {...}}). Walls are cut half way between openings."""
    holes, storey, row, kinds = said["openings"], said["storey"], [], {}
    cuts = [0.0] + [round((a[1] + b[0]) / 2, 2) for a, b in zip(holes, holes[1:])] + [round(wide, 2)]
    for (l, r, s, t), a, b in zip(holes, cuts, cuts[1:]):
        one = dict(left=round(l - a, 2), right=round(b - r, 2), sill=round(max(s, 0), 2), head=round(max(storey - t, 0), 2))
        name = next((n for n, k in kinds.items() if all(abs(k[x] - one[x]) <= 0.12 for x in one)), None)
        if name is None:
            name = f"{usual} {len(kinds) + 1}"
            kinds[name] = one
        row.append([name, round(float(b - a), 2)])
    return row, kinds


def drawn(photo, camera, view, unknown, out):
    """The photograph with every mark's place and every wall's outline on it."""
    from PIL import Image, ImageDraw
    im = Image.fromarray(np.asarray(photo)[..., :3]).copy()
    pen = ImageDraw.Draw(im)
    value = lambda v: float(eval(v, {"__builtins__": {}}, unknown)) if isinstance(v, str) else float(v)
    k = im.width / camera.size[0]
    for m in view["marks"]:
        p, depth = camera.project([value(v) for v in m[2:5]])
        if depth[0] < 0.1: continue
        x, y = p[0] * k
        pen.line([x - 9, y, x + 9, y], fill=(255, 40, 40), width=2), pen.line([x, y - 9, x, y + 9], fill=(255, 40, 40), width=2)
        if None not in m[:2]: pen.ellipse([m[0] * k - 5, m[1] * k - 5, m[0] * k + 5, m[1] * k + 5], outline=(60, 255, 60), width=2)
    for w in view.get("walls", []):
        a, b = w["from"], w["to"]
        ring = [[a[0], w["low"], a[1]], [b[0], w["low"], b[1]], [b[0], w["high"], b[1]], [a[0], w["high"], a[1]]]
        p, depth = camera.project(ring)
        if (depth > 0.1).all(): pen.line([tuple(q * k) for q in p] + [tuple(p[0] * k)], fill=(255, 200, 40), width=2)
    im.save(out)


def main(argv):
    from PIL import Image, ImageOps
    if len(argv) < 2: raise SystemExit(__doc__)
    photos = Path(argv[argv.index("--photos") + 1]) if "--photos" in argv else Path(".")
    view, out = json.loads(Path(argv[0]).read_text()), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    photo = np.asarray(ImageOps.exif_transpose(Image.open(photos / view["photo"])).convert("RGB"))
    camera, unknown, miss = solve(view)
    name = view.get("id") or Path(argv[0]).stem
    drawn(photo, camera, view, unknown, out / f"{name}.jpg")
    by = white(photo, *view["white"]) if "white" in view else None
    said = dict(id=name, photo=view.get("title", view["photo"]), camera=camera.said, unknown=unknown, miss=miss, walls=[])
    for k, wall in enumerate(view.get("walls", [])):
        flat = lay(photo, camera, wall)
        label = wall.get("name", str(k))
        Image.fromarray(flat).save(out / f"{name}-{label}.png")
        one = read(flat, wall, by=by) or {}
        cell = one.pop("cell", None)
        if cell is not None: Image.fromarray(np.clip(cell, 0, 255).astype(np.uint8)).save(out / f"{name}-{label}-storey.png")
        wide = float(np.hypot(*(np.array(wall["to"]) - wall["from"])))
        row, kinds = bays(one, wide) if one.get("openings") else ([], {})
        said["walls"].append(dict(name=label, wide=round(wide, 2), centimetres_a_pixel=grain(camera, wall), **one, row=row, kinds=kinds))
    (out / f"{name}.json").write_text(json.dumps(said, indent=1, ensure_ascii=False) + "\n")
    return said


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:]), indent=1, ensure_ascii=False))
