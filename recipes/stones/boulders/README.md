# Boulders

```sh
mkdir -p SCANS && cp recipes/stones/boulders/polyhaven.json SCANS/
python3 tools/polyhaven.py restore SCANS
python3 tools/scan_model.py SCANS assets/stones/boulders \
    boulder_01 namaqualand_boulder_03 namaqualand_boulder_04 namaqualand_boulder_05 namaqualand_boulder_06
```

Ten seconds without the download of 60 MB. Looked at and left out: `namaqualand_boulder_02` (several stones in one mesh), `coast_rocks_01` to `03` (stretches of 20 to 60 m
that cannot be fitted to a measured place), `coast_rocks_05` and the `coast_land_rocks` (stones with their ground).

The shading picture of `namaqualand_boulder_05` is laid out for other islands than its colour, so that a third of the stone came out black in full sun. `scan_model.py` notices and
leaves it out.

`boulder_01` has separate corners along every edge. Thinning cannot take an open edge away, so it stayed at 66,000 triangles until `scan_model.py` joined them.
