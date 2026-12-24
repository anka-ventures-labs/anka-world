# A man and a woman who can be hit

Two people with skeletons and 12 recorded clips, for [reacting](../../../addons/anka_world/reacting/README.md).

```gdscript
var state := GLTFState.new()
var file := GLTFDocument.new()
file.append_from_buffer(FileAccess.get_file_as_bytes("res://assets/walkers/rocketbox/m01.glb.bin"), "", state)
who.add_child(file.generate_scene(state))
```

| | |
| --- | --- |
| Each | About 7,400 triangles, three pictures of 1024, 1 MB. Humanoid bone names, bones rest unturned, facing +Z, metres |
| `clips.res` | `Idle`, `Walk` 1.4 m/s, `Run` 3.1, `HurtLeg` 0.4, `HurtStomach` 0.9, `HurtBadly` 0.7, and `UpFront1`, `UpFront2`, `UpSide1`, `UpSide2`, `UpBack1`, `UpBack2`. The speed is in each clip as `speed` |

- For the middle distance. Faces do not move, hair has hard edges, and there is colour only, no relief.
- The strides of the hurt walks are cut from longer ones and drawn together by up to 70 degrees over all joints: look at them before a close view.
- Made by [tools/reacting](../../../tools/reacting).
