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

**Wrecks.** `wrecks.join(ride)` once, and `wrecks.sync(ride)` after each `ride.step()`. Without it nothing changes and no car is ever dented. With it a car also drives as real ones do: what goes into a wall or another car is gone at
once, by the weights of both, and it bounces back with a fifth. At an angle the corner is hit and the car turns, which leaves less in its metal, but it is not turned by the blow here. From about 40 km/h into a wall it is dead: `ride.stuck`
says so after 3.6 s, again whenever somebody gets in, and `ride.rescue()` gives a whole one. `wreck.mortal = false` for a game in which it limps on. A dead one of the traffic stands with its hazard lights on, in everybody's way: for `wrecks.wait` seconds and until nobody looks, at most four times as long.
Traffic never crashes by itself. House walls are asked at a few places only, so how square a car meets them is known to some 15 degrees.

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
