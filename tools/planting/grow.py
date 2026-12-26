"""Grows plants from a sheet of proportions and scanned leaves.

    python3 -m tools.planting.grow SPECIES.json LEAVES OUT [id,id]

SPECIES.json names, for every plant, its measured height, stem and crown, and the scanned leaves it wears.
LEAVES is a folder with the scans, one folder each. For every plant OUT gets a mesh at two distances and a
picture of its leaves, and one picture of all plants as they look from afar. See README.md for the sheet.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from ..scan_pack import pack
from . import adopt, draw, scanned
from .mesh import Mesh, save

GOLDEN = math.pi * (3 - math.sqrt(5))
CELL = 256
LEAF, WOOD = "leaf", "wood"


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


class Plant:
    """One plant: the mesh for near, the mesh for a street away, and its quads for the picture from afar."""

    def __init__(self, sheet, seed):
        self.sheet, self.dice, self.seed = sheet, np.random.default_rng(seed), seed
        self.near, self.mid = ({WOOD: Mesh(), LEAF: Mesh()} for _ in range(2))
        self.quads, self.wood, self.ribs = [], [], []
        self.height, self.reach = sheet["height"], sheet["reach"]

    def data(self, p, open_=1.0, flutter=0.0, phase=0.0):
        """What the shader needs to know of a corner: how far it leans in wind, its phase, how much sky it sees, how it trembles."""
        p = np.atleast_2d(p)
        lean = np.clip(p[:, 1] / self.height, 0, 1) ** 2
        return np.column_stack([lean, np.full(len(p), phase), np.broadcast_to(open_, len(p)), np.broadcast_to(flutter, len(p))])

    def stem(self, line, radii, mesh, sides, metres=1.0, cap=False, tone=None):
        """A bough or trunk along a line. The layout goes round once and runs in metres along it."""
        line, radii = np.asarray(line, float), np.asarray(radii, float)
        ahead = np.gradient(line, axis=0)
        across = np.cross(ahead, [0.13, 0.05, 0.99])
        across /= np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-9)
        up = np.cross(across, ahead / np.maximum(np.linalg.norm(ahead, axis=1, keepdims=True), 1e-9))
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        turn = np.linspace(0, 2 * np.pi, sides + 1)
        out = across[:, None] * np.cos(turn)[None, :, None] + up[:, None] * np.sin(turn)[None, :, None]
        p = line[:, None] + out * radii[:, None, None]
        # Round the trunk in whole repeats of the bark, at least one.
        round_ = max(round(2 * math.pi * radii.max() / metres), 1)
        uv = np.stack(np.broadcast_arrays(turn[None] / (2 * np.pi) * round_, far[:, None] / metres), -1)
        n = sides + 1
        t = [[a, a + 1, a + n + 1, a, a + n + 1, a + n] for i in range(len(line) - 1) for a in range(i * n, i * n + sides)]
        q = p.reshape(-1, 3)
        crown = self.sheet.get("clear", 0) / self.height
        open_ = np.interp(q[:, 1] / self.height, [0, crown, crown + 0.15, 1], [1, 0.85, 0.5, 0.55]) if tone is None else tone
        mesh.add(q, out.reshape(-1, 3), uv.reshape(-1, 2), self.data(q, open_), t)

    def card(self, at, ahead, face, long, wide, region, open_=1.0, normal=None, fold=0.25, near=True, mid=False, flutter=1.0):
        """A leaf picture that grows from `at` toward `ahead`, its face to `face`."""
        ahead = unit(ahead)
        across = unit(np.cross(ahead, face))
        face = np.cross(across, ahead)
        u0, v0, u1, v1 = region
        phase, normal = self.dice.random(), face if normal is None else normal
        if near:
            drop = -face * wide * fold * 0.5
            rows = [(at, v1, 0.15), (at + ahead * long, v0, 1.0)]
            p = [q + across * wide * s + (drop if s else 0) for q, _, _ in rows for s in (-0.5, 0, 0.5)]
            uv = [[u, v] for _, v, _ in rows for u in (u0, (u0 + u1) / 2, u1)]
            lean = np.concatenate([self.data(np.array(p)[k:k + 3], open_, w * flutter, phase) for k, (_, _, w) in ((0, rows[0]), (3, rows[1]))])
            bent = [unit(normal + across * s * fold) for _ in rows for s in (-1, 0, 1)]
            self.near[LEAF].add(p, bent, uv, lean, [[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]])
            self.quads.append((np.array([p[3], p[5], p[2], p[0]]), region, normal, open_))
        if mid:
            p = [at + ahead * long - across * wide / 2, at + ahead * long + across * wide / 2, at + across * wide / 2, at - across * wide / 2]
            c = np.concatenate([self.data(np.array(p[:2]), open_, flutter, phase), self.data(np.array(p[2:]), open_, 0.15 * flutter, phase)])
            self.mid[LEAF].add(p, normal, [[u0, v0], [u1, v0], [u1, v1], [u0, v1]], c, [[0, 1, 2], [0, 2, 3]])

    def bough(self, line, radii, near=7, mid=4, **more):
        self.stem(line, radii, self.near[WOOD], near, **more)
        if mid: self.stem(np.asarray(line)[::2] if len(line) > 4 else line, np.asarray(radii)[::2] if len(line) > 4 else radii, self.mid[WOOD], mid, **more)
        self.wood.append((np.asarray(line, float), np.asarray(radii, float)))


def curve(foot, ahead, long, bend, steps=6, sway=0.0, dice=None):
    """A line that sets out toward `ahead` and is bent up (positive) or down along its way."""
    p, d, out = np.array(foot, float), unit(ahead), []
    for _ in range(steps + 1):
        out.append(p.copy())
        d = unit(d + np.array([0, bend / steps, 0]) + (dice.normal(0, sway / steps, 3) if dice is not None and sway else 0))
        p = p + d * long / steps
    return np.array(out)


def tree(sheet, seed):
    """A tree with a stem and boughs. `tiers` lays the boughs in storeys, otherwise they fill an egg."""
    plant = Plant(sheet, seed)
    dice, h, reach, clear, bole = plant.dice, sheet["height"], sheet["reach"], sheet["clear"], sheet["bole"]
    trunk = curve([0, 0, 0], [dice.normal(0, 0.03), 1, dice.normal(0, 0.03)], h * 0.95, 0.3, 10, sheet.get("sway", 0.25), dice)
    thick = np.interp(np.linspace(0, 1, 11), [0, 0.04, 0.3, 1], [bole * 1.5, bole * 1.05, bole * 0.8, bole * 0.12])
    plant.bough(trunk, thick, 10, 6)
    on = lambda y: np.array([np.interp(y, trunk[:, 1], trunk[:, k]) for k in range(3)])
    wide = lambda y: np.interp(y, trunk[:, 1], thick)
    middle, half = (clear + h) / 2, (h - clear) / 2
    egg = lambda y: reach * math.sqrt(max(1 - ((y - middle) / half) ** 2, 0.0)) ** sheet.get("square", 1.0)
    tiers, size, spots = sheet.get("tiers"), sheet["twig"], []

    def leaf(at, ahead, face, scale, near, mid):
        out = np.array([at[0] / reach, (at[1] - middle) / half, at[2] / reach])
        if tiers: out[1] = 0.35
        deep = np.clip(np.linalg.norm([at[0] / reach, (at[1] - middle) / half, at[2] / reach]), 0, 1)
        open_ = np.clip(0.34 + 0.66 * deep ** 1.6 * (0.85 + 0.15 * np.sign(at[1] - middle)), 0, 1)
        k = dice.integers(4)
        region = (k % 2 / 2 + 0.004, k // 2 / 2 + 0.004, k % 2 / 2 + 0.496, k // 2 / 2 + 0.496)
        plant.card(at, ahead, face, size * scale, size * scale, region, open_, unit(unit(out) + 0.35 * unit(face) + [0, 0.25, 0]), near=near, mid=mid)

    def dress(line, first, gap, flat, small=1.0):
        """Twigs left and right along a bough and one at its end, `small` as a share of their usual size."""
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        for k, s in enumerate(np.append(np.arange(far[-1] * first, far[-1], gap), far[-1] * 0.98)):
            at = np.array([np.interp(s, far, line[:, i]) for i in range(3)])
            ahead = unit(line[min(np.searchsorted(far, s), len(line) - 1)] - line[max(np.searchsorted(far, s) - 1, 0)])
            level = unit(np.cross([0, 1, 0], ahead))
            side = level * (1 if k % 2 else -1) if s < far[-1] * 0.95 else level * 0
            if flat: way, face = ahead + side * dice.uniform(0.6, 1.3) + [0, dice.uniform(0, 0.35), 0], np.array([dice.normal(0, 0.42), 1, dice.normal(0, 0.42)])
            else:
                turn = dice.uniform(0, 2 * np.pi)
                way = ahead + 0.9 * (level * np.cos(turn) + np.cross(ahead, level) * np.sin(turn)) + [0, 0.1, 0]
                face = dice.normal(0, 1, 3) + [0, 0.8, 0]
            spots.append((at, way, face, small))

    if tiers:
        # Storeys are closer and shorter toward the top, as in the photographs of the real one.
        many, tip = tiers["storeys"], tiers.get("tip")
        for k in range(many):
            t = k / max(many - 1, 1)
            y = clear + (h * 0.95 - clear) * t ** tiers.get("crowding", 0.85)
            small = 1.0 if tip is None else np.interp(t, [0.6, 1], [1, tip])
            long = (reach - 0.6 * size) * np.interp(t, *zip(*tiers["profile"]))
            for i in range(tiers["boughs"]):
                turn = 2 * np.pi * (i + dice.uniform(-0.2, 0.2)) / tiers["boughs"] + k * GOLDEN
                line = curve(on(y + dice.normal(0, tiers.get("loose", 0.12))), [np.cos(turn), tiers.get("rise", 0.12) + dice.normal(0, 0.09), np.sin(turn)], long * dice.uniform(0.86, 1.08), 0.12, 6, 0.2, dice)
                plant.bough(line, np.linspace(wide(y) * 0.42, 0.008, 7), 5, 3)
                dress(line, 0.16, size * 0.3 * small, True, small)
                for side in (-1, 1):
                    for where in (0.3, 0.55):
                        j = int(where * 6)
                        way = unit(line[j + 1] - line[j])
                        less = curve(line[j], way + side * np.cross([0, 1, 0], way) * 0.95, long * (1.0 - where) * 0.75, 0.1, 4, 0.2, dice)
                        plant.bough(less, np.linspace(wide(y) * 0.2, 0.006, 5), 4, 0)
                        dress(less, 0.2, size * 0.33 * small, True, small)
        if tip is not None:
            # The leader: the stem goes on as a shoot with twigs that point up, each lower one further out.
            top, foot = np.array([0, h - trunk[-1, 1], 0]), trunk[-1]
            for k in range(9):
                turn, out = k * GOLDEN, k / 8
                spots.append((foot + top * (0.35 - 0.6 * out), [np.cos(turn) * out, 1.15 - out, np.sin(turn) * out], [-np.cos(turn), 0.6 * out, -np.sin(turn)], tip))
    else:
        many = sheet["boughs"]
        for k in range(many):
            t = (k + 0.5) / many
            y0 = clear * 0.92 + (h * 0.86 - clear * 0.92) * t ** 0.9 * sheet.get("spring", 0.75)
            turn, steep = k * GOLDEN + dice.normal(0, 0.2), np.interp(t, [0, 0.5, 1], sheet.get("steep", [0.35, 0.75, 1.6]))
            way = unit([np.cos(turn), steep, np.sin(turn)])
            # As long as it takes to come out of the egg.
            long = next((s for s in np.arange(0.4, 2 * h, 0.1) if (y0 + way[1] * s - middle) ** 2 / half ** 2 + (way[0] ** 2 + way[2] ** 2) * s * s / reach ** 2 > 0.86), 1.0)
            line = curve(on(y0), way, long * dice.uniform(0.85, 1.05), sheet.get("bend", 0.25), 7, 0.35, dice)
            plant.bough(line, np.linspace(wide(y0) * 0.55, 0.012, 8), 6, 3)
            dress(line, 0.45, size * 0.5, False)
            for j in range(2, 7):
                for side in (-1, 1):
                    level = unit(np.cross([0, 1, 0], line[j] - line[j - 1])) * side
                    twist = level * 0.9 + unit(line[j] - line[j - 1]) * 0.7 + [0, dice.uniform(-0.25, 0.55), 0]
                    less = curve(line[j - 1], twist, long * dice.uniform(0.24, 0.4), 0.2, 3, 0.4, dice)
                    plant.bough(less, np.linspace(0.02, 0.006, 4), 3, 0)
                    dress(less, 0.3, size * 0.42, False)
    # A bough that leaves the egg would show, so its twigs are left out. From a street away one in `thin` stands for all, and is that much larger.
    kept = [s for s in spots if tiers or np.linalg.norm([s[0][0] / reach, (s[0][1] - middle) / half, s[0][2] / reach]) < 1.04]
    thin = sheet.get("thin", 4)
    for k, (at, way, face, small) in enumerate(kept):
        leaf(at, way, face, dice.uniform(0.85, 1.2) * small, True, False)
        if k % thin == 0: leaf(at, way, face, 1.0 * thin ** 0.42 * small, False, True)
    return plant


def palm(sheet, seed):
    """A palm: one stem and a head of leaves, feathers or fans, each from its own angle and hanging by its own weight."""
    plant = Plant(sheet, seed)
    dice = plant.dice
    # No two of a row are as high or as straight as each other. Only where the sheet asks for it are the dice thrown.
    h = plant.height = sheet["height"] * (dice.uniform(1 - sheet["vary"], 1 + sheet["vary"]) if sheet.get("vary") else 1.0)
    lean, f = sheet.get("lean", 0.0) * dice.uniform(0.4, 1.0), sheet["fronds"]
    way = np.array([math.cos(seed * 1.7), 0, math.sin(seed * 1.7)])
    steps = np.linspace(0, 1, 15)
    trunk = np.array([[0, h * t, 0] + way * lean * h * (t - 0.35 * t * t - 0.65 * t ** 3 * 0.4) for t in steps])
    if sheet.get("crook"):
        aside, first = np.array([-way[2], 0, way[0]]), dice.uniform(0, 1)
        trunk = trunk + aside * (np.sin((steps * dice.uniform(0.9, 1.5) + first) * np.pi) - math.sin(first * np.pi) * (1 - steps))[:, None] * steps[:, None] ** 0.7 * sheet["crook"] * h
    thick = np.interp(steps, *zip(*sheet["stem"]))
    plant.bough(trunk, thick, 14, 7, metres=sheet.get("bark_metres", 1.0))
    head, up = trunk[-1], unit(trunk[-1] - trunk[-2])
    if "shaft" in sheet:
        # The green shaft that the feet of the leaves make round the top of the stem.
        long, r = sheet["shaft"]["length"], thick[-1]
        line = np.array([head + up * long * t for t in (0, 0.15, 0.5, 0.85, 1)])
        plant.stem(line, r * np.array([1.0, 1.22, 1.08, 0.75, 0.4]), plant.near[LEAF], 10, tone=0.95)
        plant.stem(line, r * np.array([1.0, 1.22, 1.08, 0.75, 0.4]), plant.mid[LEAF], 6, tone=0.95)
        for part in (plant.near, plant.mid):
            # It wears the green of the leaves: one spot of the picture's own patch for it.
            part[LEAF].uv[-1] = np.column_stack([np.interp(part[LEAF].uv[-1][:, 0] % 1, [0, 1], [0.905, 0.955]), np.interp(part[LEAF].uv[-1][:, 1], [0, long], [0.99, 0.51])])
        plant.ribs.append((line, r * np.array([1.0, 1.22, 1.08, 0.75, 0.4]), sheet["shaft"]["tone"]))
        head = head + up * long * 0.92
    many = f["count"]
    for k in range(many):
        t = (k + 0.5) / many
        # Young leaves stand up in the middle, old ones hang round the edge.
        rise = math.radians(np.interp(t, [0, 1], f["angle"]) + dice.normal(0, 5))
        turn = k * GOLDEN + dice.normal(0, 0.12)
        out = np.array([math.cos(turn), 0, math.sin(turn)])
        long = f["length"] * dice.uniform(0.9, 1.06) * np.interp(t, [0, 0.12, 1], [0.7, 1, 0.97])
        foot = head + out * thick[-1] * 0.6 - up * 0.35 * t * f.get("collar", 0.5)
        line = curve(foot, out * math.cos(rise) + np.array([0, math.sin(rise), 0]), long, -f["droop"] * math.cos(rise * 0.8), 10)
        open_ = np.interp(t, [0, 0.75, 1], [1.0, 0.85, 0.62])
        if f["kind"] == "feather": feather(plant, line, f, open_, up, out)
        elif "parts" in f: parted(plant, line, f, open_, out, t)
        else: fan(plant, line, f, open_, up, out)
    for k in range(sheet.get("nuts", 0)):
        turn = k * GOLDEN
        at = head + np.array([math.cos(turn), 0, math.sin(turn)]) * (thick[-1] + 0.16) - up * (0.35 + 0.12 * (k % 3))
        r = 0.13
        plant.stem(np.array([at + [0, r * s, 0] for s in (-1.1, -0.8, 0, 0.7, 1.05)]), r * np.array([0.05, 0.65, 1.0, 0.75, 0.05]), plant.near[LEAF], 7, tone=0.6)
        plant.near[LEAF].uv[-1] = np.column_stack([np.full(len(plant.near[LEAF].uv[-1]), 0.93), np.interp(plant.near[LEAF].uv[-1][:, 1], [0, 0.4], [0.9, 0.6])])
    plant.height = float(max(q[0][:, 1].max() for q in plant.quads))
    return plant


def feather(plant, line, f, open_, up, out):
    """A feather leaf. Near, every leaflet is there. Farther, its picture on two halves that hang a little."""
    dice = plant.dice
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    whole, stalk = far[-1], f["stalk"]
    spot = lambda s: np.array([np.interp(s, far, line[:, i]) for i in range(3)])
    level = unit(np.cross([0, 1, 0], out))
    ways = np.gradient(line, axis=0)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    faces = np.cross(ways, level)
    faces *= np.sign(faces @ up + 1e-6)[:, None]
    tilt = dice.normal(0, 0.25)
    levels = level * math.cos(tilt) + faces * math.sin(tilt)
    # The rib, three-sided.
    r = f.get("rib", 0.022)
    radii = np.interp(far / whole, [0, stalk, 1], [r * 1.5, r, r * 0.12])
    m = plant.near[LEAF]
    plant.stem(line[::2], radii[::2], m, 3, tone=open_)
    m.uv[-1] = np.column_stack([np.full(len(m.uv[-1]), 0.98), np.interp(m.uv[-1][:, 1], [0, whole], [0.98, 0.52])])
    plant.ribs.append((line[::2], radii[::2], f.get("rib_tone", [0.5, 0.52, 0.25])))
    pairs = f["pairs"]
    for k in range(pairs):
        t = (k + 0.5) / pairs
        s = whole * (stalk + (1 - stalk) * t * 0.985)
        at, i = spot(s), min(int(np.searchsorted(far, s)), len(line) - 1)
        ahead, face, level_ = ways[i], faces[i], levels[i]
        long = f["leaflet"] * draw.feather(t)
        for side in (-1, 1):
            sweep = math.radians(f.get("lean", 38) + 34 * t + dice.normal(0, 4))
            # Leaflets of some palms stand in several rows, which makes the leaf full like a brush.
            lift = math.radians(f.get("vee", 15) + dice.choice(f.get("rows", [0])) + dice.normal(0, 5))
            way = ahead * math.sin(sweep) + (level_ * side * math.cos(lift) + face * math.sin(lift)) * math.cos(sweep)
            fall = np.array([0, -f.get("hang", 0.5) * long, 0])
            mid = at + way * long * 0.55 + fall * 0.22
            tip = at + unit(way + fall / max(long, 1e-6) * 0.9) * long * 0.96 + fall * 0.12
            wide = f["blade"] * dice.uniform(0.85, 1.15)
            across = unit(np.cross(way, face)) * wide / 2
            c = dice.integers(6)
            u0, u1 = c * 0.125 + 0.006, c * 0.125 + 0.119
            p = [at - across, at + across, mid - across, mid + across, tip - across * 0.3, tip + across * 0.3]
            uv = [[u0, 0.995], [u1, 0.995], [u0, 0.75], [u1, 0.75], [u0, 0.505], [u1, 0.505]]
            phase = dice.random()
            col = np.concatenate([plant.data(np.array(p[:2]), open_, 0.1 + 0.5 * t, phase), plant.data(np.array(p[2:4]), open_, 0.3 + 0.5 * t, phase), plant.data(np.array(p[4:]), open_, 0.5 + 0.5 * t, phase)])
            shine = unit(face + 0.5 * level_ * side * 0.6)
            m.add(p, shine, uv, col, [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]])
            plant.quads.append((np.array([p[4] - across * 0.5, p[5] + across * 0.5, p[1], p[0]]), (u0, 0.505, u1, 0.995), shine, open_))
    if f.get("comb", 20): comb(plant, line, f, open_, spot, whole, far, ways, faces, levels)
    else: panes(plant, line, f, open_, whole, far, faces, levels)


def comb(plant, line, f, open_, spot, whole, far, ways, faces, levels):
    """The same leaf from some thirty metres on: a rib, and fewer, wider leaflets of one triangle each with air between them. A picture of the leaf on panes closes to a banana's blade there,
    for what is cut out of it is either there or not, however thin the leaflets are."""
    dice, m = np.random.default_rng(int(whole * 1e6) % 2 ** 31), plant.mid[LEAF]
    many, stalk, r = min(f.get("comb", 20), f["pairs"] // 2), f["stalk"], f.get("rib", 0.022)
    plant.stem(line[::3], np.interp(far[::3] / whole, [0, stalk, 1], [r * 1.7, r * 1.2, r * 0.5]), m, 3, tone=open_)
    m.uv[-1] = np.column_stack([np.full(len(m.uv[-1]), 0.98), np.interp(m.uv[-1][:, 1], [0, whole], [0.98, 0.52])])
    step = whole * (1 - stalk) / many
    for k in range(many):
        t = (k + 0.5) / many
        s = whole * (stalk + (1 - stalk) * t * 0.985)
        at, i = spot(s), min(int(np.searchsorted(far, s)), len(line) - 1)
        long = f["leaflet"] * draw.feather(t)
        for side in (-1, 1):
            sweep = math.radians(f.get("lean", 38) + 34 * t + dice.normal(0, 5))
            lift = math.radians(f.get("vee", 15) + dice.choice(f.get("rows", [0])) + dice.normal(0, 6))
            way = ways[i] * math.sin(sweep) + (levels[i] * side * math.cos(lift) + faces[i] * math.sin(lift)) * math.cos(sweep)
            # Bent by their own weight, near leaflets reach less far out than they are long.
            tip = at + unit(way + np.array([0, -f.get("hang", 0.5) * 0.75, 0])) * long * dice.uniform(0.86, 1.0)
            # Their feet overlap a little, for each tapers to a point: so the crown covers as much of the sky as the near one.
            half = ways[i] * step * 0.68
            c = dice.integers(6)
            u0, u1 = c * 0.125 + 0.03, c * 0.125 + 0.095
            col = np.concatenate([plant.data(np.array([at - half, at + half]), open_, 0.1 + 0.5 * t, 0.37), plant.data(np.array([tip]), open_, 0.5 + 0.5 * t, 0.37)])
            m.add([at - half, at + half, tip], unit(faces[i] + 0.3 * levels[i] * side), [[u0, 0.97], [u1, 0.97], [(u0 + u1) / 2, 0.62]], col, [[0, 1, 2]])


def panes(plant, line, f, open_, whole, far, faces, levels):
    """The leaf as a picture on five pairs of panes: `comb` 0, for leaves that are full like a brush."""
    cuts = np.linspace(0, len(line) - 1, 6).round().astype(int)
    wide = f["leaflet"] * 0.93
    p, uv, n, col = [], [], [], []
    for i in cuts:
        t = far[i] / whole
        drop, level_ = -np.array([0, f.get("hang", 0.5) * wide * 0.42, 0]) + faces[i] * math.sin(math.radians(f.get("vee", 15))) * wide * 0.6, levels[i]
        for side in (-1, 0, 1):
            p.append(line[i] + level_ * side * wide + (drop if side else 0))
            uv.append([0.004 + 0.99 * t, 0.1875 + side * 0.183])
            n.append(unit(faces[i] + level_ * side * 0.45))
            col.append(plant.data(p[-1], open_, 0.6 * t + 0.25 * abs(side), 0.37)[0])
    t = [[a, a + 1, a + 4, a, a + 4, a + 3] for i in range(5) for a in (i * 3, i * 3 + 1)]
    plant.mid[LEAF].add(p, n, uv, col, t)


def fan(plant, line, f, open_, up, out):
    """A fan leaf on its stalk: a half-folded disc that hangs at the rim."""
    dice = plant.dice
    foot, ahead = line[-1], unit(line[-1] - line[-2])
    level = unit(np.cross([0, 1, 0], out))
    r = f.get("rib", 0.015)
    for part, k in ((plant.near, 1), (plant.mid, 3)):
        m = part[LEAF]
        plant.stem(line[::k], np.linspace(r * 1.4, r * 0.7, len(line[::k])), m, 3, tone=open_)
        m.uv[-1] = np.column_stack([np.full(len(m.uv[-1]), 0.98), np.interp(m.uv[-1][:, 1], [0, f["length"]], [0.98, 0.52])])
    plant.ribs.append((line, np.linspace(r * 1.4, r * 0.7, len(line)), f.get("rib_tone", [0.5, 0.52, 0.25])))
    # No two are held alike: each is rolled about its stalk.
    roll = dice.normal(0, f.get("roll", 0.35))
    level = level * math.cos(roll) + np.cross(ahead, level) * math.sin(roll)
    face = np.cross(ahead, level)
    face *= np.sign(face @ [0, 1, 0] + 1e-6)
    tilt = f.get("tilt", 0.5)
    ahead = unit(ahead - np.array([0, tilt * 0.4, 0]))
    size, phase = f["blade_length"] * dice.uniform(0.88, 1.08), dice.random()
    for part, rings, spokes in ((plant.near, 3, 14), (plant.mid, 1, 6)):
        p, uv, n, col, t = [foot], [[0.25, 0.75]], [unit(face + ahead * 0.2)], [plant.data(foot, open_, 0.2, phase)[0]], []
        for i in range(1, rings + 1):
            s = i / rings
            for j in range(spokes + 1):
                a = (j / spokes - 0.5) * math.radians(f.get("spread", 300))
                q = foot + (ahead * math.cos(a) + level * math.sin(a)) * size * s
                q = q + face * size * s * f.get("cup", 0.25) * abs(math.sin(a / 2)) - np.array([0, 1, 0]) * size * f.get("hang", 0.35) * s ** 3
                p.append(q)
                uv.append([0.25 + 0.246 * s * math.sin(a), 0.75 - 0.246 * s * math.cos(a)])
                n.append(unit(face + (ahead * math.cos(a) + level * math.sin(a)) * 0.4))
                col.append(plant.data(q, open_ * (0.75 + 0.25 * s), 0.2 + 0.6 * s, phase)[0])
        w = spokes + 1
        for j in range(spokes): t.append([0, 1 + j, 2 + j])
        for i in range(rings - 1):
            for j in range(spokes):
                a = 1 + i * w + j
                t += [[a, a + w, a + w + 1], [a, a + w + 1, a + 1]]
        part[LEAF].add(p, n, uv, col, t)
    top = foot + ahead * size - np.array([0, size * f.get("hang", 0.35) * 0.6, 0])
    low = foot - ahead * size
    plant.quads.append((np.array([top - level * size, top + level * size, low + level * size, low - level * size]), (0.004, 0.504, 0.496, 0.996), unit(face), open_))


def parted(plant, line, f, open_, out, age):
    """A fan leaf in `parts`: folded along its middle, joined near the stalk, and beyond that every part bends down by its own weight, so that sky shows between them.
    `age` runs from 0, the youngest leaf, to 1. From `old` on it wears the picture of an old leaf and hangs together like a closed umbrella."""
    dice, old = plant.dice, age >= f.get("old", 2.0)
    foot, ahead = line[-1], unit(line[-1] - line[-2])
    level = unit(np.cross([0, 1, 0], out))
    r = f.get("rib", 0.015)
    for part, k in ((plant.near, 2), (plant.mid, 5)):
        m = part[LEAF]
        plant.stem(line[::k], np.linspace(r * 1.6, r * 0.8, len(line[::k])), m, 3, tone=open_)
        m.uv[-1] = np.column_stack([np.full(len(m.uv[-1]), 0.98), np.interp(m.uv[-1][:, 1], [0, f["length"]], [0.98, 0.52])])
    plant.ribs.append((line, np.linspace(r * 1.6, r * 0.8, len(line)), f.get("rib_tone", [0.5, 0.52, 0.25])))
    roll = dice.normal(0, f.get("roll", 0.45))
    level = level * math.cos(roll) + np.cross(ahead, level) * math.sin(roll)
    face = np.cross(ahead, level)
    face *= np.sign(face @ [0, 1, 0] + 1e-6)
    ahead = unit(ahead - np.array([0, f.get("tilt", 0.5) * 0.4, 0]) * (1 - abs(ahead[1])))
    face = unit(face - ahead * (face @ ahead))
    size, phase = f["blade_length"] * dice.uniform(0.85, 1.1) * np.interp(age, [0, 0.1], [0.8, 1]), dice.random()
    whole, joined = math.radians(f.get("spread", 280)), f.get("joined", 0.4)
    # The youngest leaves are hardly unfolded, and an old one closes again.
    spread = whole * (0.72 if old else np.interp(age, [0, 0.2], [0.6, 1.0]))
    fold = 1.0 if old else np.interp(age, [0, 0.25], [1.1, f.get("cup", 0.45)])
    middle = 0.25 if old else 0.75
    reach = (joined, joined + (1 - joined) * 0.5, 1.0)

    def ray(a, hang, twist=0.0):
        """Where a blade at the angle `a` goes: to the end of the joined part, half way beyond it, and to its tip."""
        d = unit(ahead * math.cos(a) + level * math.sin(a) + face * (fold * abs(math.sin(a / 2)) + twist))
        p, spots = foot, []
        for i, leg in enumerate((joined, (1 - joined) * 0.5, (1 - joined) * 0.5)):
            if i: d = unit(d - np.array([0, hang * (0.35 if i == 1 else 1.0) * (0.35 + math.hypot(d[0], d[2])), 0]))
            p = p + d * size * leg
            spots.append(p)
        return spots

    def spot(a, s): return [0.25 + 0.246 * s * math.sin(a), middle - 0.246 * s * math.cos(a)]

    for part, many in ((plant.near, f["parts"]), (plant.mid, max(f["parts"] // 3, 4))):
        rows = (0, 1, 2) if part is plant.near else (0, 2)
        for j in range(many):
            a0, a1 = j / many - 0.5, (j + 1) / many - 0.5
            hang, twist = f.get("hang", 0.8) * dice.uniform(0.55, 1.45), dice.normal(0, 0.16)
            left, right = ray(a0 * spread, hang, twist), ray(a1 * spread, hang, twist)
            # The joined part belongs to all: its corners meet those of the neighbours.
            left[0], right[0] = ray(a0 * spread, 0)[0], ray(a1 * spread, 0)[0]
            way = ahead * math.cos((a0 + a1) / 2 * spread) + level * math.sin((a0 + a1) / 2 * spread)
            p, uv, n = [foot], [[0.25, middle]], [unit(face + ahead * 0.2)]
            col = [plant.data(foot, open_ * 0.8, 0.15, phase)]
            for k in rows:
                p += [left[k], right[k]]
                uv += [spot(a0 * whole, reach[k]), spot(a1 * whole, reach[k])]
                n += [unit(face + way * (0.15 + 0.3 * k) + face * twist)] * 2
                col.append(plant.data(np.array([left[k], right[k]]), open_ * (0.8 + 0.1 * k), 0.3 + 0.3 * k, (phase + 0.11 * j) % 1))
            t = [[0, 1, 2]]
            for i in range(len(rows) - 1): t += [[1 + 2 * i, 3 + 2 * i, 4 + 2 * i], [1 + 2 * i, 4 + 2 * i, 2 + 2 * i]]
            part[LEAF].add(p, n, uv, np.concatenate(col), t)
    # From afar two halves, each hanging to its side. The corners go round: upper left, upper right, lower right, lower left of the picture.
    v0, hang = (0.004 if old else 0.504), f.get("hang", 0.8)
    tip = ray(0.0, hang)[2]
    low = foot - (tip - foot) * 0.9
    for side in (-1, 1):
        edge = ray(side * math.pi / 2 * spread / whole, hang)[2] - foot
        if side < 0: corners, region = [tip + edge, tip, low, low + edge], (0.004, v0, 0.25, v0 + 0.492)
        else: corners, region = [tip, tip + edge, low + edge, low], (0.25, v0, 0.496, v0 + 0.492)
        plant.quads.append((np.array(corners), region, unit(face + level * side * 0.4), open_))


def bush(sheet, seed):
    """A clipped or loose shrub: twigs on the skin of an egg, looking out."""
    plant = Plant(sheet, seed)
    dice, h, reach, size = plant.dice, sheet["height"], sheet["reach"], sheet["twig"]
    foot = sheet.get("clear", 0.0)
    if foot: plant.bough(curve([0, 0, 0], [0, 1, 0], foot + (h - foot) * 0.5, 0, 4, 0.1, dice), np.linspace(sheet["bole"], sheet["bole"] * 0.5, 5), 7, 4)
    middle, half = (h + foot) / 2, (h - foot) / 2
    many, thin = sheet["twigs"], sheet.get("thin", 4)
    for k in range(many):
        y = 1 - 2 * (k + 0.5) / many
        turn = k * GOLDEN
        flat = math.sqrt(1 - y * y)
        n = np.array([flat * math.cos(turn), y, flat * math.sin(turn)])
        loose = 1 + dice.normal(0, sheet.get("loose", 0.03))
        at = np.array([0, middle, 0]) + n * [reach, half, reach] * 0.9 * loose
        side = unit(np.cross(n, dice.normal(0, 1, 3)))
        way = unit(side * 0.8 + n * sheet.get("bristle", 0.45) + [0, 0.35, 0])
        c = dice.integers(4)
        region = (c % 2 / 2 + 0.004, c // 2 / 2 + 0.004, c % 2 / 2 + 0.496, c // 2 / 2 + 0.496)
        open_ = np.clip(0.72 + 0.28 * y + dice.normal(0, 0.08), 0.35, 1)
        spin = unit(n + 0.45 * dice.normal(0, 1, 3))
        at = at - way * size * 0.4
        plant.card(at, way, spin, size, size, region, open_, unit(n + 0.25 * spin), near=True, flutter=0.3)
        if k % thin == 0: plant.card(at - way * size * (thin ** 0.45 - 1) * 0.4, way, spin, size * thin ** 0.45, size * thin ** 0.45, region, open_, n, near=False, mid=True, flutter=0.3)
    return plant


def hedge(sheet, seed):
    """One metre of clipped hedge along x: a dark core, and twigs that break its faces. From a street away only the core, a little larger."""
    plant = Plant(sheet, seed)
    dice, h, w, size = plant.dice, sheet["height"], sheet["reach"], sheet["twig"]
    wall = (0.004, 0.004, 0.996, 0.496)

    round_ = sheet.get("round", 0.0)
    # The picture shows `wall` metres of the face. A hedge of one metre takes its own part of it, every other one mirrored, so that a row does not beat.
    metres = sheet.get("wall", 1.0)
    first = dice.uniform(0, 1 - 1 / metres) * (wall[2] - wall[0]) + wall[0] if metres > 1 else wall[0]
    ends = [first, first + (wall[2] - wall[0]) / metres][::-1 if metres > 1 and seed % 2 else 1]

    def core(mesh, wide, high, steps):
        # From the foot of one side over the top to the other foot. `round` is how much of the breadth and height its shoulders take.
        r = round_ * min(wide, high)
        turn = np.linspace(0, math.pi / 2, steps if r else 1)
        line = [(wide, 0.0)] + [(wide - r + r * math.cos(a), high - r + r * math.sin(a)) for a in turn]
        # With a corner in the middle of the top, or the picture would be drawn out over it in stripes.
        line = np.array([*(line if r else [(wide, 0.0), (wide, high)]), (0.0, high)] + [(-z, y) for z, y in (line if r else [(wide, 0.0), (wide, high)])[::-1]])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        for k, (a, b) in enumerate(zip(line, line[1:])):
            n = np.array([0, abs(a[0] - b[0]), (b[1] - a[1]) if a[0] + b[0] > 0 else (a[1] - b[1])])
            out = lambda q: unit([0, max(q[1] - high + r, 0) + 0.25 * r, math.copysign(max(abs(q[0]) - wide + r, 0), q[0])]) if r else unit(n + [0, 0.25 * np.linalg.norm(n), 0])
            # The picture stands upright on both sides and ends on the middle of the top.
            v = [wall[3] - min(s, far[-1] - s) / max(far[-1] / 2, 0.5 * metres) * (wall[3] - wall[1]) for s in far[k:k + 2]]
            p = [[-0.5, a[1], a[0]], [0.5, a[1], a[0]], [0.5, b[1], b[0]], [-0.5, b[1], b[0]]]
            open_ = [0.45 + 0.55 * q[1] / high for q in p]
            mesh.add(p, [out(a), out(a), out(b), out(b)], [[ends[0], v[0]], [ends[1], v[0]], [ends[1], v[1]], [ends[0], v[1]]], plant.data(np.array(p), np.array(open_)) * [0, 1, 1, 1], [[0, 1, 2], [0, 2, 3]])
        for x in (-0.5, 0.5):
            p = [[x, y, z] for z, y in line]
            uv = [[ends[0] + (0.5 + z) * (ends[1] - ends[0]), wall[3] - min(y / 0.5 / metres, 1) * (wall[3] - wall[1])] for z, y in line]
            mesh.add(p, [2 * x, 0.25, 0], uv, plant.data(np.array(p), np.array([0.45 + 0.4 * y / high for _, y in line])) * [0, 1, 1, 1], [[0, i, i + 1] for i in range(1, len(line) - 1)])

    core(plant.near[LEAF], w * 0.86, h * 0.92, 4)
    core(plant.mid[LEAF], w, h, 2)
    for k in range(sheet["twigs"]):
        s = dice.uniform(0, 2 * h + 2 * w)
        x = dice.uniform(-0.5, 0.5)
        if s < 2 * h: at, n = np.array([x, s % h, w * (1 if s < h else -1)]), np.array([0, 0.1, 1.0 if s < h else -1.0])
        else: at, n = np.array([x, h, s - 2 * h - w]), np.array([0, 1.0, 0])
        if round_:
            # On the round of the shoulder and not out in the corner.
            r = round_ * min(w, h)
            off = np.array([0, max(at[1] - h + r, 0), math.copysign(max(abs(at[2]) - w + r, 0), at[2])])
            if off[1] and off[2]: n = unit(off); at = at - off + n * r
        way = unit(np.cross(n, dice.normal(0, 1, 3)) + n * 0.45 + [0, 0.5, 0])
        c = dice.integers(2)
        region = (c / 2 + 0.004, 0.504, c / 2 + 0.496, 0.996)
        open_ = np.clip(0.5 + 0.5 * at[1] / h + dice.normal(0, 0.08), 0.3, 1)
        spin = unit(n + 0.5 * dice.normal(0, 1, 3))
        plant.card(at - way * size * 0.55 - n * 0.02, way, spin, size, size, region, open_, unit(n + 0.3 * spin), flutter=0.2)
    return plant


MAKE = {"tree": tree, "palm": palm, "bush": bush, "hedge": hedge, "scanned": lambda sheet, seed: scanned.scanned(sheet, seed, Plant)}


def leaves(sheet, folder, scans):
    """The picture that both meshes of a plant wear, 1024 x 1024, and the slopes and thickness of the same leaves where a scan tells them."""
    if sheet["form"] == "scanned": return scanned.page(sheet), None
    page = np.zeros((1024, 1024, 4), np.float32)
    pick = sheet["leaf"]
    kind = pick["scan"]
    if (folder / kind / f"{kind}.gltf").exists():
        # Whole sprays of a scanned plant. On a clipped face they lie over each other as they would on the bush.
        sprays, relief, _ = adopt.sprays_of(pick, folder, 2)
        if sheet["form"] != "hedge": return sprays, relief
        cut = [sprays[y:y + 512, x:x + 512] for y in (0, 512) for x in (0, 512)]
        page[512:] = sprays[:512]
        page[:512] = draw.wall(cut, (1024, 512), sheet.get("leaf_size", 0.12) / sheet.get("wall", 1.0) * 1024, layers=sheet.get("layers", 7.0))
        # The clipped face is thick everywhere and even enough.
        relief[512:], relief[:512] = relief[:512].copy(), [0.5, 0.5, 0.1]
        return page, relief
    if kind not in scans:
        found = {p.name.rsplit("_", 1)[1].split(".")[0]: p for p in (folder / kind).iterdir() if "_" in p.name}
        scans[kind] = draw.leaves(found["Color"], found["Opacity"])
    # `flip` names those whose stalk was taken for the tip.
    cut = [scans[kind][i][::-1].copy() if i in pick.get("flip", []) else scans[kind][i] for i in pick.get("use", range(len(scans[kind])))]
    # The scan keeps its veins and blotches. Its mean colour is the one read from photographs.
    mean = np.mean([(c[:, :, :3] * c[:, :, 3:]).sum((0, 1)) / c[:, :, 3].sum() for c in cut], axis=0)
    cut = [np.dstack([np.clip(c[:, :, :3] * (np.array(pick["tone"]) / mean) ** pick.get("pull", 1.0), 0, 1), c[:, :, 3]]) for c in cut]
    if sheet["form"] == "hedge":
        for k in range(2): page[512:, k * 512:k * 512 + 512] = draw.twig(cut, sheet.get("twigs_like", {}), 512, 11 + k)
        page[:512] = draw.wall(cut, (1024, 512), sheet.get("leaf_size", 0.035) * 1024)
        return page, None
    if sheet["form"] != "palm":
        for k in range(4): page[k // 2 * 512:k // 2 * 512 + 512, k % 2 * 512:k % 2 * 512 + 512] = draw.twig(cut, sheet.get("twigs_like", {}), 512, 11 + k)
        return page, None
    f = sheet["fronds"]
    flat = np.concatenate([np.zeros((512, 1024, 3)) + pick["tone"], np.zeros((512, 1024, 1))], axis=2)
    if f["kind"] == "feather":
        draw_ = dict(pairs=int(f["pairs"] * 1.5), stalk=f["stalk"], lean=f.get("lean", 38), blade=f["blade"] / f["length"] * 1.25, rib=f.get("rib", 0.022) / f["leaflet"] / 1.6, rib_tone=f.get("rib_tone", [0.5, 0.52, 0.25]))
        flat[:384] = draw.frond(cut, draw_, (1024, 384))
    page[:512] = flat
    page[512:] = np.concatenate([np.zeros((512, 1024, 3)) + pick["tone"], np.zeros((512, 1024, 1))], axis=2)
    if f["kind"] == "feather":
        for c in range(6):
            canvas = draw.Canvas(128, 512, 1)
            canvas.quad(cut[c % len(cut)], [[8, 2], [120, 2], [120, 510], [8, 510]], 0.92 + 0.03 * c)
            page[512:, c * 128:c * 128 + 128] = canvas.picture()
    else:
        page[512:, :512] = fan_picture(cut, f)
        if "parts" in f: page[:512, :512] = fan_picture(cut, f, seed=9, tone=f.get("old_tone"), torn=0.3)
    # Shaft, nuts and ribs: plain, but shaded along their length.
    for u0, u1, tone in ((0.89, 0.965, sheet.get("shaft", {}).get("tone", [0.36, 0.45, 0.16])), (0.97, 1.0, f.get("rib_tone", [0.5, 0.52, 0.25]))):
        a, b = int(u0 * 1024), int(u1 * 1024)
        shade = np.linspace(1.12, 0.88, 512)[:, None, None] * (1 + 0.05 * np.random.default_rng(3).normal(0, 1, (512, b - a, 1)))
        page[512:, a:b] = np.concatenate([np.clip(np.array(tone) * shade, 0, 1), np.ones((512, b - a, 1))], axis=2)
    return page, None


def fan_picture(cut, f, size=512, seed=5, tone=None, torn=0.0):
    """A fan seen from its face: blades from one point, joined for part of their length. An old leaf has a `tone` of its own and lacks a share of its tips."""
    if tone:
        mean = np.mean([(c[:, :, :3] * c[:, :, 3:]).sum((0, 1)) / c[:, :, 3].sum() for c in cut], axis=0)
        cut = [np.dstack([np.clip(c[:, :, :3] * np.array(tone) / mean, 0, 1), c[:, :, 3]]) for c in cut]
    dice, canvas = np.random.default_rng(seed), draw.Canvas(size, size)
    many, spread, joined = f["blades"], math.radians(f.get("spread", 300)), f.get("joined", 0.45)
    middle, r = np.array([size / 2, size / 2]), size * 0.49
    order = sorted(range(many), key=lambda k: -abs(k - many / 2))
    for k in order:
        a = ((k + 0.5) / many - 0.5) * spread
        ahead, across = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])
        wide = 2 * r * joined * math.tan(spread / many / 2) * f.get("slim", 1.25)
        long = r * dice.uniform(0.9, 1.0) * np.interp(abs(a), [0, spread / 2], [1, 0.8])
        if torn and dice.random() < torn: long *= dice.uniform(0.6, 0.85)
        one, shade = cut[dice.integers(len(cut))], dice.uniform(0.8, 1.1)
        h = one.shape[0]
        solid = one.copy()
        solid[:, :, 3] = np.maximum(solid[:, :, 3], 0)
        knee = middle + ahead * r * joined
        canvas.shape([middle, knee + across * wide / 2, knee - across * wide / 2], np.array(f.get("web", one[h // 2:, :, :3].mean((0, 1)))) * shade)
        canvas.quad(solid, [middle + ahead * long - across * wide / 2, middle + ahead * long + across * wide / 2, knee - ahead * r * 0.12 + across * wide / 2, knee - ahead * r * 0.12 - across * wide / 2], shade)
    return canvas.picture()


def afar(plant, page, bark, views=((0.0, 0), (math.pi / 2, 0)), size=CELL):
    """The plant as it is seen from two sides and from above, and the way each spot faces. All cells hold the same square of metres.

    Beside the way it faces stands how much of a spot is wood: light does not go through that, and it does not have the tone of the leaves. 1 is all leaf and 0.5 all wood, since a picture
    keeps no colours where its alpha is nothing."""
    side = plant.side = max(plant.height, 2 * plant.reach) * 1.04
    out = []
    wood = np.array(bark)
    # Between the boughs a stem stands in their shade, which nobody works out for a picture.
    clear = plant.sheet.get("clear", 0) / plant.height
    shaded = lambda y: np.interp(y / plant.height, [0, clear, clear + 0.15, 1], [1, 0.85, 0.5, 0.55]) if clear else 1.0
    for turn, above in (*views, (0.0, 1)):
        c, s = math.cos(turn), math.sin(turn)
        x, z = np.array([c, 0, -s]), np.array([s, 0, c])
        # From above north is up. From the side the foot stands in the middle of the lower edge.
        flat = (lambda p: np.column_stack([p @ x / side + 0.5, p[:, 2] / side + 0.5]) * size) if above else (lambda p: np.column_stack([p @ x / side + 0.5, 1 - p[:, 1] / side]) * size)
        deep = (lambda p: p[..., 1]) if above else (lambda p: p @ z)
        faced = lambda n: np.array([n @ x, -n[2], n[1]] if above else [n @ x, n[1], n @ z])
        canvas, todo = draw.Canvas(size, size, beside=4), []
        for line, r in plant.wood:
            for a, b, r0, r1 in zip(line, line[1:], r, r[1:]): todo.append((deep((a + b) / 2), "wood", (np.array([a, b]), (r0, r1), wood * shaded((a[1] + b[1]) / 2))))
        for line, r, tone in plant.ribs:
            for a, b, r0, r1 in zip(line, line[1:], r, r[1:]): todo.append((deep((a + b) / 2), "wood", (np.array([a, b]), (r0, r1), np.array(tone) * 0.9)))
        for quad in plant.quads: todo.append((deep(quad[0].mean(0)), "leaf", quad))
        for _, what, one in sorted(todo, key=lambda t: t[0]):
            if what == "wood":
                p, r, tone = one
                q = flat(p)
                if np.linalg.norm(q[1] - q[0]) < 0.3: continue
                canvas.stroke(q, np.maximum(np.array(r) * 2 / side * size, 0.35), tone, (0.5, 0.5, 1.0, 0.5))
                continue
            corners, (u0, v0, u1, v1), n, open_ = one
            cut = page[int(v0 * 1024):int(v1 * 1024), int(u0 * 1024):int(u1 * 1024)]
            n = faced(n)
            if n[2] < 0: n = n * [1, 1, -1]
            canvas.quad(cut, flat(corners), 0.35 + 0.65 * open_, [*(unit(n) * 0.5 + 0.5), 1.0])
        out.append((canvas.picture(), canvas.picture(True)))
    return out


def bark(sheet, folder, path):
    """The scanned bark of a plant, packed for stem.gdshader: a folder beside the leaves with a colour and a normal picture, by the names that ambientCG or Poly Haven give them."""
    found = {}
    for p in sorted((folder / sheet["scan"]).iterdir()):
        for part, ends in (("colour", ("_Color", "_diff")), ("normal", ("_NormalGL", "_nor_gl"))):
            if p.suffix.lower() in (".jpg", ".png") and p.stem.endswith(ends): found[part] = cv2.imread(str(p))
    if len(found) < 2: raise SystemExit(f"{folder / sheet['scan']} has no colour or no normal picture of bark")
    ok, data = cv2.imencode(".jpg", pack(found["colour"], found["normal"], sheet.get("size", 1024)), [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    path.write_bytes(data.tobytes())


def one(name, sheet, folder, out):
    """The files of one kind, its row of the book, and its pictures from afar."""
    if "model" in sheet: sheet = {**sheet, "model": str(next((folder / sheet["model"]).glob("*.gltf")))}
    row, pictures = {"variants": []}, []
    if sheet["form"] == "scan":
        page, relief, plants = adopt.one(sheet, folder, Plant)
    else: (page, relief), plants = leaves(sheet, folder, {}), [(MAKE[sheet["form"]](sheet, seed), None, sheet) for seed in sheet.get("seeds", [1, 2])]
    draw.write(out / f"{name}.leaf.bin", page)
    # Beside the leaves of a scan: which way each spot is tilted, and how thin it is.
    if relief is not None: draw.write(out / f"{name}.leaf_n.bin", relief, 95)
    for k, (plant, tree, own) in enumerate(plants):
        save(out / f"{name}_{k}.glb.bin", {"near": plant.near, "mid": plant.mid})
        # What stands there, not what the sheet asked for: twigs of a small bush reach well over it.
        plant.height = max(float(m.arrays()[0][:, 1].max()) for m in plant.near.values() if m.count)
        plant.side = max(plant.height, 2 * plant.reach) * 1.04
        # A hedge is a body, not a picture, however far it is.
        flat = sheet["form"] != "hedge"
        if flat: pictures.append(adopt.afar(plant, tree, own, page, CELL) if tree else afar(plant, page, sheet.get("bark_tone", [0.42, 0.38, 0.32])))
        row["variants"].append({"mesh": f"{name}_{k}.glb.bin", "far": len(pictures) - 1 if flat else -1, "side": round(plant.side, 3), "height": round(plant.height, 2), "reach": round(plant.reach, 3),
                                "triangles": [sum(m.triangles for m in part.values()) for part in (plant.near, plant.mid)]})
    row.update(leaf=f"{name}.leaf.bin", **({} if relief is None else {"leaf_n": f"{name}.leaf_n.bin"}), bark=sheet.get("bark"), bark_tone=sheet.get("bark_tone", [0.42, 0.38, 0.32]), form=sheet["form"])
    if "bark_scan" in sheet:
        # Plants with the same bark share it.
        file = f"{sheet.get('bark') or name}.bark.bin"
        bark(sheet["bark_scan"], folder, out / file)
        row["bark_scan"] = [file, sheet["bark_scan"].get("metres", 1.0)]
    return row, pictures


def main(sheets, folder, out, only=None):
    sheets, folder, out = json.loads(Path(sheets).read_text()), Path(folder), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows, pictures = {}, []
    names = [n for n in sheets["plants"] if not only or n in only]
    # Each kind on a processor of its own. A scan of a tree takes up to 2 GB while it is read, so only two of those at a time.
    scan = lambda sheet: sheet.get("scan") or sheet.get("leaf", {}).get("scan", "")
    scans = any((folder / scan(sheets["plants"][n]) / f"{scan(sheets['plants'][n])}.gltf").exists() for n in names)
    with ProcessPoolExecutor(max(1, min(2 if scans else 4, len(names)))) as pool:
        for name, (row, seen) in zip(names, pool.map(one, names, [sheets["plants"][n] for n in names], [folder] * len(names), [out] * len(names))):
            for v in row["variants"]: v["far"] = v["far"] + len(pictures) if v["far"] >= 0 else -1
            pictures += seen
            rows[name] = row
            print(name, [v["triangles"] for v in row["variants"]], flush=True)
    across = 2
    # Hedges alone have no picture from afar, but grove.gd wants a file.
    down = max(math.ceil(len(pictures) / across), 1)
    whole = np.zeros((2, down * CELL, across * 3 * CELL, 4), np.float32)
    for k, views in enumerate(pictures):
        for i, pair in enumerate(views):
            y, x = k // across * CELL, (k % across * 3 + i) * CELL
            for w in (0, 1): whole[w, y:y + CELL, x:x + CELL] = pair[w]
    draw.write(out / "far.bin", whole[0])
    draw.write(out / "far_n.bin", whole[1], 101)
    (out / "planting.json").write_text(json.dumps({"version": 1, "far": {"cell": CELL, "across": across, "down": down}, "plants": rows}, indent=1) + "\n")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5): raise SystemExit(__doc__)
    main(*sys.argv[1:4], sys.argv[4].split(",") if len(sys.argv) == 5 else None)
