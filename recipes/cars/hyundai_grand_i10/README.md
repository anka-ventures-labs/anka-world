# A Hyundai Grand i10 (hatchback, face of 2013 to 2017)

The small car that Hanoi's own street photographs show most often beside the VinFasts. Built from published sizes and nine photographs with solved cameras: a silver and a white car in streets of Vietnam, three others elsewhere, all with the same body.
No bought or downloaded model: none under an open licence could be found and opened. [photographs.json](photographs.json) lists the pictures. They are in no repository and no build.

| File | What |
| --- | --- |
| `measure/marks.py` | Corners clicked in the photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py` | Seams, edges and outlines clicked roughly, pulled onto the real edge and solved in space: `measured/traces.json`, `lines.json` |
| `shape.py` | The large surfaces, by `tools/vehicles/relief.py`: hull all round with the tailgate, the rear bumper, bonnet, windscreen, roof with its spoiler |
| `body.py`, then `trim.py` | Panels, glass, lamps, grille. Then arches, mirrors, the maker's sign, the name, wipers, wheels, underside |
| `export.py`, `measure/look.py`, `specs.json`, `build.sh` | As for the [Limo Green](../vinfast_limo) |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/hyundai_grand_i10/build.sh ~/i10-build
```

| | Published | Built | Difference |
| --- | --- | --- | --- |
| Length | 3.765 m | 3.749 m | -16 mm |
| Width without mirrors | 1.660 m | 1.658 m | -2 mm |
| Height | 1.520 m | 1.518 m, the aerial's rod not counted | -2 mm |
| Wheelbase | 2.425 m | 2.425 m, set | 0 |
| Track | 1.479 and 1.493 m | 1.478 and 1.489 m | -1 and -4 mm |
| Tyres | 165/65 R14 | the same | |

## How true it is

- Marks: median miss 1.4 to 3.8 mm in the nine photographs. Lines: mostly 1 to 5 mm, the sill's lower edge up to 10 mm.
- The hull passes its points by 2.4 mm in the median. It could follow them closer, but then doors and tail mirror what each one is off by. Seen in the photographs, 129 traced seams miss by 1.8 mm in the median and by 6 mm in the worst tenth; before the hull was made stiffer it was 1.7 and 5.4.
- **The bonnet's crown** is known from one outline and good to a centimetre or two; the ridge from the pillar to the lamp is known in place, not in height.
- **The roof's middle behind the aerial and the spoiler** are seen very flat. The spoiler's edge is laid on an even bow whose middle the side view and the brake lamp's place put at 1.45 m behind the car's middle, to 2 or 3 cm; the roof falls evenly to it, and the seam before it is laid straight across.
- **The rear bumper** is one smooth skin held by few lines: its upper and lower edge, its seam, the arch and the outline for its widest line. The plate's recess and the scoops round the reflectors have their place from the photographs and their depth, 15 and 10 mm, by eye. Bumper and spoiler are drawn evenly and kept out of the thinning (`held` in `tools/vehicles/pack.py`), which broke the light on them into streaks.
- **By eye:** depth of lamps, handles and recesses, the door's crease and hollow (their places are measured), all colours. The names of the colours are those of Indian dealers' lists; whether Vietnam's were called the same is not checked.
- **The sign** is drawn after the photographs, the name on the tailgate in even strokes.
- **Invented:** underside, wheel wells, what is behind the glass.
- Width over the mirrors is not published; the model's is by eye.
