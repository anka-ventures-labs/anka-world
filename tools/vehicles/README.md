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
| Creases | `blend.Blend` | Two sheets that meet badly | One curve across their seam |
| Panels | `panels.faces`, `panels.panel` | A sheet and the lines on it | Panels with rounded edges, true gaps and walls that go in |
| Mirrors, lamps, handles | `carve.fit`, `carve.piece` | Outlines from all round | A closed body, cut into parts |
| Trim | `shapes` | Measured rails and outlines | Skins, tubes, slabs, thread |
| Seats and covers | `upholstery.Cover` | A flat pattern and its seams | Puffed panels, tucks and stitches |
| Wheels | `wheels` | A face-on trace, a profile, the tyre's size mark | Spokes, rim, tyre, disc |
| Cabin inside body | `tuck.Skin` | The finished shell | Interior parts held inside it |
| Shade and one file | `pack.write` | `{(part, finish): [mesh, ...]}` | A GLB with nodes named `<part>_<finish>` |

`pack.write` calls `occlude.py` (how much each point sees) and `skylit.py` (daylight
through the car's own windows) in Blender. Pass `kept=True` to reuse the last result
while only the shape of small parts changes.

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

## Two distance models

After a body build, run from the engine root with the Python packages above.

```sh
python3 -m tools.vehicles.far assets/cars/model_y
python3 tests/vehicle_meshes.py
godot --headless --script tests/anka_lot.gd
godot --rendering-method mobile --resolution 640x400 --audio-driver Dummy --script tests/anka_distant_views.gd -- "$PWD/../vehicle-views"
```

The last command needs a display. Repeat with `gl_compatibility` in a separate folder.
Inspect the two daylight views from the same point, then check headlamps, braking and both indicators.
The test deliberately brings distant shapes close to the eye. Append `--approach` after the
output path with `--resolution 960x384` for a six-second run from 102 m to 6 m at 24 frames/s.
Check the log for shader errors as the glass of the full cars comes in. Check motion in the game too.

* `pack.glb` discards collapsed faces after conversion to float32 (area at most 10 square micrometres).
  It compacts all channels together, including cabin UVs and baked light. A part with no faces left
  or invalid remaining normals stops the export.
* `far.glb.bin` also supplies the shape for contact and damage. The generator tests the maximum
  permitted error first. It searches for more detail only when there is room. The triangle target
  is soft. Lamp finishes have the paint tolerance. Normals follow the face winding and the bake
  is sampled up to 25 mm inside a paint or glass panel to avoid carrying dark bevels across it.
* `plain.glb.bin` is for the far end of a car park. Ordinary trim can move more. The generator
  keeps lamps, small windows and explicit `--keep` parts from the first copy. If reducing a paint
  or glass surface loses over a quarter of its area, or raises a ground contact above the 30 mm
  band, it keeps that surface too. When trim projects more than the 75 mm reduction tolerance
  above the paint and glass, the faces above that line keep their original shape. These are estimates for the default 90 m switch. The area
  check cannot guarantee an accurate silhouette, and fine trim can still disappear.

Ship both copies from the same run alongside the body and sheet. The six original cars use the
default options with meshoptimizer 0.2.30a0. Triangle counts from the GLB indices follow.
The cabin is separate. No source licence, fit, pivot or dimension changed.

| Car | Body | Far | Plain |
| --- | ---: | ---: | ---: |
| Defender 110 | 118295 | 12224 | 2823 |
| Model Y | 397946 | 10267 | 1740 |
| Porsche 930 | 113957 | 14639 | 1956 |
| Volvo S90 | 240340 | 12790 | 2471 |
| VW T1 | 75713 | 6522 | 1376 |
| Wrangler JK | 90135 | 10298 | 1839 |
