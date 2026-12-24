"""A light copy of a finished car, for traffic some way off.

    python3 -m tools.vehicles.far assets/cars/model_y [TRIANGLES]      from the root of this repository
    python3 -m tools.vehicles.far assets/bikes/vinfast_evo200 2500 --small 45 --worst 20 --paint 6 --without disc,groove,thread,screen --loose --keep bar_black,bar_gloss

Reads body.glb.bin and writes far.glb.bin beside it: the same parts and finishes, without what nobody sees from outside, and the rest thinned until
the whole is below TRIANGLES (6000 if not said) or 15 mm off. Paint and glass are never more than 4 mm off, for a dent in them shows as far as a car does.
If it says that it has more triangles than you asked for, the car has many loose small pieces: let its recipe drop some. A car whose maker drew its own
far copy needs none of this.

A scooter is all small pieces, and there are many in a street. `--small` leaves out separate pieces that are no longer than so many millimetres, such as
bolts and letters. `--worst` and `--paint` allow more than 15 and 4 mm. `--without` names finishes to leave out. `--loose` lets shapes with holes, such as
spoked wheels, close them where that saves triangles. Paint, glass and lamps keep theirs.
A folder that builds on another car (`base` in its sheet, see addons/anka_world/vehicles/folder.gd) gets far_extra.glb.bin from its extra.glb.bin: its own parts alone,
TRIANGLES for them alone, and only what shows with the rest of the car around them.

`--under 12` lays a coarse dark skin that many millimetres under paint, glass and gloss, in the finish `within`, which the sheet must have. It is closed
where panels have gaps, so thinned panels let no daylight through. `--cell` is how coarse, 50 mm if not said: it costs some hundred triangles out of TRIANGLES.

`--keep` names nodes that may move by 2.5 mm at most, such as the stalks of mirrors, which would leave the mirrors in the air.
"""
import json
import struct
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import meshoptimizer as mo
import numpy as np

from .pack import glb, thin

TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def rows(path):
    """(part, finish, vertices, normals, triangles, openness) for each node of a file that pack.py wrote."""
    raw = Path(path).read_bytes()
    n = struct.unpack("<I", raw[12:16])[0]
    plan, data = json.loads(raw[20:20 + n]), raw[28 + n:]

    def read(i):
        a = plan["accessors"][i]
        view = plan["bufferViews"][a["bufferView"]]
        kind = np.dtype(TYPES[a["componentType"]])
        out = np.frombuffer(data, kind, a["count"] * WIDE[a["type"]], view.get("byteOffset", 0) + a.get("byteOffset", 0))
        return out.reshape(a["count"], -1) if WIDE[a["type"]] > 1 else out

    for node in plan["nodes"]:
        if "mesh" not in node: continue
        part, finish = node["name"].split("_")[:2]
        one = plan["meshes"][node["mesh"]]["primitives"][0]
        at = one["attributes"]
        seen = read(at["COLOR_0"])[:, 0] / 255 if "COLOR_0" in at else np.ones(len(read(at["POSITION"])))
        yield part, finish, read(at["POSITION"]), read(at["NORMAL"]), read(one["indices"]).reshape(-1, 3).astype(np.uint32), seen.astype(np.float32)


def folder(path):
    """The rows of a whole car with its sheet, and the names of those that the folder brings itself: all of them, unless it builds on another car."""
    path = Path(path)
    sheet = json.loads((path / "sheet.json").read_text())
    if "base" not in sheet:
        whole = list(rows(path / "body.glb.bin"))
        return whole, sheet, {r[0] + "_" + r[1] for r in whole}
    under, base, _ = folder(path.resolve().parent / sheet["base"])
    more = list(rows(path / "extra.glb.bin")) if (path / "extra.glb.bin").exists() else []
    own = {r[0] + "_" + r[1] for r in more}
    left = [r for r in under if r[0] + "_" + r[1] not in own and not any(fnmatchcase(r[0] + "_" + r[1], w) for w in sheet.get("without", []))]
    return left + more, {**base, **sheet, "finishes": {**base["finishes"], **sheet.get("finishes", {})}}, own


def seen_outside(all_, sheet, cell=0.012, count=3_000_000):
    """Only the triangles that show from one of 25 sides, with dark glass and without the clear covers of lamps, as distant.gd draws it."""
    looks = sheet["finishes"]
    clear = [looks[r[1]]["kind"] == "glass" and (looks[r[1]].get("lamp") or looks[r[1]].get("passes", 0) > 0.8) for r in all_]
    corners = np.concatenate([r[2][r[4]] for r, off in zip(all_, clear) if not off])
    size = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    dice = np.random.default_rng(1)
    of = np.concatenate([np.arange(len(corners)), dice.choice(len(corners), count, p=size / size.sum())])
    a, b = dice.random((2, len(of)))
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    points = corners[of, 0] + (corners[of, 1] - corners[of, 0]) * a[:, None] + (corners[of, 2] - corners[of, 0]) * b[:, None]
    shows = np.zeros(len(corners), bool)
    for turn, up in [(t, u) for u in (3, 25, 55) for t in range(0, 360, 45)] + [(0, 90)]:
        t, u = np.radians(turn), np.radians(up)
        way = np.array([np.sin(t) * np.cos(u), np.sin(u), np.cos(t) * np.cos(u)])
        x = np.array([np.cos(t), 0, -np.sin(t)])
        y = np.cross(way, x)
        at = np.c_[points @ x, points @ y] / cell
        at = (at - at.min(0)).astype(int)
        key = at[:, 0] * (at[:, 1].max() + 1) + at[:, 1]
        near = points @ way
        top = np.full(key.max() + 1, -np.inf)
        np.maximum.at(top, key, near)
        shows[of[near > top[key] - cell * 1.5]] = True
    out, first = [], 0
    for r, off in zip(all_, clear):
        if off: continue
        keep = shows[first:first + len(r[4])]
        first += len(r[4])
        if keep.any(): out.append((*r[:4], r[4][keep], r[5]))
    return out


def large(all_, small):
    """Without separate pieces shorter than `small`. Lamps stay: they are what is seen of a bike at night."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    out = []
    for part, finish, v, n, f, seen in all_:
        _, at = np.unique(np.round(v / 1e-4), axis=0, return_inverse=True)
        t = at.ravel()[f]
        i = np.r_[t[:, 0], t[:, 1]]
        _, piece = connected_components(coo_matrix((np.ones(len(i)), (i, np.r_[t[:, 1], t[:, 2]])), shape=(at.max() + 1,) * 2), directed=False)
        of = piece[t[:, 0]]
        low, high = np.full((of.max() + 1, 3), np.inf), np.full((of.max() + 1, 3), -np.inf)
        for k in range(3):
            np.minimum.at(low, of, v[f[:, k]])
            np.maximum.at(high, of, v[f[:, k]])
        keep = (np.linalg.norm(high - low, axis=1) > small)[of]
        if keep.any() or finish.startswith(("turn", "tail", "beam", "drl", "brake")): out.append((part, finish, v, n, f[keep] if keep.any() else f, seen))
    return out


def sloppy(v, i, error):
    """Thinning that does not mind holes: spokes grow together where nobody could tell them apart."""
    size = float(np.ptp(v, axis=0).max())
    out = np.zeros(len(i), np.uint32)
    n = mo.simplify_sloppy(out, i, v.astype(np.float32), target_index_count=max(36, len(i) // 12 * 3), target_error=error / size)
    return out[:n]


def slim(all_, error, fine=(), paint=0.004, loose=(), lamps=(), keep=()):
    out = []
    for part, finish, v, n, f, seen in all_:
        off = min(error, paint) if finish in fine or finish in lamps else error
        if part + "_" + finish in keep: off = min(off, 0.0025)
        # Corners of one place are one, or every seam between two directions stays as it is.
        _, first, back = np.unique(np.round(v / 1e-4), axis=0, return_index=True, return_inverse=True)
        i = thin(v[first].copy(), n[first].copy(), back.ravel()[f].astype(np.uint32).copy(), seen[first].copy(), off, 0.02 * min(1.0, off / 0.01), 0.0, 0 if finish in lamps else mo.SIMPLIFY_PRUNE)
        if loose and finish not in loose and part + "_" + finish not in keep and len(i) > 180: i = sloppy(v[first].copy(), i.copy(), off)
        i = i.reshape(-1, 3)
        i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
        if not len(i): continue
        v_, n_ = v[first][i], n[first][i]
        # Large triangles show their own direction where a corner's is far off it.
        face = np.cross(v_[:, 1] - v_[:, 0], v_[:, 2] - v_[:, 0])
        face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
        face *= np.where((n_ * face[:, None]).sum((1, 2)) < 0, -1, 1)[:, None]
        n_ = np.where(((n_ * face[:, None]).sum(2) < 0.6)[..., None], face[:, None], n_).reshape(-1, 3)
        v_, s_ = v_.reshape(-1, 3), seen[first][i].ravel()
        _, one, again = np.unique(np.c_[np.round(v_, 4), np.round(n_, 2)], axis=0, return_index=True, return_inverse=True)
        out.append((part, finish, v_[one], n_[one], again.reshape(-1, 3), None, s_[one], None))
    return out


def core(outside, fine, deep, cell=0.05):
    """A coarse dark skin `deep` metres under paint, glass and gloss, in one piece: corners that share a cell become one, so shut lines and gaps between panels,
    through which daylight would show as bright flecks, are closed in it. None where nothing is fine."""
    mine = [r for r in outside if not r[0].startswith("wheel") and r[1] in fine]
    if not mine: return None
    t = np.concatenate([np.concatenate([r[2][r[4]], r[3][r[4]]], 2) for r in mine])
    g = np.cross(t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3])
    _, of = np.unique(np.round(t[:, :, :3].reshape(-1, 3) / cell), axis=0, return_inverse=True)
    of = of.ravel()
    # Large triangles speak loudest: rounded rims must not turn or move the skin.
    w = np.repeat(np.linalg.norm(g, axis=1), 3) + 1e-12
    mean = lambda q: np.stack([np.bincount(of, q[:, k] * w) for k in range(3)], 1) / np.bincount(of, w)[:, None]
    place, way = mean(t[:, :, :3].reshape(-1, 3)), mean(t[:, :, 3:].reshape(-1, 3))
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    f = of.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    turned = np.cross(place[f[:, 1]] - place[f[:, 0]], place[f[:, 2]] - place[f[:, 0]])
    f = f[(turned * way[f].sum(1)).sum(1) > 0]
    _, one = np.unique(np.sort(f, 1), axis=0, return_index=True)
    place, way = (place - way * deep).astype(np.float32), way.astype(np.float32)
    f = thin(place.copy(), way.copy(), f[one].astype(np.uint32).ravel().copy(), np.full(len(place), 0.2, np.float32), 0.5 * deep, 0.002, 0.0, mo.SIMPLIFY_PRUNE).reshape(-1, 3)
    return "body", "within", place, way, f, np.full(len(place), 0.2)


def main(path, most=6000, small=0.0, worst=0.015, paint=0.004, without=(), loose=False, keep=(), under=0.0, cell=0.05):
    whole, sheet, own = folder(path)
    outside = [r for r in seen_outside(whole, sheet) if r[0] + "_" + r[1] in own]
    whole = [r for r in whole if r[0] + "_" + r[1] in own]
    if small: outside = large(outside, small)
    outside = [r for r in outside if r[1] not in without]
    skin = None
    fine = {name for name, row in sheet["finishes"].items() if row["kind"] in ("paint", "glass")}
    if under and "base" not in sheet and "within" in sheet["finishes"]: skin = core(outside, fine | {"gloss"}, under, cell)
    if skin: most -= len(skin[4]); print(len(skin[4]), "triangles of dark skin")
    lamps = {name for name, row in sheet["finishes"].items() if row["kind"] == "lamp"} if small else set()
    whole_ones = fine | lamps if loose else ()
    low, high = 0.0005, worst
    for _ in range(8):
        middle = (low * high) ** 0.5
        if sum(len(r[4]) for r in slim(outside, middle, fine, paint, whole_ones, lamps, keep)) > most: low = middle
        else: high = middle
    made = slim(outside, high, fine, paint, whole_ones, lamps, keep)
    if skin: made.append((*skin[:5], None, skin[5], None))
    size = glb(made, str(Path(path) / ("far_extra.glb.bin" if "base" in sheet else "far.glb.bin")))
    print(f"{path}: {sum(len(r[4]) for r in whole)} triangles, {sum(len(r[4]) for r in outside)} of them outside, to {sum(len(r[4]) for r in made)}, {high * 1000:.1f} mm off, {size // 1024} KB")


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("folder")
    a.add_argument("most", type=int, nargs="?", default=6000)
    a.add_argument("--small", type=float, default=0.0)
    a.add_argument("--worst", type=float, default=15.0)
    a.add_argument("--paint", type=float, default=4.0)
    a.add_argument("--without", type=lambda q: q.split(","), default=[])
    a.add_argument("--loose", action="store_true")
    a.add_argument("--keep", type=lambda q: q.split(","), default=[])
    a.add_argument("--under", type=float, default=0.0)
    a.add_argument("--cell", type=float, default=50.0)
    a = a.parse_args()
    main(a.folder, a.most, a.small / 1000, a.worst / 1000, a.paint / 1000, a.without, a.loose, a.keep, a.under / 1000, a.cell / 1000)
