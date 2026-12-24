# Beach plants

Two low plants of dunes and upper beaches, built from leaves cut out of photographs.

| Kind | Plant | Radius | Height |
| --- | --- | --- | --- |
| `beach_bur` | *Ambrosia chamissonis*, silver mats that creep over the sand. Pacific coast of North America | 0.35 to 1.0 m | 0.10 to 0.24 m |
| `sea_rocket` | *Cakile maritima*, green cushions with small pale flowers. Europe, and at home on beaches of North America and Australia | 0.18 to 0.42 m | 0.16 to 0.42 m |

```gdscript
var shelf := Shelf.new("res://assets/plants/beach")                   # addons/anka_world/vegetation/shelf.gd
for id in shelf.kinds: stand.add_kit(id, shelf.meshes(id), shelf.material())
stand.add_plants(&"sea_rocket", shelf.plant(&"sea_rocket", at, seed))
```

**CC BY 4.0: the game must show the credits.** They stand in [CREDITS.md](CREDITS.md) and in `shelf.credits`.

- **From photographs:** outline and colour of every leaf, spray and flower. The colour is worked out from the sand beside the plant, whose reflectance was **assumed**
  (0.38, 0.33, 0.26 when dry and pale). If a place's sand is measured, set it in the recipe.
- **By eye, beside photographs:** how the leaves are set, how large the plants grow and how many are small. Nobody measured a plant.
- Before use look up what really grows there: [iNaturalist](https://www.inaturalist.org/) shows sightings on a map.
- Made by [recipes/plants/beach](../../../recipes/plants/beach/README.md).
