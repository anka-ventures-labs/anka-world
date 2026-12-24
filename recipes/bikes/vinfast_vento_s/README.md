# A VinFast Vento S (2022)

Built from published sizes, the four line drawings in VinFast's owner's manual, the brochure of the Vento, and photographs of a real one. Everything needed to build it again is here, except the pictures.

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/bikes/vinfast_vento_s/build.sh ~/bike-build        # `fast` behind it leaves out the traced shade
python3 -m tools.vehicles.far assets/bikes/vinfast_vento_s 2480 --small 60 --worst 26 --paint 7 --without disc,groove,thread,screen,reflector,label,bore,gloss --loose --keep body_handle
```

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, maker, licence, page, which model. None of them is in this repository |
| [specs.json](specs.json) | Published sizes and where each stands |
| `marks.py` | The drawings as cameras, 17 corners, the rims as ellipses, and the cameras of four pictures: `measured/cameras.json`, `marks.json` |
| `trace.py` | Follows drawn lines and edges of photographs. Used here to look, not by the build |
| `kit.py` | Cameras, places from pixels, reliefs pressed into a sheet, and `sketch`: the meshes beside a picture within seconds |
| `body.py` | Shield, sills, flanks, the plastic tail, box with its ribs, inside of the shield, footboard |
| `head.py` | What turns with the bar: cowl, five-sided headlamp, dash, grips, mirrors, mudguard, fork, front wheel |
| `rest.py` | Seat, handles, lamps, lettering, footrests, motor and arm, springs, flap, stands, liners |
| `export.py` | Shade, thinning, the file and the sheet. `measured/paints.json` are the colours |
| `check.py` | How far the outline is off, in millimetres: `measured/check.json` |

To measure again put the pictures into a folder under the names in `photographs.json` and name it in `PHOTOS`. The drawings are pages 16 to 19 of the manual, drawn without letters and pointers at 16 pixels a point, both
from the side turned level, and cut as `DRAWN` in `marks.py` says. The build itself needs no picture.

## What the measuring says

- **Which one.** The photographs and the brochure show the Vento of 2021. The manual of the S draws the same frame, panels and wheels. Published sizes differ by 1 mm in width and 1 cm in clearance.
- **The side drawings carry the measure.** They lie 0.67 and 0.95 degrees off level. At 1329 mm between the axles the tyres are 232.0 to 232.7 and 235.6 to 236.4 mm; 90/90-12 and 120/70-12 say 233.4 and 236.4. The drawn length is 1862 to 1863 mm, as published.
- Each side of the scooter is in one large photograph only. Few of its corners have a known distance from the middle, so the rims help: their size, and their width from the tyres', say where the camera stood.
  A first try with the drawn outermost circle taken for single marks was 20 to 30 mm out: what counts is where the ellipse as a whole ends.
- How round the shield is seen from above follows from its lamps, which two drawings show: x and z of their upper edge.
- `check.py` compares outlines and closes slits narrower than 2.3 cm in both. It says nothing about the middle of a panel. How far flank and sill bulge is known to 5 to 10 mm, from one photograph on each side.
