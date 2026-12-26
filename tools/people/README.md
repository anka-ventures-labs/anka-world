# People in a pose, and people who stand about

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

## Somebody who stands about

```sh
python3 tools/people/stand.py recipes/people/lookout/f17/recipe.json SOURCES assets/people/lookout/f17
godot --path . --script tools/people/standing_view.gd -- assets/people/lookout/f17 out.png     # moments of every motion. From behind: add 205
```

`stand.py` takes recorded motions from anybody with the same bones, turns each bone as it turned there, and keeps the person's own lengths. The result is a mesh with four bones for each
corner and a small picture of turns and ways, by which the graphics card bends it: no skeleton in the scene, one draw each. `people/standing.gd` draws one, `people/visitors.gd` sets
several down.

1. **Copy a recipe** and change the files and hashes. The first motion's first frame is the stance. Take motions that begin and end near it: the tool says how far off they are, and stops where it is too far.
2. **Something held** by both hands in one motion, such as a telephone (`holds`), stays in one of them in all others.
3. **Look at every motion from the front and from behind.** Hands, hair and feet show mistakes first.

4. **Who sits** wants `"seat": 0.46` in the recipe, the height of the seat they are to have. The recorded actors sat on one of 0.54 m. The hips come down, the knees bend, the feet stay.
5. **Who walks** wants `walk` in the recipe: the names of three motions, `{"start": ..., "on": ..., "stop": ...}`, which follow on from each other and carry their way in them (Rocketbox's `motextr_xy`). The sheet then holds how far each frame goes, and
   `people/walking.gd` moves the body by just that, so that a foot on the ground stays there. A walk on the spot, pushed along at an even speed, slides.

| File | Is |
| --- | --- |
| `stand.py` | Motions, stance, thing in the hand, mesh and picture |
| `read_motion.py` | Blender's part: how each bone lies in each frame, as plain arrays |
| `standing_view.gd` | A sheet of moments |

## A day at a place

```sh
python3 -m tools.people.gathering day.json game/data/gathering.json
```

Takes the marks of [tools/measuring/scattered.py](../measuring/README.md) and makes people and things of them for `people/gathering.gd`. The photograph says where, how many, how large and of what colour. Who sits there and what
a small dark spot is, the plan says by shares and a seed: write that into its `about`. Chairs go into the shade of a parasol, two who stand together talk, nobody sits beside their twin, and whatever belongs together comes and goes together.

Limits: bones need Rocketbox's names (`Bip01 ...`), which 3ds Max bipeds share. One pose per file for who sits. Clothes do not fold anew, so a coat follows the body. The bars of a scooter (`grips`) are
tested on an invented person only: nobody has ridden one yet.
