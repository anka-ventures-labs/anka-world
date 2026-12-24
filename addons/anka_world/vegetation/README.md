# Atum World vegetation

Plants near the eye drawn in the round, and the small things that lie on the
ground between them, for regions whose vegetation is baked as crossed cards.

The folder depends on the environment field in `../environment` and on
nothing else: no game script, data file, asset, coordinate origin or region.
A region adapter supplies the atlas, the recipes, the plants and what stands
on the ground. Malibu's adapter and data are `godot/malibu/flora.gd` in the
Wanderlust repository.

## What it does

| Part | File | Purpose |
| --- | --- | --- |
| Shelf | `shelf.gd` | Opens a folder of plants, such as [assets/plants/beach](../../../assets/plants/beach): leaves cut from photographs and the kits made of them. |
| Kit | `kit.gd` | Builds one plant from many cards cut out of an atlas plate and set inside a unit dome. A recipe is data. |
| Stand | `stand.gd`, `plant.gdshader` | Draws registered plants as kits inside a ring round the eye. Outside it the plant's far form (its baked card) draws as before. |
| Cover | `cover.gd`, `cover.gdshader` | Draws layers of stones, litter, tufts, seedlings and stalks on a grid that travels with the eye. |
| Mask | `cover_ground.gdshader`, `cover_block.gdshader`, `cover.gdshaderinc` | A top-down picture of where cover may stand, which kits also read to stay out of walls. |
| Debris | `debris.gd` | Generated meshes for a stone and for a patch of leaf litter. |
| Shared | `vegetation.gdshaderinc` | The ring test for far forms, the dither, the cell hashes. |

## Kits

A plate is a picture of a whole plant. On two crossed quads it reads as two
crossed quads from every side but one, has no inside and looks like a cross
from above. A kit sets many cards cut from the same plate inside a dome one
unit tall and one unit in radius: the whole plate through the axis, smaller
copies standing round it and leaning out, crown laid over the top, low
sprays at the skirt. `Kit.build(recipe)` returns the mesh, `Kit.faults(recipe)`
lists what is wrong with a recipe. The same recipe and seed always build the
same mesh.

Each vertex carries how far it travels in wind, a phase for its card, its
height in the dome (CUSTOM0) and its place across the dome (UV2).
`plant.gdshader` uses these to sway a kit with the same gusts as a far form
that sways on world position, and to give leaves near the core less sky and
sun than leaves at the rim. Shade comes from that depth, from the shadow map
and from the environment field. Nothing is darkened by a painted gradient.

## Plants from photographs

`tools/sprigs.py` cuts leaves, sprays and flowers out of photographs taken
on bare ground and gives them the colour they have in any light.
`shelf.gd` opens the result:

```gdscript
var shelf := preload("res://addons/anka_world/vegetation/shelf.gd").new("res://assets/plants/beach")
for id in shelf.kinds: stand.add_kit(id, shelf.meshes(id), shelf.material())
stand.add_plants(&"beach_bur", shelf.plant(&"beach_bur", at, seed))
field.bind(shelf.material())
```

`plant()` draws size, turn and tone from the seed: many small ones, a few
old ones. Show `shelf.credits` where the licence asks for it.

A plant wider than tall creeps. `drape` of `plant.gdshader` lets it follow
the ground of the environment field, up to a slope of 0.7, and turns its
leaves to the sky. The shelf sets it to 1. It is 0 otherwise, and then a
kit looks as it always did. Without a bound field nothing drapes.

## Stand

```gdscript
const Kit := preload("res://addons/anka_world/vegetation/kit.gd")
const Stand := preload("res://addons/anka_world/vegetation/stand.gd")

var stand := Stand.new()
add_child(stand)
stand.setup({"radius": 64.0, "band": 10.0})       # any DEFAULTS key

var leaves := ShaderMaterial.new()
leaves.shader = preload("res://addons/anka_world/vegetation/plant.gdshader")
leaves.set_shader_parameter("atlas", atlas)
field.bind(leaves)                                 # the environment field
stand.add_kit(&"shrub", [Kit.build(recipe_a), Kit.build(recipe_b)], leaves)

# x, foot, z, height, radius, turn, red, green, blue, cure: Stand.STRIDE floats
stand.add_plants(&"shrub", records)
stand.bind(card_material)                          # the far form gives way

func _process(_delta):
	stand.update(camera.global_position)
```

Plants are kept in square cells, one `MultiMesh` per cell, kit and variant,
each with a visibility range. Nothing is rebuilt as the eye moves. Plants
may be added at any time, and `settling()` is true until they are built.

The far form must give way inside the ring. Its shader includes
`vegetation.gdshaderinc` and discards the fragments the kit now draws:

```glsl
#include "res://addons/anka_world/vegetation/vegetation.gdshaderinc"
// root_xz: any point of the plant on the ground, in world metres
if (!anka_stand_far_keeps(root_xyz, FRAGCOORD.xy)) discard;
```

Across the band at the ring's edge the two forms trade places pixel by pixel
with complementary dither tests, so there is no frame in which a plant is
drawn twice or not at all. `anka_stand_eye` is the player's eye, published by
`update()`, because a shadow pass has the light's camera and not the
player's.

## Cover

```gdscript
const Cover := preload("res://addons/anka_world/vegetation/cover.gd")

var cover := Cover.new()
add_child(cover)
cover.setup({"floor": -32.0})

cover.add_ground(terrain_mesh, transform)          # plantable
cover.add_blocker(road_mesh, transform)            # anything lying on it
cover.add_blocker(house_mesh, transform, Cover.SOLID)

var stones := cover.add_layer({
	"id": "stones", "mesh": Debris.stone({"seed": 9}), "spacing": 1.3, "radius": 30.0,
	"params": {"density": 0.8, "size": Vector2(0.06, 0.34), "habitat": Vector3(0.3, 0.0, 0.45)},
})
field.bind(stones)                                 # heights, slope and shade
cover.bind(leaves)                                 # kits keep out of walls

func _process(_delta):
	cover.update(camera.global_position)
```

A layer is one `MultiMesh` whose instances are slots in a fixed grid. The
vertex shader turns a slot into whatever the whole-number world cell under it
holds: a hash of the cell decides whether anything stands there, where in
the cell, how large and how turned. A cell therefore holds the same thing
every time the eye returns, nothing is stored per place and nothing is built
or streamed as the eye moves. Ground height, slope and shade come from the
near level of the environment field. A kerb or a cut bank steeper than about
a metre per metre holds nothing.

`habitat` says what a layer likes, each from avoids (-1) to needs (1): worn
ground, shade under something, steep ground. Patch noise gathers a layer
into drifts. `tone_a` and `tone_b` are linear multipliers on the map.

## The mask

`cover.gd` draws the registered meshes from straight above into a private
`World3D`, centred on the eye and redrawn when the eye crosses `snap` or
something registered inside it changes. One texel is `extent / size`: 0.16 m
by default.

| Channel | Meaning |
| --- | --- |
| red | Plantable ground, 0 to 1. Zero wherever a blocker lies within `clearance` of the ground |
| green | Worn ground where red is set. One, with blue, where a solid structure stands |
| blue | Steep ground where red is set |

Ground writes through a material the adapter may replace
(`cover_ground.gdshader` is the default), so a region can say where its sand
or its trafficked shoulder is. An open blocker leaves the ground under it
plantable where it is more than `clearance` above it: a wire, an eave, a
lamp arm. A solid blocker blocks its whole footprint.

`plant.gdshader` reads the same mask. Each vertex of a kit is walked out from
the stem and stops short of the first structure on its way, and the low parts
of a kit fold back off paving. A plant rooted on paving or on a structure (a
planter, a roof garden) was put there and is left alone. `give_way` sets how
strongly, and zero turns it off.

## Profiles and cost

`Stand.DEFAULTS` and `Cover.DEFAULTS` hold every tunable. The costs that
matter:

- A kit costs fill and shadow-map work, not triangles. Cost follows the
  ring's radius squared and the number of cards per kit.
- Cover costs one vertex-shader evaluation per slot per pass, whether or not
  the slot holds anything. Cost follows `(radius / spacing)` squared per
  layer. `reach` in the cover profile scales every layer's radius.
- The mask costs three small draws each time the eye crosses `snap`.

An economy profile lowers `radius`, `extent`, `size`, `reach` and layer
shadows. A region can also leave either half out: the stand and the cover do
not depend on each other.

## Tests

In the Wanderlust repository:

- `godot/tests/anka_vegetation.gd` runs headless: recipes, determinism, the
  stand's and the cover's bookkeeping in two profiles and two places, that no
  file reaches outside Atum World and that every shader parses.
- `godot/tests/anka_vegetation_views.gd` needs a renderer: a level place at
  the origin and a sloped one 5 km away, each with a slab, a wall and a wire.
  It reads the mask back, then counts from above where cover and kits are
  drawn, with a control in which the kit is told not to give way.

## Limits

- Cover stands only where the environment field's near level reaches, since
  that is where the ground's height is known.
- The mask is a picture from above. Ground under a bridge deck or inside a
  building drawn as open geometry is blocked or not by what is over it.
- Moving things (vehicles, people) are not in the mask. Cover does not bend
  or part round them.
- A kit stops at a wall by moving its vertices, so a card held back at a wall
  is shorter than the recipe drew it. A wall thinner than a quarter of the
  plant's radius and less than two mask texels wide can be stepped over.
- Kits and far forms cross over on distance from the eye to the plant's
  root. A far form that passes its root per fragment and not per plant
  crosses over a few centimetres early or late across one card.

The near and far shader functions take world XYZ in metres. This changed from XZ during review. Culling uses a 3D sphere plus the half diagonal of each populated cell, including elevation differences.
