# interface

- `legend.gd`: rows of keys and what they do, drawn as one panel. `show_rows([[["E", "Order"]], [["WASD", "Walk"]]])`. Set `columns` for a table, such as a full key list. `text` holds the same words for checks.
- `marks.gd`: marks over things that can be used. `show_marks(camera, [{"at": point, "key": "E", "label": "Order", "near": 1.0}])`. Below 1 a mark is a dot that fades with distance.

The game decides what is near, what is allowed and which words to use. Neither file hides a mark behind a wall, so leave out what the player cannot see.
