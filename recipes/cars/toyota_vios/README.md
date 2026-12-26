# A Toyota Vios (Viet Nam, third generation with the face of 2021)

The 1.5 G that private owners and drivers for hire use in Hanoi, for traffic: outside only, dark glass. Built from published sizes and twelve photographs with solved cameras.
[photographs.json](photographs.json) lists them. They are in no repository and no build. Three show the face of 2018 and one the wheel: the body behind the front wings is the same.

Looked for first: free models on Sketchfab. The search index names several of the Vios under CC Attribution, one of this generation with a note that it came from another site and another
maker. The pages could not be opened from here, so neither licence nor year could be checked, and none was taken.

| File | What |
| --- | --- |
| `measure/marks.py` | Corners clicked in eleven photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py`, `firm.py` | Seams, edges and outlines clicked roughly, pulled onto the real edge and solved in space: `measured/traces.json`, `lines.json`. `firm.py` draws again, on simple surfaces, the lines whose depth the photographs do not hold, and the wheel arches as distances from the wheel |
| `shape.py` | The large surfaces, by `tools/vehicles/relief.py`: hull all round, bonnet, windscreen, roof, rear window, top of the boot lid |
| `body.py`, then `trim.py` | Panels, glass, lamps, grille. Then arches, handles, mirrors, wheels, underside |
| `export.py` | Traced shade, thinning, the files, and `recipe.json` |
| `measure/look.py`, `miss.py` | A picture through a photograph's camera beside it in a second, without an engine. Millimetres off the measured lines |
| `specs.json` | What is published, and where |
| `build.sh` | All of it in a folder of your choice, and the light copy for traffic |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/toyota_vios/build.sh ~/vios-build
```

`measure/` needs the photographs as PNG in the folder `PHOTOS`, named as in `photographs.json`. The build does not.

| | Published | Built |
| --- | --- | --- |
| Length | 4.425 m | 4.441 m |
| Width without mirrors | 1.730 m | 1.75 m over the front arches |
| Height | 1.475 m | 1.474 m |
| Wheelbase | 2.550 m | 2.550 m, set |
| Tyres | 185/60 R15 | the same, a little flat under the weight |

## How true it is

- Marks: median miss 1.4 to 4.7 mm in each photograph. The hull lies 3.5 mm off the measured lines in the middle and 11.8 mm at the worst tenth.
- **Weak:** the front edge of the bonnet and the headlamps (up to 2 cm), the lower corners of the rear bumper (2 cm), the roof's middle: nobody photographed it from above, so it is an arch as
  high as the published figure. Across, the photographs alone said 2 percent too much, and the published width was set.
- **By eye:** how high the folds stand (where they run is traced in one photograph), depth of lamps and grille, number of the grille's bars, the mirrors' shape, all colours.
- **Not confirmed:** the track, 1.475 and 1.460 m. It is remembered, no source at hand gives it, and the wheels were held near it when the cameras were solved, so the photographs are no check.
- **Invented:** underside, wheel wells, what is behind the glass. The name is in plain strokes, not in the maker's letters.
- **Which face Hanoi has most** is open: 48 street photographs of Hanoi from 2024 to 2026 were looked at in small size, and no Vios was made out in them. The two photographs marked as Viet Nam show the
  face of 2023, with another grille.
