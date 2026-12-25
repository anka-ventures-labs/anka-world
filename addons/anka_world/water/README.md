# water

- `surface.gdshaderinc`: averages the ripples a pixel cannot show, so distant water is neither gravel nor streaks. Cox and Munk slopes, Bruneton mean Fresnel. Needs the wind speed and the pixel's width on the water.
- `sea.gd`, `sea.gdshader`: the sea of an open coast over a surveyed bed: swell that slows and breaks where it gets shallow, colour from depth, foam where the aerial photograph has it, out to the horizon. `keep_to(low, high)` keeps it to a part of the water, where another sea with its own bed goes on. Beyond its survey it is deep after 100 m, and land there is for others to draw: `tests/anka_sea_views.gd` looks at that on a GPU.
  With `bend(late, frame)` its crests turn towards the shore, close up and go round rocks, as [`tools/landscape/swell.py`](../../../tools/landscape/README.md) reckoned it from the bed; `Sea.bent(folder)` reads that. Each crest breaks at once and its foam thins out behind it. Without `bend` the waves run straight, and along a coast that they meet aslant they break in stripes.
- `fall.gd`, `fall.gdshader`, `fall_foot.gdshader`: water that falls over an edge, from `tools/landscape/falls.py`. See below.
- `float.gd`: rides a hull on the same wave formula the shader draws. One object per hull; call `ride()` every frame.
- `vessels.gdshaderinc`: lets the water mirror a few boats without a second render.

## A waterfall

[`tools/landscape/falls.py`](../../../tools/landscape/README.md) reckons the way of the water from where a survey has its edge and its foot: free fall, sliding on the drawn rock where that is in the way, and how dense its drops
look from how much water there is, how broad it is and how fast. `fall.gd` draws that in two draws, a strip that turns to the eye and the ring with the sheet that runs off. No particles.

```gdscript
var fall := Fall.new(); add_child(fall)
fall.setup(row, land)                      # a row of "falls". onward/stretch.gd does it for a falls.json in its folder
for mat in fall.materials: rig.bind(mat)
fall.show_at(dt)                           # every frame
sound.setup(bank, coast); sound.along(falls); sound.sync(dt, ear, loss)      # audio/fall_sound.gd
```

The pattern in the water is drawn over the moment at which each part left the edge, so it falls and stretches as water does and nobody sets a speed. What is a fact and what is not: heights, breadth and time are measured or
follow from them, the flow is mostly a guess that somebody has to make so that the density is that of a photograph, and strands, foam and rings are invented after photographs and a film of McWay Falls in California.
Tried on that one, 24 m high and half a metre wide. A broad curtain is in the tests, and nobody has yet laid one beside a photograph. Spray that drifts, a wet wall behind it and ice are missing.
