# finish

A mapped town that opens with everything a street has: aged ground, weathered fronts with shops and rooms, a sky with cloud, trees, lamps, wires, tubs and litter. It
draws nothing itself. It gives `paving/`, `fronts/`, `planting/`, `roadside/`, `vegetation/`, `environment/` and `lighting/` what they need, out of a **finish pack** and what
`tools/finish` worked out from the plan of the town. `streets/life.gd` adds who moves in it.

**All of it is a stand-in.** A pack says what such a city usually looks like. Nothing in it was measured in your street, and the game prints that at every start.

| File | Is |
| --- | --- |
| `finish.gd` | Puts it together. Its head says in which order |
| `../roadside/gather.gd` | Melts the small things near the eye together, two draws for a square of 32 m |
| `packs/base.json` | What every pack stands on |
| `packs/tropical_city.json` | Narrow plastered houses over shops, small pavers, poles with cables, evergreen trees, scooters |
| `packs/dry_coast.json` | Thick plastered or stone houses with shutters and tiled roofs, slabs, palms and oaks |
| `packs/temperate_brick.json` | Brick terraces with sash windows, concrete slabs, limes |

A place asks for one in `data/place.json`, and lays its own values over it:

```json
"finish": {"pack": "tropical_city", "from": "chosen", "over": {
  "ground": {"rows": {"pavement": {"joint": [0.3, 0.3, 0.004, 0.0], "low": [0.42, 0.31, 0.27], "from": "photograph 12, laid flat"}}},
  "walls": {"named": {"way/123": "block"}, "signs": ["what is written there"]}}}
```

Then `python3 -m tools.streets.build` dresses the town as it builds it. After a change of the pack alone, `python3 -m tools.finish.dress TOWN OUT PACK OVER.json` takes seconds.
Words in `over` replace single values. A list, or a choice such as `kinds` and `style`, is replaced as a whole. Put a `from` beside every measured value.

## A pack

| Part | Holds |
| --- | --- |
| `town` | What `tools/streets/rules.json` should guess here: storeys, widths |
| `ground` | `rows` for `paving/`, `broad`, `paint`, how often a street was dug up (`mended`), long cracks and sealed seams (`cracks`), what plain ground is (`wild`, `near_house`) |
| `walls` | `skins`, `palettes`, `kinds` and `styles` for `fronts/`. `choose` says by height, area, use and number of fronts which house gets which style. `vary` and `differ` make several tins of every paint. `weather`, `bills`, `across`. `signs`: what is written over shops, in which font and look, and the `trade` that says which goods lie under it (`assets/goods/shops`) |
| `plants` | Which of the plants in `assets/finish/PACK` stand along streets, in yards and in tubs, how far apart |
| `things` | Lamps, poles with cables, bins, drains, manholes, scooters before shops, litter. `company`: the groups that sit, eat, sell and talk before the houses, each a list of things and people in metres from the wall, with `menus`. `trim`: downpipes, gutters, meters, steps and creepers. `gate`: yards behind bars |
| `life` | How many drive and walk, how many of them on two wheels, and which `assets` a new place should carry for that |
| `night` | Lamps, the share of rooms with a light and of shutters that are up, by the hour |
| `sky` | How much cloud and haze |

## Cost

Counted in a quarter of Saigon of 500 by 440 m with 1,006 houses. **Frame times were not measured:** there was only a software renderer. Measure with `lab/pace.gd` before you believe that it runs.

- A pixel of street reads 9 pictures instead of 5: a finer copy of the scan at one's feet, a wide one, the map of trenches and the sky share came to it. With `lean` it is 6. A wall reads 3 to 5 more than before.
- Sky share and ground height of the whole town are one map (`environment/still.gd`), worked out beforehand. Nothing is drawn for it.
- `finish.cheap = true` before `open()`, or `-- --cheap` for the starter: one copy of each scan, geometry of fronts to 45 m in place of 90, trees leaf by leaf to 14 m in place of 28, five real lamps in place of fourteen, small things half as far.
- In the street view from the wheel: 1,294 draws and 7.9 million triangles, shadow maps counted, before scooters and whole vehicles were kept nearer to the eye. That has cut the cheap way from 6.0 to 2.6 million at 584 draws. The full
  way was not counted again. Light copies of scooters and their shadows were the largest part: `life.stands`, `life.whole` and `life.most` are the first to turn down.
- Files: 8 MB of scans for all packs, 3 to 7 MB of plants for each.

## Limits

- It knows rules, not your street. Whoever lives there will see at once that it is another one.
- Level pavements only in the pictures: on a slope trees, lamps and litter stand right, joints of pavers run with the nearest street.
- One picture of streaks for all walls. Steps lie before a house and not before its very door, for only the shader knows where that is. Pipes and meters may cross a window.
- Panes mirror an invented row of houses, not the real one across.

Checked by `tests/finish.py` and `tests/anka_finish.gd` in the invented quarters, one on a slope, and by eye in Saigon.
