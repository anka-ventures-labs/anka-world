# A VinFast VF 5 Plus, and its fleet version, the Herio Green

Built from published sizes and photographs, with no bought or downloaded model. The photographs stay outside the repository.

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | Every picture measured or looked at: title, author, licence, page, and what it was used for |
| `names.py` | A short name for each photograph's file. `SCRATCH` names the folder that holds `photos/files/vf5` |
| `marks.py` | The same corners marked in seven pictures of one car, all by one telephone. Solves the cameras and one lens: `measured/cameras.json`, `measured/points.json` |
| `traces.py` | Some 400 lines read off enlarged crops: seams, window edges, lamps, outlines |
| `lines.py` | The seams that two or more pictures show, in space: `measured/lines.json` |
| `sheets.py` | Six smooth sheets (one band round the car, bonnet, windscreen, roof, rear screen, side windows), each from a small table and then settled on the lines |
| `body.py` | Panels cut along the traces, pressed folds, lamps, wheels, mirrors, trim. `CAR=vinfast_herio` makes the fleet version |
| `export.py` | Traced shade, thinning, `body.glb.bin` and `sheet.json`. `recipe.json` beside it holds sizes, paints, plates and credit |
| `cabin_marks.py`, `cabin_lines.py` | Corners and lines in three photographs from inside, and their cameras: `measured/cabin_*.json` |
| `cabin.py` | The inside, then `cabin.glb.bin` and the sheet's `cabin`, by `tools/vehicles/cabin.py`, `seats.py` and `linings.py`. For the VF 5 alone: the Herio takes it over from there |
| `check.py` | How far the finished car is from the traces, in millimetres, view by view. `see.py` draws sheets over a photograph |

```sh
export WORK=~/vf5-build ASSET=~/vf5 BLENDER=/path/to/blender     # CAR=vinfast_herio for the other
mkdir -p $WORK && python marks.py && python lines.py             # only after a change of marks or traces; needs the photographs' names, not the pictures
python body.py && python export.py && python cabin.py           # export.py draft and cabin.py fast leave the traced shade out, to look at shapes
python check.py $ASSET && (cd ../../.. && python -m tools.vehicles.far $ASSET 6000 --small 50 --paint 5 --without gap,metal)
```

## How true it is

- **Published** ([VinFast's brochure](https://shop.vinfastauto.com/on/demandware.static/-/Sites-app_vinfast_vn-Library/default/dw4bdc1518/raisinghands/documents/VF5Brochure.pdf)):
  3.967 x 1.723 x 1.578 m, wheelbase 2.514 m, tyres 205/55 R17 (press). Only the wheelbase was given to the solver. The width came out 21 mm too large and is taken from the
  brochure (`narrow` in `sheets.py`); length and height came out of the photographs: see the numbers in `assets/cars/vinfast_vf5/README.md`.
- **Measured:** seven cameras, median miss 0.8 to 1.4 pixels of a 1920 pixel picture, about 3 mm. Door, bonnet, tailgate and bumper seams, wheel arches, window edges, lamps and
  the tail's strip in space, mostly 1 to 3 pixels off in the pictures that show them; a few ends more. Spoke pattern from a rectified photograph.
- **Read from one direction only, so some 10 to 20 mm uncertain in depth:** the middle of the nose, the grille's depth, the spoiler's middle, the skid plates.
- **By eye:** how far folds stand out, the relief under the headlamps, the inside of the lamps, door handles' depth, the mirrors' rounding, tyre tread.
- **Invented:** underside, wheel wells, brakes, the Herio's roof sign without words.
- **Missing:** the woven pattern of the rear bumper's strip, tyre lettering, the sticker on the glass.

## The cabin

- **Measured** in three photographs of three cars, one of them for driving on the left and turned over: the edges of the dash's top, the bright strip, the vents' knobs, the tablet, the keys, the
  driver's screen, the wheel's middle, the turning knob, the inside mirror. The marks miss by 1.3 to 2.5 pixels in the middle of each picture's list. The scale hangs on the windscreen's lower
  corners and on the wheel, taken to be 37.2 cm across, so a place in the dash may be 1 to 2 cm off.
- **By eye:** the relief of wheel and dash, the console's sides, the door (seen in one photograph), all colours.
- **Guessed:** back doors, bench, boot, floor, pedals, belts, linings, what lies under the dash. The seats are the shared ones, made narrower, with the photographs' stitches but not their exact cut.
- **Missing:** the words on keys, the light switch beside the wheel, the port in the console, the reading lamps' real shape.

Paint colours come from the colour chart in VinFast's brochure; Vinfast Blue, Jet Black and Sunset Orange from photographs, and Jet Black by eye. None is a laboratory value.

The sheets are kept stiff on purpose (`STIFF`, `OWN` in `sheets.py`). Folds are pressed on top (`FOLDS` in `body.py`), and the rear bumper is one skin with its relief in one function (`stern`). Softer sheets met the traces to 0.5 mm instead of 2 and made reflections in dark paint swim.
