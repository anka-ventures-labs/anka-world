# planting

Hundreds to tens of thousands of trees, palms, shrubs and hedges that `tools/planting` has grown, and blades of lawn at the feet. Metres, Y up.
For plants that are known by place and kind, such as street trees. `vegetation/` is for wild ground read from a map of cover.

| File | Is |
| --- | --- |
| `grove.gd` | Every plant in one of three forms by distance: leaf by leaf, a tenth of that, two panes. Forms trade places pixel by pixel |
| `leaf.gdshader`, `stem.gdshader`, `far.gdshader` | Their looks. `far_air.gdshader` is the last with its own air, for `thicket.gd`: whatever writes FOG loses the haze of its surroundings. `sway.gdshaderinc` holds the wind and the change of form that all share |
| `thicket.gd` | The same plants by the hundred thousand, such as the scrub on a hillside. They grow round the eye on other threads, each with its own height, breadth and tone. `open()` again begins anew, and the new materials want light and air again |
| `growth.gd` | Tells `thicket.gd` what `tools/landscape/growth.py` found in a survey, birds where they can sit (`perches`), and the wind how many leaves are near (`leafy`) |
| `lawn.gd`, `lawn.gdshader` | A grid of tufts that travels with the eye, wherever a map from above says lawn or weeds |

```gdscript
var grove := Grove.new()
add_child(grove)
grove.open("res://assets/plants")                         # what tools/planting wrote
grove.bark("bark_palm", scan, 1.0, 0.11)                  # a packed scan, its height in metres, metres between leaf scars
grove.plant("royal", rows)                                # x, y, z, turn, size: five floats a plant
grove.finish()
grove.update(camera.position)                             # every frame
```

One plant of the far form is four triangles, and it turns to whatever looks at it: the eye, or the sun in the shadow pass. So the shade of a whole
avenue costs little. A hedge (`far` below zero in `planting.json`) keeps its plain body instead.

`grove.light(rig.sky_light() + rig.sun_light() * 0.3)` after each change of the light lets some of it through the leaves, so that a crown seen from below is green and not black. Without it crowns are as dark
as they were. The share is chosen by eye, not measured under a tree.

**Cost.** Ocean Park in Hanoi has 24,900 trees, palms and shrubs of six kinds and 10,700 metres of hedge. In its streets 11 to 38 plants stand near and 150 to 500 a street away:
0.2 to 0.5 million triangles, sorted again in under a millisecond whenever the eye has moved by `step`. Setting all of them takes a third of a second. Near plants throw the shade of the
simpler form. Triangles and draws were counted, frame times on a real graphics card were not measured.

**Limits.** Level ground for the lawn. Nobody pushes a branch aside. The wind is one clock, `anka_cloud_clock` of `lighting/`, and `breeze` is a setting, not the
weather. Between 27 and 34 m two forms share the pixels, which shows as grain in a still picture without anti-aliasing over time.

Checked by `tests/planting.py` and `tests/anka_planting.gd` on invented leaves. Never compared with a filmed tree in wind.
