# interior

Rooms from numbers. Describe walls, openings, furniture and small things in a JSON file, and get a model with doors that open, seats
to sit on, cups to pick up, floors to walk on and, if you like, baked light. 88 archetypes: [CATALOG.md](CATALOG.md) lists each with
its styles, sizes, finishes and parameters.

```sh
python3 -m tools.interior tools/interior/examples/flat.json out --light draft --maps
```

writes `out/flat.glb`, `out/flat.json`, `out/flat_light/` and the pictures of the finishes, in 19 seconds. Without `--light` and `--maps` it takes
half a second. Drawing needs numpy, `--maps` Pillow as well, `--light` also embreex. A game needs nothing.

## A room

```json
{
 "shell": {"ceiling_height": 2.6},
 "start": [2.6, 2.4],
 "rooms": [{"id": "study", "min": [0, 0], "max": [4, 3]}],
 "openings": [
  {"id": "door", "kind": "door", "wall_axis": "x", "wall_coord": 4, "center": 2.3, "width": 0.85, "from_room": "study", "hinge": 1, "swing_dir": -1},
  {"id": "window", "kind": "window", "wall_axis": "z", "wall_coord": 0, "center": 2, "width": 1.6, "from_room": "study", "sill": 0.8, "height": 2.2, "curtain": {}}
 ],
 "fixtures": [
  {"id": "desk", "type": "desk", "style": "drawer_pedestal", "room": "study", "pos": [2, 0.65]},
  {"id": "chair", "type": "chair", "style": "bucket", "room": "study", "pos": [2, 1.35], "yaw_deg": 180},
  {"id": "books", "type": "bookshelf", "room": "study", "pos": [0.21, 2.2], "yaw_deg": 90}
 ],
 "props": [
  {"id": "mug", "type": "cup", "on": "desk.top", "offset": [0.3, 0, 0.1], "movable": true},
  {"id": "plant", "type": "plant_pot", "room": "study", "pos": [3.6, 0.45]}
 ],
 "finishes": {"floor.main": {"class": "herringbone", "base_rgb": [140, 104, 74], "grain_deg": 45}}
}
```

```python
from tools.interior import read, save            # from the root of this repository

data = save(read("study.json"), "out", name="study", light="web", maps=True)
```

Whole examples are in [examples](examples): a flat, and a ship's cabin that is low, dark and lies the other way.

**Axes.** Metres, `y` up. On a plan with `x` to the right and `z` downward, `pos` is `[x, z]`. Things are modelled facing +Z: `yaw_deg` 0
faces +z, 90 faces +x, 180 faces -z, 270 faces -x. The origin can be anywhere.

**Rooms** are rectangles whose edges run along the *middle* of the walls. Neighbours share an edge. The middle of a thing against a wall
therefore lies half its depth plus half the wall (0.06 m unless `wall_thickness` says otherwise) from the edge. A gap under 3 cm behind it is closed.

| Part | Fields |
| --- | --- |
| `shell` | `ceiling_height`. Optional: `wall_thickness`, `ceiling_finish`, `baseboard` (`height`, `finish`), `cornice` (`height`, `depth`, `finish`), `lamp_color`, `downlight` (`deep` or `flush`) |
| `rooms` | `id`, and `min` with `max`, or `rects` that touch, for an L. Optional: `floor_y`, `indoors`, `finishes` (`floor`, `walls`, `wall_tile`), `soffits` (lower parts of the ceiling), `accents` (a wall or a part of it in another finish), `baseboard`, `cornice: false`, `lighting` (`downlights`: `auto`, `none` or points, and lit `strips`) |
| `openings` | `id`, `kind`, `wall_axis`, `wall_coord`, `center`, `width`, `from_room`. `wall_axis: "x"` is a wall of constant x: `wall_coord` is its x and `center` a z. `to_room` is another room, or left out for the outside. `hinge` and `active` are -1 for the low end of the wall and 1 for the high end, `swing_dir` 1 opens toward larger numbers. A window or a slider can have a `curtain`, an entrance a `landing` |
| `fixtures` | `id`, `type`, `room`, `pos`. Optional: `style`, `yaw_deg`, `size` (what it covers on the plan **after** turning, `[along x, along z]`), `mirror_x`, `params`, `finishes`, `loose` |
| `props` | `id`, `type`, and either `on` (`desk.top`) with an `offset`, or `room` and `pos`. Optional: `style`, `yaw_deg`, `params`, `finishes`, `fit`, `label`, `movable` with `grip` |
| `finishes` | What a role looks like, for the whole place. `maps` holds pictures of your own |
| `start` | A free spot on a floor where somebody begins. It gives the walking grid |

One odd object is an `assembly`: solid boxes, bars, rings and vessels as data. For a kind of thing that others need too, write an archetype.

A description is checked before anything is drawn, and the first slip is told: `sofa: it covers x -0.26 to 0.66 and z 0.45 to 2.75, which is not
all in main`. Rooms into which nobody can walk from `start` are named, not refused.

## Finishes

Builders name roles, such as `joinery.dark`, and never a colour. A role is `{"class": ..., "base_rgb": [r, g, b]}` or `{"same_as": "metal.brass"}`. The
class brings roughness and texture: `finishes.py` has all of them and a neutral default for every role. `finishes` on a fixture or a prop sends one of
its slots to another role: `{"seat": "accent.red"}`. New roles begin with `accent.` or `textile.`.

Plaster, stone, canvas, quilts and prints are drawn. **Wood and fine cloth come from scans**, and without them a drawn figure of the same colour
stands in, which is told. For the real ones:

```sh
python3 tools/polyhaven.py get scans oak_wood_planks natural_walnut_veneer cotton_jersey
python3 -m tools.interior flat.json out --maps --scans scans
```

## What comes out

`NAME.glb` has a node for each room, for each thing that moves (`Part0_0`) and for each curtain, and a surface for each finish, named after its role. Every
node stands at zero except curtains, as [handling](../../addons/anka_world/handling/README.md) wants it. `NAME.json` holds:

| Key | For |
| --- | --- |
| `interactions`, `curtains`, `surfaces` | `handling.gd`, as they are |
| `blocks`, `floors`, `moving`, `grid` | [walking](../../addons/anka_world/walking/README.md) and handling. `grid` only with a `start` |
| `lamps`, `mirrors`, `probes`, `rails` | Lights, mirrors and reflections of the game's own |
| `finishes`, `nodes`, `fixtures` | What is what: classes, moving parts, footprints |
| `light` | The pages of [roomlight](../roomlight/README.md) and how to read them |

`addons/anka_world/interior/furnished.gd` opens both files, imported or not:

```gdscript
const Furnished := preload("res://addons/anka_world/interior/furnished.gd")
var place := Furnished.new()

func _ready():
	add_child(place)                                             # camera and hands are its children too
	place.open("res://places/flat.json")
	place.light(Color(4, 4, 4), Color(1, 0.9, 0.7))              # sky and lamps
	hands.setup(place.model, place.data, place.blocks, camera)   # handling.gd
	ground.floors = place.floors                                 # walking/ground.gd
	ground.blocks = place.blocks
	walker.setup(ground, place.data.grid)
```

## Your own archetypes

```python
from tools.interior import archetype
from tools.interior.registry import num

@archetype("crate", "Storage", "fixture", params=dict(height=num(0.4, 0.2, 1)), slots=dict(body="timber.frame"),
           nominal=(0.6, 0.4, 0, 0), supports=lambda p: {"top": (0, p["height"], 0)})
def crate(s, p):
    """A wooden crate."""
    s.box("timber.frame", 0, p["height"] / 2, 0, 0.6, p["height"], 0.4, 0.01)
```

`s` is the [Scene](scene.py), standing in the thing's own frame with its front on +Z. It has `box`, `prism`, `disc`, `ball`, `rod`, `tube`, `ring`, `beam`, `cushion`,
`patch` and `vessel`, the only way to make something open at the top. `s.solid` stops a walker, `s.interaction` makes a seat or a tap, `s.glow` a lit line. If it is of
use elsewhere, add it here and write the catalogue again: `python3 -m tools.interior.catalog`.

A renderer with needs of its own extends `Scene` and gives it to `draw(place, scene=Mine)`: `boxed` and `refine` hear of every box, `floor_grid` cuts floors finer,
`walk`, `bodies`, `owners` and `patches` hand over what was drawn.

## Costs and limits

- The flat has 179,000 triangles in 106 surfaces and 5.9 MB, the cabin 67,000 in 60. **Two sheer curtains are a third of the flat**: `"curtain": {"params": {"detail": 0.5}}`
  makes them a quarter as heavy. More than two curtained openings share the weight of two by themselves. `--maps` adds about 8 MB.
- Baking: a draft takes 11 to 16 seconds here, `web` or `native` 12 minutes and 1.7 GB for the flat, on
  four cores with much else to do. Both page sizes are lit for either.
- A draft shows blotches on wide plain walls. It is for judging light and layout, not for a game.
- Ceilings are flat, walls straight and at right angles, fixtures turn by quarters, one storey at a time. No stairs, no beams, no sloping roofs.
- **Nobody looks whether two fixtures stand in each other**, whether a door hits a wardrobe, or whether a room is pleasant. Look at a picture:
  `tests/anka_interior_views.gd` takes some.
- Doors between rooms are drawn standing open, and light and grid are made that way. `"shut": true` only puts `rests` into the data. The game closes the door.
- `handling.gd` ties, parts and holds back curtains as the data says (`tied`, `parted`, `drapes`). For sheers that daylight comes through, add `"daylight": true` to an entry. `tv` is a kind it does not know.
- Handles, pulls and cloth may stand up to 10 cm beyond a footprint, leaves and lamps on stems up to 22 cm.
- `furnished.gd` shows colour and baked light, no gloss and no relief. Mirrors stay black without a sky or a mirror of the game's own. The GLB has the maps for more.
- Import the light pages lossless, without mipmaps. A large place fills its page, and the light gets coarser.
- The sizes are those of ordinary homes from 2020 on. Another era needs its own archetypes, and a measured thing its own model.

`python3 tests/interior.py WORK` draws every archetype in every style and checks it: no empty triangle, nothing inside out, inside its footprint, every vessel closed, every side where
the catalogue says, turned and mirrored. It turns both examples by 90 degrees and compares. `tests/anka_interior.gd` then uses them in Godot.

## For a place that has this kit already

Mirasa, where it comes from, takes `tools/interior` as `atum/interior` with its `sync.py` and then keeps only what is about a listing:

- `kit/registry.py`, `shell.py`, `openings.py`, `kitchen.py`, `bath.py`, `furniture.py`, `joinery.py`, `decor.py`, `props.py`, `assemble.py`, `batch.py` and `gltf.py` become imports.
- `kit/scene.py` becomes `class Scene(shared.Scene)` with `INTERIOR = "Apartment"`, `floor_grid` as a property (0 with an atlas, else 13), `boxed` (was `_block`), `refine` (was the test for
  `carrier` round `_refine`), its own `lit`, `patches`, `write`, and `settle`, `lightmap`, `radiosity`, `charts`, `preview`. `solids` wraps `bodies()`, `semantics` wraps `owners()`.
  `lit` and `interior` were functions of the module.
- `kit/schema.py` keeps its unit, palette, photo and exterior forms and takes `check`, `obj`, `arr`, `num`, `opening`, `fixture`, `prop` and `by_kind` from here. Its fixtures add `label` and `anchors`.
- `materials/palette.py` keeps the reading of photographs with `chroma` and `cell` for each class, and its default palette. `materials/surface.py` keeps the tiers.
- `build.py` and `place.py` are not needed there. `build.grid` looks for `tools/walking` under that name, which Mirasa calls `walkgrid`.
- `gltf.Writer("Mirasa")` keeps the name in the file, and with it the bytes. `catalog.render(head)` takes another heading.

## Provenance

Written for Mirasa's homes in December 2026, in use there for three of them, whose measures are not here. All shapes are drawn by rules, none is scanned or taken from a maker, and the
pictures copy no existing work. The two examples are invented. The three scans that `SCANS` names are CC0 from Poly Haven and not included. The move changed no corner
of those homes. One fault was mended on the way: the leaves of `branch_tree` were lit from behind.
