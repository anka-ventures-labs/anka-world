#!/usr/bin/env python3
"""What stands in shops and on stalls, as pictures: python3 recipes/goods/make.py CACHE [shelves|stands|trays] [KIND ...]

Scanned things of Poly Haven (CC0, named in things.json, brought by tools/polyhaven.py) are set out on shelves, counters and trays the way a shop does, and each
arrangement is drawn once from the front or from above in even light. fronts/ hangs the pictures behind panes and shutters, roadside/ lays them on stalls.
Needs Blender's module bpy. About a minute a picture on one core. Writes assets/goods/shops.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "assets/goods/shops"
sys.path.insert(0, str(HERE.parent.parent))
BOOK = json.loads((HERE / "things.json").read_text())
# Metres that a picture shows, and pixels.
SHELVES, STANDS, TRAYS = (2.4, 2.4, 768, 768), (1.6, 1.2, 512, 384), (0.6, 0.45, 320, 240)


class Set:
    def __init__(self, cache, seed):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.cache, self.dice, self.kept, self.paints, self.cubes = Path(cache), random.Random(seed), {}, {}, {}
        self.scene = bpy.context.scene

    def paint(self, colour, rough=0.6):
        key = (*colour, rough)
        if key not in self.paints:
            m = bpy.data.materials.new("p")
            m.use_nodes = True
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in colour], 1)
            b.inputs["Roughness"].default_value = rough
            self.paints[key] = m
        return self.paints[key]

    def box(self, low, size, colour, rough=0.6, turn=0.0):
        # One mesh for each paint. Blender's own operators look at the whole scene every time.
        look = self.paint(colour, rough)
        if look.name not in self.cubes:
            m = bpy.data.meshes.new("cube")
            m.from_pydata([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            m.materials.append(look)
            self.cubes[look.name] = m
        o = bpy.data.objects.new("box", self.cubes[look.name])
        self.scene.collection.objects.link(o)
        o.location, o.rotation_euler, o.scale = [l + s / 2 for l, s in zip(low, size)], (0, 0, turn), size
        return o

    def thing(self, name):
        """[(meshes, low, high)]: the separate things in a scan, or the whole of it for those with loose parts."""
        if name in self.kept: return self.kept[name]
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(next((self.cache / name).glob("*.gltf"))))
        new = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in new if o.type == "MESH"]
        bpy.context.view_layer.update()
        groups = [[o] for o in meshes] if name in BOOK["each"] else [meshes]
        out = []
        for group in groups:
            corners = [o.matrix_world @ Vector(c) for o in group for c in o.bound_box]
            low, high = (Vector([f(c[i] for c in corners) for i in range(3)]) for f in (min, max))
            if max(high - low) < 0.02: continue
            for o in group:
                o.data.transform(o.matrix_world)
                o.parent = None
                o.matrix_world.identity()
                o.hide_render = True
            out.append(([o.data for o in group], low, high))
        self.kept[name] = out
        return out

    def put(self, name, at, turn=0.0, which=None, size=1.0, lay=None):
        """Sets one down: `at` is the middle of its foot. `lay` turns it over first, about x and y."""
        some = self.thing(name)
        data, low, high = some[which if which is not None else self.dice.randrange(len(some))]
        middle = (low + high) / 2
        spin = Euler((*(lay or (0, 0)), 0)).to_matrix()
        corners = [spin @ (Vector((x, y, z)) - middle) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]
        down = min(c.z for c in corners) * size
        for d in data:
            o = bpy.data.objects.new(name, d)
            self.scene.collection.objects.link(o)
            o.matrix_world = Euler((0, 0, turn)).to_matrix().to_4x4() @ spin.to_4x4()
            shift = o.matrix_world.to_3x3() @ (-middle * size)
            o.matrix_world = o.matrix_world @ __import__("mathutils").Matrix.Scale(size, 4)
            o.location = Vector(at) + shift - Vector((0, 0, down))
        return high - low

    def packet(self, at, size, colour, band=None, turn=0.0):
        """A printed box: its own colour, a lighter field and a line or two."""
        x, y, z = at
        w, d, h = size
        o = self.box((x - w / 2, y - d / 2, z), size, colour, 0.45, turn)
        if turn == 0.0:
            light = tuple(0.55 + 0.45 * c for c in colour) if band is None else band
            self.box((x - w * 0.38, y - d / 2 - 0.001, z + h * self.dice.uniform(0.3, 0.55)), (w * 0.76, 0.002, h * 0.3), light, 0.5)
            self.box((x - w * 0.3, y - d / 2 - 0.0015, z + h * 0.14), (w * self.dice.uniform(0.3, 0.6), 0.002, h * 0.05), tuple(c * 0.5 for c in colour), 0.5)
        return o

    def draw(self, path, shape, tilt=0.0, clear=False, above=False):
        wide, high, px, py = shape
        s = self.scene
        s.render.engine = "CYCLES"
        s.cycles.samples = 40
        s.cycles.use_denoising = True
        s.cycles.max_bounces = 3
        s.cycles.device = "CPU"
        s.render.threads_mode, s.render.threads = "FIXED", 2
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = px, py, 100
        s.render.film_transparent = clear
        s.view_settings.view_transform = "Standard"
        world = bpy.data.worlds.new("w")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
        world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
        s.world = world
        # A little more from above, as from lamps under a ceiling.
        sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
        sun.data.energy, sun.data.angle = 1.1, 1.2
        sun.rotation_euler = (math.radians(-28 if not above else 12), math.radians(8), 0)
        s.collection.objects.link(sun)
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        cam.data.type, cam.data.ortho_scale = "ORTHO", max(wide, high * px / py)
        cam.data.clip_end = 60
        if above: cam.location, cam.rotation_euler = (0, 0, 10), (0, 0, 0)
        else:
            a = math.radians(tilt)
            cam.location, cam.rotation_euler = (0, -10 * math.cos(a), high / 2 + 10 * math.sin(a)), (math.pi / 2 - a, 0, 0)
        s.collection.objects.link(cam)
        s.camera = cam
        s.render.image_settings.file_format = "PNG"
        s.render.image_settings.color_mode = "RGBA" if clear else "RGB"
        s.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


def shelf(s, row, levels=7, deep=0.34, board=(0.82, 0.8, 0.76)):
    """A wall of shelves, each level filled with the things of one entry of `row`: [name or packet, ...]."""
    wide, high = SHELVES[:2]
    s.box((-wide / 2, 0.02, 0), (wide, 0.02, high), tuple(c * 0.86 for c in board), 0.8)
    for x in (-1.2, -0.4, 0.4, 1.2): s.box((x - 0.015, -deep, 0), (0.03, deep, high - 0.1), tuple(c * 0.75 for c in board), 0.6)
    rise = (high - 0.3) / levels
    for k in range(levels):
        z = 0.12 + k * rise
        s.box((-wide / 2, -deep, z - 0.025), (wide, deep, 0.025), board, 0.6)
        # A strip for prices.
        s.box((-wide / 2, -deep - 0.004, z - 0.034), (wide, 0.005, 0.036), (0.9, 0.88, 0.8), 0.5)
        x = -wide / 2 + 0.03
        while x < wide / 2 - 0.05:
            what = s.dice.choice(row[(levels - 1 - k) % len(row)])
            many = s.dice.randint(3, 7)
            if isinstance(what, dict):
                size = [s.dice.uniform(*what[a]) for a in ("wide", "deep", "high")]
                size[2] = min(size[2], rise - 0.05)
                colour = s.dice.choice(what["tones"])
                for i in range(many):
                    if x + size[0] > wide / 2 - 0.02: break
                    up = 1 if size[2] > rise * 0.45 else s.dice.randint(1, max(1, int((rise - 0.04) / size[2])))
                    for u in range(up): s.packet((x + size[0] / 2, -deep + 0.03 + size[1] / 2 + s.dice.uniform(0, 0.02), z + u * size[2]), size, colour)
                    x += size[0] + s.dice.uniform(0.002, 0.012)
            else:
                some = s.thing(what)
                which = s.dice.randrange(len(some))
                span = some[which][2] - some[which][1]
                shrink = min(1.0, (rise - 0.03) / span.z, (deep - 0.02) / span.y)
                turned = what in BOOK["ends"] and s.dice.random() < 0.8
                step = (span.y if turned else span.x) * shrink + s.dice.uniform(0.004, 0.02)
                for i in range(1 if span.x > 0.25 else many):
                    if x + step > wide / 2 - 0.02: break
                    for depth in range(2 if span.y * shrink < deep * 0.45 else 1):
                        s.put(what, (x + step / 2, -deep + 0.03 + span.y * shrink * (0.5 + depth), z), (math.pi / 2 if turned else 0) + s.dice.gauss(0, 0.06), which, shrink)
                    x += step
            if s.dice.random() < 0.12: x += s.dice.uniform(0.04, 0.16)


def rail(s, row):
    """Clothes: two rails of what hangs, and folded piles below. Made here, for no scan of a hanging shirt was found under a free licence."""
    wide, high = SHELVES[:2]
    s.box((-wide / 2, 0.02, 0), (wide, 0.02, high), (0.86, 0.85, 0.82), 0.8)
    for level, long in ((2.02, 0.78), (1.06, 0.6)):
        s.box((-wide / 2, -0.2, level), (wide, 0.025, 0.025), (0.6, 0.6, 0.62), 0.3)
        x = -wide / 2 + 0.05
        while x < wide / 2 - 0.06:
            colour, thick, drop = s.dice.choice(row["tones"]), s.dice.uniform(0.022, 0.05), long * s.dice.uniform(0.75, 1.05)
            bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=14, size=1, location=(x, -0.19, level - drop / 2 - 0.02))
            o = bpy.context.object
            for v in o.data.vertices:
                u, t = v.co.x, v.co.y
                # Shoulders at the top, folds that open towards the hem.
                v.co = Vector((u * thick * (1.0 + 0.5 * (0.5 - t)) + 0.012 * math.sin(t * 9 + x * 40) * (0.5 - t), -0.24 + 0.05 * math.cos(u * math.pi), t * drop))
            o.data.materials.append(s.paint(colour, 0.9))
            s.box((x - thick / 2, -0.42, level - drop - 0.02), (thick, 0.42, drop), colour, 0.9, s.dice.gauss(0, 0.05))
            x += thick + s.dice.uniform(0.004, 0.02)
    x = -wide / 2 + 0.12
    s.box((-wide / 2, -0.4, 0.05), (wide, 0.4, 0.02), (0.8, 0.77, 0.7))
    while x < wide / 2 - 0.1:
        for k in range(s.dice.randint(3, 8)): s.box((x - 0.12, -0.36, 0.08 + k * 0.034), (0.24 + s.dice.uniform(-0.01, 0.01), 0.3, 0.03), s.dice.choice(row["tones"]), 0.9)
        x += 0.28


def crate(s, x, y, z, what, size=(0.5, 0.36, 0.2), wood=True, tip=0.0):
    """A box full of one kind of fruit, heaped."""
    w, d, h = size
    tone = (0.62, 0.48, 0.32) if wood else s.dice.choice([(0.1, 0.3, 0.55), (0.12, 0.42, 0.2), (0.7, 0.12, 0.1)])
    for a, b in (((x - w / 2, y - d / 2, z), (w, 0.012, h)), ((x - w / 2, y + d / 2 - 0.012, z), (w, 0.012, h)), ((x - w / 2, y - d / 2, z), (0.012, d, h)), ((x + w / 2 - 0.012, y - d / 2, z), (0.012, d, h)), ((x - w / 2, y - d / 2, z), (w, d, 0.01))): s.box(a, b, tone, 0.8)
    span = s.thing(what)[0]
    one = max(0.045, min(span[2].x - span[1].x, span[2].y - span[1].y))
    for layer in range(3):
        inset = layer * one * 0.45
        nx, ny = max(1, int((w - 0.03 - 2 * inset) / one)), max(1, int((d - 0.03 - 2 * inset) / one))
        for i in range(nx):
            for j in range(ny):
                px, py = x + (i - (nx - 1) / 2) * one + s.dice.gauss(0, one * 0.1), y + (j - (ny - 1) / 2) * one + s.dice.gauss(0, one * 0.1)
                s.put(what, (px, py, z + h - one * 0.75 + layer * one * 0.55), s.dice.uniform(0, 6.28), lay=(s.dice.uniform(-0.8, 0.8), s.dice.uniform(-0.8, 0.8)))


def stand(s, row):
    """What a shop puts to the front: `row` lists levels from the ground: things, packets or crates, on steps that go back."""
    z = 0.0
    for k, level in enumerate(row):
        x, y = -STANDS[0] / 2 + 0.06, 0.32 * k
        tall = 0.0
        if k: s.box((-STANDS[0] / 2 + 0.03, y - 0.17, 0), (STANDS[0] - 0.06, 0.36, z), (0.55, 0.42, 0.3), 0.8)
        while x < STANDS[0] / 2 - 0.1:
            what = s.dice.choice(level["of"])
            if level["as"] == "crate":
                if x + 0.46 > STANDS[0] / 2: break
                crate(s, x + 0.23, y, z, what, (0.44, 0.32, 0.17))
                x, tall = x + 0.47, max(tall, 0.2)
            elif isinstance(what, dict):
                size = [s.dice.uniform(*what[a]) for a in ("wide", "deep", "high")]
                if x + size[0] > STANDS[0] / 2: break
                colour = s.dice.choice(what["tones"])
                for u in range(s.dice.randint(1, level.get("up", 1))): s.packet((x + size[0] / 2 + s.dice.uniform(-0.01, 0.01), y, z + u * size[2]), size, colour)
                x, tall = x + size[0] + 0.015, max(tall, size[2])
            else:
                some = s.thing(what)
                which = s.dice.randrange(len(some))
                span = some[which][2] - some[which][1]
                if x + span.x > STANDS[0] / 2: break
                s.put(what, (x + span.x / 2, y, z), s.dice.gauss(0, 0.15), which)
                x, tall = x + span.x + s.dice.uniform(0.01, 0.04), max(tall, span.z)
        z += level.get("rise", 0.32)


def pack(raw):
    """The pictures as the game reads them, under names that no importer touches."""
    import cv2
    import numpy as np
    from tools.planting.draw import spread
    OUT.mkdir(parents=True, exist_ok=True)
    def write(path, image, quality): path.write_bytes(cv2.imencode(".webp", image, [cv2.IMWRITE_WEBP_QUALITY, quality])[1].tobytes())
    for kind in BOOK["shelves"]:
        if (raw / "shelves" / f"{kind}.png").exists() and (raw / "stands" / f"{kind}.png").exists():
            write(OUT / f"{kind}.shelves.bin", cv2.imread(str(raw / "shelves" / f"{kind}.png")), 82)
            # Colour carried past the edge, so that no dark rim shows in the smaller copies.
            write(OUT / f"{kind}.stand.bin", (np.clip(spread(cv2.imread(str(raw / "stands" / f"{kind}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255), 0, 1) * 255).round().astype(np.uint8), 88)
    trays = [cv2.imread(str(raw / "trays" / f"{kind}.png")) for kind in BOOK["trays"]]
    if all(t is not None for t in trays):
        write(OUT / "trays.bin", np.vstack(trays), 85)
        (OUT / "goods.json").write_text(json.dumps({"trays": list(BOOK["trays"]), "tray": TRAYS[:2]}) + "\n")
    held = json.loads((raw.parent / "polyhaven.json").read_text())
    used = sorted({n for n in json.dumps([BOOK[k] for k in ("shelves", "stands", "trays")]).split('"') if n in held})
    (HERE / "polyhaven.json").write_text(json.dumps({n: held[n] for n in used}, indent=1, ensure_ascii=False) + "\n")
    (OUT / "CREDITS.md").write_text("# Rights\n\nArranged and drawn here from scans of [Poly Haven](https://polyhaven.com), all CC0 1.0:\n\n" + "".join(f"- [{held[n]['title']}]({held[n]['page']}), {', '.join(held[n]['by'])}\n" for n in used) + "\nPackets, clothes and arrangement: made here, under the engine's own licence.\n")
    print("packed", len(list(OUT.glob("*.bin"))))


def main(args):
    if not args: raise SystemExit(__doc__)
    cache, wanted = args[0], set(args[1:])
    raw = Path(cache) / "drawn"
    if wanted == {"pack"}: return pack(raw)
    for sort in ("shelves", "stands", "trays"):
        if wanted & {"shelves", "stands", "trays"} and sort not in wanted: continue
        (raw / sort).mkdir(parents=True, exist_ok=True)
        for k, (kind, row) in enumerate(BOOK[sort].items()):
            if wanted - {"shelves", "stands", "trays"} and kind not in wanted: continue
            s = Set(cache, 100 + k)
            path = raw / sort / f"{kind}.png"
            if sort == "shelves":
                rail(s, row) if isinstance(row, dict) else shelf(s, row)
                s.draw(path, SHELVES)
            elif sort == "stands":
                stand(s, row)
                s.draw(path, STANDS, 14.0, True)
            else:
                crate(s, 0, 0, 0, row, (0.58, 0.43, 0.2), True)
                s.draw(path, TRAYS, above=True)
            print("made", sort, kind, flush=True)
    pack(raw)


if __name__ == "__main__": main(sys.argv[1:])
