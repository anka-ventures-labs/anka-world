# A Mazda CX-5 (KF, 2017 on)

For traffic: outside only, dark glass, 19 inch wheels. Built from published sizes and eight photographs with solved cameras. [photographs.json](photographs.json) lists them. They are in no
repository and no build. None was taken in Viet Nam.

Looked for first: free models on Sketchfab. The search index names several of the CX-5 under CC Attribution. The pages could not be opened from here, so neither licence, year nor maker could be
checked, and none was taken.

| File | What |
| --- | --- |
| `measure/marks.py` | Corners clicked in eight photographs. Cameras and corners solved together: `measured/cameras.json`, `points.json` |
| `measure/traces.py`, `lines.py`, `firm.py` | Seams, edges and outlines clicked roughly, pulled onto the real edge and solved in space: `measured/traces.json`, `lines.json`. `firm.py` draws again, on simple surfaces, the lines whose depth the photographs do not hold |
| `shape.py` | The large surfaces, by `tools/vehicles/relief.py`: hull all round, bonnet, windscreen, roof, rear window |
| `body.py`, then `trim.py` | Panels, glass, lamps, grille. Then cladding, handles, mirrors, wheels, underside |
| `export.py` | Traced shade, thinning, the files, and `recipe.json` |
| `measure/look.py`, `miss.py` | A picture through a photograph's camera beside it in a second, without an engine. Millimetres off the measured lines |
| `specs.json` | What is published, and where |
| `build.sh` | All of it in a folder of your choice, and the light copies for traffic |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/mazda_cx5/build.sh ~/cx5-build
```

`measure/` needs the photographs as PNG in the folder `PHOTOS`, named as in `photographs.json`. The build does not.

| | Published | Built |
| --- | --- | --- |
| Length | 4.550 m, another brochure says 4.590 | 4.608 m |
| Width without mirrors | 1.840 m | 1.85 m |
| Height | 1.680 m | 1.674 m |
| Wheelbase | 2.700 m | 2.700 m, set |
| Tyres | 225/55 R19 | the same, a little flat under the weight |

## How true it is

- Marks: median miss 0.5 to 3.6 mm in each photograph. The hull lies 2.7 mm off the measured lines in the middle and 13 mm at the worst tenth.
- **Too long by 6 cm**, about half of it at each end. No photograph looks square at nose or tail from far away, so how far they reach is the weakest number here.
- **Weak:** the seam between bonnet and wing. All cameras look along it, so its plan is the one with which three cars agree best. The door sills stand 4 cm, at worst 8, outside the place that was
  solved for them: there the lines were poor and the doors' own width was used. Beside the wipers a chink of a centimetre is open.
- **By eye:** the brows over the wheels, depth of lamps and grille, the net's pattern, the mirrors' shape, all colours, how far out the wheels stand.
- **Invented:** underside, wheel wells, what is behind the glass. The name is in plain strokes, not in the maker's letters.
- **Left out:** the rear wiper, parking sensors, the headlamp washers, and the edge that runs along the foot of the doors.
