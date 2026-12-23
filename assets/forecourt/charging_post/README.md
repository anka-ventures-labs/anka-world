# Charging post

The white and red post of a fast charger for electric cars, 1.68 m high, with its cable at rest. Front and back are alike.

```gdscript
const Fixture := preload("res://addons/anka_world/props/fixture.gd")

var post := Fixture.new()
add_child(post)
post.open("res://assets/forecourt/charging_post")                 # {"without": ["mark"]} leaves the maker's name off
post.light(rig.night)                                             # the lamp in its opening
post.part("lead", false)                                          # while the cable is at a car
post.part("plug", false)
```

A cable at a car is `props/cable.gd` from `post.point("outlet")` out over `post.point("sill")`. The plug that belongs on its end is the part `plug`, with
the points `grip`, where the cable enters it, and `tip`.

It stands on y = 0, the top of the ground around it. Its concrete reaches 0.2 m below.

- **Measured:** the published height sets the scale. Outline, opening, bulge, steel, seams, letters and screws come from five photographs by two people of
  posts in Athens and San Mateo, with an estimated spread of 5 mm or less, but 8 and 10 mm
  for two points on the curve of the shoulders. Every measure's is in `recipes/forecourt/charging_post/measures.json`.
- **By eye:** the outlet, the holster and the plug, which were read off one picture, and the cable's rest. The colours.
- **Guessed:** the concrete, the lamp's strength, everything inside.
- 21,000 triangles. Lighter copies are made when it is read.
- The name and the shape are Tesla's. Leave the `mark` out where a place is not one of theirs.
