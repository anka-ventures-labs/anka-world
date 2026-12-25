# landscape

- `land.gd`: ground from a grid of heights, drawn to the horizon in pieces that other threads make, and walked on. Cells that somebody else draws, such as roads, stay open.
- `heights.gd`: the heights alone, `land.heights`. Whoever asks on another thread asks these, since they outlast the land.
- `ground.gd`, `ground.gdshader`: its surface. The colour comes from an aerial photograph, the grain near the eye from four scans that change with slope and green. `scrub` lets domes stand in for bushes too far off to be drawn.
  `below()` gives it `floor.webp` of `tools/landscape/growth.py`: under trees that are drawn, the ground has the colour of the open ground around and not that of their crowns.
  A fifth scan, `litter`, lies there: needles, dead leaves, twigs. Its colour comes from `floor.webp`, where every kind of tree may have its own (`litter` in the plan of the tool). It never shows its tiles, as from place to place another part of the scan lies there. Without it nothing changes.

Along a road of many stretches `own` keeps a land to its part, hills give way to the finer ground that is there (`gives_way`), and [onward](../onward/README.md) sees to both.

[tools/landscape](../../../tools/landscape/README.md) says how to make the files, in order, and shows the whole in use. Checked by `tests/country.py` and `tests/anka_country.gd`.
