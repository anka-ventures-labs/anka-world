# What shops sell

```sh
mkdir CACHE && cp recipes/goods/polyhaven.json CACHE && python3 tools/polyhaven.py restore CACHE   # 500 MB of scans, pinned by hash
python3 recipes/goods/make.py CACHE                                                               # Blender's bpy, numpy, opencv. 27 pictures, a minute each
python3 recipes/goods/make.py CACHE pack                                                          # only write assets/goods/shops again from what is drawn
```

`things.json` says what lies on which shelf, stand and tray. A new kind of shop is a new entry in `shelves` and in `stands`, and a sign of the place then names it as its `trade`.
