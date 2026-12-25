# Falling water

One loop of 16 seconds for `audio/fall_sound.gd`: a fall of four metres on a river in France, recorded from near by with two microphones by AGC66 and given away with CC0.
Its level varies by 1.5 dB, nobody speaks and no bird sings, which is why it was taken out of ten recordings of falls under that licence. Half of its energy lies above 2 kHz.

```gdscript
var water := Bank.open("res://assets/sounds/falling_water/sounds.json", "res://assets/sounds/falling_water/sounds.bin")
falls.setup(water, coast)
```

`recipe.json` names the recording, and `python3 tools/sound_bank.py` packs it. Chosen by level and spectrum, not by ear.
