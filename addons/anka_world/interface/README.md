# interface

What a game needs between its world and the player. The starter uses all of it: copy from there.

| File | Does |
| --- | --- |
| `keys.gd` | One list of what every key does. The game asks it what was pressed, and the hints and the full guide are drawn from the same list. Two things on one key at one time are an error at the start |
| `legend.gd` | Rows of keys and what they do as one panel. `show_rows([[["E", "Order"]], [["WASD", "Walk"]]])`. Set `columns` for a table. `text` holds the same words for checks |
| `marks.gd` | Marks over things that can be used. `show_marks(camera, [{"at": point, "key": "E", "label": "Order", "near": 1.0}])`. Below 1 a mark is a dot that fades with distance |
| `dial.gd` | A small panel for the time of day and the rain, over `lighting/clock.gd` |
| `photo.gd` | Photographs without the panels, into the player's pictures, written on another thread |
| `keep.gd` | Saved games: read back before they replace the last one, which stays in reserve. One from a newer version, or that cannot be opened, is never touched. An old one goes through your `upgrade`, and what it lacks comes from `like`, the second argument of `read`. `refuse(slot, why)` keeps a game safe that you cannot use today |
| `curtain.gd` | Dark for a moment, while something jumps |

The game decides what is near, what is allowed and which words to use, in the player's language. No mark is hidden behind a wall, so leave out what the player cannot see.
Key caps show what is printed on the player's keyboard. No gamepad yet. A save holds plain values only, never objects: it is somebody else's file.
