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
| `skins.py` | The wall round the car as one surface: every measured place as its distance from the car's spine, the pressings of tail and nose as profiles, low polynomials and a thin plate for what they miss |
| `tops.py` | Windscreen with roof and pillars as one sheet, side glass, tail glass, bonnet |
| `body.py` | Panels, gaps, relief, lamps, trim, mirrors, wheels. `FAR=1` draws the copy for traffic from the same outlines |
| `shade.c`, `shade.py` | Shade traced in 15 seconds without Blender, by the rules of `tools/vehicles/occlude.py` and in its place: `BLENDER=shade.sh` |
| `export.py`, `check.py` | The files the game reads; how far the outline is from the photographs' |

```sh
PYTHON=~/car-env/bin/python sh recipes/cars/vinfast_vf6/build.sh ~/vf6-build           # 2 minutes; ends in ~/vf6-build/asset
PYTHON=~/car-env/bin/python sh recipes/cars/vinfast_vf6/build.sh ~/vf6-build measure ~/vf6-photographs      # cameras and lines again, 10 minutes more
```

## How true it is

- **Published:** 4.241 x 1.834 x 1.580 m, wheelbase 2.730 m, tyres 235/45 R19 ([bonbanh.com](https://bonbanh.com/so-sanh-xe-vinfast-vf7-plus-2026-18404,vinfast-vf6-plus-2026-18401), Vietnam).
  European lists say 4.238 x 1.820 x 1.594 m. Only the wheelbase and the tyre were given to the solver.
- **Not used, so a check:** the car came out 4.256 x 1.847 x 1.596 m. Its aerial ends at 1.596 m.
- **Cameras:** 13, median miss of a mark 3.0 mm, root mean square 4.3 mm. Six are Autocar India's pictures of the car for India, which has the same body but rails on the roof and
  other wheels; those were left out. The others show the car of Europe, Hanoi and Hung Yen, with the Plus's wheels and no rails.
- **Lines:** 1 to 5 pixels off in the pictures that show them. Lines that run level are sure in height and unsure in depth, because every photograph was taken from
  about 1.2 to 1.6 m: their depth rests on marks and on the outline seen from the side.
- **Outline of the finished car** against 77 places on the outline in six photographs: 7.3 mm off in the middle, 90 % within 16.5 mm.
- **The tail's depth** comes from its outline in the side view, 33 places from the glass to the bumper. The sight line touches the corner there, not the middle. The first build took it for the middle: it was hollow under
  the glass, 6 cm too far back between middle and corner, and up to 5 cm too thin below the lamps. Checked against clicks that the solver never had: the gap beside the gate 2.5 mm off in the middle from behind and
  3.3 from the rear quarter, at most 8 and 11; the outline from the rear quarter 7.6, at most 21. That last one is no better than before.
- **Unsettled:** the side view wants the lower corners 1 to 3 cm further back than the marks that the views from behind share. The wall lies between the two.
- **One photograph only:** what `traces.py` lists. Good to some 3 mm across and as good as the skin in depth.
- **By eye:** depth of the lamps and of the relief round them (its reflections below the lamps still tie knots), the bow of the tail between its middle and its corner under the glass, the folds of the bonnet, handles, mirrors' rounding, the profile of the tail between its marks.
- **Invented:** underside, wheel wells, brakes, tread, the middle of the doors between two gaps (straight with 6 mm of belly).
- **Worst:** places on the outline of the tail are up to 17 mm off, its lowest one 32, on the bonnet's and the front pillar's up to 25, on the screen's upper end 28.
- **Missing:** wipers' shape, tyre lettering, camera on the gate, sensors in the side, words on the glass, the two-colour roofs that VinFast offers.
- **Colours** are read from VinFast's own pictures of each colour and from photographs in daylight, and shared with the VF 7 where the name is the same. Not laboratory values.

## For the next car

`skins.py` is the quick way to a wall: no table of sections, only lines, marks and two profiles. What it cost to learn, seen only in dark paint:

- A spline sheet with close knots ripples beside every fold. `Wall` keeps the distance from the spine on a grid of 4 by 2.5 mm instead, evened over 5 cm along the car.
- A thin plate follows every error of a line, and a door shows it as a wave. Fit a low polynomial first and hold the lines loosely.
- An upper edge with corners prints them onto the skin below if the skin's shape is given from that edge. Use the edge smoothed over 8 cm.
- Where a round corner in plan starts, the flank must go on straight for a while, or the horizon in the paint has a jolt.
- Two measured edges that run past each other at a corner make the edge jump, and everything cut along it frays. End each where they meet.
- Thinning a car to 6,000 triangles tears narrow panels. `panels.bare` with the same outlines does not.
- `pack.write` gives corners new directions where thinning has bent them. On surfaces bent all over, name the finish in `rounded`, raise its `turn`, and give hidden
  boards a finish of their own, so that only what is seen spends triangles.
