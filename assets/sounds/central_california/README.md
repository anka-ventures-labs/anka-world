# Birds of central California

Nine kinds that live in the coastal scrub, oaks and conifers between Santa Cruz and Big Sur, 31 clips from 15 recordings by people who saw the bird they
recorded: white-crowned sparrow, wrentit, song sparrow, California quail, spotted towhee, black phoebe, Steller's jay, acorn woodpecker, raven. 1.3 MB.

```gdscript
const Bank := preload("res://addons/anka_world/audio/bank.gd")
var bank := Bank.open("res://assets/sounds/central_california/sounds.json", "res://assets/sounds/central_california/sounds.bin")
calls.setup(bank, JSON.parse_string(FileAccess.get_file_as_string("res://assets/sounds/central_california/calls.json")).kinds, growth.perches)
```

`calls.json` says how loud each is, where it sits and how it sings, and which of that is chosen. `recipe.json` names every recording, the seconds used and
the treatment: `python3 tools/sound_bank.py` packs them. For another region look for research-grade observations with a sound under CC0 on
[iNaturalist](https://www.inaturalist.org), within a drive of the place.

Judged by spectrogram and by how far the call stands above its background, not by ear. No gulls: `everyday` has some.
