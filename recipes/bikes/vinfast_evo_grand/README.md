# A VinFast Evo Grand (2025)

Built from published sizes, the four line drawings in VinFast's owner's manual, its advertising pictures, and photographs of the real one. Everything needed to build it again is here, except the pictures.

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/bikes/vinfast_evo_grand/build.sh ~/bike-build        # `fast` behind it leaves out the traced shade
python3 -m tools.vehicles.far assets/bikes/vinfast_evo_grand 2480 --small 60 --worst 26 --paint 7 --without print,disc,groove,thread,screen,reflector,decal,gold,label,bore --loose --keep body_chrome
```

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, maker, licence, page. None of them is in this repository |
| [specs.json](specs.json) | Published sizes and where each stands |
| `marks.py` | The drawings as cameras, 18 corners, and the cameras of five pictures: `measured/cameras.json`, `marks.json` |
| `trace.py` | Follows a drawn line, or the strongest edge of a photograph, between named places, and puts such traces together in space |
| `lines.py` | Nine edges: height and place along the scooter from the side drawing, distance from the middle from photographs: `measured/lines.json` |
| `kit.py` | Cameras, places from pixels, reliefs pressed into a sheet, and `sketch`: the meshes beside a picture within seconds |
| `body.py` | Painted panels, the black ones under them, the dark mouldings and the footboard |
| `head.py` | What turns with the bar: cowl, lamp, dash, grips, mirrors, mudguard, fork, front wheel |
| `rest.py` | Seat, rail, lamps, lettering, footrests, motor wheel, arm covers, springs, flap, stands, liners |
| `export.py` | Shade, thinning, the file and the sheet. `measured/paints.json` are the colours, `measured/logo.json` the outlines of the lettering |
| `check.py` | How far the outline is off, in millimetres: `measured/check.json` |

To measure again put the pictures into a folder under the names in `photographs.json` and name it in `PHOTOS`. The drawings are pages 16 to 18 of the manual, drawn without letters and pointers at 16 pixels a point, both
from the side turned level, and cut as `DRAWN` in `marks.py` says. The build itself needs no picture.

## What the measuring says

- **The side drawings carry the measure.** Both lie 1.18 degrees off level. Turned back and set to 1295 mm between the axles, the tyres are 233.3 and 233.7 mm in them, where 90/90-12 says 233.4. Cowl 1.129 (published 1.133), seat 0.765 to 0.778 (0.770).
  They are 1.836 long where 1.856 is published: they have no number plate.
- The drawing from the front has another scale, 6.47 mm a point, from heights that the side shows too. The grips then are 679 mm wide, between the 675 and 683 that VinFast prints.
- The one from the rider's place looks down by some 19 degrees. It was used for widths, and its places were put back onto the cowl along that sight.
- Corners miss by 2 mm in the middle in every picture. The picture from behind has few that the others share. With its lens axis free it was 15 mm out at the tail; held in the middle it agrees to 4 mm.
- How round the shield is seen from above follows from the front edge of its lamps, which both drawings show: a parabola, to within a few percent all along the edge.
- `check.py` compares outlines. It says nothing about the middle of a panel. How far the flank bulges is known to about 5 mm, from two silhouettes.
