# A VinFast Theon S (2022)

Built from published sizes, the four line drawings in VinFast's owner's manual, its flyer and brochure, and seven photographs of a real one. Everything needed to build it again is here, except the pictures.

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/bikes/vinfast_theon_s/build.sh ~/bike-build        # `fast` behind it leaves out the traced shade
python3 -m tools.vehicles.far assets/bikes/vinfast_theon_s 2480 --small 60 --worst 26 --paint 7 --without disc,groove,thread,screen,reflector,green,stripe,bore,gloss --loose
```

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, maker, licence, page, which model. None of them is in this repository |
| [specs.json](specs.json) | Published sizes and where each stands |
| `marks.py` | The drawings as cameras, 20 corners, and the cameras of eleven pictures: `measured/cameras.json`, `marks.json` |
| `trace.py`, `lines.py` | Edges followed in the drawings and in one photograph, and put together in space: `measured/lines.json`. They showed how wide the flank and the long cover are; `body.py` has the lines as numbers |
| `kit.py` | Cameras, places from pixels, reliefs pressed into a sheet, and `sketch`: the meshes beside a picture within seconds |
| `body.py` | Painted panels, the long covers, the gloss black middle with its strips of light, the mouldings and the footboard |
| `head.py` | What turns with the bar: cowl, small screen, dash, grips, mirrors, mudguard, fork, front wheel. `cast_wheel` and `brake_disc` serve both wheels |
| `rest.py` | Seat, carrier, lamps, lettering, footrests, chain, arm, springs, hugger, fender, stands, liners |
| `export.py` | Shade, thinning, the file and the sheet. `measured/paints.json` are the colours |
| `check.py` | How far the outline is off, in millimetres: `measured/check.json` |

To measure again put the pictures into a folder under the names in `photographs.json` and name it in `PHOTOS`. The drawings are pages 17 to 20 of the manual, drawn without letters and pointers at 16 pixels a point, both
from the side turned level, and cut as `DRAWN` in `marks.py` says. The build itself needs no picture.

## What the measuring says

- **Which one.** The photographs show the Theon of 2021. The manual of the S draws the same frame, panels and wheels; the S has a green letter more and, by the brochure, the same paints. Its drawing has two lines of lettering fewer to compare, so small differences would not show.
- **The side drawings carry the measure.** They lie 0.99 degrees off level. At 1350 mm between the axles the tyres are 279 and 296 mm, where 100/80-16 and 120/80-16 say 283 and 299; the model has what is drawn. Width over the grips 690, as published; top of the screen 1145 (published 1150).
- Corners miss by 1 to 5 mm in the middle in each picture. A marked corner can be wrong by itself: three single ones lie 10 to 35 mm out and were outvoted.
- The picture straight from behind has only corners near the middle, and slipped 20 degrees aside when it was solved with the others. Solved last, from places right and left at one height, it stands straight and gives the widths of flank, carrier, covers and springs.
- `check.py` compares outlines, closes slits narrower than 1.7 cm in both (on the left 3 mm), and says nothing about the middle of a panel. How far flank and shield bulge between their lines is known to about 5 mm.
