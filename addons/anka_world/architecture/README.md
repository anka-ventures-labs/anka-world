# Anka World architecture

Detail for buildings whose massing already exists: real frames in front of
their glass, a rendered wall finish that knows its own edges, pane optics,
and lit fittings at entrance doors.

The folder depends on the environment module (`../environment`) for the sky
share its materials stand in, and on nothing else: no game script, data
file, asset, place name or coordinate origin. A place supplies records and a
style. Malibu's adapter is `godot/malibu/buildings.gd` in the Wanderlust
repository, and its records come from `godot/architecture.mjs`.

## Records

Everything is in scene metres with +Y up. A yaw turns about +Y the way
`Basis(Vector3.UP, yaw)` does: local +X is `(cos, 0, -sin)`, and local +Z,
the way an opening faces, is `(sin, 0, cos)`.

**Run**: a row of panes and leaves fixed to one backing band.

| Key | Meaning |
| --- | --- |
| `at` | First element's foot on the glass face, `[x, y, z]` |
| `yaw` | Heading of the outward normal |
| `proud` | How far the glass face stands in front of the band, metres |
| `band` | The band beyond the run: `[left, right, below, above]` from `at` |
| `finish` | The band's linear colour. Dark is anodised metal, light is paint |
| `seed` | A stable fraction that varies sliders from run to run |
| `screened` | Optional. A screen hangs in front, so members stay shallow |
| `elements` | In order along the wall, each with `kind` (`glass` or `panel`), `u` `[from, to]` along, `v` `[from, to]` up and `out`, its face relative to the glass face |

**Door**: `at` (foot of the leaf on its face, centred), `yaw`, `width`,
`height`, `recess` (leaf face in front of the band) and `seed`.

**Wall coordinates**: one `vec4` per vertex in `CUSTOM0` and a `vec2` in
`UV`. `CUSTOM0` is metres along the face, metres up from the block's foot,
the face's width and the block's height (a cap carries its depth as a
negative height). `UV` is a seed for the building and one for the block.

## What it builds

- `frames.gd` `build(runs, style, material)` returns a node of meshes. Each
  run gets jambs, a mullion over every joint, a head, a sloped sill, and for
  sliding panes a meeting stile and pull; a leaf gets a threshold. Members
  reach back to the band and stand `projection` proud of the glass, so the
  glass is set in by real geometry. Groups stop drawing at `range`, fine
  members at `fine_range`, and nothing casts a shadow.
- `frame.gdshader` draws members: vertex rgb is the tint, alpha 1 for
  anodised metal and 0 for paint.
- `entry_lights.gd` places a linear fitting over each door and a shadowless
  omni light in front of it. `set_night(level)` brings them on across the
  style's dusk window, each at its own moment; a share of doors stays dark.
- `wall.gdshaderinc` gives control joints, runoff under a top edge and
  splash at a foot as pure functions of the wall coordinates.
- `pane.gdshaderinc` gives each pane its own normal and balances the room
  behind against the reflection in front by daylight.
- `kit.gd` collects the flat-faced solids the two builders emit.

## Using it

```gdscript
const Frames := preload("res://addons/anka_world/architecture/frames.gd")
const EntryLights := preload("res://addons/anka_world/architecture/entry_lights.gd")

var metal := ShaderMaterial.new()
metal.shader = load("res://addons/anka_world/architecture/frame.gdshader")
field.bind(metal)                              # optional: environment field
section.add_child(Frames.build(runs, style.frames, metal))

var lamps := EntryLights.new()
section.add_child(lamps)
lamps.setup(doors, style.lights, fitting_material)
lamps.set_night(night)                         # 0 by day, 1 at night
```

A wall shader includes `wall.gdshaderinc` and passes `CUSTOM0`; a glass
shader includes `pane.gdshaderinc`. Both are plain functions and bind
nothing.

`Frames.DEFAULTS` and `EntryLights.DEFAULTS` list every size a style may
override. The node `Frames.build` returns carries `panes`, `members` and
`triangles` as metadata, and `EntryLights` has `fittings`, `lights` and
`lit()`, so a game can report what is loaded and burning.

## Checks

`anka_architecture.gd` in the Wanderlust tests builds from the records of
two invented buildings and of one of them moved and turned, without a
graphics card. It needs only this folder, the environment module and its
fixture file.

## Limits

- Members are boxes: no gaskets, weep holes, beads or curved profiles.
- Glass stays where the massing put it. The set-in depth is the member's
  projection, five centimetres by default, not a cut into the wall.
- Sliders do not open and fittings are one type.
- Wall weathering is a rule, not a simulation: it does not know which way a
  wall faces the weather or what overhangs it.
- Entrance lights cast no shadows.
