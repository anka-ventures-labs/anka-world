# A VinFast VF e34 (Vietnam, 2021 on; also sold as Nerio Green)

Built from VinFast's own drawings and six photographs with solved cameras. No bought or downloaded model. [photographs.json](photographs.json) lists
them. They are in no repository and no build.

| File | What |
| --- | --- |
| `measure/marks_cad.py`, `marks_photo.py`, `ba.py` | Corners read in the drawings and photographs, and all cameras solved with them: `measured/cameras.json`, `points.json` |
| `measure/lines_seen.py`, `space.py` | Seams, edges and lamp outlines as they were traced, then solved in space: `measured/lines.json` |
| `relief.py`, `shape.py` | The large surfaces: a fine grid of heights, stiff except along named folds, drawn onto lines, points and outlines |
| `body.py`, `export.py` | Panels, lamps, glass, trim, wheels; traced shade, thinning, the files |
| `measure/outline.py`, `see.py`, `lookat.py` | Outline against the drawings in millimetres, a quick picture without an engine, the engine's picture beside a photograph |
| `build.sh` | All of it in a folder of your choice: the private car, and Hanoi's taxi, which builds on it and holds only what differs |

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_vfe34/build.sh ~/vfe34-build
```

`measure/` needs the pictures, and `crop.py` and `shot.py` hold the folder they lay in. The build needs none.

## Where its size comes from

| | Published | Used |
| --- | --- | --- |
| Length | 4,300 mm | set |
| Wheelbase | 2,611 mm (one shop site says 2,160, a slip) | 2,610.8, set |
| Width without mirrors | 1,768 or 1,793 mm, sources differ | came out of the cameras |
| Height | 1,613 mm | came out of the cameras |
| Tyres | 215/45 R18 in Vietnam, 215/55 R18 on Indonesian sites | 215/45 R18, read on the tyre in two photographs |

The published figures were read in search extracts of oto.com.vn, bonbanh.com, xe.chotot.com and zigwheels.co.id, whose pages could not be opened. The
drawings are in VinFast's first responders' guide of December 2023, https://static-cms-prod.vinfastauto.com/VFe34_FRG_VI_1703302928.pdf.
