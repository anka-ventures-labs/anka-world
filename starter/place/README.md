# __NAME__

A place on [Atum World](https://github.com/anka-ventures-labs/atum-world). Needs Godot 4.7.2 and Python 3.

```sh
sh tools/try.sh           # for whoever has only a clone: makes it ready and plays it. `numbers` measures it, `pictures` draws it, `browser` shows it on your other devices
$GODOT --path game        # W A S D to walk, mouse to look, H for all keys, Escape lets the mouse go
```

It starts between two stand-in walls. A map makes it a town, dressed in stand-ins for its kind of city, with people and traffic. A car of your own and sound come with two more steps: a map (`atum/PLAYBOOK.md`, "Real streets"), then
`python3 engine.py add ENGINE assets/cars/model_y` and `python3 engine.py add ENGINE assets/sounds/everyday`.

A place by the sea is heard as one with `data/shore.json` from `atum/tools/landscape/shore.py`, and birds sing with `"calls": "res://assets/sounds/central_california"` in
`data/place.json`, or with a bank of its own region: `ears.gd` looks for both.

| Where | What |
| --- | --- |
| `game/` | The Godot project. `main.gd` puts the place together, `hud.gd` has the keys and what is written, `ears.gd` what is heard. `data/place.json` holds the facts of the place, whom to thank (`credits`) and where the car drives by itself (`sights`), `data/views.json` the fixed views, `data/drive.json` those that somebody is shown round by |
| `game/addons/anka_world/`, `atum/` | The engine, its tools and its rules, pinned by `atum.lock.json` |
| `tools/try.sh`, `try.json` | From a clone to playing. When the place gets tools of its own to build it with, name them under `build` in `try.json`: the head of `atum/tools/play/try.py` says how |
| `tests/` | Tests and `checks.json`, the list of them |
| `sources/` | What the place was built from: the map with its rules and corrections, heights, measurements |
| `CREDITS.md` | Every source with its licence |
| `STATE.md` | Where the work stands |

Take a newer engine with `git -C ENGINE fetch` and `python3 engine.py update ENGINE SHA`, then run the checks in
[AGENTS.md](AGENTS.md). Before you play for long or export, `$GODOT --headless --path game --script "$PWD/atum/tools/play/pack.gd"` packs the pictures for the graphics card,
which then holds a quarter of them: minutes the first time, and again after new plants, scans or cars. `atum/tools/play/cost.gd` tells what the place costs to draw and to hold.
Make a Mac app with `python3 atum/tools/play/package_mac.py game build/app --version 0.1.0`. It puts `NOTICES.txt` with every
credit beside the app: pass both on together.
