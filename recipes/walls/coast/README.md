# Walls and roofs of a sunny coast

```sh
mkdir -p SCANS && cp recipes/walls/coast/polyhaven.json SCANS/
python3 tools/polyhaven.py restore SCANS
python3 recipes/walls/coast/make.py SCANS
```

A few seconds without the download. Looked at and left out: `wood_planks_grey` and `beige_wall_001` (no contrast left at arm's length), `wooden_garage_door` (its panels
repeat every two metres and are cut by the edge of a door).
