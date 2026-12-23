"""Blender's part of seat.py: a rigged person out of an FBX, as plain arrays.

    blender -b --factory-startup -P read_fbx.py -- PERSON.fbx OUT.npz

Metres, Y up, the person faces +Z. `at` holds each bone at rest, `weight` a row for each corner and a column for each bone.
"""

import sys

import bpy
import numpy as np

source, out = sys.argv[sys.argv.index("--") + 1 :][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=source, use_anim=False, automatic_bone_orientation=False)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
# Blender has Z up and people facing -Y.
turn = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)
bones = list(rig.data.bones)
name = {b.name: i for i, b in enumerate(bones)}
at = np.array([turn @ np.array(rig.matrix_world @ b.matrix_local) for b in bones])
parent = np.array([name[b.parent.name] if b.parent else -1 for b in bones])
V, N, F, T, M, W, materials, o = [], [], [], [], [], [], [], 0
for mesh in [q for q in bpy.data.objects if q.type == "MESH" and q.find_armature() == rig]:
    data, world = mesh.data, turn @ np.array(mesh.matrix_world)
    data.calc_loop_triangles()
    loops = np.array([t.loops[:] for t in data.loop_triangles])
    of = np.array([q.vertex_index for q in data.loops])
    v = np.array([q.co[:] for q in data.vertices])[of] @ world[:3, :3].T + world[:3, 3]
    n = np.array([q.vector[:] for q in data.corner_normals]) @ np.linalg.inv(world[:3, :3])
    w = np.zeros((len(data.vertices), len(bones)), np.float32)
    group = {g.index: name.get(g.name) for g in mesh.vertex_groups}
    for q in data.vertices:
        for g in q.groups:
            if group[g.group] is not None:
                w[q.index, group[g.group]] = g.weight
    V.append(v), N.append(n), F.append(loops + o), W.append(w[of])
    T.append(np.array([q.uv[:] for q in data.uv_layers[0].data]))
    M.append(np.array([len(materials) + t.material_index for t in data.loop_triangles]))
    materials += [m.name for m in data.materials]
    o += len(v)
n = np.vstack(N)
w = np.vstack(W)
# Some corners come without a direction. They take that of their triangle.
v, f, size = np.vstack(V), np.vstack(F), np.linalg.norm(n, axis=1, keepdims=True)
flat = np.zeros_like(n)
np.add.at(flat, f, np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, None])
n = np.where(size > 1e-6, n, flat)
n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
np.savez(
    out, v=np.vstack(V), n=n, f=np.vstack(F), uv=np.vstack(T), of=np.hstack(M), weight=w / w.sum(1, keepdims=True),
    at=at, parent=parent, names=[b.name for b in bones], materials=materials,
)  # fmt: skip
