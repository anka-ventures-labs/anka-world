"""blender -b -P skylit.py -- room.npz shell.npz plan.json out.npz

Daylight that reaches each vertex of a room through its real windows and off its
real surfaces, traced by Cycles on the processor. Twice: an even sky of 1 above,
then an even ground of 1 below, both as shares of what an open white card gets.
plan:
  colour   {finish: [r, g, b]} linear; finishes left out are not in the room
  passes   {shell mesh prefix: share of light its glass lets through}
  twice    {part: [dx, dy, dz]} a second copy that shades, such as the other seat
  samples  rays a vertex (128)
Meshes are named <finish>.<part>, with arrays _v, _n and _f.
"""

import json
import sys
import time

import bpy
import numpy as np

room, shell, plan, target = sys.argv[sys.argv.index("--") + 1 :]
z = np.load(room)
x = np.load(shell)
with open(plan) as f:
    P = json.load(f)
t0 = time.time()
sc = bpy.context.scene
sc.render.engine = "CYCLES"
c = sc.cycles
c.device = "CPU"
c.samples = int(P.get("samples", 128))
c.use_denoising = False
c.max_bounces = 8
c.diffuse_bounces = 7
c.transparent_max_bounces = 12
c.sample_clamp_indirect = 4
for o in list(sc.collection.all_objects):
    bpy.data.objects.remove(o)


def stuff(name, colour=None, passes=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    b = t.nodes.new("ShaderNodeBsdfTransparent" if passes is not None else "ShaderNodeBsdfDiffuse")
    b.inputs[0].default_value = (passes,) * 3 + (1,) if passes is not None else (*colour, 1)
    t.links.new(b.outputs[0], out.inputs[0])
    return m


def add(n, V, F, m, N=None):
    me = bpy.data.meshes.new(n)
    me.from_pydata(V.tolist(), [], F.tolist())
    if N is not None:
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices([tuple(q) for q in N])
    me.materials.append(m)
    o = bpy.data.objects.new(n, me)
    sc.collection.objects.link(o)
    return o


mats = {k: stuff(k, v) for k, v in P["colour"].items()}
objs = {}
for n in [k[:-2] for k in z.files if k.endswith("_v")]:
    fin, part = n.split(".")
    if fin not in mats:
        continue
    o = add(n, z[n + "_v"], z[n + "_f"], mats[fin], z[n + "_n"])
    o.data.color_attributes.new("lit", "FLOAT_COLOR", "POINT")
    o.data.color_attributes.active_color_index = 0
    objs[n] = o
    if part in P.get("twice", {}):
        add(n + "+", z[n + "_v"] + np.array(P["twice"][part]), z[n + "_f"], mats[fin], z[n + "_n"])
body = stuff("shell", (0.25, 0.25, 0.25))
glass = {k: stuff("g" + k, passes=v) for k, v in P["passes"].items()}
names = [k[:-2] for k in x.files if k.endswith("_v")]
for k in glass:
    if not any(n.startswith(k) for n in names):
        raise SystemExit("No pane called " + k)
for n in names:
    hit = [k for k in glass if n.startswith(k)]
    add("x " + n, x[n + "_v"], x[n + "_f"], glass[hit[0]] if hit else body)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
t = w.node_tree
bg = t.nodes["Background"]
geo = t.nodes.new("ShaderNodeTexCoord")
sep = t.nodes.new("ShaderNodeSeparateXYZ")
up = t.nodes.new("ShaderNodeMath")
up.operation = "GREATER_THAN"
up.inputs[1].default_value = 0
t.links.new(geo.outputs["Generated"], sep.inputs[0])
t.links.new(sep.outputs["Y"], up.inputs[0])
t.links.new(up.outputs[0], bg.inputs["Strength"])
bg.inputs[0].default_value = (1, 1, 1, 1)
b = sc.render.bake
b.use_pass_direct = True
b.use_pass_indirect = True
b.use_pass_color = False
for o in objs.values():
    o.select_set(True)
bpy.context.view_layer.objects.active = next(iter(objs.values()))
out = {}
for key, op in (("sky", "GREATER_THAN"), ("ground", "LESS_THAN")):
    up.operation = op
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS")
    for n, o in objs.items():
        q = np.empty(len(o.data.vertices) * 4, np.float32)
        o.data.color_attributes["lit"].data.foreach_get("color", q)
        out[n + "_" + key] = q[::4].copy()
    print(
        key,
        round(time.time() - t0),
        "s",
        {n: round(float(np.median(out[n + "_" + key])), 3) for n in objs},
        flush=True,
    )
np.savez(target, **out)
