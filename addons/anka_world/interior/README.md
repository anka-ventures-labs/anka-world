# interior

For cabins and rooms lit only through glass.

- `windows.gdshaderinc`: give the corners and transmission of up to eight panes with `windows.gd`, whose `glaze()` also works out what every pixel would otherwise repeat. `anka_window_light()` returns how much of the sky a surface receives through them, by their true solid angle, and from which way, `anka_window_pair()` the same for a surface and the relief on it at the price of one, and `anka_window_ray()` what a mirror ray or the sun sees through them. Without it a polished surface in a car mirrors the open sky, as if there were no roof, and looks like plastic.
- `grain.gd`: the pebble of moulded trim as a normal map.

Panes are flat quads and what lies outside is one sky colour and one sun. Light that bounces between seats is not modelled; the caller adds a fill.

For rooms that [tools/interior](../../../tools/interior/README.md) made from numbers:

- `furnished.gd` opens `NAME.json` and the GLB beside it, imported or fresh from the tool. `data` and `blocks` go to `handling.gd`, `floors`, `blocks` and `data.grid` to `walking`, and `light(sky, lamps)` sets the baked light.
- `baked.gdshader` is what the finishes then wear: colour, picture and baked light, without gloss or relief.

`tests/anka_interior.gd` uses two such places without a screen, `tests/anka_interior_views.gd` takes pictures of one.
