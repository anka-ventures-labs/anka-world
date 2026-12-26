# Shores from outlines

`shores(path, [(outline, kind, land)], kinds)` cuts every lake into a shelf that goes down from the land inside its outline and a surface that knows how far each spot is from the shore
and how deep it is there. Nothing outside the outline changes, so a town whose ground ends at the outline needs no second cut. `addons/anka_world/lagoon/` shows it. The module's own
text names the arguments, and `tests/planting.py` uses it on an invented bay with an island, its mirror image and a ditch.

A narrow ditch squeezes the shelf to fit. The water's edge lies a few steps inside the mapped line: 1 to 3 m with a flat beach. Needs numpy, shapely and mapbox_earcut.
