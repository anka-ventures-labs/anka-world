# handling

Doors that swing, panels and sashes that slide, curtains, taps, seats and small things to pick up, carry and put down. For
rooms that were built elsewhere: `handling.gd` needs the model's nodes, a list of what can be used and the colliders of the
walker. It draws no interface and reads no keys, except for one drag that tips a held thing.

```gdscript
const Handling := preload("res://addons/anka_world/handling/handling.gd")
var hands := Handling.new()

func _ready():
	room.add_child(hands)                     # the camera and the model are children of the same node
	hands.prompt_changed.connect(show_prompt) # "Open door", or "" for nothing
	hands.setup(model, data, blocks, camera)
func _process(dt): hands.tick(dt, not paused)
func _on_use(): hands.use(hands.selected)     # or hands.use(hands.pick(tap_position))
```

Everything is in metres, Y up, in the space of the node that holds camera, model and `hands`. That node may stand anywhere
and turned, but not scaled. Vertices carry their place, so every node of the model starts at zero. Curtains are the exception.

## Data

`interactions` lists what can be used. Each has a `kind`, `node`, the name of a direct child of the model, and `at`, the point
that is aimed at. Points are arrays of three numbers.

| `kind` | Also needs | Optional |
| --- | --- | --- |
| `door` | `block`, the name of its collider, which may be turned. `handle`, aimed at instead of `at`. `pivot`. `angle` in radians | `shut: false` if drawn standing open |
| `window` | `delta`, how far the sash slides | `shut`, as above |
| `slider` | `delta`. Drawn parked open. Its collider is made from its mesh, named after `node`, and exists only while it is not parked | |
| `move` | `base`, the height of its underside. `at` is where the hand closes | |
| `sit`, `lie` | `eye` and `target` | |
| `tap`, `shower` | `end`. Only its height counts, and it must lie below the start | `start`, if water leaves from another point than `at` |

`curtains` lists `name`, `axis`, `front`, `side`, `span` and `height`, all required. The rail runs along `axis`, `x` or `z`.
`front` is 1 if the room lies toward positive Z (for a rail along X) or positive X (for a rail along Z), otherwise -1. `side`, 1 or
-1, is the end of the rail where the cloth gathers. The node stands on the floor below that end, in the middle of the wall: cloth
hangs 0.17 m in front of it. Its mesh is the flat grid that `Handling.curtain_mesh(axis, side, height, material)` returns, seen
from both sides. Its materials must be `BaseMaterial3D`; one whose name is in `sheer` is drawn see-through. All curtains of a
model move together.

`surfaces` are points where a carried thing may stand. This list may be empty.

`blocks` maps a name to `at` (`Vector3`, the middle), `size` (`Vector3`), `kind` and optionally `rotation` about Y in radians.
The script moves the entries of doors and sliders, so the walker must read the same dictionary. `wall`, `door`, `window`,
`fixed glass` and `slider` block sight and carried things. Others stop only the walker.

## What it takes care of

- A door or slider stops at the walker and goes back, also when they sit, and never closes over the place they get up to. A seat
  is not offered while a door or panel stands in it.
- A carried thing comes nearer at a wall, and leans less, before it would go in. If nothing fits, it waits where it last did.
- Put back, it lands on the exact transform it had, however often. It will not land in a wall or where another movable thing
  stands, nor behind glass. If anything solid is in its way, it is back at once. Fixed furniture is not checked, so choose `surfaces` that are free.
- Sitting down and getting up take 0.4 s, freeze while the host is paused and cut when a wall is in the way.
  `pose_time = 0` is for reduced motion.
- `leave()` before a jump ends sitting, carrying and settling at once. Doors, curtains and water go on. Freeing the node
  returns a carried thing too.

Set `body` to the walker's eye without bob or lean if the camera has either. Set `quiet` while taps mean something else.
`words`, `radius`, `reaches`, `girth` and `weave` can be changed; set `sheer` and `weave` before `setup()`. For a kind of your
own extend the script and write `describe(a)` and `act(a)`.

## Costs and limits

Picking and carrying walk through the blocks once or a few times a frame: a home of 90 blocks and 30 things is fine, a street
is not. A curtain is one shader. A running shower is 192 drops moved by script. There is no physics engine: nothing falls,
tips over or pushes. Hinges are upright, sliding is straight, and colliders are boxes that turn about Y.

## Provenance

Written for Mirasa's homes in December 2026 and used there on phones, in browsers and on a Mac. The test uses two invented
rooms, one of them turned and raised.
