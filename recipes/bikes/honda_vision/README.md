# A Honda Vision (2025, sports version)

Built from published sizes and the turntable of eight large pictures on Honda Viet Nam's page of the model. Everything needed to build it again is here, except the pictures.

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/bikes/honda_vision/build.sh ~/bike-build        # `fast` behind it leaves out the traced shade
python3 -m tools.vehicles.far assets/bikes/honda_vision
```

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, maker, page, file, use. None of them is in this repository |
| [specs.json](specs.json) | Published sizes and where each stands |
| `marks.py` | 22 corners and the round wheels in eight pictures, and the cameras that took them: `measured/cameras.json`, `marks.json` |
| `kit.py`, `trace.py` | Cameras, places from pixels and from pairs of pictures, reliefs, and `sketch`: the meshes beside a picture within seconds |
| `body.py` | Shield, what lies behind it, sills, flanks, the box under the seat, the floor |
| `head.py` | What turns with the bar: cowl, headlamp, dash, grips, mirrors, mudguard, fork, disc brake. `spokes` and `cast_wheel` serve both wheels |
| `rest.py` | Seat, carrier, lamps, flap, engine and its case, exhaust, spring, rests, stands, lettering and stripes, liners |
| `export.py` | Shade, thinning, the file and the sheet. `measured/paints.json` are the colours |
| `check.py` | How far the outline is off in eight pictures: `measured/check.json` |

Rims and drilled discs come from `turned` and `brake_disc` in `tools/vehicles/twowheel.py`, tested on invented shapes in `tests/two_wheels.py`.

## What the measuring says

- **No ready model** with an open licence was found on 24 December 2026. Open catalogues such as Sketchfab could not be reached from where this was made, so one there may have been missed.
- **Cameras.** Each corner is one unknown place on the right and its reflection on the left; tyres are followed as whole ellipses. Corners miss by 1.5 to 3.5 mm in the middle, a pixel is 1 mm.
- **Pairs.** Two pictures from opposite corners look at a left and a right place almost along one line, so t1 with t7 gives no depth. Pairs with t0, t2, t5 or t6 do.
- **The shield is flat.** Rounded as a hood is expected to be, it hit every line of the picture from the right and still lay 45 mm too far back beside the signals. Only the outline from behind and places from pairs showed it. Twelve such places lie on one curve, `drop` in `body.py`.
- **Spokes** were read where the background shows through the wheels, on rings of known size, from both sides.
- `check.py` compares outlines and says nothing about the middle of a panel. How far sill and flank bulge between measured places is known to 5 to 10 mm.
