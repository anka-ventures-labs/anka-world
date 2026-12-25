# play

Everything around a place: its pin, its tests, its pictures and its app. Python 3 only, Pillow for the pictures. A new place gets these through
`starter/new.py`. Each file explains itself with `--help` or in its first lines.

| File | Use |
| --- | --- |
| `engine.py` | Lives at the root of a place as a copy. `python3 engine.py update ENGINE SHA` |
| `try.py` | `sh tools/try.sh` in a place, for whoever has only a clone of it: fetches the engine, makes the place, plays it, brings what is new (`update`), shows it in a browser. After a pull it makes again what is old. See below |
| `check.py` | `GODOT=... python3 check.py tests/checks.json --together 4`, or `--shard 1/3` on each of three machines |
| `checks/water.gd` | `{"name": "water", "passed": "^WATER OK"}` in `tests/checks.json`: does the water of the town lie open, or has a sheet of plain land under the streets covered it |
| `checks/stands.gd` | `{"name": "stands", "passed": "^STANDS OK"}`: do trees, lamps, tubs and whatever else a place sets down stand on ground, at its height, and not in a house or a pond |
| `verify_views.py` | `python3 verify_views.py views.json CAPTURES --require trees.drawn` |
| `compare_views.py` | `python3 compare_views.py BEFORE AFTER --sheet changed.png --expect pier`: how far each fixed view moved, and those that did side by side |
| `bar.py` | `python3 bar.py game build/views --sheet bar.jpg --photos mine.json --best FOLDER`: what is still measurably bare, and the views beside those of an earlier place and of the real street |
| `numbers.gd` | `sh tools/try.sh numbers`: how many pictures a second each view of `data/drive.json` gets on this computer, how long the slow ones take, and what is drawn. Added to `numbers.txt` each time |
| `cpu.gd` | `godot --headless --path game --script .../cpu.gd`: processor time of a frame in the same views, without a screen, where other work on the computer disturbs less. Linux only |
| `cost.gd` | `godot --path game --script .../cost.gd -- --only drive-day`: draws and triangles by view and part, and what the game holds in memory against a budget of 3,000 MB |
| `pack.gd` | `godot --headless --path game --script .../pack.gd`: packs pictures for the graphics card into `data/pictures`, a quarter of their memory. See below |
| `packed.py` | `python3 packed.py game`: whether that has been done and is still true, in a second. Leaves with 1 if not, for a script that starts the game |
| `package_mac.py` | `GODOT=... python3 package_mac.py game build/app --version 0.1.0`. Godot packs scripts, scenes, imported files and JSON by itself. Anything else must be in the preset's `include_filter`, and the tool names what is not. `NOTICES.txt` beside the app holds every credit and licence of the game and of Godot: pass both on together |
| `godot_notice.gd` | What Godot and the libraries in it ask to be told, as text. `package_mac.py` runs it |
| `mac_display.gd` | Both settings that a sharp picture on a Retina screen needs. `package_mac.py` runs it |
| `stream/serve.mjs` | `GODOT=... node stream/serve.mjs GAME --share 75`: the game runs here and is played in a browser elsewhere. See below |

## From a clone to playing

`sh tools/try.sh` is one command for somebody who has never seen the place: an owner on their own computer, a tester. New places have it. An older one takes `starter/place/tools/try.sh` and writes a `try.json`; the head of `try.py` says what may stand in it.

- It asks for Godot, for a Python that has ready-made packages for the tools and for whatever the build `needs`, and says what to install if one is missing. Packages go into `build/venv`, so nothing on the computer changes.
- **After `git pull`** it compares what Git has in the places that the build is made `from`, in the pin and in `try.json` with what it last built from. If something is new, it throws away what Git ignores in `clean`, imports and builds again.
  A pull that only laid new files beside old ones had given a town with some streets of yesterday. Saved games lie elsewhere and stay.
- **Somebody's workshop is never touched**: the script only cleans where it fetched the engine itself, into `build/atum-world`. With ENGINE set, or a clone of your own beside the place, it builds what is missing and no more.
- **`browser`** starts `stream/serve.mjs` and prints both addresses, and the one line that Tailscale wants once.

- **`numbers` and `pictures`** go through the views of `game/data/drive.json`: what somebody sees who is shown round. A row has `at` and `look`, or `car` and `way` to sit at the wheel. Unlike `views.json` nothing is judged by it,
  so it may change with what one wants to show. The place needs `show_view(view)` in its `main.gd`, as the starter has it. A place that is older gets told so.

Made for Ocean Park, where the first start from a fresh clone had failed after 25 seconds, and tried there on Linux. Nobody has run it on a Mac yet. Windows has no `sh`: untried.

## Checks that every town can name

`check.py` looks for `tests/NAME.gd` in the place first and then for `checks/NAME.gd` here. Each says at its head which words it takes. In Ocean Park, a town of 5 square kilometres, `stands` takes 5 seconds and `water` 22.

- **`water`** knows a sheet by its shader: it asks `anka_lies()`, or `--sheet` names it. Without one it fails and says so, because a check that looks at nothing must not pass: leave it out where there is no sheet. It does not see whether the water is drawn.
- **`stands`** reads what `tools/finish` wrote, and lists of a place's own with `--set`. It looks at the middle of each thing. One in 2,000 may be wrong, so in a small town none.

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
