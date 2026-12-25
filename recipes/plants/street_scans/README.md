# Plants of a tropical street, out of scans

Eighteen kinds for `tools/planting`, first made for Vinhomes Ocean Park in Hanoi. Their scans come from [Poly Haven](https://polyhaven.com), CC0 1.0, pinned with makers in [polyhaven.json](polyhaven.json).

```sh
mkdir -p SCANS && cp recipes/plants/street_scans/polyhaven.json SCANS && python3 tools/polyhaven.py restore SCANS          # 600 MB
python3 -m tools.planting.grow recipes/plants/street_scans/plants.json SCANS OUT
python3 -m tools.planting.turf recipes/plants/street_scans/turf.json SCANS OUT
```

`fan_low` is grown from [ambientCG](https://ambientcg.com)'s Foliage006 (CC0), unpacked as `SCANS/Foliage006`.

No scan is of the species that stands in Hanoi. What each stands for, and where its height, breadth and colour come from, is in `species` and `from` of [plants.json](plants.json).
