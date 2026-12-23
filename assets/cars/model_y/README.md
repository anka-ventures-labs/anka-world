# Tesla Model Y Performance, 2025

A car to drive, sit in and stand beside. 4.812 m long, 2.146 m wide over the mirrors, 1.614 m high.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var car := Car.new()
add_child(car)
car.open("res://assets/cars/model_y", {"inside": true, "pigment": "#20304a"})      # without `inside` a car to look at, or for traffic
```

`car.move` rolls, steers and springs it, `car.show_at` works its lamps, mirrors, wipers and wet glass, and `car.view()` is the driver's eye: see
`addons/anka_world/vehicles/README.md`.

The files end in `.bin` so that Godot leaves them alone. Add `assets/*.bin` to the export preset's `include_filter`.

`sheet.json` holds what each part does and its pivot, the finishes, seats, openings that let light in, mirrors, screen, wiper field and the points
that hands close on. Change the paint in `finishes.paint.pigment`. `plates` says where a number plate goes. The place brings the picture.

- **Measured:** outside to about 3 mm where several photographs agree and 10 mm where one does. Cabin to about 1 cm in front.
- **Approximate or invented:** tyre lettering, underside, lower console, door jambs, boot. The rear screen and vents are missing.
- **Costs** 1 to 2 ms more at the wheel on an M2 than the plain car it replaced.

Left-hand drive. A right-hand one needs a mirrored dash, which nobody has made.
