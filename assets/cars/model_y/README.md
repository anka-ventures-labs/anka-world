# Tesla Model Y Performance, 2025

A car to drive, sit in and stand beside. 4.812 m long, 2.146 m wide over the mirrors, 1.614 m high.

```gdscript
const Bodywork := preload("res://addons/anka_world/vehicles/bodywork.gd")
const Cabin := preload("res://addons/anka_world/vehicles/cabin.gd")
const AT := "res://assets/cars/model_y/"

var car := Bodywork.new()
car.scan_folder = AT + "scans"
var sheet = JSON.parse_string(FileAccess.get_file_as_string(AT + "sheet.json"))
var body := Bodywork.read(AT + "body.glb.bin")      # X right, Y up, forward -Z, on the ground between the axles
car.setup(body, sheet)
var inside := Bodywork.read(AT + "cabin.glb.bin")
car.setup(inside, sheet)
Cabin.seat(car, sheet.cabin.seats)
var cabin := Cabin.new()
cabin.setup(car, sheet.cabin)                        # then cabin.daylight(...) whenever the light changes
```

The files end in `.bin` so that Godot leaves them alone. Add `assets/*.bin` to the export preset's `include_filter`.

`sheet.json` holds what each part does and its pivot, the finishes, seats, openings that let light in, mirrors, screen, wiper field and the points
that hands close on. Change the paint in `finishes.paint.pigment`. `plates` says where a number plate goes. The place brings the picture.

- **Measured:** outside to about 3 mm where several photographs agree and 10 mm where one does. Cabin to about 1 cm in front.
- **Approximate or invented:** tyre lettering, underside, lower console, door jambs, boot. The rear screen and vents are missing.
- **Costs** 1 to 2 ms more at the wheel on an M2 than the plain car it replaced.

Left-hand drive. A right-hand one needs a mirrored dash, which nobody has made.
