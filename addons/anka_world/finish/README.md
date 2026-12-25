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
| `grounds` | Edges, gates, courts and trees of schools, temples and the like by kind: [tools/grounds](../../../tools/grounds/README.md) |
| `things` | Lamps, poles with cables, bins, drains, manholes, scooters before shops, litter. `lane`: what stands lengthwise by a wall whose pavement is too narrow for rows. `company`: the groups that sit, eat, sell and talk before the houses, each a list of things and people in metres from the wall, with `menus`. One group at most before each house front, or before each shop with `"each": "shop"`, for maps on which a whole row is one house. `wall` is how far out they begin, or a list of distances to try. A thing `sunshade` is a parasol, `sunshade` beside `kinds` says how large and which colour. `trim`: downpipes, gutters, meters, steps and creepers. `gate`: yards behind bars |
| `life` | How many drive and walk, how many of them on two wheels, and which `assets` a new place should carry for that |
| `night` | Lamps, the share of rooms with a light and of shutters that are up, by the hour |
| `sky` | How much cloud and haze |

### What a place knows better than its pack

All of it goes into `over`, tested by `tests/finish.py`:

| Word | Does |
| --- | --- |
| `ground.areas` | `[{"row": "soil", "ring": [[x, z], ...]}]`: plain ground by polygon. The row `split` is a plot that is paved at its edges and lawn within, by `ground.split`: `{"paved": "yard", "lawn": "grass", "edge": "kerb", "metres": [from the kerb, from a wall]}` |
| `plants.folder`, `plants.barks` | Its own plants, as `tools/planting` makes them, by their path in the game: `"assets/plants"`. `barks`: `{"bark_palm": {"scan": "assets/scans/bark_palm.scan.bin", "rings": 0.11}}` |
| `plants.street.named`, `.by_kind` | Trees by the name or the kind of a street: `{"Hải Âu 10": {"tree": ["mango", "mango", "flame"], "every": 7, "median": "fan", "rows": 2, "apart": 7}}`. `median` is what stands down the middle between two carriageways |
| `plants.beds` | Hedges and flowers in rows beside a kerb: `[{"street": name, "beside": a house, "within": 95, "rows": [{"off": 0.42, "plants": ["hedge"], "every": 0.55}]}]` |
| `walls.dress` | What people add, by style: the shares of cells with `ac`, `washing`, `plants`, `shut` (a blind let down) and `screen` (bars over all of it) |
| `walls.sign_share`, `walls.sign_tones` | How many of the shops of a style have a sign, and pairs of ground and ink for all signs |
| `walls.styles.NAME.zones[].rows.corner` | The side of a corner house, beside `front` and `side`: windows and shops round the corner in place of a bare wall |
| `walls.inside` | How much of a body on a roof has to lie over its house, 0.85 in the packs. An L-shaped house once carried a row of attics across the street |
| `life.people`, `life.hats` | Which folder of `assets/people` walks here, and how many outside wear a hat of palm leaves |
| `life.park` | `"half"` on the pavement, or `"road"`: all wheels beside the kerb, and nobody where the road is too narrow. `town.lay_by` names the kinds of street that get a strip for it where the map says nothing |
| `walls.mended` | Render mended in squares, 0 to 2, apart from `weather` |
| `night.homes`, `.tones`, `.floors` | How lived-in towers and rows are lit: see `fronts.rooms` |
| `walls.daylight` | How much of the sky outside a window lights the room behind it by day, 1 in the packs, 0 as before |
| `life.parked` | The share of the kerb with cars, by kind of street, `life.home` how many of those are there at each hour, and `life.shares` how common each folder of `assets/cars` is. Only cars that nobody sees drive off or arrive |
| `things.car` | Cars before shops and houses: `off` metres from the wall, `share` of the places, `step` between them, `least` length of the wall. A place stays empty where a hand cart and two people could not pass |
| `night.show` | `[[hour, share], ...]`: when strips and points of light on towers burn. Without it they burn as long as street lamps do |

## Cost

Counted in a quarter of Saigon of 500 by 440 m with 1,006 houses. **Frame times were not measured:** there was only a software renderer. Measure with `lab/pace.gd` before you believe that it runs.

- A pixel of street reads 9 pictures instead of 5: a finer copy of the scan at one's feet, a wide one, the map of trenches and the sky share came to it. With `lean` it is 6. A wall reads 3 to 5 more than before.
- Sky share and ground height of the whole town are one map (`environment/still.gd`), worked out beforehand. Nothing is drawn for it.
- `finish.middle = true` before `open()`, or `-- --middle` for the starter: geometry of fronts to 62 m, trees leaf by leaf to 20 m, three quarters of the people and cars.
- `finish.cheap = true` before `open()`, or `-- --cheap` for the starter: one copy of each scan, geometry of fronts to 45 m in place of 90, trees leaf by leaf to 14 m in place of 28, five real lamps in place of fourteen, small things half as far.
- Six street views of that quarter by day, shadow maps counted, with people, tables, scooters and traffic: full quality 478 to 571 draws and 4.8 to 6.5 million triangles, `cheap` 411 to 450 draws and 2.4 to 3.1 million.
  `middle` has 463 to 499 draws and 3.5 to 4.7 million. A terraced quarter of Bristol with large cars at the kerb had up to 666 draws and 7.8 million at full quality. Look at your own with `tools/play/cost.gd`, part by part.
- What brought it down from 1,294 draws: `fronts.together` (near cells of one shape in one draw), `fronts.shade` (past 40 m a wall throws one shadow for all its cells), `roadside/gather.gd`, and whole vehicles only within ten metres. A whole scooter
  costs up to 100 draws with its shadows and 72,000 triangles, so `life.whole`, `life.most` and `life.stands` are still the first to turn down.
- Files: 8 MB of scans for all packs, 3 to 7 MB of plants for each, 4 MB for a cast of eight people, 0.6 MB of goods and 0.5 MB of fonts.

## Limits

- It knows rules, not your street. Whoever lives there will see at once that it is another one.
- Level pavements only in the pictures: on a slope trees, lamps and litter stand right, joints of pavers run with the nearest street.
- One picture of streaks for all walls. Steps lie before a house and not before its very door, for only the shader knows where that is. Pipes and meters may cross a window.
- Panes mirror an invented row of houses, not the real one across.

Checked by `tests/finish.py` and `tests/anka_finish.gd` in the invented quarters, one on a slope, and by eye in Saigon.
