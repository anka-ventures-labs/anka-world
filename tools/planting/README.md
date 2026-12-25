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
| `form` | `tree` (boughs that fill an egg, or `tiers` of them), `palm`, `bush`, `hedge` (one metre of it) |
| `height` `reach` `clear` `bole` | To the top, from stem to rim, to the first bough, radius of the stem |
| `tiers` | Boughs in `storeys` of so many `boughs`, each as long as `profile` says between the first bough (0) and the top (1). `crowding` below 1 sets them closer toward the top, `loose` out of line, `rise` up or down. `tip`: twigs grow smaller to that share of their size at the top, which ends in a shoot. Without it a conifer has a flat top |
| `sway` | How much a stem wanders, 0.25. A redwood has 0.08 |
| `bark_scan` | `{"scan": "metasequoia_bark", "metres": 1.94}`: a folder beside the leaves with scanned bark, and its height. It comes along in `ID.bark.bin`, by the name in `bark`, and `grove.gd` puts it on. Without it stems are smooth |
| `leaf.tone` | Mean colour of the leaves on a photograph in even light, sRGB. The scan keeps its veins. `flip`: leaves whose stalk was taken for the tip |
| `twig` `twigs_like` | Metres that one picture of a twig covers, and how leaves sit on it: `leaves` `leaf` `rosettes` `droop` `forks` |
| `stem` | Radius along a palm's stem from foot (0) to head (1) |
| `fronds` | `feather` or `fan`, `angle` over the horizon of the youngest and the oldest, `droop` and `hang` by their own weight, `pairs` of leaflets and their size, `rows` that make a leaf full like a brush |
| `parts` | Of a `fan`: into how many parts the leaf falls beyond what is `joined`, each bending by its own weight, so that sky shows between them. From `old` on (0 to 1 by age) a leaf closes and wears `old_tone`. `slim` is how wide the blades are, `cup` how far the leaf folds, `roll` how far it turns on its stalk |

A kind may bring `ID.leaf_n.bin` beside `ID.leaf.bin`, of the same size and layout, named `leaf_n` in its row of planting.json. Red and green say how far each spot leans to the right and to the top of the picture, 0.5 for not at all, and blue how much light comes through the leaves there, 1 for a single one. Near by and a street away the light then falls on single leaves. Without it a twig is lit as one plate.

**Tall trees come out of a laser survey**: `tools/measuring/crowns.py` tells how high they are, where the crown begins and how far it reaches at each height. A photograph from the ground shows none of that.
**Grow a kind near the size it will stand in.** A game may stretch it by half. A tree of 24 m that stood in for one of 45 had leaves as long as an arm and boughs down to the ground: take two kinds, a young and a tall one.

Otherwise take the numbers from a photograph with a person or a door beside the plant. Look at `far.bin` before anything else: it shows at a glance whether a kind is itself.

**Considered.** Poly Haven and ambientCG have no palm and no tropical street tree (December 2026), and scanned trees have millions of triangles. Tree generators such as Sapling and ez-tree
make no palms with real leaflets and no pictures for afar. No picture of a leaf was drawn by hand here.

**Limits.** From afar the crown of a palm shows a flat ring where the picture from above cuts through it. Boughs do not fork more than twice. No blossoms or roots. Twigs are flat pictures with one fold: from a hand's width they show it.
