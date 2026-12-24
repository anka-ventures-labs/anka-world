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
| `cost.gd` | `godot --path game --script .../cost.gd -- --only drive-day`: draws and triangles by view and part, and what the game holds in memory against a budget of 3,000 MB |
| `pack.gd` | `godot --headless --path game --script .../pack.gd`: packs pictures for the graphics card into `data/pictures`, a quarter of their memory. See below |
| `packed.py` | `python3 packed.py game`: whether that has been done and is still true, in a second. Leaves with 1 if not, for a script that starts the game |
| `package_mac.py` | `GODOT=... python3 package_mac.py game build/app --version 0.1.0`. Godot packs scripts, scenes, imported files and JSON by itself. Anything else must be in the preset's `include_filter`, and the tool names what is not. `NOTICES.txt` beside the app holds every credit and licence of the game and of Godot: pass both on together |
| `godot_notice.gd` | What Godot and the libraries in it ask to be told, as text. `package_mac.py` runs it |
| `mac_display.gd` | Both settings that a sharp picture on a Retina screen needs. `package_mac.py` runs it |
| `stream/serve.mjs` | `GODOT=... node stream/serve.mjs GAME --share 75`: the game runs here and is played in a browser elsewhere. See below |

## Packing pictures

Without it a place looks the same and the card holds four times as much of its scans, leaves, goods and people: in Ocean Park 1,085 MB in all in place of 750. It must run

- once after cloning or making a place, since `data/pictures` is built and lies in no repository,
- before an export, which takes the folder along,
- after a new or changed scan, plant, cast of people, shelf of goods, or vehicle, and after an engine update that brings any of those. Maps, streets and fronts do not matter.

The first time takes some four seconds for each million pixels: two minutes for a quarter of Saigon and nine for Ocean Park, on four cores that others used as well. After that only what is new is packed. A game started from the editor's program without it says so once.

```sh
"$PYTHON" atum/tools/play/packed.py game || "$GODOT" --headless --path game --script "$PWD/atum/tools/play/pack.gd"
```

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

## Play in a browser

A place made for a real graphics card does not run in a browser. `stream/` runs it on a computer that can and sends its picture and sound to one that need not: a phone, a tablet, a
laptop. It suits somebody who is to look at a build today, without a package to install.

- **Needs** Node 22, `ffmpeg` with H.264, and a Godot project with a main scene. The project does not have to know about it, and nothing is installed. The scene
  stands in a view of its own: `get_tree().current_scene` is empty there, so a game that changes or reloads its scene through the tree does not work yet. Nor does one that stands still
  when `RenderingServer.render_loop_enabled` is off, as places from the starter did until this change. Take that line out of `main.gd` there.
- **Who gets in:** it listens on this computer alone. Put a private network with https in front and name it: `tailscale serve --bg --https=8448 http://127.0.0.1:8010` and `--host
  machine.name.ts.net`. Browsers show the picture only over https. There is no password, so never on the open internet: whoever opens the page plays the game on this computer.
- **When it runs:** from the first visitor until `--idle` seconds after the last. The game is then closed as by its window, and has eight seconds to save. Whoever comes back meanwhile waits for it: there
  are never two games on one save. `--home` gives it saves of its own.
- **Several visitors:** the newest plays and the others watch.
- **Phone:** the stick presses W A S D. Name a button for every other key that matters: `--touch "E:Use,Space:Jump"`. One finger anywhere else drags the view.
- **Mouse:** if the place catches the mouse, a click on the picture catches it in the browser too. Escape lets go and reaches the game.
- **Speed:** `--share 75` draws the 3D at three quarters of the width and height and scales it up. `?numbers` behind the address tells how many pictures a second there are, and how
  many are on their way. Malibu reaches 28 to 29 at rest on an M2 mini with 8 GB at 1280 by 720
  that way and 22 to 25 while driving, Bixby the full 30. The first seconds are slower.
- **Once each picture:** the place's view is `UPDATE_ONCE`, and shaders get their time with `force_draw`. While a picture is read back Godot draws once more by itself, also with
  `render_loop_enabled` off, and before 25 December 2026 it drew the whole place twice every other time.
- **Delay:** two pictures to read back, and what the encoder and the network take. Nobody has measured the whole way from finger to eye yet.
- **Not there:** gamepads, a text field, a second game beside the first. Tried with Chrome only, as a desktop and as a phone that Chrome played.
