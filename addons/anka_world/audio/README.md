# Audio

Real recordings, played where and when the thing happens. The game supplies
the recordings, the recipe and the events. The optional [impact kit](impact_kit/)
uses synthesized stand-ins for collisions, breaking materials and blasts.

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
| `coast_sound.gd` | The sea along its real shore: louder with higher waves by a measured law, muffled behind a cliff's edge, single breakers as often as waves of that length fall. The shore comes from `tools/landscape/shore.py` |
| `fall_sound.gd` | Waterfalls, as loud as their water has power: a millionth of it becomes sound, reckoned from two published measurements and good to some 5 dB. An edge in the way muffles them as it does the sea. With `assets/sounds/falling_water` and the falls of `tools/landscape/falls.py` |
| `calls.gd` | Birds that each live in one patch of ground, sit where their kind sits, sing a few songs and move on |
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

`tests/anka_audio.gd`, `tests/anka_coast_sound.gd`, `tests/anka_falls.gd` and `tests/sound_bank.py` check it without recordings.

## A coast, and birds

```gdscript
coast.setup(bank, shore, land)                 # shore: the .json of tools/landscape/shore.py, land: anything with height_at(x, z)
coast.swell(1.6, 110.0)                        # metres high and long, as the drawn sea has them
coast.sync(delta, ear, loss)
calls.setup(birds, kinds, growth.perches)      # birds: a bank such as assets/sounds/central_california, kinds: its calls.json
calls.sync(delta, ear, {"day": rig.day, "rain": rain, "loss": loss})
```

30 m from the break surf has 62.6 + 17.7 log10(height in metres) dB(A). That line is ours, through the spectra that [Tollefsen and Byrne,
2011](https://jcaa.caa-aca.ca/index.php/jcaa/article/view/2485) measured on a cliff 6 m high, 20 m from the high-water mark, with waves of 0.4 to 1.5 m. We read the bands off their figure
and weighted them with A, and it goes through the four sums within half a decibel. That the waves broke 30 m away is assumed, and above 1.5 m it is guessed. What an edge takes is Maekawa's
rule with the 20 dB at most of ISO 9613-2, for 500 Hz and 4 kHz. At Bixby Creek, with 659 pieces of shore, that is within 0.4 dB of looking at every metre of ground; 0.2 ms a frame, a round of the shore in 2.5 s, and 26 ms once
after a jump.

Limits: no echo from walls, no occlusion by buildings, and one listener. Breakers fall as often as the waves do, but not when a drawn one does.
`passes.gd` handles cars that go by, not one keeping pace with the listener.
