# Open country

A stretch of road through hills or along a coast, out of surveys and photographs: the ground, what grows on it, the sea, the bridges and everything as far as one sees.
`addons/anka_world/landscape/` draws and walks it. First used for Bixby Creek in Big Sur, whose `sources/` hold a plan for each step below.

| Step | Tool | Gives |
| --- | --- | --- |
| 1 | `tools/streets/fetch.py` | The map |
| 2 | `tools/measuring/ground.py` | Heights of land and bed at 2 to 4 m, `heights.npz` beside the map |
| 3 | `tools/measuring/aerial.py` | The aerial photograph on the same metres, with infrared if there is any |
| 4 | `tools/streets/straighten.py` | Corrections that lay the map's roads where the photograph has them, under their yellow line if there is one (`paint`). The deck of a bridge goes in as measured |
| 5 | `tools/streets/build.py` with `"country": true` in the rules | Roads that lie in the ground as roads do, with cuts and banks, and `land.bin`, the ground around them |
| 6 | `tools/streets/bridge.py` | An arch bridge from its measures, or a deck on beams and columns. `tools/streets/crossings.py`, before step 5, writes the plans of plain ones out of an inventory of bridges and the laser survey |
| 7 | `colour.py` | The photograph without its sunlight and roads, as the colour of the ground. With `shade`, what lies in deep shadow takes the colour beside it |
| 8 | `growth.py` | Trees and scrub where a laser saw them, as high as it saw them. Crowns beside a road are as narrow as somebody would cut them, unless the kind is `lifted` over the lanes. `under` lets ferns and their like stand below the trees, in drifts, more of them on the shady side. For a town: `closed` finds trees in hedges and woods, `slender` tells palms and narrow cypresses by their shape, `walls` keeps crowns out of houses, `asphalt` brings their green to what it is, and without `scrub` it writes trees alone |
| | `crags.py`, after step 2 | The sheet of how high plants stand, without the bare tips of rock that it takes for trees |
| | `falls.py`, before step 8 | The way of falling water, from the edge and the foot that a survey has: free fall or sliding on the drawn rock, its density, and where it runs off. `growth.py` keeps plants out of it with `falls`, and scrub and the floor of a wood off the beaches of the map with `beaches` |
| 9 | `tools/planting/grow.py` | The plants themselves, from scanned leaves |
| 10 | `far.py` | Hills out to 24 km and their colour from a satellite. Along a road `hills` in the plan of `onward.py` gives every fifth stretch or so a sheet of its own |
| 11 | `shore.py` | Where the sea breaks and how open each stretch is to the swell, for `audio/coast_sound.gd` |
| | `swell.py`, after step 5 | How the swell bends over that bed: how much later its crests come to each place than over deep water. The sea then breaks along a coast and not across it. Always for the whole road at once, or crests break off at the lines. Two seconds for 5 km, and 0.1 to 0.5 MB |
| 12 | `tools/measuring/along.py` | The road pulled straight with a ruler along it, to read off what stands beside it, such as parked cars |

`heights.py` packs the heights of steps 5 and 10 to a fifth of their size. Files made before 24 December 2026 have to be made again.

Every tool explains its plan at the top of its file. All take paths from the folder of the plan, and give the same files for the same input.

```gdscript
land.material = Ground.surface(scans, photo, frame, names)     # landscape/ground.gd, scans from tools/polyhaven.py
land.open(town.plan.land, "res://data/town")
town.footing.beyond = land                                     # feet and wheels go on where the streets end
sea.setup(level, land.picture(), land.frame(), photo, frame)   # water/sea.gd
coast.setup(bank, shore, land); coast.swell(1.6, 110.0)        # audio/coast_sound.gd
growth.open("res://data/growth.json", land)                    # planting/growth.gd
scrub.open("res://assets/plants", {}); scrub.take(growth, "scrub", growth.low)
for mat in [land.material, far.material, sea.water, scrub.afar()]:
	rig.bind(mat)
	mat.set_shader_parameter("anka_air_share", 1.0)            # the air between the eye and the hills
```

## A long road

For a road of a hundred kilometres nobody writes these plans by hand:

```sh
python3 -m tools.streets.route route.json line.json             # the line of the road, by its numbers
python3 -m tools.landscape.onward onward.json stretches 3       # the next three stretches: all plans of the steps above, for each
```

`onward.py` finds the newest photographs and laser surveys itself, in the USA. `"more": {"ID": {"west": 960}}` gives a stretch the ground of a landmark that stands off the road. Look at each from above once: that is how one finds it. Each stretch then takes about five minutes and some 32 MB in the game. `addons/anka_world/onward/` plays them without a stop between.
The first stretch of a road deserves your time and eyes: its rules, colours and plants (`style`) go for all that follow. After that look at each stretch from the car and at its tallest things from the side.

## What to look at

1. **The road over the photograph**, after step 4 (`along.py` pulls it straight). The map was up to 8 m beside the road in Big Sur. By the edges of its asphalt the road came back 2 m beside
   itself for half of its length, since verges and gravel look like asphalt from above. By its yellow line it lies within some 0.3 m, wherever the paint can be seen.
2. **The bridge from the side**, beside a photograph. Take the laser's points along the deck for its measures, not the height model: that one leaves bridges out.
3. **The colours beside a photograph from the ground.** An aerial photograph is stretched for the eye and comes out twice as bright as ground is.
4. **The plants from afar.** If they look like pebbles they are too round, too far apart, or lit as single balls. Scrub closes into a cover, and shades itself.

## How well it does

On two invented coasts (`tests/country.py`) roads come back within 0.5 m in the middle and 1.3 m at most. On two more, with a wide shoulder on one side only (`tests/along.py`), they are 3 m off without the yellow line and 0.05 to 0.16 m with it, 0.6 m at most. Trees come back within 3 m and a quarter of their height, and the colour of a road is gone to 12 %.
At Bixby Creek a car crosses with none of its four wheels more than 0.04 m off the road, measured where each stands. On an M2 with 8 GB the drive takes 15.7 ms a frame at 1280 by 720, 27 ms or less in 99 of 100 frames, with 1,480 draws and 2.7 million triangles.

## Limits

- Ground is one height for each spot: no overhangs, caves or walls. Cliffs get a scan from the side and keep the steps of the grid.
- A road cut into a slope shows the grid's cells beside it at 4 m. Take 2 m where people walk.
- Which kind of plant stands where is a guess from height, tone and the distance to the sea. A laser does not tell knee-high plants from the ground, so `fill` guesses those from how green it is.
- `bridge.py` makes open spandrel arches of concrete, whole ones and halves in a row, and decks on beams. A truss or a hung bridge needs another one. What `crossings.py` reckons stands in the `about` of each plan: which span is the long one, the depth of beams, columns, the pattern of a railing.
- The sea has no tides, spray or surf that runs up a beach. For a beach take `shore/`.
