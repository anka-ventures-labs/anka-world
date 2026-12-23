# weapons

A shot from the trigger to the thing it hits: bullets that take time and fall, an action with rounds in it, and a kick. No
models, sounds, keys or damage. The game says what a hit does. No weapon is named in the scripts: each is a data sheet.

| File | Does |
| --- | --- |
| `flight.gd` | Bullets in the air, traced along the way they really take. Also zeroes a sight, spreads a group and says when the crack is heard |
| `action.gd` | Chamber, magazine, bolt or self-loading, reload |
| `recoil.gd` | How far the gun comes back and the muzzle rises, from momentum |
| `moves.gd` | Bolt, magazine and trigger of a model, moved to match the action |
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

A model with nodes named `Bolt`, `Magazine` and `Trigger` follows the action:

```gdscript
var moves := Moves.new(model, {"lift": 50.0, "draw": 0.1, "drop": 0.2, "pull": 12.0})   # degrees and metres
moves.pose(gun.doing, gun.phase())                    # every frame
left_hand.position = rest + moves.shift("Magazine")   # a hand that goes with it
```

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

## Cost and limits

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
