# breaking

Things that break where they are hit: panes, crates, brick walls, slabs, plaster boards. A thing stands whole until a blow is hard enough. Then
the part that was hit is cut into the pieces its material breaks into. Pieces hold together over the faces they share, and what no longer
hangs on anything falls, in one lump that may break again where it lands. Knows no weapons, sounds, keys or damage.

| File | Does |
| --- | --- |
| `cells.gd` | Cuts a convex solid into cells that fill it exactly and know their neighbours, stretched along a grain if asked |
| `patterns.gd` | Where the pieces lie: a star of cracks in glass, long splinters in wood, small near the hit in stone |
| `materials.json` | Glass, wood, brick, concrete, plaster, ceramic: weight, toughness, how much of a blow they take, and what is an estimate |
| `breakable.gd` | The thing itself: parts, joints, blows, blasts, weight |
| `chunk.gd` | A lump of pieces: what still stands, or a body that falls |

```gdscript
var wall := Breakable.new("brick", Breakable.bricks(Vector3(2.6, 2.0, 0.2)))
wall.gap = 0.01                                        # the mortar between parts that are joined
wall.fixed = func(at): return at.y < 0.01              # what is held, in the thing's own space
wall.skin = brick; wall.inside = broken_brick          # materials of the face and of what the break lays open
wall.broke.connect(func(at, material, energy, pieces): ...)     # dust and sound
add_child(wall)

var hit_it: bool = hit.collider.has_meta("breakable") and hit.collider.get_meta("breakable").strike(hit.position, hit.direction, hit.energy, 0.0, hit.collider)
wall.blast(place, radius, joules_at_one_metre)
```

`parts` are boxes, `{"size", "place"}`. `bricks()` and `crate()` make two sets of them, anything else is a list of one's own. What touches is
joined. A crate that lies about and is held by nothing gets `lies = true`. `strike` says whether it breaks, so that no bullet mark is put on a
piece that flies off. Each lump carries `surface` and `breakable` as metadata.

## Needs

**Jolt**: set `physics/3d/physics_engine` to `"Jolt Physics"`, which Godot sets by itself in projects made with 4.6 or later. With the older
engine shards sank through the ground and heaps never came to rest. A warning says so.

## Cost

One slow computer without a graphics card, five seeds, the longest frame of each blow. Nobody has measured it on the target machine.

| | Made | Rifle shot | Grenade beside it |
| --- | --- | --- | --- |
| Pane 1.5 × 1 m | 1 ms | 7 to 14 ms | 1 to 2 ms, already in pieces |
| Wall of 648 bricks | 130 to 200 ms | 15 to 22 ms | 30 to 42 ms |
| Crate of 28 boards | 4 to 6 ms | 3 to 5 ms | 4 to 7 ms |
| Slab of concrete | 1 ms | 6 to 11 ms | 2 ms, already in pieces |

So a large wall drops a frame or two when it is hit. Make it while loading. A pane or a slab is cut on another thread and breaks a frame or two after
the blow. 160 loose lumps in the whole world, `Chunk.most`, then the oldest goes, at once and without fading.

## Where it comes from

Cracks in glass are counted on two photographs, named in `patterns.gd`. Brick sizes are those of a common brick. Densities are textbook values.
Toughness, how much weight a joint bears, the length of splinters and the size of stones are **estimates** set by eye, as the file says. Not yet
held beside a film of a real thing breaking.

Looked at before writing one: [VoronoiShatter](https://github.com/robertvaradan/voronoishatter) (MIT) keeps crates and walls whole, but
in 40 pieces it left 2 % or less of a 10 cm tile, 12 to 31 % of a bottle-sized box and 72 to 99 % of a window pane, in 58 to 320 ms a cut, so it was not used. [godot-destruction](https://github.com/the-dunk/godot-destruction)
(MIT) is a shader experiment. That pieces hold on to neighbours and fall in islands is how NVIDIA Blast does it, whose code is not used.

## Cannot

- Shapes other than boxes. `cells.gd` cuts any convex solid, but nothing builds a breakable from a drawn model yet.
- Lean: weight is counted, levers are not, so a long arm holds as well as a short one, and a wall falls straight down and does not topple first.
- Laminated and tempered glass, bent metal, bullets that go on through what they broke, and pieces kept in a saved game.
- Hurt anybody. The game listens for that.
