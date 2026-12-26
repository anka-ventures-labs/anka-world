# Shared assets

Things that any place may use. Each folder has its `CREDITS.md`, and that travels with it.

```sh
python3 engine.py add ENGINE assets/cars/model_y     # into game/assets/cars/model_y, pinned like the engine
python3 engine.py drop assets/cars/model_y
```

| Folder | What | Size | Read by |
| --- | --- | --- | --- |
| [cars/model_y](cars/model_y) | Tesla Model Y Performance 2025, inside and out, measured from 43 photographs. Built by [recipes/cars/model_y](../recipes/cars/model_y) | 19 MB | `vehicles/bodywork.gd`, `cabin.gd` |
| [cars/volvo_s90](cars/volvo_s90), [cars/porsche_930](cars/porsche_930), [cars/defender_110](cars/defender_110), [cars/vw_t1](cars/vw_t1), [cars/wrangler_jk](cars/wrangler_jk) | Other cars for the road, from openly licensed models, at published sizes. No cabins. **CC BY 4.0: the game must show their credits.** Built by [recipes/cars](../recipes/cars) | 2 to 12 MB each | `vehicles/car.gd`, `streets/fleet.gd` |
| [hands](hands) | Two arms that hold and work a weapon, in olive, in denim and with fingerless gloves, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [tools/weapons/hands.py](../tools/weapons/hands.py) | 1.1 to 1.3 MB each | `weapons/hands.gd` |
| [people/rocketbox](people/rocketbox) | Ten people at a steering wheel, for the cars of the traffic, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [recipes/people/rocketbox](../recipes/people/rocketbox) | 3 MB | `people/seated.gd`, `streets/fleet.gd` |
| [people/lookout](people/lookout) | Ten people who look round, talk or take pictures, with recorded motions, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [recipes/people/lookout](../recipes/people/lookout) | 13 MB | `people/visitors.gd`, `people/standing.gd` |
| [people/chairs](people/chairs) | Six people who sit on a chair or a bench, rest, look round and talk, with recorded motions, from Microsoft Rocketbox. **MIT: its notice must come with the game.** Built by [recipes/people/chairs](../recipes/people/chairs) | 10 MB | `people/visitors.gd`, `people/gathering.gd` |
| [walkers/rocketbox](walkers/rocketbox) | A man and a woman with skeletons, who walk, limp, are knocked over and get up as recorded people do, from Microsoft Rocketbox and the CMU motion capture database. **MIT: its notice must come with the game.** Built by [tools/reacting](../tools/reacting) | 3 MB | `reacting/body.gd` |
| [forecourt/charging_post](forecourt/charging_post), [forecourt/fuel_dispenser](forecourt/fuel_dispenser) | A fast charger's post and a petrol pump, measured from photographs, with cables, hoses and lit screens. Built by [recipes/forecourt](../recipes/forecourt) | 1 MB each | `props/fixture.gd` |
| [sounds/everyday](sounds/everyday) | 40 sounds from 51 recordings: sea, wind, rain, tyres, motor, doors, steps on four floors, cups, a till, a shutter | 7 MB | `audio/bank.gd` |
| [sounds/falling_water](sounds/falling_water) | One loop of a waterfall, 16 seconds, for falls of any size. CC0 | 0.3 MB | `audio/bank.gd`, `audio/fall_sound.gd` |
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
