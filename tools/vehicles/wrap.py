"""One closed skin round a whole vehicle: what far.py thins to a light copy.

A body is hundreds of panels, lamps and trims with gaps between them and layers under them. Thinned one by one they part, turn over and let through what lies beneath. So the
vehicle is first cast in one piece on a fine grid: gaps are closed, cabins filled, nothing lies under anything. Then the cast is laid back onto the real surface, and takes finishes,
directions and shade from what is seen there.
"""
import ctypes
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

unit = lambda q: q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-12)
ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
_lib = None


def C():
    """thin.c, compiled when it is first asked for."""
    global _lib
    if _lib is None:
        out = Path(tempfile.mkdtemp()) / "thin.so"
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", out, Path(__file__).with_name("thin.c"), "-lm"], check=True)
        _lib = ctypes.CDLL(str(out))
    return _lib


def sides(turn, up):
    """The way to an eye so many degrees round and up, and what is right and up for it."""
    a, u = np.radians(turn), np.radians(up)
    way, x = np.array([np.sin(a) * np.cos(u), np.sin(u), np.cos(a) * np.cos(u)]), np.array([np.cos(a), 0, -np.sin(a)])
    return tuple(q.astype(np.float32).copy() for q in (way, x, np.cross(way, x)))


def spread(t, count, seed=1):
    """count points spread evenly over triangles, after one in each: which triangle, and the shares of its corners."""
    size = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    dice = np.random.default_rng(seed)
    of = np.concatenate([np.arange(len(t)), dice.choice(len(t), count, p=size / size.sum())])
    a, b = dice.random((2, len(of)))
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    return of, np.c_[1 - a - b, a, b]


def bare(all_, sheet, cell=0.006, count=5_000_000):
    """How much each triangle is seen: of those of 41 sides that it faces, the share that see it. Clear covers of lamps hide nothing. One array a row, or None for a cover."""
    looks = sheet["finishes"]
    clear = [looks[r[1]]["kind"] == "glass" and (looks[r[1]].get("lamp") or looks[r[1]].get("passes", 0) > 0.8) for r in all_]
    t = np.concatenate([r[2][r[4]] for r, off in zip(all_, clear) if not off]).astype(float)
    face = unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    of, w = spread(t, count)
    points = (t[of] * w[:, :, None]).sum(1)
    saw, could, of, points = np.zeros(len(t)), np.zeros(len(t)), of.astype(np.int32), points.astype(np.float32)
    for turn, up in [(a + u, u) for u in (2, 12, 28, 55) for a in range(0, 360, 36)] + [(0, 90)]:
        way, x, y = sides(turn, up)
        p, q = points @ (x / cell), points @ (y / cell)
        p, q = (p - p.min()).astype(np.int32), (q - q.min()).astype(np.int32)
        wide = int(q.max()) + 1
        slant = np.abs(face @ way)
        slack = np.where(slant > 0.15, cell * (0.7 + 0.7 / np.maximum(slant, 0.15)), np.nan).astype(np.float32)
        size = (int(p.max()) + 1) * wide
        C().sight(len(of), ptr(p * wide + q), ptr(points @ way), ptr(slack), ptr(of), size, ptr(np.empty(size, np.float32)), ptr(saw), ptr(could))
    share, out, first = saw / np.maximum(could, 1), [], 0
    for r, off in zip(all_, clear):
        out.append(None if off else share[first:first + len(r[4])])
        first += 0 if off else len(r[4])
    return out


def nearest(tree, at, k, reach):
    """As tree.query, but nothing is looked for past `reach`: far from everything that would take a hundred times as long. What finds nothing gets number 0 at an endless distance."""
    d, i = tree.query(at, k=k, distance_upper_bound=reach, eps=0.05)
    return d, np.where(np.isfinite(d), i, 0)


def cloud(rows, share, need, gap):
    """Points on all that shows, about `gap` apart: places, directions, shades, finish and how well each is seen."""
    kinds = sorted({r[1] for r in rows})
    P, N, S, K, O = [], [], [], [], []
    for r, s in zip(rows, share):
        if s is None: continue
        f, s = r[4][s > need], s[s > need]
        if not len(f): continue
        t = r[2][f].astype(float)
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2
        of, w = spread(t, int(area / gap**2) + 1, len(P))
        P.append((t[of] * w[:, :, None]).sum(1)); N.append(unit((r[3][f][of] * w[:, :, None]).sum(1))); S.append((r[5][f][of] * w).sum(1)); K.append(np.full(len(of), kinds.index(r[1]))); O.append(s[of])
    return (*(np.concatenate(q) for q in (P, N, S, K, O)), kinds)


def uncovered(points, cell):
    """Without the points that another finish lies on, such as paint under a stripe."""
    P, N, S, K, O, kinds = points
    d, i = cKDTree(P).query(P, k=9, distance_upper_bound=1.3 * cell)
    there = np.isfinite(d)
    i = np.where(there, i, 0)
    way = P[i] - P[:, None]
    up = (way * N[:, None]).sum(2)
    aside = np.sqrt(np.maximum((way**2).sum(2) - up**2, 0))
    over = there & (K[i] != K[:, None]) & (up > 0.0003) & (aside < 0.5 * cell) & ((N[i] * N[:, None]).sum(2) > 0.8)
    keep = ~over.any(1)
    return P[keep], N[keep], S[keep], K[keep], O[keep], kinds


def open_air(P, low, size, cell, least=4):
    """Which cubes of a coarse grid `least` of 91 sides look through, past everything that shows. What fewer glimpse, such as the inside of a tyre, is filled. A cabin or a boot is none of them, whatever hole leads in."""
    air = np.zeros(size, np.uint8)
    P, low, size = P.astype(np.float32).copy(), low.astype(np.float32), np.array(size, np.int32)
    for turn, up in [(a + abs(u), u) for u in (1, 7, 18, 34, 58) for a in range(0, 360, 20)] + [(0, 90)]:
        way, x, y = sides(turn, up)
        at = np.stack([P @ x, P @ y], 1) / cell
        first = (at.min(0) - 2).astype(np.float32)
        high, wide = (at.max(0) - first + 3).astype(int)
        C().past(ptr(low), ctypes.c_float(cell), ptr(size), ptr(way), ptr(x), ptr(y), len(P), ptr(P), ptr(first), int(high), int(wide), ptr(np.empty(high * wide, np.float32)), ptr(air))
    return air >= least


def skin(P, cell, close=1):
    """The outer surface of a cloud of points, on a grid: slits narrower than some two cells are closed and what is shut in is filled. Returns (places, triangles), turned outwards."""
    low = P.min(0) - cell * (close + 2)
    at = ((P - low) / cell).astype(int)
    full = np.zeros(at.max(0) + close + 3, bool)
    full[tuple(at.T)] = True
    box = np.ones((3, 3, 3), bool)
    full = ndimage.binary_closing(full, box) | full      # points fall unevenly, and a thin shell would have pinholes
    thick = ndimage.binary_dilation(full, box, close)
    air = ndimage.label(~thick)[0]
    air = air == air[0, 0, 0]
    # From where some side looks, the air reaches some cells farther, but through no panel.
    half = open_air((low + (np.argwhere(full) + 0.5) * cell).astype(np.float32), low, tuple(-(-n // 3) for n in full.shape), 3 * cell)
    for k in range(3): half = np.repeat(half, 3, k)
    half = half[:full.shape[0], :full.shape[1], :full.shape[2]] & air
    air = ndimage.binary_dilation(half, None, 10, mask=air)
    solid = ~ndimage.binary_dilation(air, box, close) | full
    for k in range(3):
        for end in (0, 1, -1, -2): solid[tuple(end if j == k else slice(None) for j in range(3))] = False
    name, many = ndimage.label(~solid)      # bubbles that are left inside
    solid |= (name != name[0, 0, 0]) & (name > 0)
    del air, thick, half, name
    # Surface nets: one corner in each cube of eight cells that are not alike, one square for each pair of neighbours that differ.
    size = solid.shape
    flat = lambda q: np.ravel_multi_index(tuple(q.T), size)
    squares = []
    for k in range(3):
        a = np.take(solid, range(size[k] - 1), k)
        b = np.take(solid, range(1, size[k]), k)
        u, v = np.eye(3, dtype=int)[(k + 1) % 3], np.eye(3, dtype=int)[(k + 2) % 3]
        for side, where in ((1, a & ~b), (0, ~a & b)):
            c = np.argwhere(where)
            q = np.stack([flat(c), flat(c - u), flat(c - u - v), flat(c - v)], 1)
            squares.append(q[:, ::-1] if side == 0 else q)
    q = np.concatenate(squares)
    names, q = np.unique(q, return_inverse=True)
    q = q.reshape(-1, 4)
    corner = np.stack(np.unravel_index(names, size), 1)
    # Its place: the middle of where the edges of its cube change.
    total, times = np.zeros((len(names), 3)), np.zeros(len(names))
    eight = [np.array([i, j, k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    is_ = [solid[tuple((corner + e).T)] for e in eight]
    for i in range(8):
        for j in range(i + 1, 8):
            if np.abs(eight[i] - eight[j]).sum() == 1:
                on = is_[i] != is_[j]
                total[on] += (eight[i] + eight[j]) / 2
                times[on] += 1
    place = low + (corner + 0.5 + total / np.maximum(times, 1)[:, None]) * cell
    return place, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])


def neighbours(f, n):
    i, j = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).T
    A = coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    return A


def beside(f):
    """Pairs of triangles that share an edge."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1).astype(np.int64)
    key, of = e[:, 0] * (e.max() + 1) + e[:, 1], np.tile(np.arange(len(f)), 3)
    o = np.argsort(key, kind="stable")
    same = key[o][1:] == key[o][:-1]
    return of[o][:-1][same], of[o][1:][same]


def calmed(f, n, kind, loud, rounds=3):
    """Each triangle takes the finish that most of its surroundings have, so that a border is a line and no saw. loud: how much a triangle of each finish says; narrow bright things would drown otherwise."""
    # Only near a border can anything change.
    low, high = np.full(n, 1 << 30), np.full(n, -1)
    np.minimum.at(low, f.ravel(), np.repeat(kind, 3))
    np.maximum.at(high, f.ravel(), np.repeat(kind, 3))
    mixed = low != high
    for _ in range(rounds): mixed[f[mixed[f].any(1)].ravel()] = True
    here = np.flatnonzero(mixed[f].any(1))
    used, t = np.unique(f[here], return_inverse=True)
    t, own = t.reshape(-1, 3), kind[here]
    many, best, out = np.bincount(t.ravel(), minlength=len(used)), np.full(len(t), -1.0), own.copy()
    for k in np.unique(own):
        q = (own == k) * loud[k]
        for _ in range(rounds): q = (np.bincount(t.ravel(), np.repeat(q, 3), len(used)) / np.maximum(many, 1))[t].mean(1)
        out[q > best] = k
        best = np.maximum(best, q)
    kind = kind.copy()
    # The rim of this strip has not all its neighbours, and lies far from any border.
    kind[here] = out
    return kind


def patches(f, v, kind, least, many):
    """Finishes in patches of a sensible size: one smaller than least[finish] square metres takes the finish round it."""
    a, b = beside(f)
    size = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    for _ in range(6):
        same = kind[a] == kind[b]
        patch = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(len(f),) * 2), directed=False)[1]
        area = np.bincount(patch, size)
        poor = area[patch] < least[kind]
        if not poor.any(): break
        i, j = np.r_[a[~same], b[~same]], np.r_[b[~same], a[~same]]
        ok = poor[i] & (area[patch[j]] > area[patch[i]])
        votes = coo_matrix((np.ones(ok.sum()), (patch[i[ok]], kind[j[ok]])), shape=(patch.max() + 1, many)).tocsr()
        best, some = np.asarray(votes.argmax(1)).ravel(), np.asarray(votes.sum(1)).ravel() > 0
        change = poor & some[patch]
        if not change.any(): break
        kind = np.where(change, best[patch], kind)
    return kind


def wrapped(rows, sheet, cell, need=0.10, fine=1):
    """(places, directions, triangles, finish of each triangle, the cloud). fine: how many of the points that a vehicle is asked at, as a share."""
    share = bare(rows, sheet, cell, int(5_000_000 * fine))
    P, N, S, K, O, kinds = seen_ = uncovered(cloud(rows, share, need, cell * 0.5), cell)
    v, f = skin(cloud(rows, [None if s is None else s * 0 + 1 for s in share], 0, cell * 0.45)[0], cell)      # whatever is opaque makes the solid, seen or not
    n = unit(np.stack([np.bincount(f.ravel(), np.repeat(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, k], 3), len(v)) for k in range(3)], 1))
    seen = bare([("x", "x", v, n, f, np.ones(len(v)))], {"finishes": {"x": {"kind": "trim"}}}, cell * 1.5, int(3_000_000 * fine))[0]
    for _ in range(3): n = unit(n + neighbours(f, len(v)) @ n * 0.2)
    # Onto the real surface, along its own direction, so that corners stay evenly spread.
    top = O > 0.25
    tree, near = cKDTree(np.c_[P[top], N[top] * cell]), np.c_[v, n * cell]
    d, k = nearest(tree, near, 4, 4 * cell)
    here = (np.isfinite(d) & ((N[top][k] * n[:, None]).sum(2) > 0.35)).astype(float)      # a hollow thing has a back, which must not come through to the front
    close = here.any(1)
    M, Q = unit((N[top][k] * here[:, :, None]).sum(1) + n * 1e-6), P[top][k]
    step = np.where(here > 0, ((Q - v[:, None]) * M[:, None]).sum(2), 0)
    v = v + M * (np.clip((step * here).sum(1) / np.maximum(here.sum(1), 1), -2.5 * cell, 2.5 * cell) * close)[:, None]
    d, k = nearest(tree, np.c_[v, M * cell], 1, 4 * cell)
    n = np.where((np.isfinite(d) & close)[:, None], N[top][k], n)
    # Finishes: what lies nearest to the middle of each triangle.
    middle, way = v[f].mean(1), unit(n[f].sum(1))
    d, k = nearest(cKDTree(np.c_[P, N * cell]), np.c_[middle, way * cell], 3, 5 * cell)
    votes = K[k]
    kind = np.where(votes[:, 1] == votes[:, 2], votes[:, 1], votes[:, 0])
    # A floor that no side sees was made up here, and is as dark as anything on the car.
    dark = min({kinds[i] for i in np.unique(K)} | ({"within"} & set(kinds)), key=lambda q: (q != "within", sheet["finishes"].get(q, {}).get("kind", "trim") != "trim", sum(int(str(sheet["finishes"].get(q, {}).get("pigment", "#ffffff"))[i:i + 2], 16) for i in (1, 3, 5)), q))
    kind = np.where(np.isfinite(d[:, 0]), kind, kinds.index(dark))
    lamp = np.array([sheet["finishes"].get(q, {}).get("kind") == "lamp" for q in kinds])
    shine = np.array([lamp[i] or sheet["finishes"].get(q, {}).get("metal", 0) > 0.7 for i, q in enumerate(kinds)])
    kind = calmed(f, len(v), kind, np.where(shine, 1.7, 1.0))
    kind = patches(f, v, kind, np.where(lamp, (2.5 * cell) ** 2, (7 * cell) ** 2), len(kinds))
    # Borders of finishes run where they do on the body.
    a, b = beside(f)
    on = kind[a] != kind[b]
    for a_, b_ in {tuple(sorted(q)) for q in np.unique(np.c_[kind[a[on]], kind[b[on]]], axis=0).tolist()}:
        if not (K == a_).any() or not (K == b_).any(): continue      # a floor may wear a finish that shows nowhere
        i = np.intersect1d(f[kind == a_].ravel(), f[kind == b_].ravel())
        ends = []
        for k_ in (a_, b_):
            j = np.flatnonzero(K == k_)
            d, q = cKDTree(P[j]).query(v[i], distance_upper_bound=3 * cell)
            ends.append((d, np.where(np.isfinite(d)[:, None], P[j][np.where(np.isfinite(d), q, 0)], v[i])))
        go = ((ends[0][1] + ends[1][1]) / 2 - v[i])
        go -= n[i] * (go * n[i]).sum(1)[:, None]
        far_ = np.linalg.norm(go, axis=1, keepdims=True)
        v[i] += go * np.minimum(1, cell * 1.2 / np.maximum(far_, 1e-9)) * 0.9
    e = np.concatenate([np.sort(f[:, q], 1) for q in ([0, 1], [1, 2], [2, 0])]).astype(np.int64)
    key, of = e[:, 0] * len(v) + e[:, 1], np.tile(np.arange(len(f)), 3)
    o = np.argsort(key, kind="stable")
    two = np.flatnonzero(key[o][1:] == key[o][:-1])
    rim = e[o[two[kind[of[o[two]]] != kind[of[o[two + 1]]]]]]
    times = np.bincount(rim.ravel(), minlength=len(v))
    for _ in range(4):      # along themselves, except where three finishes meet
        mean = np.stack([np.bincount(rim.ravel(), v[rim[:, ::-1].ravel(), k], len(v)) for k in range(3)], 1) / np.maximum(times, 1)[:, None]
        go = np.where((times == 2)[:, None], (mean - v) * 0.5, 0)
        v = v + go - n * (go * n).sum(1)[:, None]
    return v, n, f, kind, seen_, seen
