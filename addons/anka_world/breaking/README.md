# breaking

Things that break where they are hit: panes, crates, brick walls, slabs, plaster boards. A thing stands whole until a blow is hard enough. Then
the part that was hit is cut into the pieces its material breaks into. Pieces hold together over the faces they share, and what no longer
hangs on anything falls, in one lump that may break again where it lands. Knows no weapons, sounds, keys or damage.

| File | Does |
| --- | --- |
| `cells.gd` | Cuts a convex solid into cells that fill it exactly and know their neighbours, stretched along a grain if asked |
| `patterns.gd` | Where the pieces lie: a star of cracks in glass, long splinters in wood, small near the hit in stone |
| [`../matter.json`](../matter.json) | Glass, wood, brick, concrete, plaster, ceramic: weight, and under `breaks` toughness, how much of a blow they take, and what is an estimate |
| `breakable.gd` | The thing itself: parts, joints, blows, blasts, weight |
| `carve.gd` | Cuts an upright rectangle out of the triangles of a drawn wall, corners, colours and all, and of two walls back to back only the one |
| `chunk.gd` | A lump of pieces: what still stands, or a body that falls |

```gdscript
var wall := Breakable.new("brick", Breakable.bricks(Vector3(2.6, 2.0, 0.2)))
wall.gap = 0.01                                        # the mortar between parts that are joined
wall.fixed = func(at): return at.y < 0.01              # what is held, in the thing's own space
wall.skin = brick; wall.inside = broken_brick; wall.mortar = grey      # the face, what the break lays open, and the joints
wall.broke.connect(func(at, material, energy, pieces): ...)     # dust and sound
add_child(wall)

wall.strike(hit.position, hit.direction, hit.energy, 0.0, hit.collider)
wall.blast(place, radius, joules_at_one_metre, cover)    # layers of what may stand in its way, 0 for none
```

`parts` are boxes, `{"size", "place"}`, and with `face` only the side that looks there wears the skin. `bricks()`, `blocks()` for a plastered wall with openings, and `crate()` make sets of them, anything else is a list of one's own. What touches is
joined. A crate that lies about and is held by nothing gets `lies = true`. `strike` says whether it breaks, so that no bullet mark is put on a
piece that flies off. Each lump carries `surface` and `breakable` as metadata. Blows are gathered and a lump is made anew once a frame, so a
thing changes one frame after it was hit.

A thing hears of bullets, blades and cars by itself, as [blow.gd](../blow.gd) says (`struck`), and of blasts by its group: `weapons/lands.gd` and `streets/bumps.gd` tell it. Without them call `strike` and `blast`. `loosen(which)` takes parts out without a blow, `let_go(which)` lets go of what was held, and `stands()` says what still does.

Give breakables a **layer of their own**, `layer` and `mask`, and tell it `lands.walls`. A brick wall has hundreds of shapes, and a blast that looks for people looks at each of them. Ask who is hurt before
the wall is blown up, or the wall gives no cover: `lands.gd` does.

## Overhangs

Set `wall.bending = true` on a Breakable, or set `ruins.bending = true` before opening bays. After a support is lost the remaining joints bear both the weight and the bending moment from the displaced load. The most overloaded joint group yields each physics tick. A released section starts turning around its last support before Jolt takes over. With this option off, the default, only weight counts.

This is an estimate. It uses the area and spacing of contact patches, the existing estimated joint capacity, and a brief assumed 0.12 s yield interval. It does not model elastic flex, steel reinforcement or connections across separate Breakables. A single pass on an intact 648-brick wall took about 15–16 ms by weight and 16–20 ms with bending in four alternating headless cloud runs. These times vary with load. The check runs after a change in support, then again if more joints break. `godot --headless --script tests/anka_bending.gd` checks long, short, mirrored and rotated spans and two beams failing on successive ticks.

## Masonry fragments and splinters

Set `fragmentation = true` before adding a nearby wall or crate. Town wall bays do this automatically. On a hard blow at least 250 J, cut the nearest parts at 55% of the usual spacing, with a ceiling of 12 pieces each or the lower value in `most`. Joint damage reduces the remaining load capacity. Combine this option with `bending` for progressive loss of support. A loose wooden prop can also break when a moving body strikes it, even when no direct strike was reported. The energy estimate uses the change in velocity and the material's safe drop allowance. Jolt has applied the impulse already. A large unsupported section of brick, concrete or plaster can then split along the mortar. At most one seam per object opens per physics tick, with at least 45 ms between a section coming free and its next split. The pieces inherit the velocity of that point on the rotating section.

These are gameplay estimates. The fracture work comes from the remaining strength of actual joints across a sloping cut. Available energy is estimated as the weight times 8% of the span, up to 20 cm of movement. The separate whole-house collapse in `streets/ruins.gd` keeps the 320-piece budget and can spend up to 11 pieces on a single slab. It releases upper slabs after lower ones, with an estimated delay of 90 ms per storey up to 350 ms.

`chips.gd` adds a burst of 12 to 48 short-lived visual chips. There are at most ten bursts across the scene tree. They sample one floor height and may pass through other scenery. Only the larger fragments have physics bodies. On the Linux cloud machine, the initial synchronous blast call alone for the 258-block test wall took 17–35 ms with regular cuts and 13–49 ms with detail and the eight-piece ceiling. Load varied, and subsequent body construction and rendering cost extra. Synchronously cutting six panes with a 484-part building produced a 250–390 ms hitch. Leave `threaded` enabled during play. No target hardware measurements yet.

Run `godot --headless --fixed-fps 60 --script tests/anka_fragments.gd` for paired masonry and wood impacts, mass accounting, chip cleanup and delayed floor release.

## Needs

**Jolt**: set `physics/3d/physics_engine` to `"Jolt Physics"`, which Godot sets by itself in projects made with 4.6 or later. With the older
engine shards sank through the ground and heaps never came to rest. A warning says so.

## Cost

One slow computer without a graphics card, five seeds, the longest frame of each blow. Nobody has measured it on the target machine.

| | Made | Rifle shot | Grenade beside it |
| --- | --- | --- | --- |
| Pane 1.5 × 1 m | 1 ms | 7 to 10 ms | 1 to 2 ms, already in pieces |
| Wall of 648 bricks | 115 to 125 ms | 25 to 27 ms, nine pellets at once 38 to 47 ms | 22 to 25 ms. All of it coming down: one frame of 62 to 69 ms, one of 35 to 39 |
| Crate of 28 boards | 4 to 5 ms | 2 ms | 3 ms |
| Slab of concrete | 1 ms | 6 to 10 ms | 2 to 3 ms, already in pieces |

So a large wall drops a frame or two when it is hit, and stops for a moment when all of it falls. Make it while loading. A pane or a slab is cut on another thread and breaks a frame or two after
the blow. Of many panes hit in one frame the last breaks some twenty frames later. 160 loose lumps lie about in the whole world at most, `Chunk.most`. Beyond that the lightest of the older half goes, at once and without
fading, so a wall that comes down leaves less rubble than it had bricks. What is still whole, such as a crate nobody hit, never goes.

## Where it comes from

Cracks in glass are counted on two photographs, named in `patterns.gd`. Brick sizes are those of a common brick. Densities are textbook values.
Toughness, how much weight a joint bears, how far a thing falls unharmed, the length of splinters and the size of stones are **estimates** set by eye, as the file says. Not yet
held beside a film of a real thing breaking.

Looked at before writing one: [VoronoiShatter](https://github.com/robertvaradan/voronoishatter) (MIT) keeps crates and walls whole, but
in 40 pieces it left 2 % or less of a 10 cm tile, 12 to 31 % of a bottle-sized box and 72 to 99 % of a window pane, in 58 to 320 ms a cut, so it was not used. [godot-destruction](https://github.com/the-dunk/godot-destruction)
(MIT) is a shader experiment. That pieces hold on to neighbours and fall in islands is how NVIDIA Blast does it, whose code is not used.

## Cannot

- Be worn down where nothing gave: a slab forgets every shot that did not crack it.
- Shapes other than boxes. `cells.gd` cuts any convex solid, but nothing builds a breakable from a drawn model yet.
- Give half a cover: a blast looks at the nearest place and the middle of a lump, no more.
- Sag while joints are still intact.
- Laminated and tempered glass, bent metal, bullets that go on through what they broke, and pieces kept in a saved game.
- Hurt anybody. The game listens for that.
