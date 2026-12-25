# What shops sell

```sh
mkdir CACHE && cp recipes/goods/polyhaven.json CACHE && python3 tools/polyhaven.py restore CACHE   # 500 MB of scans, pinned by hash
python3 recipes/goods/make.py CACHE                                                               # Blender's bpy, numpy, opencv. 27 pictures, a minute each
python3 recipes/goods/make.py CACHE pack                                                          # only write assets/goods/shops again from what is drawn
```

`things.json` says what lies on which shelf, stand and tray. A new kind of shop is a new entry in `shelves` and in `stands`, and a sign of the place then names it as its `trade`.

## Whole rooms

```sh
cp recipes/goods/polyhaven_rooms.json CACHE/polyhaven.json && python3 tools/polyhaven.py restore CACHE
python3 recipes/goods/rooms.py CACHE                     # 20 pictures, half a minute each
python3 recipes/goods/rooms.py CACHE cafe.near hang.duct  # only those, and pack all again
```

A café has no wall of shelves. `rooms.py` sets out scanned furniture and people of `assets/people` as a back wall with a counter and two rows before it, 4.8 m wide, and `fronts/` stands them one behind the other. A new kind is three functions, `KIND_back`, `KIND_near` and `KIND_mid`, and its name
in `KINDS`. `over_` pictures go on over 2.4 m, `hang_` ones hang from the ceiling, and what `lamp` puts there shines at night.

**Considered.** Poly Haven has panoramas of a café and a restaurant (`comfy_cafe`, `warm_restaurant`). One picture of a room does not shift as one goes by, and shows one café everywhere. The furniture of `tools/interior` is simpler than the scans and was not needed.
