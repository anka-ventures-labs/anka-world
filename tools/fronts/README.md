# Fronts for a town

From the folder that `tools/streets/build.py` wrote to records for `addons/anka_world/fronts`. Needs numpy, shapely and mapbox_earcut.

```sh
python3 -m tools.fronts.bake ../game/data/town ../game/data/fronts.json choice.json ../game/data/fronts
```

`choice.json` names a style for each building by its id: `{"way/12": "terrace", "way/13": {"style": "slab", "palette": "white"}}`. Whoever is not named gets
`usual`, and `none` leaves a building out. `height` in metres draws it lower or higher than the town has it, `facing: [x, z]` says where its front looks, and
`parts: [{"ring": [[x, z], ...], "high": 24, "style": "slab"}]` replaces the outline by steps, each standing on what lies under all of it. Which house has which style is a question about the place, so the place answers it: by names in the map, quarters, use, size.
Make the records again after every new town, whose outlines they were made from. The same input gives the same bytes. 5,839 buildings take six seconds and 19 MB.

## A style

```json
{"storey": 3.15, "parapet": 1.6, "palettes": ["white", "cream"], "unit": 5, "face": "wide",
 "zones": [{"floors": 1, "height": 4.5, "rows": {"front": {"repeat": [["shop", 4.2]], "plain": "blind"}, "side": "blind", "party": "blind"}},
           {"rows": {"front": {"ends": [["blind", 0.4]], "repeat": [["window", 3.0], ["balcony", 3.3]], "mirror": true, "plain": "blind"}}}],
 "crown": {"front": "parapet"},
 "roof": [{"kind": "hip", "pitch": 35, "over": 0.6, "fill": 0.6, "on": "top"}, {"kind": "tank", "wide": 1.7, "deep": 1.1, "high": 1.5, "share": 0.5, "x": "any", "z": 0.85}]}
```

- **Zones** stand on each other from the ground. The one without `floors` takes what is left. All are stretched a little so that the house is as high as the town says.
- **Rows** say what stands along a wall, by its role: `front` faces a street (`fronts` in buildings.json), `back` lies across from it, `party` touches a neighbour that is as high, `side` is the rest. A missing role takes `side`, then `front`. `repeat` is stretched to a whole number of turns, `mirror` turns every second one, `short` holds rows for walls too short for one. A list in place of a kind is a choice by dice. Where an opening does not fit, `plain` stands.
- **`unit`** cuts a long front into houses of about that width, each with its own palette. **`pair`** cuts it into two that mirror each other. **`face`** picks a front for a house on no street: the `wide` or the `narrow` side.
- **`roof`**: bodies on the smallest rectangle around the outline. Sizes up to 1 are shares, above that metres. `fill` is how much of the rectangle the outline must fill. `any` tries places until the whole foot stands on the roof.

What is counted on a photograph goes into the widths of `repeat`, the storeys and the palettes. The rest is invented, and a place should say which is which.
