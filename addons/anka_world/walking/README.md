# walking

A body on foot in rooms or outdoors: keys and sticks, a tap on the floor that finds its own way, walls to slide along, doors
that may be shut, steps, and an eye that moves with the feet. It reads no input and draws nothing.

```gdscript
const Ground := preload("res://addons/anka_world/walking/ground.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
var walker := Walker.new()

func _ready():
	var ground := Ground.new()
	ground.floors = [{"min_x": 0.0, "max_x": 4.0, "min_z": 0.0, "max_z": 3.0, "y": 0.0}]
	ground.blocks = blocks        # name -> {at, size, kind, rotation}, the dictionary that handling.gd moves too
	walker.setup(ground, grid, {"front door": func(): return door_is_shut})
	walker.way.finished.connect(func(result): print(result))    # "arrived", "blocked" or "door"
	walker.place(Vector3(1, 0, 1))

func _process(dt):
	if walker.way.active() and not looking_around: yaw = walker.face(yaw, dt)
	walker.step(dt, Vector2(right, forward), yaw, 1.25)          # metres a second
	camera.position = walker.eye(yaw)

func _on_floor_tapped(point): walker.go(point)                    # false: nobody can stand there
```

Metres, Y up, and yaw 0 looks along -Z. All of it lives in the space of one node, which may stand anywhere. Within it, keep a storey less than
1000 m from the origin: farther out, a number is coarser than a tenth of a millimetre.

## The grid

`go()` needs a grid. Without one `go()` returns false and the rest works. `tools/walking` makes it with numpy:

```python
from tools.walking import walk_grid      # from the root of this repository

grid = walk_grid(
    floors=[dict(id="hall", min=[0, 0], max=[4, 3], y=0)],
    blocks=[dict(id="front door", at=[2, 1, 1.5], size=[0.04, 2, 0.9], rotation=0.0)],
    moving=["front door"], start=(1, 1), radius=0.184, step=0.2, cell=0.05,
)                                        # plain lists and numbers: save it as JSON
```

It must be made from the floors and blocks that the player has. `moving` names the blocks that move: the player draws them
over the grid where they stand. Radius and step height of the walker come from the grid. A cell counts only if somebody can
get there from `start`, which must be a point where somebody can stand. `setup()` sets radius and step height, so change them after it.

## Files

| File | Does |
| --- | --- |
| `walker.gd` | The body. `place()`, `step()`, `go()`, `stop()`, `face()`, `eye()` |
| `wayfinder.gd` | The way to a point, for a host that moves its own body |
| `ground.gd` | Floors and blocks. Both may be the host's own arrays and dictionaries. Any other ground may stand in for it that answers to `FEET` in [underfoot.gd](../underfoot.gd), and to `WAY` for walking to a point |
| `stride.gd` | Momentum, gait, turning and the jump, from Wanderlust. `walker.jump()` starts one, `lift` and `vertical` are its height and rate |
| `plant.gd` | Shoes of an animated body on uneven ground, by bending the knees |
| `vault.gd` | A throw from one place to stand to another: over a rail, onto a roof and down |

## What it takes care of

- A tap means the nearest place to stand within 0.4 m, on the same floor. It may lie beside a table (`kind` "furniture"), never behind a
  `wall`, `door`, `slider`, `window`, `fixed glass` or `rail`. A block without a kind is a wall.
- The way keeps 5 cm more than the body needs where there is room. If a leaf moves into it, it is planned again. While a leaf
  moves, a search waits and no way is given up. Held up by something else, it tries once more and then says `"blocked"`.
- `"door"` means that the way would be free if the leaves whose function returns true were open. `way.closed_door` names the first one on it.
- The search ends its share of a frame after 6 ms or 2,500 cells, and gives up after 40,000 (`frame_usec`, `per_frame`, `limit`).
- Every step is tested along its whole length, against every block as it stands now. Frames longer than 66 ms are cut to that.
- No crack in the floor and no kerb is too thin to count, at any frame rate.
- Someone who stands inside a block, because it was put there, can leave it on their side but neither go deeper nor through it.
- An edge up to `step` high is taken at once by the feet and in several frames by the eye. A higher one is a wall, also downward.

## Costs and limits

- One storey: floors are level rectangles that do not lie above each other. No ramps, stairs as single steps only.
- Blocks stop a walker at any height. Leave out what hangs above a head.
- Each step looks at every block: 0.1 ms with 100 of them on an M2, 0.9 ms with 1,000. With 10,000 it takes 9 ms, so pass only the near ones.
- Two rooms of 7 x 3 m in 5 cm cells are 14 KB as JSON, a yard of 15 x 12 m in 10 cm cells 30 KB.
- A cell takes about 6 microseconds to search on an M2. The way across a home is found within a few frames.
  The clock is read every 8 cells, and smoothing the way comes on top: the slowest frame measured was 8 ms, in a hall of 36 floors.
- Searching for a way that does not exist takes twice as long, because it is repeated without the shut doors to name one.
- A leaf that never stops moving, such as a fan, is waited for for ever. Leave it out of `moving` and out of the blocks.

`tests/walking.py` compares the grid cell by cell with a walker written separately. `tests/anka_walking.gd` walks two unlike places at
uneven frame rates and fails if the body is ever inside a block. Both then go through 30 random worlds with steps, cracks, turned blocks and
doors that swing during the walk.

## Provenance

`stride.gd` was written for Wanderlust. The rest was written for Mirasa's homes in December 2026. New here: steps between floors, turned blocks
in the grid, leaving a block, the whole step tested instead of its end, waiting for a door that moves, and a search that ends its share
of a frame by the clock.
