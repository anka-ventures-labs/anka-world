# play

Everything around a place: its pin, its tests, its pictures and its app. Python 3 only, Pillow for the pictures. A new place gets these through
`starter/new.py`. Each file explains itself with `--help` or in its first lines.

| File | Use |
| --- | --- |
| `engine.py` | Lives at the root of a place as a copy. `python3 engine.py update ENGINE SHA` |
| `check.py` | `GODOT=... python3 check.py tests/checks.json --together 4`, or `--shard 1/3` on each of three machines |
| `verify_views.py` | `python3 verify_views.py views.json CAPTURES --require trees.drawn` |
| `compare_views.py` | `python3 compare_views.py BEFORE AFTER --sheet changed.png --expect pier`: how far each fixed view moved, and those that did side by side |
| `package_mac.py` | `GODOT=... python3 package_mac.py game build/app --version 0.1.0`. Godot packs scripts, scenes, imported files and JSON by itself. Anything else must be in the preset's `include_filter`, and the tool names what is not. `NOTICES.txt` beside the app holds every credit and licence of the game and of Godot: pass both on together |
| `godot_notice.gd` | What Godot and the libraries in it ask to be told, as text. `package_mac.py` runs it |
| `mac_display.gd` | Both settings that a sharp picture on a Retina screen needs. `package_mac.py` runs it |
| `stream/serve.mjs` | `GODOT=... node stream/serve.mjs GAME --share 75`: the game runs here and is played in a browser elsewhere. See below |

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
