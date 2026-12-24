# Arms that hold a weapon

Two arms from below the shoulder to the finger tips, for first-person games. `addons/anka_world/weapons/hands.gd` lays them on a weapon and bends them.

```gdscript
hands.wear("res://assets/hands/field")
```

| Folder | Looks |
| --- | --- |
| `field` | Olive sleeves, bare hands, light skin |
| `denim` | Denim jacket, bare hands, dark skin |
| `gloves` | Black jacket, black gloves without finger ends, light skin |

| | |
| --- | --- |
| Each | 15,000 to 16,200 triangles, one skinned mesh with one material, so one draw. 1.1 to 1.3 MB |
| Bones | 20 for each arm: upper arm, forearm, two for its twist, hand, three for each finger. +Y along the bone, a turn about +X closes a finger on either hand |
| `arms.glb.bin` | The mesh. Named so that Godot's editor does not import it |
| `arms.json` | Where the shoulder is from the eyes, and points on the inside of the hand that feel what is held |
| `colour`, `normal`, `surface.webp.bin` | 1024 x 2048 for both arms. `surface`: red how rough, green how much is skin, blue how open it lies |

Another person is a matter of data: 80 of the source's people have such arms. Copy a row in `tools/weapons/hands.json`, name the files and their SHA-256, and run `tools/weapons/hands.py`.
Both hands are the same one mirrored, so a ring, a watch or a badge is on both. Only men so far, and nothing below the finger nails was measured: the small fields of the skin are a STAND-IN for a scan.

The pictures and shapes are Microsoft's, under the MIT licence. Its notice in [CREDITS.md](CREDITS.md) must come with every game that uses them.
