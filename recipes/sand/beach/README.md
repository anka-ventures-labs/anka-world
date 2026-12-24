# Beach sand

```sh
mkdir -p SCANS && cp recipes/sand/beach/polyhaven.json SCANS/
python3 tools/polyhaven.py restore SCANS          # or: get SCANS aerial_sand aerial_beach_01 --heights
python3 -m tools.measuring.relief SCANS/aerial_sand/aerial_sand_{disp,nor_gl}.png assets/sand/beach/trodden.webp.bin --size 15 --turn 90
python3 -m tools.measuring.relief SCANS/aerial_beach_01/aerial_beach_01_{disp,nor_gl}.png assets/sand/beach/rippled.webp.bin \
    --size 30 --across 1024 --upto 6 --turn 270 --shrink 6 --flatten 0.65
```

A quarter of a minute without the download of 47 MB, and the same bytes each time (numpy 2, Pillow 13). `sheet.json` is written by hand from what the tool prints.

Looked at and left out: `aerial_beach_02` (nearly smooth, with one deep hollow), `aerial_beach_03` (tractor tracks in long rows), `coast_sand_01` and `sand_01` (stony
earth), `red_sand` and `sand_03` (fine grain without footprints).
