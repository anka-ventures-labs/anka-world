# People

Skin, hair, eyes and cloth for a skinned character that arrives as a few
painted atlases, and garments cut to its body. Forward+. No character
assets are included.

## What it does

| Part | Model |
| --- | --- |
| Skin | Light wraps round a curve by free path over radius, further for red than for blue (Jensen et al. 2001, skin1: 3.67, 1.37, 0.68 mm). The wrap keeps energy. Two gloss lobes, F0 0.028. |
| Hair | Three fibre lobes after Marschner et al. 2003 in Karis's 2016 fit, along strand directions read from the texture. Cards are cut by alpha with a blended edge, and lit as the scalp under them from either side. |
| Eyes | A cornea of 7.8 mm on a ball of 12 mm for the highlight, and lids that shade the white. |
| Painted cloth | Lambert with GGX, gloss from the source. |
| Garments | Cloth pulled taut round the body, hanging from what holds it out, skinned to the same bones, with a stitched hem at its real size. |

Everything stands in the environment field and in bounced room light like
any other surface. Bind each material, and its `next_pass`, with
`field.bind()` and the room.

## Steps

1. **Maps, once per character.** `tools/person_maps.py SPEC SOURCE OUT` tells
   skin, hair and cloth apart, keeps the source's gloss, finds strand
   directions, spreads hair colour under transparent texels, and removes
   card areas nobody painted. Look at every surface map: cloth in a skin hue
   needs an outline in the spec. Needs numpy and Pillow.
2. **Bake, once per build.** `Person.bake(parts, bone_names, frame, eyes,
   limbs, on, cut)` returns the colour of every vertex (open sky, curvature,
   eyeball, covered), card normals, the iris and the garment. Store it with
   `store_var`. About 0.7 s a character on an M2, 2 s with a garment.
3. **Load.** `Person.material(card, maps, iris)`, `Person.shaded(mesh, part)`
   and `Person.dress(mesh, garment, color)`.

`frame` is `{up, ahead, metre}` in mesh space. A garment is a callback that
draws on a `Drape`: `panel` for a bib and skirt, `belt` for a tie, `strap`
over a shoulder. Heights and widths are metres on that body. Leave the arms
out with `limbs`, or cloth will catch on them.

**Ask the importer for tangents.** `GLTFDocument` invents them when a file has
none, unless given `IMPORT_FLAG_GENERATE_TANGENT_ARRAYS`. Normal maps then
lean about 90 degrees the wrong way, with no warning.

## Cost and fallback

Four textures, one draw per part, one more for card edges and one for a
garment. On an M2 at 1280 x 720, 1.1 ms over standard materials with one
person filling the view, 0.5 ms with a few on a pier, nothing measurable on
a street. The low tier should keep standard materials and need not load the
bake. Version 2 records a surface fingerprint for each part. Rebuild older
bakes. If `shaded` returns its input mesh, keep the original materials for the
whole actor and skip its garment. Where only some actors with the same
bake wear the garment, set the others’ body material `tuck` to zero.

## Limits

- Supply one indexed triangle surface per part with normals, UVs, four or
  eight weights, and a common skin bind order. Split multi-surface meshes
  first. Blend shapes are unsupported. Regenerate after changing bind names,
  frames or cuts, which are separate from the mesh fingerprint.
- Shade is baked at rest. It does not change as an arm covers the chest.
- Garments follow the bones. They do not swing.
- The wrap past the edge of the light is lost where the shadow map already
  calls the skin dark, so back-lit ears do not glow.
- Hair is as good as its cards. A blunt silhouette stays blunt.
- Skin is found by hue. The tool was checked on seven characters and three
  drawn skin tones, not on every complexion or on make-up.

## People from a library of parts

**Unfinished.** Works in pictures and tests, not in a game. The parts come from
`tools/people` and are not in this repository.

```gdscript
var people := People.new("res://people", "game")
var mara := people.person({body = "mara", hair = "long", top = "sweater",
	legs = "blue_jeans", feet = "trainers", hair_color = Color("2a1c14"),
	dye = {top = Color("31456b")}, wear = ["glasses"]})
add_child(mara)
for material in mara.materials(): field.bind(material)
mara.play("Walk")
mara.drive(car, seat, wheel, {radius = 0.18, section = 0.0185, hands = hands, pedals = pedals})
mara.carry(cup, grip, 0.036, {rim = rim, mouth = 0.041})
mara.sip()
```

| File | What it does |
| --- | --- |
| `part.gd` | One body, garment, hairstyle, accessory or set of clips |
| `people.gd` | A person from a description. Hides the skin and cloth that is covered |
| `actor.gd` | Plays clips and solves contacts after them: soles, seat, wheel, pedals, cup, lips, gaze, blinks |
| `props.gd` | A plain cup, chair and car for tests and pictures |

Used from Godot: `Skeleton3D`, `AnimationPlayer`, `AnimationLibrary`,
`SkeletonModifier3D`, `BoneAttachment3D`, `ImporterMesh.generate_lods`.
`TwoBoneIK3D` is not used, because it keeps the twist it finds and has no palm:
here the bar must end up in the palm and each finger closes until its own skin
touches. That is the custom code in `actor.gd`.

Limits: two bodies; an actor's contacts are solved every frame and their cost is
not measured; hair, bag and cloth do not swing; sitting needs a flat seat.
If a part is missing `person()` leaves it out with an error; if the body is
missing it returns null, so keep the old character as a fallback.

## Tests

`tests/anka_actor.gd` (headless) dresses two made bodies of different size and
measures every contact in millimetres. `tests/people_tools.py` checks the
fitting tools on made limbs. Set `ATUM_HUMANS_PYTHON` to a Python with libigl.

`tests/anka_people.gd` (headless) checks shade and curvature against known
shapes and cuts one garment to two bodies in different frames and units.
`tests/person_maps.py` checks the maps on a drawn atlas.
`tests/anka_people_views.gd` needs a GPU: skin returns what paint does, the
edge of the light is red, hair shines across its strands, and a card looks
the same from behind.

`refine.gd` rounds a part seen close up, such as hands on a wheel, by Phong tessellation. It splits the neighbouring triangles too, so the skin does not crack.
