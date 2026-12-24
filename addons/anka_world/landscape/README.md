# landscape

- `land.gd`: ground from a grid of heights, drawn to the horizon in pieces that other threads make, and walked on. Cells that somebody else draws, such as roads, stay open.
- `heights.gd`: the heights alone, `land.heights`. Whoever asks on another thread asks these, since they outlast the land.
- `ground.gd`, `ground.gdshader`: its surface. The colour comes from an aerial photograph, the grain near the eye from four scans that change with slope and green. `scrub` lets domes stand in for bushes too far off to be drawn.

[tools/landscape](../../../tools/landscape/README.md) says how to make the files, in order, and shows the whole in use. Checked by `tests/country.py` and `tests/anka_country.gd`.
