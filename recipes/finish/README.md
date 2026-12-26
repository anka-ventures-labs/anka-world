# What towns are dressed in

```sh
python3 recipes/finish/make.py CACHE [common | PACK ...]      # numpy, opencv. 250 MB of downloads, four minutes
```

`scans.json` names every scan with its address and the SHA-256 of what came, and `make.py` stops when a file is no longer that one. `plants/PACK.json` are the sheets for `tools/planting`. All scans are CC0, from Poly Haven and
ambientCG. The means of the wall scans that `fronts/` needs are written into `scans.json` by the same run: copy them into `packs/base.json` when a scan is changed.
