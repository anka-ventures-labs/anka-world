# People in a pose

```sh
export BLENDER=/path/to/blender        # 4.2 or later
python3 tools/people/seat.py recipes/people/rocketbox/f05/recipe.json SOURCES assets/people/rocketbox/f05
godot --path . --script tools/people/person_view.gd -- assets/people/rocketbox/f05 out.png     # from four sides
```

Makes a still, light figure out of a rigged one: a driver at the wheel, a rider on a scooter, a guest on a chair. Arms and legs reach given points as real ones do, with their own lengths,
elbows and knees bent the right way, and fingers closed round what they hold. `people/seated.gd` draws it and turns its head.

1. **Get a person.** The recipes name [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) files by path, commit and SHA-256: 40 women and 40 men who are free to use, and many in
   work clothes. Put the FBX and its two or three pictures (`body_color`, `head_color`, `opacity_color` if it has one) in one folder.
2. **Write the pose** in metres from the point between the eyes. `seat.py` says at the top what a recipe may hold. Copy a driver's and change the names and hashes: the same pose fits any of them.
3. **Run it.** About 6 s. It says how far a hand or foot falls short of its point.
4. **Look at it** from four sides, then where it is to sit. Hands and elbows show a wrong pose first.

| File | Is |
| --- | --- |
| `seat.py` | Pose, wheel, seat, picture. The mesh is thinned and shaded by `tools/vehicles/pack.py` |
| `read_fbx.py` | Blender's part: skeleton, weights and corners as plain arrays. Nothing is drawn or posed there |
| `person_view.gd` | The picture from four sides |

Limits: bones need Rocketbox's names (`Bip01 ...`), which 3ds Max bipeds share. One pose per file. Clothes do not fold anew, so a coat follows the body. The bars of a scooter (`grips`) are
tested on an invented person only: nobody has ridden one yet.
