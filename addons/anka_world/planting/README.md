# planting

Hundreds to tens of thousands of trees, palms, shrubs and hedges that `tools/planting` has grown, and blades of lawn at the feet. Metres, Y up.
For plants that are known by place and kind, such as street trees. `vegetation/` is for wild ground read from a map of cover.

| File | Is |
| --- | --- |
| `grove.gd` | Every plant in one of three forms by distance: leaf by leaf, a tenth of that, two panes. Forms trade places pixel by pixel |
| `leaf.gdshader`, `stem.gdshader`, `far.gdshader` | Their looks. `far_air.gdshader` is the last with its own air, for `thicket.gd`: whatever writes FOG loses the haze of its surroundings. `sway.gdshaderinc` holds the wind and the change of form that all share |
| `thicket.gd` | The same plants by the hundred thousand, such as the scrub on a hillside. They grow round the eye on other threads, each with its own height, breadth and tone. `open()` again begins anew, and the new materials want light and air again |
| `growth.gd` | Tells `thicket.gd` what `tools/landscape/growth.py` found in a survey, birds where they can sit (`perches`), the wind how many leaves are near (`leafy`), which picture shows the ground under trees (`below`), and where ferns and their like stand below them (`under`), if the plan of the tool asked for any |
| `lawn.gd`, `lawn.gdshader`, `turf.gdshader` | A grid of tufts that travels with the eye, wherever a map from above says lawn or weeds. With `"turf": FOLDER`, made by `tools/planting/turf.py`, they are photographs of scanned blades, 3 to 5 cm high, thin over the closed picture of the ground, in its mean colour, a few longer ones at kerbs, for three quarters of the triangles. Give `low` and `high` as the row of the ground has them. Patches one sees from afar are the ground's own (`patches`) |

```gdscript
var grove := Grove.new()
add_child(grove)
grove.open("res://assets/plants")                         # what tools/planting wrote
grove.bark("bark_palm", scan, 1.0, 0.11)                  # a packed scan, its height in metres, metres between leaf scars
grove.plant("royal", rows)                                # x, y, z, turn, size: five floats a plant
grove.finish()
grove.update(camera.position)                             # every frame
```

**On a slope** a tree stands upright, but a bush or a fern lies along the ground: its rows and panes are sheared, so that its stems stay upright and its lower side touches the soil. Up and down the slope it also gets narrower
on the map, by the fourth root of 1 + the climb squared, or its leaves would be drawn out like threads. `growth.gd` says how the ground climbs under each (`slopes()`), over the breadth of the plant and to 1.8 at most. Another source of rows may do so as well, or not.

One plant of the far form is four triangles, and it turns to whatever looks at it: the eye, or the sun in the shadow pass. So the shade of a whole
avenue costs little. A hedge (`far` below zero in `planting.json`) keeps its plain body instead.

`grove.light(rig.sky_light() + rig.sun_light() * 0.3)` after each change of the light lets some of it through the leaves, so that a crown seen from below is green and not black. Without it crowns are as dark
as they were. The share is chosen by eye, not measured under a tree.

**Cost.** Ocean Park in Hanoi has 24,900 trees, palms and shrubs of six kinds and 10,700 metres of hedge. In its streets 11 to 38 plants stand near and 150 to 500 a street away:
0.2 to 0.5 million triangles, sorted again in under a millisecond whenever the eye has moved by `step`. Setting all of them takes a third of a second. Near plants throw the shade of the
simpler form. Triangles and draws were counted there, not frame times.

On an Apple M2 at 1280 x 720 with 4x multisampling and SMAA, open country at Point Sur (3,400 bushes within 80 m, 83,000 in sight) took 16.9 ms a frame from inside a car, and 10.5 without the bushes. The number of triangles hardly
mattered. Half of it was one line: `ALPHA_ANTIALIASING_EDGE` makes Godot draw leaves with the transparent things. Without it, and with `"shade": 50.0`, the frame takes 13.7 ms. Among cypresses it fell from 13.1 to 11.3.
In still pictures nobody could tell, and between frames that move by 3 cm the leaves flicker no more than before (7.0 against 7.2 of 255, trees 4.8 against 4.8). **So a game needs SMAA or the like over the whole picture**: the
edges of leaves are no longer smoothed by the leaves themselves.

In a wood the shade is the price. Between tall redwoods in Big Sur a frame took 38 ms and 11 without any shade. A map of 4096 for the sun is painted over by every bough on the way to it, and with
`lights_and_shadows/directional_shadow/size=2048` the same frame takes 17, and 15.6 with `near` at 24 m. The spots of light on the road become a little softer. Fewer triangles in the shade, by letting the pictures of far trees throw it, saved 0.3 ms
more and was not kept: from 40 m on it turned spots of light into patches. Godot goes to the next power of two, so 3072 is 4096.

Ferns below those trees, up to one on a square metre and drawn for 80 m, cost 0.4 to 0.6 ms there, with a scanned litter on the ground (69 near, 410 farther, 171,000 triangles).

`shade` is how far plants throw shade, for `thicket.gd`. Bushes need 50 m. It ends at `mid` at the latest, and nothing beyond throws any, `far_shadows` or not. Trees need it as far as they are drawn, which is what happens without the setting.

**Limits.** Level ground for the lawn. Nobody pushes a branch aside. The wind is one clock, `anka_cloud_clock` of `lighting/`, and `breeze` is a setting, not the
weather. Between 27 and 34 m two forms share the pixels, which shows as grain in a still picture without anti-aliasing over time.

Checked by `tests/planting.py` and `tests/anka_planting.gd` on invented leaves. Never compared with a filmed tree in wind.
