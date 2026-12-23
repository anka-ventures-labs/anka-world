# solids

Meshes for things a player can pick up and look into: cups, vases, basins, boards, handles, spouts. NumPy only, metres,
Y up, no Godot needed to build them.

| Call | Makes |
| --- | --- |
| `hollow_lathe(finish, outer, wall=, liner=, foot=, inner=, ratio=)` | An open vessel as **one closed body** with an outside, a rolled lip, an inside and a floor. Returns pieces and a `Vessel` |
| `revolve`, `ball`, `disc` | Turned solids |
| `prism(w, h, d, radii)` | A board or block with its own radius on each corner |
| `tube(path, radius)` | A bar or pipe along points. Closed paths make a ring |
| `Piece.placed(T, origin, ...)` | Moves, squeezes or mirrors a piece and keeps its faces outward |
| `save(path, name, pieces, finishes)` | A GLB, one surface per finish |
| `check(body, pieces, others)` | Problems with a code and a sentence, and the measured wall |

```python
from tools.solids import check, describe, hollow_lathe, save
mug, vessel = hollow_lathe("glaze", [(.036, 0), (.04, .01), (.041, .095)], wall=.0035, liner="white")
problems, measured = check(describe("mug", vessel), mug)   # [] and the thinnest wall in millimetres
save("mug.glb", "Mug", mug, dict(glaze=(.1, .2, .4, .3, 0), white=(.8, .8, .78, .3, 0)))
```

## Things measured from photographs

For a post, a pump, a letter box: what stands in a street and is moulded, pressed or cast. `recipes/forecourt` made two this way. These need SciPy too.

| Call | Does |
| --- | --- |
| `measured.solve(photographs, points, start, held)` | Finds where pictures were taken and the measures of what is in them, at once, from marked corners. Says how well each is held |
| `measured.flat(picture, camera, ...)` | The picture of a face as a drawing to scale. Read places off it |
| `field.mesh(rule, low, high, step, fine)` | A closed body from a rule: how far a point is from its surface. `cut` and `join` round every edge, `slab` is a flat shape by its corners |
| `field.bar(corners, r, rows)` | An upright bar, such as a column. A rule would waste triangles on it |
| `tube.cable(points, radius)` | A hose or cable that goes smoothly through a few points |
| `fixture_view.gd` | Pictures of the result from four sides, or through the solved cameras beside the photographs |

`tools/vehicles/pack.py` shades and thins them. Give plain light finishes `seams=`, or the dark of a gap runs far into them.
`addons/anka_world/props/fixture.gd` stands them in a place.

## Why a check

A surface of revolution without an inside looks right on a table. Picked up, one sees through its opening. Drawing both sides
of the surface only hides that. `check` casts rays through the mouth and walks into the wall from every part of the inside:

- **S1** nothing leaves through the wall, and nothing else lies in the mouth or shows inside. Pass the triangles of
  neighbours as `others`, in the same frame.
- **S2** one watertight surface, normals outward, no flat triangles, no overlap. Check each body by itself: a mug and its
  handle are two.
- **S3** wall, lip and floor keep their thickness (1.5 mm at least), and the mouth is open.

Leaves, sails and curtains are open on purpose. Do not check those.

## Costs and limits

- A mug has 728 triangles, a smooth vase 2300 and a fine one 5600: about twice the shell without an inside. The check takes
  from a third of a second for the mug to three for the last one, in a build step, never at run time.
- `ratio` squeezes the wall with the vessel: 4 mm at 0.4 leaves 1.2 mm in places, which the check refuses. Start thicker.
- A turned body stands on y = 0. A `prism` is centred on its origin.
- An open box such as a sink is a `receptacle` made of closed boards. Its `along` and `across` reach to the walls, and a wall
  may lie 1 cm behind that.
- `describe` is for an upright vessel where it was made. After `placed`, move `mouth` and `floor` with the same map, and turn
  `along` and `across`.
- A bend of a `tube` of more than about 120° can fold its skin, and the check refuses that. Give the path a point or two more.
- No decals, no handles joined into the body: a handle is a second closed body that reaches into the wall.
- How dark the inside is depends on the game's light and is not checked here.

## Provenance

Written for Mirasa's homes on 22 December 2026 and in use there for vases, cups, basins and toilets, checked on two homes. All
shapes in the test are made up. No scan, photograph or third-party mesh is involved.
