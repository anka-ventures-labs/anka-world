# Cars

Two ways to a car folder that `addons/anka_world/vehicles/car.gd` opens:

| For | Way | Effort |
| --- | --- | --- |
| The player's own: to sit in and look at from 30 cm | Measured from photographs, below | Days |
| The others on the road | Somebody's openly licensed model, by `adopt.py` | A recipe of 40 lines, about an hour with choosing and looking |

## Set out a body before fitting panels

`datum.RunningGear` gives the axle stations, wheel pivots, rim and unloaded tyre radii in the car's frame.
Use metres for dimensions except the tyre section (mm), aspect ratio (percent) and rim diameter (inches).
Supply the height under load separately. Check measured hub marks with `check_marks` before fitting the shell.
A mark on the outward wheel face fixes its height and station. Use an independent track measurement or estimate
for its lateral position. `inner_wall(lock, margin)` gives the largest safe positive X at the inner wall of the
right wheel housing. It sweeps the section and radius through the inside wheel's angle in radians about the hub.
This is a static clearance check. Suspension travel, caster, steering offset and damage need separate checks.

`panels.crossing(guide, boundary, reach)` extends a cut along its last tangent to the first crossing of the
specified boundary, up to a distance in flat metres. Leave room for a 10 µm overrun. Use
`panels.regions(lines, seeds)` to require distinct named pieces on the sheet. Two probes that pick the same
piece fail the build. These checks work on flat guides such as a roof channel or door waist trim.
They cannot detect an opaque piece added after cutting.

Use `visibility.depth(vertices, faces, across, along, axis, sign)` to inspect exported geometry. It returns
the largest signed depth at each grid point, negative infinity in empty space. Coordinates are the remaining
axes in XYZ order. Rows follow the second coordinate. Both windings count. Work scales with triangle bounds
overlapping samples, in tiles of 32 rows and up to 1,024 triangles. Use a local grid near the opening.
Geometry between rays, material transparency and specular highlights still need a rendered check.
Run `python3 tests/body_panels.py` for invented cases and `python3 tests/vf7.py` for the exported example.
These checks run offline and add no draw calls. The shared paint and glazing shaders accept optional
`coat_roughness` and `outside_specular` respectively. The defaults stay 0.03 and 0.72.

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

`python3 tools/vehicles/shows.py OUT.png "*7* STATION"` draws the route on a bus in dots of light: see [shows.py](shows.py). A model in `streets/fleet.gd` takes it as `shows`.

`python3 tools/vehicles/plates.py LAYOUT.json game/data/plates` draws the plates of a country from their sizes and a pattern, all different: see the head of
[plates.py](plates.py). `ride.setup(town, {..., "plates": "res://data/plates"})` hangs them on the traffic. A model without a place for one gets `plates` in its
recipe: a point for each, and `adopt.py` lays the plate flat against the body there. `size` beside the point is for plates that are
not 305 by 152 mm, such as `[0.52, 0.11]`. Take a pattern that the country never issues.

## The same car with other parts

`python3 -m tools.vehicles.variant WHOLE BASE OUT body_sign 'wheel-*_cover' --without 'wheel-*_rim'` turns a car that was built whole, as a taxi, into a folder that brings these parts and takes the rest from BASE. It names
every part that only one of the two has. Build the variant's parts in groups of their own. Its light copies are whole ones of its own: run `far.py` on the new folder. `addons/anka_world/vehicles/README.md` says what the folder holds.

## For a full street

`python3 -m tools.vehicles.far` makes the light copies of every car and scooter on the shelf, and with a folder those of one: `mid.glb.bin`, which `fleet.gd` draws from some 10 to 40 m, and `far.glb.bin` beyond.
Nothing has to be set for a vehicle. A car has 12,000 and 2,500 triangles, a scooter 6,000 and 1,500, a bus 14,000 and 3,500. It takes some two to five minutes each and needs a C compiler (`cc`).

How it works: [wrap.py](wrap.py) casts the whole vehicle in one closed skin on a grid of 5 to 12 mm, which shuts its gaps and fills its cabin, and lays that back onto what is seen of the real surface, with its finishes. [thin.c](thin.c) then takes
out the edges whose loss shows least, in place or in direction. Last, directions and shade are fitted to the full body, so that no dark seam is smeared over a door. Pieces thinned one by one do all of that wrong.

A copy is seen by what its paint mirrors, and there half a degree shows where a millimetre does not. So three things are done for paint, glass and smooth black plastic (`worth()` in [far.py](far.py), numbers in `MIRROR`):
an error of direction counts twelve times more than on tyres and plain plastic (less on far copies and scooters, and where hardly anybody sees it), which gives them the triangles and lays those along the lines of least curvature; every corner takes the body's own direction, as the best fit over 400,000 places; and
a corner is split only where the body itself has a crease (12 degrees within 16 mm) or where two triangles meet at some 80 degrees, as at the rim of a thin shell. None of it costs anything when the copy is drawn.
`far.py` prints the **jump** for each copy: how much the mean error of direction changes from one triangle to the next. That is what looks crumpled; the error alone hardly shows it. A car's `mid` should jump by 0.15 to 0.35 degrees in the middle. Scooters say more, since the insides of their covers are not in the body and count as wrong.
A copy is no smoother than its body: where the body's own paint wavers, the copy wavers with it.
Wheels, hubs and doors keep their names, `wheel-fl_rubber`, `door-fl_paint`, all the rest is `far_paint` and so on, and panes that are apart in the body stay apart ([parts.py](parts.py)): `wreck.gd` learns from `far.glb.bin` what a car is made of.
So does it from `asset.extras.box`, how far the metal of the whole car reaches. A door's edge in a copy is that of its triangles, some centimetres off. Drawn, all of it is one surface as before.
What it cannot do: things thinner than the grid, such as spokes and cables, come out thicker or go, and shut lines are gone from 10 m on.

`tests/assets.gd` fails if a copy is crumpled, that is if its paint and glass look other ways than the body's or are darker. `CALM=1` in front of it prints the numbers.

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
| A whole survey | `survey.solve`, `snap`, `fit` | Marks, roughly clicked lines | Cameras whose axis may lie off the middle, clicks pulled onto the real edge, lines in space through any number of views, and what each misses |
| Drawings | `photos.flatten` | A photograph and its camera | A flat side, front or wheel view to trace at a known scale |
| Seams and edges | `photos.line` | One line traced in two or more photographs | The line in space |
| Body | `sheet.Sheet` | Points and lines | A smooth surface with few knots |
| Body with folds | `relief.Relief` | Points, lines, outlines, folds | A height at every place of a grid, stiff but along named folds: quiet where nothing was measured. Use it for a side in one piece |
| Shapes without marks | `skim.fit` | A sheet and outlines against the background | The sheet pushed out or in until it just touches them |
| Pressed creases | `crease.Creased` | A sheet, lines on it, how far they stand out | The same sheet with folds, for the steps below |
| How the paint leans | `lean.unrolled`, `lean.relit`, `lean.measure` | Photographs with cameras, the car as it stands, a crease as a line | Degrees on either side of the crease, and the fold that has them |
| Creases | `blend.Blend` | Two sheets that meet badly | One curve across their seam |
| Panels | `panels.faces`, `panels.panel` | A sheet and the lines on it | Panels with rounded edges, true gaps and walls that go in. `along`: folds that keep their edge |
| Outside, whole | `outside` | Surfaces and flat outlines | `Skin.lay`: a trace of one photograph on the surface. `panel`, `raised`, `strip`, `ridged`, `lamp` with a depth, `cover`, `arch`, `mirror`, `word`, `block`, and a `Heap` that makes the left side |
| A look in a second | `glance.paint`, `beside` | The heap, a camera | A picture beside its photograph, or level stripes in the paint, without an engine. Needs a C compiler |
| Traffic beyond 40 m | `panels.bare` | The same faces | Panels without rims in few triangles |
| Mirrors, lamps, handles | `carve.fit`, `carve.piece` | Outlines from all round | A closed body, cut into parts |
| Trim | `shapes` | Measured rails and outlines | Skins, tubes, slabs, thread |
| Seats and covers | `upholstery.Cover` | A flat pattern and its seams | Puffed panels, tucks and stitches |
| Wheels | `wheels` | A face-on trace, a profile, the tyre's size mark | Spokes, rim, tyre, disc. `pressed` and `tread`: a steel wheel and a plain tyre from their size alone |
| Two wheels | `twowheel` | Measured edges, the slant of the fork legs, a tyre's size mark | A sheet lofted over lines that belong together (`walk`, `loft`), shapes that melt into each other (`melt`, `skinned`), steering axis, round tyre, wire spokes (`laced`), rims and hubs (`turned`), drilled discs (`brake_disc`), a guard round an exhaust (`guard`), ribbed rests, springs, bars, badges on a sheet |
| Small print | `printed` | Shapes in metres, a place on the body | A patch with its picture's coordinates, and the picture |
| Cabin inside body | `tuck.Skin` | The finished shell | Interior parts held inside it |
| Small print | `printed` | Shapes in metres, a place on the body | A patch with its picture's coordinates, and the picture |
| Cabin | `cabin`, `seats`, `linings` | The solved inside photographs, the glass lines, the body's heap | See "A cabin" below |
| Shade and one file | `pack.write` | `{(part, finish): [mesh, ...]}` | A GLB with nodes named `<part>_<finish>` |

Name the finishes that mirror, paint and glass, as `mirrors=` of `pack.write`. Thinning spreads what it loses over the area, and the narrow triangles beside a fold have hardly any, so they went first and large ones reached across it: tails mirrored in
shards. Named finishes keep every corner beside a fold (`pack.folds`, more than 6 degrees a centimetre) and count a direction as 0.2 m. The panels have to be cut along the folds for it, `along=` of `panels.cut`. The VF 8's tail came within 0.8 degrees of the surface it is
cut from in nine tenths of all places instead of 2, for a fifth more triangles in the whole car. All of them are in outer paint: rolled edges and what lies in the dark get none. With fewer the sides mirror worse than without `mirrors`. A recipe that thins before the light is traced has to hold `pack.folds` there too.

`pack.write` calls `occlude.py` (how much each point sees) and `skylit.py` (daylight
through the car's own windows) in Blender. Pass `kept=True` to reuse the last result
while only the shape of small parts changes.

`python3 -m tools.vehicles.look ASSET OUT CAMERAS.json PHOTOS` draws a finished car from all round and through each photograph's own camera, with
the drawing's edges laid over the photograph. `GODOT` names the program.

At run time `addons/anka_world/vehicles/bodywork.gd` reads the file and a data sheet
that gives each finish its paint, cloth or glass and each part its pivot.

The optional `--far-limit` sets how much simplification loss the most distant mesh can take
before the reducer stops above its target. Default 0.0003 in the reducer's weighted error metric.
It leaves the middle distance alone. A higher limit can remove thin trim or shift a lamp facet.
Compare silhouettes and run `tests/vehicle_meshes.py` after changing it. The triangle budget remains a target.

## A cabin

Three modules, each made of the one before, and a heap `{(part, finish): [mesh, ...]}` that a recipe fills.

| Module | Gives | From |
| --- | --- | --- |
| `cabin.py` | `plate`, `tube`, `slab`, `strap`, `buckle`, `plane`, `across`, `cushion`, `Seat` for sewn covers, and `write`, the last step: held inside the body, lit through its glass, `cabin.glb.bin` | places the recipe names |
| `seats.py` | `front`, `bench`: whole seats, with finishes and pattern of the recipe's choice | one car's photographs, fits others of its size |
| `linings.py` | `Linings`: floor, sills, mats, pedals, pillars, belts, headliner, visors, inside mirror, boot. `Card`: a door's lining as panels on one surface | the lines of the glass |

What makes a car itself stays in its recipe: dash, screen, vents, wheel, console, what is on the door. `recipes/cars/vinfast_vf3/cabin.py` is a small car with seats of its own,
`recipes/cars/vinfast_vf8/cabin.py` a large one with the shared ones.

- **Cameras first.** Four to six inside photographs that share the screen's corners, vents, gear keys and the badge on the wheel solve each other. One from outside in which screen
  and wheel show through the windscreen ties them to the body. Then lay the body's belt and pillars over the inside photographs: they must fall on what is seen there.
- **One phone has two lenses.** If a headrest comes out 16 cm wide, the focal length is wrong and nothing in the marks says so. Tie the views of one lens together.
- **`close`** in `write` takes small things of the outside, such as parking sensors, teeth in a lamp and letters on a tyre. Only the player's own car reads `cabin.glb.bin`, so they cost traffic nothing.

## Calm reflections and crisp folds

A panel can lie within 3 mm of every photograph and still look dented: gloss paint shows slopes, and a trace that wanders by a millimetre over 5 cm tilts it by a
degree. Look at the sheets before anything is cut, with stripes mirrored in them (`recipes/cars/vinfast_vf7/zeb.py`, some seconds without the engine), and at the car
in black in the street of `look.py`. Lines should run long and even. Rings and islands are dents.

1. **The sheet carries the size, not the traces.** Few knots, half a metre and more apart, and more stiffness until the rings go. Compare the outlines before and
   after: on the VF 7 eight times the stiffness left them where they were. For a bonnet or a window a polynomial of low order over the ground plan is better still.
   What its edges miss is evened out along each edge and faded in over 10 to 15 cm.
2. **The fold is added on top** with `crease.Creased`. Never bend the sheet to make it. Its line is a clean curve through the trace, with one height for each place
   along it: a trace that grazes the edge of the panel doubles back, and the fold tears there. Let `high` run to 0 at both ends.
3. **How far it stands out** is not to be guessed: measure the leans, see below. Until then `wide` 9 to 18 cm, `sharp` 16 to 22 mm for the soft folds of today's doors and bonnets, 3 to 5 mm for an edge that is pressed sharp.
4. **Triangles finer than the fold:** `cell` at most half of `sharp`, or it comes out ragged.
5. **Square at the middle:** a sheet that was lofted and never fitted needs one `fit(..., centre=("u0",))`, or both halves meet in a crease.

## How the paint leans

Outlines say where a car ends and traces where an edge runs. Between them the surface may lean as it likes, and that is all gloss paint shows. The VF 9 had its lines within some millimetres and
looked like enamel: its shoulder went from 46 to 38 degrees where the photographs say 48 to 30, and the bumper's shelf, 6 cm deep, was a soft wave. Do this for every car, after its sheets are fitted:

1. **Look** at `lean.relit(view)`. It learns from all the paint of a photograph how bright the surroundings are at each height and lights our shape with that, beside the photograph. A band that
   the photograph has and we have not is a wrong lean. It takes a second a view.
2. **Unroll.** `lean.unrolled(views, sheet, flat, box)` lays a piece of the sheet flat as each photograph sees it, one under the other. What lies in the same place in all of them is pressed into the
   metal: trace that. An edge that wanders from one to the next is a mirrored roof on a smooth door. The bright edge along the VF 9's front door is such a one, and would have been traced.
3. **Measure.** `lean.Strip(sheet, flat, line, up, down)` is a crease with a hand's breadth on each side, `lean.measure(views, [strip])` looks for the leans with which strip and car agree on one
   brightness for each height. Keep it narrow, `down=0.15`: on invented bodies
   with known angles that came within 4 degrees above and 7 below, twice as wide it was up to 14 off, and all views agreed on it. Each view also answers alone. Six photographs of the VF 7 in two streets came within 3 to 8 degrees of each other above the crease of its shoulder. Take what they
   agree on, and write down where they do not: from two views that differ by 20 degrees comes an estimate.
4. **Press.** `strip.fold(above, below)` goes into `crease.Creased`. The crease comes out where the leans put it, which should be within a centimetre of the sheet. More says that the line, the width
   or a lean is wrong. Panels get `along=` the line, so that their triangles follow it.
5. **Compare** again: `lean.apart` for each photograph with the old body and the new, `relit`, stripes, and the outlines, which must not have moved. The line across the VF 7's tail had been taken
   for an outward crease, since it is darker below in three photographs. All three then fitted worse than without it. Bent the other way they fit as well or better: the dark was trees overhead.

What it cannot do: bright sky is bright sky, so that a ledge which mirrors nothing else is only known to lean at least so much, and the traced place of the crease settles the rest. A ceiling full of
lamps tells little. A step deeper than some 2 cm is no crease: leave it out of the sheet, let its depth be fitted beside it, and add it as a fold (`recipes/cars/vinfast_vf9/field.py`, `leans.py`).
Lines have to be clean curves. A corner in one, or places rounded to a millimetre at 5 cm from each other, crumples the paint beside it.

## Shut lines that hold from afar

A gap of 4 mm is thinner than a pixel from some 6 m on and falls apart into dashes that crawl. `pack.write` therefore cuts the paint 15 mm beside every gap (`seams.py`) and writes into COLOR.a how far each spot is from it. `paint.gdshader`
draws a line there that is never thinner than most of a pixel, and paler the wider the pixel. Near by nothing changes. For a body made before this, `python3 -m tools.vehicles.seams assets/cars/NAME`: one or two seconds, 3 to 29 % more
triangles in the paint. Light copies need nothing, they have no gaps. Seen on the VF 9 (`msaa` 4): at 5 and 10 m its lines are unbroken, with half as much change from one step of 3 cm to the next at 5 m and a third less at 10. At 20 m, where games
draw the light copy, they are darker but not even. Edges against glass and black trim are left alone, since they are no gap between two paints.

## What went wrong before, so that it need not again

- Sideways positions stay soft until two photographs look almost straight at the front
  or back from far away.
- A fitted centre outside the part, or reaches guessed where no photograph looked, cut
  corners off a carved body. Use the measured planes alone and `carve.opened`.
- `Camera.sight` returns directions that are not of unit length.
- A traced line must be the same physical edge in every photograph. Paint edge and
  rubber edge are 5 mm apart and look alike.
- A studio picture cut out of a larger one has its lens axis anywhere: name it in `solve(loose=[...])`. Do so only if you must. Freed for two side views of a scooter it went 700 pixels astray, no mark
  missed by more, and the whole frame stood 2.4 degrees out of square. The published length, which nobody had put in, showed it.
- Lines between two sheets come out of smoothing up to 1 cm off. Give the second sheet the first one's edge as it came out, not the measured one again.
- Where two sheets meet at a sharp edge the walls of the gap come out through the other one and draw a black stripe. Give them 1 to 2 mm of depth there.
- `panels.cut` sets each edge back by half the gap plus what the rounding shows, so
  `gap` is the slot that is seen. Ask `panels.panel` for its `walls` to finish them dark.

`tests/vehicle_tools.py` checks every step on invented shapes with known answers.

### Lamp coverage and mesh checks

Run `python3 tests/vehicle_meshes.py` at the repository root. The writer discards faces that collapse at
float32 precision, keeps seam coordinates, normals, shade and daylight indexed together, and counts
the retained triangles. The check covers bodies, cabins, extras and both distance copies.

After thinning, `far.keep_lamps` matches missing exterior finishes to nearby facets on the same side of
the body. It samples across the full emitter, including the interior of flat lenses. The 60 mm search
limit and 50 mm centre allowance are estimates. No faces are added. Vertex attributes are split along
the new finish boundaries. A large facet can still approximate a much smaller bulb. The audit checks
both halves of paired sources, including inherited taxi lamps. It cannot establish visibility from every
angle, exact luminous area or whether an indicator is bright enough in motion. Inspect a build as well.
