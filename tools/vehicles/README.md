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
