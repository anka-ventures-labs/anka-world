# A VinFast Limo Green (Vietnam, on sale since 2025)

The seven-seat electric car of Hanoi's taxis. Built from published sizes and nine photographs with solved cameras, ten more looked at. No bought or downloaded model.
[photographs.json](photographs.json) lists them. They are in no repository and no build. Two show the same body as VF MPV 7, with other wheels, grille and name: only its shape was read there.

| File | What |
| --- | --- |
| `measure/marks.py` | Corners clicked in the photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py`, `firm.py` | Seams, edges and outlines clicked roughly, pulled onto the real edge and solved in space: `measured/traces.json`, `lines.json`. `firm.py` draws again, on simple surfaces, the lines whose depth the photographs do not hold |
| `shape.py` | The large surfaces, by `tools/vehicles/relief.py`: hull all round, bonnet, windscreen, roof, tailgate glass. Folds in the doors and over the wheels are pressed in |
| `body.py`, then `trim.py` | Panels, glass, light bars and lamps. Then cladding, bumpers, mirrors, wheels, underside, the name, and the taxi's shapes |
| `export.py` | Traced shade, thinning, the files, and `recipe.json` |
| `measure/look.py`, `miss.py` | A picture through a photograph's camera beside it in a second, without an engine. Millimetres off the measured lines |
| `specs.json` | What is published, and where |
| `build.sh` | All of it in a folder of your choice, and the light copy for traffic |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_limo/build.sh ~/limo-build
```

`measure/` needs the photographs as PNG in the folder `PHOTOS`, named as in `photographs.json`. The build does not.
The cyan taxi is made by [vinfast_limo_taxi](../vinfast_limo_taxi) after every new build.

| | Published | Built |
| --- | --- | --- |
| Length | 4.740 m | 4.75 m |
| Width without mirrors | 1.872 m | 1.88 m, 1.90 over the wheel arches |
| Height | 1.728 m | 1.71 m with the aerial |
| Wheelbase | 2.840 m | 2.840 m, set |
| Tyres | 235/55 R18 | the same |

## How true it is

- Marks: median miss 2 to 5 mm in each photograph. Seams and edges mostly 1 to 3 mm in the median, the surfaces 3 mm off them in the median and 14 mm in the worst twentieth. That was 2 and 12 while the hull went through every line, and mirrored what each was off. Seen in the photographs, the 127 traced seams miss by 1.8 mm in the median instead of 1.5.
- **Weak:** the windscreen's upper corner (6 cm off one line there), the ends of nose and tail to about 2 cm, the middle of the roof, which nobody photographed.
- **By eye:** how high the folds stand (where they run is measured), depth of lamps, grille, scoop and vent, ribs in the wheel. The five blades were traced in a photograph turned square to the wheel.
- **Colours:** Solar Ruby, Infinity Blanc, Jet Black and Summer Yellow have pigments measured on this maker's other cars. The silver is by eye.
- **Invented:** underside, wheel wells, what is behind the glass. The name on the tailgate is in plain strokes, not in the maker's letters.
