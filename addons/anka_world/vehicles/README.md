# vehicles

Cars as whole things: drawn, lit, sprung, rained on, driven and knocked about. Metres, X right, Y up, -Z forward, seconds, yaw in radians. A car is a folder with
`body.glb.bin`, `sheet.json` and, for whoever may sit in it, `cabin.glb.bin` and `scans/`. `assets/cars/model_y` is one. `tools/vehicles/` builds others, from
photographs or from somebody's openly licensed model.

Want traffic, a driver and somebody who gets in as well? Then begin with `../streets/ride.gd`, which uses all this.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var car := Car.new()

func _ready():
	add_child(car)
	car.open("res://assets/cars/model_y", {"inside": true, "pigment": "#20304a", "plate": picture})   # the player's own
	# {"kerb": -1} as well where people drive on the left: the low beam then rises to that side.
	parked.open("res://assets/cars/model_y", {"throws": false})                                        # one to look at

func _physics_process(dt):
	car.transform = driver.stand(dt)                       # streets/driver.gd, or whatever moves it
	car.move(dt, driver.speed(), driver.wheel_angle, rain) # wheels, springs, wipers

func _process(dt):
	car.show_at(dt, camera, {"daylight": rig.day, "rain": rain, "turn": driver.blink(), "inside": seated, "cut": jumped})
	car.light(rig)                                         # daylight in the cabin
	if seated: camera.global_transform = car.global_transform * car.view(yaw, pitch)
```

`car.doors["door-fl"] = 0.6` opens a door, `car.windows["pane-l"] = 0.5` a window, `car.wiper_mode` is one of `wipers.gd`'s MODES. Draw what the screen shows into
`car.screen`. A second car of the same folder copies the first, so it opens at once. Without `inside` its glass is dark, as nobody sits behind it.
`open` again makes another car of it.

| File | Is |
| --- | --- |
| `car.gd` | All of the below for one folder |
| `distant.gd` | Any number of vehicles some way off at one draw a folder, each with its own paint, lamps and number, from the `far.glb.bin` that `tools/vehicles/far.py` makes |
| `../streets/fleet.gd` | Such cars for everything that `streets/traffic.gd` moves |
| `../dressing/` | Finishes by name, from the sheet: paint, trim, glass, lamps, seats. `bodywork.gd` here only leads there |
| `cabin.gd` | The light that comes in through the glass, seats, steering wheel, screen |
| `lights.gd` | Daytime lamps, low beam with its cut-off, brake lamps, indicators and their light on the road |
| `mirrors.gd` | Live mirrors for whoever sits inside, one drawn each frame |
| `glass_rain.gd`, `windscreen.gd`, `wipers.gd` | Water that runs with the wind, and blades that clear it |
| `chassis.gd`, `surroundings.gd`, `lens.gd` | Springs, what the paint mirrors, the sight through lamp lenses |
| `wreck.gd`, `crumbs.gd` | What blows have done to a car, and the crumbs of its windows. See below |
| `free_chassis.gd`, `released.gd`, `fascia.gd` | Jolt body, front doors, wing mirrors and a tethered bumper cover for nearby wrecks |
| `drive.gd`, `contact.gd`, `way_back.gd` | How it moves, what a knock does, how it gets back to a lane |

## What the sheet holds

`parts` with role, pivot and angle, `finishes`, `size` (long, wide without mirrors, high), `ends` (how far it reaches ahead of the origin and behind; without it half of `size` each), `plates`, `lights` (`beam`: where it starts, how far ahead and how high its edge meets the road;
`glow`: the corner lamps; `own_turns`: ends whose indicators are dark until they blink; `day` false: no lamps by day, as on older cars), `port`: where a charging plug goes in and which way it stands out, `driver`: where the driver's eyes are, without it `cabin.eye`, `paints` and `share` for traffic, `credit` that
a game must show, and `cabin`: `seats`, `eye`, `openings`, `mirrors`, `display`, `windscreen`, `rain` (spindles, stroke, which panes get wet and which way water runs).
A glass finish that covers a lamp says `"lamp": true`, or it goes dark with the windows of an empty car. A car made for the other side has an `arc` that starts on the left and a
stroke below zero. `body.glb.bin`, `sheet.json` with wheels, `size`, `cabin.eye` for whoever sits in it: a car needs these. Leave out whatever else it lacks. `tests/anka_car.gd` writes a van with the wheel on the right in 40 lines: read it before making a second car.

## Wrecks

```gdscript
var wreck := Wreck.new("res://assets/cars/model_y")
car.wear(wreck)                                                             # whatever happens to it shows from now on
wreck.press(Vector3(0, 0.5, -2.4), Vector3.BACK, 268000.0)                  # joules, from the front, in the car's own space
wreck.hit(blow, car.global_transform)                                       # a shot, a club, a blast: ../blow.gd
wreck.limits()                                                              # {top, drag, pull, dead} for whoever drives it
wreck.heal()
```

In a town `../streets/wrecks.gd` does all that. One coarse grid says where each place of the car has gone. The finishes bend the full model by it on the graphics card, and glass, lamps, tyres, wheels and the hull for bullets ask the same grid.

For a free 3D wreck, add a `free_chassis.gd` body beside a loaded car and call `take(car, velocity, kilograms)` once. Remove the road hull and stop updating that car through Ride first. Four rays provide suspension. Set `road_mask` for the ground and `breakable_mask` to sweep the bumper against breakables. The hull, spring rates and friction are estimates. For automatic handoff and recovery use [street wrecks](../streets/README.md) over a Solid road.

A chassis with a breakable mask records up to 64 contacts per physics step. Loose glass can otherwise fill the usual 12 slots ahead of a wall. The budget remains finite. The bumper sweeps five lines in the direction of travel. The 180 ms rebound interval belongs to the object struck, so separate windows and props can break in succession. A pane spends only the vehicle and sheet's reduced-mass energy. A pane cut running on a worker leaves a temporary exception for the striking car until the cut completes. A physical collision below 480 J leaves the bodywork alone. With `breakable_mask` enabled before `take()`, the chassis reserves 64 reported contacts so glass fragments are less likely to hide the following collision. In the shop, the old 12-contact limit filled with shards while the vehicle stopped against the cold cases. The 60 Hz replay in `tests/anka_vehicle_store.gd` exercises this sequence. A very dense pile can still exhaust the report limit. These thresholds are estimates. The sweep samples bumper height and can miss narrow objects between lines.

A wheel displaced by more than 8 cm begins to tilt and toe out. Steering, scrub and grip at that wheel change with intrusion. At 18 cm the suspension collapses at that wheel, bursts the tyre, loses drive torque, and has less damping. Check `wheels[key].failed` and `car.wreck.flat`. The trim shader flattens only the rubber against a contact plane so the rim stays circular. These thresholds, the compression of a flat tyre and the handling effects are estimates. The deformation grid folds a deeper diagonal crease into a badly crushed bonnet.

At a severe offset impact a door latch may fail while its hinge holds. `dangling` records the opening angle and angular velocity. The door moves about its bent pivot with gravity, spring resistance and vehicle acceleration. A later hard side impact can shear the hinge. The moving door has no separate collider until release. The body collision hull remains rigid through a crush.

On the supplied Model Y, `fascia.gd` separates the painted cover, grille and lower trim along existing part edges. The crush grid bends the cover, and a two-axis tether anchors it to the surviving clip. A probe limits the fall of the broken end at the road. `dragging` and `scrape_at` report contact and its world position. Ground drag affects the chassis. Mesh indices come from the connected components in the supplied `body.glb.bin`. Recheck those ranges after any repack. Unmatched meshes retain the grid-only lip sag.

On this cloud machine with Godot 4.7.2 headless, first preparation of that cover took 32 ms at `take()`. The next three took 34 to 42 µs each. Four releases took 74 to 335 µs each and the motion update averaged 4 to 7 µs without surrounding debris. These timings exclude drawing. `tests/anka_severe_damage.gd` covers a narrow post hit and a T-bone at 90 km/h with repair, tyre failure and hinge checks.

Set `latch_failure = true` before `take()` to enable swinging doors, the torn bumper cover and mirror release. The street controller warms the player's deformation grid and shared panel splits in `Wrecks.join()` during setup. A custom controller can call `FreeChassis.prepare_panels(car)` on a loaded car and `Wreck.shape_of(folder)` ahead of time. A mirror strike can occur outside the hull, including when passing another car. The Model Y cap and face come from its door meshes. The first preparation took 11 to 14 ms per side on this cloud machine in headless Godot 4.7.2. Cached separation took under 1 ms per side. Other models need a matching mirror finish and housing geometry. The small debris hull and launch speeds are estimates.

`panel_lost(key, panel)` reports newly released rigid bodies. Store `panels()` alongside the wreck and call `restore_panels(keys)` after restoring its state to preserve missing panels, broken hinges and torn bumper clips. Doors resume from a partly open position. Debris poses and the instantaneous hinge velocities are transient. When the free chassis returns control to street traffic, its cover and loose doors return to rest with the existing dents. The surviving car keeps any detached mirrors or missing doors until repair. Healing the wreck replaces the panels. `tests/anka_panel_damage.gd` covers a narrow post, a parked car, consecutive panes, one-sided steering damage and repair at 90 km/h.

A live dent updates the drive limits immediately. The renderer blends from the previous deformation grid for an estimated 115 ms. Loading an existing wreck shows the final shape straight away. Two contacts at opposite edges of the same static barrier share a footprint. A 56 km/h full-width rigid-body run produced a peak front displacement of about 42 cm. The crash-test table below uses a different measure, the average across the nose. The rigid collision hull stays approximate. This is a deformation grid on a rigid body, with extra suspension heave on the road model.

In street motion severe lateral loads can tear off a front door. The model estimates hinge strength from the contact position, speed change and damage around the hinge. The cabin is not a deformable safety cage. The separated panel has its own collision hull and inherits velocity. Repair replaces the door and frees that panel. Despawning the car also retires it. Loose panels and their motion do not persist in a save. `tests/anka_repair.gd` checks repeated detachment, rescue, despawn and spring settling.

Call `Released.door(car, key, inherited_velocity, kick)` after the dent to release a door. The caller owns the new rigid body and decides its lifetime. See the [impact lab](../../../tools/impact/README.md) for examples, costs and limits.

**Against crash tests** (US government, [SOURCES](../../../SOURCES.md)), held by `tests/anka_wrecks.gd`:

| | measured | here |
| --- | --- | --- |
| Model Y into a wall at 56.6 km/h, mean depth | 40.9 cm | 41 cm |
| its corners and its middle | 35 to 38, 42 cm | 31, 44 cm |
| its front wheels go back | 11 and 8 cm | 7 cm |
| its glass | whole | whole |
| another car, 58 cm deep | small cracks from the corners of the bonnet | the same from 57 cm on |
| Model X struck in its side at 62 km/h: door, window sill, roof | 19, 11, 1 cm, driver's window broken | 20, 15, 0 cm, broken |
| rear struck at 48 km/h, one car | 12 to 19 cm | 12 to 16 cm |

Nearly all of this was fitted, so it shows that the model can be like the tests and not that it foretells others: the strengths to the first row, the side and the rear, how far the squeezing reaches to the front wheels, how a dent runs out to the side
test, and when glass breaks to the three rows with glass. Only the shape from corner to middle was not, and there it is up to 7 cm off. The energy left in the car in the side test is an ESTIMATE. A sheet's `crush`
gives a car its own strength, `{"front": [82200, 1197000]}`. All others share the mean of 2,072 tests, so a Defender and a bus are as strong as a Model Y: STAND-IN.

Compared by eye with photographs of the same car after its test, from three sides: the outline, the bonnet's fold and the untouched cabin agree. The lamps remain in their housings, and the gap beside the bonnet shows a dark space without an engine bay. In a crooked crash a front tyre may look out past the corner of the bumper, and heavy blows from both sides can turn the metal between them over itself.

A crash takes 3 to 6 ms once on the cloud machine, a shot 0.02 ms, the first wreck of each folder 50 to 80 ms: call `Wreck.shape_of(folder)` while loading. The hull for bullets follows some 50 ms after a crash, and one frame then takes 15 ms. What the bent paint costs the graphics card is not measured.

## Adaptive collisions

For a nearby free vehicle, attach its `Wreck` and set `shell.adaptive = true` **before** `shell.take(...)`. This is opt-in. Keep that same wreck object until the controller retires. Use `wreck.heal()` or `wreck.restore(state)` in place. Save `shell.mechanical_state()` along with the wreck, pose and panel list. After a fresh handoff restore the pose, damage grid, panels and `shell.restore_mechanical(data)` in that order. Call `shell.skin.update()` if you need the rebuilt shapes before the next physics tick. Detached wheel transforms use world space. A controller releases its extra wheel bodies when retired.

A changed grid marks the contact skin dirty. The next tick replaces the lower box with convex strips sampled from the rendered displacement field. An end hit normally needs seven strips. Damage on both axes can use 42 lower cells plus up to 12 cab cells with a roof dent. Repair reuses the original boxes. Fine folds, overhangs and underbody impacts remain approximate. The car is one rigid body with individual wheel supports. Its chassis mass distribution does not follow each folded sheet.

Steering, drag, drive, damping and tyre grip depend on cumulative wheel damage. A separated wheel removes its mass and suspension support and emits `panel_lost` with a wheel key. The hub and drive budgets, recoil, cylinder dimensions and response curves are gameplay estimates. A sustained impulse through a trapped movable object can add crush even while repeat contact sounds are suppressed. It uses a fraction of the loss of normal kinetic energy, selecting one strongest estimate per tick. Multiple simultaneous obstacles can make the attribution approximate.

`tests/anka_skin.gd` probes rotated side, frontal, roof and narrow door damage, repair and the legacy path. `tests/anka_mechanical.gd` drives damaged and healthy cars, releases a wheel, checks mass and restores a saved state. See the [timed lab trials](../../../tools/impact/README.md#50-timing-checks) for CPU ranges in several settings. These features are enabled by the 5.0 crash lab. Existing street controllers keep their current defaults.

## Costs

On an M2 at 1280 x 720, 24 Model Y in a street of Naples take 5.8 ms of a frame, with their shadows. Further ones use lighter copies by themselves. The first car takes 0.4 to 0.7 s to
read, the cabin included. A cabin adds 1 to 2 ms at the wheel.

## Not here

Drivers in the other cars, a filled boot, tyre smoke, a rear camera. Of a wreck: other detachable panels, airbags, steam and leaks, fire, dents in the far copies of `distant.gd`, and whoever sits in it is not hurt. Parking in a bay and turning round are still in Wanderlust: see PLAYBOOK.md.
The screen's picture is `../streets/dash.gd`, the sound `../audio/car_sound.gd`.
