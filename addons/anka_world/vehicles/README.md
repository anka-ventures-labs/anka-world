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

Compared by eye with photographs of the same car after its test, from three sides: the outline, the bonnet's fold and the untouched cabin agree. The bumper's lip does not hang down, the lamps do not come out of their holes, and in the gap beside the bonnet one sees black and no engine bay. In a crooked crash a front tyre may look out past the corner of the bumper, and heavy blows from both sides can turn the metal between them over itself.

A crash takes 3 to 6 ms once on the cloud machine, a shot 0.02 ms, the first wreck of each folder 50 to 80 ms: call `Wreck.shape_of(folder)` while loading. The hull for bullets follows some 50 ms after a crash, and one frame then takes 15 ms. What the bent paint costs the graphics card is not measured.

## Costs

On an M2 at 1280 x 720, 24 Model Y in a street of Naples take 5.8 ms of a frame, with their shadows. Further ones use lighter copies by themselves. The first car takes 0.4 to 0.7 s to
read, the cabin included. A cabin adds 1 to 2 ms at the wheel.

## Not here

Drivers in the other cars, a filled boot, tyre smoke, a rear camera. Of a wreck: parts that fall off, airbags, steam and leaks, fire, dents in the far copies of `distant.gd`, and whoever sits in it is not hurt. Parking in a bay and turning round are still in Wanderlust: see PLAYBOOK.md.
The screen's picture is `../streets/dash.gd`, the sound `../audio/car_sound.gd`.

## Distance and signals

Supply `far.glb.bin` and optionally `plain.glb.bin` from the [vehicle tools](../../../tools/vehicles/README.md).
`Distant.PLAIN` opens the smaller mesh once on demand. Without it, Godot simplifies the far mesh
as before, which may leave gaps. Both modes keep one surface per model. Compatibility uses
an explicit white instance tint and four floats for the material (12 extra bytes per vertex)
because packed channels and vertex colour were lost on OpenGL with Mesa.

Set `LIT.on` for running lights, `LIT.beam` for headlights and `LIT.slow` for brakes.
Set `LIT.left` and/or `LIT.right` during the illuminated half of a flash. As on the full car,
`lights.own_turns` lists the ends with separate indicators. At other ends the same strip
returns to its white front or red rear function between flashes. Parked cars pass zero.

### Tyre detail

For wheel parts with a pivot and radius, a trim finish can specify `"sidewall": [0.84, 0.94]`.
These are the two mould-line radii divided by the rolling radius. Each equipped wheel gets its own
material with the axle in body coordinates. Other parts sharing that trim keep their ordinary finish.
The normal relief follows wheel motion, fades with pixel footprint and adds no surfaces or textures.
The optional path assumes the axle is parallel to X in the source model. Only the Model Y is calibrated.
On Compatibility the traffic shader converts the linear instance paint to display space and keeps the
source colour bytes of other finishes. Mobile still uses linear paint.
