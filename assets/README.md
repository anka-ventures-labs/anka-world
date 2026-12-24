# Shared assets

Things that any place may use. Each folder has its `CREDITS.md`, and that travels with it.

```sh
python3 engine.py add ENGINE assets/cars/model_y     # into game/assets/cars/model_y, pinned like the engine
python3 engine.py drop assets/cars/model_y
```

A car whose `sheet.json` names a `base`, such as a taxi, brings that folder along.

| Folder | What | Size | Read by |
| --- | --- | --- | --- |
| [cars/model_y](cars/model_y) | Tesla Model Y Performance 2025, inside and out, measured from 43 photographs. Built by [recipes/cars/model_y](../recipes/cars/model_y) | 19 MB | `vehicles/bodywork.gd`, `cabin.gd` |
| [cars/vinfast_vf5](cars/vinfast_vf5) | VinFast VF 5 Plus, Vietnam, measured in seven photographs of one car, its cabin in three more. The front doors open. Built by [recipes/cars/vinfast_vf5](../recipes/cars/vinfast_vf5) | 10 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_herio](cars/vinfast_herio) | Its fleet version Herio Green as a cyan taxi without words. Builds on `vinfast_vf5`, which has to be there too. Built by [recipes/cars/vinfast_herio](../recipes/cars/vinfast_herio) | 1.5 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_vinbus](cars/vinfast_vinbus) | VinFast's electric city bus of VinBus, 10.5 m, measured in six photographs. Doors on the right, plain seats seen through the windows, displays for a place's own route. Built by [recipes/cars/vinfast_vinbus](../recipes/cars/vinfast_vinbus) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_vf6](cars/vinfast_vf6) | VinFast VF 6 Plus, Vietnam, measured in 13 photographs. No cabin. Built by [recipes/cars/vinfast_vf6](../recipes/cars/vinfast_vf6) | 5 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_vf7](cars/vinfast_vf7) | VinFast VF 7 Plus, Vietnam, left-hand drive, measured in photographs. Built by [recipes/cars/vinfast_vf7](../recipes/cars/vinfast_vf7) | 9 MB, more with its cabin | `vehicles/car.gd` |
| [cars/vinfast_vf8](cars/vinfast_vf8) | VinFast VF 8 Plus of 2022 to 2025, Vietnam, measured in nine photographs and VinFast's own drawings, its cabin in six more. Built by [recipes/cars/vinfast_vf8](../recipes/cars/vinfast_vf8) | 12 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_limo](cars/vinfast_limo) | VinFast Limo Green, Vietnam's seven-seat electric car, measured in nine photographs. Outside only, with dark glass. Built by [recipes/cars/vinfast_limo](../recipes/cars/vinfast_limo) | 5 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_limo_taxi](cars/vinfast_limo_taxi) | The same as a cyan taxi without words. Builds on `vinfast_limo`, which has to be there too. Built by [recipes/cars/vinfast_limo_taxi](../recipes/cars/vinfast_limo_taxi) | 0.6 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_minio](cars/vinfast_minio) | VinFast Minio Green, Vietnam's smallest, two doors, measured in six photographs, its front less surely than its side. Outside only, with dark glass. Built by [recipes/cars/vinfast_minio](../recipes/cars/vinfast_minio) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_minio_taxi](cars/vinfast_minio_taxi) | The same as Hanoi's cyan taxi. Builds on `vinfast_minio`, which has to be there too. Built by [recipes/cars/vinfast_minio_taxi](../recipes/cars/vinfast_minio_taxi) | 0.6 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_ecvan](cars/vinfast_ecvan) | VinFast EC Van, Vietnam's small electric delivery van, measured in three photographs, its front less surely than its tail. Outside only. Built by [recipes/cars/vinfast_ecvan](../recipes/cars/vinfast_ecvan) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_ecvan_taxi](cars/vinfast_ecvan_taxi) | The same in Green SM's cyan with two bands and without words. Builds on `vinfast_ecvan`, which has to be there too. Built by [recipes/cars/vinfast_ecvan_taxi](../recipes/cars/vinfast_ecvan_taxi) | 1.2 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_vf3](cars/vinfast_vf3) | VinFast VF 3, Vietnam's small two-door, in seven colours, three of them under a white roof, measured in photographs. With a cabin. Built by [recipes/cars/vinfast_vf3](../recipes/cars/vinfast_vf3) | 7 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/mazda_cx5](cars/mazda_cx5) | Mazda CX-5 (KF, 2017 on), measured in eight photographs. No cabin. Built by [recipes/cars/mazda_cx5](../recipes/cars/mazda_cx5) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/toyota_vios](cars/toyota_vios) | Toyota Vios 1.5 G of Viet Nam with the face of 2021, measured in twelve photographs. No cabin. Built by [recipes/cars/toyota_vios](../recipes/cars/toyota_vios) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/hyundai_grand_i10](cars/hyundai_grand_i10) | Hyundai Grand i10 hatchback with the face of 2013 to 2017, one of Vietnam's commonest small cars, measured in nine photographs. Outside only, with dark glass. Built by [recipes/cars/hyundai_grand_i10](../recipes/cars/hyundai_grand_i10) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/kia_morning](cars/kia_morning) | Kia Morning GT-Line with the face of 2020 on, Picanto elsewhere, measured in five photographs of one car and drawn in to the published width. Outside only, with dark glass. Built by [recipes/cars/kia_morning](../recipes/cars/kia_morning) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/volvo_s90](cars/volvo_s90), [cars/porsche_930](cars/porsche_930), [cars/defender_110](cars/defender_110), [cars/vw_t1](cars/vw_t1), [cars/wrangler_jk](cars/wrangler_jk) | Other cars for the road, from openly licensed models, at published sizes. No cabins. **CC BY 4.0: the game must show their credits.** Built by [recipes/cars](../recipes/cars) | 2 to 12 MB each | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_vf9](cars/vinfast_vf9) | VinFast VF 9 Plus, Vietnam, the large three-row SUV, measured in 13 photographs. Outside only, with dark glass. Built by [recipes/cars/vinfast_vf9](../recipes/cars/vinfast_vf9) | 6 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_vfe34](cars/vinfast_vfe34) | VinFast VF e34, Vietnam, 2021 on, measured in VinFast's drawings and six photographs. No cabin. Built by [recipes/cars/vinfast_vfe34](../recipes/cars/vinfast_vfe34) | 5 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [cars/vinfast_vfe34_taxi](cars/vinfast_vfe34_taxi) | The same as Hanoi's cyan taxi. Builds on `vinfast_vfe34`, which has to be there too. Same recipe | 1.0 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [bikes/vinfast_evo200](bikes/vinfast_evo200) | VinFast Evo200, an electric scooter, measured from VinFast's own pictures and seven photographs. Steers, leans, stands on its side stand, and says where a rider holds on. Built by [recipes/bikes/vinfast_evo200](../recipes/bikes/vinfast_evo200) | 3 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [bikes/vinfast_evo_grand](bikes/vinfast_evo_grand) | VinFast Evo Grand (2025), an electric scooter in seven paints, measured from the line drawings in VinFast's manual and five pictures. Steers, leans, stands on its side stand. Built by [recipes/bikes/vinfast_evo_grand](../recipes/bikes/vinfast_evo_grand) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [bikes/vinfast_theon_s](bikes/vinfast_theon_s) | VinFast Theon S (2022), a large electric scooter with a chain, in three paints, measured from the line drawings in VinFast's manual and eleven pictures. Steers, leans, stands on its side stand. Built by [recipes/bikes/vinfast_theon_s](../recipes/bikes/vinfast_theon_s) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [bikes/vinfast_vento_s](bikes/vinfast_vento_s) | VinFast Vento S (2022), an electric scooter in nine paints, measured from the line drawings in VinFast's manual and four pictures. Steers, leans, stands on its side stand. Built by [recipes/bikes/vinfast_vento_s](../recipes/bikes/vinfast_vento_s) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [bikes/honda_wave_alpha](bikes/honda_wave_alpha) | Honda Wave Alpha 110 (2024), the underbone with a petrol engine, wire wheels and a chain case, in four paints, measured in Honda Viet Nam's pictures. Steers, leans, stands on its side stand. Built by [recipes/bikes/honda_wave_alpha](../recipes/bikes/honda_wave_alpha) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [bikes/honda_vision](bikes/honda_vision) | Honda Vision (2025), a petrol scooter in five paints, measured in the turntable of eight pictures on Honda Viet Nam's page. Steers, leans, stands on its side stand. Built by [recipes/bikes/honda_vision](../recipes/bikes/honda_vision) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [bikes/vinfast_klara_s](bikes/vinfast_klara_s) | VinFast Klara S (2022), an electric scooter in five paints, measured from the line drawings in VinFast's manual and ten photographs. Steers, leans, stands on its side stand. Built by [recipes/bikes/vinfast_klara_s](../recipes/bikes/vinfast_klara_s) | 4 MB | `vehicles/car.gd`, `streets/fleet.gd` |
| [people/walkers](people/walkers) | Seven people who walk, stand, ride a scooter and sit, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Spec in [recipes/people/walkers](../recipes/people/walkers) | 3 MB | `people/crowd.gd`, `streets/life.gd` |
| [finish/common](finish/common), [finish/tropical_city](finish/tropical_city), [finish/dry_coast](finish/dry_coast), [finish/temperate_brick](finish/temperate_brick) | Scans for ground and walls, and the plants of each finish pack. CC0. Made by [recipes/finish](../recipes/finish) | 8 MB, and 3 to 7 MB each | `finish/finish.gd` |
| [people/walkers_summer](people/walkers_summer), [people/walkers_west](people/walkers_west) | Eight people each who walk, stand, ride, sit, eat, talk and serve: in light clothes for a warm place in Asia, and dressed for a mild day in Europe. **MIT: its notice must come with the game.** Made by [recipes/people/casts](../recipes/people/casts) | 4 MB each | `people/crowd.gd`, `streets/life.gd` |
| [goods/shops](goods/shops) | What nine kinds of shop have on their shelves and at their front, and nine trays of fruit and bread, as pictures of scanned things. CC0. Made by [recipes/goods](../recipes/goods) | 2 MB | `fronts/fronts.gd` `goods()`, `finish/` |
| [hands](hands) | Two arms that hold and work a weapon, in olive, in denim and with fingerless gloves, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [tools/weapons/hands.py](../tools/weapons/hands.py) | 1.1 to 1.3 MB each | `weapons/hands.gd` |
| [people/rocketbox](people/rocketbox) | Ten people at a steering wheel, for the cars of the traffic, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [recipes/people/rocketbox](../recipes/people/rocketbox) | 3 MB | `people/seated.gd`, `streets/fleet.gd` |
| [people/lookout](people/lookout) | Ten people who look round, talk or take pictures, with recorded motions, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [recipes/people/lookout](../recipes/people/lookout) | 13 MB | `people/visitors.gd`, `people/standing.gd` |
| [people/chairs](people/chairs) | Six people who sit on a chair or a bench, rest, look round and talk, with recorded motions, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [recipes/people/chairs](../recipes/people/chairs) | 10 MB | `people/visitors.gd`, `people/gathering.gd` |
| [walkers/rocketbox](walkers/rocketbox) | A man and a woman with skeletons, who walk, limp, are knocked over and get up as recorded people do, from Microsoft Rocketbox and the CMU motion capture database. **MIT: its notice must come with the game.** Built by [tools/reacting](../tools/reacting) | 3 MB | `reacting/body.gd` |
| [forecourt/charging_post](forecourt/charging_post), [forecourt/fuel_dispenser](forecourt/fuel_dispenser) | A fast charger's post and a petrol pump, measured from photographs, with cables, hoses and lit screens. Built by [recipes/forecourt](../recipes/forecourt) | 1 MB each | `props/fixture.gd` |
| [sounds/everyday](sounds/everyday) | 40 sounds from 51 recordings: sea, wind, rain, tyres, motor, doors, steps on four floors, cups, a till, a shutter | 7 MB | `audio/bank.gd` |
| [sounds/central_california](sounds/central_california) | 9 birds of coastal scrub, oaks and conifers from 15 recordings on iNaturalist, with how each of them sings. CC0 | 1.3 MB | `audio/bank.gd`, `audio/calls.gd` |
| [sounds/guns](sounds/guns) | 27 sounds: real rifle, pistol, revolver and shotgun shots, cases, explosions, and for hand weapons the air, hits and a draw. **Four are CC BY 4.0: show the credit** | 1.5 MB | `audio/bank.gd` |
| [skies/decks](skies/decks) | A low and a high layer of cloud from sky photographs | 4 MB | `lighting/light_rig.gd` `set_clouds()` |
| [plants/beach](plants/beach) | Beach bur and sea rocket, from leaves cut out of photographs. **CC BY 4.0: the game must show their credits.** Built by [recipes/plants/beach](../recipes/plants/beach) | 0.2 MB | `vegetation/shelf.gd` |
| [sand/beach](sand/beach) | The relief of trodden and of wind-blown sand, in metres, from scans. Built by [recipes/sand/beach](../recipes/sand/beach) | 1.4 MB | `shore/sand_relief.gd` |
| [walls/coast](walls/coast) | Eight scanned walls and roofs of a sunny coast: plaster, boards, shakes, concrete, clay tiles, shingles, felt, wood. CC0. Built by [recipes/walls/coast](../recipes/walls/coast) | 3 MB | `skins` in a style of `fronts/` |
| [stones/boulders](stones/boulders) | Five scanned boulders of 1.2 to 3 m, for banks, beaches and slopes. Built by [recipes/stones/boulders](../recipes/stones/boulders) | 5 MB | `stones/stones.gd` |

Scanned surfaces, props and skies are not stored here. `tools/polyhaven.py` brings any of them at full quality, with true size, credits and a
hash, and `environment/scanned.gd` makes the material.

## Adding one

- Its rights allow passing it on, in a public repository. CC BY needs its credit shown in the game. Unclear terms stay out: keep the recipe that
  makes it, as `tools/weapons` does.
- Metres, Y up, forward -Z, and an origin that says where it stands.
- `README.md` with how to use it, what is measured and what is a guess. `CREDITS.md` with maker, address, licence.
- How it is made goes to `recipes/`, which places do not carry.
- `tests/assets.gd` opens it.
