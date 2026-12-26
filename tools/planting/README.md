# Plants from scans, and from proportions and scanned leaves

```sh
python3 -m tools.planting.grow SPECIES.json LEAVES OUT [id,id]      # numpy, opencv. Twenty seconds a kind
```

`LEAVES` holds one folder for each scanned sheet of leaves, with a `_Color` and an `_Opacity` picture, such as [ambientCG](https://ambientcg.com)'s LeafSets and Foliage (CC0).
The leaves are cut apart, set on twigs or fronds, and those on boughs. `addons/anka_world/planting/grove.gd` shows what comes out:

| File | Holds |
| --- | --- |
| `ID_K.glb.bin` | Variant K at two distances, `near` and `mid`, each of `leaf` and `wood`. `COLOR_0`: how far a corner leans with the plant, its phase, how much sky it sees, how it trembles. Wood is drawn from outside only, leaves from both sides |
| `ID.leaf.bin` | 1024 px of twigs, or of a frond, leaflets and stalks. WebP |
| `ID.leaf_n.bin` | Beside the former where a scan tells it, laid out alike: how each spot leans to the picture's right (red) and top (green), and in blue how much light gets through, 1 for a single leaf |
| `far.bin`, `far_n.bin` | Every variant from two sides and from above, and the way each spot faces. Alpha of the second is 1 for leaves and 0.5 for wood, which lets no light through and keeps its own tone |
| `planting.json` | Sizes, triangles, which picture is whose |

## From a scan

A scanned plant of millions of triangles becomes the few thousand of the same files, and stands in the same sheet. Take one wherever it fits: real sprays, real gaps and a real skeleton beat anything grown here.

```sh
python3 tools/polyhaven.py get SCANS tree_small_02 --size 2k        # with the picture of its opacity, which the glTF does not name
```
```json
{"plants": {"shade": {"form": "scan", "scan": "tree_small_02", "height": 9.6, "reach": 4.4, "clear": 2.6, "bole": 0.17, "straight": 0.85, "sprays": 560, "sprays_mid": 300, "leaf_size": 1.8,
  "leaf": {"tone": [0.21, 0.33, 0.12]}, "bark": "bark_smooth", "variants": [{}, {"mirror": true, "height": 9.0, "pruned": 0.2}]}}}
```

`adopt.py` follows the boughs from the foot up and sweeps them again as tubes. The leaves fall into `sprays`. Nine of them are photographed from the scan itself, with their thin wood, and every spray of the crown wears one like it, folded
along its twig and joined to a bough. How much sky a corner sees is counted through the leaves of the scan. The pictures from afar are taken of the scan itself. It needs numpy, scipy and opencv, no graphics card and no Blender, and half a minute to four minutes a kind.

| Word | Means |
| --- | --- |
| `height` `reach` `clear` `bole` | As measured on the real plant, not on the scan. The crown is stretched, its leaves are not |
| `straight` `graft` | How far the stem's bends are taken out, 0 to 1. Or: the crown on a plain young stem up to so many metres, for an old gnarled scan |
| `round` `mirror` `pruned` `bare_side` `again` | An even crown. Another plant of the same scan. Share of the crown in clumps that is missing, in every form alike, more of them on one side (radians). The crown once more, turned by degrees, for a kind that is fuller than its scan |
| `sprays` `sprays_mid` `full` `full_mid` `twigs` | Cards near by and a street away, how much larger than their leaves, and how many boughs are drawn |
| `leaf_size` `cover` `dark` `even` | Larger leaves than in the scan, how well filled a card should be, how dark leaves are behind others, and how much the photographed sprays may differ in size (0.6; less where some leaves come out huge) |
| `keep` `together` | For plants of a few large leaves: triangles near and far, each leaf bent as it was scanned. Several plants of the scan as one: `[node, x, z, turn, size]` |
| `nodes` `wood` | Which plants of a scan that holds several, and the names of materials that are wood although they share a picture with leaves |
| `leaf.scan` | In a `bush`, `hedge` or `tree` that is grown, a scan's name here dresses it in sprays of that scan (`height` of the scan and into how many `sprays` it falls). `leaf.flower` is the colour of its petals |

A `hedge` with `round` has round shoulders. Its picture shows `wall` metres, and with 2 every seed takes another part, so that a long row does not beat every metre.
[recipes/plants/street](../../recipes/plants/street) has such kinds with their scans pinned, and [assets/plants/street](../../assets/plants/street) what came out. `turf.py` makes the picture of scanned grass for `planting/lawn.gd`.

**Measured** on two trees: from the side the near form covers 0.94 to 1.00 of what the scan covers and the simple one 0.92 to 0.98, and in squares of a 32nd of the picture they differ from it by 11 to 23 percent.

**Limits.** A scan is of its own species: the height, breadth and colour can be another's, the leaf cannot. Very fine leaves, such as jacaranda's, run together beyond ten metres and read as large ones.
Bark is a tiled scan, not the plant's own. No blossom but what the scan has.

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
| `stem` `lean` `crook` `vary` | Radius along a palm's stem from foot (0) to head (1). How far its head stands aside, how far the stem bends on the way, and by how much one is higher than the next, each as a share of its height |
| `fronds` | `feather` or `fan`, `angle` over the horizon of the youngest and the oldest, `droop` and `hang` by their own weight, `pairs` of leaflets and their size, `rows` that make a leaf full like a brush. `comb`: pairs of leaflets in the simple form (20, at most half of `pairs`), one triangle each; 0 puts a picture of the leaf on panes instead, which is a third of the triangles and looks like a banana's blade from 30 m |
| `parts` | Of a `fan`: into how many parts the leaf falls beyond what is `joined`, each bending by its own weight, so that sky shows between them. From `old` on (0 to 1 by age) a leaf closes and wears `old_tone`. `slim` is how wide the blades are, `cup` how far the leaf folds, `roll` how far it turns on its stalk |

A kind may bring `ID.leaf_n.bin` beside `ID.leaf.bin`, of the same size and layout, named `leaf_n` in its row of planting.json. Red and green say how far each spot leans to the right and to the top of the picture, 0.5 for not at all, and blue how much light comes through the leaves there, 1 for a single one. Near by and a street away the light then falls on single leaves. Without it a twig is lit as one plate.

**A plant that somebody has modelled from life is better than any made here.** `{"form": "scanned", "model": "fern_02", "height": 0.7, "seeds": [0, 1, 2, 3]}` takes the glTF in that folder beside the leaves, as
`tools/polyhaven.py get LEAVES fern_02 --size 1k` leaves it, with a picture of its leaves (`_diff`) and one of where they end (`_alpha`). `seeds` are the numbers of the models in the file. Near it is what came. Farther off
each leaf is a strip of `panes` (3) that keeps its bend: a tenth of the triangles. It serves plants of leaves alone, such as ferns, agaves and broad weeds, and none with wood. It needs scipy, and a glTF of plain
triangles whose models are neither turned nor stretched: it says so of any other.

**Tall trees come out of a laser survey**: `tools/measuring/crowns.py` tells how high they are, where the crown begins and how far it reaches at each height. A photograph from the ground shows none of that.
**Grow a kind near the size it will stand in.** A game may stretch it by half. A tree of 24 m that stood in for one of 45 had leaves as long as an arm and boughs down to the ground: take two kinds, a young and a tall one.

Otherwise take the numbers from a photograph with a person or a door beside the plant. Look at `far.bin` before anything else: it shows at a glance whether a kind is itself.

**Considered.** Poly Haven and ambientCG have no palm and no tropical street tree (December 2026). Poly Haven's scans of other trees and shrubs are what `form` `scan` is for. Tree generators such as Sapling and ez-tree
make no palms with real leaflets and no pictures for afar. No picture of a leaf was drawn by hand here.

**Limits.** From afar the crown of a palm shows a flat ring where the picture from above cuts through it. Boughs do not fork more than twice. No blossoms or roots. Twigs are flat pictures with one fold: from a hand's width they show it.
