# play

Everything around a place: its pin, its tests, its pictures and its app. Python 3 only, Pillow for the pictures. A new place gets these through
`starter/new.py`. Each file explains itself with `--help` or in its first lines.

| File | Use |
| --- | --- |
| `engine.py` | Lives at the root of a place as a copy. `python3 engine.py update ENGINE SHA` |
| `check.py` | `GODOT=... python3 check.py tests/checks.json --shard 1/3` |
| `verify_views.py` | `python3 verify_views.py views.json CAPTURES --require trees.drawn` |
| `package_mac.py` | `GODOT=... python3 package_mac.py game build/app --version 0.1.0`. Godot packs scripts, scenes, imported files and JSON by itself. Anything else must be in the preset's `include_filter`, and the tool names what is not |
| `mac_display.gd` | Both settings that a sharp picture on a Retina screen needs. `package_mac.py` runs it |
