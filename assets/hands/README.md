# Arms that hold a weapon

Two arms from below the shoulder to the finger tips, for first-person games. `addons/anka_world/weapons/hands.gd` lays them on a weapon and bends them.

```gdscript
hands.wear("res://assets/hands/field")
```

Hands go by empty nodes and parts of the weapon's model, by name. What is missing is left out, and the rest is held as well as it can be.

| Node or part | What hands do with it |
| --- | --- |
| `Grip` | Where the right hand is: the middle of a gun's grip, or of the handle for one hand. Without it the weapon's origin |
| `Fore` | Where the left hand is. Without it a gun is held with one. Within 3.5 cm of `Grip` both lie on one pistol grip, and more than 8 cm beside it they are two upright handles |
| `Shoulder` | The butt. With it the gun is a long one, and the right shoulder goes to it |
| `Eye` | Where the eye is when it aims: no hand stands in that line |
| `Trigger` | A mesh. The index finger goes to it, and to one longer than 10 cm, a crossbow's lever, the whole hand |
| `Bolt`, `Lever`, `Pump`, `Handle`, `Crank` | Worked by a hand if the sheet's `moves` say that they move |
| `Magazine`, `Cylinder`, `Barrels`, `Round` | Meshes that the left hand changes, opens or puts in. Without a `Round` the hand brings one made from the sheet's `case` |
| `Ejection` | Where a round goes into barrels that break open |
| `Windlass`, `Ropes` | What a crossbow is wound with: brought and taken off again by the right hand |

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
