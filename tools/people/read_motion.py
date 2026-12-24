"""Blender's part of stand.py: recorded motions out of FBX files, as plain arrays.

    blender -b --factory-startup -P read_motion.py -- OUT.npz A.fbx B.fbx ...

Metres, Y up, facing +Z, like read_fbx.py. For motion k: `turn_k` (frames, bones, 3, 3), `at_k` (frames, bones, 3), and `rate_k` in frames a second.
"""

import sys

import bpy
import numpy as np

out, *sources = sys.argv[sys.argv.index("--") + 1 :]
turn = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
kept, names = {}, None
for k, source in enumerate(sources):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=source, use_anim=True, automatic_bone_orientation=False)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    first, last = rig.animation_data.action.frame_range
    rows = []
    for f in range(int(round(first)), int(round(last)) + 1):
        bpy.context.scene.frame_set(f)
        rows.append([np.array(rig.matrix_world @ b.matrix) for b in rig.pose.bones])
    m = np.array(rows)
    here = [b.name for b in rig.pose.bones]
    if names is None:
        names = here
    m = m[:, [here.index(n) for n in names]]
    r = turn @ m[:, :, :3, :3]
    kept[f"turn_{k}"] = r / np.linalg.norm(r, axis=2, keepdims=True)
    kept[f"at_{k}"] = m[:, :, :3, 3] @ turn.T
    kept[f"rate_{k}"] = bpy.context.scene.render.fps
np.savez(out, names=names, **kept)
