# measuring

What a finger points at in a model, a tape between two points, and whether a piece of furniture would fit. For homes, shops and yards
built elsewhere. It has no buttons and no words: a host shows its own.

```gdscript
extends Node

const Surfaces := preload("res://addons/anka_world/measuring/surfaces.gd")
const Tape := preload("res://addons/anka_world/measuring/tape.gd")
const Fit := preload("res://addons/anka_world/measuring/fit.gd")
const Marks := preload("res://addons/anka_world/measuring/marks.gd")
var surfaces := Surfaces.new()
var tape := Tape.new()
var fit := Fit.new()
var marks := Marks.new()

func start(model: Node3D, index: Dictionary, file: String) -> void:
	surfaces.setup(model, index, file)                   # the index and the bytes from tools/measuring
	surfaces.floor_height = fit.floor_height_at          # NAN beside the floor
	tape.surfaces = surfaces
	model.add_child(marks)
	fit.floors = [{"min_x": 0.0, "max_x": 4.0, "min_z": 0.0, "max_z": 3.0, "y": 0.0}]
	fit.things = [{"at": Vector3(2, 1.3, -0.05), "size": Vector3(4, 2.6, 0.1), "flush": true}]
	fit.ceiling = 2.7
	fit.entrance = Vector3(3.5, 0, 2.5)

func tap(camera: Camera3D, pixel: Vector2) -> void:
	var hit := surfaces.at_pixel(camera, pixel)          # position, normal, distance, owner, node, glass, soft, floor
	if hit.is_empty() or hit.glass or hit.soft: return
	var line := tape.add(hit)                            # empty after the first point
	if line: marks.tape(tape.ends(line)[0], tape.ends(line)[1], "%.2f m" % tape.length(line))

func choose(spot: Vector3) -> Dictionary:
	var bed := {"size": [1.6, 2.0], "height": 0.55, "clearance": 0.6, "access": ["left", "right"]}
	var at := fit.settle(bed, spot)
	var verdict := fit.judge(bed, at)                    # state "fits", "tight" or "no", and why
	marks.piece(at, Fit.half(bed, 0), bed.height, verdict)
	return verdict
```

Metres, Y up. All numbers are in the space of `model`, which may be turned and stand anywhere.

## The surfaces

```python
from tools.measuring import pack        # from the root of this repository. Needs numpy

data, index = pack([(node, owner, is_glass, triangles), ...])     # triangles (n, 3, 3) in the space of the drawn node
```

Write `data` to a file that the player can read and keep `index` as JSON. `node` is the name of the node in the model: where it stands, and
whether it is shown, is asked at every ray, so a door is measured where it is now. `owner` names the thing for the host.

Flat rectangles along the axes are drawn again with as few triangles as possible and other large flat faces are kept, both within 0.1 mm.
Everything else snaps to 16 mm, except where something thinner would vanish. This happens in the space of the node: one that is scaled up by 2 becomes twice as coarse.

## Files

| File | Does |
| --- | --- |
| `surfaces.gd` | The first surface along a ray or under a pixel. `unseen` skips nodes, `soft` adds boxes for cloth that a shader moves |
| `tape.gd` | Two points become a line. Within 3 cm it takes the foot of a face that stands on the one pointed at, or the corner of two (a gap of 4 mm between them is overlooked), within 3 cm and 3 degrees the straight line. `snap` switches both off, also afterwards |
| `fit.gd` | `settle()` and `judge()` a piece among `things`, `doors`, `panels` and `floors` |
| `marks.gd` | Draws both, on a visual layer of its own |

## When a piece fits

1. It has room: nothing stands in it or hangs into it, and the whole piece is on one level of the floor.
2. No door comes within 1 cm of it and no sliding panel touches it, anywhere on their way.
3. In front of one side in `access`, `clearance` metres of floor are free up to 1.9 m.
4. Somebody can walk from `entrance` to the middle of that side, round the piece and over low steps, under
   a ceiling of at least 1.9 m. Doors do not count for the way: people move them aside.

`"no"` breaks 1 or 2, with the reason `"floor"`, `"headroom"`, `"taken"` or `"door"` and the thing in `by`. `"tight"` breaks 3 or 4.
Call `changed()` after changing floors, things or the radius. The entrance may move freely; its height is that of the floor under it.

## Costs and limits

- A home of 217,000 triangles becomes 102,000, 3.7 MB before compression and 0.7 after. A chunk is read when a ray first meets its box: 10 ms
  for the largest and 50 ms for all of them together on an idle M2, three times that on a busy one.
- A piece turns by quarters only. Things and doors may stand at any angle.
- A bar thinner than about 2 cm that stands at an angle may become a flat ribbon. One ray in several hundred goes past it.
- Chunks are named by node, so a node's name must be unique within the model.
- Things are boxes. A round table takes the corners too.
- The walk to the entrance uses 5 cm cells. A gap that is just wide enough may count as closed, and a crack in the floor that is
  narrower than a cell does not count. At the edge of a floor only the middle of a body must be on it, as in `walking`.
- A tape between curved things is as good as the 16 mm grid.
- A tape finds corners with a face that stands within 6 degrees of upright on the first one: not the foot of a ramp, and not an outer edge
  such as that of a table top.
- A ray ends after 40 m. `ray()` and `at_pixel()` take another reach.

`tests/measuring.py` checks the surfaces ray by ray against the triangles they came from and judges furniture from points 2 cm apart, written
apart from `fit.gd`. `tests/anka_measuring.gd` compares the player with those answers in a room and in a yard that is turned, moved and nested.

## Provenance

Written for Mirasa's homes in December 2026. New here: models that are turned, moved or nested, things and walls at any angle, several levels,
panels that slide at an angle, and flat faces that keep their place whatever their direction.
