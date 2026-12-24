# A VinFast VF 9 Plus

Built from published sizes and photographs. Everything needed to build it again is here, except the photographs.

| File | What |
| --- | --- |
| [photographs.json](photographs.json) | The pictures: title, author, licence, page, and which were measured |
| `marks.py`, `ba.py` | Corners marked in 13 photographs, and the solver that finds cameras and corners together. The car is taken as its own mirror image |
| `traces.py`, `lines.py` | Seams and edges traced in up to six photographs, solved in space |
| [measured/](measured) | What came out: `cams.json`, `pts.json`, `miss.json` (pixels), `lines.json`, `outlines.json` (mm) |
| `plan.py`, `field.py` | The body below the glass as a height over its outline from above: way round, height, how far out |
| `skins.py` | The smooth sheets: body, bonnet, canopy from belt to roof, screens, spoiler |
| `wheel.py`, `car.py` | The wheel; every panel, gap, lamp, pane, badge and trim |
| `export.py` | Traced shade, thinning, `body.glb.bin` and `sheet.json`. `quick` leaves the shade out, `kept` uses the last one |
| `far.py` | `far.glb.bin`: the same pieces on the same sheets, without rims. The shared `tools/vehicles/far.py` tore holes in this car below 9,000 triangles |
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
