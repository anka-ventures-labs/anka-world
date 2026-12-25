# Grounds

What stands round a school, a kindergarten, a hospital, a temple, an office or a housing estate and lies in it, out of its outline on the map: an edge with gates and a name, a court, walks to the doors,
trees, beds, benches, a flag, racks. **The map has the outline, the name and the houses. Where a gate, a wall or a tree stands is a rule and a stand-in**, unless the place says that it knows.

Nothing has to be called. `tools/streets/build.py` writes the plots that `plots` in its `rules.json` asks for into `town.json`, and `tools/finish/dress.py` plans and lays them by `grounds` in the pack.

| File | Does |
| --- | --- |
| `plan.py` | `plan(plots, around, kinds)`: shapes in, shapes and spots out. Knows no files and no town. `mended(paths, plots)`: lines that people walk, cut at every edge and led through the gates |
| `town.py` | What lies round the plots of a built town, exact, out of its meshes: `around(land, plots, posts)` |

The order: cut the outline where a street, water or a smaller plot has it, open a gate where a drive of the map goes through, else towards the best street near the door and clear of houses and posts,
then the name beside the main gate, the court, the walks, and last what stands in what is left.

## What a place says

In `data/place.json`, under `finish`, `over`:

```json
"grounds": {
  "kinds": {"temple": null},
  "plots": [{"kind": "school", "name": "Hill School", "ring": [[0, 0], [90, 0], [90, 60], [0, 60]]}],
  "named": {"Hill School": {
    "from": "photograph 12, the page it is on. Trees: a guess",
    "edge": "iron", "front": [40, 20],
    "name": {"on": "wall", "lines": [[["PRIMARY SCHOOL", "#233a8c", 0.5]], [["HILL", "#c5222a"]]]},
    "court": {"row": "slabs_sand", "bands": {"row": "slabs_grey", "every": 11, "across": 14, "wide": 3}},
    "trees": {"edge": null, "court": {"every": 8, "round": 0.9, "stakes": true}}}},
  "looks": {"iron": {"tone": "#f1f0ec", "bar": "#8d9298", "gate": {"leaf": "lattice"}}}
}
```

- `kinds`: rules for a kind, or `null` for none of it. A kind whose `edge` is `none` has no wall and no gate, like `estate` and `campus`. No tag of the map says "estate" for certain, so name yours in `rules.json`:
  `"plots": {"estate": ["name=The Gardens"]}`. The footways that the map has in a plot come along.
- `named`: what you know of one, by its name or its number on the map (`way/123`), over what its kind says. `from` goes into the report as `known_from`. `name.on`: `wall`, or `roof` for letters on the edge of the
  roof over the way in. `lines`: words, colour and size against the largest. Give the plain name and no logo.
- `front`: a point near the wall that has the main door. Without it the longest wall that looks at the gate has it.
- `looks`: styles of edges for `roadside/grounds.gd`, which says what each number means. `leaf`: `bars`, `lattice` (slides, `open` of it is free) or `none`.

`grounds` in the report counts what each has, what was cut from it, and under `not` what found no room. A spot that a tree or a bench has already taken counts too.

**Nobody walks along a carriageway**, and service roads and parking lanes are one. A walk crosses it squarely, or at 55 degrees at the least. Cars fill a gate that a drive goes through, so whoever walks has a small one beside it, as wide as
`gate.foot`, 1.6 m. Where a drive fills the gap between two houses there is no walk, and the report counts it under "walks that would run along a drive": nobody comes to that door on foot. `lengthwise(way, road)` measures it, and
`astray(plots)` answers for a straight link that somebody adds to the lines of `mended()`.

**Limits.** One name a plot. A drive of a closed plot stays open to all traffic that the map lets in. Courts are level within each piece of ground and lie 1.5 cm over it, so a steep plot shows it at the edge. Gates always stand open. A plot that is all house gets nothing. Nobody has compared
the rules with a survey. `tests/grounds.py` plans invented plots, `tests/finish.py` and `tests/anka_finish.gd` a school in a town.
