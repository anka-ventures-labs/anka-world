# roomlight

Light for a room that stands still, baked into pictures: sky, lamps and every bounce between surfaces. A browser or a phone
then shows soft daylight for the price of two texture reads. Sky and lamps stay apart, so a player moves from noon to night,
or flips a switch, without a second bake.

Baking needs numpy, Pillow and embreex (`pip install embreex`). Running needs nothing.

```python
from tools.roomlight import Patch, lightmap      # from the root of this repository

# pieces: the surfaces, see below. folder: a pathlib.Path

patches = [Patch(piece, group="Kitchen", finish="paint", moving=False) for piece in pieces]
made, _ = lightmap(patches, lit_=[True] * len(patches), structure=[p.flat for p in patches],
                   rho={"paint": [0.8, 0.8, 0.78]}, spots=[[1.5, 2.43, 1.5]])
made.save(folder, "web")            # light0.png and tint0.png
uv2 = [made.uv("web", piece) for piece in pieces]     # one pair per corner, for the second UV set
pages = made.public()               # page of every group, and light_scale of every page
```

## What goes in

Metres, Y up, every corner within 2 km of the origin. A **piece** is `(corners, normals, anything, triangle index)`, all numpy arrays:

- a grid with its `width` as an attribute, the corners per row. Its faces are `[0, 1, w, 1, w+1, w]` per cell, or
  `[1, 0, w, w+1, 1, w]` where it is mirrored;
- or a fan round corner 0 with `width` 0, whose first and last rim corner coincide.

The triangles may come in any order, each from any of its corners.

The builders of [solids](../solids/README.md) make such pieces. Optional attributes: `wall`, the thickness behind the piece,
which keeps rays out of thin walls, and `body`, one object shared by all pieces of a solid.

**A surface exists on the side its normals face.** The walls of a room face inward and need no back. Whatever is seen from both
sides, such as a roof or a shelf, must be a closed body, if only 4 mm thick: light passes a single sheet from behind.

| Argument | Meaning |
| --- | --- |
| `patches` | Every opaque surface, also those nobody sees: all stop light and return it. Leave glass out |
| `lit_` | Which patches get texels |
| `structure` | Walls, floors and ceilings: they get more texels, and corners do not turn black |
| `rho` | Mean colour of each finish, linear, three numbers |
| `spots` | Downlights that shine straight down. The lens is taken 3 cm below the given point |
| `spot` | Their `range` in metres, half `angle` from 5 to 90 degrees and `taper` |
| `strips` | Lit lines: `from`, `to`, `facing`, `reach`, `power` |
| `sky` | Colour from unit directions, `(n, 3)` in and out. The default is a cloudy sky over dull green ground |
| `draft` | A coarse bake in seconds, one tier only |
| `tiers` | Page sizes and gutters. The default is `web` at 2048 and `native` at 4096 |

A group with `moving=True` is lit where it stands and leaves no shadow on the room. `Hidden` proves which faces nobody can ever
see, so they need no texels.

## What comes out

Per page `light` (RGBA8) and `tint` (RGB8, half the size). `light` holds the square roots of sky, lamps and downlight pools over
`light_scale`, and in alpha how open the nearest 35 cm are. `tint` is the colour that sky and lamps have together, with a largest
channel of 1. Both are plain numbers: import them lossless, without mipmaps. `addons/anka_world/roomlight/roomlight.gdshaderinc` reads them.

A surface shows `rho * (tint * (sky * sky_light + lamps * lamp_light) + pools * lamp_light)`.

## Costs and limits

- A home of 90 m² with 4,100 lit patches took 2 minutes and 1 GB on an Apple M2, and one page per tier.
- The same input gives the same bytes on the same machine and library versions.
- Diffuse light only. Mirrors and gloss belong to the player. Sunbeams do too: the sky has no sun disc in 128 rays.
- **One tint for sky and lamps.** Where both arrive with different colours, each shows the mix, also when the other is off. Bake
  with near white sources and give them their colour with `sky_light` and `lamp_light`.
- Six bounces. A white closed room loses more by that than a grey one.
- What stands on a surface when it is baked leaves its shadow there.
- Texels are 1.6 to 2.2 cm wide on structure and 2.4 to 3.5 cm elsewhere, depending on how full the page is. `native` has half
  of that, a draft is coarser. Finer shadows blur.
- Groups share up to eight pages, and a group never spans two. More is refused.
- Fixed: a downlight's lens of 7 cm, contact shade up to 35 cm, rays that start 4 mm off a surface and 2 cm off its joints.
- Malformed shapes, normals, colours, lamps and page sizes are refused with a reason. Not every wrong scene can be: see above for
  single sheets.

`python3 tests/roomlight.py WORK` compares it with cases that have a known answer: open ground, white things in white fog, the
exact share of a window, the falloff under a lamp, and the light that a closed room must keep. The example above is run too.

## Provenance

Written for Mirasa's homes in December 2026. The move here changed no byte of two drafts. Two independent reviews then found
nine faults, among them lost energy in coloured light, so pictures made before that differ from what this makes.
