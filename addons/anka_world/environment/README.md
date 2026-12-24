# Atum World environment field

Outdoor sky visibility and canopy shade around a moving focus, for surfaces
that cannot work them out themselves: ground under card vegetation, the foot
of a wall, the inside of a shrub drawn as three crossed quads.

The folder depends on nothing outside itself: no game script, data file,
asset, coordinate origin or region. A region adapter tells it what stands on
the ground and binds the materials that should read it. Malibu's adapter is
`godot/malibu/landscape.gd` in the Wanderlust repository.

## What it produces

Two square clip levels follow the focus. Each is one RGBA16F texture:

| Channel | Meaning |
| --- | --- |
| red | Share of the sky a level patch of ground sees here, 0 to 1 |
| green | Share of direct sun the foliage toward the sun lets through |
| blue | Height of the canopy or structure over the ground, metres |
| alpha | Ground height relative to the level's reference height, metres |

Defaults: a near level 192 m across at 1024 texels (0.19 m) and a far level
1024 m across at 512 texels (2 m). The far level carries no canopy shade,
because its texels are larger than a crown.

## How it works

1. `field_height.gdshader` and `field_canopy.gdshader` draw heights from
   straight above into a private `World3D`: ground, then everything standing
   on it, then the undersides of open structures from straight below.
   Foliage crowns are point sprites carrying their own depth, since cards
   have no footprint.
2. `field_merge.gdshader` joins the three pictures into ground height, top,
   underside and porosity. Anything that reaches the ground and rises less
   than `ground_step` becomes a step in the ground: a kerb, a slab.
3. `field_resolve.gdshader` turns heights into the four channels. Sky
   visibility looks along 12 directions at 5 distances and fills 6 elevation
   sectors per direction, so a wire, a canopy roof or a raised crown blocks
   only the band of sky it covers. Heights are measured from the ground's own
   tangent plane, so a smooth slope does not shade itself. Canopy shade
   marches toward the sun through foliage only; solid structures are left to
   the shadow map, which draws them sharply.

A level is redrawn when the focus crosses its snap step, when something
registered inside it changes, or when the sun has moved by `sun_step`. The
work is spread: one pass per `update()` call, and the resolve in strips of at
most `resolve_budget` texels. Surfaces keep reading the previous picture until
the new one and its frame are swapped in together.

## Using it

```gdscript
const Field := preload("res://addons/anka_world/environment/field.gd")

var field := Field.new()
add_child(field)
field.setup({"floor": -32.0})            # any DEFAULTS key may be overridden

field.add_ground(terrain_mesh, transform)
field.add_occluder(house_mesh, transform, Field.SOLID)  # reaches the ground
field.add_occluder(roof_mesh, transform)                # OPEN: underside measured
field.add_canopy(PackedFloat32Array([x, underside, z, top, radius, ...]))

field.bind(material)                     # a ShaderMaterial that includes the field
field.update(focus, sun_direction, share_of_direct_sun)   # every frame
```

`add_*` return a handle for `remove()`. `settling(focus)` is true while a
level still has work, for captures that must wait. `read()`, `read_heights()`
and `sample()` read a level back for tests.

In a spatial shader:

```glsl
#include "res://addons/anka_world/environment/field.gdshaderinc"

vec4 env = anka_field(world_position);          // sky, sun, canopy height, ground height
vec2 cover = anka_field_occlusion(env.x, env.y);
AO = cover.x;
AO_LIGHT_AFFECT = cover.y;
```

- `anka_field_surface(world, world_normal)` is the lookup for anything that
  is not the ground: a wall is read a step in front of itself and opens up
  with height, a roof is open, the floor under it is not.
- `anka_field_wall(world, world_normal)` is the same for tall plain walls. The
  field is sampled in a pattern of four by four texels, and a wall draws one
  spot of it out into a streak. Four lookups along the wall take it out.
- `foliage.gdshaderinc` adds `anka_foliage_light(world, crown, deep)` for
  cards and shells: depth below the canopy top where the field reaches, and
  the plant's own root-to-tip fallback beyond it.
- An unbound material reads a fully open sky, so a shader may include the
  field before any adapter exists.

`grounding.gd` gives a `StandardMaterial3D` the same treatment.
`Grounding.convert(material, cache)` returns a `ShaderMaterial` on
`surface.gdshaderinc` with the same parameters, or `null` when the material
uses a feature that shader has no code for (`Grounding.obstacle()` names it).
Nothing is approximated silently. Supported: albedo colour and map, linear
vertex tint, roughness, metallic, specular, additive emission colour, normal
map, world triplanar, alpha scissor, back or no culling, mipmapped linear or
anisotropic filtering.

## A whole town that stands still

`still.gd` gives the same shaders one map that `tools/finish` worked out beforehand for all of a town: sky share, height of what stands there, ground. Nothing is drawn at
run time and nothing has to settle. It counts four tenths of what is hidden as thrown back by walls, and tells the shaders that a wall takes half of the sky from the ground at its foot and not from itself (`anka_field_foot`). It knows no shade of a moving sun under trees, and a tree that is planted later is not in it. Bind one of the two, not both.

## Profile

| Key | Default | Meaning |
| --- | --- | --- |
| `levels` | 192 m / 1024, 1024 m / 512 | Side, texels and snap step of one or two levels |
| `floor` | -64 | Lowest world height captured; the range is 256 m above it |
| `height_snap` | 8 | Heights are stored relative to the focus height rounded to this |
| `ground_step` | 0.3 | Grounded structures lower than this count as ground |
| `canopy_porosity` | 0.3 | Share of sky light a crown lets through |
| `canopy_dome` | 0.45 | How far a crown's rim drops below its top |
| `canopy_density` | 1.1 | Extinction of direct sun per metre of crown |
| `sun_floor` | 0.16 | Least direct sun a canopy leaves |
| `sun_reach` | 14 | Horizontal metres searched toward the sun |
| `visibility_floor` | 0.1 | Least sky share; stands for light bounced under cover |
| `contact` | 0 | Share of sky occlusion that also dims direct light |
| `sun_step` | 0.008 | Radians of sun movement before canopy shade is resolved again |
| `resolve_budget` | 180000 | Texels resolved per frame |

## Tests

From the Wanderlust repository, with any project that holds this addon:

```sh
godot --headless --path <project> --script godot/tests/anka_environment.gd
godot --path <project> --script godot/tests/anka_environment_views.gd -- <empty directory>
```

The first checks bookkeeping, the material conversion and that every shader
parses. The second needs a GPU: it builds two data-only places that differ in
origin, slope and level size, reads the field back and checks it as numbers
(open ground, falloff beside a wall, under a roof, a wire, a shrub, a raised
crown, a low slab, a retaining step, re-centring, a sun-only update, removal).

## Limits

- A height field: one ground level, one top and one underside per texel.
  Stacked decks, tunnels and rooms are not described.
- Thin walls and fences are under-sampled between 0.6 and 2 m from them.
- Foliage crowns are discs with a rounded top. Shade pools are soft blobs.
- The engine dims ambient light at least as much as direct light
  (`AO_LIGHT_AFFECT`), so shade thrown across open ground by a low sun also
  dims its skylight. `ANKA_FIELD_OPEN_SUN` bounds the error by letting open
  ground keep 0.55 of its sky as sun.
- After a jump the field needs about 18 frames for both levels. Until then
  surfaces read the previous picture, or an open sky on the first frames.
- Dynamic objects are not registered. A parked car casts no field shade.

## Hidden windows

A minimised or covered window keeps processing and draws nothing. The field,
the ground cover mask and the room solver each prepare a picture over several
drawn frames, so they ask `drawn.gd` before every step and wait while nothing
is drawn. New work of that kind should do the same: keep one instance and
step only when `next()` is true.

## Rooms and canopies

The field describes open ground under a sky. Indoors most light has bounced,
and under a canopy it comes up from the paving. `bounce.gd` works that out
and `room.gd` wraps it with lamps and an adapting eye.

| File | Role |
| --- | --- |
| `bounce.gd` | Grids of light probes in one to four boxes of air, traced on the GPU against the place's own meshes and relit when the sun, sky or lamps change |
| `bounce_kernel.gd` | The compute kernel, as text so an export carries it |
| `bounce.gdshaderinc` | What a surface shader reads: `anka_bounce_at()`, then `anka_bounce_light()` for any direction |
| `room.gd` | One data record: boxes, lamps with day and night levels, the enclosed part and how far an eye adapts in it |

```gdscript
const Room := preload("res://addons/anka_world/environment/room.gd")
var room := Room.new()
add_child(room)
room.setup(place, record)                     # rigid frame, plain Dictionary
room.add_mesh(mesh, world_transform, albedo, tinted)   # opaque meshes, linear colour
room.build()                                  # false where there is no device
room.bind(material)                           # any material with the include
# every frame
rig.local_level = room.adapt(eye, delta, cut)
rig.update_light()
room.update(eye, night, rig.sun_direction, rig.sun_light(), rig.sky_light(), cut)
```

Materials converted by `grounding.gd` read both the field and the volume.
Inside a box the volume replaces sky ambient and sky reflection. Outside it
nothing changes.

A camera cut gives the current solve the rush budget through completion.
A sudden change of ten default relight steps between updates, including a
return after dark, discards unfinished lighting and keeps the geometry
trace. Surfaces use the sky field until the replacement is ready. Gradual
changes accumulate against the last solve so a moving sun allows progress.

**Draw boxes to end inside the walls.** Probes stand half a step in from
each side, so none is in a wall and light cannot cross one. Two boxes may
meet inside the same wall. Give an open side a `fade_low` or `fade_high`
distance over which it hands back to the sky field.

**What to add.** Everything opaque that a ray could meet, with its true
diffuse colour. Leave out glass, foliage cards, decals and anything that
glows. A drawn bulb gives no light: put a lamp in the record where it hangs.
Triangles with no edge over `least` metres are dropped.

**How it is checked.** `tests/anka_room_views.gd` compares the underside of
two canopies, one turned and 4 km from the origin, with the form factor of
the sunlit paving below: 0.85 to 0.99 of it. A coloured floor colours the
soffit in proportion, and a sealed box under a white sky is black inside.

**Limits.** Diffuse light only, at the spacing of the probes: reflections
are a soft guess from the same data, not a picture of the room. Moving
people and doors receive the light but do not block it. Lamps point straight
down or all round. Sky is one colour per moment. One volume can be bound to
a material at a time. Without a rendering device `build()` returns false and
surfaces keep the field.

**Why not the engine's voxel probe.** Tried first in the same test. VoxelGI
returned about a quarter of the light due, changed with voxel size, passed
sunlight through a 0.4 m roof and cost 4 to 12 ms a frame at 1280 x 720 on
an M2. SDFGI had already failed on Metal.

## Scanned surfaces

`scanned.gd` makes a material from a folder that `tools/polyhaven.py` filled: `Scanned.open("res://assets/scans").surface("white_stucco")`. It is laid by place in the world at the size the scan really has, so walls and slabs that meet carry one unbroken surface. Pass `laid := true` for a mesh with a layout of its own in metres. A plain `StandardMaterial3D`, sampled three times a map for the three directions. The repeat shows on a surface many times larger than the scan: break it with a second scan, wear or things that stand on it.
