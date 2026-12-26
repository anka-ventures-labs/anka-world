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
| Mouth | Teeth, gums and tongue behind the lips, one more draw call. The lower set goes with `jaw`. Light fades towards the throat, given by COLOR.r. |
| Painted cloth | Lambert with GGX, gloss from the source. |
| Garments | Cloth pulled taut round the body, hanging from what holds it out, skinned to the same bones, with a stitched hem at its real size. |

Everything stands in the environment field and in bounced room light like
any other surface. Bind each material, and its `next_pass`, with
`field.bind()` and the room.

## Seen in passing

Somebody behind glass, on a scooter or across the street needs none of the above. `seated.gd` draws one still mesh with one picture, in one draw, and only the head
turns. `tools/people/seat.py` makes it from a rigged person and a pose: see [tools/people](../../../tools/people). Ten drivers are ready in
[assets/people/rocketbox](../../../assets/people/rocketbox).

```gdscript
driver.open("res://assets/people/rocketbox/f05")
driver.position = eyes    # the origin is between the eyes, -Z is ahead
driver.look(0.4)          # radians to the left
```

## Standing about

`standing.gd` draws somebody who looks round, talks or takes a picture as a real person did when it was recorded: one mesh, one draw, bent on the graphics card. `visitors.gd` puts several on
the ground, solid for who walks. Ten are ready in [assets/people/lookout](../../../assets/people/lookout). They hold up from three metres on. Between this and the player's own company
lies whoever is seen close: use the skinned character above for that.

```gdscript
visitors.set_down(rows, "res://assets/people/lookout", town.footing)     # [{"at": [x, z], "yaw": 0, "who": "f17", "habits": {"look": 2, "picture": 1}}, ...]
visitors.step(delta, camera_position)
```

Six who sit are in [assets/people/chairs](../../../assets/people/chairs): `visitors.gd` takes them too. Their hips are over the origin and their seat is 0.46 m high.

## A place that fills and empties

`gathering.gd` holds the people of a beach, a park or a market together with what they bring. When it is full, most are there, in the evening and in the rain nobody. They come and go only where the
camera does not look, in groups that belong together, so nobody sits on a chair that has gone. What stands there is solid, and gone as well.

```gdscript
gathering.set_down(plan, "res://assets/people", town.footing)     # tools/people/gathering.py makes a plan of what an aerial photograph shows
gathering.step(delta, camera, Gathering.full(hour, rain))
```

Malibu's beach with 170 people, 32 parasols and 280 other things costs 0.4 to 1.6 ms a frame on an M2 and 0.2 ms of a processor, and takes 0.9 s to set down.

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
mara.play("TurnLeft")                  # turns the actor itself, see `walks`
mara.sit_down(chair)                   # from standing before it; stand_up() again
mara.mingle("talk", "Listen", Vector2(1, 4))   # in company; "idle", "sit idle"
mara.feel("smile", 0.5); mara.speaking = 1.0; mara.look(friend.global_position)
```

A library can bring whole looks along (`looks.json`). `like` starts from one of them, and
what else is said changes it. `man` is who comes when a game just wants a man:

```gdscript
add_child(people.person({like = "man"}))
add_child(people.person({like = "man", over = "bomber", dye = {top = Color("7a2f2a")}}))
```

Somebody in the scene changes where they are, in one call:

```gdscript
await people.change(theo, {top = "oxford", over = null, dye = {top = Color("8fa9c8")}, wear = ["cap"]})
await people.change(theo, {hair = "long", hair_color = Color("5a3a22")})
```

Only what is named changes, `null` takes a thing off, dyes are changed one by one, and `wear`
is the whole new list. Clip, gaze, mood, held things and a seat or wheel go on. The new
things are made in a thread (without a screen on the main one, as Godot's stand-in renderer is not made for two), then all of them change in one frame. It returns true when they have it on, false
when a later change overtook it or the person has left. Bind the place's light to the new
`materials()` when the actor says `dressed`. Render layers, visibility range and what a game
hung on the skeleton itself stay. The body, its moves and its seed belong to the person.
There is no motion of dressing: `PutOnJacket` is a clip, change the clothes near its end.

Clothes go in slots, from the skin out: `under`, `feet`, `legs`, `top`, `over`,
`bag`. What an outer garment covers of an inner one is left out. A strap lies
over whatever is worn, a watch under a long cuff is not drawn, and hair lies
flat below the rim of a cap. `dye` recolours a slot or a piece; where a library
has `NAME_plain_albedo` the dye goes over that, free of captured light. Open
edges of cloth are turned in when a library is packed, so they have thickness. A
shirt that goes into trousers is a garment of its own in slot `under`; under an open
coat the first 14 mm keep their place, so a collar beside a lapel has one line.

### Motion

174 clips for each of two sets, `f` and `m`, one skeleton for everybody.
`moves` holds what is known of each: `loop`, `group`, `stride` and `speed`,
`stand`, `seat`, `turns` and `goes`, `climb`, `source`.

| Kind | Clips |
| --- | --- |
| Standing | Idle, IdleShift, IdleLong, IdleWait, IdleImpatient, IdleNervous, IdleAngry, Breathe, LookAround, LookAround2, Stretch, Yawn, Cough, DustOff, RollHead, ScratchHead, ShakeArms, ShakeLeg, TouchFace, TouchHair |
| Talking | Talk, Talk2, Talk3, TalkRelaxed, TalkRelaxed2, TalkAngry, TalkCool, TalkExcited, TalkNervous, TalkSad, TalkSure, PresentLeft, PresentRight |
| Listening and answering | Listen, Listen2, ListenRelaxed, ListenAngry, ListenExcited, ListenNervous, Agree, Agree2, Disagree, Disagree2, Shrug, Shrug2, Think |
| Company | Wave, WaveBig, InviteSit, ShakeHands, HighFive, Bow, LaughSoft, Laugh, LaughHard, Clap, ClapHigh, Cheer, Cheer2, CheerShort, Cheer4, Cheer5, Dance, DanceCool, DanceSilly, DanceWild |
| Things in hand | PhoneTalk, PhoneTalk2, PhoneListen, PhoneText, Photo, ReadPaper, WriteNote, Umbrella, HoldBag, Trolley, Drink |
| Work and home | WorkTable, WorkBench, TakeFromTable, LeanTableIn, LeanTable, LeanTableOut, Sweep, Vacuum, WashWindow, Stir, Chop, WriteBoard, HangPicture, BrushTeeth, CombHair, PutOnJacket, PickBox, PickLow, Push |
| Doors | Door, DoorIn, Knock, ListenAtDoor |
| Going | Walk, Stroll, WalkSlow, WalkFast, WalkCool, WalkBack, WalkSide, CarryWalk, Sneak, Jog, Run, Sprint, StairsUp, StairsDown, Jump, Leap |
| Changing | WalkStart, WalkStop, WalkToRun, RunToWalk, RunStart, RunStop, TurnLeft, TurnRight, TurnBackLeft, TurnBackRight, TurnLeftGo, TurnRightGo, TurnBackLeftGo, TurnBackRightGo, Pace |
| Seated | Sit, SitShift, SitRelaxed, SitWait, SitThink, SitShrug, SitCough, SitLook, SitRollHead, SitScratchHead, SitTouchFace, SitTouchHair, SitYawn; at a table Seat, SeatShift, SeatRelaxed, SeatWait, SeatThink, SeatLook, Eat, EatSoup, Sandwich, Type, Piano |
| Down and up | SitDown, SitDownLeft, SitDownRight, Rise, RiseLeft, RiseRight, BoardIn, BoardOut, CrouchIn, Crouch, CrouchReach, CrouchOut, SitFloor, LieDown, Lie, GetUp, GetUpQuick, GetUpSide, Yoga |

- Clips that go somewhere (`turns`) carry the actor by Godot's root motion. Set
  `walks = false` and read `went()` to move a body of your own instead.
- LieDown, Lie and GetUp are one capture and fit end to end without moving the actor.
- StairsUp and StairsDown: the game moves the origin along the line through the
  treads and gives `floor_at` the treads. Feet land where they land on a tread;
  the captured steps were about 13 cm by 45 cm.
- Things in hand and tools are not in the clips. Give them with `carry`, `reach`
  or on the hand bone.
- Eating, home work and a few greetings were mimed standing. Their upper body
  sits on the legs of Seat or Idle. No swimming, cycling or hugging.
- A body with `measures.bearing` stands and walks as its owner does: trunk, neck and collarbones are turned by the difference between them and the middle of the `Idle` clip, at most 14 degrees, while head, arms and feet keep the way they point. It fades out as somebody bends down or sits. Bodies without it hold themselves as whoever was captured. Ten turns of a bone for each actor and frame.
- `measures.lids` is how far down somebody's lids rest, in shares of a blink; blinks go on from there. Without it they rest open.
- `speaking` moves the mouth without listening to any sound.

| File | What it does |
| --- | --- |
| `part.gd` | One body, garment, hairstyle, accessory or set of clips |
| `people.gd` | A person from a description. Hides the skin and cloth that is covered |
| `actor.gd` | Plays clips and solves contacts after them: soles, treads, seat, lap, wheel, pedals, cup, lips, gaze, blinks. Turns, sits down, gets up, idles |
| `hair.gd` | One damped spring that lets long hair trail behind the head |
| `props.gd` | A plain cup, chair, car and flight of stairs for tests and pictures |

Used from Godot: `Skeleton3D`, `AnimationPlayer`, `AnimationLibrary`,
`SkeletonModifier3D`, `BoneAttachment3D`, `ImporterMesh.generate_lods`.
`TwoBoneIK3D` is not used, because it keeps the twist it finds and has no palm:
here the bar must end up in the palm and each finger closes until its own skin
touches. That is the custom code in `actor.gd`.

### In a game that interrupts them

- **Loading.** `await people.prepare(look)` loads somebody without stopping the game; `person(look)` then hands them over. `godot/pack.gd ... game texture.`
  writes the pictures compressed for the graphics card. Without that, the first person stops the game for seconds while pictures are unpacked.
- **Answers.** `finished` names what ended: a clip, `PickUp`, `PutDown`, `Drop`, `Sip`, `SitDown`, `Rise`, or the same with ` stopped` if something else came between.
- **Changing one's mind.** Any standing clip gets a seated person up, `drive`, `board` and `stand_up` let go of wheel and pedals, and what is carried stays in the hand.
- **One of many.** Everybody blinks and idles in a rhythm of their own. `seed` in the description, or `seeded(n)`, repeats one.
- **Riding.** `drive` sets `ride`; for a passenger set it to the car, so that long hair hangs still in it.
- **Ground.** With `floor_at` a standing person puts each foot on its own step.
- **Many people.** `care` is `AUTO`: everything within `near` metres, less beyond, almost nothing out of view. `FULL`, `LIGHT` and `HIPS` fix it.
- **Pictures and pauses.** `snap()` jumps to where a motion is going. Nothing moves while the game's time stands still.
- **Things in both hands.** `sip` and `sip_at` take a `side`.

### Hair

A hairstyle is a `cap` and `ribbons`. The cap is the captured surface with the
photographed hair on it, cut out along its strands at the hairline. The ribbons are
cards over it: tufts for short hair, long strips for long hair, and thin ones across
the hairline. `tools/people/cards.py` makes both. The material is told that hair is
`grown`: tangents run along the strands, `COLOR.g` is the lightness of a card,
`COLOR.b` how much it swings, and the red of the surface map the lightness round about,
which a new colour evens out so grey hair can be made dark. `loose` (0 to 1) scatters
the shine of short or curly hair. Light that only grazes hair fades out before the
shadow map's edge, which would otherwise cut a bright patch out of a shaded crown.
Below an alpha of `cut` the cap is as dense as it says, so hair can thin out over skin.

Game version, triangles: short 3,600 and 6,396; long 3,200 and about 6,900. Cards are
never simplified. They come in order of importance and a distance level is the first
half, sixth or thirtieth of them, over a cap that keeps the volume.

Both layers are drawn twice, once cut out and once blended for the soft edge, so hair
costs four draws and two layers of blending near the edges. Not measured on a GPU.
Alpha to coverage would save the second pass, but only with MSAA, and nothing here can
count on that. Alpha hash was left out because it needs TAA to settle.

Long hair trails by up to 7 cm at the tips. The shader takes out any part of the move
that points into the hair's own surface, so it cannot enter the body and needs no
colliders. It does not fall forward over a shoulder or lift in wind. Set
`swing = false` in the description, or `on = false` on the person's `Hair` node.

Limits: two bodies; an actor's contacts are solved every frame and their cost is
not measured; bag and cloth do not swing; sitting needs a flat seat.
If a part is missing `person()` leaves it out with an error; if the body is
missing it returns null, so keep the old character as a fallback.

## Tests

`tests/anka_actor.gd` (headless) dresses two made bodies of different size and
measures every contact in millimetres. `tests/anka_garments.gd` (headless)
checks turned edges, straps, cuffs and caps. `tests/people_tools.py` checks the
fitting tools on made limbs. Set `ATUM_HUMANS_PYTHON` to a Python with libigl.

`tests/anka_hair.gd` (headless) checks the spring at three frame rates, a jump and a
stall, that a distance level keeps whole cards, that both layers of hair get their
settings, and that an expression leaves the normals of the rest of the head alone.

`tests/anka_people.gd` (headless) checks shade and curvature against known
shapes and cuts one garment to two bodies in different frames and units.
`tests/person_maps.py` checks the maps on a drawn atlas. `tests/stand_person.py` and `tests/anka_visitors.gd` check who stands about, and `tests/anka_visitors_views.gd`, which needs a GPU, that nobody leaves their way
between two recorded frames.
`tests/anka_people_views.gd` needs a GPU: skin returns what paint does, the
edge of the light is red, hair shines across its strands, and a card looks
the same from behind.

`refine.gd` rounds a part seen close up, such as hands on a wheel, by Phong tessellation. It splits the neighbouring triangles too, so the skin does not crack.
