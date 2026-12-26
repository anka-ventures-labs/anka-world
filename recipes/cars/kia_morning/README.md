# A Kia Morning GT-Line (face of 2020 on)

The other small hatchback of Vietnam's streets. Built from published sizes and five photographs with solved cameras, all of one car, taken one after another at a known focal length.
No bought or downloaded model: none under an open licence could be found and opened. [photographs.json](photographs.json) lists the pictures. They are in no repository and no build.

| File | What |
| --- | --- |
| `measure/marks.py` | Corners clicked in the photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py` | Seams, edges and outlines clicked roughly, pulled onto the real edge and solved in space: `measured/traces.json`, `lines.json`. Lines across nose and tail, whose depth the photographs do not hold, are laid on an even bow |
| `shape.py` | The large surfaces, by `tools/vehicles/relief.py`: hull all round with the tailgate, bonnet, windscreen, roof with its spoiler |
| `body.py`, then `trim.py` | Panels, glass, lamps, grilles. Then arches, mirrors, the maker's sign, the name, wipers, wheels, underside, and the published size |
| `export.py`, `measure/look.py`, `specs.json`, `build.sh` | As for the [Limo Green](../vinfast_limo) |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/kia_morning/build.sh ~/morning-build
```

| | Published | Built | Difference |
| --- | --- | --- | --- |
| Length | 3.595 m | 3.597 m | +2 mm |
| Width without mirrors | 1.595 m | 1.592 m, drawn in from 1.634 m | -3 mm |
| Height | 1.485 m, others 1.495 m | 1.498 m without the aerial | +13 or +3 mm |
| Wheelbase | 2.400 m | 2.400 m, set | 0 |
| Tyres | 195/45 R16 | the same | |

## How true it is

- Marks: median miss 0.8 to 1.8 mm in the five photographs. Lines: mostly 1 to 3 mm.
- The hull passes its points by 4 mm in the median. It could follow them closer, but then doors and tail mirror what each one is off by. Seen in the photographs, 87 traced seams miss by 2.1 mm in the median and by 6 mm in the worst tenth; before the hull was made stiffer it was 1.7 and 5.6.
- **It came out 39 mm too wide and 28 mm too long.** The scale across was set by the number plates, 520 mm, but frames cover their edges in the photographs, which is the likeliest reason; it is not proven. `trim.py` draws the body in evenly, 2.4 % across. Seams near the sides therefore lie 1 to 2 cm nearer to the middle than the photographs put them.
- **The track** is not published where it could be read; the model's follows from the width.
- **By eye:** the bonnet's edge beside the lamp, the rear pillar between glass and window, the upper edge of the side windows, which bright rain visors hide on the photographed car, depth of lamps and recesses, all colours. The names of the colours are from the photographs' own titles; Vietnam's list was not found.
- **The sign** and the name on the tailgate are drawn after the photographs in even strokes.
- **Invented:** underside, wheel wells, what is behind the glass.
