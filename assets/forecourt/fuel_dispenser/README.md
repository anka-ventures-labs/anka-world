# Fuel dispenser

An American petrol pump with one hose and three grades on each side, 2.48 m high.

```gdscript
const Fixture := preload("res://addons/anka_world/props/fixture.gd")

var pump := Fixture.new()
add_child(pump)
pump.open("res://assets/forecourt/fuel_dispenser", {
	"without": ["lead-back"],                                     # used from one side
	"pictures": {"crown": texture, "panel": texture, "face": texture},    # the station's own, from recipes/forecourt/fuel_dispenser/picture.py
})
pump.light(rig.night)
pump.part("lead-front", false)                                    # while it is in somebody's hand
```

It stands on y = 0, the top of its island. The screens and price windows give their own light.

- **Measured:** widths, heights and the place of every key and window, from two photographs of the same model at two stations, each to 2 to 5 mm of
  one another.
- **From a model:** depths, read off one by alvaro932. The hoses and the nozzle's side view follow single pictures by eye.
- **Weak:** the scale. No drawing was found. The model's depth gives 2.54 m, a dealer's listing 2.44 m; this has the dealer's.
- **Invented:** the stickers' small print, the sale on the display, the plain colours. No real station's name is on it.
- 27,000 triangles with both hoses.
