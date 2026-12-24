# A VinFast EC Van (Vietnam, on sale since 2025)

A small electric delivery van of 3.77 m. Built from published sizes and three photographs with solved cameras, nine more looked at: all of one cyan van in a street of Hanoi.
No bought or downloaded model. [photographs.json](photographs.json) lists them. They are in no repository and no build.

| File | What |
| --- | --- |
| `measure/marks.py` | Corners clicked in the photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py` | Seams, edges and outlines clicked roughly and pulled onto the real edge, then solved in space: `measured/traces.json`, `lines.json` |
| `measure/side.py` | The side as one cross-section drawn along the van, so that lines laid on it from one photograph fall on the same lines in the others |
| `measure/firm.py` | Side, nose, tail and windscreen in a few numbers, and every line laid on them: `measured/laid.json` |
| `shape.py` | These joined round the corners, with flares and folds, the bonnet and the roof |
| `body.py` | Panels, glass, lamps, bumpers, wheels, and the delivery company's bands |
| `export.py`, `measure/look.py`, `specs.json`, `build.sh` | As for the [Limo Green](../vinfast_limo) |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_ecvan/build.sh ~/ecvan-build
```

[vinfast_ecvan_taxi](../vinfast_ecvan_taxi) makes the cyan one after every new build.

| | Published | Built |
| --- | --- | --- |
| Length | 3.767 m | 3.78 m |
| Width without mirrors | 1.680 m | 1.69 m, 1.71 m over the bumpers and flares |
| Height | 1.790 m | 1.80 m |
| Wheelbase | 2.520 m | 2.520 m, set |
| Tyres | 175/80 R14 | the same |

## How true it is

- **Tail and flank:** the two photographs from behind agree with each other to 2 to 10 mm. Marks: median miss 1 to 4 mm.
- **The front is one photograph of a van that drives past**, blurred, and lies 1 to 2 cm off the other two, at worst 4 cm at the handle and the rear wheel. Nose, lamps, badge, bonnet and front bumper are read from it alone, and their depth is held by the published length.
- **By eye:** how deep the stamped fields are and how high the flares stand, lamps' insides, bumpers' relief, holes in the wheels.
- **Set by hand:** the door's seams stand upright and its window has straight edges, which the photographs allow but do not prove to the centimetre.
- **Nobody photographed** the roof. **Invented:** underside, wheel wells, what is behind the glass. The name on the tail is in plain strokes, not in the maker's letters.
- **Colours:** no van in a colour that is for sale was in the photographs. White, red and black have pigments measured on this maker's other cars.
