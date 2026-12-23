# measuring

What a finger points at in a model, a tape between two points, and whether a piece of furniture would fit. For homes, shops and yards
built elsewhere. It has no buttons and no words: a host shows its own.

```gdscript
const Surfaces := preload("res://addons/anka_world/measuring/surfaces.gd")
const Tape := preload("res://addons/anka_world/measuring/tape.gd")
const Fit := preload("res://addons/anka_world/measuring/fit.gd")
const Marks := preload("res://addons/anka_world/measuring/marks.gd")

surfaces.setup(model, index, "res://surfaces.bin")       # both from tools/measuring
surfaces.floor_height = func(p): return 0.0              # NAN beside the floor
model.add_child(marks)
tape.surfaces = surfaces

func _on_tap(pixel):
	var hit := surfaces.at_pixel(camera, pixel)          # position, normal, distance, owner, node, glass, soft, floor
	if hit.is_empty() or hit.glass or hit.soft: return
	var line := tape.add(hit)                            # empty after the first point
	if line: marks.tape(tape.ends(line)[0], tape.ends(line)[1], "%.2f m" % tape.length(line))

func _on_choose_bed(spot):
	var bed := {"size": [1.6, 2.0], "height": 0.55, "clearance": 0.6, "access": ["left", "right"]}
	var at := fit.settle(bed, spot)
	marks.piece(at, Fit.half(bed, 0), bed.height, fit.judge(bed, at))    # state "fits", "tight" or "no", and why
```

Metres, Y up. All numbers are in the space of `model`, which may be turned and stand anywhere.

## The surfaces

```python
from tools.measuring import pack        # from the root of this repository. Needs numpy

data, index = pack([(node, owner, is_glass, triangles), ...])     # triangles (n, 3, 3) in the space of the drawn node
```

Write `data` to a file that the player can read and keep `index` as JSON. `node` is the name of the node in the model: where it stands, and
whether it is shown, is asked at every ray, so a door is measured where it is now. `owner` names the thing for the host.

Flat rectangles are drawn again with as few triangles as possible and other large flat faces are kept, both within 0.1 mm. Everything else
snaps to 16 mm. This happens in the space of the node: one that is scaled up by 2 becomes twice as coarse.

## Files

| File | Does |
| --- | --- |
| `surfaces.gd` | The first surface along a ray or under a pixel. `unseen` skips nodes, `soft` adds boxes for cloth that a shader moves |
| `tape.gd` | Two points become a line. Within 3 cm it takes the corner of two faces, within 3 cm and 3 degrees the straight line. `snap` switches both off, also afterwards |
| `fit.gd` | `settle()` and `judge()` a piece among `things`, `doors`, `panels` and `floors` |
| `marks.gd` | Draws both, on a visual layer of its own |

## When a piece fits

1. It has room: nothing stands in it or hangs into it, and the whole piece is on one level of the floor.
2. No door comes within 1 cm of it and no sliding panel touches it, anywhere on their way.
3. In front of one side in `access`, `clearance` metres of floor are free up to 1.9 m.
4. Somebody can walk from `entrance` to the middle of that side, round the piece and over low steps, with every door open.

`"no"` breaks 1 or 2, with the reason `"floor"`, `"headroom"`, `"taken"` or `"door"` and the thing in `by`. `"tight"` breaks 3 or 4.
Call `changed()` after changing floors or things.

## Costs and limits

- A home of 217,000 triangles becomes 89,000, 3.2 MB before compression. A chunk is read when a ray first meets its box: 10 ms
  for the largest and 50 ms for all of them together on an idle M2, three times that on a busy one.
- A piece turns by quarters only. Things and doors may stand at any angle.
- Chunks are named by node, so a node's name must be unique within the model.
- Things are boxes. A round table takes the corners too.
- The walk to the entrance uses 5 cm cells. A gap that is just wide enough may count as closed.
- A tape between curved things is as good as the 16 mm grid.
- A tape finds corners with a face that stands within 6 degrees of upright on the first one, not the foot of a ramp.

`tests/measuring.py` checks the surfaces ray by ray against the triangles they came from and judges furniture from points 2 cm apart, written
apart from `fit.gd`. `tests/anka_measuring.gd` compares the player with those answers in a room and in a yard that is turned, moved and nested.

## Provenance

Written for Mirasa's homes in December 2026. New here: models that are turned, moved or nested, things and walls at any angle, several levels,
panels that slide at an angle, and flat faces that keep their place whatever their direction.
