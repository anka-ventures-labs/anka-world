# Houses from a survey

A map gives the outline of a house and rarely its height. A public laser survey has seen its roofs. From both, these three make the bodies of the real houses of a
street, and give them walls, windows and doors of a style that you write. Needs numpy, scipy, shapely, mapbox_earcut and Pillow.

```sh
python3 tools/measuring/lidar.py …                                    # the points, as for rocks and the ground: tools/measuring
python3 -m tools.houses.massing mass.json houses.json --sheets LOOK   # outlines and points to boxes with roofs
python3 -m tools.houses.tones along.json houses.json                  # the colour of each roof from an aerial photograph
python3 -m tools.houses.dress houses.json styles.json OUT             # records for addons/anka_world/fronts, and doors.json for entry_lights.gd
```

Each file says at its top what goes in and what comes out. 120 houses of a beach road took 13 seconds, then 50 for the colours, most of them for the photograph, then 3.

## In this order

1. **Outlines.** OpenStreetMap, or the footprints of the county. Take only the rings and an id. Tax rolls and addresses that come with them are about people: leave them where they are.
2. **`massing.py`**, then look at the `--sheets`: the heights that were seen, the boxes that were made, and how far one is from the other. A street of ordinary houses comes
   within 0.7 m of its roofs. `gone` for houses that were torn down since, `new` for those the map has not got, `keep` for a real tower.
3. **What the game already has.** Where a pier, a path or a house of your own stands, `open` keeps the survey away. `clear` keeps the pavement free. If your road is wider than
   the real one the houses in the way step back, and `moved` says how far. Up to a metre nobody sees. More means that the road is wrong.
4. **`tones.py`**. The picture and the points may be years apart: a house younger than the photograph gets no colour from it.
5. **`dress.py`**. Its styles are those of [tools/fronts](../fronts/README.md) and a few words more, listed at its top. Pick the style by what was measured: height, roof, colour,
   size. `named` is for the houses that you have seen in a photograph you may use.

## Houses that stand alone, each on ground of its own

Beside a country road there is no row and no level: one house stands above the road, the next below it, half of them under trees. `scattered.py` does all of the above for every house of a
map that [tools/streets](../streets/README.md) has built, in one go, and [onward](../../addons/anka_world/onward/README.md) shows them in place of the plain boxes of the town:

```sh
python3 -m tools.houses.scattered houses.json OUT --shifts            # which outlines lie beside their houses
python3 -m tools.houses.scattered houses.json OUT                     # points, bodies, colours, walls: all of it
```

1. **Ask for `--shifts` first.** Whoever draws a map from a picture taken at an angle draws what stands on a rock beside itself: by 5 to 7 m around a light station 100 m over the sea. What is right goes into
   the map's own `changes.json` as `shift`, and an outline that is wrong altogether as `outlines`. Where [straighten.py](../streets/straighten.py) writes that file they go into `changes` of its plan, or the
   next run forgets them. Then town, plants and houses agree. Build the streets again.
2. **Read what it says.** Of 358 houses beside 32 km of Highway 1 a survey saw 269 and two were measured by hand, off by 0.3 to 0.5 m in the middle. The others are under trees and get the stock house `unseen`.
3. **`given`** for the few that people know by sight and the points show well, but no rule makes right: a tower, a lantern on it. Measure them by hand in the points, not in a photograph.
4. **`choose` by `id`** where a group of houses has a look of its own: a station of white boards, a camp of concrete block.

An outline that is a circle, or several side by side, becomes as many towers with a flat roof or a cone (`rounds()` in `scattered.py`): tanks for water, and houses made of such tanks. The styles need a kind with `"body": "cone"`,
or the roof stays flat. `"choose": [{"round": true, "style": {"tank": 1}}]` is for those that are nothing but round. Corners of a house and a bay window lie on a circle as well, and are none: it takes seven points and half a turn.

The floor lies on the ground before the front, or a few steps higher. Uphill the wall is blind as far as the soil goes, downhill it goes on to the ground.
What is over 11 m (`most`) is taken for a tree.

**Without a street map** it needs three things instead of `map` and `town`: `outlines`, a list of rings with an id, `ground`, a grid of heights from [ground.py](../measuring/ground.py) or read off what a game already draws, and `streets`,
the lines that houses look at. An outline may say its `use`, for `choose`.

**Where the country has large houses, shops and inns**, say three things more:

- `wings`: true. A house that bends is cut where it does, and each wing measured in its own frame. In one frame the second wing of an inn becomes a staircase of twenty boxes, each with a roof of its own. Look for it wherever a house has far more parts than its picture has roofs.
- `roofs`: {"steep": 0.6, "lean": 0.25, "eave": 2.3} for a coast of flat and low roofs. Without it a crown over an edge passes for a gable that rises a metre in a metre, with eaves at the knee and no room for a window. `eave` counts from the lowest ground that the house touches, where the survey is fitted:
  over a floor that stands higher up the slope the eaves come out lower.
- `most`: the height of the tallest house. A house of four storeys has shafts and machines on its roof, a few points of which are far off. It is taken all the same if the nearest nine tenths of them lie within 0.9 m, which boughs never do.

## What is measured and what is not

Outline, height, roof and its colour, a low part before a high one, walls and hedges between houses are measured. **Storeys are counted from the height. What is a garage, windows, doors, finishes and the colour of walls are
guesses in the manner of the place.** Say so where the game says where things come from. For a house that people know by sight, read its front off a photograph
(`tools/fronts/read.py`) or build it on its own.

## Limits

- Boxes along the walls of the house. A skewed one becomes a few boxes, and so does a round one that is not `scattered.py`'s.
- A tree over a roof hides it. Such a house keeps the height that was seen around the tree, and one that is all under leaves is left out. What the laser finds on no map must show more roof than
  leaves, or it is a tree: of 17 such finds in Malibu ten were.
- A hedge thinner than about 1.5 m reads as a wall: the laser cannot tell. `edges` carry `green` from how much of the light went through.
- The ground is the street's level. On a steep hillside use `scattered.py`.
- `scattered.py` puts the floor of a house on one level. One built in steps down a slope stands on a high foot, and there are no piles, stairs or terraces.

`tests/houses.py` and `tests/anka_houses.gd` build two invented settings: a level row on a beach, and a village askew on a slope with steep roofs and a house on no map.
`tests/lone_houses.py` builds two more for `scattered.py`: a wooded hillside, and a plain whose map is wrong, and three round towers with a passage between them on another slope, and an inn that bends.
