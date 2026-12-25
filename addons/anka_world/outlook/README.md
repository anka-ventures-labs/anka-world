# outlook

Shows a view that [tools/outlook](../../../tools/outlook/README.md) made, and lights it by the hour. The same in Forward+ and in the Compatibility renderer that browsers use.

```gdscript
const Outlook := preload("res://addons/anka_world/outlook/outlook.gd")
var view := Outlook.new()
add_child(view)                                  # where the room stands, moved and turned as it is
if not view.open("res://data/outlook/flat"): push_warning(view.why)
view.set_time("evening")                         # morning, noon, evening or night
view.set_time({"sunward": sun.global_basis.z})   # a Dictionary changes only what it names
view.follow(rig)                                 # or all of it from lighting/light_rig.gd, each time the light has moved
view.stand()                                     # after the node has been moved
```

| Value of `set_time` | Means |
| --- | --- |
| `grade` | The light on the pictures, linear. They hold colours at 0.45 |
| `around`, `above`, `direct`, `sunward` | Shares of it that arrive anywhere, more on level faces, and more on faces to the sun, and the way to the sun |
| `haze`, `veil`, `air` | The colour that far things fade to, how much of it lies before the skyline, and the metres at which it hides two thirds of a thing: 1700 on a fair day, 1000 on a dull one |
| `night` | How brightly windows glow |

Give your sky the colour of `haze` at the horizon, or the land ends in a line. `follow()` takes it from the rig's own sky. One colour serves all round: toward a sunset the land is duller than the sky above it.

- Nothing here takes the light of the room or gives any: leave it out of light bakes and probes of bounced light. Neighbours do keep the sun away: boxes that are never seen throw their shadows.
- The camera must see 500 m far. The export filter must take `*.bin` and `*.json`. The meshes are read as they are, since the importer rounds places and may reorder the ground, which is painted in order.
- `dress(parts, atlas, about)` is for a consumer that writes the meshes into a model of its own.
- Haze, skyline and ground have render priorities -101 to -99, so that every pane of glass comes after them.

`tests/anka_outlook.gd` checks it without a screen, `tests/anka_outlook_views.gd` with one.
