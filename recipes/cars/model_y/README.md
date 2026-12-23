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
