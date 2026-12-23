# __NAME__

A place on [Atum World](https://github.com/anka-ventures-labs/atum-world). Needs Godot 4.7.2 and Python 3.

```sh
$GODOT --path game        # W A S D to walk, mouse to look, Escape lets the mouse go
```

| Where | What |
| --- | --- |
| `game/` | The Godot project. `data/place.json` holds the facts of the place, `data/views.json` the fixed views |
| `game/addons/anka_world/`, `atum/` | The engine, its tools and its rules, pinned by `atum.lock.json` |
| `tests/` | Tests and `checks.json`, the list of them |
| `sources/` | What the place was built from: the map with its rules and corrections, heights, measurements |
| `CREDITS.md` | Every source with its licence |
| `STATE.md` | Where the work stands |

Take a newer engine with `git -C ENGINE fetch` and `python3 engine.py update ENGINE SHA`, then run the checks in
[AGENTS.md](AGENTS.md). Make a Mac app with `python3 atum/tools/play/package_mac.py game build/app --version 0.1.0`.
