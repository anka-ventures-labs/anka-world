# A VinFast VF 3 (Vietnam, on sale since 2024)

Built from published sizes and 14 photographs of the outside, 12 with solved cameras, and six of the inside, four with solved cameras. No bought or downloaded model.
[photographs.json](photographs.json) lists them. They are in no repository and no build. Read there as well what was left out: the car shown in 2023 differs in wheels, bumpers and lamps.

| File | What |
| --- | --- |
| `measure/marks.py`, `cams.py` | Corners clicked in the photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py` | Seams, edges and outlines clicked roughly and pulled onto the real edge, then solved in space: `measured/traces.json`, `lines.json` |
| `measure/colours.py` | Paint beside something white in the same light. `measured/paints.json` holds what was chosen |
| `sheets.py` | The large surfaces: body, bonnet, glasshouse, roof, bumpers. Tables of places, then moved onto the lines and outlines |
| `body.py`, `mirror.py`, `kit.py` | Panels, lamps, grille, badge, cladding, glass, wheels |
| `export.py` | Traced shade, thinning, the files, and `recipe.json` |
| `cabin.py`, `cabexport.py` | The inside, in the car's own frame, then `cabin.glb.bin` and the sheet's `cabin`, by `tools/vehicles/cabin.py` |
| `measure/cabin_marks.py`, `seecab.py` | Corners in four photographs from inside and their cameras: `measured/cabin_cameras.json`, `cabin_points.json`. The cabin painted through them, beside the photograph |
| `specs.json` | What is published, and where |
| `measure/check.py`, `see.py`, `over.py` | Outline against the photographs in millimetres, a quick picture without an engine, marks over a photograph |
| `build.sh` | All of it in a folder of your choice, and the light copy for traffic beyond 40 m by `tools/vehicles/far.py` |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_vf3/build.sh ~/vf3-build
```

`measure/` needs the photographs as PNG in the folder `PHOTOS`, named as in `photographs.json`. The build does not.

## Where its size comes from

| | Published | Built |
| --- | --- | --- |
| Length | 3.190 m | 3.21 m |
| Width without mirrors | 1.679 m | 1.679 m, set |
| Height | 1.622 m | 1.62 m, 1.66 m with the aerial |
| Wheelbase | 2.075 m | 2.075 m, set |
| Tyres | 175/75 R16 | the same, 16 holes in the wheel, counted |

Published: [VnExpress](https://vnexpress.net/vf-3-xe-dien-re-nhat-cua-vinfast-co-gi-4744294.html) and
[Bonbanh](https://bonbanh.com/chi-tiet-thong-so-ky-thuat-xe-vinfast-vf3-plus-2026-18369), read through search extracts. They do not agree on ground clearance (191 and 175 mm).

The width is soft in photographs. A first solution without a known length across the car was right at the nose and 5.5 % too wide at the tail, and its marks still fitted to 3 mm.
Two real number plates, 520 by 110 mm in front and 330 by 165 mm behind, settled it. `kit.fair` corrects the tables that were written before.

## How true it is

- Marks: median miss 2 to 5 mm in each photograph. Seams and edges seen in several: 1 to 5 mm.
- Outline of the roof and bonnet against the background: median 2 to 13 mm off, the worst twentieth 5 to 30 mm (`measured/outlines.json`, five and three photographs).
  The aim was 15 mm throughout, and parts of the bonnet and the front of the roof miss it. The outline of the lower body was only looked at.
- **Estimated:** depth of the grille, lamps and bumper recesses, how high the crease in the door stands (where it runs is measured, two photographs agree within 1 cm), the front and rear ends to about 2 cm, how high it rides.
- **Colours** are chosen by eye between patches of paint read from photographs in different light. Only Summer Yellow, Rose Pink and Zenith Grey had something white beside them
  to go by. Solar Ruby, Sky Blue and Urban Mint had no usable reference, and Infinity Blanc is taken to be the roof's white. Sky Blue was seen on one car, whose roof was blue too:
  that it is sold with a white roof is from VinFast's shop, read through a search extract.
  Every colour is in one file: `also` in `paints` makes the roof the body's colour.
- **Invented:** underside, wheel wells, the dark shapes behind the glass, tyre tread and side.
- **Missing:** wipers on cars that nobody plays (the game draws the player's own), washer jets, tow cover, tyre lettering, "VINFAST" on the tailgate, the plate lamp, reversing camera.

## The cabin

Four photographs from inside were solved together, with the dash taken as symmetrical and tied to the body by the windscreen's corners and by the head-on photograph of the outside,
in which the screen's upper edge and the top of the wheel can be seen through the glass.

- **Measured:** the dash (soft pad, beam, shelf, vents, keys, knobs), the screen and the wheel. Marks miss by 0.3 to 2 mm in the middle of each photograph; single ones by up to 19,
  among them a corner of the screen under its wrapping. As a check that was not put in, the picture
  on the screen comes out at 9.8 and 10.3 inches in two of the photographs, and 10 are published.
- **Read off one photograph:** where the seats stand, their seams, the console's outline, door handles. The front heads' height (1.39 m), the bench's (1.33 m) and the dip in it
  (1.24 m) through the windscreen.
- **By eye:** every colour and grain, and all depth that no second photograph shows: door cards, console, cushions, the backs' shape above the shoulders.
- **Guesses:** floor and its height, pedals, the head lining, sun shades, lamp, belts, boot, what the small switch between the seats is for, where the wipers turn, the driver's eye.
- **Not good yet:** from behind, the cover of the front seats' shoulders overlaps their backs like a torn hem. A narrow dark slit stands beside the passenger's feet. The rear side
  windows and the rear screen stay dry in rain.
- The outside keeps two dark blocks for dash and bench, small enough to lie inside the real ones. Traffic reads nothing of the cabin.

## The Minio Green

Another car and not a variant: its photographs show a sloping nose with separate lamps, other windows and tailgate, and no dark cladding round the wheels. It is also 18 cm
narrower (reported 3.090 by 1.496 m, 155/65 R13, not from VinFast itself). It needs a build of its own. `photographs.json` lists under `minio_green` what was found for it: nine
pictures by Newone on Wikimedia Commons, three of a turquoise taxi on the road (behind twice, side) and six of a black one on a stand (side three times, head-on once, two
mostly hidden by people). The titles of the black one say "Limo Green", but the stand says Minio Green. No front three quarters, no rear of the black one: enough for the side, thin for the nose.
