# paving

The level ground of a town from one shader and a table: asphalt, pavers, kerbs, lawn, soil, sand and road paint, each a scan packed by `tools/scan_pack.py` in the
colour of the real one. Laid by place in the world, so sections of a town meet without a seam.

```gdscript
paving.open("res://assets/scans", rows, {"land": map, "near_": map, "town": Vector4(x, z, width, depth), "town_near": ...})
town.materials["road"] = paving.material("road")
town.materials["line_centre"] = paving.material("road", Color("c79e33"), 0.7)    # paint, seven tenths of it left
town.materials["ground"] = paving.material("")                                   # the land map says which row, spot by spot
```

A row: `scan`, `metres` it covers, `low` and `high` (sRGB of its dark and light spots), and if wanted `rough` [dark, light], `contrast`, `relief`, `patches` (how much
stretches of some metres differ), `drift` {"tint": [1.5, 1.05, 0.95], "metres": 11}: how much more red, green and blue the yellowest stretches of a lawn give back than the greenest, `joint` [length, width, gap, shift of each course], `stone` [colour of the gap against the stone, difference between stones], `street`, `bands` [[from, to, colour, how much], ...]: pavers of another colour along the road, metres from its edge, four in a table.

Ground that has been in use, all of it off unless a row says so:

| Word | Means |
| --- | --- |
| `second` | `{scan, metres, share, depth}`: another scan, such as cracked asphalt, trades places with the first over `share` of the ground, its cracks `depth` darker. With pavers it shows on the `broken` share of them |
| `wide` | how strongly the scan of many metres shows that `open()` gets as its fourth word, `{"scan": "asphalt_wide", "metres": 30}`: tyre marks, seams, old repairs |
| `grain` | how strongly the scan's own light and dark show, 1 for all of it. Without the word a row mixes from `low` to `high` along a line, which leaves a third of a scan's grain (2 m from the eye 4 in place of 10, where photographs of streets have 5 to 13). The mean of `low` and `high` stays the mean of the ground, and two copies of a scan trade places in a sharper line |
| `pressed` | `[squares across a paver, width of the groove in metres, how much darker, share of pavers that have them]`: the small squares that keep feet from slipping |
| `tracks`, `dirt` | how dark tyres have made their two lines (0.12 unless set), and dirt along the kerb, gum and stains on pavements |
| map `mend` with `town_mend` | trenches and patches that were filled: metres into each and its number, by `tools/finish` |
| `pools` in the maps, true | puddles in low places and along the kerb by `weather/`: give `materials()` to `wet.adopt()` |
| `kerbside` | `[metres, length, width]`: stones of another size within so many metres of the road, up to 6 |
| `over`, true | where the land map says this row it also covers `pavement` and `path`: a forecourt laid in one piece from the wall to the kerb |
| `lean`, true | the cheap way: one copy of each scan, no wide one, no rings in puddles |

`seams.gd` lays long cracks, open or sealed with tar, as ribbons from rows of x, y, z, width and kind. `tools/finish` works them out from the plan of the town (`cracks` in a pack).

`wear.gdshaderinc` holds the one rule for worn paint, which car parks (`streets/lot.gdshaderinc`) use as well.

- **No repeat shows:** two copies of a scan, turned against each other, trade places over a few metres, and patches of 7 and 31 m lie over them.
- **Pavers** are drawn, not scanned, so their size is the measured one. They follow the nearest street, whose bearing is green in the land map.
- **Streets** get two darker tracks a lane, a line of oil between them, and dust at the kerb, from the distances in the `near_` map: red metres to the
  middle of the lane × 100, green metres to the kerb × 40, blue metres to a wall × 32, one byte each.
- **255 in the land map** is a plot that is paved along kerbs and walls and lawn beyond (`split`).
- What is finer than a pixel becomes roughness or its mean, so nothing glitters in the distance.

**What the maps hold, and who may borrow them.** Pictures of one byte a channel, and the card keeps only as many channels as `laid.gdshader` reads today.

| Map | Red | Green | Blue |
| --- | --- | --- | --- |
| `land.bin`, a square metre each | row of the table, 255 for `split` | bearing of the nearest street, 255 for half a turn | nothing, and not on the card |
| `drifts.bin`, as `land.bin`, only if a place writes one | how much of its `drift` a lawn has there, 255 for all | nothing | nothing |
| `near.bin`, finer | metres to the middle of the lane × 100 | metres to the kerb × 40 | metres to a wall × 32 |
| `mend.bin`, finer | metres into a trench | its number | nothing, and not on the card |
| `lies.bin`, a square metre each | what lies there, one of `Paving.LIES` | | |

The first three belong to `laid.gdshader` and change with it. **A place borrows only `lies.bin`**, and by name: `finish.tell_lies(material)`, and in its shader `#include "res://addons/anka_world/paving/lies.gdshaderinc"` and
`if (anka_lies(at.xz) == ANKA_WATER) discard;`. In a script `Paving.lies(folder)` gives the texture. A town that was dressed before there was such a map says so with an error, and no lake is covered in silence.

**Limits.** Sixteen rows. All scans of one table have one size. Relief only on level ground. Wear follows rules, not photographs of this street. Tracks, dirt, cracks and
trenches lie by rules and dice, not where they are in the real street. One material for
each finish, or one for all with `together()`, which `../streets/town.gd` lays into one mesh: 5 pictures read a pixel, 9 on a street with everything on (counted in the shader). Without `pools` rain darkens and polishes everywhere alike.
