# A Honda Wave Alpha 110 (2024)

Built from published sizes and Honda Viet Nam's own pictures: one large one from the right, a turntable of eight and the catalogue. Everything needed to build it again is here, except the pictures.

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/bikes/honda_wave_alpha/build.sh ~/bike-build        # `fast` behind it leaves out the traced shade
python3 -m tools.vehicles.far assets/bikes/honda_wave_alpha
```

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, maker, page, file, use. None of them is in this repository |
| [specs.json](specs.json) | Published sizes and where each stands |
| `marks.py` | 24 corners and the round wheels in eight pictures, and the cameras that took them: `measured/cameras.json`, `marks.json` |
| `kit.py`, `trace.py` | Cameras, places from pixels and from pairs of pictures, reliefs, and `sketch`: the meshes beside a picture within seconds |
| `body.py` | Shield with its lid, leg covers, tunnel, flanks, the lamp's sheet, box under the seat |
| `head.py` | What turns with the bar: cowl, headlamp, signals, dash, grips, mirrors, mudguard, fork, drum brake. `hub` and `rim_section` serve both wire wheels |
| `rest.py` | Seat, rail, rear lamp, flap, engine, exhaust with its guard, pedals, kick starter, swing arm, chain case, springs, stands, lettering and decals, liners |
| `export.py` | Shade, thinning, the file and the sheet. `measured/paints.json` are the colours |
| `check.py` | How far the outline is off in seven pictures: `measured/check.json` |

Wire spokes, a guard round a pipe and ribbed rubbers are in `tools/vehicles/twowheel.py` (`laced`, `guard`, `ribbed`, `turned`), tested on invented shapes in `tests/two_wheels.py`.

## What the measuring says

- **No ready model.** Searches of 24 December 2026 found a Wave only on paid sites. Honda gives away three models of other motorcycles under terms of its own. Open catalogues such as Sketchfab could not be reached from where this was made, so one there may have been missed.
- **Which one.** The turntable, the catalogue and the colours are of 2024. The large picture is of 2023: the same body and wheels, silver fork legs and springs, mirrors turned otherwise. The model has the black legs and springs of 2024.
- **Cameras.** Each corner is one unknown place on the right and its reflection on the left. Rims and tyres are followed as whole ellipses, both axle nuts lie on known axles. Corners miss by 2 to 3 mm in the middle; one pixel of the turntable is 2.7 mm.
- A rounded nose or the seat's nose has no corner: each picture shows another place of it as its outline. Taken for corners they were 50 to 70 mm out and were left out.
- `check.py` compares outlines and says nothing about the middle of a panel. How far shield and flank bulge between measured lines is known to 5 to 10 mm.
