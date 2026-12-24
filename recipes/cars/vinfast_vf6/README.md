# A VinFast VF 6 Plus, as sold in Vietnam

Built from published sizes and photographs, with no bought or downloaded model. The photographs stay outside the repository.

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | Every picture measured or looked at: author, licence, page, use. The show cars of 2022 were rejected |
| `measure/marks.py` | 60 corners marked by eye in 13 photographs, as clicks in enlarged pieces |
| `measure/ba.py`, `measure/centred.py` | Cameras and marks together. A cropped photograph may have its lens axis beside its middle; the copies then get borders until it is in the middle |
| `measure/lines.py` | 41 seams, edges and folds: clicks pulled onto the edge beside them, then solved in space |
| [measured/](measured) | What came out: `centred.json` (cameras), `points.json`, `lines.json` |
| `traces.py` | Outlines read in one photograph each and laid on the finished skins: lamps, badges, grille, handles, window pillars |
| `skins.py` | The wall round the car as one sheet: every measured place as its distance from the car's spine, the pressings of tail and nose as profiles, a thin plate for what they miss |
| `tops.py` | Windscreen with roof and pillars as one sheet, side glass, tail glass, bonnet |
| `body.py` | Panels, gaps, relief, lamps, trim, mirrors, wheels |
| `shade.c`, `shade.py` | Shade traced in 15 seconds without Blender, by the rules of `tools/vehicles/occlude.py` and in its place: `BLENDER=shade.sh` |
| `export.py`, `check.py` | The files the game reads; how far the outline is from the photographs' |

```sh
PYTHON=~/car-env/bin/python sh recipes/cars/vinfast_vf6/build.sh ~/vf6-build           # 2 minutes; ends in ~/vf6-build/asset
PYTHON=~/car-env/bin/python sh recipes/cars/vinfast_vf6/build.sh ~/vf6-build measure ~/vf6-photographs      # cameras and lines again, 10 minutes more
```

## How true it is

- **Published:** 4.241 x 1.834 x 1.580 m, wheelbase 2.730 m, tyres 235/45 R19 ([bonbanh.com](https://bonbanh.com/so-sanh-xe-vinfast-vf7-plus-2026-18404,vinfast-vf6-plus-2026-18401), Vietnam).
  European lists say 4.238 x 1.820 x 1.594 m. Only the wheelbase and the tyre were given to the solver.
- **Not used, so a check:** the car came out 4.256 x 1.840 x 1.596 m. Its aerial ends at 1.596 m.
- **Cameras:** 13, median miss of a mark 3.0 mm, root mean square 4.3 mm. Six are Autocar India's pictures of the car for India, which has the same body but rails on the roof and
  other wheels; those were left out. The others show the car of Europe, Hanoi and Hung Yen, with the Plus's wheels and no rails.
- **Lines:** 1 to 5 pixels off in the pictures that show them. Lines that run level are sure in height and unsure in depth, because every photograph was taken from
  about 1.2 to 1.6 m: their depth rests on marks and on the outline seen from the side.
- **Outline of the finished car** against 77 places on the outline in six photographs: 9.8 mm off in the middle, 90 % within 20.0 mm.
- **One photograph only:** what `traces.py` lists. Good to some 3 mm across and as good as the skin in depth.
- **By eye:** depth of the lamps and of the relief round them, the folds of the bonnet, handles, mirrors' rounding, the profile of the tail between its marks.
- **Invented:** underside, wheel wells, brakes, tread, the middle of the doors between two gaps (straight with 6 mm of belly).
- **Missing:** wipers' shape, tyre lettering, camera on the gate, sensors in the side, words on the glass, the two-colour roofs that VinFast offers.
- **Colours** are read from VinFast's own pictures of each colour and from photographs in daylight, and shared with the VF 7 where the name is the same. Not laboratory values.

## For the next car

`skins.py` is the quick way to a wall: no table of sections, only lines, marks, two profiles. Mind that a thin plate follows every error of a line, and a door shows it as a
wave. Fit a low polynomial to the doors first. Fold what is pressed on a grid of 3 mm, not with knots.
