# Dressing a town

```sh
python3 -m tools.finish.dress TOWN OUT [PACK | "by latitude"] [OVER.json]      # numpy, scipy, opencv, shapely, mapbox_earcut
python3 -m tools.finish.views TOWN VIEWS.json                                  # street views by rule: wheel, pavement, front, kerb, narrow street
```

`tools/streets/build.py` calls it by itself for a place whose `data/place.json` names a finish. [finish](../../addons/anka_world/finish/README.md) says what a pack is.

| File | Holds |
| --- | --- |
| `finish.json` | The pack with the place's own values laid over it, and a report |
| `land.bin`, `near.bin` | Kind of plain ground and bearing of the nearest street. Metres to the lane, the kerb and the wall |
| `lies.bin` | What lies on each square metre, by the numbers of `FINISH` in `land.py`: road, pavement, grass, water, house and so on. For places: `finish.tell_lies()` |
| `mend.bin` | Metres into the nearest filled trench or patch, and its number. Edges are straight to a centimetre or two though the squares are 25 cm |
| `sky.bin` | Share of the sky over every spot, height of what stands there, height of the ground: 16 directions, 50 m |
| `plants.bin`, `things.json`, `paths.json` | Trees and shrubs, furniture, lines to walk along |
| `fronts/` | Records of `tools/fronts` |
| `grounds.json`, `grounds.bin` | Edges, gates, names and courts of schools and the like: [tools/grounds](../grounds/README.md). Only in a town that has some |

The same town and the same words give the same bytes. `land.py` reads a built town as a picture from above, for tools of a place too.

**Considered.** Decals would need a draw for each trench. Cutting trenches out of the mesh costs triangles in every street. Overture knows shops by name, but names of real firms
do not belong in a stand-in, so signs come from a list.

**Limits.** 0.25 m squares up to 800 m, 0.5 m up to 2.2 km, 1 m beyond: there a trench of half a metre gets lost. Rows of trees do not know driveways. Overture's map has no tags for pavements,
so narrow lanes get none.
