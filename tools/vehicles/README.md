# Cars

Two ways to a car folder that `addons/anka_world/vehicles/car.gd` opens:

| For | Way | Effort |
| --- | --- | --- |
| The player's own: to sit in and look at from 30 cm | Measured from photographs, below | Days |
| The others on the road | Somebody's openly licensed model, by `adopt.py` | A recipe of 40 lines, about an hour with choosing and looking |

## Taking in somebody's model

```sh
python3 tools/vehicles/adopt.py recipes/cars/porsche_930/recipe.json MODEL.glb assets/cars/porsche_930
```

The head of [adopt.py](adopt.py) explains every line of a recipe, and [recipes/cars](../../recipes/cars) has five. The tool scales by the published wheelbase, turns
the car to -Z, finds wheels, lamps and plates, checks the size, throws away what nobody sees, joins flat faces, thins, bakes shade and writes `body.glb.bin` and
`sheet.json`. It takes half a minute to three minutes and needs Blender. Then:

1. **Choose.** Find a year and body style that is met in your place. Read the licence at the author's page, and look whether it can be the author's own: names of
   materials and parts that belong to another car or a game mean that it is not. Leave such a model.
2. **Name.** Run it with the rules of a similar car. It stops at every part that no rule covers and lists them.
3. **Look** by day and at night, from the front, the rear and the side, 3 m away. Lamps on the wrong side of a lens, chrome that is a mirror, and panels made inside out show at once.
4. **Credit.** `README.md` and `CREDITS.md` beside it. `sheet.json` carries the line that a game must show: `fleet.credits()`.

## Number plates

`python3 tools/vehicles/plates.py LAYOUT.json game/data/plates` draws the plates of a country from their sizes and a pattern, all different: see the head of
[plates.py](plates.py). `ride.setup(town, {..., "plates": "res://data/plates"})` hangs them on the traffic. A model without a place for one gets `plates` in its
recipe: a point for each, and `adopt.py` lays the plate flat against the body there. `size` beside the point is for plates that are
not 305 by 152 mm, such as `[0.52, 0.11]`. Take a pattern that the country never issues.

## For a full street

`python3 -m tools.vehicles.far assets/cars/ID` writes `far.glb.bin`, the copy that `fleet.near` draws beyond some 34 m: what nobody sees from outside is left out, and the rest is up to 15 mm off, paint 4 mm.
Six thousand triangles are the aim. Put it beside the whole car at 36 m before you believe it.

# Cars from photographs

Measure a car in ordinary photographs and build it, with numbers for everything that
can be measured. Python 3.11 or later with numpy, scipy, shapely, mapbox_earcut,
meshoptimizer and Pillow. Blender 5 traces shade and daylight on the processor
(`BLENDER` names the program); nothing is modelled by hand in it.

```python
import sys
sys.path.insert(0, "path/to/atum-world/tools")
from vehicles import photos, panels, pack
```

The car's frame is metres, +x right, +y up, -z forward, x = 0 on its centre plane and
y = 0 on the ground. A mesh is `(vertices, normals, triangles)`, with an optional uv.

| Step | Module | In | Out |
| --- | --- | --- | --- |
| Cameras and marks | `photos.solve` | The same corners marked in many photographs, mirrored pairs, published lengths | Each camera, each mark in space, and how far every mark misses |
| Drawings | `photos.flatten` | A photograph and its camera | A flat side, front or wheel view to trace at a known scale |
| Seams and edges | `photos.line` | One line traced in two or more photographs | The line in space |
| Body | `sheet.Sheet` | Points and lines | A smooth surface with few knots |
| Shapes without marks | `skim.fit` | A sheet and outlines against the background | The sheet pushed out or in until it just touches them |
| Pressed creases | `crease.Creased` | A sheet, lines on it, how far they stand out | The same sheet with folds, for the steps below |
| Creases | `blend.Blend` | Two sheets that meet badly | One curve across their seam |
| Panels | `panels.faces`, `panels.panel` | A sheet and the lines on it | Panels with rounded edges, true gaps and walls that go in |
| Traffic beyond 40 m | `panels.bare` | The same faces | Panels without rims in few triangles |
| Mirrors, lamps, handles | `carve.fit`, `carve.piece` | Outlines from all round | A closed body, cut into parts |
| Trim | `shapes` | Measured rails and outlines | Skins, tubes, slabs, thread |
| Seats and covers | `upholstery.Cover` | A flat pattern and its seams | Puffed panels, tucks and stitches |
| Wheels | `wheels` | A face-on trace, a profile, the tyre's size mark | Spokes, rim, tyre, disc |
| Cabin inside body | `tuck.Skin` | The finished shell | Interior parts held inside it |
| Shade and one file | `pack.write` | `{(part, finish): [mesh, ...]}` | A GLB with nodes named `<part>_<finish>` |

`pack.write` calls `occlude.py` (how much each point sees) and `skylit.py` (daylight
through the car's own windows) in Blender. Pass `kept=True` to reuse the last result
while only the shape of small parts changes.

`python3 -m tools.vehicles.look ASSET OUT CAMERAS.json PHOTOS` draws a finished car from all round and through each photograph's own camera, with
the drawing's edges laid over the photograph. `GODOT` names the program.

At run time `addons/anka_world/vehicles/bodywork.gd` reads the file and a data sheet
that gives each finish its paint, cloth or glass and each part its pivot.

## What went wrong before, so that it need not again

- Sideways positions stay soft until two photographs look almost straight at the front
  or back from far away.
- A fitted centre outside the part, or reaches guessed where no photograph looked, cut
  corners off a carved body. Use the measured planes alone and `carve.opened`.
- `Camera.sight` returns directions that are not of unit length.
- A traced line must be the same physical edge in every photograph. Paint edge and
  rubber edge are 5 mm apart and look alike.
- `panels.cut` sets each edge back by half the gap plus what the rounding shows, so
  `gap` is the slot that is seen. Ask `panels.panel` for its `walls` to finish them dark.

`tests/vehicle_tools.py` checks every step on invented shapes with known answers.
