# Cloud decks

`low.webp` is broken fair-weather cloud and `high.webp` thin high cloud, each flattened from a sky photograph by `tools/cloud_deck.py`.

```gdscript
rig.set_clouds(load("res://assets/skies/decks/low.webp"), load("res://assets/skies/decks/high.webp"))
```

Red, green and blue are cover, shade and core. They are numbers and not a colour, so keep Godot's import lossless, which is its default.
