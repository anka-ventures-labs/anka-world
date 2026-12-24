# VinFast VF 8 Plus, first generation (2022 to 2025)

The outside of the car that is met all over Hanoi, measured from nine photographs and six pictures of VinFast's own emergency response guide. No
bought or downloaded model. The second generation of 2026 is another car, 11 cm shorter between the axles: its pictures were left out. So were the show
cars of June 2022 in the United States, except for a look at details.

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | Which pictures were measured, which only looked at, which left out and why. None of them is in the repository or a build |
| [measured/](measured) | `marks.json` corners marked in the pictures, `cameras.json` and `points.json` the solved cameras and corners, `traces.json` lines read off the pictures, `lines.json` those lines in space, `paints.json` colours, `wheel.json` the wheel's bright faces, `cabin.json` marks and cameras of the inside |
| `measure/` | `marks0.py`, `ba.py`: marks and cameras. `traces.py`, `lines.py`: lines. `outline.py`: the finished car against VinFast's drawings. `cabcam.py`: the inside photographs. `rimtrace.py`: the wheel's pattern |
| `sheets.py`, `body.py`, `export.py`, `light.py` | The large surfaces; panels, glass, lamps, trim and wheels; traced shade and the files the game reads; the copy for afar |
| `cabin.py` | Dash, screen, vents, wheel, console and doors, with the seats and linings of `tools/vehicles` |
| `glance.py`, `look.py` | A quick look without a graphics program, and `tools/vehicles/look.py` for cropped pictures |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/blender sh recipes/cars/vinfast_vf8/build.sh ~/vf8-build
```

The scripts in `measure/` run from inside that folder, in the order `marks0`, `ba`, `traces`, `lines`; the pictures themselves are needed only to read new marks and for `outline.py`.

`ba.py` differs from `photos.solve` in two things: the lens axis may lie off the middle of a cropped picture, and a drawing without perspective is a camera 600 m away.
`sheets.Net` is a skin over measured lines that runs round a corner and keeps folds; a second car with folded ends would move it to `tools/vehicles`.
Its rails are fair curves with few knots, or every click that wanders shows as a dent. `sheets.Field` is the flank as a height over the side view, stiff along the car, with one soft
hinge along the belt line. Stripes mirrored in the sheets (`recipes/cars/vinfast_vf7/zeb.py`) showed what to change.

## How true it is

- **Published:** length 4.750, width 1.934, height 1.667, wheelbase 2.950 m
  ([VinFast's data sheet of 2022](https://shop.vinfastauto.com/on/demandware.static/-/Sites-app_vinfast_vn-Library/default/dw8555d004/raisinghands/documents/220922_VF%208%20TSKT_VI.pdf), read through a
  search extract), tyres 245/45 R20 ([Thanh Nien](https://thanhnien.vn/khac-biet-do-hoan-thien-vinfast-vf8-dau-tien-den-tay-khach-viet-1851498741.htm)). Only the wheelbase and the tyres went into the measuring.
- **Measured:** 112 corners in 15 pictures, median miss 2 to 5 mm in each. 30 lines in space, most of them 2 to 7 mm from their traces.
- **Checked:** see the numbers of `outline.py` in the asset's README.
- **Weak:** the lower edge of the nose, how far the lamps' glass stands out, the height of the folds in doors and bonnet (their places are traced, their height is judged), the belt line's ends.
- **Estimated:** the track (1.660 m), paint colours beside a white number plate under daylight, what the lamps look like inside.
- **Cabin, measured:** 49 marks in six inside photographs, tied to the body by one from outside that shows screen and wheel through the windscreen. Most miss by 1 to 8 pixels,
  a few by 20 to 37, about a centimetre. The body's pillars and belt line fall on those in the photographs within 3 to 4 cm. The seats stand where two photographs show them, 5 cm further back.
- **Cabin, by eye:** the doors' linings, the console's inside, every colour. **Invented:** floor, pillars, headliner, boot, the back seat's exact shape.
- **Wheels:** traced in one photograph taken face on, turned onto itself five times so that reflections cancel.
- **Invented:** the underside, wheel wells, brake discs and calipers, where the wipers rest. The tyres carry their size alone. Roof rails and side steps of VinFast's pictures are extras that the cars seen in Hanoi do not wear.
