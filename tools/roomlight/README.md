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
| `strips` | Lit lines: `from`, `to`, `facing`, `reach`, `power`. A `hue`, `"#ffb060"` or three linear numbers, gives one a colour without making it brighter, and its bounces carry the colour on |
| `knee` | `KNEE` keeps the glare beside a lamp from taking the range of the whole page, see below. The default changes nothing |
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

## Smooth ceilings

One scale serves a whole page. Beside a lit strip a few texels can be a thousand times as bright as the ceiling, which then has six of the
255 codes and shows them as patches with hard edges. `lightmap(..., knee=KNEE)` takes lamps and pools as they are up to 0.6 and 1.0, bends
what is above and never passes 1.5 and 2.0. That is white on any screen while `lamp_light` is about 1. If yours is much lower, give limits of
your own: `{atlas.LAMP: (start, limit)}`. It also mixes two neighbouring codes texel by texel, so that a slow change has no steps. `{}` only mixes.
Light under the knee stays right to one code, and to a few hundredths of one over an area. A gleam beside a lamp comes out dimmer than it is.

## Looking for faults

```python
made, (_, _, pairs) = lightmap(...)
problems, report = check(made, patches, rho, eyes, pairs, strips)     # with a sky of your own also sky=
```

`eyes` are points where a visitor can be, a few in each room. What none of them sees is not judged. `problems` are pairs of a kind and a sentence:

| Kind | Said when | What to do |
| --- | --- | --- |
| `seam` | Light or tint steps by more than 3% where two charts of one wall or ceiling meet | A fault of this baker. Please report it |
| `code` | One code of 255 is more than 8% of the light on an ordinary wall | Bake with a `knee`. A big page may also hold one very bright room |
| `wedge` | More than 10 cm² of an edge is far darker than all that it faces | A thing hangs less than 3 cm off a wall, or is sunk a little into it. Close the gap or widen it |

It reads the finished pages and shares no filter or offset with the baker. Only flat `structure` that stands still is judged, and `report` counts the seams that were left out
because one side is curved. In a draft it looks for wedges alone. It came out of the gates of Mirasa's homes, where wedges were real: here the test
paints one by hand, because gaps of 2 to 35 mm in simple rooms made none.

## Reflections of an L-shaped room

`boxes.neighbours(probes, rooms)` tells each reflection box which others of its room it touches, for
[boxes.gdshaderinc](../../addons/anka_world/roomlight/README.md).

## Costs and limits

- A home of 90 m² with 4,100 lit patches took 2 minutes and 1 GB on an Apple M2, and one page per tier.
- The same input gives the same bytes on the same machine and library versions.
- Diffuse light only. Mirrors and gloss belong to the player. Sunbeams do too: the sky has no sun disc in 128 rays.
- **One tint for sky and lamps.** Where both arrive with different colours, each shows the mix, also when the other is off. Bake
  with near white sources and give them their colour with `sky_light` and `lamp_light`.
- Six bounces. A white closed room loses more by that than a grey one.
- What stands on a surface when it is baked leaves its shadow there.
- A coloured strip leaves its tint on what it shines on also when the lamps are off, by the same rule.
- `check` took 0.2 s for a cabin of 18 surfaces with five eyes. Nobody has timed it on a whole home.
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
`knee`, `hue` and `check` were written for the same homes and came later. Without `knee` and `hue` every byte is as before.

**For Mirasa:** bake with `knee=KNEE` and turn a strip's `color` into `hue`. Then drop `KNEE`, `tame`, `grain` and `repaint` of `habitat/pack.py`,
`hue` and `colour` of `habitat/bake.py` and the two calls in `kit/scene.py`, or coves are coloured twice. White rooms give the same bytes as those did. Coves change, since
the colour is now part of the solution and bounces on. `neighbours` of `kit/batch.py` is `boxes.neighbours`. The gates of `kit/light.py` read exported files and stay.
