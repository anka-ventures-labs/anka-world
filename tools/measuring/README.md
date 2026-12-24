# Measuring

| Tool | Reads | Gives |
| --- | --- | --- |
| `lidar.py` | A public laser survey over the network, only the nodes that touch your boxes | Points with height, class and return |
| `stones.py` | Those points and outlines traced on an aerial photograph | Every stone: place, length, breadth, height, direction |
| `ground.py` | A published height model, over the network | Heights of land and seabed on the place's own grid, and the distance to the water's edge |
| `aerial.py` | Aerial and satellite photographs, over the network | One picture on the place's own metres |
| `relief.py` | The height and normal pictures of one scanned surface | Its relief in metres, for [sand](../../addons/anka_world/shore/README.md) or any ground |
| `surfaces.py` | A finished model | The surfaces that [measuring](../../addons/anka_world/measuring/README.md) points at |

## The ground and the seabed

```sh
python3 tools/measuring/ground.py plan.json ground.npz
```

`plan.json` and the models to read are described at the top of the file. A coast of 6.5 by 1.9 km at 4 m took under a minute and needed no file of many gigabytes.

1. Look up the height of the sea in the model's own datum at the nearest tide gauge.
2. Draw a few cross-sections: road, crest, water's edge, bed. Compare them with a photograph before anything is changed.
3. **A game's flat road is not at a height of its own choosing.** Set the sea where it lies below the real road, and fit the ground between. Say in the place's notes what
   was scaled and by how much.
4. Then ask what stood on the old ground. Whatever keeps its height by a number, and not by asking the ground, now hangs in the air.

A survey often ends a few hundred metres inland. Give a list of models, the best first, and the next one fills the rest and is bent to meet it. Lay a shaded relief beside a
photograph afterwards: a seam shows there before it shows in the numbers.

Some sheets need a token that anybody may ask for: `sign` in the plan names where, and `sign:` before a sheet says that it needs one. `else` is the height where no sheet knows any. How high plants stand is no ground: `"fit": false` lays such sheets side by side and bends none.

Needs numpy, scipy and rasterio.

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
