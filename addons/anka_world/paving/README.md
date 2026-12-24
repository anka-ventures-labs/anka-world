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
stretches of some metres differ), `joint` [length, width, gap, shift of each course], `stone` [colour of the gap against the stone, difference between stones], `street`, `bands` [[from, to, colour, how much], ...]: pavers of another colour along the road, metres from its edge, four in a table.

- **No repeat shows:** two copies of a scan, turned against each other, trade places over a few metres, and patches of 7 and 31 m lie over them.
- **Pavers** are drawn, not scanned, so their size is the measured one. They follow the nearest street, whose bearing is green in the land map.
- **Streets** get two darker tracks a lane, a line of oil between them, and dust at the kerb, from the distances in the `near_` map: red metres to the
  middle of the lane × 100, green metres to the kerb × 40, blue metres to a wall × 32, one byte each.
- **255 in the land map** is a plot that is paved along kerbs and walls and lawn beyond (`split`).
- What is finer than a pixel becomes roughness or its mean, so nothing glitters in the distance.

**Limits.** Sixteen rows. All scans of one table have one size. Relief only on level ground. Wear follows rules, not photographs of this street. One material for
each finish, or one for all with `together()`, which `../streets/town.gd` lays into one mesh: a dozen texture reads a pixel, 17 on streets. `wet` darkens and polishes everywhere alike, without puddles.
