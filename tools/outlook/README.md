# The view out of a window

What one sees out of a room that is high up, for places that cannot afford a town outside: neighbours, trees, roads with cars, courts, and the land or
the roofs to the horizon. One atlas, five meshes, 10,000 to 45,000 triangles, and no file but the three it writes. All of it is drawn from numbers and is an **illustration**: it shows
no real place, and a place that shows it to somebody who may take it for one has to say so.

```sh
python3 -m tools.outlook flat.json game/data/outlook/flat        # flat.glb.bin, flat.webp.bin and flat.json. Needs numpy and Pillow
```

```gdscript
var view := preload("res://addons/anka_world/outlook/outlook.gd").new()
add_child(view)
view.open("res://data/outlook/flat")
view.set_time("evening")
```

[outlook](../../addons/anka_world/outlook/README.md) says how the player lights it.

## When to take which

| You need | Take |
| --- | --- |
| A place one walks or drives through, or a street seen from its own pavement | [streets](../streets/README.md), from the map |
| Hills, a coast, a road in the open | [landscape](../landscape/README.md), from surveys. Its `far.py` makes real hills to 24 km |
| A real house whose windows and doors one comes near to | [architecture](../../addons/anka_world/architecture/README.md) on walls of your own |
| Windows of a room that nobody leaves on that side, from about the second floor up | This |
| The same, and the real town is mapped and there is room for it | `streets` for the block around, seen from above. It costs far more and shows the real outlines |

It does not mix with the first two in one picture: what is far is drawn nearer than it is (see below), and stands in front of real things out there.
Nothing of `streets` or `landscape` could be used inside: both need a downloaded map or a survey, write a town in many sections for somebody who comes near, and have no horizon that a room's small camera range reaches.

## A plan

Metres. `anchor` is the middle of where eyes are, in the room's own axes, with Y up and the floor wherever the room has it. **Everything else is measured from the anchor**: x to the right, y up, and -z ahead.

```json
{
  "anchor": [4.0, 1.5, 0.5], "height": 48, "turn": 0, "land": "country",
  "home": [[-6, -0.5], [8, -0.5], [8, 11], [-6, 11]],
  "windows": [{"at": [0, -0.5], "way": [0, -1]}, {"at": [-6, 4], "way": [-1, 0]}],
  "boxes": [{"x": [34, 78], "z": [-120, -104], "y": [-48, 6.5], "face": 0},
            {"x": [-60, -16], "z": [-150, -118], "y": [-48, -37], "face": 0, "roof": {"tone": "tiles", "rise": 4}}],
  "faces": [{"storey_m": 3.0, "width_m": 18, "paint": {"wall": [164, 104, 82]},
             "bays": [{"kind": "window", "x": [2, 4]}, {"kind": "recess", "x": [10.5, 14.5]}]}],
  "ground": [{"kind": "pitch", "corners": [[-8, -62], [36, -62], [36, -86], [-8, -86]]},
             {"kind": "road", "corners": [[-420, -196], [420, -176], [420, -162], [-420, -182]]}]
}
```

| Field | Means |
| --- | --- |
| `height` | Of the anchor above the ground outside, 3 to 600 |
| `turn` | Degrees by which all outside is turned to the right of the room, for a room that stands askew to its street. `home` and `windows` are in the room's axes, `boxes` and `ground` in those of the outside |
| `windows` | Where each is and which way it looks. What none of them sees is left out. Without the list everything is drawn |
| `home` | The outline that stays free of houses and trees |
| `boxes` | Neighbours. `y` from foot to top, `face` which of `faces` clads it. `roof`: `tone` (`flat`, `tiles`, `sheet`), `rise` of its ridge, and how many `ridges` side by side, for a hall. Without `rise` it is flat. Give true distances |
| `faces` | At most four fronts: the height of a storey, the width of the piece that repeats, `bays` (`window`, `balcony`, `recess`, `panel`) from left to right, upright `fins`, `bands` false for no slab lines, and `paint` from 0 to 255 as read from a photograph: `wall`, `slab`, `glass`, `frame`, `rail`, `panel`, `cream` |
| `ground` | Patches, each laid over the ones before: `road`, `paving`, `lawn`, `earth`, `water`, `yard`, `pitch`, `court`, `basketball`, and with things on them `trees`, `garden`, `houses` (with `roofs` and `storeys`). Three corners or more, once round, no bend inwards. A road of four corners has lanes and cars, and with `height` it stands on piers |
| `land` | `country`: fields and rows of trees. `city`: houses wall to wall, then roofs to the horizon |
| `local` | See below |
| `about` | Anything, for people. Write there where the numbers come from |

A plan with a fault is refused with a list of all that is wrong, in words. `LOOK` lines tell what is allowed but may look odd.

## What is made up

`LOCAL` in [plan.py](plan.py) holds what differs from country to country: the side people drive on, the paint of their cars and how many are buses, the width, depth, storeys and walls of houses,
whether they have a shop or a garage at their foot, their roofs and how many are of tiles, leaves, and the colours of fields. **Those are invented defaults.** Narrow houses wall to wall under red tiles are right in some countries and wrong at a glance in most.
Give your own under `local`. The tool prints the names of those you left, and `invented` in the JSON keeps them. No court, pitch or neighbour is there unless a plan asks for it.

## Neighbours from photographs

`nearby.py` finds boxes and patches from photographs taken in the room. A storey is about as high everywhere, so a run of counted storeys tells the distance.
What lies on the ground follows from the height of the floor. The cameras come from [measured.solve](../solids/README.md) with corners of the room as marks: this adds only what that cannot do, distances to things nobody can measure.

```python
from tools.outlook import nearby
cameras = {name: nearby.Camera.of(c) for name, c in got.cameras.items()}
marks = {"storey_m": 3.1, "buildings": [{"name": "opposite", "face": 0,
    "runs": [{"photo": "living", "from": [0.570, 0.423], "to": [0.570, 0.613], "storeys": 4},
             {"photo": "living", "from": [0.435, 0.419], "to": [0.435, 0.593], "storeys": 4}],
    "low": {"photo": "living", "at": [0.21, 0.4]}, "top": {"photo": "living", "at": [0.5, 0.1]}}],
  "ground": [{"kind": "court", "photo": "rail", "at": [[0.44, 0.68], [0.55, 0.72], [0.49, 0.90], [0.37, 0.89]]}]}
anchor, boxes, said = nearby.run(marks, cameras, None, 45)          # y = 0 lies 45 m above the ground
patches, more = nearby.ground(marks, cameras, None, 45, anchor)
plan = dict(anchor=anchor, height=45 + anchor[1], boxes=boxes, ground=patches)
```

Marks are shares of the upright picture's width and height. A run goes straight up one line of the building, from slab to slab. Mark two or more far apart: they show how the front stands, and whether they agree.
`low` and `high` are the ends toward smaller and larger x, or z, and `top` the roof. `said` and `more` list what is `guessed`. A tennis court is always about 36 by 18 m within its fence, so it tells whether the height is right.

## How it works

- **True directions, near distances.** What stands beyond 110 m is drawn on its line of sight between 110 and 136 m, what lies on the ground beyond 145 m at 145 m, and the skyline at 420 m. The shader knows the true distance, moves everything
  with the eye by as much as the real thing would seem to stay behind, and hazes by it. So a camera that sees 500 m is enough. From an eye 8 m aside, every corner stands within 0.02 degrees of where it would really be.
- **The ground is painted**, land first and the last patch last, behind all that stands. Its pieces share one plane and cannot flicker.
- **Only what can be seen.** Walls that turn away from everywhere within 10 m of the anchor, or 2 m past the farthest window, are left out. So are roofs of neighbours that end more than 6 m above it.

## Costs and limits

- The two places of `tests/outlook_places.py` have 16,500 and 25,200 triangles, a dense town 62 m below 33,100. 0.7 to 1.4 MB of mesh and 0.1 MB of picture on disk, five draw calls, and 17 MB of picture in memory with its smaller copies, 22 MB with three faces or more. One to two seconds to make. Frame times were not measured on a real graphics card.
- An eye may go some 10 m from the anchor to the sides and 6 m up. A maisonette or a lift shaft needs a second view. Nobody can stand outside.
- The ground is flat and level: no hills, slopes, rivers with banks or shores. A box stands square to its neighbours. For a curved street use several patches.
- House fronts are six pictures, lit windows always the same ones, cars plain boxes that do not move, and trees heaps without leaves. Below a second floor and nearer than some 12 m that shows.
- The painted roofs of a city repeat after 240 degrees and have no lights at night. From more than 53 m up a ring of flat roofs lies before them.
- Seen from more than 45 m up, the houses of a city are drawn fewer and up to twice as wide.
- Things in the light: no shadows of houses on the ground, no reflections in water.
- The ground, the skyline and the haze are drawn with the transparent things. Glass that bends what is behind it, or a camera that blurs by depth, does not know them.

`python3 tests/outlook.py WORK` measures, draws and casts rays. `tests/anka_outlook.gd` opens the results in Godot. `tests/anka_outlook_views.gd` needs a screen: it counts holes and flicker from 18 eyes in both renderers and writes the pictures.

## Provenance

Written for Mirasa's homes in December 2026. The move here first changed no byte of three of those views. Looking at invented places then showed faults that are mended here:
a ring of haze where the near ground ends, the skyline coming through the land for an eye 8 m aside, cars sunk into long roads, seams and two tones of grass, four lanes on a street of two, trees without trunks from a low floor, a band of nothing under the roofs of a
city from far up, and dark towns at night. No photograph, scan or map is in it.
