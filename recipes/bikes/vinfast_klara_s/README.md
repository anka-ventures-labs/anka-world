# A VinFast Klara S (2022)

Built from published sizes, the four line drawings in VinFast's owner's manual, its cover picture, and photographs of the real one. Everything needed to build it again is here, except the pictures.

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/bikes/vinfast_klara_s/build.sh ~/bike-build        # `fast` behind it leaves out the traced shade
python3 -m tools.vehicles.far assets/bikes/vinfast_klara_s 2480 --small 60 --worst 26 --paint 7 --without disc,groove,thread,screen,green,reflector --loose --keep body_silver
```

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, maker, licence, page, which model year. None of them is in this repository |
| [specs.json](specs.json) | Published sizes and where each stands. VinFast's own papers differ in four of them |
| `marks.py` | The drawings as cameras, 20 corners, and the cameras of ten photographs: `measured/cameras.json`, `marks.json` |
| `trace.py` | Follows a drawn line, or the strongest edge of a photograph, between named places, and puts such traces together in space |
| `lines.py` | Twelve edges: height and place along the scooter from the side drawing, distance from the middle from photographs: `measured/lines.json` |
| `cover.py` | The camera of the manual's cover picture, found from those lines |
| `kit.py` | Cameras, places from pixels, reliefs pressed into a sheet, and `sketch`: the meshes beside a picture within seconds. Lines that the build takes from the drawings are kept in `measured/drawn.json` |
| `body.py` | Painted panels, the side lids in their slanted frames, the brown mouldings |
| `head.py` | What turns with the bar: cowl, lamp, dash, grips, mirrors, mudguard, fork, front wheel |
| `rest.py` | Seat, rail, lamps, writing, footrests, motor wheel and its brake, arm covers, springs, flap, stands, liners |
| `export.py` | Shade, thinning, the file and the sheet. `measured/paints.json` are the colours |
| `check.py` | How far the outline is off, in millimetres: `measured/check.json` |

To measure again put the pictures into a folder under the names in `photographs.json` and name it in `PHOTOS`. The drawings are pages 16 to 19 of the manual, drawn without letters and pointers
at 16 pixels a point and cut as `DRAWN` in `marks.py` says. The build itself needs no picture.

## What the measuring says

- **Which year.** VinFast has papers for a Klara S from 2019 to January 2025, and frame and panels look the same in all of them. The 2022 one (Klara S2, new battery) has another rear lamp: a raised hood with one bright band, where the older one had a deep U of
  red glass round a dark flap. Photographs with the older lamp were used for what both share, never for the lamp.
- **The drawings carry the measure.** At one scale, set by 1321 mm between the axles, both tyres come out right to 1 mm, the length as 1.892 (published 1.895), the height as 1.124 (1.130) and the belly as 133 mm (136). With
  the 1313 mm that the same manual prints as wheelbase, everything would be 0.6 % too small. The manual of 2019 prints 1321.
- Corners miss by 1 to 2 mm in the middle in every photograph. The shop's photographs were straightened or cut, so their lens axis is free there. Two pictures from behind first lay up to 25 mm out although every corner fitted: all their
  corners were nearly on one line. Two places on the rail across the back settled it.
- The outline from behind and above gives the width of flank, seat and rail. Its left and right sides differ by 5 to 10 mm, and the model has their mean.
- `check.py` compares outlines. It says nothing about the middle of a panel. How far the flank bulges between the edge of its lid and its seams is known to about 5 mm.
