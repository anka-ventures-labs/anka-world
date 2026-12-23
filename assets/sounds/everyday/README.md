# Everyday sounds

40 sounds from 51 recordings, levelled in dB(A) at the ear.

```gdscript
const Bank := preload("res://addons/anka_world/audio/bank.gd")
var bank := Bank.open("res://assets/sounds/everyday/sounds.json", "res://assets/sounds/everyday/sounds.bin")
```

See the [audio module](../../../addons/anka_world/audio/README.md) for beds, passing cars and steps. `recipe.json` names every recording, the seconds
used and the treatment. For a street of your own, copy the recipe, change it and pack a bank with `tools/sound_bank.py`: a place should have its own
voices, horns and birds. The recordings come from many countries and none was made in the places that use them. Nobody has judged the mix by ear.
