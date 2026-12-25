"""A scanned tree or shrub of millions of triangles made into the few thousand that grove.gd draws.

The boughs of the scan are followed from the foot up and swept again as tubes, so the skeleton is the real one. Its leaves are gathered into sprays,
a handful of those are photographed from the scan itself, and every spray of the crown wears the one that is most like it, where it grew and as it lay.
How much sky each corner sees and which way the leaves around it face is counted in the scan. grow.py calls this for plants of the form `scan`.
"""
import math

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

from . import draw, scan

ACROSS = 3
BARK = [0.42, 0.38, 0.32]


def pieces(part):
    """Which piece each triangle belongs to: what hangs together, whatever corners the scan has doubled."""
    weld = np.unique(np.round(part.p.astype(np.float64) * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    t = weld[part.t]
    n = int(t.max()) + 1
    _, label = connected_components(coo_matrix((np.ones(len(t) * 2, np.int8), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False)
    return np.unique(label[t[:, 0]], return_inverse=True)[1].ravel(), weld


def middles(part, label):
    """Middle and surface of each piece."""
    a, b, c = (part.p[part.t[:, k]].astype(np.float64) for k in range(3))
    area = np.maximum(np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2, 1e-12)
    whole = np.bincount(label, area)
    return np.column_stack([np.bincount(label, area * ((a + b + c) / 3)[:, k]) for k in range(3)]) / whole[:, None], whole


def portions(label):
    """An order in which the triangles of each piece stand together, and where each piece begins."""
    order = np.argsort(label, kind="stable")
    return order, np.r_[0, np.nonzero(np.diff(label[order]))[0] + 1, len(order)]


def follow(part, step, foot, least=8):
    """The lines along which wood grows: [(points, radii, height of the parent's point)], the first from the foot, forks as lines of their own.

    Every corner knows how far it is from the foot over the bark. Those of one distance that hang together are a ring round one bough."""
    weld = np.unique(np.round(part.p.astype(np.float64) * 2e4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    p, t = part.p[weld[1]].astype(np.float64), weld[2].ravel()[part.t]
    n = len(p)
    i, j = np.r_[t[:, 0], t[:, 1], t[:, 2]], np.r_[t[:, 1], t[:, 2], t[:, 0]]
    long = np.linalg.norm(p[i] - p[j], axis=1) + 1e-9
    # A ring has to be broader than the triangles it is made of.
    step = max(step, 2 * np.percentile(long, 95))
    near = np.nonzero(np.linalg.norm(p - foot, axis=1) < np.linalg.norm(p - foot, axis=1).min() + step * 0.8)[0]
    graph = coo_matrix((np.r_[long, long], (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr()
    # Doubled edges were added up: nearly the same way for all.
    far = dijkstra(graph, False, near, min_only=True)
    ok = np.isfinite(far)
    ring = np.where(ok, far // step, -1).astype(int)
    same = ring[i] == ring[j]
    _, label = connected_components(coo_matrix((np.ones(same.sum()), (i[same], j[same])), (n, n)), False)
    count = np.bincount(label)
    middle = np.column_stack([np.bincount(label, p[:, k]) for k in range(3)]) / np.maximum(count, 1)[:, None]
    level = np.zeros(len(count), int)
    level[label] = ring
    good = (level >= 0) & ((count >= least) | (level == 0))
    up = np.full(len(count), -1)
    a, b = np.r_[label[i], label[j]], np.r_[label[j], label[i]]
    # A long triangle may reach over a ring or two.
    lower = np.nonzero(good[a] & good[b] & (level[a] < level[b]))[0]
    lower = lower[np.argsort(level[a[lower]], kind="stable")]
    up[b[lower]] = a[lower]
    # The radius is the distance from the line, not from the middle of the ring.
    ahead = middle - np.where((up >= 0)[:, None], middle[up], middle - [0, 1, 0])
    ahead /= np.maximum(np.linalg.norm(ahead, axis=1, keepdims=True), 1e-9)
    off = p - middle[label]
    off -= ahead[label] * (off * ahead[label]).sum(1, keepdims=True)
    radius = np.bincount(label, np.linalg.norm(off, axis=1)) / np.maximum(count, 1)
    children = {}
    for k in np.nonzero(good)[0]:
        if up[k] >= 0: children.setdefault(up[k], []).append(k)
    # The stem goes on where most height is still to come, and not along a root.
    top = middle[:, 1].copy()
    for k in np.argsort(-level):
        if good[k] and up[k] >= 0: top[up[k]] = max(top[up[k]], top[k])
    reach = np.maximum(top - middle[:, 1], 0) + step
    roots = [k for k in np.nonzero(good)[0] if level[k] == 0]
    lines, todo = [], [(max(roots, key=lambda k: (top[k], count[k])), None)] if roots else []
    while todo:
        k, before = todo.pop()
        points, radii = ([middle[before]] if before is not None else []), ([min(radius[before], radius[k])] if before is not None else [])
        while True:
            points.append(middle[k])
            radii.append(radius[k])
            next_ = sorted(children.get(k, []), key=lambda c: -(radius[c] * (0.3 + reach[c])))
            todo += [(c, k) for c in next_[1:]]
            if not next_: break
            k = next_[0]
        if len(points) > 1 and np.linalg.norm(points[-1] - points[0]) > step: lines.append((np.array(points), np.array(radii)))
    return sorted(lines, key=lambda l: -l[1][:4].mean() * np.linalg.norm(np.diff(l[0], axis=0), axis=1).sum())


def fewer(points, radii, slack):
    """The bends of a line that matter."""
    keep, todo = {0, len(points) - 1}, [(0, len(points) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        way = points[b] - points[a]
        t = np.clip((points[a + 1:b] - points[a]) @ way / max(way @ way, 1e-12), 0, 1)
        off = np.linalg.norm(points[a + 1:b] - points[a] - t[:, None] * way, axis=1)
        k = int(off.argmax())
        if off[k] > slack: keep.add(a + 1 + k); todo += [(a, a + 1 + k), (a + 1 + k, b)]
    keep = sorted(keep)
    return points[keep], radii[keep]


def eased(line, times=30):
    """A line without its knees. Its ends stay."""
    line = line.copy()
    for _ in range(times if len(line) > 4 else 0): line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    return line


def smooth(line, radii):
    for _ in range(2):
        if len(line) > 3:
            line = np.vstack([line[:1], (line[:-2] + 2 * line[1:-1] + line[2:]) / 4, line[-1:]])
            radii = np.concatenate([radii[:1], (radii[:-2] + 2 * radii[1:-1] + radii[2:]) / 4, radii[-1:]])
    return line, radii


class Air:
    """How thick the leaves stand everywhere in a crown: how much sky a place sees through them, and which way is out."""

    def __init__(self, at, area, cell):
        self.cell, self.low = cell, at.min(0) - 4 * cell
        self.middle, self.half = (at.max(0) + at.min(0)) / 2, np.maximum(np.ptp(at, 0) / 2, 1e-6)
        self.size = np.ceil((at.max(0) - self.low) / cell).astype(int) + 5
        self.grid = np.zeros(self.size, np.float32)
        np.add.at(self.grid, tuple(((at - self.low) / cell).astype(int).T), area)
        # Square metres of leaf in a cubic metre.
        self.grid = gaussian_filter(self.grid / cell ** 3, 0.6)
        self.wide = gaussian_filter(self.grid, 2.4)
        self.slope = np.stack(np.gradient(self.wide), -1)
        k = np.arange(24) + 0.5
        y = 1 - 1.25 * k / 24
        self.sky = np.column_stack([np.sqrt(1 - y * y) * np.cos(k * 2.39996), y, np.sqrt(1 - y * y) * np.sin(k * 2.39996)])
        self.weight = np.clip(y + 0.35, 0.1, 1)
        # Counted once for each cube, for the light changes slowly.
        spots = np.stack(np.meshgrid(*[np.arange(n) for n in self.size], indexing="ij"), -1).reshape(-1, 3)
        light = np.zeros(len(spots), np.float32)
        for way, w in zip(self.sky, self.weight):
            deep = np.zeros(len(spots), np.float32)
            for s in range(1, int(max(self.size)) + 1): deep += map_coordinates(self.grid, (spots + way * s).T, order=1, mode="constant") * cell
            light += w * np.exp(-0.5 * deep)
        self.light = (light / self.weight.sum()).reshape(self.size)

    def _at(self, field, p): return map_coordinates(field, ((np.atleast_2d(p) - self.low) / self.cell - 0.5).T, order=1, mode="nearest")

    def open(self, p): return self._at(self.light, p)

    def out(self, p):
        """Which way is out of the lump of leaves that a place belongs to, and of the crown."""
        n = -np.column_stack([self._at(self.slope[..., k], p) for k in range(3)])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        n = 0.6 * n + 0.4 * (np.atleast_2d(p) - self.middle) / self.half
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)


def gather(at, area, many, dice):
    """Sprays: pieces of leaf in `many` groups of neighbours, weighed by their surface."""
    many = min(many, len(at))
    share = area / area.sum()
    middle = at[dice.choice(len(at), many, False, share)]
    for _ in range(14):
        who = cKDTree(middle).query(at)[1]
        whole = np.bincount(who, area, many)
        moved = np.column_stack([np.bincount(who, area * at[:, k], many) for k in range(3)]) / np.maximum(whole, 1e-12)[:, None]
        # An empty one starts again where leaves are.
        empty = whole <= 0
        moved[empty] = at[dice.choice(len(at), empty.sum(), True, share)]
        middle = moved
    return cKDTree(middle).query(at)[1]


def frame(places, middle, wood, leaves_face):
    """How a spray lies: which way it grows, what lies across, and its face."""
    away = middle - wood
    d = places - middle
    spread, turn = np.linalg.eigh(d.T @ d / max(len(d), 1))
    ahead = turn[:, 2] * np.sign(turn[:, 2] @ away + 1e-9)
    ahead = ahead + away / max(np.linalg.norm(away), 1e-9) * 0.8
    ahead /= np.linalg.norm(ahead)
    face = turn[:, 0] * np.sign(turn[:, 0] @ leaves_face + 1e-9) + leaves_face * 0.6
    face -= ahead * (face @ ahead)
    if np.linalg.norm(face) < 1e-3: face = np.cross(ahead, [0.3, 0.5, 0.8])
    face /= np.linalg.norm(face)
    across = np.cross(ahead, face)
    return ahead, across, face


class Tree:
    """What of a scan does not change from one variant to the next, in metres of the finished plant."""

    def __init__(self, sheet, folder):
        name = sheet["scan"]
        nodes = scan.read(folder / name / f"{name}.gltf")
        wanted = sheet.get("nodes")
        parts = set_out(nodes, sheet["together"]) if "together" in sheet else [p for n, ps in nodes.items() if not wanted or n in wanted for p in ps]
        if not parts: raise SystemExit(f"{name} has none of {wanted}. It has {', '.join(nodes)}")
        # A trunk that shares its picture with leaves is wood all the same: `wood` names its material.
        for p in parts:
            if p.name in sheet.get("wood", []): p.leaf, p.skin = False, scan.Skin(p.skin.colour, p.skin.slope, None, p.skin.scale, p.skin.offset)
        if not any(p.leaf for p in parts):
            # Leaves cut out as triangles need no opacity.
            for p in parts: p.leaf = True
        self.leaf, self.wood = [p for p in parts if p.leaf], [p for p in parts if not p.leaf]
        self.tone(sheet)
        every = np.concatenate([p.p for p in parts])
        low, high = every.min(0), every.max(0)
        # The stem is the longest piece of wood that begins at the ground.
        self.thin, stem = [(p, pieces(p)[0]) for p in self.wood], None
        for p, label in self.thin:
            order, cuts = portions(label)
            for a, b in zip(cuts, cuts[1:]):
                own = p.p[p.t[order[a:b]]].reshape(-1, 3)
                tall = np.ptp(own[:, 1])
                if own[:, 1].min() < low[1] + 0.1 * (high[1] - low[1]) and (stem is None or tall > stem[0]): stem = (tall, p, order[a:b], own)
        ground = stem[3] if stem else every
        foot = ground[ground[:, 1] < ground[:, 1].min() + 0.03 * (high[1] - low[1])].mean(0)
        foot[1] = low[1] + sheet.get("sunk", 0.0)
        self.size = sheet["height"] / (high[1] - foot[1])
        for p in parts: p.p = ((p.p - foot) * self.size).astype(np.float32)
        self.stand(sheet, parts)
        dice = np.random.default_rng(5)
        self.lines = []
        if stem:
            self.lines = follow(stem[1].only(stem[2]), sheet["height"] / 60, np.zeros(3))
            # A shrub of many stems has none that carries the others: they all begin at its foot.
            if not self.lines: self.lines = [(np.array([[0, 0, 0], [0, 0.02, 0]]) * sheet["height"], np.full(2, 0.004 * sheet["height"]))]
            # Knots and stubs are not boughs.
            long = lambda l: np.linalg.norm(np.diff(l[0], axis=0), axis=1).sum()
            self.lines = self.lines[:1] + [l for l in self.lines[1:] if long(l) > 0.05 * sheet["height"]]
            # The first ring lies a little above the ground, the stem does not.
            line, thick = self.lines[0]
            self.lines[0] = np.vstack([line[0] * [1, 0, 1] - [0, 0.01 * sheet["height"], 0], line]), np.r_[thick[:1], thick]
            self.straighten(sheet, parts)
            rest = []
            for p, label in self.thin:
                order, cuts = portions(label)
                for a, b in zip(cuts, cuts[1:]):
                    size = np.ptp(p.p[p.t[order[a:b]]].reshape(-1, 3), 0).max()
                    if size > 0.03 * sheet["height"] and not (p is stem[1] and order[a] == stem[2][0]): rest.append((size, p, order[a:b]))
            # The longest are drawn as boughs, each from the one that bears it. All of them are in the pictures of the sprays.
            left = [p.only(rows) for _, p, rows in sorted(rest, key=lambda r: -r[0])[:sheet.get("twigs", 60)]]
            for _ in range(4):
                tree, later = cKDTree(np.concatenate([l[0] for l in self.lines])), []
                for one in left:
                    gap = tree.query(one.p)
                    k = gap[0].argmin()
                    if gap[0][k] > 0.03 * sheet["height"]: later.append(one)
                    else:
                        # A small piece is one twig. A large one is a bough with all that forks from it.
                        grown = follow(one, np.ptp(one.p, 0).max() / (7 if len(one.t) < 3000 else 25), one.p[k], 4)[:1 if len(one.t) < 3000 else 8]
                        if grown: grown[0] = np.vstack([tree.data[gap[1][k]], grown[0][0]]), np.r_[grown[0][1][:1], grown[0][1]]
                        self.lines += grown
                left = later
            self.lines = self.lines[:1] + sorted(self.lines[1:], key=long, reverse=True)[:sheet.get("twigs", 60)]
        self.shape(sheet)
        self.again(sheet)
        self.prune(sheet)
        self.pick(sheet, dice)

    def stand(self, sheet, parts):
        """`mirror` makes another plant of the same scan."""
        if not sheet.get("mirror"): return
        for p in parts: p.p, p.n, p.t = p.p * np.float32([-1, 1, 1]), p.n * np.float32([-1, 1, 1]), p.t[:, ::-1]

    def straighten(self, sheet, parts):
        """Trees along a street are chosen and staked for a straight stem: `straight`, 0 to 1, takes so much of its bends away and moves the crown with it."""
        line = self.lines[0][0]
        rising = np.maximum.accumulate(line[:, 1])
        ok = np.r_[True, np.diff(rising) > 1e-6] & (rising < sheet.get("straight_to", 0.55) * sheet["height"])
        aside = lambda y: np.column_stack([np.interp(y, rising[ok], line[ok, 0]), np.zeros(len(y)), np.interp(y, rising[ok], line[ok, 2])]) * sheet.get("straight", 0.0)
        if sheet.get("graft"):
            # The new stem stands upright under the first fork.
            top = line[int(np.argmax(line[:, 1] > sheet["graft"]))] * [1, 0, 1]
            aside = lambda y: np.clip(y / sheet["graft"], 0, 1)[:, None] * top
        for p in parts: p.p = (p.p - aside(p.p[:, 1])).astype(np.float32)
        self.lines = [(l - aside(l[:, 1]), r) for l, r in self.lines]

    def graft(self, height):
        """The crown of a scan on a plain stem: for old, gnarled trees that stand for young ones of a nursery."""
        (stem, thick), rest = self.lines[0], self.lines[1:]
        top = int(np.argmax(stem[:, 1] > height)) or len(stem) - 1
        t = np.linspace(0, 1, 9)[:-1, None]
        crook = np.sin(t * np.pi) * [0.012 * height, 0, -0.008 * height]
        self.lines = [(np.vstack([t * stem[top] + crook, eased(stem[top:])]), np.r_[np.linspace(1.35, 1.0, 8) * thick[top], thick[top:]])]
        for l, r in rest:
            above = np.nonzero(l[:, 1] > height)[0]
            if len(above) < 3: continue
            if above[0] > 0:
                # Boughs that stood apart on the old foot come together in one fork. Each leaves the stem a little lower, along it, and not in a knee.
                l, r = np.vstack([stem[top] * [0.85, 0.85, 0.85], stem[top], l[above]]), np.r_[r[above[:1]], r[above[:1]], r[above]]
                share = np.clip((l[:, 1:2] - height) / (0.6 * height), 0, 1)
                l = eased(np.where([True, False, True], stem[top] * [1, 0, 1] + (l - stem[top] * [1, 0, 1]) * share * (2 - share), l))
            self.lines.append((l, r))

    def tone(self, sheet):
        """The mean of all leaves, and of all wood, gets the colour that was read from photographs. The scan keeps its veins and its spots.
        `flower` is the colour of what is more red and blue than green."""
        if "flower" in sheet["leaf"]:
            for p in {id(p.skin): p for p in self.leaf}.values():
                rgb = p.skin.colour
                petal = np.minimum(rgb[:, :, 0], rgb[:, :, 2]) > 1.12 * rgb[:, :, 1]
                if not petal.any(): raise SystemExit(f"{sheet['scan']} has no petals to colour")
                light = rgb[petal].mean(1, keepdims=True)
                p.skin.petals = petal, np.clip(np.array(sheet["leaf"]["flower"]) * light / light.mean(), 0, 1)
        for group, want, pull in ((self.leaf, sheet["leaf"]["tone"], sheet["leaf"].get("pull", 1.0)), (self.wood, np.array(sheet.get("bark_tone", BARK)) * 0.9, 1.0)):
            seen = []
            for p in group:
                at = p.uv[p.t].mean(1)
                rgb, a, _ = p.skin.at(at)
                if p.skin.petals is not None: a = (1 if a is None else a) * (np.minimum(rgb[:, 0], rgb[:, 2]) <= 1.12 * rgb[:, 1])
                size = np.linalg.norm(np.cross(p.p[p.t[:, 1]] - p.p[p.t[:, 0]], p.p[p.t[:, 2]] - p.p[p.t[:, 0]]), axis=1) * (1 if a is None else a > 0.5)
                seen.append(np.r_[(rgb * size[:, None]).sum(0), size.sum()])
            whole, made = np.sum(seen, 0) if seen else None, {}
            for p in group:
                old = p.skin
                if id(old) not in made:
                    share = (np.array(want) / np.maximum(whole[:3] / whole[3], 1e-3)) ** pull
                    colour = np.clip(old.colour * share.astype(np.float32), 0, 1)
                    if old.petals is not None: colour[old.petals[0]] = old.petals[1]
                    made[id(old)] = old, scan.Skin(colour, old.slope, old.opacity, old.scale, old.offset)
                p.skin = made[id(old)][1]

    def shape(self, sheet):
        """The breadth and the bole that were measured, and nothing below the first bough."""
        leaves = [(p, *middles(p, label), label) for p in self.leaf for label in [pieces(p)[0]]]
        flat = np.concatenate([m[:, [0, 2]] for _, m, _, _ in leaves])
        reach = np.percentile(np.linalg.norm(flat, axis=1), 98)
        wide = self.wide = np.array([sheet["reach"] / reach, 1, sheet["reach"] / reach]) if "reach" in sheet else np.ones(3)
        # `round`, 0 to 1: how far a crown that is longer one way than the other is evened out.
        own = np.percentile(flat, 97, 0) - np.percentile(flat, 3, 0)
        wide[[0, 2]] *= (own.max() / own) ** sheet.get("round", 0.0)
        self.lines = [(l * wide, r) for l, r in self.lines]
        if self.lines and sheet.get("graft"): self.graft(sheet["graft"])
        if self.lines and "bole" in sheet:
            l, r = self.lines[0]
            thick = np.interp(1.2, l[:, 1], r)
            self.lines = [(l, np.maximum(r * sheet["bole"] / thick, 0.004)) for l, r in self.lines]
        self.pieces = []
        for p, middle, area, label in leaves:
            moved = middle * wide
            p.p = (p.p + (moved - middle)[self.owner(p, label)]).astype(np.float32)
            keep = moved[:, 1] > sheet.get("clear", 0)
            self.pieces.append((p, label, moved, area, keep))

    def again(self, sheet):
        """`again`: [[turn in degrees, size]] sets the crown of the scan once more on the same stem, for a kind that is fuller than what was scanned."""
        leaves, wood = list(self.pieces), list(self.lines)
        if not wood: return
        stem = wood[0][0]
        for turn, size in sheet.get("again", []):
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            way = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
            first = sheet.get("clear", 0) or 0.2 * sheet["height"]
            on = np.array([np.interp(first, stem[:, 1], stem[:, 0]), first, np.interp(first, stem[:, 1], stem[:, 2])])
            to = lambda p: ((p - on) @ way.T * size + on)
            for p, label, m, a, keep in leaves:
                q = scan.Part(p.name, to(p.p).astype(np.float32), (p.n @ way.T).astype(np.float32), p.uv, p.t, p.skin)
                q.leaf = True
                self.pieces.append((q, label, to(m), a * size * size, keep))
            for l, r in wood[1:]:
                l = to(l)
                # Its boughs begin on the stem as well.
                k = np.abs(stem[:, 1] - l[0, 1]).argmin()
                if np.linalg.norm(l[0] - stem[k]) < 0.05 * sheet["height"]: l = np.vstack([stem[k], l[1:]])
                self.lines.append((l, r * size))

    def prune(self, sheet):
        """A pruned crown has holes: whole clumps are missing, `pruned` of them, and more on one side. Done to the scan itself, so near, far and from afar it is one tree."""
        share = sheet.get("pruned", 0.0)
        if not share: return
        dice, side = np.random.default_rng(sheet.get("seed", 1)), np.array([math.cos(sheet.get("bare_side", 0.7)), 0, math.sin(sheet.get("bare_side", 0.7))])
        at = np.concatenate([m for _, _, m, _, _ in self.pieces])
        clump = gather(at, np.concatenate([a for *_, a, _ in self.pieces]), sheet.get("clumps", 110), dice)
        middle = np.column_stack([np.bincount(clump, at[:, k]) for k in range(3)]) / np.maximum(np.bincount(clump), 1)[:, None]
        gone = dice.random(len(middle)) < share * (1 + middle @ side / np.abs(middle @ side).max())
        cuts = np.cumsum([0] + [len(p[2]) for p in self.pieces])
        self.pieces = [(p, label, m, a, keep & ~gone[clump[i:j]]) for (p, label, m, a, keep), i, j in zip(self.pieces, cuts, cuts[1:])]

    @staticmethod
    def owner(part, label):
        """The piece of every corner: leaves move as a whole and are not stretched."""
        out = np.zeros(len(part.p), int)
        out[part.t.ravel()] = np.repeat(label, 3)
        return out

    def pick(self, sheet, dice):
        self.at = np.concatenate([m[k] for _, _, m, _, k in self.pieces])
        self.area = np.concatenate([a[k] for *_, a, k in self.pieces])
        self.air = Air(self.at, self.area, max(np.ptp(self.at, 0).max() / 30, 1e-3))
        # Every leaf's own face, turned to the sky, since both sides are leaf.
        faces, ends = [], []
        for p, label, m, a, keep in self.pieces:
            t = p.p[p.t].astype(np.float64)
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            n *= np.sign(n[:, 1:2] + 1e-12)
            faces.append(np.column_stack([np.bincount(label, n[:, k]) for k in range(3)])[keep])
            low, high = np.full((len(m), 3), np.inf), np.full((len(m), 3), -np.inf)
            np.minimum.at(low, np.repeat(label, 3), t.reshape(-1, 3))
            np.maximum.at(high, np.repeat(label, 3), t.reshape(-1, 3))
            ends.append(np.stack([low, high], 1)[keep])
        self.face, self.ends = np.concatenate(faces), np.concatenate(ends)
        self.face /= np.maximum(np.linalg.norm(self.face, axis=1, keepdims=True), 1e-9)
        self.boughs = cKDTree(np.concatenate([l[0] for l in self.lines])) if self.lines else cKDTree([[0, 0, 0]])

    def sprays(self, many, seed):
        """[(row numbers of the pieces, middle, ahead, across, face, from where to where across and along, and with every last leaf)]"""
        who = gather(self.at, self.area, many, np.random.default_rng(seed))
        order = np.argsort(who, kind="stable")
        out = []
        for rows in np.split(order, np.nonzero(np.diff(who[order]))[0] + 1):
            w = self.area[rows]
            middle = (self.at[rows] * w[:, None]).sum(0) / w.sum()
            wood = self.boughs.data[self.boughs.query(middle)[1]]
            ahead, across, face = frame(self.at[rows], middle, wood, (self.face[rows] * w[:, None]).sum(0))
            corners = self.ends[rows].reshape(-1, 3) - middle
            u, v = corners @ across, corners @ ahead
            out.append((rows, middle, ahead, across, face, np.percentile(u, [1.5, 98.5]), np.percentile(v, [1.5, 98.5]), max(np.ptp(u), np.ptp(v))))
        return out

    def only(self, rows):
        """The triangles of some pieces, and the thin wood among them."""
        out, first = [], 0
        for p, label, m, a, keep in self.pieces:
            number = np.where(keep, np.cumsum(keep) - 1 + first, -1)
            first += keep.sum()
            mine = np.isin(number[label], rows)
            if mine.any(): out.append(p.only(mine))
        return out


def photograph(tree, sheet, across_=ACROSS, side=1024):
    """The page of sprays that every card of the plant wears: straight from the scan, in the tone of the real leaf. Also their relief, and how each lies."""
    cell = side // across_
    # `leaf_size`: how much larger a leaf is on the card than in the scan. The picture then holds a smaller spray.
    sprays = tree.sprays(int(sheet.get("sprays", 420) * sheet.get("leaf_size", 1.0) ** 2), 3)
    size = np.array([[np.ptp(s[5]), np.ptp(s[6])] for s in sprays])
    lone = np.array([s[7] for s in sprays]) / size.max(1)
    if len(sprays) <= across_ ** 2: trials = np.arange(len(sprays))
    else: trials = np.nonzero((np.abs(np.log(size.max(1) / np.median(size.max(1)))) < sheet.get("even", 0.6)) & (lone <= np.quantile(lone, 0.7)))[0]
    trials = np.random.default_rng(9).permutation(trials)[:sheet.get("trials", 60)]

    def view(k, px, wood=(), dark=0.0):
        rows, middle, ahead, across, face, u, v, _ = sprays[k]
        wide, high = np.ptp(u) * 1.06, np.ptp(v) * 1.06
        centre, turn = middle + across * u.mean() + ahead * v.mean(), np.column_stack([across, ahead, face])
        # Whole leaves only: one cut off at the edge would show as a straight line in the crown.
        reach = (tree.ends[rows].reshape(-1, 3) - centre) @ turn[:, :2]
        inside = (np.abs(reach) < [wide / 2, high / 2]).all(1).reshape(-1, 2).all(1)
        shown = tree.only(rows[inside])
        for p, label, m, slim in wood:
            near = (np.abs((m * tree.wide - centre) @ turn) < [wide * 0.42, high * 0.45, max(wide, high) * 0.3]).all(1) & slim
            if near.any():
                one = p.only(near[label])
                one.p = (one.p * tree.wide).astype(np.float32)
                shown.append(one)
        return scan.look(shown, across, ahead, centre, wide, high, (px, px), 3, k, dark=dark), math.log(wide / high)

    # A good card is well filled, from side to side, and still shows sky between its leaves.
    want, marks = sheet.get("cover", 0.52), []
    for k in trials:
        a = view(k, 24)[0][0][:, :, 3]
        blocks = cv2.resize(a, (4, 4), interpolation=cv2.INTER_AREA)
        marks.append(abs(a.mean() - want) + 0.5 * (blocks < 0.12).mean() + 0.25 * blocks.std())
    chosen = [int(trials[i]) for i in np.argsort(marks)[:across_ ** 2]]
    # Thin wood that runs through a spray is seen in its picture.
    thin = []
    for p, label in tree.thin:
        middle, skin = middles(p, label)
        order, cuts = portions(label)
        long = np.array([np.linalg.norm(np.ptp(p.p[p.t[order[a:b]]].reshape(-1, 3), 0)) for a, b in zip(cuts, cuts[1:])])
        # A bough as thick as an arm would come back in every card.
        slim = skin / (2 * math.pi * np.maximum(long, 1e-6)) < 0.012 * np.median(size)
        thin.append((p, label, middle, slim))
    page, relief, known = np.zeros((side, side, 4), np.float32), np.full((side, side, 3), 0.5, np.float32), []
    for k in range(across_ ** 2):
        (image, normal, layers, _), shape = view(chosen[k % len(chosen)], cell - 4, thin, sheet.get("dark", 0.55))
        y, x = k // across_ * cell + 2, k % across_ * cell + 2
        page[y:y + cell - 4, x:x + cell - 4] = draw.spread(image, 16)
        relief[y:y + cell - 4, x:x + cell - 4] = np.dstack([normal[:, :, :2] * 0.5 + 0.5, np.exp(-0.7 * np.maximum(layers - 1, 0))])
        known.append((shape, float(image[:, :, 3].mean())))
    return page, relief, known


def sprays_of(leaf, folder, across_=ACROSS):
    """The page of a kind that wears the leaves of a scan of its own: `leaf` names the `scan`, its `height` in metres, and into how many `sprays` it falls."""
    own = {"height": 1.0, "sprays": 9, "twigs": 0, **{k: v for k, v in leaf.items() if k != "tone"}, "leaf": leaf}
    return photograph(Tree(own, folder), own, across_)


def dressed(plant, tree, sheet, known, near, count, seed):
    """Cards for the near or the simple form. Returns where each spray hangs."""
    dice, feet, placed = np.random.default_rng(seed), [], []
    air, cell = tree.air, 1 / ACROSS
    for rows, middle, ahead, across, face, u, v, _ in tree.sprays(count, seed):
        wide, high = np.ptp(u), np.ptp(v)
        rank = np.argsort([abs(k[0] - math.log(wide / high)) + dice.uniform(0, 0.35) for k in known])
        k = int(rank[0])
        # As large as its leaves reach, and a little more, for one picture stands for a spray that is deep.
        grow = sheet.get("full", 1.25)
        foot = middle + across * u.mean() + ahead * (v.mean() - high * grow / 2)
        feet.append(foot + ahead * high * 0.12)
        if near:
            # Rolled about its twig, away from the planes of the sprays beside it.
            tries = [face * math.cos(t) + across * math.sin(t) for t in dice.uniform(-1.1, 1.1, 5)]
            beside = [f for q, f in placed if np.linalg.norm(q - middle) < 1.2 * max(wide, high)]
            f = min(tries, key=lambda t: max((abs(t @ o) for o in beside), default=0))
            placed.append((middle, f))
        else:
            # Whoever is a street away looks from the side. A card that lies flat would be a line.
            f = face * [1, 0.25, 1] + 0.35 * np.array([math.cos(turn := dice.uniform(0, 2 * math.pi)), 0, math.sin(turn)])
            f -= ahead * (f @ ahead)
            f /= max(np.linalg.norm(f), 1e-9)
        u0, v0 = (k % ACROSS + 0.006) * cell, (k // ACROSS + 0.006) * cell
        region = [u0, v0, u0 + cell * 0.988, v0 + cell * 0.988]
        if dice.random() < 0.5: region[0], region[2] = region[2], region[0]
        spray(plant, air, foot, ahead, f, high * grow, wide * grow, region, near, dice.random(), sheet.get("flutter", 1.0), sheet.get("fold", 0.6) * dice.uniform(0.75, 1.3), sheet.get("droop", 0.12))
    return np.array(feet)


def spray(plant, air, foot, ahead, face, long, wide, region, near, phase, flutter, fold, droop):
    """One picture, near by folded along its twig and hanging at the tip, so that it is a body with two sides and no plate. Each corner is lit as the crown
    around it faces, and by as much sky as reaches it."""
    across = np.cross(ahead, face)
    u0, v0, u1, v1 = region
    # The picture was taken with `across` to the right and `ahead` up.
    if near:
        arms = [(-across * math.cos(fold) - face * math.sin(fold)) * wide / 2, np.zeros(3), (across * math.cos(fold) - face * math.sin(fold)) * wide / 2]
        rise = face * math.sin(fold) * wide / 5
        ends = [(foot + rise, v1, 0.15), (foot + ahead * long + rise - np.array([0, droop * long, 0]), v0, 1.0)]
        p = np.array([e + a for e, _, _ in ends for a in arms])
        uv = [[u, v] for _, v, _ in ends for u in (u0, (u0 + u1) / 2, u1)]
        t = [[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]]
        own = np.array([face + across * s * math.sin(fold) * 1.3 for s in (-1, 0, 1)] * 2)
        shake = np.repeat([0.15, 1.0], 3) * flutter
    else:
        p = np.array([foot + ahead * long - across * wide / 2, foot + ahead * long + across * wide / 2, foot + across * wide / 2, foot - across * wide / 2])
        uv, t, own, shake = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]], [[0, 1, 2], [0, 2, 3]], np.array([face] * 4), np.array([1, 1, 0.15, 0.15]) * flutter
    middle = p.mean(0)
    # Half way in, or the corners of cards at the rim would all look into the open air.
    look = middle + (p - middle) * 0.6
    out = air.out(look)
    n = out + 0.55 * own * np.where((own * out).sum(1) > -0.3, 1, -1)[:, None] + [0, 0.18, 0]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    told = plant.data(p, np.clip(air.open(look) * 1.25, 0.12, 1), 0.0, phase)
    told[:, 3] = shake
    (plant.near if near else plant.mid)["leaf"].add(p, n, uv, told, t)


def bare(tree, sheet):
    """Boughs that lead to leaves, and those that bear such a bough. What grew below the crown was cut off when the tree was planted."""
    if not tree.lines: return []
    slack, leaves, lines = 0.025 * sheet["height"], cKDTree(tree.at), tree.lines
    keep = [k == 0 or l[:, 1].max() > 1.2 * sheet.get("clear", 0) and leaves.query(l[-1])[0] < 0.05 * sheet["height"] for k, (l, _) in enumerate(lines)]
    # For each bough the one that it begins on.
    away = np.array([[cKDTree(b[0]).query(a[0][0])[0] if k != j else np.inf for j, b in enumerate(lines)] for k, a in enumerate(lines)])
    bears = away.argmin(1)
    for k in range(len(lines)):
        j, steps = k, 0
        while keep[k] and j and steps < len(lines): keep[j], j, steps = True, bears[j], steps + 1
    # Whatever still hangs on nothing goes. Its sprays are joined to the next bough.
    held = {0}
    for _ in range(len(lines)):
        more = {k for k in range(1, len(lines)) if keep[k] and k not in held and min(away[k, j] for j in held) < slack}
        if not more: break
        held |= more
    return [lines[k] for k in sorted(held)]


def boughs(plant, tree, sheet, feet):
    """The skeleton as tubes: round where it is thick, three-sided where it is thin, and from a street away only what is thick. No spray hangs in the air:
    each of `feet` is joined to the nearest bough or to a spray that is joined already."""
    height = sheet["height"]
    tree.lines = bare(tree, sheet)
    for k, (line, radii) in enumerate(tree.lines):
        line, radii = smooth(line, radii)
        if k == 0: radii = radii * np.interp(line[:, 1], [0, 0.02 * height, 0.06 * height], [1.35, 1.1, 1.0])
        else: radii = np.minimum(radii, np.linspace(radii[0], radii[0] * 0.3, len(radii)))
        thick = radii[: max(len(radii) // 2, 1)].mean()
        a, r = fewer(line, radii, max(thick * 0.3, height * 0.0025))
        if k == 0:
            # Rings where the foot spreads and where its shade ends, however straight the stem is.
            y = np.unique(np.r_[a[:, 1], np.array([0.02, 0.06, 0.15]) * height])
            y = y[(y >= a[0, 1]) & (y <= a[:, 1].max())]
            order = np.argsort(line[:, 1], kind="stable")
            low = y < 0.2 * height
            a = np.vstack([np.column_stack([np.interp(y[low], line[order, 1], line[order, i]) for i in range(3)]), a[a[:, 1] >= 0.2 * height]])
            r = np.r_[np.interp(y[low], line[order, 1], radii[order]), r[-(len(a) - low.sum()):]] if len(a) > low.sum() else np.interp(y[low], line[order, 1], radii[order])
        sides = 10 if k == 0 else 6 if thick > height * 0.005 else 4 if thick > height * 0.0025 else 3
        b, q = fewer(line, radii, max(thick * 0.8, height * 0.004))
        for mesh, l, r_, n in ((plant.near, a, r, sides), (plant.mid, b, q, max(sides // 2, 3))):
            if mesh is plant.mid and thick < height * 0.0035: continue
            plant.stem(l, r_, mesh["wood"], n, sheet.get("bark_metres", 1.0))
            c = mesh["wood"].c[-1].copy()
            c[:, 2] = np.repeat(np.clip(tree.air.open(l) * 1.2, 0.2, 1), n + 1)
            # The ground, and whatever grows there, keep some of the light from the foot of a stem.
            if k == 0: c[:, 2] *= np.repeat(np.interp(l[:, 1], [0, 0.03 * height, 0.15 * height], [0.5, 0.75, 1]), n + 1)
            mesh["wood"].c[-1] = c
        plant.wood.append((a, r))
    if not tree.lines: return
    held, least = [l[0] for l in tree.lines], sheet.get("gap", 0.025) * height
    wood = np.concatenate([np.vstack([a + (b - a) * s for s in (0, 0.5)]) for l in held for a, b in [(l[:-1], l[1:])]])
    gap, at = cKDTree(wood).query(feet)
    from_ = wood[at]
    for _ in range(len(feet)):
        k = int(gap.argmin())
        if not np.isfinite(gap[k]): break
        if gap[k] > least:
            way = feet[k] - from_[k]
            line = np.array([from_[k], from_[k] + way * 0.5 + [0, 0.06 * gap[k], 0], feet[k]]) if gap[k] > 4 * least else np.array([from_[k], feet[k]])
            plant.stem(line, np.linspace(0.0014, 0.0007, len(line)) * height, plant.near["wood"], 3, tone=float(np.clip(tree.air.open(feet[k])[0], 0.2, 1)))
        gap[k] = np.inf
        nearer = np.linalg.norm(feet - feet[k], axis=1) * 1.15
        closer = np.isfinite(gap) & (nearer < gap)
        gap[closer], from_[closer] = nearer[closer], feet[k]


def afar(plant, tree, sheet, page, size):
    """The scan itself from two sides and from above, with its own shade inside the crown. The wood is that of the tubes."""
    side = plant.side
    skin = scan.Skin(np.full((1, 1, 3), sheet.get("bark_tone", BARK), np.float32) * 0.9)
    shown = [p.only(keep[label]) for p, label, _, _, keep in tree.pieces]
    if plant.near["wood"].count:
        p, n, uv, _, t = plant.near["wood"].arrays()
        shown.append(scan.Part("wood", p, n, uv, t, skin))
        shown[-1].leaf = False
    out = []
    light = lambda p: 0.35 + 0.65 * np.clip(tree.air.open(p) * 1.25, 0, 1)
    for right, up, middle in (([1, 0, 0], [0, 1, 0], [0, side / 2, 0]), ([0, 0, -1], [0, 1, 0], [0, side / 2, 0]), ([1, 0, 0], [0, 0, -1], [0, 0, 0])):
        image, normal, _, leafy = scan.look(shown, right, up, middle, side, side, (size, size), 3, 1, light)
        # Leaf by leaf it would glitter. The eye sees the lumps of the crown.
        a = image[:, :, 3:]
        soft = cv2.GaussianBlur(normal * a, (0, 0), 2.5) / np.maximum(cv2.GaussianBlur(np.dstack([a] * 3), (0, 0), 2.5), 1e-3)
        n = lumps(tree, plant, right, up, middle, side, size) * 0.75 + soft * 0.4
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
        # As grow.afar has it: 1 for leaf, 0.5 for wood, which lets no light through.
        out.append((draw.spread(image, 24), np.dstack([n * 0.5 + 0.5, 0.5 + 0.5 * leafy])))
    return out


def lumps(tree, plant, right, up, middle, side, size):
    """Which way the crown faces at each spot of a picture, from how its leaves thin out."""
    right, up = np.array(right, float), np.array(up, float)
    ahead = np.cross(right, up)
    k = (np.arange(size // 4) + 0.5) / (size // 4) - 0.5
    x, y = np.meshgrid(k * side, -k * side)
    foot = np.array(middle, float) + right * x[..., None] + up * y[..., None]
    n = np.zeros((*x.shape, 3))
    rest = np.ones(x.shape)
    for s in np.linspace(side / 2, -side / 2, 48):
        q = (foot + ahead * s).reshape(-1, 3)
        thick = tree.air._at(tree.air.wide, q).reshape(x.shape) * side / 48 * 0.5
        stop = rest * (1 - np.exp(-thick))
        n += tree.air.out(q).reshape(*x.shape, 3) * stop[..., None]
        rest -= stop
    n = np.stack([n @ right, n @ up, np.maximum(n @ ahead, 0.05)], -1) + [0, 0, 0.12]
    return cv2.resize(n.astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC)


def set_out(nodes, places):
    """Several plants of a scan as one: `together` lists [node, x, z, turn in degrees, size]. Each stands on its own foot."""
    out = []
    for name, x, z, turn, size in places:
        parts = nodes[name]
        every = np.concatenate([p.p for p in parts])
        low = every[every[:, 1] < every[:, 1].min() + 0.08 * np.ptp(every[:, 1])].mean(0)
        low[1] = every[:, 1].min()
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        way = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        for p in parts:
            q = scan.Part(p.name, ((p.p - low) @ way.T * size + [x, 0, z]).astype(np.float32), (p.n @ way.T).astype(np.float32), p.uv, p.t, p.skin)
            q.leaf = p.leaf
            out.append(q)
    return out


def blade(part, rows, cols):
    """One leaf as a sheet of `rows` by `cols` squares that bends as the scan does. It is laid out on the leaf's place in the picture, whose opacity cuts it out."""
    # A thick leaf has a front and a back. The larger patch of the picture is enough.
    n = len(part.p)
    t = part.t
    _, label = connected_components(coo_matrix((np.ones(len(t) * 2, np.int8), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False)
    d1, d2 = part.uv[t[:, 1]] - part.uv[t[:, 0]], part.uv[t[:, 2]] - part.uv[t[:, 0]]
    area = np.bincount(label[t[:, 0]], np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]))
    mine = np.nonzero(label == area.argmax())[0]
    uv, p, up = part.uv[mine].astype(float), part.p[mine].astype(float), part.n[mine].astype(float)
    middle = (uv.max(0) + uv.min(0)) / 2
    _, turn = np.linalg.eigh(np.cov((uv - middle).T))
    flat = (uv - middle) @ turn
    low, high = flat.min(0), flat.max(0)
    y, x = np.meshgrid(np.linspace(low[1], high[1], rows + 1), np.linspace(low[0], high[0], cols + 1), indexing="ij")
    grid = np.column_stack([x.ravel(), y.ravel()])
    near, out, face = cKDTree(flat).query(grid, min(24, len(flat)))[1], np.zeros((len(grid), 3)), np.zeros((len(grid), 3))
    for k, rows_ in enumerate(near):
        # The scan around this spot goes on as a plane where the leaf has ended.
        to = np.linalg.lstsq(np.column_stack([flat[rows_], np.ones(len(rows_))]) + 0.0, p[rows_], rcond=1e-3)[0]
        out[k], face[k] = np.r_[grid[k], 1] @ to, up[rows_].mean(0)
    w = cols + 1
    f = [q for i in range(rows) for j in range(cols) for q in ([i * w + j, i * w + j + 1, i * w + w + j + 1], [i * w + j, i * w + w + j + 1, i * w + w + j])]
    return out, face, np.clip(grid @ turn.T + middle, uv.min(0), uv.max(0)), np.array(f)


def thinned(plant, tree, sheet):
    """Plants of a few large leaves keep each of them, near by bent as in the scan and from a street away flat, with the scan's own picture. `keep` says
    how many triangles there may be."""
    skins = {id(p.skin) for p, *_ in tree.pieces}
    if len(skins) != 1: raise SystemExit("`keep` needs a scan whose leaves share one picture")
    kept = []
    for p, label, middle, area, keep in tree.pieces:
        order, cuts = portions(label)
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            if not keep[k]: continue
            one = p.only(order[a:b])
            d = one.p[np.unique(one.t)] - middle[k]
            spread = np.linalg.eigvalsh(d.T @ d)
            # A blade is broad, a stalk is not. Nobody sees stalks under the leaves.
            if spread[1] > 0.03 * spread[2]: kept.append((area[k], one))
    if not kept: raise SystemExit("`keep` found no broad leaf in the scan")
    kept.sort(key=lambda r: -r[0])
    dice = np.random.default_rng(3)
    each = max(sheet["keep"][0] // len(kept), 2)
    for area, one in kept[:max(sheet["keep"][0] // 2, 1)]:
        rows, cols = (1, 1) if each < 4 else (max(each // 4, 1), 2)
        corners(plant, tree, sheet, plant.near["leaf"], *blade(one, rows, cols), dice.random())
    for area, one in kept[:sheet["keep"][1] // 2]: corners(plant, tree, sheet, plant.mid["leaf"], *blade(one, 1, 1), dice.random())
    skin = kept[0][1].skin
    small = lambda i: cv2.resize(i, (1024, 1024), interpolation=cv2.INTER_AREA)
    solid = np.ones(skin.colour.shape[:2], np.float32) if skin.opacity is None else skin.opacity
    # Where a leaf is cut out by its triangles and not by its opacity, the picture needs the outline.
    cut = np.zeros(solid.shape, np.uint8)
    for _, one in kept: cv2.fillPoly(cut, list(np.round(home(one.uv)[one.t] * solid.shape[::-1]).astype(np.int32)), 1)
    slope = np.full((*solid.shape, 3), [0.5, 0.5, 1], np.float32) if skin.slope is None else skin.slope
    return draw.spread(np.dstack([small(skin.colour), small(solid * cut)]).astype(np.float32), 16), np.dstack([small(slope)[:, :, :2], np.full((1024, 1024), 0.6, np.float32)])


def home(uv):
    """Places of one leaf on the picture itself and not on one of its repetitions."""
    return uv - np.floor((uv.min(0) + uv.max(0)) / 2)


def corners(plant, tree, sheet, mesh, v, n, uv, f, phase):
    used, f = np.unique(f, return_inverse=True)
    p = v[used].astype(float)
    up = n[used] * np.sign(n[used][:, 1:2] + 1e-6)
    told = plant.data(p, np.clip(tree.air.open(p) * 1.25, 0.12, 1), 0.5 * np.clip(p[:, 1] / sheet["height"], 0, 1), phase)
    mesh.add(p, 0.8 * up + 0.35 * tree.air.out(p) + [0, 0.15, 0], home(uv[used]), told, f.reshape(-1, 3))


def one(sheet, folder, Plant):
    """Page, relief and [(plant, tree)] of a kind of the form `scan`."""
    plants, page, relief, known = [], None, None, None
    for k, more in enumerate(sheet.get("variants", [{}])):
        own = {**sheet, **more}
        tree = Tree(own, folder)
        plant = Plant({"reach": own["height"], **own}, own.get("seed", k + 1))
        if "keep" in own: page, relief = thinned(plant, tree, own)
        elif page is None:
            page, relief, known = sprays_of(own["leaf"], folder) if own["leaf"].get("scan", own["scan"]) != own["scan"] else photograph(tree, own)
        if "keep" not in own:
            boughs(plant, tree, own, dressed(plant, tree, own, known, True, own.get("sprays", 420), 3))
            dressed(plant, tree, {**own, "full": own.get("full_mid", 1.35)}, known, False, own.get("sprays_mid", 230), 4)
        plant.height = float(tree.at[:, 1].max())
        plant.reach = float(np.percentile(np.linalg.norm(tree.at[:, [0, 2]], axis=1), 99.5))
        plants.append((plant, tree, own))
    return page, relief, plants
