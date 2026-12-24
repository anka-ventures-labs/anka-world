"""Light copies of a finished vehicle, for traffic some way off: mid.glb.bin for 10 to 40 m and far.glb.bin beyond.

    python3 -m tools.vehicles.far                          every vehicle in assets/, from the root of this repository. Some three minutes each
    python3 -m tools.vehicles.far assets/cars/model_y      one of them
        --mid 12000 --far 2500                             how many triangles, if not as LEVELS says
        --kept FOLDER                                      keeps the skins there, and takes them from there while the vehicle has not changed

Nothing has to be said for one vehicle or another. wrap.py casts it in one closed skin that wears what is seen of its finishes, and thin.c takes the edges out of that whose loss
shows least, in place or in direction. Then the directions and shades at the corners that are left are chosen so that what is drawn between them is as close to the full body as can
be, for the corners' own would smear the dark of a shut line over a whole door. Each finish is one node, far_paint, far_trim and so on.
A folder that builds on another (`base` in its sheet, see addons/anka_world/vehicles/folder.gd) gets whole copies of its own, since a stripe lies in the skin and not on it.
"""
import argparse
import ctypes
import json
import pickle
import struct
from fnmatch import fnmatchcase
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, identity
from scipy.sparse.linalg import factorized
from scipy.spatial import cKDTree

from .pack import glb
from .wrap import C, ptr, spread, unit, wrapped

TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
# How fine the grid is, and how many triangles a copy has: a scooter, a car, a bus.
LEVELS = {"bike": (0.005, dict(mid=6000, far=1500)), "car": (0.0075, dict(mid=12000, far=2500)), "bus": (0.012, dict(mid=14000, far=3500))}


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


def reduce(v, n, f, kind, seen, loud, most, turn=0.03, hold=0.1, limit=2e-4):
    """`most` triangles of a skin that somebody sees. loud: what a loss on each finish counts for. turn: metres that a direction counts for. hold: how firmly borders keep their line.
    limit: the loss, in square metres times square metres off, that is worse than up to three times as many triangles: a cage of tubes has no lighter copy."""
    side = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
    # What nobody sees must stay inside, so it costs a little; and the floor, below a weight of .1, is not kept at all.
    floor = (side[:, 1] < -0.6) & (v[f].mean(1)[:, 1] < 0.25 * v[:, 1].max())
    weight = np.where(seen > 0.004, np.clip(seen * 4, 0.3, 1) * loud[kind], np.where(floor, 0.06, 0.11)).astype(np.float64)
    x, f, kind = np.ascontiguousarray(np.c_[v, n * turn].astype(np.float64)), np.ascontiguousarray(f.astype(np.int32)).copy(), kind.astype(np.int32).copy()
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).astype(np.int64)
    of, key = np.tile(np.arange(len(f)), 3), np.sort(e, 1) @ [len(v), 1]
    o = np.argsort(key, kind="stable")
    first = np.flatnonzero(np.r_[True, key[o][1:] != key[o][:-1]])
    times = np.diff(np.r_[first, len(o)])
    low, high = np.minimum.reduceat(kind[of[o]], first), np.maximum.reduceat(kind[of[o]], first)
    border = o[np.repeat((times == 1) | (low != high), times)]
    # Where two faces meet at more than a right angle an edge is sharp: thin things, such as a mirror's rim, would shrink along themselves.
    a, b = o[first[times == 2]], o[first[times == 2] + 1]
    sharp = (side[of[a]] * side[of[b]]).sum(1) < 0.35
    sharp = np.r_[a[sharp], b[sharp]]
    at = np.r_[border, sharp]
    walls, holds = np.ascontiguousarray(np.c_[e[at], of[at]].astype(np.int32)), np.ascontiguousarray(weight[of[at]] * hold * np.r_[np.ones(len(border)), np.full(len(sharp), 0.3)])
    lost = ctypes.c_double()
    left = C().thin(len(v), ptr(x), len(f), ptr(f), ptr(kind), ptr(weight), len(walls), ptr(walls), ptr(holds), int(most), int(3 * most), ctypes.c_double(limit), ctypes.byref(lost))
    used, f = np.unique(f[:left], return_inverse=True)
    return x[used, :3], unit(x[used, 3:]), f.reshape(-1, 3), kind[:left], lost.value


def corners(v, n, f, kind):
    """One corner for each finish that meets in a place, and for each side of a crease there: a direction between top and side would be wrong all over both."""
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    size, face = np.repeat(np.linalg.norm(face, axis=1), 3), np.repeat(unit(face), 3, 0)
    own = np.unique(f.ravel().astype(np.int64) * 256 + np.repeat(kind, 3), return_inverse=True)[1]
    side = np.zeros(len(own), np.int64)
    for k in (1, 2):      # whatever lies more than 35 degrees off the largest face round a place is another side, twice over
        w = np.unique(own * 4 + side, return_inverse=True)[1]
        big = np.zeros(w.max() + 1)
        np.maximum.at(big, w, size)
        lead = np.zeros((len(big), 3))
        lead[w[size == big[w]]] = face[size == big[w]]
        side = np.where((side == k - 1) & ((face * lead[w]).sum(1) < 0.82), k, side)
    _, first, w = np.unique(own * 4 + side, return_index=True, return_inverse=True)
    mean = np.stack([np.bincount(w, face[:, k] * size) for k in range(3)], 1)
    at = f.ravel()[first]
    given = n[at]
    return v[at].astype(np.float32), np.where(((given * unit(mean)).sum(1) > 0.82)[:, None], given, unit(mean)).astype(np.float32), w.reshape(-1, 3).astype(np.uint32), np.repeat(kind, 3)[first]


def fitted(v, n, f, kind, points, cell, count=80000):
    """Directions and shades for the corners of a thinned mesh, so that what is drawn between them comes as close as can be to the full body."""
    P, N, S, K, O, _ = points
    top = O > 0.3
    P, N, S, K = P[top], N[top], S[top], K[top]
    t = v[f].astype(float)
    of, w = spread(t, count, 3)
    p = (t[of] * w[:, :, None]).sum(1)
    face = unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))[of]
    guide = unit(unit((n[f[of]] * w[:, :, None]).sum(1)) + face)
    want, shade, sure = guide.copy(), np.ones(len(p)), np.zeros(len(p))
    for q in np.unique(kind):
        i, j = np.flatnonzero(kind[f[of, 0]] == q), np.flatnonzero(K == q)
        if not len(j): continue
        d, k = cKDTree(np.c_[P[j], N[j] * 2 * cell]).query(np.c_[p[i], guide[i] * 2 * cell], k=min(4, len(j)))
        k = k.reshape(len(i), -1)
        want[i] = unit(N[j][k].mean(1))
        # The shade of some centimetres round a point, for the dark of a gap is a hair wide and would be spread over a door.
        few = j[:: 8 if len(j) > 400 else 1]
        d, k = cKDTree(np.c_[P[few], N[few] * 4 * cell]).query(np.c_[p[i], guide[i] * 4 * cell], k=min(16, len(few)))
        shade[i] = np.percentile(S[few][k.reshape(len(i), -1)], 60, 1)
        sure[i] = (want[i] * face[i]).sum(1) > 0.5
    A = coo_matrix((w.ravel(), (np.repeat(np.arange(len(p)), 3), f[of].ravel())), shape=(len(p), len(v))).tocsr()
    W = coo_matrix((sure, (np.arange(len(p)),) * 2), shape=(len(p),) * 2).tocsr()
    solve = factorized((A.T @ W @ A + 0.1 * identity(len(v))).tocsc())
    s0 = np.asarray(A.T @ shade).ravel() / np.maximum(np.asarray(A.sum(0)).ravel(), 1e-9)
    return unit(np.stack([solve(A.T @ (sure * want[:, k]) + 0.1 * n[:, k]) for k in range(3)], 1)), np.clip(solve(A.T @ (sure * shade) + 0.1 * s0), 0, 1)


def main(path, levels={}, kept=None, said=print):
    """Writes the copies of the vehicle in that folder. levels: {"mid": triangles}, for others than LEVELS says."""
    path = Path(path)
    whole, sheet, own = folder(path)
    size = sheet.get("size", [4])[0]
    cell, usual = LEVELS["bike" if "rider" in sheet else "bus" if size > 6 else "car"]
    keep = Path(kept) / (path.name + ".skin") if kept else None
    under = path.resolve().parent / sheet.get("base", path.name)
    files = [q for q in (path / "body.glb.bin", path / "extra.glb.bin", path / "sheet.json", under / "body.glb.bin") if q.exists()]
    if keep and keep.exists() and all(q.stat().st_mtime < keep.stat().st_mtime for q in files): skin = pickle.loads(keep.read_bytes())
    else:
        skin = wrapped([r for r in whole if sheet["finishes"].get(r[1], {}).get("kind") != "inside"], sheet, cell)
        if keep: keep.write_bytes(pickle.dumps(skin))
    v, n, f, kind, points, seen = skin
    # By night the lamps are what is seen, and the smaller one is the sooner it would go.
    area = np.bincount(kind, np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2, len(points[5]))
    loud = np.array([np.clip(0.03 / max(a, 1e-6), 1, 60) if sheet["finishes"].get(q, {}).get("kind") == "lamp" else 1.0 for q, a in zip(points[5], area)])
    line = f"{path.name}: {sum(len(r[4]) for r in whole)} triangles"
    for level, most in {**usual, **levels}.items():
        a, b, t, k, lost = reduce(v, n, f, kind, seen, loud, most)
        a, b, t, k = corners(a, b, t, k)
        b, s = fitted(a, b, t, k, points, cell)
        made = []
        for q in np.unique(k):
            mine = t[k[t[:, 0]] == q]
            used, mine = np.unique(mine, return_inverse=True)
            made.append(("far", points[5][q], a[used].astype(np.float32), b[used].astype(np.float32), mine.reshape(-1, 3).astype(np.uint32), None, s[used].astype(np.float32), None))
        line += f", {level} {len(t)} (loss {lost:.1e}) in {glb(made, str(path / (level + '.glb.bin'))) // 1024} KB"
    said(line, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folders", nargs="*")
    a.add_argument("--mid", type=int)
    a.add_argument("--far", type=int)
    a.add_argument("--kept")
    a, old = a.parse_known_args()
    # It used to take a number and a dozen options for each vehicle.
    if old: print("Not needed any more:", *old)
    folders = [q for q in a.folders if Path(q, "sheet.json").exists()]
    if a.folders and not folders: raise SystemExit(f"No sheet.json in {a.folders[0]}")
    for one in folders or sorted(str(p.parent) for kind in ("cars", "bikes") for p in Path("assets", kind).glob("*/sheet.json")):
        main(one, {k: q for k, q in (("mid", a.mid), ("far", a.far)) if q}, a.kept)
