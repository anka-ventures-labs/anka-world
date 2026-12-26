"""A light copy of a finished car, for traffic some way off.

    python3 -m tools.vehicles.far assets/cars/model_y [TRIANGLES]      from the root of this repository
    python3 -m tools.vehicles.far assets/bikes/vinfast_evo200 2500 --small 45 --worst 20 --paint 6 --without disc,groove,thread,screen --loose --keep bar_black,bar_gloss

Reads body.glb.bin and writes far.glb.bin and plain.glb.bin beside it. The first has the same parts and finishes, without what nobody sees from outside, and the rest thinned until
the whole is below TRIANGLES (6000 if not said) or 15 mm off. Paint and glass are never more than 4 mm off, for a dent in them shows as far as a car does.
If it says that it has more triangles than you asked for, the car has many loose small pieces: let its recipe drop some. A car whose maker drew its own
far copy needs none of this.

The second copy is for the farthest cars. It keeps the lamps of the first and reduces each surface separately.

A scooter is all small pieces, and there are many in a street. `--small` leaves out separate pieces that are no longer than so many millimetres, such as
bolts and letters. `--worst` and `--paint` allow more than 15 and 4 mm. `--without` names finishes to leave out. `--loose` lets shapes with holes, such as
spoked wheels, close them where that saves triangles. Paint, glass and lamps keep theirs.
`--keep` names nodes that may move by 2.5 mm at most, such as the stalks of mirrors, which would leave the mirrors in the air.
"""
import json
import struct
import sys
from pathlib import Path

import meshoptimizer as mo
import numpy as np

from .pack import glb, inside, thin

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


def large(all_, small, lamps, keep=()):
    """Without separate pieces shorter than `small`. Lamps stay: they are what is seen of a bike at night."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    out = []
    for part, finish, v, n, f, seen in all_:
        if finish in lamps or part + "_" + finish in keep:
            out.append((part, finish, v, n, f, seen))
            continue
        _, at = np.unique(np.round(v / 1e-4), axis=0, return_inverse=True)
        t = at.ravel()[f]
        i = np.r_[t[:, 0], t[:, 1]]
        _, piece = connected_components(coo_matrix((np.ones(len(i)), (i, np.r_[t[:, 1], t[:, 2]])), shape=(at.max() + 1,) * 2), directed=False)
        of = piece[t[:, 0]]
        low, high = np.full((of.max() + 1, 3), np.inf), np.full((of.max() + 1, 3), -np.inf)
        for k in range(3):
            np.minimum.at(low, of, v[f[:, k]])
            np.maximum.at(high, of, v[f[:, k]])
        selected = (np.linalg.norm(high - low, axis=1) > small)[of]
        if selected.any(): out.append((part, finish, v, n, f[selected], seen))
    return out


def sloppy(v, i, error):
    """Thinning that does not mind holes: spokes grow together where nobody could tell them apart."""
    size = float(np.ptp(v, axis=0).max())
    out = np.zeros(len(i), np.uint32)
    n = mo.simplify_sloppy(out, i, v.astype(np.float32), target_index_count=max(36, len(i) // 12 * 3), target_error=error / size)
    return out[:n]


def slim(all_, error, fine=(), paint=0.004, loose=False, lamps=(), keep=(), prune=True):
    out = []
    for part, finish, v, n, f, seen in all_:
        off = min(error, paint) if finish in fine or finish in lamps else error
        pinned = part + "_" + finish in keep
        if pinned: off = min(off, 0.0025)
        # Corners of one place are one, or every seam between two directions stays as it is.
        _, first, back = np.unique(np.round(v / 1e-4), axis=0, return_index=True, return_inverse=True)
        flags = mo.SIMPLIFY_PRUNE if prune and not pinned and finish not in lamps else 0
        i = thin(v[first], n[first], back.ravel()[f].astype(np.uint32), seen[first],
                 off, 0.02 * min(1.0, off / 0.01), 0.0, flags)
        if loose and finish not in fine and finish not in lamps and not pinned and len(i) > 180:
            i = sloppy(v[first], i, off)
        i = i.reshape(-1, 3)
        i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
        if not len(i): continue
        v_, n_ = v[first][i], n[first][i]
        # Large triangles show their own direction where a corner's is far off it.
        face = np.cross(v_[:, 1] - v_[:, 0], v_[:, 2] - v_[:, 0])
        # The shader flips back faces. The first corner at a welded seam can belong
        # to the opposite side, so use winding, not a vote of those corners.
        length = np.linalg.norm(face, axis=1)
        valid = length > 2e-11
        if not valid.any(): continue
        face, i, v_, n_ = face[valid] / length[valid, None], i[valid], v_[valid], n_[valid]
        # A narrow bevel's normal or baked shadow can spread over an entire
        # door. Read just inside each broad panel, as pack.write does for seams.
        panel = finish in fine
        threshold = 0.95 if panel else 0.6
        n_ = np.where(((n_ * face[:, None]).sum(2) < threshold)[..., None], face[:, None], n_)
        s_ = inside(v, n, seen, first[i], n_, 0.025) if panel else seen[first][i]
        v_, n_, s_ = v_.reshape(-1, 3), n_.reshape(-1, 3), s_.ravel()
        _, one, again = np.unique(np.c_[np.round(v_, 4), np.round(n_, 2)], axis=0, return_index=True, return_inverse=True)
        shade = s_[one]
        if panel:
            # Shared corners have one shade. Weight by area so a narrow dark seam
            # cannot tint an entire door just because it came first in the file.
            weights = np.repeat(length[valid], 3)
            shade = np.bincount(again.ravel(), s_ * weights) / np.bincount(again.ravel(), weights)
        out.append((part, finish, v_[one], n_[one], again.reshape(-1, 3), None, shade, None))
    return out


def area(v, f):
    a, b, c = v[f].transpose(1, 0, 2)
    return np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2


def plain(source, sheet, keep=()):
    """At 90 m, a few centimetres are about a pixel. Simplify each surface
    separately, keeping lamp outlines and the small panes between pillars."""
    source = list(source)
    roof = max((v[:, 1].max() for _, m, v, *_ in source
                if sheet["finishes"][m]["kind"] in ("paint", "glass")), default=np.inf)
    out = []
    for row in source:
        p, m, v, n, f, seen = row
        kind = sheet["finishes"][m]["kind"]
        original = (p, m, v, n, f, None, seen, None)
        if p + "_" + m in keep or kind == "lamp" or (kind == "glass" and len(f) < 50):
            out.append(original)
            continue
        panel = kind in ("paint", "glass")
        contact = v[:, 1].min() < 0.03
        trim_error = 0.075
        raised = kind == "trim" and v[:, 1].max() > roof + trim_error
        if raised and contact:
            # The same finish on a tyre and a rack must satisfy both constraints.
            out.append(original)
            continue
        if not panel and not contact:
            # Thin bars against the sky can turn into disconnected sheets.
            # Keep just the raised trim and its supports, even when it shares
            # a finish with the grille. pack.compact drops the unused vertices.
            if raised:
                above = v[f, 1].max(axis=1) > roof
                below = slim([(p, m, v, n, f[~above], seen)], trim_error, loose=True) if not above.all() else []
                if below:
                    _, _, w, normals, t, _, shade, _ = below[0]
                    out.append((p, m, np.vstack((w, v)), np.vstack((normals, n)),
                                np.vstack((t, f[above] + len(w))), None, np.r_[shade, seen], None))
                else:
                    out.append((p, m, v, n, f[above], None, seen, None))
            else:
                out.extend(slim([row], trim_error, loose=True))
            continue
        error = {"paint": 0.036, "glass": 0.014}.get(kind, 0.032)
        reduced = slim([row], error, fine={m} if panel else (), paint=error, prune=False)
        # A thin panel can collapse even without pruning. Keep that one surface
        # intact if the reduced mesh loses coverage or floats clear of the road.
        if reduced:
            w, t = reduced[0][2], reduced[0][4]
            if (not panel or area(w, t) >= 0.75 * area(v, f)) and (not contact or w[:, 1].min() < 0.03):
                out.extend(reduced)
                continue
        out.append(original)
    return out


def main(folder, most=6000, small=0.0, worst=0.015, paint=0.004, without=(), loose=False, keep=()):
    whole = list(rows(Path(folder) / "body.glb.bin"))
    sheet = json.loads((Path(folder) / "sheet.json").read_text())
    outside = seen_outside(whole, sheet)
    outside = [r for r in outside if r[1] not in without]
    fine = {name for name, row in sheet["finishes"].items() if row["kind"] in ("paint", "glass")}
    lamps = {name for name, row in sheet["finishes"].items() if row["kind"] == "lamp"}
    if small: outside = large(outside, small, lamps, keep)
    # Most detailed cars hit the error limit before the triangle budget.
    # Test that limit once, and search for better detail only if there is room.
    low, high = 0.0005, worst
    made = slim(outside, high, fine, paint, loose, lamps, keep)
    if sum(len(r[4]) for r in made) < most:
        for _ in range(8):
            middle = (low * high) ** 0.5
            trial = slim(outside, middle, fine, paint, loose, lamps, keep)
            if sum(len(r[4]) for r in trial) > most: low = middle
            else: high, made = middle, trial
    size = glb(made, str(Path(folder) / "far.glb.bin"))
    distant = plain(rows(Path(folder) / "far.glb.bin"), sheet, keep)
    cost = glb(distant, str(Path(folder) / "plain.glb.bin"))
    print(f"plain: {sum(len(r[4]) for r in distant)} triangles, {cost // 1024} KB")
    print(f"{folder}: {sum(len(r[4]) for r in whole)} triangles, {sum(len(r[4]) for r in outside)} of them outside, to {sum(len(r[4]) for r in made)}, {high * 1000:.1f} mm off, {size // 1024} KB")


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
    a = a.parse_args()
    main(a.folder, a.most, a.small / 1000, a.worst / 1000, a.paint / 1000, a.without, a.loose, a.keep)
