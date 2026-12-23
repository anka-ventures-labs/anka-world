# Stones

Scanned stones laid where a place has them: a bank of boulders, single ones on a beach, rocks in the shallows, a scree, a field wall that fell down.

```gdscript
const Stones := preload("res://addons/anka_world/stones/stones.gd")

var stones := Stones.new()
add_child(stones)
stones.open("res://assets/stones/boulders")
stones.lay(rows, func(x, z): return ground_height(x, z), {"tones": [Color("6f6a5e"), Color("948d7d")], "tide": sea + 0.6})
for mat in stones.materials: field.bind(mat)      # stands them in the sky's light, see ../environment
stones.weather(rain)
```

A row is `[x, z, length, breadth, height, turn]`, in metres and radians, `height` being what stands out of the ground.
The ground is the one that is drawn, below the water too. Give the water's surface instead and the stones hang over the bed.
[tools/measuring/stones.py](../../../tools/measuring/README.md) measures rows from a public laser survey. The scan nearest in shape takes
that size, sinks its hidden share into the ground, leans with the slope and points the way the real one does. Nothing is scattered. The same rows give the
same place.

| `with` | Default | |
| --- | --- | --- |
| `tones` | three greys | What the place's stones look like. Read them off a photograph against something of known colour |
| `hue` | 0.4 | How much of the scan's own hue stays. Its grain always does |
| `buried` | 0.35 | The part of a stone's height that lies in the ground. A survey sees the rest only |
| `lean` | 1.0 | 0 stands them upright on a slope |
| `stretch` | 1.6 | No scan is drawn out further than this. One that would need more stays smaller |
| `tide`, `splash` | none, 0.5 m | World height up to which the sea keeps them dark and green, and over how far that fades |
| `above` | none | A stone that does not rise over this height is left out. Give it the height of the water |
| `cell`, `reach` | 14 m, 600 m | Metres that are drawn and thinned as one, and after which they are hidden |
| `detail` | 0.2 | How soon lighter copies are taken. 1 is the engine's own pace |

`laid` says where each went, as `[transform, scan, row]`, `solids` what stands in the way as `Vector4(x, z, radius, top)`, and `mesh(name)` gives a mesh to register as an occluder.

**Cost.** Lighter copies are made when a pack is read (about 60 ms for five scans). One draw per scan and cell. On an M2 Mac mini at 1280 by 720 a bank of 655 stones
costs 1.0 to 1.2 ms seen whole and 0.7 ms from the middle of it, shadows included. With cells of 40 m and the engine's own pace of thinning it was 5.6 and 3.5 ms for
the same picture.

**Limits.** Stones do not move. A bank is one layer of stones on its ground, so give it ground that has the bank's slope. Scans are open below: a stone that a wave or a player
can look under needs more of it `buried`. Fewer than five shapes in a heap show.
