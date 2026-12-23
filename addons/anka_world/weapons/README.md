# weapons

A shot from the trigger to the thing it hits: bullets that take time and fall, an action with rounds in it, and a kick. No
models, sounds, keys or damage. The game says what a hit does. No weapon is named in the scripts: each is a data sheet.

| File | Does |
| --- | --- |
| `flight.gd` | Bullets in the air, traced along the way they really take. Also zeroes a sight, spreads a group and says when the crack is heard |
| `action.gd` | Chamber, magazine, bolt or self-loading, single, burst or automatic fire, reload |
| `recoil.gd` | How far the gun comes back and the muzzle rises, from momentum |
| `moves.gd` | Bolt, magazine and trigger of a model, moved to match the action |
| `flash.gd`, `flash.gdshader` | The flash at the muzzle and its light, for one frame |
| `cases.gd` | Spent cases: thrown, falling, bouncing, lying there. One mesh for all, no bodies |
| `dot.gdshader` | The glass of a red-dot sight. The dot lies on the bore's line wherever the eye is |
| `sheets/carbine_556.json` | A carbine in 5.56 x 45 mm, single and automatic. Several numbers are stand-ins and say so |
| `sheets/rifle_545.json` | A rifle in 5.45 x 39 mm, single and automatic. Several numbers are stand-ins and say so |
| `sheets/bolt_300wm.json` | A suppressed bolt-action sniper rifle in .300 Winchester Magnum, with the source of every number |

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
It fails unless rounds, bullets, holes and cases agree.

## Cost and limits

A falling case took 2 to 3 µs a frame in a headless run on a cloud machine, with nothing near it to hit. The flash is four see-through planes and one light without
shadows, for a frame. Neither has been measured on a Mac or a phone.

- The rate of fire is right at any frame rate, but rounds that fall in the same frame leave from the same place.
- The bolt does not stay back when the magazine is empty, and a reload always takes the same time.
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
