# Tried, and what came of it

24 to 26 December 2026. Numbers are from software drawing (llvmpipe) unless a line says otherwise. **Nothing here was timed on a real graphics card.**

## Light

| Tried | What came of it | Because |
| --- | --- | --- |
| Godot's quick way of gathering the sky (`realtime`) for matt surfaces | Wrong under a closed sky: an upright patch gets 0.39 of a level one, theory says 0.50. A wall in low sun gets 2.2 where 1.5 is right | It is made for mirrors. `even_sky` does it right and cost 109 ms of processor time a picture against 299 to 324. `light/patches.gd` |
| White walls too dark: blamed on their colour, then on the light from the ground, then on the display curve | None of them | A matt patch in the open settled it in one picture. Do that first |
| More `overcast_gain` against a dull shoulder line on a car (1.3, 2.0, 2.7) | Shoulder 0.24, 0.27, 0.29 of the wall, 0.71 in the photograph | The shape: our door leaned 30 degrees there, about 50 are needed. More light lifts all alike |
| Shade from the screen (SSAO) beside light from the screen (SSIL) | 18 spots off by 0.113 with both, 0.114 with SSIL alone, 0.26 with the field alone, 0.36 with nothing | SSIL takes away as well as it gives. Drop SSAO first if a picture is too dear |
| `tone` of leaves raised by a tenth to lift the upper half of near crowns under cloud | Hardly changed it: 0.47 above and 0.48 below, traced 0.61 and 0.28 | The traced ball is solid, real leaves let light through. More tone shows a seam to the far form by sun |
| A sheen of the sky on all leaves | Grey patches in the shade | Leaves that look down or are seen edge-on mirror their own crown. Now only those that look up |
| Light in rooms by day | Twice too bright: glass let through 0.70 and not 0.36 | A share that lifts lamps at night was on by day as well |

## The dark under things

| Tried | What came of it | Because |
| --- | --- | --- |
| A quad at the height of the road | Vanished under every car at a kerb | The pavement covers it. Now read from the depth on the screen |
| Throwing away pixels whose slope faces down, for the undersides of decks | A bright line at sills and tyres | At a rim the slope is reckoned across two depths and comes out wrong |
| Then: the mean depth of a pixel for its place | A bright line along the kerb and round tyres in slabs | Samples on the slab stay light if the mean lies behind it. Now each pixel says how deep it lies |
| Judging the rims by a small scene only | Said "gone" twice, and it was not | Count in the view that showed the fault. `light/thin_lines.py`, `light/rims.py`, and look enlarged |
| A line of light as a sign that something else is wrong | 134 pixels at the sill before and after, all of them the running board | The count cannot tell a rim from a bright edge before a dark road |

## Cars and their shadows

| Tried | What came of it | Because |
| --- | --- | --- |
| Shadows of light copies only to 90 m | Reported as a saving of 4 to 6 million triangles. It was shadows left out: cars floated at 120 m | A saving is one only if the picture at the far end was looked at. Now a hull of some 120 triangles from 45 m on |
| The light copy's shadow under whole vehicles | Saves next to nothing: 0.00 to 0.06 million a view | There are few whole ones and hundreds of copies |
| One corner for each place in the shadow of a copy | Still slits of light along bonnet and windscreen | Joints do not meet and clear panes are left out. A small hull inside closes them |
| A coat of roughness 0.05 on light copies | Doors like crumpled foil | Normals are right to a degree but turn at each edge. 0.35 now |
| A ReflectionProbe "does not reach a clear coat" | It does | The probe saw no further than its own box and the walls stood outside. Give it `max_distance` |
| The skyline round each car as a row of 256 numbers, no draws | Worse than the sky alone, thrown away | One line of heights has no windows, no colours and a hard edge |
| Mirroring the probe from its first picture on | A car at 49,000 times white for seven pictures | It is whole with the eighth drawn one. Until then the sky |

## Ground, houses, plants

| Tried | What came of it | Because |
| --- | --- | --- |
| Mixing a scan's grain along a line between two colours | A third of the grain was left | Even out the mean instead. `grain` in a row of paving |
| Does the new grain glitter? | Not by this measure: 0.46 to 0.57 of the fine grain is left over between two moved pictures, 0.37 to 0.49 before | `ground/moved.py`. Never watched on a screen |
| Café panoramas behind shop windows | Not used | They do not shift as one drives by. Two rows of cut-out furniture at 1.5 and 3.2 m do |
| Wall scans divided by the wrong mean | Pale plaster 1.4 times too bright | Compare the mean of what is drawn with the mean that was asked for |
| Leaves lit from maps of a wrong handedness | Would have gone unseen | `light/leaf_slopes.gd` checks 30 cases. Green points up in the picture |
| A name in a shader's include that a shader beside it uses as well | White trees, twice | No screen, no error. `tests/shader_names.py` and `tests/anka_scripts.gd` look now |

## Grounds of schools and walks

| Tried | What came of it | Because |
| --- | --- | --- |
| Gates where the lines of the map's lanes cross the outline | Short drives were not found and cut a notch | Lanes end where junctions begin. The asphalt itself says where a drive goes through |
| The shortest way from gate to door | 13 of 48 walks in a town of 385 hectares lay along service roads, and a car drove through five people | A road costs eight times as much now, and `lengthwise()` refuses what is left |
| Walks through the gate of a drive | Always along the drive | A small gate beside it |
| A measure that knows no direction (samples on the road, one every three metres) | Good for finding, wrong for judging | A crossing of a wide junction has as many as a walk along a lane |
| Tests with a plot that has a drive | No tree and no bench grew on plots without one for a day | The distance to nothing is no number, and every comparison with it is false. The first test on an invented plot found it |
| A gate at the end of a drive that runs along the outline | A wall down the middle of the lane | Such a lane belongs to the street |

## Working

- A headless scene shows no fault in a shader and takes other ways through loading. What it says of time and light holds for nobody with a screen.
- Two large pictures at one time were killed for lack of memory at least four times, and took others with them. A large town needs 6 to 9 GB in software drawing.
- `kill` on the leader of a group leaves children that made a group of their own, as `tests/run.sh` does for each part.
