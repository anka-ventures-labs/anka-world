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

By night a cabin gets the town's light from the rig, and the street lamps' if the place says so once: `lamps.reach(car.cabin.materials)` (`../roadside/lamps.gd`).

`car.doors["door-fl"] = 0.6` opens a door, `car.windows["pane-l"] = 0.5` a window, `car.wiper_mode` is one of `wipers.gd`'s MODES. Draw what the screen shows into
`car.screen`. A second car of the same folder copies the first, so it opens at once. Without `inside` its glass is dark, as nobody sits behind it.
`open` again makes another car of it.

| File | Is |
| --- | --- |
| `car.gd` | All of the below for one folder |
| `folder.gd` | What a folder holds, and what it takes from another car's |
| `distant.gd` | Any number of vehicles some way off at one draw a folder, each with its own paint, lamps and number, from the light copies that `tools/vehicles/far.py` makes |
| `../streets/fleet.gd` | Such cars for everything that `streets/traffic.gd` moves |
| `../dressing/` | Finishes by name, from the sheet: paint, trim, glass, lamps, seats. `bodywork.gd` here only leads there |
| `cabin.gd` | The light that comes in through the glass, seats, steering wheel, screen |
| `lights.gd` | Daytime lamps, low beam with its cut-off, brake lamps, indicators and their light on the road |
| `distant.gd`, `distant_plate` | All cars of a folder that are some way off in one draw, with paint, lamps and number. `fleet.gd` uses it |
| `car.under` | The dark under and beside a whole car, `lighting/foot.gd`, which light copies have too. `Car.shaded(sheet)` has its numbers |
| `mirrors.gd` | Live mirrors for whoever sits inside, one drawn each frame |
| `glass_rain.gd`, `windscreen.gd`, `wipers.gd` | Water that runs with the wind, and blades that clear it |
| `chassis.gd`, `../surroundings.gd`, `lens.gd` | Springs, what the paint mirrors, the sight through lamp lenses |
| `wreck.gd`, `crumbs.gd` | What blows have done to a car, and the crumbs of its windows. See below |
| `drive.gd`, `contact.gd`, `way_back.gd` | How it moves, what a knock does, how it gets back to a lane |

## What the sheet holds

`parts` with role, pivot and angle, `finishes`, `size` (long, wide without mirrors, high), `ends` (how far it reaches ahead of the origin and behind; without it half of `size` each), `plates`, `lights` (`beam`: where it starts, how far ahead and how high its edge meets the road;
`glow`: the corner lamps; `own_turns`: ends whose indicators are dark until they blink; `day` false: no lamps by day, as on older cars; `saloon`: finishes that a bus's lamps light up by night, where the finish `saloon` is the lamp itself), `port`: where a charging plug goes in and which way it stands out, `driver`: where the driver's eyes are, without it `cabin.eye`, `paints` (colours, or names with pigment, metal, flake and `also`, see below) and `share` for traffic, `rider` with the `hip` of whoever sits on it, for two wheels, `chairs`, 0 for a car that has its own seat for the driver (2 if not said), `displays` of a bus: `show` (`route` or `number`), `side`, `center`, `size`, `tilt`, `bow`, whose pictures come with `shows` when it is opened and seen in the light copy too. Parts with the role `door` open at a stop (`streets/buses.gd`), `credit` that
a game must show, and `cabin`: `seats`, `eye`, `openings`, `mirrors`, `display` (with `bounce`, the share of the screen's light that comes back from the seats onto wheel and dashboard, for a car without light lines), `windscreen`, `rain` (spindles, stroke, which panes get wet and which way water runs).
A glass finish that covers a lamp says `"lamp": true`, or it goes dark with the windows of an empty car. A finish of kind `lamp` with `metal` near 1 is the mirror behind such a lens, in the lamp's colour: `tools/vehicles/twowheel.py` `reflector` and `Skin.lamp` make one. A finish of kind `print` shows the picture that `picture` names, a WebP in the car's folder called NAME.webp.bin: small lettering, which as meshes breaks up from 2 m on. `tools/vehicles/printed.py` makes picture and patch. A car made for the other side has an `arc` that starts on the left and a
stroke below zero. `body.glb.bin`, `sheet.json` with wheels, `size`, `cabin.eye` for whoever sits in it: a car needs these. Leave out whatever else it lacks. Finishes `brake`, `reverse`, `turn-l` and
`turn-r` are lamps of their own where a car has them. `mid.glb.bin` and `far.glb.bin`, made by `tools/vehicles/far.py`, are what `distant.gd` draws to 40 m and beyond:
a car has 12,000 and 2,500 triangles there, a scooter 6,000 and 1,500. `tests/anka_car.gd` writes a van with the wheel on the right in 40 lines: read it before making a second car.

## Two colours

A second finish of kind `paint`, such as `roof`, keeps the colour that `finishes` gives it. A colour in `paints` may change it, or any other finish, with `also`: `{"pigment": "#ab1023", "also": {"roof": "same"}}` is a car in one
colour, `{"also": {"roof": "#101010"}}` one with a black roof. `"same"` is the paint's own colour, with its metal and flake if that finish is paint too. One folder so carries every pair that a maker sells: do not copy a car for it.
From afar all are still one draw. `distant.gd` tells the folder's material each set of other colours once, up to 15 sets of at most four finishes. `distant.put` takes `also` as its last argument.

## The same car with other parts

A taxi with a sign, or the same body sold with other wheels, is not a second copy. Its folder lies beside the car it is made of and holds `sheet.json`, `README.md`, `CREDITS.md` and what differs:

```json
{"id": "vinfast_herio", "base": "vinfast_vf5", "without": ["wheel-*_rim", "body_name"], "paints": {"cyan": {"pigment": "#10b4b4"}}, "share": 4.0,
 "finishes": {"cover": {"kind": "trim", "pigment": "#111214"}}}
```

`extra.glb.bin` has the parts that it has more, named as in `body.glb.bin`, and one of a name that the base has too takes its place. `mid.glb.bin` and `far.glb.bin` are
light copies of the whole vehicle, its own. Without them it has the base's from afar. All these files may be missing, for a car that differs in paints alone, though `Two colours` above does that without a folder. `finishes`, `parts` and `lights` are added to the base's entry by entry, every other key replaces the base's. A finish named again changes
the base's parts too. The cabin and scans are the base's unless the folder has its own. One level only: nothing builds on a car that builds on another.

The base's meshes are read once and shared by both. From afar each folder is a draw of its own. `tools/vehicles/variant.py` makes such a folder out of one that was built whole. `engine.py add` brings the base along, and `Fleet.beside`
leaves out, with a warning, a car whose base is not there. Read a car's sheet by `Car.sheet_of(folder)`, not from the file.

## Two wheels

A scooter is such a folder too, `assets/bikes/vinfast_evo200` for one, and `car.gd` and `../streets/fleet.gd` take it like a car. Upright in the file, its origin on the ground between the axles. What its sheet has more:

| Part | Role | Does |
| --- | --- | --- |
| `bar` | `fork`: `pivot`, `axis` (pointing up and back), `lock` | Handlebar, cowl, headlamp, mirrors. Turns about the slanting axis. A bend to the left turns it left, a little further than the wheel turns on the road |
| `fork` | `fork` with `planted: true` | Legs, mudguard, brake. Turns along, and stays on the ground while the body nods |
| `wheel-f` | `wheel` with `"on": "fork"` | Rolls about its axle and turns with the fork |
| `wheel-r`, `arm` | `wheel`, `arm` | The motor in the wheel, and what holds it. Both stay on the ground while the body nods |
| `stand` | `stand`: `pivot`, `axis`, `angle`, `lean`, `foot` | Folded in the file. `car.stand = 1.0` swings it out. Lean the scooter by `car.stand_lean()` to the left and the foot is on the ground |

`rider` and `pillion` say where hips, wrists and ankles go, right side given, in the scooter's own metres, as `tools/people/crowd.py` wants them. Name the sheet there (`"ride-ID": "sheet.json#rider"`), and
`fleet.gd` uses that pose if the model's `riders.clips` lists it. Otherwise it shifts its usual rider by the hips, and the hands may miss the bar by some centimetres. `rider.grips` is where a palm closes, on the middle of the bar's end, and `rider.bar` that end's direction outwards. A colour in `paints` may
bring other finishes along: `"also": {"seat": "#4b3d37"}`. The wheels stand still in the sheet's frame: whoever moves it gives the lean, as `fleet.gd` does from the bend, and nothing rolls outwards on springs.
`fleet` rows with `empty` stand on their stand, the bar turned to the left. `tests/anka_bike.gd` writes a scooter in 30 lines. `tools/vehicles/twowheel.py` has the parts to build one from photographs.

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
read, the cabin included. A cabin adds 1 to 2 ms at the wheel. Another car of a folder that is open already takes 0.5 to 2 ms on one core of a server.

## What paint mirrors

Without anything the sky alone, as if the car stood in an open field: an even blue, like plastic. The car that somebody sits in takes a picture of its own street as it goes, `surroundings.gd`: a reflection probe, one face a frame, and only
when it has moved 1.2 m, turned or the light has changed. **One for all** near the eye is better:

```gdscript
var mirror := Surroundings.new()
mirror.share(22.0, 200.0, 1.2)                # metres to each side, how far it sees, and how far one goes before it is taken again
add_child(mirror)
fleet.mirror = mirror                         # and ride.setup(town, {"mirror": mirror, ...}), or its car has one more
mirror.about(camera.position, light)          # every frame: it stands over the roof of the nearest whole vehicle
```

`finish.gd` does all of that by itself (`mirror`): 22 m on the full level, 14 m and seldom on the middle one, none on the light one. Vehicles farther off mirror the sky.

| Layer | Who |
| --- | --- |
| `LAYER` | mirrors the street. Whole vehicles, and all copies |
| `OTHERS` | whole vehicles and richer copies that are not the player's: in no picture for paint, but seen by a camera that looks back |
| `SMALL` | in place of 1: people, lawn, goods, litter, wires. Not in the picture |
| `PAINT` | past the twenty layers that cameras see: light copies for the picture, where the eye has richer ones |

A camera with a `cull_mask` of its own has to name `SMALL` and `LAYER`, or people and cars are missing. A place puts what is fine and has many triangles on `SMALL` as well.

Costs, counted with cameras in place of the six faces, in three views of a street in Saigon: 100 to 115 draws and 1.0 to 1.25 million triangles in a frame that takes a face, without shadows, and nothing while nobody moves. With people, lawn and goods in it
it was 155 to 170 draws and 1.5 to 2.1 million, which the player's own car had cost so far while it drove. Two thirds of what is left are fronts and trees. Frame times are not measured.
`project.godot` needs `reflections/reflection_atlas/reflection_count=2`: Godot makes room for 64 with the first one, 509 MB in place of 22.

## Not here

Drivers in the other cars, a filled boot, tyre smoke, a rear camera. Of a wreck: parts that fall off, airbags, steam and leaks, fire, dents in the far copies of `distant.gd`, and whoever sits in it is not hurt. Parking in a bay and turning round are still in Wanderlust: see PLAYBOOK.md.
The screen's picture is `../streets/dash.gd`, the sound `../audio/car_sound.gd`.

### Inspecting mid and far traffic

Run Godot with `--resolution 960x600 --script tests/anka_fleet_views.gd -- /absolute/output` from the engine root.
The views magnify two distances under the same camera and exercise paired and shared lamps, a taxi,
a bike, a bus and a full VF 7. A separate brake keeps the tail at running power. The left rear lamp
has priority over the shorter right-side name. A reversing light has geometry but no reverse bit
in the distant traffic protocol.

Compatibility uses four float channels for the finish instead of four bytes and a white instance
colour. This costs twelve more bytes per vertex and one colour per instance. The paint is converted
to display space on that renderer. Mobile keeps the packed surface and linear instance paint.
