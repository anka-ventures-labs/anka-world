# Fronts for a town

From the folder that `tools/streets/build.py` wrote to records for `addons/anka_world/fronts`. Needs numpy, shapely and mapbox_earcut.

```sh
python3 -m tools.fronts.bake ../game/data/town ../game/data/fronts.json choice.json ../game/data/fronts
```

`choice.json` names a style for each building by its id: `{"way/12": "terrace", "way/13": {"style": "slab", "palette": "white"}}`. Whoever is not named gets
`usual`, and `none` leaves a building out. `height` in metres draws it lower or higher than the town has it, `facing: [x, z]` says where its front looks, and
`parts: [{"ring": [[x, z], ...], "high": 24, "style": "slab"}]` replaces the outline by steps, each standing on what lies under all of it.
`screens: [{"from": [x, z], "to": [x, z], "low": 7.6, "high": [8, 25], "out": 0.6, "step": 1.45, "kind": "fin", "palette": "foot"}]` hangs a sheet of cells before a wall, whose top may slope. Which house has which style is a question about the place, so the place answers it: by names in the map, quarters, use, size.
For houses whose bodies and roofs were measured by laser, [tools/houses](../houses/README.md) takes the same styles.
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
- **Rows** say what stands along a wall, by its role: `front` faces a street (`fronts` in buildings.json), `back` lies across from it, `party` touches a neighbour that is as high, `side` is the rest. A missing role takes `side`, then `front`. `repeat` is stretched to a whole number of turns, `mirror` turns every second one, `short` holds rows for walls too short for one. With `"fewer": true` beside `styles`, a wall too short for the whole pattern takes as much of its beginning as fits, instead of standing blind. A list in place of a kind is a choice by dice. Where an opening does not fit, `plain` stands.
- **`walls`** in a row are walls read off a photograph from end to end: `[{"long": 52.4, "cells": [["window", 2.1], ["balcony", 3.4], ...]}]`, left to right as seen. A wall takes the one nearest in length, if it is within a fifth, and stretches it. Every other wall takes `repeat`.
- **`palette`** in a zone paints these storeys from another palette, a sandstone foot under white floors.
- **`unit`** cuts a long front into houses of about that width, each with its own palette. **`pair`** cuts it into two that mirror each other. **`face`** picks a front for a house on no street: the `wide` or the `narrow` side.
- **`roof`**: bodies on the smallest rectangle around the outline. Sizes up to 1 are shares, above that metres. `faces` turns a gable to the front, over the wall, and mirrors it in a pair. `fill` is how much of the rectangle the outline must fill. `any` tries places until the whole foot stands on the roof. `every` repeats a body, such as a dormer, for each so many metres of the front.

## Reading a front off a photograph

`read.py` turns a photograph of a building that the map knows into numbers for a style. No picture leaves your folder: only sizes and colours do.

```sh
python3 -m tools.fronts.read VIEW.json OUT --photos FOLDER
```

```json
{"id": "towers", "photo": "drone.jpg", "title": "who took it, and what it is called", "size": [2560, 1438],
 "guess": [[-278, 257, 640, 10, -18, 1988]], "lens": [1900, 200], "eye": [257, 60], "bend": 0.05,
 "unknown": {"roof": [82, 3]},
 "marks": [[272, 1180, -390.7, "roof", 326.1], [797, 1373, -315, 0, 276]],
 "plumb": [[15, 114, 31, 406]], "level": [[0, 57, 580, 137, 0.79, 0.61]], "white": [[900, 610, 912, 616], 0.8],
 "walls": [{"name": "south-east", "from": [-390.7, 326.1], "to": [-362.7, 281.8], "low": 5, "high": 88, "storey": [2.8, 3.8]}]}
```

1. **Corners first.** `marks` are a pixel and where it is: x, height, z in metres. Corners of outlines are in `walls.bin` (`bake.outlines`), the ground is 0, a roof whose height nobody knows is a name in `unknown`. Five or more, spread over the picture and over near and far. `guess` is `x, height, z, compass bearing, pitch, focal length in pixels`, and several are all tried. The focal length is the picture's width times the 35 mm focal length over 36.
2. **Straight edges help** where corners are few: `plumb` for upright ones, `level` for level ones with their direction on the map. `bend` lets the lens bow them, which phones do.
3. **Look at `OUT/<id>.jpg`.** Red crosses are where the marks should be, green rings where you set them, yellow the walls. One large miss is nearly always a mark on the wrong corner. A height that is published and comes out right is the best proof.
4. **Walls** are laid flat at 20 pixels a metre, left to right as seen from outside. The storey is the period of the flat wall, `sure` is how well it repeats. All storeys are then laid on one another (`-storey.png`): the median has no curtains, washing or trees any more. What is darker than the wall in it is an opening.
5. **Colours** need a `white`: a patch of known reflectance in the same light and facing the same way, painted wall or road line. Level ground under a grey sky gets nearly twice the light of a wall, so never judge pavers by a white wall without allowing for that. Phones and drones lift shadows: believe hue and order, not depth.

`row` and `kinds` in the result can go into a style as they are. Which opening is a balcony, a louvre or a shop you see on the flat picture. Give the style a `from` with the title of the photograph. `centimetres_a_pixel` says what could not be seen.

Checked by `tests/fronts_read.py`: an invented tower of known sizes is drawn through a lens that bows, with noise, curtains and washing, marked a pixel or two off and read back. Eye within 60 cm, storey within
2 cm, openings within 5 cm where a pixel covers 8 cm. On real pictures: a tower published as 186.18 m came out as 181.5 m from one drone picture at night, 2.5 percent low, with its marks within 3 pixels.

What is counted on a photograph goes into the widths of `repeat`, the storeys and the palettes. The rest is invented, and a place should say which is which.
