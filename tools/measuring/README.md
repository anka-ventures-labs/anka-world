# Measuring

| Tool | Reads | Gives |
| --- | --- | --- |
| `lidar.py` | A public laser survey over the network, only the nodes that touch your boxes | Points with height, class and return |
| `stones.py` | Those points and outlines traced on an aerial photograph | Every stone: place, length, breadth, height, direction |
| `surfaces.py` | A finished model | The surfaces that [measuring](../../addons/anka_world/measuring/README.md) points at |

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
