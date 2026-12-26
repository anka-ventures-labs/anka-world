# A VinFast VF 7 Plus, Vietnam, left-hand drive

Built from 16 photographs with solved cameras, VinFast's published sizes and its brochure of 10 April 2026. Pictures stay outside git.
`photographs.json` lists them with makers, licences and pages.

| File | What |
| --- | --- |
| `measured/marks.json`, `cameras.json`, `points.json` | The same corners marked in the photographs, each camera, each corner in space |
| `measured/traces.json`, `lines3.json`, `outlines.json` | Seams, lamps and glass edges as traced, the same in space, outlines against the background |
| `measured/cabin.json`, `paints.json` | Two inside cameras and what they fix; colours |
| `measure/` | The scripts that made these: marks (`mont.py`, `fixd.py`), cameras (`ba.py`), traces (`trace.py`, `t_*.py`), lines (`space.py`), the cabin's cameras (`cabcam.py`), the leans (`leans.py`) |
| `band.py`, `skins.py`, `flatmap.py` | The large sheets: wall round the car, bonnet, windscreen, roof, side glass; creases, from `measured/leans.json` |
| `body.py` | Panels, lamps, glass, trim, wheels |
| `dash.py`, `steering.py`, `seats.py`, `tub.py`, `lines_cab.py` | The cabin, hung on the body's glass lines |
| `export.py`, `cabexport.py`, `build.sh` | Traced light, the GLB files, the sheet. `fast` leaves the light out, to look at shapes in a minute |
| `check.py`, `quick.py`, `quickcab.py`, `looks.py` | Outline misses in millimetres; pictures beside the photographs, with and without the engine |

`ras.c` is what `quick.py` draws with: `cc -O2 -shared -fPIC -o ras.so ras.c -lm`. Scripts look for the photographs in the folder named at the head of `crop.py`.

## Rebuild and inspect

Run from the root with the vehicle tool dependencies and Shapely 2. Use a fresh work directory.
The full build needs Blender Cycles, a C compiler and the cabin fabric scans from `assets/cars/model_y/scans`.

```sh
sh recipes/cars/vinfast_vf7/build.sh /tmp/vf7-shape fast
ASSET=/tmp/cars/vinfast_vf7 SAMPLES=32 sh recipes/cars/vinfast_vf7/build.sh /tmp/vf7-full
python3 tests/vf7.py /tmp/cars/vinfast_vf7
```

The first command writes an unlit inspection copy in `/tmp/vf7-shape/preview/vinfast_vf7` unless ASSET is set.
The second bakes vertex shade and cabin daylight, then builds both traffic distances. Without ASSET a full
build writes to the asset folder here. SAMPLES sets the rays per vertex for each pass. The defaults are
128 outside and 112 inside. The checked-in benchmark uses 32 per pass on a CPU. Allow several GB of memory
and tens of minutes depending on the machine. Use `kept` only when the corresponding bake and every input
vertex in WORK are unchanged. From WORK run `ATUM=/path/to/atum-world python3 check.py /path/to/body.glb.bin`
to compare a packed export against exactly the same photo traces.

1. Start with the published 2.840 m wheelbase and 245/45 R20 tyres. The four hub marks must agree in height and
   station within 5 mm. The 1.604 m track, 358 mm loaded axle height, 440 mm arch radius and rim width are estimates.
2. Form the tray and liners around the wheel envelopes. At an estimated 0.63 radians of inside lock the front
   inner wall allows another 15 mm. The floor and liners represent the visible underside. Hidden structural
   members, suspension kinematics and battery internals are outside the model.
3. Fit the wall, bonnet, glass and roof from the existing measured lines. Cut the roof channel through the
   hatch seam. Round and inset the whole glass opening before mirroring the halves. Sample the seal at most
   15 mm apart before mapping it back to the roof. The black ceramic border and seal widths are estimates.
4. Build the front projector as a recess, bezel, reflector and curved optic. Faces and surrounds use traces
   from g4, g5 and far. The g7 wheel casting has five bolt pockets. Internal depths and material response are
   visual estimates. The cabin retains the measured layout and fits to the regenerated glass edges.
5. Check the export. The roof test samples 11,390 points 10 mm apart and checks the backing within 30 mm and cabin trim within 60 mm.
   The head-on projector test samples every 2 mm and requires more than 80% of each beam to be visible.
   `godot --headless --path . --script tests/vf7.gd` also checks the running car at 13 steering inputs.
   It measures actual tyre vertices against the inner walls at normal ride height. The box swept in step 2
   includes the empty space at the rounded shoulder, so its prediction is conservative.
   The shoulder check compares neighbouring heights in 51 cross sections a side at 1 mm spacing across
   the bonnet and wing. A stiffer early fit left a visible dark step of 35 mm. Keep it below 15 mm.
   The packed version measures 9.4 and 9.5 mm. The original measured 8.9 and 9.2 mm.
   Thin creases and panel boundaries are included. A reflected stripe is still worth checking.
6. The first prototype went to 3,097 triangles in the distance. Its middle copy stayed byte-identical
   when `--far-limit .00065` brought its far copy down to 2,499. This recipe keeps that limit. Individual facets
   move slightly more at the far distance. Keep checking coverage of both lamps at each distance.
   Repeat the roof, lamp, front, side and rear views in the place before changing another model.

## How true it is

- **Cameras.** A mark misses by 1 to 3.5 pixels in the middle in most photographs of 3,840, about 1 to 4 mm on the car; 5 in `blue`, a wide lens close by. One
  green car was left out: its lens would not solve.
- **Finished outline** against 23 traced outlines in five photographs (`check.py`): 4.9 mm median, 21.5 mm at the 90th percentile in the packed body. The old packed body measured 4.8 and 21.1 mm with the same sampling. The aggregate uses 660 samples across 22 traces, excluding the uncertain roof edge in `far`. In the middle of
  each outline the aim of 15 mm is kept by all but two: the front bumper's lower corners seen from ahead (26 mm) and the black blades beside the tail glass (26 mm). Worst single
  places: 47 mm near the rear lamp (also 47 mm on the previous packed body), 36 mm at the rear end of the roof.
- **A lesson about one camera.** The top of the screen stood 62 mm off. No Hanoi photograph was wrong: a guessed middle of its upper edge stood 4 cm too high, and the
  straight-ahead picture `far` seemed to agree. Its camera was solved on marks at the nose alone, so it is not to be trusted 1.6 m further back.
- **Lower edge of the rear bumper.** It stood 4 cm too high in the middle and 3 at 0.7 m, since its section had been drawn between two marks and not traced, and from a chase camera one saw road below the car where there is none.
  Traced in `g8`, `g9` and `rear`, with their cameras put on the tyres' feet as well, it lies 0.286 m over the road in the middle, 0.279 at 0.30 m, 0.271 at 0.55 and 0.264 at 0.70. The three meet within 6 mm; the height over the road is good to 2 cm,
  as the feet miss the ground by up to 28 mm in opposite directions. The model now lies within 7 mm of the edge in `g9` and within 8 in `g8`, but for its far end, 12. The seam between black and grey is within 10 mm in both.
- **Not known:** which part VinFast's ground clearance of 190 mm means. The flat floor is at 215.
- **Reflections** (`zeb.py`, `shine.py`): sheets of low order, creases added on top. See "Calm reflections" in `tools/vehicles/README.md`.
- **Length** 4,555 mm, published 4,545. **Width** 1,890 between the arches, held to the published figure. **Height**: roof 1.58 m, aerial 1.59. VinFast gives 1,635.75
  for Vietnam and 1,596 for India. The photographs agree with the second.
- **Cabin.** The wheel, screen, vents, gear keys, cups, knob and brake pedal are placed from two photographs that share 19 marks. Two outside photographs tie
  them to the body through the windscreen. About 2 cm. Armrest and door linings miss by more: their marks did not solve.
- **How the paint leans** (`measure/leans.py`, degrees from upright, read off what the paint mirrors in up to six photographs, front end to rear):

  | Crease | Above | Below | What each photograph says alone |
  | --- | --- | --- | --- |
  | Shoulder, front door to lamp | 21 22 31 36 44 49 48 50 54 | 9 8 10 10 11 12 13 14 24 | Above within 3 to 8 of each other. Below within 10, but `rear` and `g8` say 20 to 37 on the rear door |
  | The same line across the tail | 67 62 61 | 73 77 75 | That it breaks there is sharp in all three. Together they say flatter below. Alone two say the opposite or nothing: an estimate |
  | Handle line, wing to rear door | 20 18 14 10 14 14 | 9 6 4 4 4 6 | Within 6 to 16 |
  | Corner between lamp and plate, bent the other way, over 5 cm | -24 -21 -15 | 1 0 5 | Within 3 above, 11 below |
  | Bonnet's ridges, sideways | 20 | -9 | Outside 23 to 33, inside -10 to -40, under trees and lamps. Taken softer than that, since the outline leaves no room for more |

  Before, the shoulder leaned as much but went over into the door within 10 cm and not at a line, one crease was drawn where there are two, and the tail had none.
  Under each photograph's own light (`lean.apart`, logarithm of brightness) the shoulder came nearer in 9 of 12 photographs, by 0.05 at best (`rear`, 0.85 to 0.80), and went 0.02 the other way in `far`.
  The tail came nearer in the three from behind, by 0.01 each, the bonnet in six of eleven. The gain is in the sharp lines, not in the mean.
- **Estimated:** the bonnet between its measured points, lamp depth, how deep the diffuser's recesses go, the size of the seats' diamonds, wiper spindles, the height of the driver's eye.
- **Invented:** underside, wheel wells, brakes, tyre tread, seat shapes behind the front, door jambs, boot, headliner details, belts.
- **Missing:** the small air deflectors ahead of the wheels, washer jets, the door's inner edge, the charge port behind its flap.

### Packed geometry in the benchmark

| Mesh | Previous triangles | Rebuilt triangles | Previous bytes | Rebuilt bytes |
| --- | ---: | ---: | ---: | ---: |
| Body | 320,263 | 313,458 | 12,362,004 | 12,041,072 |
| Cabin | 184,532 | 185,147 | 4,689,544 | 4,702,256 |
| Middle distance | 12,000 | 11,998 | 562,176 | 565,420 |
| Far distance | 2,551 | 2,499 | 168,196 | 172,844 |

File size and triangle counts do not predict
frame time. The comparison needs an on-device run before applying the recipe to other vehicles.
