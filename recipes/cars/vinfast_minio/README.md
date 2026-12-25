# A VinFast Minio Green (Vietnam, on sale since 2025)

A two-door electric car of 3.09 m, small taxi and first car. Built from published sizes and six photographs with solved cameras: one cyan taxi in a street of Hanoi, one black car on a show stand.
No bought or downloaded model. [photographs.json](photographs.json) lists them. They are in no repository and no build.

| File | What |
| --- | --- |
| `measure/marks.py` | Corners clicked in the photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py`, `firm.py` | Seams, edges and outlines clicked roughly, pulled onto the real edge and solved in space: `measured/traces.json`, `lines.json`. `firm.py` draws again, on simple surfaces, the lines whose depth the photographs do not hold |
| `measure/bow.py` | The nose as one bow, fitted to its outline in four photographs. Prints the numbers in `firm.py` |
| `shape.py` | The large surfaces, by `tools/vehicles/relief.py`: hull all round with the black tail, bonnet, windscreen, roof |
| `body.py`, then `trim.py` | Panels, glass, tail with its lamps. Then the front's black band, bumpers, sills, mirrors, wheels, underside, and the taxi's shapes |
| `export.py`, `measure/look.py`, `specs.json`, `build.sh` | As for the [Limo Green](../vinfast_limo) |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_minio/build.sh ~/minio-build
```

The cyan taxi is made by [vinfast_minio_taxi](../vinfast_minio_taxi) after every new build.

| | Published | Built |
| --- | --- | --- |
| Length | 3.090 m | 3.12 m, over the lower edges of the bumpers |
| Width without mirrors | 1.496 m | 1.55 m |
| Height | 1.625 m, others up to 1.663 m | 1.62 m with the aerial |
| Wheelbase | 2.065 m | 2.065 m, set |
| Tyres | 155/65 R13 | the same |

## How true it is

Fewer and worse photographs than for the other cars, and it shows.

- Side, windows, rear lamp and tail: seams and edges mostly 1 to 5 mm off in the photographs of the taxi. Marks: median miss 1 to 4 mm.
- The hull passes its points by 2.8 mm in the median. It could follow them closer, but then doors and tail mirror what each one is off by. Seen in the photographs, 52 traced seams miss by 2.6 mm in the median; before the hull was made stiffer it was 2.0. The worst tenth misses by 15 mm, as before.
- **The two side views of the show car do not agree with the rest** at the door's front seam (2.5 cm) and beside the bonnet (up to 9 cm). Why is not known. Both seams follow the taxi's photograph and the head-on one.
- **It is some 5 cm too wide** at the wheel arches and too long by as much. The front is seen whole in one photograph only, taken at 3 m: its depth is good to 2 or 3 cm.
- A ribbon hid part of the front bumper. The pattern of its slots was read off that photograph, brightened: columns on both sides and the rows below are seen, those behind the ribbon are filled in. Which parts of the nose are black on a coloured car comes from a poster.
- **By eye:** depth of lamps, handles and recesses, the hollow in the door (its place is measured). **Colours:** Jet Black compared with the show car, yellow from that poster, the others from this maker's other cars.
- **Invented:** underside, wheel wells, what is behind the glass. The name on the tail is in plain strokes, not in the maker's letters.
