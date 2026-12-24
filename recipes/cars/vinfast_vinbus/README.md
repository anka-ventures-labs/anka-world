# VinFast city bus of VinBus

Builds `assets/cars/vinfast_vinbus` from numbers read off photographs. Six were measured, all are listed in [photographs.json](photographs.json). They stay outside the repository.

```sh
sh recipes/cars/vinfast_vinbus/build.sh ~/vinbus-build        # PYTHON and BLENDER as in tools/vehicles/README.md
```

| File | What it does |
| --- | --- |
| `marks.py` | The same corners in six photographs, and from them where the cameras stood. Writes `measured/`. Run it only after changing a mark |
| `skin.py`, `sheets_common.py` | One large sheet, from the middle of the nose round the right side to the middle of the tail |
| `body.py` | Outlines traced in the photographs, laid on that sheet and cut into panels. Then mirrors, wheels and the inside. `plain` makes the simpler bus from which the far copy is thinned |
| `export.py` | Finishes, traced shade, `body.glb.bin` and `sheet.json`. `draft` leaves the shade out |
| `measured/letters.json` | Outlines of the words on black, from Inter Bold by Rasmus Andersson (SIL Open Font License 1.1). VINBUS and GREEN are strokes in `body.py` |
| `specs.json` | What is published, with sources, beside what was measured |

The sheet is the right side. The left is its reflection, with windows where the other has doors. Two photographs were cropped by their maker, so there the middle of the lens
is solved as well (`marks.Cam`). It uses `kit.py` of the VF 5's recipe.

The marks miss by 0.6 to 1.8 pixels in the middle of each picture's list and 7 at worst, at 1920 pixels across. Any error of the number plates' width goes into the whole size.
