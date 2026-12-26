#!/usr/bin/env python3
"""Whole rooms behind panes, as flat pictures that stand one behind the other: python3 recipes/goods/rooms.py CACHE [pack | NAME ...]

A café is no wall of shelves. For each kind of such a room three pictures of 4.8 by 2.4 m are drawn: `back`, the counter and the wall behind it, and two rows of what stands before it with nothing round
it, `near` and `mid`. For every shop, also those with shelves, four pictures say what is `over` 2.4 m, and two hold four things that `hang` from the ceiling. fronts/ puts them at their depths, where they
shift against each other as one goes by.

Furniture is scanned (Poly Haven, CC0, as in things.json, brought by tools/polyhaven.py), people are those of assets/people. Which stands where is made up. Needs Blender's module bpy, numpy and opencv.
About a minute a picture on two cores. Writes assets/goods/shops/rooms.
"""
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent.parent
OUT = ENGINE / "assets/goods/shops/rooms"
sys.path.insert(0, str(HERE))
# Metres that a picture shows, and pixels.
ROOM = (4.8, 2.4, 768, 384)
HANG = (4.8, 1.2, 768, 192)
KINDS = ["cafe", "restaurant", "salon", "clinic"]
OVERS = ["stock", "menu", "plain", "frames"]
HANGS = ["lamps", "duct", "tubes", "fans"]
WOOD, DARK, STEEL, WHITE = (0.55, 0.38, 0.23), (0.2, 0.15, 0.12), (0.62, 0.63, 0.64), (0.86, 0.85, 0.82)


class Room:
    """A Set of make.py with people in it, and with a wall, a counter and lamps."""

    def __init__(self, cache, seed):
        import make
        self.s = make.Set(cache, seed)
        self.dice, self.box, self.put, self.lit = self.s.dice, self.s.box, self.s.put, []

    def person(self, cast, who, clip, at, turn=0.0, moment=0.3, tint=None):
        """Somebody of assets/people in one moment of a clip. `turn` 0 looks at the pane."""
        import bpy
        import cv2
        import numpy as np
        folder = ENGINE / "assets/people" / cast
        one = json.loads((folder / "crowd.json").read_text())["people"][who]
        level, data = one["levels"][0], (folder / f"{one['person']}.crowd.bin").read_bytes()
        part = lambda key, kind, n: np.frombuffer(data[int(level[key][0]):int(level[key][0] + level[key][1])], kind).reshape(-1, n)
        rows = np.frombuffer((folder / f"{one['person']}.bones.bin").read_bytes(), "<f2").reshape(int(one["rows"]), int(one["bones"]), 3, 4).astype(float)
        move = one["clips"][clip]
        pose = rows[int(move["from"]) + int(moment * move["frames"]) % int(move["frames"])]
        p, joints, weights = part("position", "<f4", 3).astype(float), part("joints", "u1", 4), part("weights", "u1", 4) / 255.0
        mixed = (pose[joints] * weights[:, :, None, None]).sum(1)
        q = np.einsum("nij,nj->ni", mixed, np.column_stack([p, np.ones(len(p))]))
        # Without helmet and hat.
        bare = part("helmet", "u1", 4)[:, 0] < 60
        t = part("index", "<u4", 3)
        t = t[bare[t].all(1)]
        name = f"{cast} {who} {tint}"
        if name not in bpy.data.materials:
            page = cv2.imdecode(np.frombuffer((folder / f"{one['person']}.page.bin").read_bytes(), "u1"), cv2.IMREAD_UNCHANGED)
            if page.shape[2] == 3: page = np.dstack([page, np.full(page.shape[:2], 255, "u1")])
            page = page[::-1, :, [2, 1, 0, 3]].astype(np.float32) / 255
            if tint:
                half = page.shape[1] // 2
                page[:, :half, :3] = np.clip(page[:, :half, :3] * (0.65 + 0.35 * np.array(tint) * 1.6), 0, 1)
            image = bpy.data.images.new(name, page.shape[1], page.shape[0], alpha=True)
            image.pixels.foreach_set(page.ravel())
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            nodes, links = m.node_tree.nodes, m.node_tree.links
            b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
            look = nodes.new("ShaderNodeTexImage")
            look.image = image
            links.new(look.outputs["Color"], b.inputs["Base Color"])
            links.new(look.outputs["Alpha"], b.inputs["Alpha"])
            b.inputs["Roughness"].default_value = 0.8
        mesh = bpy.data.meshes.new(name)
        # The game has y up and looks along -z. Here z is up and the pane lies towards -y.
        mesh.from_pydata(np.column_stack([q[:, 0], q[:, 2], q[:, 1]]) .tolist(), [], t[:, ::-1].tolist())
        uv = mesh.uv_layers.new()
        flat = part("uv", "<f4", 2)[t[:, ::-1].ravel()]
        uv.data.foreach_set("uv", np.column_stack([flat[:, 0], 1 - flat[:, 1]]).ravel())
        for f in mesh.polygons: f.use_smooth = True
        mesh.materials.append(bpy.data.materials[name])
        o = bpy.data.objects.new(name, mesh)
        self.s.scene.collection.objects.link(o)
        o.location, o.rotation_euler = at, (0, 0, turn)

    def lamp(self, at, size):
        """Something that shines: a ball if `size` is a number, a box otherwise. It is white in the picture and marked there."""
        import bpy
        if "shines" not in bpy.data.materials:
            m = bpy.data.materials.new("shines")
            m.use_nodes = True
            nodes = m.node_tree.nodes
            glow = nodes.new("ShaderNodeEmission")
            glow.inputs["Strength"].default_value = 4.0
            m.node_tree.links.new(glow.outputs[0], next(n for n in nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
        if isinstance(size, float): bpy.ops.mesh.primitive_uv_sphere_add(radius=size, location=at)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=at)
            bpy.context.object.scale = size
        bpy.context.object.data.materials.append(bpy.data.materials["shines"])

    def wall(self, tone, foot=None, high=1.0, low=0.0):
        self.box((-2.4, 0.0, low), (4.8, 0.05, 2.4), tone, 0.9)
        if foot: self.box((-2.4, -0.03, low), (4.8, 0.04, high), foot, 0.7)

    def slats(self, x0, x1, z0, z1, tone, step=0.09):
        for i in range(int((x1 - x0) / step)): self.box((x0 + i * step, -0.05, z0), (step * 0.62, 0.05, z1 - z0), tone, 0.7)

    def board(self, x, z, wide, high, rows, dark=(0.06, 0.07, 0.07), out=0.05):
        """A menu: lines that stand for writing."""
        self.box((x, -out, z), (wide, 0.02, high), (0.42, 0.28, 0.16), 0.6)
        self.box((x + 0.02, -out - 0.004, z + 0.02), (wide - 0.04, 0.02, high - 0.04), dark, 0.9)
        ink = (0.9, 0.88, 0.8)
        self.box((x + wide * 0.25, -out - 0.008, z + high - 0.12), (wide * 0.5, 0.004, 0.045), (0.95, 0.75, 0.35), 0.8)
        for k in range(rows):
            y = z + high - 0.2 - k * (high - 0.26) / max(rows, 1)
            self.box((x + 0.06, -out - 0.008, y), (wide * self.dice.uniform(0.3, 0.55), 0.004, 0.02), ink, 0.8)
            self.box((x + wide - 0.14, -out - 0.008, y), (0.07, 0.004, 0.02), ink, 0.8)

    def counter(self, x, wide, front, top, high=1.05, deep=0.6, out=1.3):
        self.box((x, -out, 0), (wide, deep, high - 0.05), front, 0.6)
        self.box((x - 0.03, -out - 0.04, high - 0.05), (wide + 0.06, deep + 0.08, 0.05), top, 0.35)

    def ledge(self, x, z, wide, things, deep=0.24, tone=WOOD):
        """A shelf on the wall with things in a row."""
        self.box((x, -deep, z - 0.03), (wide, deep, 0.03), tone, 0.6)
        at = x + 0.05
        while at < x + wide - 0.1:
            what = self.dice.choice(things)
            some = self.s.thing(what)
            which = self.dice.randrange(len(some))
            span = some[which][2] - some[which][1]
            small = min(1.0, 0.36 / span.z, (deep - 0.02) / span.y)
            if at + span.x * small > x + wide: break
            self.put(what, (at + span.x * small / 2, -deep / 2, z), self.dice.gauss(0, 0.2), which, small)
            at += span.x * small + self.dice.uniform(0.01, 0.07)

    def case(self, x, y, z, wide, high, deep, levels, things, tone=STEEL, inside=(0.8, 0.8, 0.77)):
        """A cabinet that is open to the front, or whose glass nobody notices, with things on each level."""
        self.box((x, y + deep - 0.02, z), (wide, 0.02, high), inside, 0.6)
        for side in (x, x + wide - 0.025): self.box((side, y, z), (0.025, deep, high), tone, 0.4)
        for k in range(levels + 1): self.box((x, y, z + k * high / levels - (0.02 if k else 0)), (wide, deep, 0.02), tone, 0.4)
        for k in range(levels):
            at = x + 0.05
            while at < x + wide - 0.08:
                what = self.dice.choice(things)
                some = self.s.thing(what)
                which = self.dice.randrange(len(some))
                span = some[which][2] - some[which][1]
                small = min(1.0, (high / levels - 0.05) / span.z, (deep - 0.05) / span.y)
                if at + span.x * small > x + wide - 0.03: break
                self.put(what, (at + span.x * small / 2, y + deep * 0.42, z + 0.02 + k * high / levels), self.dice.gauss(0, 0.15), which, small)
                at += span.x * small + self.dice.uniform(0.015, 0.06)

    def table(self, name, x, y, size=1.0, turn=0.0):
        return self.put(name, (x, y, 0), turn, 0, size).z * size


def cafe_near(r):
    top = r.table("round_wooden_table_02", -1.35, -0.1)
    r.put("dining_chair_02", (-1.95, -0.05, 0), math.pi / 2, 0)
    r.put("dining_chair_02", (-0.75, 0.0, 0), -math.pi / 2, 0)
    r.person("walkers_west", 1, "sit_eat", (-1.92, -0.05, 0), math.pi / 2, 0.2)
    r.person("walkers_summer", 4, "sit", (-0.78, 0.0, 0), -math.pi / 2)
    r.put("tea_set_01", (-1.35, -0.1, top), 0.4, None, 0.8)
    top = r.table("round_wooden_table_02", 1.0, 0.1)
    r.put("dining_chair_02", (0.42, 0.1, 0), math.pi / 2 + 0.3, 0)
    r.put("dining_chair_02", (1.62, 0.15, 0), -math.pi / 2 + 0.4, 0)
    r.put("potted_plant_04", (1.0, 0.1, top), 0, 0)
    r.put("potted_plant_02", (2.1, 0.3, 0), 0.4, 0)


def cafe_mid(r):
    top = r.table("WoodenTable_01", -1.0, 0.0)
    for x in (-1.75, -1.0): r.put("bar_chair_round_01", (x, -0.45, 0), math.pi + r.dice.gauss(0, 0.3), 0, 0.72)
    r.put("classic_laptop", (-0.5, 0.0, top), math.pi, 0, 0.55)
    r.person("walkers", 3, "sit", (-0.5, 0.42, 0), 0.0)
    r.put("dining_chair_02", (-0.5, 0.45, 0), 0.0, 0)
    r.put("sofa_02", (1.35, 0.25, 0), 0.0, 0)
    r.put("coffee_table_round_01", (1.3, -0.65, 0), 0.3, 0, 0.8)
    r.person("walkers_west", 5, "talk", (0.35, 0.3, 0), -0.7, 0.4)


def cafe_back(r):
    r.wall((0.72, 0.67, 0.58), (0.25, 0.32, 0.29), 1.2)
    r.slats(-0.9, 2.35, 0.0, 1.35, WOOD)
    r.counter(-0.7, 2.9, (0.3, 0.2, 0.13), (0.82, 0.8, 0.76))
    r.slats(-0.7, 2.2, 0.12, 0.9, (0.36, 0.24, 0.15))
    r.case(-0.45, -1.28, 1.05, 1.0, 0.4, 0.42, 2, ["croissant", "carrot_cake", "strawberry_chocolate_cake", "croissant"], DARK)
    r.put("CashRegister_01", (1.95, -1.05, 1.05), 0.0, 0, 0.6)
    r.put("CoffeeCart_01", (1.45, -0.35, 0.1), 0.0, 0)
    r.person("walkers_summer", 2, "serve", (0.8, -0.6, 0.0), 0.0, 0.5)
    r.ledge(-0.8, 1.72, 1.7, ["ceramic_vase_01", "tea_set_01", "wine_bottles_01", "ceramic_vase_03", "potted_plant_04"])
    r.ledge(1.15, 1.72, 1.1, ["wine_bottles_01", "tea_set_01"])
    r.put("potted_plant_01", (-1.85, -0.45, 0), 0.0, 0)
    r.put("potted_plant_02", (-1.15, -0.6, 0), 0.0, 0, 0.8)
    r.box((-2.1, -0.03, 1.35), (0.62, 0.02, 0.8), (0.12, 0.1, 0.08))
    r.box((-2.06, -0.035, 1.39), (0.54, 0.02, 0.72), (0.66, 0.42, 0.24))


def restaurant_near(r):
    for x, guests in ((-1.25, ((-0.42, "walkers_summer", 0, math.pi / 2), (0.42, "walkers_summer", 5, -math.pi / 2))), (1.2, ((0.45, "walkers", 2, -math.pi / 2),))):
        top = r.table("wooden_table_02", x, 0.0)
        r.put("plastic_monobloc_chair_01", (x - 0.85, 0.0, 0), math.pi / 2, 0)
        r.put("plastic_monobloc_chair_01", (x + 0.85, 0.05, 0), -math.pi / 2, 0)
        for off, cast, who, turn in guests: r.person(cast, who, "sit_eat", (x + off * 1.95, 0.0, 0), turn, 0.15 + 0.3 * who / 8)
        for off in (-0.25, 0.25): r.bowl(x + off, -0.05, top)
        r.put("wine_bottles_01", (x, 0.12, top), 0.3, 0, 0.7)


def restaurant_mid(r):
    top = r.table("painted_wooden_table", -1.1, 0.0)
    for x in (-1.75, -1.1, -0.45): r.put("folding_wooden_stool", (x, -0.55, 0), r.dice.gauss(0, 0.2), 0)
    r.person("walkers_west", 2, "sit_eat", (-1.5, 0.5, 0), 0.0, 0.6)
    r.person("walkers", 5, "sit_eat", (-0.75, 0.52, 0), 0.0, 0.1)
    for x in (-1.5, -0.8): r.bowl(x, 0.12, top)
    r.person("walkers_summer", 6, "serve", (0.5, 0.0, 0), 0.5, 0.4)
    top = r.table("painted_wooden_table", 1.75, 0.2, 0.75)
    r.put("folding_wooden_stool", (1.5, -0.4, 0), 0.1, 0)
    r.put("folding_wooden_stool", (2.0, -0.38, 0), -0.2, 0)


def restaurant_back(r):
    r.wall((0.78, 0.74, 0.62), None)
    # Tiles to the shoulder.
    for i in range(24):
        for k in range(8): r.box((-2.4 + i * 0.2 + 0.003, -0.02, k * 0.2 + 0.003), (0.194, 0.02, 0.194), tuple(c * r.dice.uniform(0.94, 1.03) for c in (0.74, 0.82, 0.78)), 0.3)
    r.counter(-2.1, 3.0, STEEL, (0.72, 0.73, 0.74), 0.92)
    r.case(-1.95, -1.28, 0.92, 1.35, 0.62, 0.42, 2, ["food_pomegranate_01", "food_lime_01", "yellow_onion", "sweet_potato", "hamburger_buns", "long_life_food"])
    for k in range(3): r.bowl(-1.7 + k * 0.4, -1.05, 1.54)
    r.put("pot_enamel_01", (-0.3, -1.0, 0.92), 0.2, 0, 1.5)
    r.put("brass_pot_01", (0.3, -1.0, 0.92), 0.2, 0)
    r.person("walkers", 4, "serve", (0.0, -0.55, 0), 0.0, 0.7)
    r.put("electric_stove", (1.35, -0.4, 0), 0.0, 0)
    r.put("brass_pot_02", (1.35, -0.4, 0.86), 0.0, 0)
    r.box((1.0, -0.55, 1.65), (0.75, 0.55, 0.35), STEEL, 0.3)
    r.ledge(-1.9, 1.85, 2.4, ["brass_pan_01", "brass_pot_01", "long_life_food", "oil_tin", "pot_enamel_01"], 0.28, STEEL)
    r.put("plastic_bottle_gallon", (2.05, -0.3, 0), 0, 0)
    r.board(1.85, 1.25, 0.45, 0.8, 5, (0.72, 0.12, 0.08))


def salon_near(r):
    for x, turn in ((-1.4, 0.7), (0.75, 0.9)): r.put("BarberShopChair_01", (x, 0.0, 0), turn, 0)
    r.person("walkers_west", 6, "sit", (-1.6, 0.22, 0.13), 0.7)
    r.person("walkers", 1, "serve", (-2.1, 0.45, 0), 1.6, 0.5)
    r.box((1.75, -0.15, 0), (0.45, 0.35, 0.86), DARK, 0.4)
    for k in range(3): r.put("multi_cleaner_bottle", (1.85 + k * 0.12, 0.0, 0.86), 0.2 * k, 0, 0.7)


def salon_mid(r):
    r.put("sofa_02", (-1.0, 0.1, 0), 0.0, 0)
    r.person("walkers_summer", 3, "sit", (-1.4, -0.1, 0.0), 0.1)
    r.put("coffee_table_round_01", (0.45, -0.2, 0), 0.0, 0, 0.7)
    r.put("potted_plant_01", (1.05, 0.3, 0), 0.0, 0)
    r.put("modern_arm_chair_01", (1.85, 0.1, 0), -0.35, 0)


def salon_back(r):
    r.wall((0.82, 0.78, 0.76), (0.3, 0.27, 0.28), 0.45)
    for x in (-1.9, -0.6, 0.7):
        r.box((x, -0.05, 0.95), (0.95, 0.03, 1.25), (0.72, 0.56, 0.3), 0.3)
        r.box((x + 0.03, -0.06, 0.98), (0.89, 0.03, 1.19), (0.62, 0.66, 0.68), 0.1)
        r.box((x - 0.05, -0.4, 0.78), (1.05, 0.4, 0.04), DARK, 0.3)
        for k in range(5): r.put(r.dice.choice(["multi_cleaner_bottle", "spray_paint_bottles", "all_purpose_cleaner", "lubricant_spray"]), (x + 0.12 + k * 0.17, -0.2, 0.82), r.dice.random(), None, 0.7)
        r.put("BarberShopChair_01", (x + 0.48, -1.1, 0), math.pi + r.dice.gauss(0, 0.4), 0, 0.95)
    r.counter(1.85, 0.6, DARK, (0.8, 0.78, 0.74), 1.05, 0.5, 0.9)
    r.put("potted_plant_04", (2.1, -0.65, 1.05), 0, 0)


def clinic_near(r):
    for k in range(4): r.put("plastic_monobloc_chair_01", (-1.95 + k * 0.62, 0.1, 0), r.dice.gauss(0, 0.05), 0)
    r.person("walkers_west", 3, "sit", (-1.95, 0.02, 0), 0.0)
    r.person("walkers_summer", 1, "sit", (-0.71, 0.02, 0), 0.15)
    r.put("potted_plant_01", (0.85, 0.2, 0), 0.0, 0)
    r.put("small_wooden_table_01", (1.65, 0.1, 0), 0.0, 0, 0.9)


def clinic_mid(r):
    top = r.table("metal_office_desk", -0.6, 0.0)
    r.put("classic_laptop", (-0.9, -0.05, top), math.pi, 0, 0.55)
    r.put("medical_box", (-0.05, -0.1, top), 0.2, 0, 0.8)
    r.person("walkers", 6, "sit", (-0.75, 0.6, 0), 0.0, 0.3)
    r.person("walkers_summer", 7, "idle", (1.35, 0.2, 0), 0.5, 0.2)


def clinic_back(r):
    r.wall((0.84, 0.87, 0.86), (0.55, 0.72, 0.72), 1.1)
    r.box((-2.1, -0.04, 0), (0.95, 0.04, 2.1), (0.74, 0.76, 0.76), 0.5)
    r.box((-1.98, -0.05, 1.2), (0.71, 0.03, 0.7), (0.5, 0.6, 0.64), 0.2)
    r.counter(-0.75, 2.0, (0.9, 0.9, 0.88), (0.45, 0.62, 0.62), 1.05, 0.6, 1.1)
    r.person("walkers_west", 4, "talk", (0.2, -0.4, 0), 0.0, 0.5)
    r.case(1.45, -0.4, 0.1, 0.85, 1.85, 0.38, 5, ["medical_box", "medical_tape", "cleaner_tin_01", "long_life_food", "bleach_bottle", "binder_notebook"], WHITE, (0.7, 0.74, 0.74))
    # Posters.
    for x, tone in ((-0.6, (0.35, 0.6, 0.75)), (0.35, (0.82, 0.55, 0.4))):
        r.box((x, -0.06, 1.35), (0.55, 0.02, 0.75), WHITE)
        r.box((x + 0.06, -0.065, 1.62), (0.43, 0.02, 0.4), tone)
        for k in range(3): r.box((x + 0.06, -0.065, 1.42 + k * 0.06), (0.43 * r.dice.uniform(0.5, 1), 0.02, 0.02), (0.4, 0.42, 0.45))


def over_stock(r):
    """Where shelves go on to the ceiling, nearly."""
    r.wall((0.7, 0.68, 0.63), None)
    for x in (-2.4, -1.2, 0.0, 1.2): r.box((x, -0.36, 0), (0.03, 0.36, 1.32), (0.6, 0.58, 0.54), 0.6)
    for k in range(3):
        z = 0.04 + k * 0.44
        r.box((-2.4, -0.38, z - 0.03), (4.8, 0.38, 0.03), (0.74, 0.72, 0.67), 0.6)
        x = -2.36
        while x < 2.2 and k < 3:
            what = r.dice.choice(["cardboard_box_01", "plastic_crate_01", "plastic_crate_02", "industrial_pastic_container", "box", "box", "box"])
            if what == "box":
                w, h = r.dice.uniform(0.2, 0.5), r.dice.uniform(0.16, 0.36)
                if x + w > 2.38: break
                r.s.packet((x + w / 2, -0.2, z), (w, 0.3, h), r.dice.choice([(0.62, 0.47, 0.32), (0.66, 0.52, 0.37), (0.57, 0.43, 0.3), (0.75, 0.74, 0.7), (0.25, 0.36, 0.5)]))
                x += w + r.dice.uniform(0.01, 0.12)
            else:
                span = r.s.thing(what)[0][2] - r.s.thing(what)[0][1]
                small = min(0.38 / span.z, 0.36 / span.y, 1.0)
                if x + span.x * small > 2.38: break
                r.put(what, (x + span.x * small / 2, -0.19, z), 0.0, 0, small)
                x += span.x * small + r.dice.uniform(0.02, 0.15)
    r.box((-2.4, -0.1, 1.95), (4.8, 0.1, 0.12), (0.5, 0.49, 0.46), 0.7)


def over_menu(r):
    r.wall((0.42, 0.33, 0.26), None)
    r.slats(-2.4, 2.4, 0.0, 1.45, (0.4, 0.27, 0.17))
    for k in range(4): r.board(-2.05 + k * 1.08, 0.2, 0.9, 0.92, 5, out=0.12)
    r.box((-2.4, -0.16, 1.42), (4.8, 0.16, 0.08), DARK, 0.5)
    r.box((-2.4, -0.01, 1.5), (4.8, 0.02, 0.9), (0.68, 0.62, 0.53), 0.9)
    r.box((-2.4, -0.3, 1.95), (4.8, 0.3, 0.14), DARK, 0.5)


def over_plain(r):
    r.wall((0.8, 0.8, 0.77), None)
    r.box((-2.4, -0.02, 0.0), (4.8, 0.03, 0.16), (0.5, 0.62, 0.64), 0.6)
    # The inside half of an air conditioner, a clock and a vent.
    r.box((-1.5, -0.24, 0.45), (0.95, 0.24, 0.3), (0.92, 0.92, 0.9), 0.4)
    r.box((-1.46, -0.25, 0.47), (0.87, 0.02, 0.05), (0.3, 0.3, 0.3), 0.6)
    r.box((0.2, -0.03, 0.35), (0.36, 0.03, 0.36), (0.15, 0.15, 0.15), 0.4)
    r.box((0.225, -0.035, 0.375), (0.31, 0.03, 0.31), (0.93, 0.92, 0.88), 0.4)
    r.box((0.375, -0.04, 0.53), (0.012, 0.03, 0.12), (0.1, 0.1, 0.1))
    r.box((0.375, -0.04, 0.53), (0.09, 0.03, 0.012), (0.1, 0.1, 0.1))
    r.box((1.2, -0.03, 0.55), (0.8, 0.03, 0.25), (0.6, 0.61, 0.6), 0.5)
    for k in range(6): r.box((1.22, -0.05, 0.57 + k * 0.036), (0.76, 0.03, 0.018), (0.72, 0.73, 0.72), 0.5)
    r.box((-2.4, -0.12, 1.6), (4.8, 0.12, 0.1), (0.7, 0.7, 0.67), 0.7)


def over_frames(r):
    r.wall((0.62, 0.55, 0.47), None)
    for i in range(24):
        for k in range(12):
            if r.dice.random() < 0.97: r.box((-2.4 + i * 0.2 + (k % 2) * 0.1 + 0.004, -0.015, k * 0.2 / 2.6 * 1.0), (0.192, 0.02, 0.07), tuple(c * r.dice.uniform(0.82, 1.1) for c in (0.58, 0.36, 0.27)), 0.9)
    for x, w, h, tone in ((-2.0, 0.7, 0.55, (0.3, 0.38, 0.36)), (-0.95, 0.5, 0.7, (0.6, 0.5, 0.3)), (0.0, 0.9, 0.55, (0.24, 0.28, 0.36)), (1.35, 0.6, 0.6, (0.55, 0.3, 0.22))):
        r.box((x, -0.05, 0.25), (w, 0.03, h), (0.1, 0.08, 0.06), 0.5)
        r.box((x + 0.04, -0.055, 0.29), (w - 0.08, 0.03, h - 0.08), (0.88, 0.86, 0.8), 0.8)
        r.box((x + 0.1, -0.06, 0.35), (w - 0.2, 0.03, h - 0.2), tone, 0.8)
    r.box((-2.4, -0.2, 1.2), (4.8, 0.2, 0.18), WOOD, 0.7)


def hang_lamps(r):
    for x in (-1.75, -0.2, 1.4):
        r.box((x - 0.014, 0, 0.55), (0.028, 0.012, 0.7), (0.05, 0.05, 0.05))
        r.put("hanging_industrial_lamp", (x, 0, 0.18), 0.3, 0, 0.62)
        r.lamp((x, -0.02, 0.2), 0.075)


def hang_duct(r):
    for k in range(9):
        r.tube(-2.4 + k * 0.6, 0.6, 0.62, 0.2)
        if k % 2: r.box((-2.414 + k * 0.6, 0, 0.8), (0.028, 0.012, 0.45), (0.2, 0.2, 0.2))
    for x in (-1.6, 0.0, 1.6):
        r.box((x - 0.05, -0.06, 0.18), (0.1, 0.12, 0.2), (0.06, 0.06, 0.06), 0.4)
        r.lamp((x, -0.05, 0.16), (0.075, 0.1, 0.03))


def hang_tubes(r):
    for x in (-1.5, 1.0):
        r.box((x - 0.62, -0.08, 0.5), (1.24, 0.16, 0.06), (0.82, 0.82, 0.8), 0.5)
        r.lamp((x, 0.0, 0.48), (1.16, 0.08, 0.035))
        for off in (-0.5, 0.5): r.box((x + off - 0.012, 0, 0.55), (0.024, 0.008, 0.7), (0.3, 0.3, 0.3))


def hang_fans(r):
    r.put("ceiling_fan", (-1.2, 0, 0.35), 0.4, 0)
    r.box((-1.215, 0, 0.6), (0.03, 0.02, 0.65), (0.1, 0.1, 0.1))
    for x in (0.4, 1.7):
        r.box((x - 0.013, 0, 0.35), (0.026, 0.01, 0.9), (0.08, 0.08, 0.08))
        r.lamp((x, 0, 0.24), 0.14)


def bowl(r, x, y, z):
    import bpy
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, location=(x, y, z + 0.085), segments=24, ring_count=12)
    o = bpy.context.object
    for v in o.data.vertices: v.co.z = min(v.co.z, 0.0) * 0.85
    o.data.materials.append(r.s.paint((0.86, 0.85, 0.8), 0.25))


def tube(r, x, long, z, radius):
    import bpy
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=long * 0.97, location=(x + long / 2, 0, z), rotation=(0, math.pi / 2, 0), vertices=32)
    bpy.context.object.data.materials.append(r.s.paint((0.6, 0.61, 0.62), 0.35))
    bpy.ops.mesh.primitive_cylinder_add(radius=radius * 1.06, depth=0.04, location=(x, 0, z), rotation=(0, math.pi / 2, 0), vertices=32)
    bpy.context.object.data.materials.append(r.s.paint((0.5, 0.51, 0.52), 0.35))


Room.bowl, Room.tube = bowl, tube


def pictures():
    """{name: (function, shape, tilt, clear)}"""
    out = {}
    for kind in KINDS:
        out[f"{kind}.back"] = (globals()[f"{kind}_back"], ROOM, 3.0, False)
        for row in ("near", "mid"): out[f"{kind}.{row}"] = (globals()[f"{kind}_{row}"], ROOM, 6.0, True)
    for name in OVERS: out[f"over.{name}"] = (globals()[f"over_{name}"], ROOM, 0.0, False)
    for name in HANGS: out[f"hang.{name}"] = (globals()[f"hang_{name}"], HANG, 0.0, True)
    return out


def pack(raw):
    """One file for each layer, in the order that rooms.json tells: 768 x 384. Alpha is 1 where something stands. In what hangs it is 1 for what shines and 0.7 for the rest, and two of them share a layer."""
    import cv2
    import numpy as np
    from tools.planting.draw import spread
    OUT.mkdir(parents=True, exist_ok=True)
    def carried(image): return (np.clip(spread(image.astype(np.float32) / 255), 0, 1) * 255).round().astype(np.uint8)
    def write(name, image): (OUT / f"{name}.bin").write_bytes(cv2.imencode(".webp", image, [cv2.IMWRITE_WEBP_QUALITY, 88])[1].tobytes())
    layers = []
    for kind in KINDS:
        for row in ("back", "near", "mid"):
            image = cv2.imread(str(raw / f"{kind}.{row}.png"), cv2.IMREAD_UNCHANGED)
            write(f"{kind}.{row}", image if row == "back" else carried(image))
            layers.append(f"{kind}.{row}")
    for name in OVERS:
        write(f"over.{name}", cv2.imread(str(raw / f"over.{name}.png"), cv2.IMREAD_UNCHANGED))
        layers.append(f"over.{name}")
    for a, b in ((0, 1), (2, 3)):
        halves = []
        for name in (HANGS[a], HANGS[b]):
            image = cv2.imread(str(raw / f"hang.{name}.png"), cv2.IMREAD_UNCHANGED)
            shines = (image[:, :, :3].min(2) > 250) & (image[:, :, 3] > 200)
            image = carried(image)
            image[:, :, 3] = np.where(cv2.dilate(shines.astype(np.uint8), np.ones((3, 3))) > 0, 255, image[:, :, 3] * 0.7)
            halves.append(image)
        write(f"hang.{a // 2}", np.vstack(halves))
        layers.append(f"hang.{a // 2}")
    held = json.loads((raw.parent.parent / "polyhaven.json").read_text())
    used = sorted(n for n in set(re.findall(r'"([A-Za-z0-9_]+)"', Path(__file__).read_text())) if n in held)
    (HERE / "polyhaven_rooms.json").write_text(json.dumps({n: held[n] for n in used}, indent=1, ensure_ascii=False) + "\n")
    folk = (ENGINE / "assets/people/chairs/CREDITS.md").read_text()
    (OUT / "CREDITS.md").write_text("# Rights\n\nArranged and drawn here from scans of [Poly Haven](https://polyhaven.com), all CC0 1.0:\n\n" + "".join(f"- [{held[n]['title']}]({held[n]['page']}), {', '.join(held[n]['by']) if isinstance(held[n]['by'], (list, dict)) else held[n]['by']}\n" for n in used)
        + "\nThe people in them are avatars of [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) as assets/people has them, in seated and standing poses made there.\n\n" + folk[folk.index("**The notice below"):])
    (OUT / "rooms.json").write_text(json.dumps({"kinds": KINDS, "layers": layers, "size": ROOM[:2]}) + "\n")
    print("packed", len(layers), sum(p.stat().st_size for p in OUT.glob("*.bin")) // 1024, "KB")


def main(args):
    if not args: raise SystemExit(__doc__)
    sys.path.insert(0, str(ENGINE))
    raw = Path(args[0]) / "drawn/rooms"
    raw.mkdir(parents=True, exist_ok=True)
    if args[1:] != ["pack"]:
        for k, (name, (build, shape, tilt, clear)) in enumerate(pictures().items()):
            if args[1:] and name not in args[1:]: continue
            r = Room(args[0], 300 + k)
            build(r)
            r.s.draw(raw / f"{name}.png", shape, tilt, clear)
            print("made", name, flush=True)
    if all((raw / f"{name}.png").exists() for name in pictures()): pack(raw)


if __name__ == "__main__": main(sys.argv[1:])
