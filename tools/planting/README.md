# Plants from proportions and scanned leaves

```sh
python3 -m tools.planting.grow SPECIES.json LEAVES OUT [id,id]      # numpy, opencv. Twenty seconds a kind
```

`LEAVES` holds one folder for each scanned sheet of leaves, with a `_Color` and an `_Opacity` picture, such as [ambientCG](https://ambientcg.com)'s LeafSets and Foliage (CC0).
The leaves are cut apart, set on twigs or fronds, and those on boughs. `addons/anka_world/planting/grove.gd` shows what comes out:

| File | Holds |
| --- | --- |
| `ID_K.glb.bin` | Variant K at two distances, `near` and `mid`, each of `leaf` and `wood`. `COLOR_0`: how far a corner leans with the plant, its phase, how much sky it sees, how it trembles |
| `ID.leaf.bin` | 1024 px of twigs, or of a frond, leaflets and stalks. WebP |
| `far.bin`, `far_n.bin` | Every variant from two sides and from above, and the way each spot faces. Alpha of the second is 1 for leaves and 0.5 for wood, which lets no light through and keeps its own tone |
| `planting.json` | Sizes, triangles, which picture is whose |

## A sheet

```json
{"plants": {"royal": {"form": "palm", "height": 8.0, "reach": 3.6, "stem": [[0, 0.27], [0.35, 0.24], [1, 0.14]], "shaft": {"length": 1.5, "tone": [0.36, 0.48, 0.2]},
  "leaf": {"scan": "Foliage006", "use": [1, 2, 6, 7], "tone": [0.27, 0.39, 0.13]}, "bark": "bark_palm", "bark_tone": [0.62, 0.6, 0.55], "seeds": [1, 2],
  "fronds": {"kind": "feather", "count": 16, "length": 3.9, "angle": [84, -8], "droop": 1.25, "stalk": 0.12, "pairs": 64, "leaflet": 0.72, "blade": 0.045, "rows": [-28, 5, 38]}}}}
```

| Word | Means |
| --- | --- |
| `form` | `tree` (boughs that fill an egg, or `tiers` of them), `palm`, `bush`, `hedge` (one metre of it), `scanned` (a low plant that came as a model, see below) |
| `height` `reach` `clear` `bole` | To the top, from stem to rim, to the first bough, radius of the stem |
| `tiers` | Boughs in `storeys` of so many `boughs`, each as long as `profile` says between the first bough (0) and the top (1). `crowding` below 1 sets them closer toward the top, `loose` out of line, `rise` up or down. `tip`: twigs grow smaller to that share of their size at the top, which ends in a shoot. Without it a conifer has a flat top |
| `sway` | How much a stem wanders, 0.25. A redwood has 0.08 |
| `bark_scan` | `{"scan": "metasequoia_bark", "metres": 1.94}`: a folder beside the leaves with scanned bark, and its height. It comes along in `ID.bark.bin`, by the name in `bark`, and `grove.gd` puts it on. Without it stems are smooth |
| `leaf.tone` | Mean colour of the leaves on a photograph in even light, sRGB. The scan keeps its veins. `flip`: leaves whose stalk was taken for the tip |
| `twig` `twigs_like` | Metres that one picture of a twig covers, and how leaves sit on it: `leaves` `leaf` `rosettes` `droop` `forks` |
| `stem` | Radius along a palm's stem from foot (0) to head (1) |
| `skirt` | `{"count": 34, "length": 1.9, "tone": [0.45, 0.36, 0.24]}`: the dead fans that hang round the stem below the crown of a palm that nobody trims, so many over so many metres. For `fan` only |
| `fronds` | `feather` or `fan`, `angle` over the horizon of the youngest and the oldest, `droop` and `hang` by their own weight, `pairs` of leaflets and their size, `rows` that make a leaf full like a brush |

**A plant that somebody has modelled from life is better than any made here.** `{"form": "scanned", "model": "fern_02", "height": 0.7, "seeds": [0, 1, 2, 3]}` takes the glTF in that folder beside the leaves, as
`tools/polyhaven.py get LEAVES fern_02 --size 1k` leaves it, with a picture of its leaves (`_diff`) and one of where they end (`_alpha`). `seeds` are the numbers of the models in the file. Near it is what came. Farther off
each leaf is a strip of `panes` (3) that keeps its bend: a tenth of the triangles. It serves plants of leaves alone, such as ferns, agaves and broad weeds, and none with wood. It needs scipy, and a glTF of plain
triangles whose models are neither turned nor stretched: it says so of any other.

**Tall trees come out of a laser survey**: `tools/measuring/crowns.py` tells how high they are, where the crown begins and how far it reaches at each height. A photograph from the ground shows none of that.
**Grow a kind near the size it will stand in.** A game may stretch it by half. A tree of 24 m that stood in for one of 45 had leaves as long as an arm and boughs down to the ground: take two kinds, a young and a tall one.

Otherwise take the numbers from a photograph with a person or a door beside the plant. Look at `far.bin` before anything else: it shows at a glance whether a kind is itself.

**Considered.** Poly Haven and ambientCG have no palm and no tropical street tree (December 2026), and scanned trees have millions of triangles. Tree generators such as Sapling and ez-tree
make no palms with real leaflets and no pictures for afar. No picture of a leaf was drawn by hand here.

**A sheet's green is that of a leaf.** On photographs that people take, sunlit leaves are up to twice as bright as they are. In the light of a game such a tree glows yellow. A single leaf reflects 0.05 to 0.10 of green light, half of that of red and blue
(sRGB about 0.24, 0.29, 0.18 for an oak), and a whole crown seen from above some 0.045. `asphalt` in `tools/landscape/growth.py` measures the crowns of a place.

**Limits.** Boughs do not fork more than twice. No blossoms or roots. Twigs are flat pictures with one fold: from a hand's width they show it.
