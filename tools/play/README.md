# play

Everything around a place: its pin, its tests, its pictures and its app. Python 3 only, Pillow for the pictures. A new place gets these through
`starter/new.py`. Each file explains itself with `--help` or in its first lines.

| File | Use |
| --- | --- |
| `engine.py` | Lives at the root of a place as a copy. `python3 engine.py update ENGINE SHA` |
| `check.py` | `GODOT=... python3 check.py tests/checks.json --together 4`, or `--shard 1/3` on each of three machines |
| `verify_views.py` | `python3 verify_views.py views.json CAPTURES --require trees.drawn` |
| `compare_views.py` | `python3 compare_views.py BEFORE AFTER --sheet changed.png --expect pier`: how far each fixed view moved, and those that did side by side |
| `bar.py` | `python3 bar.py game build/views --sheet bar.jpg --photos mine.json --best FOLDER`: what is still measurably bare, and the views beside those of an earlier place and of the real street |
| `package_mac.py` | `GODOT=... python3 package_mac.py game build/app --version 0.1.0`. Godot packs scripts, scenes, imported files and JSON by itself. Anything else must be in the preset's `include_filter`, and the tool names what is not. `NOTICES.txt` beside the app holds every credit and licence of the game and of Godot: pass both on together |
| `godot_notice.gd` | What Godot and the libraries in it ask to be told, as text. `package_mac.py` runs it |
| `mac_display.gd` | Both settings that a sharp picture on a Retina screen needs. `package_mac.py` runs it |

## What `bar.py` can and cannot tell

It cuts a picture into squares of 20 pixels, asks the plan of the town what each looks at and how far away it is, and takes the middle one of many. `fine` is detail of up to about three
pixels against the mean, in percent: grain, chips, fine cracks. `broad` is detail up to about ten: joints, stains, patches. Pictures that it was tried on, December 2026:

| | road at 5 m, fine / broad | pavement at 5 m | wall at 5 m |
| --- | --- | --- | --- |
| A new place before there were finishes (4 to 7 views) | 0.1 to 0.6 / 0.1 to 0.9 | 0.0 to 0.6 / 0.0 to 1.0 | 0.0 / 0.0 to 0.1 |
| Ocean Park, Hanoi, 24 December (2 views) | 0.6 and 1.1 / 0.3 | 0.9 / 0.9 | 0.4 / 0.8 |
| A new place with a finish (7 views) | 2.5 to 4.1 / 2.1 to 3.3 | 1.7 to 3.7 / 2.5 to 6.7 | 1.9 to 2.6 / 2.4 to 2.7 |
| Malibu (2 views) | 10.5 and 10.7 / 4.0 | 2.3 / 1.3 | not in the picture |
| Photographs of Hanoi (4 and 2) | 5.1 to 13.2 / 1.5 to 3.4. One from a moving car: 1.6 / 0.8 | 19 and 20 / 7.5 and 8.4 | not in the picture |

At night photographs of streets had 0 to 8 percent of black and 30 to 53 percent of bright pixels, the bare place 12 to 31 and 0 to 0.5.

- **It finds what is bare.** It cannot say that a surface is right, or beautiful, or like its place. Noise passes. So does a street full of stand-ins.
- **A true smooth thing can fail**: fresh asphalt, a clean wall in even light, a picture blurred by speed or taken in fog. Then say so and leave it.
- **More is not better.** Above the bar the number says nothing. Do not tune for it.
- **Dropped:** detail at 15 m, because kerbs, posts and shadows gave a street of plain colours as much as Malibu has. An empty sky, because half of the photographs have one. Both are still printed.
- **Walls** were tried on renders only: no photograph at hand shows one at 5 m without windows. Treat that line as weak.
- What stands along the kerb and how often a front repeats are counted in the data of the place, only where `tools/finish` or `tools/fronts` made them, and have no photograph behind them.
- Trees, cars and people are not in the plan. The middle of many squares forgives a few of them, not a view full.
