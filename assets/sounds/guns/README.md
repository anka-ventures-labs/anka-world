# Gun and combat sounds

```gdscript
var bank := Bank.open("res://assets/sounds/guns/sounds.json", "res://assets/sounds/guns/sounds.bin")
voices.play("shot_556", 88.0, muzzle)      # and Bank.protect() once, so that a burst cannot break up
voices.play("case_fall", 62.0, at)         # from Cases.landed
```

`addons/anka_world/weapons/report.gd` plays them as they are heard near and far, with levels of its own.

46 sounds, 174 takes, 2.3 MB. **Nobody has listened to any of them.** They were chosen by the maker's description, onset, length, spectrum,
clipping and background noise. The level is a suggestion for `voices.play`, an ESTIMATE, and not what a meter would show.

## Shots

| Name | What it really is | Takes | Level |
| --- | --- | --- | --- |
| `shot_556` | A .223 rifle on an open range, one microphone place on two days | 7 | 88 |
| `shot_9mm` | A 9 mm Glock 17 on the same range | 6 | 88 |
| `shot_38` | A .38 Smith & Wesson revolver on the same range, from another microphone place, nearer and brighter | 6 | 86 |
| `shot_12ga` | A 12 gauge Remington 870 pump shotgun, from the 9 mm's microphone place on another day | 5 | 91 |
| `shot_308` | A 7.62x51 rifle in an **indoor** range. The shot was too much for the recorder: flat for its first 0.2 s, no crack left | 3 | 90 |
| `shot_far` | Two shotgun shots from far and very far, and one unknown gun heard from a porch | 3 | 62 |
| `shot_heavy` | Two real .308 rifles outdoors, a 24 inch custom and an 18 inch Tikka T3, 28 m behind and beside the shooter. Only the bang, 0.18 s: more than half of it lies below 200 Hz | 6 | 90 |
| `shot_45` | Two real .45 pistols from the same place, only the bang | 6 | 84 |
| `shot_roll` | What came back from the trees after the .308, from 0.26 s on, 2.2 s. Goes after any bang, once, when nobody fires on | 6 | 80 |
| `crack` | The bullet alone: .308 and 5.56 going by 3 m from the microphone and 40 m from the gun, cut before the bang arrives 53 to 61 ms later | 7 | 86 |
| `case_fall` | Single cartridge cases dropped 25 cm onto concrete, with their bounces | 9 | 62 |

- **The levels are for playing.** A real rifle is some 70 dB louder and cannot be mixed with anything.
- A shot starts 3 ms into its clip, so it does not lag behind the trigger. Levelling rounds off the first 1 to 2 ms: by 5 to 7 dB for the rifle,
  8 to 10 dB for the 9 mm and the shotgun, up to 3 dB for the .38. The 9 mm still ends up 3 dB quieter than asked, the shotgun 2 dB: raise their level.
- The range's echo is in the recordings: a clear one 70 ms after the .223 (8 dB below the bang) and 120 ms after the .38 (13 dB below). Indoors and
  among houses it is the wrong one. The 9 mm and the shotgun have no single echo, only a tail 20 dB down, and suit any place best.
- 9 mm and shotgun lie 35 to 40 dB above the noise of their recording, so their tails are short and end in a little hiss.
- `shot_heavy`, `shot_45`, `shot_roll` and `crack` come from one day in Montana with a published plan of where everybody stood. The recorder was a music player: flat
  for the first 1 to 3 ms of a bang and for some 20 samples of a crack. It heard the bullet strike 0.20 s after the shot, which is why bang and roll are apart.
- `shot_heavy` is a STAND-IN for .300 Winchester Magnum and .50. Play it slower by the cube root of the charge, as `report.gd` does.
- `shot_308` lies in a hall, has 5 percent below 200 Hz and is flat. `shot_heavy` is better wherever the hall is not wanted.
- `shot_556` is a STAND-IN for a short carbine (the rifle recorded has a longer barrel, a short one is louder and sharper) and for the 5.45 mm rifle.

## Handling

| Name | What it really is | Takes | Level |
| --- | --- | --- | --- |
| `pump_back`, `pump_forward` | A real Mossberg 500A worked after a shot in the woods. Which half is which is taken from their order | 2 + 2 | 66 |
| `hammer_cock` | A real black powder revolver cocked by hand: three clicks in 0.2 s. Nothing above 10 kHz but the main click | 3 | 58 |
| `hammer_click` | A real .380 pistol, dry fired: an empty click | 1 | 56 |
| `slide_rack` | A gas-powered **replica** pistol cocked. STAND-IN for a real slide | 1 | 64 |
| `bolt_open`, `bolt_close` | A shotgun's action worked at the gun, first and second half. By its order in the recording: the maker only says "shotgun". STAND-IN for a rifle's bolt. Nothing above 16 kHz | 2 + 2 | 60 |
| `magazine_out` | A car's seat belt undone. STAND-IN | 1 | 58 |
| `magazine_in` | Another car's seat belt clasped. STAND-IN | 1 | 60 |
| `scope_click` | A short click of unknown make (one take), a stopwatch being wound (four). STAND-IN for a turret | 5 | 46 |
| `breath_in`, `breath_out` | People breathing, not anybody who aims | 2 + 3 | 47 |
| `cloth` | A leather jacket put on, a bag dug through, an army bag shaken. For a sling and sleeves | 5 | 46 |

## What a bullet meets

None but the first `hit_wood` is a bullet. They are small hard things at the speed of a hand, so they have less edge than the real thing.

| Name | What it really is | Takes | Level |
| --- | --- | --- | --- |
| `steel` | A hanging shovel head struck: a plate that rings on for 2 s | 3 | 90 |
| `hit_metal` | A hammer on metal, one more knock of metal, a hammer on a crowbar | 4 | 86 |
| `hit_stone` | A hammer on a wall | 5 | 82 |
| `hit_wood` | A real lead ball going into a wooden target holder, the bang's end under it, 0.05 s. An axe in wood (two), a knock on wood | 4 | 80 |
| `hit_earth` | A rabbit thumping on bare soil (two), something heavy on dirt | 3 | 77 |
| `hit_water` | Small stones into a bucket (four), into water, into a lake | 6 | 79 |
| `hit_glass` | Two things of glass shattering, two windows broken, with their shards | 4 | 82 |

## Explosions, smoke, electricity

| Name | What it really is | Takes | Level |
| --- | --- | --- | --- |
| `explosion` | A pyrotechnic fireball recorded close in a forest (2.9 s), and a small outdoor charge its maker does not name (1.1 s) | 2 | 93 |
| `explosion_m67` | Two real M67 hand grenades from US military film. The camera flattened the blast, starts in the middle of it and has nothing above 13 kHz | 2 | 93 |
| `explosion_far` | A distant signal rocket, and two large firecrackers echoing between mountains. Dull, as far things are | 3 | 66 |
| `grenade_bounce` | A hammer head on a linoleum floor. STAND-IN: a grenade has about the same weight of steel | 3 | 62 |
| `smoke_pop` | A smoke bomb going off | 1 | 72 |
| `smoke_hiss` | Loop, 4 s. A road flare burning, STAND-IN for a smoke grenade. Nothing above 16 kHz | 1 | 62 |
| `spark` | One spark of a gas stove's lighter. STAND-IN for a stun gun: play it some 15 to 20 times a second (ESTIMATE) | 6 | 68 |
| `arc_crackle` | Loop, 2.2 s. Bursts of sparks from an arc welder | 1 | 68 |

## Blades, clubs, bow

| Name | What it really is | Takes | Level |
| --- | --- | --- | --- |
| `whoosh_light` | A bamboo stick swung fast. Loudest 70 to 90 ms in | 6 | 56 |
| `whoosh_heavy` | The same stick swung slower, a little lower and longer. Loudest 90 to 200 ms in. STAND-IN for a heavy weapon | 5 | 60 |
| `blade_hit_metal` | Two knives struck together (the two long takes), and two large steel kitchen spatulas (four). No sword | 6 | 76 |
| `blade_hit_soft` | A knife stabbed into a melon, most with the pull out | 6 | 64 |
| `blade_draw` | A machete pulled from its sheath, ringing after | 4 | 62 |
| `club_hit` | A thump on a block of wood (two) and a hammer on a tree stump. No body and no baton | 3 | 70 |
| `bow_release` | A longbow loosed. STAND-IN for a crossbow, which has a shorter, harder snap and a stock that knocks | 2 | 66 |

`sounds.json` gives each clip's `peak`, its loudest moment: start a whoosh that much before the blade passes.

## Missing

- A ricochet, and bullets that land in anything but wood. No free recording was found. A real magazine, a real rifle bolt, shells pushed into a tube, a revolver's cylinder.
- A 5.45 mm or 7.62x39 rifle, a machine gun, anything with a silencer, a .50.
- A shot heard from far away for each gun, an explosion indoors, a real crossbow, a real stun gun, a smoke grenade, swords, a blow to a body.

Not reachable from the machine this was made on, and worth opening by hand: the [Free Firearm Sound Library](https://opengameart.org/content/the-free-firearm-sound-library),
CC0 as quoted by a search, page not opened. It is said to have bolt-action rifles, loading and cocking from several places. OpenGameArt also lists "Gun Reload Sounds" (airsoft).

## Looked at and refused

Look here before searching again. Numbers are Freesound's, all in FSD50K.

- 415508, a real RPK: not for commercial use. 351778, an AK: cut together from compressed recordings of unknown origin. 351777, a sniper rifle by the
  same maker with as little said, was not opened.
- 219455 and 219457, crossbow shots: mixed from others' sounds. 145209, loading a shotgun: one sound copied at exactly equal distances.
- 162397, 162398, 162403, 182051, 182435, 187677 and 160355, rifles and a .50 from military film: flat for 20 to 60 ms, some gated or nothing above 10 kHz.
- 148828, 148837 and 148838, pistols heard from behind the target: real hits, but bang and hit cannot be told apart. 52357, a rifle near where it lands: flat for its first 0.1 s.
- 151066, 151069 and 151075, an M9, a Desert Eagle, an M16: squashed by the recorder. 431837, a rifle with a silencer: wind, and 17 dB above the noise. 257364, a silenced
  submachine gun: reworked by the uploader. 267341 and 267893, "bullet hit": bags and balloons.
- 67605, a metal click from military film: nothing says what clicks.
- 149177 and 266105, a shot and reload: nothing says what they are. 431831, a hunting rifle: overdriven, and its clicks are not explained.
- 20352, a rifle from hundreds of yards, 368805, 49513 and 386842: clipped hard. 162261, 174281, 182797 and 189778, explosions from military film: squashed flat.
- 383220, "distant explosion": clipped nearly throughout. 182429 and the `no_echo` grenades: reworked by the uploader.
  414515, a distant firecracker: real, but it bangs twice.
- 341609 and 341612, electricity: a steady hum with no word on how it was made. 360942, a wet blow: made for a game, origin unsaid.
- The Zenodo set's telephones are clipped, and so is the shotgun at its nearest array (P16). At P19 the 9 mm and the shotgun bang twice. Many takes of the
  arrays fall silent at once 20 to 200 ms after the shot: look at the level in dB before using one.

`recipe.json` names every recording, the seconds used and the treatment, and shows how to take single files out of the 1.6 GB archive.
The arrays used: P17 for the .223, P21 for the 9 mm and the shotgun, P19 for the .38, always `chan0`.
`ipod_mic1` and `ipod_mic4` are 200 MB each and take some 3 GB of memory while packing. Times in them are the maker's own files', from their beginning.
