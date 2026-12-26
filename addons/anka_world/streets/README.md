# streets

A town made by `tools/streets`: shown in sections, walked on and driven through. Metres, Y up, north is -Z, seconds. No town is in here.

```gdscript
const Town := preload("res://addons/anka_world/streets/town.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")

func _ready():
	town = Town.new()
	add_child(town)
	town.materials = {"road": scans.surface("asphalt_02"), "wall": plaster}    # by finish. The rest gets a plain colour
	town.open("res://data/town")
	town.fill(start)                          # all that is near, at once
	walker.setup(town.footing)                # walking/walker.gd: kerbs, slopes, house walls to slide along, no walks into water
	traffic.setup(town.network(), 7)          # the same number gives the same traffic
	traffic.fill(40, [{"length": 4.75, "width": 1.92}, {"length": 1.9, "width": 0.7, "axles": 1.3, "share": 3.0}])
	label.text = town.credit()                # the map's licence asks for it

func _process(dt):
	town.follow(camera.position)              # fetches the next section on another thread, drops far ones
	traffic.step(dt, [{"at": walker.body, "radius": 0.4}])
	for i in traffic.vehicles.size():
		cars[i].transform = traffic.pose(traffic.vehicles[i])
		cars[i].visible = not traffic.vehicles[i].away
```

`Fleet.beside(folder)` makes `models` of every car that lies beside this one, and `ride.gd` does so unasked: another `engine.py add ENGINE assets/cars/...` and it drives there.
Show `fleet.credits()` somewhere in the game. `credits(false)` leaves the addresses out where there is little room. Then they must be in a file that the player gets with the game, and the
game says where. If the game moves its cars by rules of its own, use `fleet.dress(models)` and `fleet.show_rows(rows, …)`. A row says where the middle of the body is. A car that turns up
far from where it was drives on from there without a jolt. After loading a save call `fleet.settle()`, for it may be a few metres only. No two cars have the same number while there are enough plates.

`fleet.drivers = Fleet.people("res://assets/people")` seats somebody in every car, the same one each time, on the side that the town drives from. Set it before `setup` or `dress`. A model with a `driver` of its own keeps that one. `ride.gd` does all this
if `assets/people/rocketbox` is there. Without anybody the glass is dark.

`Fleet.plates(folder)` reads the number plates that `tools/vehicles/plates.py` drew for your country. `ride.gd` takes the folder as `plates`.

`fleet.gd` does the last three lines with whole cars: `traffic.fill(30, Fleet.kinds(models))`, `fleet.setup(traffic, models)`, `fleet.show_at(dt, camera, {"daylight": rig.day})`.

| File | Is |
| --- | --- |
| `lot.gd` | A car park, forecourt or yard made by `tools/streets/lot.py`: its ground and paint, where one can walk and drive, how a car stands there and who is parked |
| `lot_cars.gd` | The cars in it, or beside a road where a photograph has them (`beside`): whole ones near the eye, light copies beyond, solid for whoever walks or drives. Give `bodies()` to `ride.gd` as `parked`: traffic keeps out of a lane that they leave no room in |
| `town.gd` | The picture. `came(id, node)` and `left(id)` tell when a section is there, to dress it with fronts, trees and lamps |
| `footing.gd` | The ground for a walker. `kind(x, z)` says what lies there. A room inside a house is a rectangle in `floors`, and its door an opening in `gaps`. `room(at)` says whether somebody can stand there among walls, blocks and cars. What it answers, and what a ground of your own has to for `driver.gd` and `traffic.gd`: [underfoot.gd](../underfoot.gd), `WHEELS` |
| `network.gd` | Lanes and turns. `nearest(point, heading)` finds the lane somebody is in, `route(from, to, wide)` the quickest way, `pace(lane, s)` how fast one drives there |
| `traffic.gd` | Who drives. No drawing, no nodes |
| `driver.gd` | The player's car: by hand, by itself, and out of trouble |
| `ride.gd` | All of it as one thing, with the cars drawn: parked at a kerb, walked up to, entered, driven, left again, saved. Start with this one |
| `solid.gd` | Bodies for the town out of what is drawn, each finish of its matter, so that bullets, grenades and rubble meet it. `solid.of.wall = "brick"` for what your place is built of |
| `hulls.gd` | The same for cars that drive or stand: glass is glass, a tyre is rubber. `struck` tells which car was hit, where and how hard |
| `bumps.gd` | What a car runs into that can feel it: people, crates, walls that break. `ride.bumps = bumps`, or `run()` for a car of your own |
| `wrecks.gd` | Cars that are wrecked: the player's own and the traffic, by walls, each other, shots and blasts. `wrecks.join(ride)` |
| `ruins.gd` | Houses that break: walls that a car or an explosion opens, bare rooms behind them, storeys and whole houses that come down. `ruins.take(town, solid)` |
| `dash.gd` | The car's screen: speed, gear, indicators, the streets around, the time, the music |

The start of a walk comes from `town.footing.standing(near)`: the nearest place from which one can walk to a public street, so not in a house, a pond or a
closed yard, however large. In open country, where cliffs cut hillsides off from every road, a hectare of ground to walk on is enough.

## A car to get into

```gdscript
ride.setup(town, {"own": "res://assets/cars/model_y", "cars": 24})      # after add_child. `models` for other cars, `kinds` for riders
ride.park(walker.body)
if ride.near(walker.body): ride.enter(camera)

func _process(dt):
	ride.step(dt, wish, handbrake, rain, walker.body)                   # traffic as well
	if ride.seated: camera.global_transform = ride.eye(dt, yaw, pitch)  # `outside` for the view from behind
	ride.show_at(dt, camera, {"daylight": rig.day, "rain": rain})
```

`ride.wander()` drives to some far place, `ride.go(point)` to one of yours. `ride.leave()` gives the place beside the car where whoever gets out stands, or INF while it moves. Nobody
walks through cars: those near by are in `town.footing.bodies`. The starter's `main.gd` does all this in some twenty lines.

## The player's car

```gdscript
driver.setup(town.footing, traffic, {"mass": 1980.0, "top": 69.3}, {"length": 4.75, "width": 1.92})    # vehicles/drive.gd names the rest
driver.place(net.point(lane, 20.0), yaw)

func _physics_process(dt):
	driver.step(dt, pedal, wheel, handbrake, rain)      # each from -1 to 1, wheel 1 is left
	traffic.step(dt, people + driver.seen())
	car.transform = driver.stand(dt)                    # on slopes and over kerbs
```

It is made for driving, not for crash tests. Others are shoved aside with a wave of their indicators, wait a moment and find their way back. House walls are slid
along, water and the edge of the map stop it. `bumped(closing, normal)` is for the sound and the springs.

`driver.go(point)` drives by itself until a key is pressed: out of a corner in a few moves, into the nearest lane that leads there, then as one of the traffic, and
`arrived` at the end. It returns false when no lane leads there, as in a street cut off by the edge of the map. `stuck` comes after 2.6 s of pushing without getting
anywhere, or 45 s of standing by itself. Then darken the picture, call `driver.rescue()`, which finds a free place in a lane, and lighten it.

After two rescues on one trip the third sets it down at the goal. It stops with its nose behind the end of a lane, so up to 4.4 m short of a point at the very end. It
does not go round corners where its body would touch a house, which can leave narrow old streets without a way.

In `tests/anka_driver.gd` a careless player holds random keys for half a minute, asks to be driven somewhere, and does so six times in a row. In the two invented quarters
and on the maps of Naples, London, Amsterdam and Saigon it always arrived.

## What gives and what does not

`solid.gd`, `hulls.gd` and `bumps.gd` join a town and its cars to [blow.gd](../blow.gd). A car slides along what does not give, as along a house, and stops when it runs straight into it. With the pedal down it then eases past the nearer end. A wall that breaks costs it the
weight of what it set in motion, a person 4 % of its speed. At a walking pace nobody is hurt: they are shoved along, a crate too, and between a car and a wall one steps aside. The car that drives itself cannot leave its lane, so it stops, and `ride.stuck` says so if that lasts.

Costs on the cloud machine, nothing measured on a Mac: 0.006 ms a frame for a car on an empty road, 60 to 100 hulls 0.1 to 0.2 ms, 0.2 ms to make one. **These can be seen as a hitch:** the first car of each folder takes
25 to 60 ms, so call `Hulls.shapes(folder)` while loading, and the frame in which a car breaks a wall of 650 bricks takes 20 to 50 ms.

**Wrecks.** `wrecks.join(ride)` once, and `wrecks.sync(ride)` after each `ride.step()`. Without it nothing changes and no car is ever dented.

With wrecks enabled the driver and other car exchange momentum at their first contact. A centred hit pushes straight ahead. Off-centre hits can spin both vehicles. The tyres slow the resulting slide. A shunted vehicle can hit a third one, and blasts can move parked cars. Ordinary driving stays on the road plane.

**Rolling and landing.** A joined ride finds the road layer automatically while `Solid.take(town)` is active. Set `wrecks.flight_mask = 0` to keep road-plane motion, or supply a positive mask for a separately built static road. Update all three systems in the physics frame.

```gdscript
wrecks.feel(hulls)
hulls.layer = 2                    # keep car hulls separate from the static road
wrecks.breakable_mask = 4         # optional, match the layers used by props
# Once per physics tick
ride.step(dt, wish)
wrecks.sync(ride)
hulls.sync(Hulls.driving(ride.traffic, ride.models) + [{"id": "own", "folder": ride.folder, "at": ride.car.transform}], eye)
```

A blast that changes speed by at least 5 m/s or a hard collision at a closing speed of 17 m/s or more with that much kick transfers the affected cars to Jolt. These are estimates. The transfer needs a visible model and a static road directly below it. Other vehicles keep their lane simulation. `wrecks.flying` maps the active IDs to their rigid bodies. Ride and Fleet pause their movement of those models. Hulls withdraws the duplicate bullet bodies. Four wheel rays, the road and the remaining velocity determine how the car lands. Doors can separate under a lateral load. The estimated suspension and tyre forces live in `vehicles/free_chassis.gd`.

A car resting upright on the street for 0.35 s returns to the road simulation with its dents. Steering and entry pause during the tumble. A stranded player car emits `ride.stuck` after 2.5 s at rest. Connect that signal to a transition calling `ride.rescue()`, which works even for an empty overturned car. A stranded traffic car waits for removal. A save restores a road pose and the damage. It does not replay a tumble or recover loose parts. Static lot displays and riders lack a driveable body. During a tumble a lane car's bullet hull acts as a static obstacle until that car itself changes to Jolt.

`tests/anka_street_flight.gd` exercises a small blast, a missing road, automatic landing, a rollover, a rescue and a two-car handoff on an invented street. Pass `-- /path/to/town_right` to exercise a generated street instead. With a warm wreck on Linux, the launch and damage call took typically 5–20 ms with one 51 ms outlier in shared headless runs across right-driving, left-driving and elevated streets. This can hitch. GPU and target-device costs remain unmeasured. See also the [impact lab](../../../tools/impact/README.md).

From about 40 km/h into a wall it is dead: `ride.stuck`
says so after 3.6 s, again whenever somebody gets in, and `ride.rescue()` gives a whole one. `wreck.mortal = false` for a game in which it limps on. A dead one of the traffic stands with its hazard lights on, in everybody's way: for `wrecks.wait` seconds and until nobody looks, at most four times as long.
Lane traffic tries to avoid a crash. Loose traffic can cause a secondary impact. House walls are asked at a few places only, so how square a car meets them is known to some 15 degrees.

**Houses.** Nothing is made until something hits. Then a stretch of wall, about 4 m of one storey, is cut out of what is drawn and of what stops a body, and blocks take its place, with a bare room behind:

```gdscript
var ruins := Ruins.new()
ruins.looks.wall = plaster; ruins.looks.inside = brick       # the rest is plain
add_child(ruins)
ruins.take(town, solid)                                      # the solid.gd of the town, or bullets still meet the whole wall
ruins.join(ride)                                             # before wrecks.join(ride)
ruins.impact = lands.impact; ruins.report = lands.report     # dust and noise
ruins.fell.connect(func(house, at): if ruins.inside(me) == house: ...)    # hurt me, or town.footing.standing(me)
```

- An explosion of 100 kJ/m² at the wall opens it, by the `breaks` of its sheet: a rocket, a launched grenade or a charge at the wall does, a grenade in the street does not. A rocket leaves a hole of some 1.7 m. A bullet leaves a mark on bare masonry. On a glazed front a direct hit can [crack and release a pane](../breaking/pane.md). A smaller blast can break the nearest exposed window bay even when the blocks stay in place.
- The player's car goes through from 7 m/s, straight on, and keeps three quarters of its speed. It gets into the room and out again backwards. Slower, or into `concrete`, it stops as before.
- Over an opening a triangle of blocks comes down and the rest carries itself. Wider than 5.5 m the wall above comes down too, and with half the walls of a storey gone so does the house. From four storeys on a house stands on columns and only loses walls: say what is true of yours in `ruins.framed`.
- One walks in from the ground outside into the storey whose floor lies there. Where that floor is up to 1 m farther down, rubble makes a ramp. Farther, as beside a cellar on a hill, the hole is there and nobody gets in. A car breaks no wall whose floor lies more than 0.4 m off the street, but it drives through a hole that an explosion left there. Rooms that meet become one.
- Of houses wall to wall each keeps its own. Nothing opens the wall between two of them until one is gone. Such a wall carries its share of both, so a narrow house in a row does not fall for losing its front.
- Feet and wheels follow what still stands. `ruins.state()` goes into a saved game and `restore()` into a town that was opened anew: the same blocks stand, and a house that fell is a heap. One `Ruins` for each town, for good, and only where the town lies at its own zero, not on a long road that moves the world.
- With fronts do not name `wall` and `roof` in `town.without`, or nothing stops a bullet and nothing breaks: `town.materials = {"wall": Ruins.nothing(), "roof": Ruins.nothing()}` keeps them, not drawn. Say `fronts.breaks = true` before its `setup()` and `ruins.fronts = fronts`. The wall gets the colour of its front, its windows and doors stay where they were and break, and nothing of a house that fell is drawn any more.

What is measured: nothing. That a wall over an opening carries itself but for a triangle of 45 degrees is what builders reckon with, taken from summaries of a search. What a car, a blast or a missing wall does here is an ESTIMATE by eye, each beside its number in the file. How wide a hole real
explosives tear was not looked up. Cannot: rooms with furniture or a way on into the house, stairs, roofs with holes, fire, neighbours that are pulled along, rubble one can climb (feet go round it, bullets and cars meet it), traffic that breaks walls, panes of an opened stretch
after a saved game is read, mouldings and balconies on the blocks. Of a very large house 320 pieces fall at the most, so some are missing. People in the way of falling pieces are not hurt by them: listen to `fell`.

Costs on the cloud machine without a graphics card: 3 ms for `take()` in a town of five houses, **23 to 40 ms for each stretch that opens and up to 29 in a frame after it, which can be seen as a hitch**, 14 to 18 ms for the frame in which a house begins to fall and up to 27 for the worst after it. After some 14 s the pieces
are one thing and cost nothing. Nothing was measured on a Mac.

Traffic does not run into people or walls by itself, only when it was shoved and rolls. A wall of triangles needs the metadata `box`, or a car drives through it. Whoever feels blows and sits in the car is named in `bumps.exclude`.

## Traffic

Everybody keeps a distance that grows with speed, slows for each bend and speeds up after it, gives way by rank and by who came first, obeys lights, and does not enter a junction before
there is room behind it. A car stays out of a two-way street in which two
cars cannot pass, and everybody out of streets that the map closes to them (`as`: `car`, `motorcycle` or `bus`, by width if not said). Narrow vehicles pass wide ones where the lane leaves room, and gather in front at a red light. Whoever stands in the road is waited for:
name them in the second argument of `step`, the player's car as well, with a `radius`.

A kind of vehicle is a dictionary: `length`, `width`, `axles` apart, `pull` and `brake` in m/s², `pace` against the limit, `gap` and `headway`, and its
`share` of the crowd. The numbers in `KIND` suit an ordinary car. **Count a film of the real street** for the shares, the gaps and the pace: how people drive
is most of what makes a place recognisable.

A vehicle has, for the drawing: `v` in m/s, `blink` (-1 left, 1 right), `brake`, `away`. For a taxi or a bus, `add(kind, lane, s, route)` and `stop`, a
place on its lane in metres. One that leaves at an edge of the town turns up at another where `unseen` says that nobody looks:

```gdscript
traffic.unseen = func(at): return at.distance_to(camera.position) > 120.0 or not camera.is_position_in_frustum(at)
```

Whoever has waited 25 seconds for room tries another turn. After 90 seconds one leaves the town, if `unseen` allows it. At the edge of the map vehicles leave in any case,
so keep that edge out of sight.

On an M2, a step costs 0.3 to 0.7 ms for 25 to 60 vehicles and 1.2 ms for 120. Checked in the invented quarter of `tests/streets.py`, right-hand and left-hand, with
nobody touching, and for 30 minutes on five real maps with as many vehicles as they hold and nobody allowed to vanish inside the town: none locks. The longest anybody
stood was 35 s in Naples, between two and four minutes in London, Amsterdam and Saigon, and six in Malibu with 120 cars. Where vehicles may leave out of sight it is 90 s.
In Saigon they pass through each other's sides on two avenues whose halves the map draws too close together, which the builder reports as `overlap`. In London one turning car
came 0.2 m into the corner of one that waited.

## Not here

Overtaking on the other side, changing lanes between junctions, roundabout manners beyond giving way, parking, trams, people who cross, riders who fall. No lights or wheels
are drawn: see `vehicles/`. A tap on the ground (`walker.go`) needs the grid of `tools/walking`, which is made for rooms, not for towns.

## A car park

```gdscript
lot.finishes = {"asphalt": {"colour": Color("77756f"), "scan": {"grain": picture, "relief": slopes, "metres": 2.0}}}     # the rest gets a plain colour
lot.open("res://data/lot/lot.json")
standing.setup(lot.parked(7, 0.6, models), models, plates)      # lot_cars.gd. The same cars every time, `models` say how common each is
standing.sync(eye)                                              # every drawn frame
```

`open` is `read` and `draw`. A game that simulates before it draws, or in tests without a picture, needs only `read`. `height(x, z)` is the ground there and NAN beside it. `walks` and `drives` tell whether a circle lies on ground for people or for cars, `stand` tilts a car as its four wheels stand. Hand its `materials` to
`weather/wet.gd` with `adopt` and to the sky's shade as you do with the ground. `lot_cars.gd` stands the cars there: whole ones within 26 m of the eye, ten at the most and one more a frame, and beyond them light copies by `vehicles/distant.gd` at one draw a
model. Up close such a copy looks crumpled. `blocked` keeps walkers and other cars out of them, and `hits` does the same for any box that stands in the way. `Lot.place(thing)` puts a lamp, a bin or a
bench of the plan where it belongs: `props/street_lamp.gd` and `props/bench.gd` build two of them.

Hundreds of cars along a road are the same: `place(rows, models)` makes them solid without a picture, `draw(plates)` shows them. With `reach` those further off are not drawn, and beyond `plain` (90 m) a car has a tenth of
its triangles and no shadow. Beside a wide road in Malibu 341 cars cost 1.5 to 3.5 ms a frame on an M2 at 1280 x 720, half of it for the three or four whole ones: with `near` at 14 m on foot and 9 m at the wheel nobody saw a difference to 30. `blocked` looks only at the cars in its own square of the ground, so it costs the same for ten and for a thousand.
