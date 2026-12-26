# Streets from the map

One piece of a real town, from OpenStreetMap to streets, kerbs, pavements, lane paint, crossings, buildings, and lanes that traffic can follow.
Anywhere in the world, on either side of the road. Python 3.11 or later with numpy, shapely, mapbox_earcut and Pillow, and Node 20 or later for the lanes.

```sh
cd atum                                                                          # in a place. In this repository, its root
npm ci --prefix tools/streets                                                    # once
python3 -m tools.streets.fetch ../sources/map 40.8495 14.2555 40.8525 14.2605    # south west north east
echo '{"side": "right"}' > ../sources/map/rules.json
python3 -m tools.streets.build ../sources/map ../game/data/town ../sources/map/rules.json
```

The starter's game stands in that town as soon as `game/data/town` exists. `addons/anka_world/streets/README.md` shows, walks and drives it.

Keep `sources/map` with the place, `map.osm` included. The map changes every day, and a place must be able to be built again from what it
was built from. The same input gives the same files. The town gets a folder of its own: `build` refuses one that holds something else,
and knows its own by the mark in `town.json`.

## Real before guessed

The map knows where things are. It rarely knows how wide and how high. The report at the end counts both:

```
{"streets": 94, "lanes": 202, "buildings": 149, "heights_known": 8, "widths_known": 0, "tight": 9, ...}
tight: Example Lane (way/123) leaves 2.0 m between buildings
```

What it does not know becomes a stock number from `rules.json`, and **a stock number is a stand-in**. Replace it with a measurement, in the
order in which a player notices: the width of the streets they use, the heights of the houses in them, then the rest. Measure on an aerial
photograph with a known scale, in street pictures with solved cameras (`tools/vehicles/photos.py`), or with a tape. Each goes into a file of
corrections, by the name that the map gives the thing:

```json
{
  "about": "Widths off the national orthophoto of 2024, 0.1 m a pixel. Heights from photographs 3, 7 and 12",
  "remove": ["way/77"],
  "tags": {"way/123": {"width": "3.4", "sidewalk:both:width": "1.1"}, "way/456": {"height": "11.2"}, "way/789": {"building:levels": "4"}}
}
```

Two more correct where a building is: `"shift": {"way/12": [5.0, -1.5]}` moves a whole outline so many metres east and south, and `"outlines": {"way/13": [[lon, lat], ...]}` draws it anew.
`aside` is the same as `shift`, written by `straighten.py` for a house that it took out of a road. Neighbours that share a wall go together if both are moved by as much, and a fence at a corner stays.
Both are for outlines, not for roads. An older file that has corners of houses in `move` goes on working; once one of those houses gets a `shift`, run `straighten.py` again. Shift all outlines of a relation, not one.
[tools/houses](../houses/README.md) finds those that lie beside their houses.

Give it as the fourth word to `build`. A name that the map does not have is an error, so nothing is corrected in vain.
`corners` names turns that a car cannot make because of a house, though the streets are wide enough. Cars then stay out of them, which can cut off a street:
correct the outline or the lane if real cars turn there. `overlap` names streets that the map draws closer together than their lanes are wide, as the two halves of an
avenue often are. Those who drive there pass through each other's sides. Where the streets are really narrower, measure their `width`. Where the map's lines are too
close, only moving them helps, best in OpenStreetMap itself: `placement` is not read yet. `broken` in the report names streets and houses of which the extract holds only a part: a gap is left there, and a yard may be built over. Whatever is right for
everybody is better corrected in OpenStreetMap itself.

| Tag | Means |
| --- | --- |
| `width` on a street | Kerb to kerb, all lanes and parking together |
| `sidewalk:left:width`, `:right:`, `:both:` | The pavement alone |
| `height`, or `building:levels` | To the roof's edge, in metres, or storeys of `storey` metres |
| `lanes`, `oneway`, `turn:lanes`, `maxspeed`, `parking:both`, `motorcar`, `motorcycle`, `access`, turn restrictions | As [described](https://wiki.openstreetmap.org/wiki/Key:highway) |

`rules.json` holds what is usual in a region: the driving side, which has no default, kerb height, storey, usual widths and speeds, paint, how
round a corner is. A place gives only what differs. Look the numbers up in the country's road standard and write down which one it was.

## Ground that is not level

Put `heights.json` beside the map: `{"cell": 8, "x": -240, "z": -240, "columns": 61, "rows": 61, "y": [...]}`. Metres east and south of the
middle of the box, rows from north to south, and the grid covers the box. Take bare ground, not the tops of roofs. See SOURCES.md. Without that file, `heights.npz` as `tools/measuring/ground.py` writes it does as well. Heights with holes are refused. Data at 30 m is
no street level in a dense town: level ground is then the better guess.

With `"country": true` in the rules the ground around the roads comes along, as `land.bin`, and the roads are graded into it: level across, smooth along, with cuts and banks. Bridges in the open keep the
height that was measured for them. Gravel and earth are then drawn as such and without paint. A town does that with `"dirt_roads": true`. With `"concrete_roads": true` what the map calls `surface=concrete`, often the deck of a bridge, gets the finish `concrete_road`. A pavement is raised by itself there, while in a town
the whole block behind it lies as high. This part needs scipy as well. [tools/landscape](../landscape/README.md) has the order of work, `straighten.py` for roads that the map draws beside themselves, and `bridge.py`.

**Few houses in the country have a height on the map.** `"above": "../growth.npz"` in the rules, from the folder of the map, names a laser survey of how high things stand on the ground (`tools/measuring/ground.py`, as for
`landscape/growth.py`). A house without a height or storeys then gets that of its roof, `known: laser`. Where a wood hides it or it was not yet built the guess stays, so set `storeys` to what is usual there: the usual 2 to 4
are a town's.

**Or longer.** Many a line ends over the slope below the bank. `crossings.py` then makes the bridge longer along the road, up to 25 m, and the road beside it shorter, and says by how much. Run it again after straighten.py, which writes the lines anew.

`python3 -m tools.streets.profile ROAD.json SOURCES STRETCHES "ref=CA 1"` then goes down the road that was built and names what is missing of it or too steep.

**A bridge without a `layer` is one all the same** in open country. Many a map forgets the tag, and the ground would then come up to the road all along it. One with another road below it stays on the ground, because a bridge over a road is left out here. A path below it, or a drive or a track below a road that leads somewhere, is left out instead, from the last place where it meets another way.
**A bridge is often shorter than its line on the map.** `decks` among the corrections, `{"way/1": [[lon, lat], [lon, lat]]}`, says where it begins and ends. Before and after it the road lies on the ground. `crossings.py` finds that
out by itself: it matches the map's bridges with the [National Bridge Inventory](https://geodata.bts.gov/) of the USA for year, spans and widths, takes the height of the deck from a laser survey, and writes a plan for `bridge.py`.

```sh
python3 -m tools.streets.crossings crossings.json FOLDER        # after straighten.py, before build.py
```

It names arches and trusses and leaves them to you: they are what people come to see. An old bridge has often been drawn in the journal of its builders: lay that drawing over the laser points, and what the deck hides from above is known as well.

**A road below a roof**, for the stones or the snow that slide over it, is `gallery.py`. It takes a plan much like a bridge's and writes the same files. Read the roof, its edge and the steps of its end walls off laser points: the ground model below it is often older than the roof, or
has the roof as a hill. Give `growth.py` the same plan as `galleries`, or it plants a wood on it.

```sh
python3 -m tools.streets.gallery PLAN.json MAP_FOLDER TOWN OUT      # OUT is one more folder beside the bridges
```

`route.py` gives the line of a long road by its numbers, `{"CA 1": 1.0}`, for `tools/landscape/onward.py` to cut into stretches.

## What comes out

| File | Holds |
| --- | --- |
| `town.json` | The sections, the slope, trees, the rules and corrections used, the report, and who made the map |
| `s_X_Z.glb.bin` | One section of 64 m, one mesh for each finish: `road`, `pavement`, `path`, `kerb`, `line_centre`, `zebra`, `wall`, `roof`, `grass`, `water`, `ground` and so on. The layout is in metres |
| `levels.bin`, `walls.bin` | What every square decimetre is, and the outer walls, for feet |
| `network.json` | Lanes and turns with direction, width, speed, right of way, phase of the lights, and which turns cross |
| `buildings.json` | Each building with height, where that number came from, and `fronts`: every wall that faces a street, left to right as seen from it, with the street's name |

`fronts` is where a real house front belongs. The walls themselves are plain. Photograph the row, take its proportions and materials from there, and put
the front on the segment. A real front made for one wall is worth more than a pattern repeated over a street.

## Limits

- One level. Bridges over water are flat and have no parapet, a bridge over a street and tunnels are left out and named in `other_levels`. Look at that list: a road that lacks its bridge ends there, and everybody turns round. A street that joins at the end of a bridge is not below it.
- Flat roofs, no `building:part`, no arcades. Buildings that start above the ground are left out.
- No overhead wires, street furniture or parked cars. Trees are listed, not planted.
- A one-way street that riders may use both ways (`oneway:motorcycle=no`) is one-way for all.
- About 4 km on a side at most in one go, and 12 seconds to build a large one.

## How it is made, and why so

[osm2streets](https://github.com/a-b-street/osm2streets) (Apache 2.0, pinned in `package-lock.json`, not copied here) knows how lanes and junctions are tagged
in many countries. It is asked for that alone: it uses stock widths, and always drives on the side of the country it finds. Every shape is therefore made
here, from the widths in the tags, corrections and rules. [OSM2World](https://github.com/tordanik/OSM2World) (MIT) makes finished models of whole
towns. It was not used because the same definition must also carry feet and traffic. Overpass serves the map.

The map is © OpenStreetMap contributors under the [ODbL](https://www.openstreetmap.org/copyright). Show that credit in the game. What this tool writes is a
database derived from it: whoever gets the game may ask for it under the same licence. Keeping `sources/map` and the result public settles that. Do not mix in
data whose terms forbid it.

## Beside the road: car parks, forecourts, yards

`lot.py` makes one from a laser survey and a plan drawn over aerial photographs: surfaces with their real slopes under the parked cars that hide them, kerbs with dropped
stretches, stalls that a car can stand in, arrows, hatching and signs of access. Everything is laid out in metres along the road and out from it, so it follows a bend.

```sh
python3 -m tools.streets.lot fit plan.json sheets.json          # reads the survey once. Keep the file with the place
python3 -m tools.streets.lot make plan.json sheets.json lot.json
```

The head of the file lists all that a plan can say. `python3 tests/lot.py` holds it to an invented yard on a slope beside a bend.

### The yards of a whole street

`yards.py` writes such a plan from a rough one. Draw each yard as a few corners over the photograph, over its houses and into the hill, with its finish, its rows and where one drives in:

```sh
python3 -m tools.streets.yards yards.json plan.json             # `{"sheets": {}}` in none.json: these yards need no survey
python3 -m tools.streets.lot make plan.json none.json lot.json
```

It takes the houses out, the hill that is drawn higher than the yard, and a pit round every trunk. Where the hill was cut stands a low wall. Entrances cross the pavement and come down to the road, into a
lowered kerb or, with `apron`, before one that runs through. Of a row those stalls stay in which a car has room, and it says when somebody who turns in stands before a tree or a parked car after less than 5 m.
What it needs to know is outlines of houses, the ground **as it is drawn**, and trunks, all in the world's metres. The yards are flat: one with a slope of its own is a plan for `lot.py fit`.
`python3 tests/yards.py` holds it to shops on the left of a bend under a hill and to a works yard on the right of a straight road without one. In Malibu 31 yards along 2.7 km take
7 seconds to make.

## The surface of a road

A scan of asphalt repeats every two metres, and so does its crack. `worn.py` takes what a road looks like from a photograph of that road:

```sh
python3 -m tools.streets.worn plan.json OUT --look      # OUT/worn.webp, OUT/worn.json, and pictures of the photograph above what was read
```

The head of the file lists what a plan can say. Look at the pictures: what has the colour of a road and is none, the bed of a lorry above all, goes into `hide`. Name in `paint` where your place paints its unbroken lines, and the
photograph is moved sideways until its own lie there. Best is a photograph of 0.1 m a pixel. At 0.4 only lanes and large patches are left. What was hidden is a guess, and `seen` in worn.json says how much was not.
`streets/worn.gd` of the addon shows it. `python3 tests/worn.py` holds it to a highway on a bend and to a lane without paint.

### Its kerbs

Where one may not stop, where one drives in and where the pavement begins gives a street its order, and none of it is on a map. `kerbs.py` reads it off the same photograph:

```sh
python3 -m tools.streets.kerbs plan.json OUT --look     # OUT/kerbs-N.jpg: both kerbs pulled straight, with a ruler and the places that are red or yellow
python3 -m tools.streets.kerbs plan.json OUT            # OUT/kerbs.json
```

A person looks and writes into the plan where a kerb is painted and where it is lowered. The tool then finds the ends to a hand's breadth, says how much of the paint is left, and names every run in which it cannot find the colour.
It compares colours and not light, so shade does not matter. The photograph wants 10 cm a pixel or finer. `streets/kerb.gd` of the addon draws the result, with the sizes of the road authority's own drawing.
`python3 tests/kerbs.py` holds it to a bend with fresh, worn, shaded and missing paint beside a red roof, and to a straight lane with a blue run.
