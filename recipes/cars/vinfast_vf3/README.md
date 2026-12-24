# A VinFast VF 3 (Vietnam, on sale since 2024)

Built from published sizes and 14 photographs: 12 with solved cameras, two for colours only. No bought or downloaded model.
[photographs.json](photographs.json) lists them. They are in no repository and no build. Read there as well what was left out: the car shown in 2023 differs in wheels, bumpers and lamps.

| File | What |
| --- | --- |
| `measure/marks.py`, `cams.py` | Corners clicked in the photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py` | Seams, edges and outlines clicked roughly and pulled onto the real edge, then solved in space: `measured/traces.json`, `lines.json` |
| `measure/colours.py` | Paint beside something white in the same light. `measured/paints.json` holds what was chosen |
| `sheets.py` | The large surfaces: body, bonnet, glasshouse, roof, bumpers. Tables of places, then moved onto the lines and outlines |
| `body.py`, `mirror.py`, `kit.py` | Panels, lamps, grille, badge, cladding, glass, wheels |
| `export.py` | Traced shade, thinning, the files, and both `recipe.json` |
| `light.py` | The light copy for traffic beyond 40 m |
| `measure/check.py`, `see.py`, `over.py` | Outline against the photographs in millimetres, a quick picture without an engine, marks over a photograph |
| `build.sh` | All of it in a folder of your choice |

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
- **Estimated:** depth of the grille, lamps and bumper recesses, the crease in the door, the front and rear ends to about 2 cm, how high it rides.
- **Colours** are chosen by eye between patches of paint read from photographs in different light. Only Summer Yellow, Rose Pink and Zenith Grey had something white beside them
  to go by. Solar Ruby, Sky Blue and Urban Mint had no usable reference, and Infinity Blanc is taken to be the roof's white. Sky Blue was seen on one car, whose roof was blue too:
  that it is sold with a white roof is from VinFast's shop, read through a search extract.
- **Invented:** underside, wheel wells, the dark shapes behind the glass, tyre tread and side.
- **Missing:** the wipers (two plain rods stand for them), washer jets, tow cover, tyre lettering, "VINFAST" on the tailgate, the plate lamp, reversing camera.

The Minio Green is another car and not a variant: its photographs show a sloping nose with separate lamps, other windows and tailgate, and no dark cladding round
the wheels. It is also 18 cm narrower (reported 3.090 by 1.496 m). Nothing of this body fits it.
