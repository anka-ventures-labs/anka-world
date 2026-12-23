# Gun sounds

```gdscript
var bank := Bank.open("res://assets/sounds/guns/sounds.json", "res://assets/sounds/guns/sounds.bin")
voices.play("shot_556", 88.0, muzzle)      # and Bank.protect() once, so that a burst cannot break up
voices.play("case_fall", 62.0, at)         # from Cases.landed
```

| Name | What | Takes |
| --- | --- | --- |
| `shot_556` | A .223 rifle on an open range, one microphone place on two days. The microphone had room left, the bang is not clipped | 7 |
| `case_fall` | Single cartridge cases dropped 25 cm onto concrete, with their bounces | 9 |

270 kB. The bang starts 3 ms into the clip, so it does not lag behind the trigger. Levelling rounds off its first 2 ms by up to 6 dB.

- **88 is a level for playing.** A real rifle is some 70 dB louder and cannot be mixed with anything.
- The range's own echo, 70 ms after the bang, is in the recording. Indoors and among houses it is the wrong one.
- The rifle recorded has a longer barrel than the carbine in `tools/weapons`: STAND-IN. A short barrel is louder and sharper.
- No free recording of an AK was found. `shot_556` is a STAND-IN for the 5.45 mm rifle. In FSD50K, 415508 is a real one but not for commercial use, and
  351778 says CC0 but is cut together from two compressed recordings of unknown origin. Do not use either.
- **Missing:** magazine out and in, the bolt, an empty click, shots heard from far away. No free recording of the real thing was found for them.
- The same dataset has a 9 mm pistol, a .38 revolver and a pump shotgun. `recipe.json` shows how to take single files out of its 1.6 GB archive.
- Nobody has judged these by ear yet.
