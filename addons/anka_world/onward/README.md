# onward

A road longer than one place, driven without a stop and without a curtain. `tools/landscape/onward.py` cuts it into stretches of about 4 km, and this plays them one after another.

- `road.gd`: which stretches are there. It reads the next one on another thread when somebody comes within 3 km, lets one go that lies 4.2 km behind, and moves the whole world back when somebody drives over an end.
- `stretch.gd`: one of them, out of its folder: ground, streets, bridges, sea, plants, those who stand there. A place of one stretch can use it alone.
- `grown.gd`: what grows on all that are there, told as one ground, so that one pair of thickets does for the whole road.
- `../origin.gdshaderinc`: patterns that stay where they are while the numbers change under them.

```gdscript
road.look = {"scans": scans, "ground": {...}, "sea": {...}, "plants": {...}, "hills": [...], "finishes": {...}, "bridges": {...}, "bind": rig.bind}
add_child(road)
road.open("res://data/road.json", "res://data/stretches")
road.start("bixby", at, 1200.0)                          # behind a curtain. What lies further off than that comes while one plays
road.moved.connect(func(by):                             # everything of your own that has a place
	walker.ground = road.here.town.footing
	walker.carry_over(by)
	ride.carry_over(road.here.town, by, {"net": road.here.net, "to": road.onward()}))
func _process(dt):
	...                                                  # somebody walks or drives
	road.cross(body)                                     # before the camera gets its place
	road.follow(dt, camera.position)
```

A stretch whose folder has `houses/` from [tools/houses/scattered.py](../../../tools/houses/README.md) shows them in place of the town's plain boxes, each house on one side of the line only. The things to bump into stay the town's.
With a `swell.json` of [tools/landscape/swell.py](../../../tools/landscape/README.md) the sea of a stretch bends over its bed. One that was reckoned for another way or length than `look.sea` has is left alone, and the waves run straight.

A `falls.json` of [tools/landscape/falls.py](../../../tools/landscape/README.md) is drawn as well, each fall by the stretch in which it lands, and `road.falls()` has all of them for `audio/fall_sound.gd`.
Tell them the light with every change of the hour, `road.light(sky + sun * 0.3, to_sun, share_of_lamps)`: stretches that come later hear it too.

## Why the world moves

Numbers of 32 bits place a thing to a millimetre within some 8 km, and to 3 cm after 400. So every stretch counts metres from its own middle. Whoever goes 16 m over an end is in the next, and in that frame everything
moves by `moved(by)`: cars, walkers, rain, sounds, plants. `by` is a whole number of metres and of 192, so tiles, sections and dice for plants fall where they fell before. Whatever keeps a place of its own has a
`carry_over(by)`: `streets/ride.gd`, `traffic.gd`, `driver.gd`, `fleet.gd`, `walking/walker.gd`, `weather/rain.gd`, `audio/voices.gd`, `passes.gd`, `calls.gd`, `coast_sound.gd`, `planting/thicket.gd`. A new system needs one too.

A saved game names the stretch beside the place. Read it before anything is built and start there at once: a place that is built where the game begins and then where it was saved takes twice as long.
`start()` in a running game, to load one or to look at another place, may let go of the town that a ride still stands in. Carry the ride over afterwards, as in
`moved`, with `by` from the old `origin` to the new one. If `start()` returns false, nothing has changed: tell `keep.refuse(slot, why)`, or the next save overwrites a game that only lacks its stretch.

## What was measured

Checked by `tests/road.py` and `tests/anka_onward.gd` on two invented roads, one south along a coast, one east over dry ground at 1,200 m on the other side of the earth, driven on the left. On California's Highway 1, from
Bixby Creek to Little Sur, both sides of the line know the lane within 0.08 m at the line itself and its height within 0.025 m. In the car's own hands no frame moved it more than 0.27 m, or 0.012 m up. On an M2 with 8 GB
that drive takes 11.7 ms a frame at 1280 by 720, 23 ms or less in 99 of 100 frames. The frame that goes over the line took 24 ms, and the worst one 67 ms.

## Limits

- Traffic runs in the stretch where somebody is. At the line those who are near go along, and further ones are new.
- Self-driving looks for its way within one stretch. `onward()` gives the next point on the way, 500 m into the next one.
- Two flat maps of a round earth fit exactly where the road crosses, and within a metre 1.5 km beside it. There a step in the ground may show from the air.
- A road that comes back to itself, or parts, is no list of stretches yet.
- A stretch that cannot be read ends the road before it, with an error in the log. It is not asked for again until the game starts anew.
- When a traffic light changes depends on the number of its junction within its stretch. One that is seen from both sides of a line may change its phase there.
- Pictures of the ground lie uncompressed in video memory, about 90 MB for each stretch that is there.
