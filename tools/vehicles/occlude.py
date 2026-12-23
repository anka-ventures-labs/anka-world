"""blender -b -P occlude.py -- meshes.npz plan.json out.npz

How much of its surroundings each vertex sees, traced by Cycles on the processor.
Panel gaps, wheel wells and grilles go dark by themselves. All of plan is optional:
  reach    how far, in metres, something still shades (0.7)
  samples  rays a vertex (192)
  clear    finishes that shade nothing and are not shaded, such as glass
  ground   [x0, z0, x1, z1]: a floor at y = 0 under a car
  alone    parts baked apart, since what shades a wheel does not turn with it
Meshes are named <finish>.<part>, with arrays _v, _n and _f.
"""

import json
import sys
import time

import bpy
import numpy as np

source, plan, target = sys.argv[sys.argv.index("--") + 1 :]
z = np.load(source)
with open(plan) as f:
    plan = json.load(f)
t0 = time.time()
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = plan.get("samples", 192)
sc.cycles.use_denoising = False
for o in list(sc.collection.all_objects):
    bpy.data.objects.remove(o)
w = sc.world or bpy.data.worlds.new("w")
sc.world = w
w.light_settings.distance = plan.get("reach", 0.7)
m = bpy.data.materials.new("m")
m.use_nodes = True
clear = plan.get("clear", ())
alone = plan.get("alone", ())
names = [k[:-2] for k in z.files if k.endswith("_v")]
objs = {}


def add(n, V, F, N=None):
    me = bpy.data.meshes.new(n)
    me.from_pydata(V.tolist(), [], F.tolist())
    if N is not None:
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices([tuple(q) for q in N])
    me.materials.append(m)
    o = bpy.data.objects.new(n, me)
    sc.collection.objects.link(o)
    return o


for n in names:
    if n.split(".")[0] in clear:
        continue
    o = add(n, z[n + "_v"], z[n + "_f"], z[n + "_n"])
    o.data.color_attributes.new("ao", "FLOAT_COLOR", "POINT")
    o.data.color_attributes.active_color_index = 0
    objs[n] = o
ground = None
if plan.get("ground"):
    x0, z0, x1, z1 = plan["ground"]
    floor = np.array([[x0, 0, z0], [x1, 0, z0], [x1, 0, z1], [x0, 0, z1]])
    ground = add("ground", floor, np.array([[0, 2, 1], [0, 3, 2]]))


def bake(targets, seen):
    for n, o in objs.items():
        o.hide_render = n not in seen
        o.select_set(False)
    for n in targets:
        objs[n].hide_render = False
        objs[n].select_set(True)
        bpy.context.view_layer.objects.active = objs[n]
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")


def part(n):
    return n.split(".")[1]


bake([n for n in objs if part(n) not in alone], set(objs))
if ground:
    ground.hide_render = True
for p in alone:
    own = [n for n in objs if part(n) == p]
    if own:
        bake(own, set(own))
out = {}
for n, o in objs.items():
    c = np.empty(len(o.data.vertices) * 4, np.float32)
    o.data.color_attributes["ao"].data.foreach_get("color", c)
    out[n] = np.clip(c[::4], 0, 1)
np.savez(target, **out)
print("occlusion", round(time.time() - t0, 1), "s", {n: round(float(v.mean()), 2) for n, v in out.items()})
