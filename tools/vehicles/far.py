"""Light copies of a finished vehicle, for traffic some way off: mid.glb.bin for 10 to 40 m and far.glb.bin beyond.

    python3 -m tools.vehicles.far                          every vehicle in assets/, from the root of this repository. Some three minutes each
    python3 -m tools.vehicles.far assets/cars/model_y      one of them
        --mid 12000 --far 2500                             how many triangles, if not as LEVELS says
        --far-limit 0.0003                               allowed simplification loss at the far distance only
        --kept FOLDER                                      keeps the skins there, and takes them from there while the vehicle has not changed

Nothing has to be said for one vehicle or another. wrap.py casts it in one closed skin that wears what is seen of its finishes, and thin.c takes the edges out of that whose loss
shows least, in place or in direction. Then the directions and shades at the corners that are left are chosen so that what is drawn between them is as close to the full body as can
be, for the corners' own would smear the dark of a shut line over a whole door. Each finish is one node for each wheel, hub and door, wheel-fl_rubber, door-fl_paint and so on, and one
for all the rest, far_paint. Panes stay apart. See parts.py.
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
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import factorized
from scipy.spatial import cKDTree

from .pack import glb
from .parts import panes, whose
from .wrap import C, ptr, spread, unit, wrapped

TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
# How fine the grid is, and how many triangles a copy has: a scooter, a car, a bus.
LEVELS = {"bike": (0.005, dict(mid=6000, far=1500)), "car": (0.0075, dict(mid=12000, far=2500)), "bus": (0.012, dict(mid=14000, far=3500))}
# How many times more a direction counts on paint and glass than elsewhere, see worth(). Less where triangles are short: there outlines and borders would pay for it, and a
# scooter, which is more rims and thin shells than panels, its levers and spokes.
MIRROR = {"bike": dict(mid=3, far=2), "car": dict(mid=12, far=6), "bus": dict(mid=12, far=6)}
# Square metres of lamps of one kind that count no more than any other surface of that size. Smaller ones count more, so that a headlamp is still one from afar.
LAMP = dict(mid=0.12, far=0.5)
# How much more the outermost 8 cm count on a far copy, in front, behind and on either side. Wrecks and hulls are made from it, and its outline has the mirrors.
ENDS = 20
# In looking for the body's direction beside a place on a copy: metres that a point may lie further off if it looks the right way and another does not. On a scooter unlike surfaces lie close.
REACH = {"bike": 0.01, "car": 0.03, "bus": 0.048}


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


def reduce(v, n, f, kind, seen, loud, shine, most, ends=1, turn=0.03, hold=0.1, limit=3e-4):
    """`most` triangles of a skin that somebody sees. loud, shine: see worth(). turn: metres that a direction counts for. hold: how firmly borders keep their line.
    limit: the loss, in square metres times square metres off, that is worse than up to three times as many triangles: a cage of tubes has no lighter copy."""
    side = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
    # What nobody sees must stay inside, so it costs a little; and the floor, below a weight of .1, is not kept at all.
    floor = (side[:, 1] < -0.6) & (v[f].mean(1)[:, 1] < 0.25 * v[:, 1].max())
    weight = np.where(seen > 0.004, np.clip(seen * 4, 0.3, 1) * loud[kind], np.where(floor, 0.06, 0.11)).astype(np.float64)
    # The underside of a bumper mirrors as well, but hardly anybody sees it do so.
    much = 1 + (shine[kind].astype(np.float64) - 1) * np.clip(seen * 2, 0, 1)
    # What stands out farthest meets things first and makes the outline, and a bull bar is only tubes, a mirror a small box on a thin arm: they went before anything else.
    middle, low, high = v[f].mean(1), v.min(0) + 0.08, v.max(0) - 0.08
    weight = np.where((middle[:, 0] < low[0]) | (middle[:, 0] > high[0]) | (middle[:, 2] < low[2]) | (middle[:, 2] > high[2]), weight * ends, weight)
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
    shines = np.ascontiguousarray(much)
    lost = ctypes.c_double()
    left = C().thin(len(v), ptr(x), len(f), ptr(f), ptr(kind), ptr(weight), ptr(shines), len(walls), ptr(walls), ptr(holds), int(most), int(3 * most), ctypes.c_double(limit), ctypes.byref(lost))
    used, f = np.unique(f[:left], return_inverse=True)
    return x[used, :3], unit(x[used, 3:]), f.reshape(-1, 3), kind[:left], lost.value


def nearest(p, side, kind, points, reach):
    """The body's direction at places on a thinned mesh: that of the nearest point of the same finish which looks the same way. side: how the mesh looks there. Where the body has no such finish, side.
    reach: see REACH."""
    P, N, _, K, O, _ = points
    out = side.copy()
    for q in np.unique(kind):
        i, j = np.flatnonzero(kind == q), np.flatnonzero((K == q) & (O > 0.3))
        if len(j): out[i] = N[j][cKDTree(np.c_[P[j], N[j] * reach]).query(np.c_[p[i], side[i] * reach])[1]]
    return out


def corners(v, n, f, kind, points, cell, crease=12, off=0.008):
    """One corner for each finish that meets in a place, and for each side of a crease there: a direction between top and side would be wrong all over both.
    An edge is a crease where the body itself turns by more than `crease` degrees between two places `off` metres to either side. The thinned faces cannot say it: over a round corner
    they meet at large angles though nothing is sharp there, and a crease of ten degrees, which every mirrored line shows, is lost among them."""
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    size, face = np.linalg.norm(face, axis=1), unit(face)
    # Edge by edge: which triangle, from which of its corners to which, numbered three to a triangle.
    of = np.tile(np.arange(len(f)), 3)
    a, b = (np.concatenate([np.arange(len(f)) * 3 + (k + s) % 3 for k in range(3)]) for s in (0, 1))
    at = f.ravel().astype(np.int64)
    key = np.sort(np.c_[at[a], at[b]], 1) @ [len(v), 1]
    o = np.argsort(key, kind="stable")
    twin = np.flatnonzero(key[o][1:] == key[o][:-1])
    i, j = o[twin], o[twin + 1]
    pair = (kind[of[i]] == kind[of[j]]) & (at[a[i]] == at[b[j]])
    i, j = i[pair], j[pair]

    def beside(i):
        t, p, q = of[i], v[at[a[i]]], v[at[b[i]]]
        into = unit(np.cross(face[t], q - p)) * np.minimum(off, size[t] / np.maximum(np.linalg.norm(q - p, axis=1), 1e-9) / 3)[:, None]
        return unit(sum(nearest(p + (q - p) * s + into, face[t], kind[t], points, 2 * cell) for s in (0.25, 0.5, 0.75)))

    # The rim of a thin shell is one too. The body often has no inside there, and answers for both sides with its outside.
    smooth = ((beside(i) * beside(j)).sum(1) > np.cos(np.radians(crease))) & ((face[of[i]] * face[of[j]]).sum(1) > 0.2)
    i, j = i[smooth], j[smooth]
    one, other = np.r_[a[i], b[i]], np.r_[b[j], a[j]]
    w = connected_components(coo_matrix((np.ones(len(one)), (one, other)), shape=(len(at),) * 2), directed=False)[1]
    _, first, w = np.unique(w, return_index=True, return_inverse=True)
    mean = unit(np.stack([np.bincount(w, (face[:, k] * size).repeat(3)) for k in range(3)], 1))
    given = n[at[first]]
    return v[at[first]].astype(np.float32), np.where(((given * mean).sum(1) > 0.9)[:, None], given, mean).astype(np.float32), w.reshape(-1, 3).astype(np.uint32), np.repeat(kind, 3)[first]


def fitted(v, n, f, kind, points, cell, reach, count=400000):
    """Directions and shades for the corners of a thinned mesh, so that what is drawn between them comes as close as can be to the full body."""
    P, N, S, K, O, _ = points
    top = O > 0.3
    P, N, S, K = P[top], N[top], S[top], K[top]
    t = v[f].astype(float)
    of, w = spread(t, count, 3)
    p = (t[of] * w[:, :, None]).sum(1)
    face = unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))[of]
    guide = unit(unit((n[f[of]] * w[:, :, None]).sum(1)) + face)
    want = nearest(p, guide, kind[f[of, 0]], points, reach)
    # What looks more than 37 degrees off the thinned face is another layer: the inside of a thin shell has no surface of its own in the body.
    sure = ((want * face).sum(1) > 0.8).astype(float)
    # The shade of some centimetres round a point, for the dark of a gap is a hair wide and would be spread over a door. A fifth of the places is enough for it.
    shade, some = np.ones(len(p)), np.arange(len(p)) % 5 == 0
    for q in np.unique(kind):
        i, j = np.flatnonzero((kind[f[of, 0]] == q) & some), np.flatnonzero(K == q)
        if not len(j) or not len(i): continue
        few = j[:: 8 if len(j) > 400 else 1]
        d, k = cKDTree(np.c_[P[few], N[few] * 4 * cell]).query(np.c_[p[i], guide[i] * 4 * cell], k=min(16, len(few)))
        shade[i] = np.percentile(S[few][k.reshape(len(i), -1)], 60, 1)

    def best(use, off, wish, rest):
        # What each corner says for itself (rest) counts as much as a tenth of one place in 80,000.
        A = coo_matrix((w[use].ravel(), (np.repeat(np.arange(use.sum()), 3), f[of[use]].ravel())), shape=(use.sum(), len(v))).tocsr()
        hold = 0.1 * use.sum() / 80000
        solve = factorized((A.T @ diags(off[use]) @ A + hold * identity(len(v))).tocsc())
        return np.stack([solve(A.T @ (off[use] * wish[use][:, k]) + hold * rest(A)[:, k]) for k in range(wish.shape[1])], 1)

    mean = lambda A: (np.asarray(A.T @ shade[some]).ravel() / np.maximum(np.asarray(A.sum(0)).ravel(), 1e-9))[:, None]
    return unit(best(np.ones(len(p), bool), sure, want, lambda A: n)), np.clip(best(some, sure, shade[:, None], mean)[:, 0], 0, 1)


def worth(skin, sheet, mirror, lamp):
    """What a loss on each finish counts for, and how many times more its direction counts, for what mirrors.
    A panel may be a millimetre off and nobody sees it, but half a degree bends what it mirrors, and from one triangle to the next that looks crumpled. So paint and glass get their
    triangles from what does not mirror: tyres, wheel houses, unpainted plastic. Only the direction is raised, else stripes, badges and outlines would pay for it."""
    v, _, f, kind, points, _ = skin
    area = np.maximum(np.bincount(kind, np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2, len(points[5])), 1e-6)
    loud, shine = np.ones(len(area)), np.ones(len(area))
    for i, name in enumerate(points[5]):
        finish = sheet["finishes"].get(name, {})
        # By night the lamps are what is seen, and the smaller one is the sooner it would go.
        if finish.get("kind") == "lamp": loud[i] = np.clip(lamp / area[i], 1, 60)
        elif finish.get("kind") in ("paint", "glass") and not finish.get("lamp"): loud[i], shine[i] = max(mirror / 6, 1), mirror
        elif finish.get("rough", 1) < 0.25 and finish.get("metal", 0) < 0.5 and area[i] > 0.3: loud[i], shine[i] = max(mirror / 6, 1), mirror / 2
    return loud, shine


def crumpled(v, n, f, kind, points, reach, shine, many=12):
    """How a copy mirrors, in degrees, over what mirrors: how far its direction is off the body's, and the jump, which is how much the mean error of a triangle differs from that of
    the next one across an edge that is drawn smooth. Of each the middle and the worst tenth, by area. The jump is what the eye sees: a panel that leans half a degree as a whole
    mirrors a street a little further along, but one whose triangles lean half a degree each their own way mirrors it in shards."""
    on = shine[kind[f[:, 0]]] > 1
    if not on.any(): return (0.0, 0.0), (0.0, 0.0)
    f = f[on]
    t = v[f].astype(float)
    across = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    size = np.linalg.norm(across, axis=1)
    w = np.random.default_rng(1).dirichlet((1.5, 1.5, 1.5), many)
    at, side = np.einsum("ki,tij->tkj", w, t).reshape(-1, 3), unit(np.einsum("ki,tij->tkj", w, n[f].astype(float)).reshape(-1, 3))
    off = np.degrees(side - nearest(at, side, np.repeat(kind[f[:, 0]], many), points, reach))
    of = np.tile(np.arange(len(f)), 3)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).astype(np.int64), 1) @ [len(v), 1]
    o = np.argsort(e, kind="stable")
    twin = np.flatnonzero(e[o][1:] == e[o][:-1])
    a, b, mean = of[o[twin]], of[o[twin + 1]], off.reshape(-1, many, 3).mean(1)

    def share(x, weight):
        o = np.argsort(x)
        up = np.cumsum(weight[o])
        return tuple(float(x[o][min(np.searchsorted(up, up[-1] * p), len(x) - 1)]) for p in (0.5, 0.9)) if len(x) else (0.0, 0.0)

    return share(np.linalg.norm(off, axis=1), np.repeat(size, many)), share(np.linalg.norm(mean[a] - mean[b], axis=1), np.minimum(size[a], size[b]))


def traffic_lamps(rows, sheet):
    """Positions of exterior light sources, including inherited ones on a taxi."""
    lamps = {}
    for _, m, v, *_ in rows:
        if m.startswith(("beam", "drl", "turn-", "brake", "tail", "reverse")) and sheet["finishes"].get(m, {}).get("kind") == "lamp":
            lamps.setdefault(m, []).append(v)
    return {m: np.vstack(parts) for m, parts in lamps.items()}


def missing_lamps(whole, made, sheet):
    """Check both sides of a paired lamp. Ignore a 5 cm strip at the centre
    so shifting a centre stop light slightly does not count as losing a side."""
    original, copy = traffic_lamps(whole, sheet), traffic_lamps(made, sheet)
    lost = {}
    for m, points in original.items():
        if m not in copy:
            lost[m] = [False, True]
        elif points[:, 0].min() < -.05 and points[:, 0].max() > .05:
            x = copy[m][:, 0]
            if x.min() >= 0:
                lost[m] = [False]
            elif x.max() <= 0:
                lost[m] = [True]
    return lost


def keep_lamps(made, whole, sheet):
    """Where thinning lost a lamp or half a pair, give it existing facets of the skin.

    Partition by side for a pair sharing one finish. The six centimetre search
    limit is an estimate for the thickness of a cover plus thinning error.
    Keep the closest patches, never claim glass, wheels or another
    light. This keeps the same closed surface, budget and vertex shading.
    """
    missing = missing_lamps(whole, made, sheet)
    if not missing:
        return made
    spare = []
    for i, (group, m, v, n, f, *_) in enumerate(made):
        if group != "far" or sheet["finishes"].get(m, {}).get("kind") in ("lamp", "glass", "inside"):
            continue
        a, b, c = v[f].transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        spare.extend((i, j, p, size) for j, (p, size) in enumerate(zip((a + b + c) / 3, area)) if size > 1e-11)
    if not spare:
        return made
    centres = np.array([p for _, _, p, _ in spare])
    areas = np.array([a for _, _, _, a in spare])
    taken = np.zeros(len(spare), bool)
    changed = {}
    # Sample the interior too. A flat lens may have no vertices between its edges.
    weights = np.array([(i, j, 8-i-j) for i in range(9) for j in range(9-i)]) / 8
    for m in sorted(missing):
        source = np.vstack([v[f] for _, finish, v, _, f, *_ in whole if finish == m])
        samples = (weights @ source).reshape(-1, 3)
        for right in missing[m]:
            points = samples[(samples[:, 0] >= 0) == right]
            if not len(points):
                continue
            gap = cKDTree(points).query(centres)[0]
            eligible = ~taken & ((centres[:, 0] >= 0) == right) & (gap < .06)
            if not eligible.any():
                continue
            # A large triangle can wash out a small indicator. Prefer faces
            # with comparable dimensions. Follow long, narrow strips too.
            score = gap + .075 * np.sqrt(areas)
            closest = np.argmin(np.where(eligible, score, np.inf))
            use = eligible & (score <= min(.023, score[closest] + .013))
            use[closest] = True
            taken |= use
            for k in np.flatnonzero(use):
                i, j, _, _ = spare[k]
                if i not in changed:
                    changed[i] = np.full(len(made[i][4]), made[i][1], dtype=object)
                changed[i][j] = m
    out, patches = [], {}
    for i, row in enumerate(made):
        if i not in changed:
            if row[0] == "far" and row[1] in missing:
                patches.setdefault(row[:2], []).append((row[2], row[3], row[4], row[6]))
            else:
                out.append(row)
            continue
        g, m, v, n, f, uv, seen, day = row
        assert uv is None and day is None
        for finish in sorted(set(changed[i])):
            used, inv = np.unique(f[changed[i] == finish], return_inverse=True)
            patches.setdefault((g, finish), []).append((v[used], n[used], inv.reshape(-1, 3), seen[used]))
    for (group, finish), pieces in patches.items():
        v, n, f, shade = zip(*pieces)
        offsets = np.cumsum([0] + [len(q) for q in v[:-1]])
        tri = np.vstack([q + off for q, off in zip(f, offsets)]).astype(np.uint32)
        out.append((group, finish, np.vstack(v), np.vstack(n), tri, None, np.concatenate(shade), None))
    return out


def main(path, levels={}, kept=None, said=print, fine=1, far_limit=None):
    """Writes the copies of the vehicle in that folder. levels: {"mid": triangles}, for others than LEVELS says. fine: a share of the points that a vehicle is asked at, enough for a small shape."""
    if far_limit is not None and (not np.isfinite(far_limit) or far_limit <= 0):
        raise ValueError("The far loss limit must be positive and finite")
    path = Path(path)
    whole, sheet, own = folder(path)
    size = sheet.get("size", [4])[0]
    group = "bike" if "rider" in sheet else "bus" if size > 6 else "car"
    cell, usual = LEVELS[group]
    keep = Path(kept) / (path.name + ".skin") if kept else None
    under = path.resolve().parent / sheet.get("base", path.name)
    files = [q for q in (path / "body.glb.bin", path / "extra.glb.bin", path / "sheet.json", under / "body.glb.bin") if q.exists()]
    outside, sheet, back = panes([r for r in whole if sheet["finishes"].get(r[1], {}).get("kind") != "inside"], sheet)
    if keep and keep.exists() and all(q.stat().st_mtime < keep.stat().st_mtime for q in files): skin = pickle.loads(keep.read_bytes())
    else:
        skin = wrapped(outside, sheet, cell, fine=fine)
        if keep: keep.write_bytes(pickle.dumps(skin))
    v, n, f, kind, points, seen = skin
    # How far its metal reaches, for whoever wrecks it: a bull bar or a rack on the roof is too thin for a copy, but a wall meets it first.
    metal = np.concatenate([np.asarray(r[2])[np.unique(r[4])] for r in whole if sheet["finishes"].get(r[1], {}).get("kind", "trim") in ("paint", "trim") and sheet.get("parts", {}).get(r[0], {}).get("role") not in ("wheel", "hub", "steering")])
    box = [[round(float(q), 4) for q in side] for side in (metal.min(0), metal.max(0))]
    line = f"{path.name}: {sum(len(r[4]) for r in whole)} triangles"
    for level, most in {**usual, **levels}.items():
        loud, shine = worth(skin, sheet, MIRROR[group][level], LAMP[level])
        opts = {"limit": far_limit} if level == "far" and far_limit is not None else {}
        a, b, t, k, lost = reduce(v, n, f, kind, seen, loud, shine, most, ENDS if level == "far" else 1, **opts)
        a, b, t, k = corners(a, b, t, k, points, cell)
        b, s = fitted(a, b, t, k, points, cell, REACH[group], int(400000 * fine))
        jump = crumpled(a, b, t, k, points, REACH[group], shine)[1]
        made, kinds, node = [], k[t[:, 0]], whose(a, t, k[t[:, 0]], points[5], outside, sheet, back, REACH[group])
        finish = np.array([back.get(q, ("", q))[1] for q in points[5]], object)[kinds]
        for part, look in sorted(set(zip(node, finish))):
            assert not any(fnmatchcase(part + "_" + look, w) for w in sheet.get("without", [])), f"{part}_{look} would be left out again"
            used, mine = np.unique(t[(node == part) & (finish == look)], return_inverse=True)
            made.append((part, look, a[used].astype(np.float32), b[used].astype(np.float32), mine.reshape(-1, 3).astype(np.uint32), None, s[used].astype(np.float32), None))
        counts = {}
        size = glb(keep_lamps(made, whole, sheet), path / (level + ".glb.bin"), {"box": box}, counts=counts)
        line += f", {level} {sum(counts.values())} (loss {lost:.1e}, jumps by {jump[0]:.2f} degrees and {jump[1]:.2f} for a tenth) in {size // 1024} KB"
    said(line, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folders", nargs="*")
    a.add_argument("--mid", type=int)
    a.add_argument("--far", type=int)
    a.add_argument("--far-limit", type=float)
    a.add_argument("--kept")
    a, old = a.parse_known_args()
    # It used to take a number and a dozen options for each vehicle.
    if old: print("Not needed any more:", *old)
    folders = [q for q in a.folders if Path(q, "sheet.json").exists()]
    if a.folders and not folders: raise SystemExit(f"No sheet.json in {a.folders[0]}")
    for one in folders or sorted(str(p.parent) for kind in ("cars", "bikes") for p in Path("assets", kind).glob("*/sheet.json")):
        main(one, {k: q for k, q in (("mid", a.mid), ("far", a.far)) if q}, a.kept, far_limit=a.far_limit)
