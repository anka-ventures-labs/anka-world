# Plants of a tropical street, out of scans

Nineteen kinds, first made for Vinhomes Ocean Park in Hanoi, for [assets/plants/street](../../../assets/plants/street). Thirteen wear scans from [Poly Haven](https://polyhaven.com), CC0 1.0, pinned with makers in [polyhaven.json](polyhaven.json).

```sh
mkdir -p SCANS && cp recipes/plants/street/polyhaven.json SCANS && python3 tools/polyhaven.py restore SCANS          # 600 MB
python3 -m tools.planting.grow recipes/plants/street/plants.json SCANS OUT
python3 -m tools.planting.turf recipes/plants/street/turf.json SCANS OUT
```

The palms are grown from [ambientCG](https://ambientcg.com)'s Foliage006 and the flowers from its LeafSet024 (CC0, 1K-JPG), the bark of the trees is its Bark007 (2K-JPG), each unpacked in `SCANS` under its own name. The palms wear two scans of palm bark, whose rings are as uneven as they grew.

It took eight minutes on four processors that others used as well. Two scans grow at a time, for each may take 2 GB.

The licence is Poly Haven's for its whole library. The page of each scan could not be opened from the machine that did this, only the API and the files.
