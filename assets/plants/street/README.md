# Plants of a tropical street

Trees, palms, shrubs, hedges and grass for `addons/anka_world/planting`, first made for Vinhomes Ocean Park in Hanoi. Built by [recipes/plants/street](../../../recipes/plants/street). All sources are CC0: [CREDITS.md](CREDITS.md).

```sh
python3 engine.py add ENGINE assets/plants/street          # into game/assets/plants/street
```
```json
"plants": {"folder": "assets/plants/street"}
```

That is for a town that `finish/` dresses. By hand: `grove.open("res://assets/plants/street")`, and `lawn.setup(..., {"turf": "res://assets/plants/street"})` for the grass. Every kind brings its own bark.

| Kind | Is | High | Variants | Triangles near | A street away | Leaves from |
| --- | --- | --- | --- | --- | --- | --- |
| `shade` | Avenue tree, three of different fullness | 9.1 to 10.1 m | 3 | 5,968 to 7,248 | 950 to 1,326 | scan [Tree Small 02](https://polyhaven.com/a/tree_small_02) |
| `broadleaf` | Broad-leaved tree with leaves in whorls | 7.8 to 8.4 m | 2 | 5,494 to 5,610 | 772 to 970 | scan [Island Tree 01](https://polyhaven.com/a/island_tree_01) |
| `street_a` | Thin lopsided tree, leaves in tufts. Stands where mangos do | 6.5 to 7.4 m | 2 | 5,080 to 5,296 | 888 to 1,020 | scan [Island Tree 02](https://polyhaven.com/a/island_tree_02) |
| `street_b` | Small-leaved tree with a wide open crown | 6.5 to 7.1 m | 2 | 4,860 to 4,986 | 666 to 834 | scan [Jacaranda Tree](https://polyhaven.com/a/jacaranda_tree) |
| `street_c` | Small round tree | 4.6 to 5.1 m | 2 | 4,550 to 4,702 | 742 to 760 | scan [Tree Small 02](https://polyhaven.com/a/tree_small_02) |
| `lane` | The same with a fuller crown | 4.6 to 4.9 m | 2 | 5,510 to 5,672 | 802 to 844 | scan [Tree Small 02](https://polyhaven.com/a/tree_small_02) |
| `mantaly` | Terminalia mantaly by its storeys | 7.7 to 7.9 m | 3 | 8,636 to 8,640 | 950 | grown, in sprays of [Island Tree 01](https://polyhaven.com/a/island_tree_01) |
| `shrub` | Loose shrub on several stems | 1.5 to 1.7 m | 3 | 2,284 to 2,500 | 394 to 442 | scan [Searsia Lucida](https://polyhaven.com/a/searsia_lucida) |
| `ball` | Bush clipped round | 1.2 m | 3 | 1,680 | 140 | grown, in sprays of [Shrub 04](https://polyhaven.com/a/shrub_04) |
| `hedge` | Clipped hedge, one metre | 0.7 m | 4 | 418 | 22 | grown, in sprays of [Shrub 04](https://polyhaven.com/a/shrub_04) |
| `hedge_low` | Low yellow-green hedge, one metre | 0.4 m | 4 | 478 | 22 | grown, in sprays of [Shrub 04](https://polyhaven.com/a/shrub_04) |
| `bed` | Low green between flowers, one metre | 0.4 m | 2 | 398 | 22 | grown, in sprays of [Shrub 04](https://polyhaven.com/a/shrub_04) |
| `ground_cover` | Large pointed leaves that cover the soil | 0.6 m | 2 | 216 to 232 | 28 | scan [Anthurium Botany 01](https://polyhaven.com/a/anthurium_botany_01) |
| `bloom` | Red flowers, one metre | 0.5 m | 2 | 334 | 14 | grown out of leaves, LeafSet024 |
| `bloom_white` | White flowers, one metre | 0.5 m | 2 | 334 | 14 | grown out of leaves, LeafSet024 |
| `fan_low` | Fan palm without a stem | 2.1 m | 2 | 2,192 | 530 | grown out of leaves, Foliage006 |
| `coconut` | Coconut palm | 11.1 to 11.2 m | 2 | 12,640 | 1,682 | grown out of leaves, Foliage006 |
| `royal` | Royal palm | 12.7 to 12.9 m | 2 | 9,144 | 1,202 | grown out of leaves, Foliage006 |
| `fan` | Fan palm with a skirt of old leaves | 8.8 to 9.0 m | 3 | 3,792 | 914 | grown out of leaves, Foliage006 |

- **No scan is of the species that stands in Hanoi.** Height, breadth and colour are of the real plant where a photograph gave them and estimated elsewhere, the leaf is not. What is which stands in `from` of the recipe.
- Colour of `hedge_low` and `ground_cover`: from one photograph under a closed sky, beside kerb and asphalt whose brightness was assumed.
- `street_b`: its leaflets are finer than a pixel from some ten metres on and run together, so it reads as a tree with larger leaves.
- Turn hedges by lot, half round or not: each variant shows its own part of the face, and a row then does not beat.
- `ID.leaf_n.bin` holds slopes and thickness of the leaves, which `leaf.gdshader` reads.
- Software renderer only. Nobody has measured a frame on a real card.
