# Beach sand

The relief of two real patches of sand, in metres, for dry beaches and dunes.

| File | What | Repeats every |
| --- | --- | --- |
| `trodden.webp.bin` | Sand that many people have walked over, with the ruts of a car. The ruts run along x | 15 m |
| `rippled.webp.bin` | Wind ripples that fork and die out. The wind blows along +x | 5 m |

```gdscript
relief.setup(Relief.scanned("res://assets/sand/beach", line))     # addons/anka_world/shore/sand_relief.gd
```

`line` is a `PackedVector2Array` of points along the beach on the ground plane. The ruts keep their distance from it. Say `1024` as a third argument for a light copy.

- Grey, lossless. 0.5 is the mean and the whole range is `range` metres in `sheet.json`.
- **Measured:** the shapes, by photogrammetry, and their depth. Poly Haven's height pictures say no metres. The normals of the same scans do, and the two agree by 0.997 and 0.995 of 1.
- **Not measured:** the ripples came from a patch of 30 m whose waves were larger than those on a beach. They are drawn six times smaller, and 0.65 times as steep as they were found.
  Swells of more than 3 m (6 m for the ripples, before they were made smaller) are taken out, since a place's own ground has them.
- No colour comes with it: a beach has its own.
- Made by [recipes/sand/beach](../../../recipes/sand/beach/README.md).
