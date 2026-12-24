# A VinFast VF 9 Plus

Built from published sizes and photographs. Everything needed to build it again is here, except the photographs.

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, author, licence, page, and which were measured |
| `marks.py`, `ba.py` | Corners marked in 13 photographs, and the solver that finds cameras and corners together. The car is taken as its own mirror image |
| `traces.py`, `lines.py` | Seams and edges traced in up to six photographs, solved in space |
| [measured/](measured) | What came out: `cams.json`, `pts.json`, `miss.json` (pixels), `lines.json`, `outlines.json` (mm) |
| `plan.py`, `field.py` | The body below the glass as a height over its outline from above: way round, height, how far out |
| `leans.py`, [measured/leans.json](measured/leans.json) | The creases, the degrees that the paint leans on either side of each, and the bumper's shelf. Run alone it measures them again |
| `skins.py` | The smooth sheets: body, bonnet, canopy from belt to roof, screens, spoiler |
| `wheel.py`, `car.py` | The wheel; every panel, gap, lamp, pane, badge and trim |
| `export.py` | Traced shade, thinning, `body.glb.bin` and `sheet.json`. `quick` leaves the shade out, `kept` uses the last one |
| `crop.py`, `see.py`, `resect.py`, `sil.py` | Rulers on a photograph, a quick renderer, a further camera, and the check against outlines |

```sh
# WORK=/folder with ph/<key>.jpg, the photographs, is only needed to measure again
PYTHON=python BLENDER=... ASSET=assets/cars/vinfast_vf9 sh recipes/cars/vinfast_vf9/build.sh
```

## Sizes

| | mm | From |
| --- | --- | --- |
| Length, height, over the mirrors | 5118, 1696, 2254 | [Thanh Nien, October 2022](https://thanhnien.vn/nguoi-viet-hao-hung-khi-ngam-tan-mat-so-tan-tay-bo-doi-vinfast-vf8-vf9-1851510735.htm) |
| Wheelbase; width of the Plus with its running boards, 66 more than the Eco | 3149; 2070 | [Thanh Nien on the car's registration in Vietnam](https://thanhnien.vn/thay-gi-qua-thong-tin-dang-kiem-cua-vinfast-vf9-tai-viet-nam-1851489285.htm) |
| Tyres | 275/40 R21 | [cars.com, 2024 Plus](https://www.cars.com/research/vinfast-vf_9-2024/specs/454032/), and the tyre in a photograph |

The solver was given the wheelbase, the height of the wheel centres and, softly, 995 mm at the rear arch and equal tracks. The model came out 5 mm too long and 5 mm too high.
The roof's middle was raised by hand to the outline in one photograph, and the mirrors' and running boards' widths were set to the figures. The width without mirrors was not found in VinFast's own words: 2004 mm is the Eco's in the register.

## How the paint leans

Read off what it mirrors, with `tools/vehicles/lean.py`, in five to six photographs each. Degrees from upright, above and below the crease, from its front end to its rear:

| Crease | Above | Below | What the photographs say alone |
| --- | --- | --- | --- |
| Shoulder, from the rear door's end to the lamp | 34 44 47 48 45 | 30 30 36 38 28 | Above within 6. Below 17 to 53 |
| Over the rear door and round the arch | 28 32 35 33 26 28 11 | 23 20 20 20 0 0 5 | Above within 8, below within 40 over the arch |
| Low on both doors | 1 1 -1 0 | 13 12 11 12 | Within 5 at the rear, 11 to 26 at the front end |
| Across the tailgate, above the plate | 14 12 1 -4 | -3 -5 -16 -4 | Above within 8, below within 16 |
| Behind the rear arch, at the bumper | 9 14 | 0 12 | Within 15 above, 12 below: a line that is plain to see, a step that is hardly measured |

The sheet through the lines alone had 30 above and 22 below on the rear door. The bumper stands out under the tailgate like a shelf, 50 to 67 mm deep and leaning some 65 degrees: its depth is fitted to the seams above and below it (`field.SHELF`),
its edges are traced. Taking it out of the smooth sheet made the tail calm; before, the sheet tried to follow it and rippled.

Set beside the photographs under their own light (`lean.apart`, logarithm of brightness, before and after): shoulder in photograph 03 (`b3`) 0.29 and 0.24, in the six others between 0.02 better and 0.02 worse; tailgate
better in five of seven, most in `a3`, 0.69 and 0.43, worse in `g2`, 0.39 and 0.47; bumper better in five of eight; behind the arch and low on the doors no real change.

**What shape is not to blame for.** In photograph 03 the ledge of the rear door has 0.55 of the brightness of the white wall behind (its light part), in Ocean Park from the same place 0.27, and with the measured creases 0.28. The rear door leans 31 to
35 degrees: belt and crease are 11 cm apart in height and 6.5 sideways, so that it cannot lean 50 all the way. What differs is what is mirrored. The roof's edge has the same share of the wall in both (0.61, 0.59), the rear window nearly
(0.29, 0.25), so paint and light are right. But the photograph's shoulder goes from 0.11 on the front door to 0.55 on the rear one, where the edge between trees or houses and a bright cloud crosses it, and ours is 0.28 on both.

## Paints

The eight names stand on VinFast's colour page for the VF 9, <https://vinfastauto.com/vn_vi/bang-mau-xe-vf-9>, where the blue is only "Blue"; "VinFast Blue" is what
<https://vinfastauto.com/vn_vi/tong-quan-vinfast-vf-9> calls it. Read on 24 December 2026 through a search engine's summary of the page, as the site did not let this machine in.
Cars sold today have other names (<https://shop.vinfastauto.com/vn_vi/dat-coc-xe-vf9.html>): this older list is taken for the cars in the photographs, which are of 2023 to 2025.

## What went wrong, so that it need not again

- Sideways places were 4 % too wide at the rear until photographs from behind were in the solution.
- A free sheet through these lines folded and rippled. As a height over the outline from above, with misfits weighed less in each turn, it came out calm.
- Doors and side glass must be stiffer than their traces: lines that disagree by 2 mm put dents in them that bend every house in the paint. `field.DOOR` and `skins.nudge` hold them calm.
- A recess drawn as a dip in one smooth sheet comes out as a smudge. It is cut along its own edges (`aim` in `car.py`), and paint under trim takes the shade beside it (`lit` in `export.py`).
- The rear springs differ: in three photographs the car stands 20 to 40 mm lower at the back. Their rear wheel centres are left out.
