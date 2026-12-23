# Audio

Real recordings, played where and when the thing happens. The game supplies
the recordings, the recipe and the events. Nothing here is synthesised.

| File | Does |
| --- | --- |
| `../../../tools/sound_bank.py` | Cuts, cleans, loops, splits and levels recordings from a recipe, and packs them with their credits |
| `bank.gd` | Reads the pack, shares streams, never plays the same take twice in a row, turns dB(A) into a playback level |
| `bed.gd` | One continuous sound that eases to a level, and stops when it cannot be heard |
| `voices.gd` | Short sounds from a fixed set of players, quieter by 6 dB for each doubling of distance |
| `passes.gd` | Recorded cars going by, started so that the loudest moment falls when the car is nearest |
| `outdoors.gd` | One bus for everything outside, with a low-pass that closes behind glass and walls |
| `car_sound.gd` | Everything a car sounds like, inside and beside it: tyres dry and wet, wind, motor, rain on the roof, doors, windows, wipers, indicators, knocks. It watches a `vehicles/car.gd` |
| `air_sound.gd` | Wind, rain, leaves and crickets, as loud as it blows and rains |
| `radio.gd` | Music, one piece at a time, with a soft change that does not dip and the credit that its licence asks for |
| `footfall.gd` | When a drawn shoe lands, from the pose and not from a timer |

## Make a bank

```sh
GODOT=/path/to/godot python3 tools/sound_bank.py recipe.json recordings/ out/
```

The head of `sound_bank.py` documents the recipe. Every source needs a title,
maker, license and page, and those travel in the index, so credits cannot be
lost. Godot packs to QOA, about a fifth of the size of plain samples. Put
`out/NAME.json` and `out/NAME.bin` where the export filter picks them up.

## Mix by how loud things are

Every clip is brought to one K-weighted loudness, so a number in a script is
the level in dB(A) a meter would show: 67 in a car at 70 mph, about 50 for a
footstep, 68 for a car at 50 km/h passing 7.5 m away. `Bank.gain` plays 72 as
recorded and pulls the range together by 0.6. Look levels up before
adjusting by ear, and change one number for one sound.

```gdscript
var bank := Bank.open("res://data/sounds.json", "res://data/sounds.bin")
var out := Outdoors.setup()
var rain := Bed.new(bank, "rain", player)      # player.bus = out
rain.set_level(41.0 + 22.0 * amount, delta)
voices.listener = ear
voices.play("step_sand", 50.0, shoe)
passes.update(delta, ear, {id: car_position}, loss)
Outdoors.muffle(closed, delta)                 # 0 open, 1 shut glass
```

`tests/anka_audio.gd` and `tests/sound_bank.py` check it without recordings.

Limits: no echo from walls, no occlusion by buildings, and one listener.
`passes.gd` handles cars that go by, not one keeping pace with the listener.
