# interior

For cabins and rooms lit only through glass.

- `windows.gdshaderinc`: give the corners and transmission of up to a few panes. `anka_window_light()` returns how much of the sky a surface receives through them, by their true solid angle, and from which way, and `anka_window_ray()` what a mirror ray or the sun sees through them. Without it a polished surface in a car mirrors the open sky, as if there were no roof, and looks like plastic.
- `grain.gd`: the pebble of moulded trim as a normal map.

Panes are flat quads and what lies outside is one sky colour and one sun. Light that bounces between seats is not modelled; the caller adds a fill.
