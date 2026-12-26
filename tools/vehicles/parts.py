"""Which part of a car each triangle of its light copy belongs to. A copy is one skin (wrap.py), but a wreck has to know wheels from body and one window from the next (wreck.gd in
addons/anka_world/vehicles reads that from far.glb.bin, since the body would take it a second). The nodes of a copy are named as in the body, `wheel-fl_rubber`, `door-fl_paint`, for
wheels, hubs and doors. All the rest is `far`. Panes that are apart in the body stay apart: two that touch in the copy lie in two nodes, `far_tint` and `far-2_tint`.

panes() runs before the skin is cast, for two panes with a gap of a few millimetres would be cast in one. Wheels, hubs and doors are told apart in the finished copy (whose()), where they
cost nothing: a door's edge there is that of the triangles that lie on it, as fine as they are, and nothing that mirrors has a line drawn through it."""
from fnmatch import fnmatchcase

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from .wrap import spread, unit

OWN = ("wheel", "hub", "door")      # roles in a sheet's `parts`
REST = "far"
LEAST = 0.01      # square metres of a pane that is one of its own. Smaller ones go with whatever pane is near


def named(sheet, part):
    """The part's own name in a copy."""
    return part if sheet.get("parts", {}).get(part, {}).get("role") in OWN else REST


def sheets(v, f):
    """The separate sheets of a mesh, a number for each triangle: corners in one place belong together, and so do sheets of which one lies in the other, as the two faces of a pane do.
    wreck.gd tells them apart by the same rule."""
    key = np.unique(np.round(np.asarray(v, float) * 500).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[f]
    own = connected_components(coo_matrix((np.ones(2 * len(f)), (np.r_[key[:, 0], key[:, 0]], np.r_[key[:, 1], key[:, 2]])), shape=(key.max() + 1,) * 2), directed=False)[1][key[:, 0]]
    own = np.unique(own, return_inverse=True)[1]
    boxes, of = [], np.zeros(own.max() + 1, int)
    for i in range(own.max() + 1):
        p = v[f[own == i]].reshape(-1, 3)
        low, high = p.min(0), p.max(0)
        for k, (a, b) in enumerate(boxes):
            if ((low + high) / 2 >= a - 0.03).all() and ((low + high) / 2 <= b + 0.03).all() or ((a + b) / 2 >= low - 0.03).all() and ((a + b) / 2 <= high + 0.03).all():
                boxes[k], of[i] = (np.minimum(a, low), np.maximum(b, high)), k
                break
        else:
            of[i] = len(boxes)
            boxes.append((low, high))
    return of[own]


def panes(rows, sheet):
    """The rows with a finish of its own for every pane, the sheet that knows those, and what each of them is: {finish: (part, finish of the body)}."""
    out, finishes, back = [], dict(sheet["finishes"]), {}
    for which, row in enumerate(rows):
        part, finish, v, n, f, *more = row
        look = sheet["finishes"].get(finish, {})
        if look.get("kind") != "glass" or look.get("lamp") or not len(f):
            out.append(row)
            continue
        v, f = np.asarray(v), np.asarray(f)
        of = sheets(v, f)
        size = np.bincount(of, np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2)
        large = np.flatnonzero(size > LEAST) if (size > LEAST).any() else np.array([size.argmax()])
        middle = np.array([v[f[of == i]].reshape(-1, 3).mean(0) for i in range(len(size))])
        to = large[np.linalg.norm(middle[:, None] - middle[large], axis=2).argmin(1)]
        to[large] = large
        for k in large:
            name = f"{finish}/{which}/{k}"
            finishes[name], back[name] = look, (named(sheet, part), finish)
            out.append((part, name, v, n, f[to[of] == k], *more))
    return out, {**sheet, "finishes": finishes}, back


def whose(v, f, kind, names, rows, sheet, back, reach, gap=0.012):
    """The name of the node for each triangle of a copy. rows: those of panes(). reach: see far.REACH."""
    node = np.full(len(f), REST, object)
    t = v[f].astype(float)
    side = unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    for q in np.unique(kind):
        mine = np.flatnonzero(kind == q)
        if names[q] in back:
            node[mine] = back[names[q]][0]
            continue
        there = [r for r in rows if r[1] == names[q]]
        parts = sorted({named(sheet, r[0]) for r in there})
        if parts == [REST] or not parts: continue
        P, N, K = [], [], []
        for r in there:
            c = np.asarray(r[2], float)[r[4]]
            size = np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1).sum() / 2
            of, w = spread(c, max(int(size / gap**2), 50), 5)
            P.append((c[of] * w[:, :, None]).sum(1))
            N.append(unit((np.asarray(r[3], float)[r[4]][of] * w[:, :, None]).sum(1)))
            K.append(np.full(len(of), parts.index(named(sheet, r[0]))))
        P, N, K = np.concatenate(P), np.concatenate(N), np.concatenate(K)
        tree, votes = cKDTree(np.c_[P, N * reach]), np.zeros((len(mine), len(parts)))
        # Its middle and three places towards its corners. The middle breaks a tie.
        for w, much in (((1, 1, 1), 1.5), ((4, 1, 1), 1), ((1, 4, 1), 1), ((1, 1, 4), 1)):
            p = np.einsum("k,tkj->tj", np.array(w) / sum(w), t[mine])
            votes[np.arange(len(mine)), K[tree.query(np.c_[p, side[mine] * reach])[1]]] += much
        own = votes.argmax(1)
        # One among others of another part is a mistake: it takes that of its neighbours.
        e = np.sort(np.concatenate([f[mine][:, [0, 1]], f[mine][:, [1, 2]], f[mine][:, [2, 0]]]).astype(np.int64), 1) @ [len(v), 1]
        o, of = np.argsort(e, kind="stable"), np.tile(np.arange(len(mine)), 3)
        twin = np.flatnonzero(e[o][1:] == e[o][:-1])
        a, b = of[o[twin]], of[o[twin + 1]]
        for _ in range(2):
            beside = np.zeros_like(votes)
            np.add.at(beside, (a, own[b]), 1)
            np.add.at(beside, (b, own[a]), 1)
            alone = (beside.sum(1) > 1) & (beside[np.arange(len(own)), own] == 0)
            own = np.where(alone, beside.argmax(1), own)
        node[mine] = np.array(parts, object)[own]
    # What the skin closed without anything of that finish in the body, such as the foot of a tyre, goes to the part that is nearest, whatever that wears.
    clouds = [(np.concatenate([np.asarray(r[2], float)[r[4]].mean(1), np.asarray(r[2], float)[np.unique(r[4])]]), named(sheet, r[0])) for r in rows if len(r[4])]
    middle = t.mean(1)
    lost = np.zeros(len(f), bool)
    for q in np.unique(kind):
        mine = np.flatnonzero(kind == q)
        there = [r for r in rows if r[1] == names[q]]
        if names[q] in back or not there: continue
        c = np.concatenate([np.asarray(r[2], float)[r[4]] for r in there])
        of, w = spread(c, max(int(np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1).sum() / 2 / gap**2), 50), 5)
        lost[mine] = cKDTree((c[of] * w[:, :, None]).sum(1)).query(middle[mine])[0] > 0.03
    for q in np.unique(kind[lost]):
        # Never by a name that the car does without: it builds on another, whose rims it does not wear.
        may = [c for c in clouds if not any(fnmatchcase(f"{c[1]}_{names[q]}", w) for w in sheet.get("without", []))]
        near = cKDTree(np.concatenate([c[0] for c in may])).query(middle[lost & (kind == q)])[1]
        node[lost & (kind == q)] = np.array([c[1] for c in may], object)[np.repeat(np.arange(len(may)), [len(c[0]) for c in may])][near]
    # Panes of one finish in one node that touch would be one pane again.
    place = np.unique(np.round(np.asarray(v, float) * 500).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[f]
    taken = {}
    for q in np.unique(kind):
        if names[q] not in back: continue
        mine, corners = kind == q, None
        part, finish = back[names[q]]
        corners = set(place[mine].ravel())
        for i in range(1, 99):
            others = taken.setdefault((part, finish, i), set())
            if others & corners: continue
            others |= corners
            node[mine] = part if i == 1 else f"{part}-{i}"
            break
    return node
