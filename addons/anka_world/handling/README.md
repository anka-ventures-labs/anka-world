# handling

Doors that swing, panels and sashes that slide, curtains, taps, seats and small things to pick up, carry and put down. For
rooms that were built elsewhere: `handling.gd` needs the model's nodes, a list of what can be used and the colliders of the
walker. It draws no interface and reads no keys, except for one drag that tips a held thing.

```gdscript
const Handling := preload("res://addons/anka_world/handling/handling.gd")
var hands := Handling.new()

room.add_child(hands)                         # the camera and the model are children of the same node
hands.setup(model, data, blocks, camera)
hands.prompt_changed.connect(show_prompt)     # "Open door", or "" for nothing
func _process(dt): hands.tick(dt, true)
func _on_use(): hands.use(hands.selected)     # or hands.use(hands.pick(tap_position))
```

Everything is in metres, Y up, in the space of the node that holds camera, model and `hands`. That node may stand anywhere,
turned as well. Vertices carry their place, so every node of the model starts at zero.

## Data

`interactions` lists what can be used. `node` names a direct child of the model, `at` is the point that is aimed at.

| `kind` | Also |
| --- | --- |
| `door` | `block` (its collider), `handle`, `pivot`, `angle` in radians, `shut: false` if it was drawn standing open |
| `window` | `delta`, how far the sash slides, `shut` as above |
| `slider` | `delta`, `width`. Drawn parked open. Its collider exists only while it is drawn across |
| `move` | `base`, the height of its underside. `at` is where the hand closes |
| `sit`, `lie` | `eye` and `target` |
| `tap`, `shower` | `end`, where the water lands, and `start` if that is not `at` |

`curtains`: `name`, `axis` of the wall's normal (`x` or `z`), `inward` (1 or -1), `side` it gathers to, `span`, `height`. The
mesh is a flat grid that `drape.gdshader` folds. `surfaces` are points where a carried thing may stand.

`blocks` maps a name to `at`, `size` and `kind`. The script moves the entries of doors and panels, so the walker must read the
same dictionary. `wall`, `door`, `window`, `fixed glass` and `slider` block sight and carried things. Others stop only the
walker.

## What it takes care of

- A leaf stops at the walker and swings back, also while they sit.
- A carried thing comes nearer at a wall, and leans less, before it would go in.
- Put back, it lands on the exact transform it had, however often. It will not land where something stands.
- Sitting down and getting up take 0.4 s, freeze while the host is paused and cut when a wall is in the way.
  `pose_time = 0` is for reduced motion.
- `leave()` before a jump ends everything at once.

`words`, `radius`, `reaches`, `girth` and `panel_height` can be changed. For a kind of your own extend the script and write
`describe(a)` and `act(a)`.

## Costs and limits

Picking and carrying walk through the blocks once or a few times a frame: a home of 90 blocks and 30 things is fine, a street
is not. A curtain is one shader. A running shower is 192 drops moved by script. There is no physics engine: nothing falls,
tips over or pushes. Hinges are upright, sliding is straight, and colliders are boxes that turn about Y.

## Provenance

Written for Mirasa's homes in December 2026 and used there on phones, in browsers and on a Mac. The test uses two invented
rooms, one of them turned and raised.
