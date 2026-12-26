# A Tesla Model Y Performance (2025)

Built from published sizes and 43 photographs, with no bought or downloaded model.
Everything needed to build it again is here, except the photographs.

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures measured: title, author, licence, page. They stay outside the repository and are in no build. |
| [measured/](measured) | What was read from them: camera positions (`joint.json`), body lines (`curves.json`, `tracked.json`, `corner.json`, `window.json`), matched points, outlines, and cabin lines |
| `mirror.py`, `details.py` | The door mirror carved from its outlines; every body panel, gap, lamp, wheel and glass |
| `cabin.py`, `tub.py`, `seats.py` | Dash, doors, steering wheel, headliner; floor and boot; seats |
| `export.py`, `cabexport.py` | Traced light, thinning, and the files the game reads |
| [build.sh](build.sh) | Runs them in order in a folder of your choice |

```sh
cp -R assets/cars/model_y ~/car-new       # the build keeps the finishes in its sheet.json
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender ASSET=~/car-new sh recipes/cars/model_y/build.sh ~/car-build
```

The meshes take 43 seconds on an M2, the traced light about 12 minutes more. Add `mesh` to stop before it. A second build
in an empty folder gave the same meshes and the same `body.glb.bin` to the byte. The packages are listed in
`tools/vehicles/README.md`; this build also needs opencv. Without `ASSET` it writes over `assets/cars/model_y`.

The results are `body.glb.bin`, `cabin.glb.bin` and `sheet.json`, the data sheet: what each part does, its finishes, the
seats, mirrors, and the points a hand closes on. A game reads only these.

## How true it is

- Length, width, height, wheelbase and tyre sizes are Tesla's figures.
  Wanderlust's `tests/coachwork.gd` holds the finished model to them. Ground clearance is not checked.
- The body lines agree with the photographs to about 3 mm where several cross, and 10 mm
  where one does.
- The cabin is within about 1 cm at the front and less certain behind the front seats.
- Invented or approximate: tyre side text, the underside, the lower half of the console,
  door jambs, and the space under the boot floor. The rear touchscreen and vents are missing.

## For the next car

These scripts are this car's own. `tools/vehicles` holds the general steps in
a cleaner form, and the PLAYBOOK explains the order. `export.py`, `cabexport.py` and
`mirror.py` already use them. The older `panels.py`, `geo.py` and `upholster.py` here are the
drafts the engine modules came from; start a new car from the engine, not from them.

## Matched wheel checks

Use the original, uncropped files 103 and 104 listed in `photographs.json` (© M 93, CC BY-SA 3.0 de).
View 101 (Alexander Migl, CC BY-SA 4.0) checks the lit rear bar on red paint. The source records give
the addresses. Keep the photographs outside the repository and build.

Run Godot 4.7 with `--path . --resolution 960x768 --rendering-method gl_compatibility --script tests/anka_car_reference.gd -- /absolute/output`.
The script projects through the undistorted fitted cameras in `measured/joint.json`, including off-centre
principal points. It checks the projected origin before cropping. The error is a check on camera
conversion only. The studio sky, light and paint are estimates. This is a close-up comparison, with
no plate or surrounding parked cars. It does not reconstruct the lighting of the street.

`python3 recipes/cars/model_y/wheel_check.py /photos /before /after` compares the medians of 8-bit
luma sampled every 5 mm at 240 angles. It uses the left wheel centres from the sheet and approximate
outer face planes at X −935 and −942 mm from the mesh. Each photo folder has 103.jpg and 104.jpg.
Each render folder has 103.png and 104.png.

| Camera and band | Photograph | Previous | Revised |
| --- | ---: | ---: | ---: |
| 103 front sidewall, 300–340 mm | 76 | 26 | 68 |
| 104 rear sidewall, 300–340 mm | 69 | 24 | 66 |
| 103 spokes and gaps, 195–270 mm | 48 | 17 | 27 |
| 104 spokes and gaps, 195–270 mm | 56 | 22 | 32 |

Measured with the above command on Godot 4.7.2 Compatibility at 960 × 768. Estimated dark graphite
and tyre finishes bring back the tread and spoke highlights. The two shoulder lines approximate
the inner and outer bounds of the visible sidewall in those views. The spoke bands still read dark
and include openings onto the brake and barrel. Exposure, reflected surroundings, spoke rotation and
a few pixels of alignment change these figures. They are not a measurement of reflectance.

### Timing on a Mac

With Python 3 and Godot 4.7 installed, run `sh tests/car_benchmark.sh` in the checkout. It defaults
to /Applications/Godot.app/Contents/MacOS/Godot. Set `GODOT` for another executable. It uses
`git archive` on the first vehicle pass, ea00cb9, so that commit must be available locally.
It compares that version to the working tree in A B B A order. Each run saves the camera views,
device description, frame counts, draw calls and average milliseconds per frame in a new temporary
folder. Allow space for two copies of the old asset and remove the printed directory after inspection.
Set `RENDERER=gl_compatibility` to check the other renderer. Defaults are Mobile, 1200 × 960,
90 timed frames per camera after 12 warm-up frames, with VSync disabled. This includes one final
readback per block. Treat overlapping ranges as inconclusive. Use the same power and display settings
and close other workloads. A static vehicle view cannot predict performance on a busy street.
