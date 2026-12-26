# weapons

Guns, launchers, thrown things and hand weapons for a game: bullets that take time and fall, actions with rounds in them, blasts with cover,
swings that chain and are parried. No models, sounds, keys or damage. The game says what a hit does. No weapon is named in the scripts: each is a
data sheet, 47 of them in `sheets/`. Models are made with [tools/weapons](../../../tools/weapons/README.md) in the source repository.

| File | Does |
| --- | --- |
| `flight.gd` | Bullets in the air, traced along the way they really take. Also zeroes a sight, spreads a group and says when the crack is heard |
| `action.gd` | Chamber, magazine, bolt, pump, lever or self-loading, single, burst or automatic fire, tubes loaded one by one, revolvers and break-open guns, barrels that spin up |
| `recoil.gd` | How far the gun comes back and the muzzle rises, from momentum |
| `aim.gd` | How somebody holds the gun: brings it to the eye, breathes, wanders, holds the breath, lags behind a turn, is kicked |
| `scope.gd`, `scope.gdshader` | The picture through a telescopic sight: true marks, power, turrets that click, the shadow when the eye is off |
| `wake.gd`, `wake.gdshader` | The bent air behind a bullet, seen from behind the gun |
| `impact.gd`, `surfaces.json`, `impact.gdshader`, `impact_mark.gdshader` | What one sees where a shot or a blade lands: dust, chips, sparks, a column of water, and a mark that stays |
| `report.gd` | How a shot is heard: one's own, somebody else's near or far, the crack before the bang, automatic fire, and what was hit |
| `hands.gd`, `holds.json`, `hands.gdshader` | Two arms that hold a weapon and work it, from joints measured on photographs. The arms are in `assets/hands` |
| `belt.gd` | The belt of a machine gun: it feeds, shakes, runs out, is changed with its box and drops its links |
| `jolt.gd` | What a body feels besides the kick: the stop of a blade that bites, a blow taken, an explosion near or far |
| `trail.gd` | The smoke a rocket leaves behind |
| `moves.gd` | Every working part of a model, moved to match the action, by tracks in the sheet |
| `thrown.gd` | Grenades, launched rounds and rockets: arcs, bounces, rolling, sticking, fuses, thrust, and the arc for an aiming line |
| `lands.gd` | What comes of a shot, a blade or a grenade: whoever is hit feels it, a mark is left, it is heard. Connect your weapons to this |
| `blast.gd` | Who is reached by a blast and how much cover helps, the pieces that a grenade throws, and whom a flash blinds |
| `burst.gd`, `burst.gdshader` | How it looks: flash, fireball, dust, smoke that hides |
| `blade.gd`, `swings.json` | Swings of knives, swords, clubs, poles and pairs: rows that chain, what they strike, guard and parry |
| `flash.gd`, `flash.gdshader` | The flash at the muzzle and its light, for one frame |
| `cases.gd` | Spent cases: thrown, falling, bouncing, lying there. One mesh for all, no bodies |
| `dot.gdshader` | The glass of a red-dot sight. The dot lies on the bore's line wherever the eye is |
| `sheets/` | A sheet for each weapon. Every number names its source, or says STAND-IN or ESTIMATE. `sheets/ak.json` is a good one to start from |

```gdscript
var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(".../sheets/bolt_300wm.json"))
var gun := Action.new(sheet)
var kick := Recoil.new(sheet.hold)
var flight := Flight.new()

func _ready():
	flight.air = Flight.air_at(2.0)                       # a winter evening
	elevation = flight.zero(sheet.load, sheet.body.zero, sheet.body.sight)
	flight.struck.connect(func(shot, hit): ...)           # hit.collider, .position, .energy, .direction
func _physics_process(dt):
	gun.tick(dt)
	kick.tick(dt)                                         # add kick.rise and kick.turn to the view, kick.back to the gun
	flight.tick(dt, get_world_3d().direct_space_state)
func _on_trigger():
	if not gun.trigger(): return
	gun.work()                                            # by hand, when the player does it
	kick.kick(sheet.load, sheet.body.mass, sheet.body.length)
	var eye := camera.global_basis
	var bore := (-eye.z).rotated(eye.x, elevation)
	flight.fire(camera.global_position - eye.y * sheet.body.sight, Flight.scatter(bore, sheet.body.group, rng),
		sheet.load, mask, [shooter.get_rid()])
```

A gun with more than single fire goes by its signals, since later rounds come from `tick`. This is the whole of an automatic one:

```gdscript
gun.mode = 1                                          # which of sheet.feed.modes: 1 round, 3 for a burst, 0 while held
gun.fired.connect(func(): flash.fire(); kick.kick(...); flight.fire(...); voices.play("shot_556", 88.0, muzzle))
gun.ejected.connect(func(live): if not live: cases.throw(port.global_transform))
cases.landed.connect(func(at, speed): if speed > 1.0: voices.play("case_fall", 62.0, at))
func _on_pressed(): gun.trigger()
func _on_let_go(): gun.release()
# each physics frame: gun.tick(dt), kick.tick(dt), flight.tick(dt, space), cases.tick(dt, space)
```

`Flash.new(metres, strength)` goes on the model's `Muzzle` node, `Cases.new(sheet.case)` anywhere in the tree. `tests/anka_weapons_range.gd`
is a complete example that runs.

A model with nodes named `Bolt`, `Magazine` and `Trigger` follows the action:

```gdscript
var moves := Moves.new(model, {"lift": 50.0, "draw": 0.1, "drop": 0.2, "pull": 12.0})   # degrees and metres
moves.pose(gun.doing, gun.phase(), 0.4, held)         # every frame. held keeps the trigger back
left_hand.position = rest + moves.shift("Magazine")   # a hand that goes with it
```

A magazine that rocks out takes `rock`, degrees. A `Selector` follows `moves.mode = gun.mode` with `select`, degrees for each mode. A sheet may carry
these under `moves` for the model it was set on, and `eject` there for `Cases.away`: some guns throw their cases forward.

`tools/weapons/` in the source repository makes such a model from an openly licensed one.

Metres, seconds, kilograms and radians, +Y up. `bc` is the ballistic coefficient as printed on the box, in lb/in2.

### How it feels

```gdscript
var aim := Aim.new(sheet, model)                       # the model has Eye, Grip and Shoulder
var scope := Scope.new(sheet.scope); canvas_layer.add_child(scope)      # if sheet.has("scope")
var wake := Wake.new(); add_child(wake)                # one for the whole scene
# each frame. `turned`: how far the player turned the look this frame, right and up, in radians
aim.aiming = right_button; aim.stance = Aim.RESTED; aim.speed = walking_speed
aim.tick(dt, turned)
var by := aim.moved(); yaw -= by.x; pitch += by.y      # the part of a climb that stays
scope.look(camera, aim, 75.0, dt)                      # without a scope: camera.fov = aim.field(75.0, 50.0)
camera.global_transform = head * aim.through(scope.shown)               # without: aim.view()
model.global_transform = head * aim.gun()
model.visible = scope.shown < 0.5
wake.tick(dt, camera, flight.wind)                     # after flight.tick
# when the gun fires, before anything else moves
var place := head * aim.gun()
var way := scope.bore(place.basis, zero)               # zero = flight.zero(sheet.load, sheet.body.zero, sheet.body.sight)
# without a scope: var way := (-place.basis.z).rotated(place.basis.x, zero)
wake.follow(flight.fire(place * (aim.points.Eye - Vector3(0, sheet.body.sight, 0)), way, sheet.load))
aim.fire(randf_range(-0.6, 0.6))
```

`aim.steady = true` holds the breath: the wander falls to about a fifth for six seconds, then it goes by itself with a gasp and is not held again before `steady` was false. `aim.stance` and `aim.effort` count too, and `aim.air` says what is left. It says `held` and `let_go(spent)`.
Aim replaces a `Recoil` of your own, do not tick both. `aim.nudge(Vector2(0.35, -0.25))` is a hand that works a bolt. `aim.feel` is how much more a kick shows than momentum
gives, from `hold.feel` in the sheet: a screen cannot push a shoulder. `Scope.clicks_for(flight, sheet, metres, crosswind)` gives the clicks up and right for a distance.
`scope.zoom(1)`, `scope.dial(1)`. Work a bolt when the player lets go of the button and not at the shot: then whoever holds it sees the hit through the scope.

`tools/weapons/range.gd` in the source repository is a range to play on with all of it.

### Hands

```gdscript
var hands := Hands.new(); add_child(hands)
hands.wear("res://assets/hands/field")                 # or denim, gloves
aim.hip.z += hands.learn(model, sheet, "ak").nearer    # while loading, with every part at rest and a folding knife open
hands.take(model)                                      # take(null): the arms go down out of sight
# each frame, after gun.tick and moves.follow
model.global_transform = head * aim.gun() * hands.present(dt, gun)      # brings a gun up to be loaded
hands.eager = aim.aiming                               # the finger goes to the trigger, else it lies along the gun
hands.tick(dt, head, gun, trigger_held)                # last. A hand weapon: hands.tick(dt, head)
```

The model needs `Grip`, and for more than a fist `Fore`, `Trigger`, `Shoulder` and the parts that are worked, as `tools/weapons/README.md` names them. An exported game needs `*.bin` and `*.json` of
`assets/hands` in its `include_filter`, or the player has no arms.

Fingers start from the angles in `holds.json`, which come from `tools/weapons/hand_poses.json` in the source repository: the middle of up to 40 hands for each kind of hold. A joint may end 15 degrees from
there until it touches the weapon's mesh, 40 where no photograph shows it, and opens further where the weapon is thicker: half of the measured hands have a joint beyond 15, 31 at the most. A pair is learnt with `learn(model, sheet, id, second)`. For things to throw set `hands.carries = false` if the game moves them, or call `hands.hurl()` and listen to
`let_go(place)`. `hands.short` says how far an arm falls short; then it sinks out of sight. A model whose string is wound may have the nodes `Windlass` and `Ropes`: a hand brings them for the
reload and takes them away again. `hold.hip` in a sheet, metres right, up and back from the eye, says where a gun is held that belongs elsewhere at the hip, as a minigun does.

### Where it lands

```gdscript
Impact.prepare()                                       # while loading: the picture of noise it shares with Burst
var impact := Impact.new(); add_child(impact)          # one for the whole scene
func _on_struck(_shot, hit):                           # flight.struck. hit.kind of a blade as a last argument: cut, thrust, blunt
	impact.strike(hit.position, hit.normal, hit.direction, hit.energy, surface_of(hit.collider), hit.collider)
```

`surfaces.json` has stone, concrete, brick, plaster, metal (sheet), steel (a thick plate), wood, earth, soil, sand, grass, water, glass and cloth_body, which is dust and cloth and no blood.
A game adds its own: `impact.surfaces.tile = {"like": "plaster"}`. An unknown name looks like stone and warns once. Lengths and counts grow with the cube root of the energy.
Marks follow the body that was hit and go with it, 160 at most, the oldest first. They are quads and not Decals, which the Compatibility renderer does not draw. `impact.wind`, `impact.ground` (the
mask of what bits fall on), `impact.clear()`. For slow motion `set_process(false)` after `add_child`, and `tick(dt)`.

### Blows, blasts and a rocket's smoke

```gdscript
var jolt := Jolt.new()                                 # jolt.strength = 0 for players whom it makes sick
blade.struck.connect(_on_cut)                          # jolt.blow(hit.energy, head.basis.inverse() * hit.direction)
jolt.blast(ear.distance_to(at), sheet.blast.radius)    # when it goes off. Felt when the wave arrives
# each frame
blade.tick(jolt.slow(dt), head, space)                 # stands nearly still for 0.02 to 0.09 s when it bites
jolt.tick(dt)
camera.global_transform = camera.global_transform * jolt.view()
```

`var trail := Trail.new(); add_child(trail)`, then `trail.follow(item, sheet.trail, sheet.throw)` for a thrown item whose sheet has `trail`, and `trail.tick(dt)` after `thrown.tick`.

### Belts and folding knives

```gdscript
if sheet.has("belt"):
	belt = Belt.new(gun, sheet); model.add_child(belt); root.add_child(belt.links)
belt.tick(dt, space)                                   # each frame after gun.tick(dt)

moves.open = 1.0                                       # a knife that comes out folded
moves.flip(true)                                       # out by its spring, false: folded by hand. Returns the seconds it takes
moves.tick(dt); moves.pose("", 0.0)                    # each frame
```

### How it sounds

```gdscript
var report := Report.new(); add_child(report); report.setup(bank)      # in this order. assets/sounds/guns is such a bank
report.air = flight.air; report.prepare(sheet)         # while loading
report.listen(camera.global_transform)                 # each drawn frame
report.shot(sheet, muzzle, way, own)                   # own: the player's
report.strike(surface, place, energy, glance)          # each hit. glance 0 to 1 is optional, for a ricochet
report.near("bolt_open"); report.at("case_fall", place)                 # nothing happens for a name the bank lacks
report.room = 0.0                                      # open field, to 1 in a narrow street or a hall
report.walls = func(place): return 0.0                 # to 1 behind a shut house
report.duck(&"Birds")                                  # a bus of the game that goes quiet for a moment after a loud shot. Not Master
```

Everything comes when its sound arrives: a hit after the way back, and beside the way of a fast bullet its crack before the bang. Far shots lose their treble. `report.played` says what
starts now, for subtitles and for creatures that hear. It runs by itself; for slow motion `set_process(false)` and `tick(dt)`. If walls should stop a crack, set `report.cracks = false` and connect
`flight.cracked` to `report.crack`.

### Other actions

What a gun is follows from `feed`: `tube` (one round after the other, broken off by a pull), `chambers` (revolver, break-open, launcher), `caseless`, `holds_open`,
`spin_up` and `barrels`. The head of `action.gd` has them all. A gun without `self_loading` waits for `gun.work()`. `flight.volley(...)` fires a load of `pellets` with its
`spread` or fixed `pattern`, and `load.reach` ends a shot early. `Cases.new(sheet.case, 60, 1, sheet.get("hull", {}))` gives shotgun shells their plastic.
`moves.follow(gun, held)` does all that `pose` needs, once a frame.

To reload by itself, listen to `ran_dry`. While `fired` goes out a self-loading gun, a revolver or a launcher is still busy and refuses. For a saved game `gun.saved()` and `gun.restore(data)` keep rounds, spent cases,
the selector and a bolt that stayed back. Connect methods, not lambdas that hold the gun or the blade: those would never be freed.

### Where it lands

```gdscript
var lands := Lands.new()
add_child(lands)
lands.impact = impact; lands.report = report; lands.walls = layer_of_what_breaks
flight.struck.connect(lands.shot)
blade.struck.connect(lands.cut); blade.began.connect(func(_kind, _index): lands.swing())
window.broke.connect(lands.broke)
lands.landed.connect(func(blow, came, surface): ...)   # points, blood, who did it
```

It knows neither people nor walls nor cars. [blow.gd](../blow.gd) says how whatever is hit is told, and [matter.json](../matter.json) what it can be made of. Something of your own feels blows with
`Blow.feel(body, me)` and a function `struck(blow)`. For towns and cars that stop bullets see `solid.gd` and `hulls.gd` in [streets](../streets/README.md).

A fragmentation grenade throws 1,200 pieces, a ray for each: 4.7 ms once on the cloud machine, 11 among a hundred parked cars. Of those that land 24 leave a mark, by chance, at most 8 on one body. In twenty throws among standing men nearly all were out of action at 5 m, a quarter at 14 and nobody at 17. Published
are 5 m lethal and 15 m dangerous, and neither was used to choose the pieces.

### Thrown and launched

```gdscript
Burst.prepare()                                        # once while loading: the picture of noise all bursts share, about 10 ms
# The last place is one surely in the open: a hand that is inside a wall then throws from this side of it. Then thrown.tick(dt, space).
var item := thrown.throw(hand.global_transform, aim, sheet.throw, [me.get_rid()], my_velocity, eye.global_position)
thrown.lost.connect(func(item): free_the_model_of(item))
model.global_transform = item.place                                                             # each frame
thrown.went_off.connect(func(item, at, normal):
	var look := Burst.new(sheet.burst); add_child(look); look.go(at, normal)
	lands.bang(sheet, at, normal))                     # or Blast.reach() and Blast.fragments() for whoever wants to say themselves who is hurt
var arc := thrown.path(hand.global_transform, aim, sheet.throw, 2.0, space, [me.get_rid()], my_velocity, eye.global_position)   # an aiming line, not every frame
```

`throw` fields: `speed`, `up`, `radius`, `bounce`, `grip`, `roll`, `fuse`, `impact {arm}`, `sticks`, `thrust {push, delay, time}`, `drag`, `nose`, `axis`, `stays`. `blast`: `core`, `radius`, `behind`. `breaks` is what a wall feels: J at one
metre. What bursts has `fragments` {many, mass, speed, slows} and `pressure`, the wave without them: `blast` is then for a game that wants one radius for all of it.
Each script's head explains them. A launcher has `feed` and `throw`: its `Round` flies as a thrown item. Sheets also name sounds: `sound` (the shot or the bang),
`shot` (a launcher's), `loop` (while smoke pours), and `behind` is a rocket's burst `away` metres behind the node `Vent`. What lies or sticks rides lifts and trucks. `thrown.drop(item)` when one is picked up or its smoke is over; above
`thrown.most`, 64, the oldest dud or can that went off goes by itself, even if a can still smokes, but never one that can still go off, and `lost` says so. For a flash call `Blast.dazzle` and not `reach`. `burst.veil(eye, target)` says how much smoke hides.

### Hand weapons

```gdscript
var blade := Blade.new(sheet, JSON.parse_string(FileAccess.get_file_as_string(".../swings.json")))
blade.struck.connect(_on_struck)                       # a method, not a lambda that holds the blade: that would keep it alive
blade.tick(dt, eye.global_transform, space, mask, [me.get_rid()])
model.global_transform = eye.global_transform * blade.pose()     # pose(1) for the second of a pair
blade.attack()                                         # or "heavy". Early presses are remembered
blade.guard(on)                                        # blade.blocks(their_place - my_place), blade.parrying(), blade.stop()
```

A sheet has `set`, `kind`, `blade {base, tip}` and `body {mass, length, balance}`. The model lies with its grip at the origin, tip to -Z and edge to -Y. Heavier weapons swing slower.

- In cuts and blows a pole's shaft strikes too, `blunt` and with less energy. If blade and shaft meet somebody in the same look, the blade counts.
- `parrying()` is true for a moment once the guard is up, 0.10 to 0.18 s after the press. It needs a press, and half a second's rest before the next one, so tapping does not
  parry everything. A held guard blocks.
- Whoever a swing begins inside of is struck once, when the point that is in him goes fastest, so a stab at arm's length has its force. What is nearer along the weapon is
  struck first: a wall before whoever stands behind it, if the game calls `stop()`.
- Hitboxes that are `Area3D`: set `blade.areas = true` and give `tick` a mask that holds only them.

## How it works

- **Not physics bodies.** Godot caps a body at 500 m/s, and one without continuous collision went through a 2 cm wall at 50 m/s.
  A bullet here is a point moved by Runge-Kutta and traced with one ray per 1/60 s, over which its way sags 0.3 mm.
- **Drag** is the G1 or G7 table of the Ballistic Research Laboratory, scaled by the bullet's coefficient and the air.
- **Kick** is momentum over the gun's mass. `gas` is 1.75 for a bare rifle (SAAMI) and 0 where a suppressor holds the gas back.
- **The crack.** Set `flight.ear` to the listener. `cracked` gives the place it left and the wait. A suppressor quiets the
  muzzle, not the crack. For all other sounds use `flight.lag(from, to)`.

## Checked against

`tests/anka_weapons.gd` holds two unlike loads and climates to py-ballisticcalc 3.1.1, run apart from this code: time and speed
within 0.4 percent, drop within 0.8 percent, wind within 1 percent. The rifle goes below the speed of sound at the published
1,286 to 1,289 m. It gives the same hole at 24, 60 and 144 frames a second and in one long stall.

`tests/anka_weapons_range.gd` fires a dressed model through all of it, down the sight and from the side, and records a film with its sound.
It fails unless rounds, bullets, holes and cases agree. `tests/anka_blades_range.gd` and `tests/anka_thrown_range.gd` do the same for the others.
`tests/anka_blades.gd` holds that every swing of every weapon meets somebody straight ahead, from 0.5 m away (clubs 0.7 m) to the reach it is made for, and `tests/anka_thrown.gd` that a throw lands in the same place at
24, 60 and 144 frames a second and in one long stall.

## Cost and limits

A falling case took 2 to 3 µs a frame in a headless run on a cloud machine, with nothing near it to hit. The flash is four see-through planes and one light without
shadows, for a frame. Neither has been measured on a Mac or a phone.

- The rate of fire is right at any frame rate, but rounds that fall in the same frame leave from the same place.
- A reload takes the same time whether the chamber is empty or not.
- What lies on a truck never slides, however hard it brakes. A moving deck made of a triangle mesh can pass over a thing in the air.
- Bullets meet bodies, not `Area3D`, and a blast finds areas only if asked to (the last argument of `Blast.reach`). For hitboxes made of areas use bodies on a layer of their own.
- Turning barrels held on the sky for ten seconds keep some 470 bullets in the air, 6 ms a frame on a busy cloud machine. Shorten `flight.reach` or `life` for them.
- A belt shakes with the shots but does not swing when the player turns: 32 µs a frame while firing. There is no recording for spinning barrels.
- Thrown things: 14 to 36 µs an item and frame in the air and 3 µs at rest, a prediction 2 to 5 ms, a burst 0.1 to 0.3 ms, on a busy cloud machine. Every ground bounces alike. Smoke casts no shadow.
- Hand weapons: 1 µs at rest, up to 0.2 ms a frame while a swing can hit. Things thinner than 4 cm can slip through. The poses are ESTIMATES, no film was compared.
  A person made of several bodies is struck once on each.
- How cases are thrown, how they bounce and how the flash looks are by eye. No photograph or film has been compared yet.

About 6 µs per bullet and frame on an M2, and 2 ms to zero a sight at 800 m, so do that once.

- A bullet stops at the first thing it meets. Going through, glancing off and slowing in a material come next.
- No spin drift (about a hand's width at 1,000 m) and no turning of the earth. Wind and air are the same everywhere.
- Colliders stand still within a frame. Something crossing at 10 m/s moves 17 cm in one.
- Start the bullet at the eye, less the height of the sight, unless the host makes sure no wall stands between eye and muzzle.
- Exclude the shooter's own bodies. A shot inside a solid shape hits it at once, with a zero normal.
- The last ray ends at `reach` metres or `life` seconds, whichever comes first.
- `hold`, bolt and reload times are estimates and marked so. How a stance moves the shooter is for the game to say.
- How much a gun wanders, how long a breath lasts, how a kick shakes and how strong the marks and the wake are drawn are ESTIMATES. Nobody has judged them on a real screen yet.
- The picture through a scope is the whole screen. Beside the eyepiece it is black, where a real eye still sees the world. Two pictures at once would cost the scene twice.
- The marks of the scope hold at every power. Its picture copies the screen once a frame, and so does the wake.
- Hands: 40 to 50 µs a frame for both arms on a cloud machine, 60 to 530 ms to learn a weapon, so do that while loading. Swords, bats, poles and grenades start from STAND-IN poses of other things, a joint is
  measured to some 10 degrees, and how a bolt, a magazine or a shell is taken is an ESTIMATE. In wide swings of swords, clubs and poles the wrist bends far more than a real one. No hand pulls the pin of a grenade. Only men so far.
- Sound: 20 to 230 µs a shot and 20 to 50 µs a frame for one automatic gun, 1 ms for thirty at once with single frames up to 8 ms, headless on a cloud machine. `prepare` takes 1 ms for a rifle and 17 ms for turning
  barrels. The order of crack and bang is held to field recordings within 4 ms. All levels are ESTIMATES and nobody has listened yet. How loud a sound is is set when it starts. There is no ricochet, silenced gun or .50 in the bank.
- Impacts: 0.9 to 1.5 ms of script for nine pellets in one frame, 0.4 to 1.2 ms a frame under automatic fire and 5 µs at rest, on a busy cloud machine. Four draws at most. The graphics card was not measured.
  All but the size of holes in stone is an ESTIMATE by eye. Bits know one ground and fly through other walls, wood is taken to be grained upwards, and a mark sinks in where the drawn mesh stands proud of its collider.

First used in Veil of the Mandate, where it replaced an instant ray.

### Eruption

`eruption.gd` draws rolling flame, soot, dust and bouncing flecks. Set `floor_y` to road height, add the node to the tree, call `go(point, normal)` for a blast or `crash(point, velocity, severity)` for a crash (m/s, severity 0 to 1), then `tick(dt)` each frame until `finished`. One instance per simultaneous event. Prepare the shared FastNoiseLite field once with `Eruption.prepare()`. In a cloud headless run it took 31–36 ms to prepare and 54–63 ms for 370 ticks in total. Drawing costs have not been timed on target hardware.

All art and timing are estimates by eye. Flecks bounce on a horizontal plane only. The additional effects do not affect gameplay, visibility calculations or cover. In the range, `--impact-fx` replaces only the explosive fireball and adds flecks. The regular Burst keeps its smoke, dust, light and flash. Run `godot --headless --script tests/anka_eruption.gd` without built weapon models to check both paths.
