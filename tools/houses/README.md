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

## What is measured and what is not

Outline, height, roof and its colour, a low part before a high one, walls and hedges between houses are measured. **Storeys are counted from the height. What is a garage, windows, doors, finishes and the colour of walls are
guesses in the manner of the place.** Say so where the game says where things come from. For a house that people know by sight, read its front off a photograph
(`tools/fronts/read.py`) or build it on its own.

## Limits

- Boxes along the walls of the house. A round or a skewed one becomes a few boxes.
- A tree over a roof hides it. Such a house keeps the height that was seen around the tree, and one that is all under leaves is left out. What the laser finds on no map must show more roof than
  leaves, or it is a tree: of 17 such finds in Malibu ten were.
- A hedge thinner than about 1.5 m reads as a wall: the laser cannot tell. `edges` carry `green` from how much of the light went through.
- The ground is the street's level. On a steep hillside give each row its own `line`, or put `datum`.

`tests/houses.py` and `tests/anka_houses.gd` build two invented settings: a level row on a beach, and a village askew on a slope with steep roofs and a house on no map.
