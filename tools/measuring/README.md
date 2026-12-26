# Measuring

| Tool | Reads | Gives |
| --- | --- | --- |
| `lidar.py` | A public laser survey over the network, only the nodes that touch your boxes | Points with height, class and return |
| `stones.py` | Those points and outlines traced on an aerial photograph | Every stone: place, length, breadth, height, direction |
| `crowns.py` | Those points in a wood | How tall trees are built there: height, distance to the next, where the crown begins and how far it reaches at each height |
| `ground.py` | A published height model, over the network | Heights of land and seabed on the place's own grid, and the distance to the water's edge |
| `aerial.py` | Aerial and satellite photographs, over the network | One picture on the place's own metres. Open sea that nobody photographed takes the colour of the water beside it |
| `along.py` | An aerial photograph and the line of a road | The road pulled straight with a ruler, and what you mark on it as places: parked cars, posts, gates |
| `kerbside.py` | The same of 0.3 m a pixel or finer, and how far out the kerbs are | Every car parked along them: place, length, colour |
| `scattered.py` | An aerial photograph of 0.3 m a pixel or finer, and outlines of plain ground on it | What lies and stands about there: parasols, towels, boards, people, with place, size, turn and colour |
| `relief.py` | The height and normal pictures of one scanned surface | Its relief in metres, for [sand](../../addons/anka_world/shore/README.md) or any ground |
| `look.py` | Photographs, and pictures of the built place from the same cameras | The exposure and white balance that the photographs have |
| `light.py` | Photographs of streets from any camera, and boxes on them | How bright road, wall and sky are beside each other, the same on your own picture, and what another exposure would do to it |
| `surfaces.py` | A finished model | The surfaces that [measuring](../../addons/anka_world/measuring/README.md) points at |

## The ground and the seabed

```sh
python3 tools/measuring/ground.py plan.json ground.npz
```

`plan.json` and the models to read are described at the top of the file. A coast of 6.5 by 1.9 km at 4 m took under a minute and needed no file of many gigabytes.
A call that the archive drops is made again up to three times (`network.py`).

1. Look up the height of the sea in the model's own datum at the nearest tide gauge.
2. Draw a few cross-sections: road, crest, water's edge, bed. Compare them with a photograph before anything is changed.
3. **A game's flat road is not at a height of its own choosing.** Set the sea where it lies below the real road, and fit the ground between. Say in the place's notes what
   was scaled and by how much.
4. Then ask what stood on the old ground. Whatever keeps its height by a number, and not by asking the ground, now hangs in the air.

A survey often ends a few hundred metres inland. Give a list of models, the best first, and the next one fills the rest and is bent to meet it. Lay a shaded relief beside a
photograph afterwards: a seam shows there before it shows in the numbers.

Some sheets need a token that anybody may ask for: `sign` in the plan names where, and `sign:` before a sheet says that it needs one. `else` is the height where no sheet knows any. How high plants stand is no ground: `"fit": false` lays such sheets side by side and bends none.

Needs numpy, scipy and rasterio.

## What stands along a road

```sh
python3 -m tools.measuring.along plan.json sheets/             # six rows of 240 m a picture, metres along on top
python3 -m tools.measuring.along plan.json sheets/ --marks     # with your marks drawn over it
python3 -m tools.measuring.along plan.json parked.json         # as places: {"at": [x, z], "yaw": 1.16, "car": "volvo_s90", ...}
```

1. Lay the road right first (`tools/streets/straighten.py` with `paint`). Marks count from its line, so they move with it.
   `zero` pins the beginning of the ruler to a point, or marks go wrong when the map gets longer.
2. Read the marks off the sheet: metres along, metres to the left, degrees turned. A public photograph of 0.6 m a pixel shows where a car stands, which way it lies and whether it is
   light or dark. It does not show which end is the nose or what make it is. Say in the plan's `about` what is seen and what is guessed.
3. Draw them over the picture and look. All 15 cars at Bixby Creek came to lie within half a metre of those in the photograph.
4. Leave out who is driving, and what stood there only that day, such as a queue at roadworks.

`addons/anka_world/streets/lot_cars.gd` sets such cars down with `beside(rows, "res://assets/cars", town.footing)`. The starter does it when `game/data/parked.json` is there.

## Hundreds of cars along a kerb

```sh
python3 -m tools.measuring.kerbside plan.json parked.json sheets/
```

1. Measure the road on the sheets of `along.py`: lines, lanes, kerbs. **Do it before anything else.** Malibu's highway was built 12.6 m wide after a guess, and is 25. Everything beside it stood wrong.
2. Give the finder both kerbs and, if the road has a painted line at its edges, how far out that is (`paint`). It then finds the middle by itself, and a map that lies a metre off does no harm.
3. Look at the sheets, where every found car has a frame. `drop` what is none (the shadow of a house, a hedge, a bin lorry), `add` what was missed, `skip` junctions. Of 360 cars in Malibu one in eight was put right this way.
4. Colours come with the light of the day, the sky in the varnish and the photograph's own cast taken out. The length picks the model, the make is yours to choose.
5. Leave places free where the game has to stop, and say so in the data.

`lot_cars.gd` draws them: `place` at the start, `draw` when there is a picture, `reach` some hundred metres.

## Who and what is on a beach

```sh
python3 -m tools.measuring.scattered plan.json marks.json sheets/
python3 -m tools.people.gathering day.json gathering.json     # and a game's day of it: tools/people/README.md
```

1. **Find a photograph of a full day, and look up its date.** Surveys along a coast are flown in summer, and at 0.3 m a parasol is seven pixels wide. Photographs of one place differ: of two of Malibu's beach
   the newer one was taken after the fires of January 2025, with ash where houses had been.
2. Outline plain ground: dry sand, a lawn, a paved square. Leave out the wet edge, wrack, bushes and fences.
3. Measure one shadow of a thing whose height you know, for `shade`. The photograph has one sun, so it holds everywhere on it.
4. Look at the sheets, circle by circle. `drop` what is a vehicle or a fence, `add` what stands on wet sand or overlaps another. In Malibu 344 marks needed 5 dropped and 25 added.

It knows somebody upright by a shadow longer than wide, and a parasol by a round one apart from it. What a small dark spot is, it does not know: people who sit, bags, a dog. Those are `low`, and the next tool says openly by which shares it
makes something of them. On two invented grounds in different light everything stood within 0.6 m of its place.

## How bright and how white the photographs are

```sh
python3 tools/measuring/look.py photos/ pictures/ --exposure 1 --warmth 1     # LOOK_OK {"look": {"exposure": 1.32, "warmth": 0.82}, "pairs": 19}
```

A photographer opens the camera for a dark interior and lets its lamps look white. With one setting for every place, a room of dark timber comes out dim and brown beside its photographs. Draw the place from the photographs' own cameras,
give the pictures the photographs' names, and compare. Say with which exposure and warmth they were drawn.

`exposure` is a factor on the camera's exposure. `warmth` is red over blue: multiply the red of the light by its root and divide the blue by it. The middle of all pairs decides, three at least, and it goes 70% of the way, because published
photographs are lifted beyond what a room looks like (`--trust`). The display gets brighter with the exposure to the power 1.2 under Godot's AgX curve (`--slope`). Measure that for another curve: draw one view twice.

Do it last, when finishes and lamps are right, and then look: it cannot tell a dark wall from a dark picture. It was tried on one real home and on invented pictures.

Needs numpy and Pillow. For Mirasa: it takes `--exposure` and `--warmth` in place of `--unit`.

## Is the wall too dark, or the picture

```sh
python3 tools/measuring/light.py research/light.json photos/ --picture build/views/street.png --gain 1.15 --white 2.5
```

`look.py` wants pairs from one camera and says how to expose. This one takes any photographs in the same weather and asks how many times as bright a white wall is as the road before it, which no exposure explains away. In Ocean Park under a closed sky
the middle of five photographs is 3.1 and the picture has 2.5, so exposure alone will not bring the walls up. The tool does not say why: paint, light and curve all can. The head of the file has the layout of the list, which names pages and boxes and holds no photograph.

Read the box of a wall where it is one colour, name it in `plain` if windows or leaves are before it, and take several photographs: the five go from 2.8 to 3.7. A telephone bends bright parts by a curve of its own that nobody undoes here.

## The relief of a scanned surface

```sh
python3 tools/polyhaven.py get SCANS aerial_sand --heights
python3 -m tools.measuring.relief SCANS/aerial_sand/aerial_sand_disp.png SCANS/aerial_sand/aerial_sand_nor_gl.png out.webp.bin --size 15
```

Libraries give heights without a scale and leave the depth to taste. The normals of the same scan have the true slopes, so the depth follows. It is worked out for four
ranges of wavelength on its own, and all should give about the same: two sands gave 0.181 to 0.188 m and 0.218 to 0.238 m. Below an agreement of 0.9 it stops: then
the pictures are not of one scan, or green points down (`--green-down`). On invented sand of known depth it is right within 2 %. That says the pictures agree with
each other, not that the scan was right.

Needs numpy and pillow.

## Stones from a survey

```sh
python3 tools/measuring/lidar.py https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_LosAngeles_1_B23 points.npz --box WEST SOUTH EAST NORTH
python3 tools/measuring/stones.py plan.json points.npz stones.json
```

1. **Look at the aerial photograph first**, over the whole stretch and with the place's own coordinates drawn on it. It says where there are stones at all.
2. Fetch the points. 700,000 of them for two beaches took 13 seconds.
3. Trace each heap or stretch and write `plan.json`. Leave out walls, cars and the line of foam.
4. Draw what was found as ellipses over the photograph and look at every zone. Correct outlines, `rise`, `soft` and `heap`, not single stones.
5. Rocks further out are often missing, since the laser does not come back from water. Read those off the photograph as `rows`, and say so.

**How good it is.** On invented ground with ten points a square metre and 2 cm of noise: places within 0.25 m, lengths and breadths within a quarter, heights within a fifth,
level or on a slope. Directions within 15 degrees where a stone is 1.4 times as long as wide or more: a rounder one has no direction to speak of, and was up to 54 off. On a real bank nobody has measured the stones by hand. Where they lie against each other one ellipse may hold two, and what is under them
is unknown.

Needs numpy and scipy, and `lidar.py` also laspy and lazrs.
