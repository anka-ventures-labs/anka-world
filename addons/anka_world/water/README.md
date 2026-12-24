# water

- `surface.gdshaderinc`: averages the ripples a pixel cannot show, so distant water is neither gravel nor streaks. Cox and Munk slopes, Bruneton mean Fresnel. Needs the wind speed and the pixel's width on the water.
- `sea.gd`, `sea.gdshader`: the sea of an open coast over a surveyed bed: swell that slows and breaks where it gets shallow, colour from depth, foam where the aerial photograph has it, out to the horizon. `keep_to(low, high)` keeps it to a part of the water, where another sea with its own bed goes on. Beyond its survey it is deep after 100 m, and land there is for others to draw: `tests/anka_sea_views.gd` looks at that on a GPU.
- `float.gd`: rides a hull on the same wave formula the shader draws. One object per hull; call `ride()` every frame.
- `vessels.gdshaderinc`: lets the water mirror a few boats without a second render.
