# weapons

Guns, launchers, thrown things and hand weapons for a game: bullets that take time and fall, actions with rounds in them, blasts with cover,
swings that chain and are parried. No models, sounds, keys or damage. The game says what a hit does. No weapon is named in the scripts: each is a
data sheet, 45 of them in `sheets/`. Models are made with [tools/weapons](../../../tools/weapons/README.md) in the source repository.

| File | Does |
| --- | --- |
| `flight.gd` | Bullets in the air, traced along the way they really take. Also zeroes a sight, spreads a group and says when the crack is heard |
| `action.gd` | Chamber, magazine, bolt, pump, lever or self-loading, single, burst or automatic fire, tubes loaded one by one, revolvers and break-open guns, barrels that spin up |
| `recoil.gd` | How far the gun comes back and the muzzle rises, from momentum |
| `moves.gd` | Every working part of a model, moved to match the action, by tracks in the sheet |
| `thrown.gd` | Grenades, launched rounds and rockets: arcs, bounces, rolling, sticking, fuses, thrust, and the arc for an aiming line |
| `blast.gd` | Who is reached by a blast and how much cover helps, and whom a flash blinds |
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

### Other actions

What a gun is follows from `feed`: `tube` (one round after the other, broken off by a pull), `chambers` (revolver, break-open, launcher), `caseless`, `holds_open`,
`spin_up` and `barrels`. The head of `action.gd` has them all. A gun without `self_loading` waits for `gun.work()`. `flight.volley(...)` fires a load of `pellets` with its
`spread` or fixed `pattern`, and `load.reach` ends a shot early. `Cases.new(sheet.case, 60, 1, sheet.get("hull", {}))` gives shotgun shells their plastic.
`moves.follow(gun, held)` does all that `pose` needs, once a frame.

To reload by itself, listen to `ran_dry`. While `fired` goes out a self-loading gun, a revolver or a launcher is still busy and refuses. For a saved game `gun.saved()` and `gun.restore(data)` keep rounds, spent cases,
the selector and a bolt that stayed back. Connect methods, not lambdas that hold the gun or the blade: those would never be freed.

### Thrown and launched

```gdscript
Burst.prepare()                                        # once while loading: the picture of noise all bursts share, about 10 ms
# The last place is one surely in the open: a hand that is inside a wall then throws from this side of it. Then thrown.tick(dt, space).
var item := thrown.throw(hand.global_transform, aim, sheet.throw, [me.get_rid()], my_velocity, eye.global_position)
thrown.lost.connect(func(item): free_the_model_of(item))
model.global_transform = item.place                                                             # each frame
thrown.went_off.connect(func(item, at, normal):
	var look := Burst.new(sheet.burst); add_child(look); look.go(at, normal)
	for hit in Blast.reach(space, at + normal * 0.05, sheet.blast, bodies_mask): hurt(hit.collider, hit.share))
var arc := thrown.path(hand.global_transform, aim, sheet.throw, 2.0, space, [me.get_rid()], my_velocity, eye.global_position)   # an aiming line, not every frame
```

`throw` fields: `speed`, `up`, `radius`, `bounce`, `grip`, `roll`, `fuse`, `impact {arm}`, `sticks`, `thrust {push, delay, time}`, `drag`, `nose`, `axis`, `stays`. `blast`: `core`, `radius`, `behind`.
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
- A belt, its links and its box are not drawn, and there is no recording for spinning barrels.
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
- The sight does not sway or breathe yet.

First used in Veil of the Mandate, where it replaced an instant ray.
