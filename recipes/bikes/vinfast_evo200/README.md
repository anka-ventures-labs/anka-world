# A VinFast Evo200

Built from published sizes, four pictures in VinFast's own brochure and three photographs from the street. Everything needed to build it again is here, except the pictures.

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/bikes/vinfast_evo200/build.sh ~/bike-build        # `fast` behind it leaves out the traced shade
python3 -m tools.vehicles.far assets/bikes/vinfast_evo200 2460 --small 50 --worst 27 --paint 6 --without print,disc,groove,thread,screen --loose --keep bar_black,bar_gloss
```

The meshes take half a minute. A second build in an empty folder gave the same file to the byte.

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, maker, licence, page. VinFast's are its own and were only measured |
| `marks.py` | 32 corners in seven pictures, and the cameras that took them: `measured/cameras.json`, `marks.json` |
| `lines.py` | Eleven edges in space, most of them found by the colour of the paint: `measured/lines.json` |
| `kit.py` | Cameras, places from pixels, and `sketch`: the meshes beside a photograph within seconds |
| `body.py` | Painted panels, footboard, belly |
| `head.py` | What turns with the bar: cowl, lamp, dash, grips, mirrors, mudguard, fork, front wheel |
| `rest.py` | Seat, rail, lamps, badges, footrests, motor wheel, arm covers, springs, plate holder, stands |
| `export.py` | Shade, thinning, the file and the sheet. `measured/paints.json` are the colours |
| `check.py` | How far the outline is off, in millimetres |

To measure again put the pictures into a folder as left, right, quarter, cover, white, yellow, green `.png`, those of the studio with their cut-outs as `NAME_mask.png`, and name it in `PHOTOS`. `marks.py` has their sizes. `right` is halved.

## What the measuring says

- Marks miss by 1 mm in the middle in the side views, 1 to 3 mm in the others. The cover picture is put together from several: 5 mm in the middle, up to 15. It carries one line only, with three others.
- Two side pictures whose lens axis was left free put everything 2.4 degrees out of square with no larger misses. The published length showed it.
- `check.py` compares outlines, so it says nothing about the middle of the flank, the shield's face or the inside of the leg shield. There the soft shoulder of the flank is known to about 1 cm, from where the light turns.
- For the next scooter begin with this folder and `tools/vehicles/twowheel.py`.
