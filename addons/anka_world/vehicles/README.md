# vehicles

Cars as `tools/vehicles` makes them: how they look, move, touch and light up. The head of every file says how to call it.

| File | Is |
| --- | --- |
| `motorcar.gd` | One whole car from its folder: body, cabin, wheels that roll and steer, springs, lamps, headlights, doors and the driver's eye |
| `fleet.gd` | A street full of them. The nearest are whole cars, all others of one model are one draw with paint and lamps of their own |
| `instrument.gd` | The screen in the dashboard: speed, gear, the lanes around, and the picture behind while reversing |
| `mirrors.gd` | Three mirrors, drawn in turn, only those in sight |
| `plates.gd` | Number plates for a whole street in one draw, with invented numbers in the pattern of the place |
| `drive.gd` | How a car answers pedal, wheel and handbrake |
| `chassis.gd` | The sprung body over planted wheels |
| `contact.gd`, `way_back.gd` | What happens when two touch, and the way back into the lane |
| `bodywork.gd`, `cabin.gd` | Finishes of a model, and the light inside |
| `surroundings.gd`, `lens.gd`, `windscreen.gd` | What paint mirrors, indicators cut from a lens, rain and wipers |

```gdscript
var car := Motorcar.new()
add_child(car)
car.open("res://assets/cars/model_y")
car.mirror_street()                                  # for the player's car only
fleet.add("van", "res://assets/cars/van")            # needs sheet.json, far.glb.bin and body.glb.bin
fleet.show_vehicles(dt, camera.position, vehicles)
```

- `far.glb.bin` is a light copy of about 6,000 triangles: `python3 -m tools.vehicles.far assets/cars/van`. Without it the whole body is used for the distance as well, which is slow.
- A sheet may give `paints` ({name: {pigment, metal, flake}}), `cabin.eye`, `plates` ([{center, tilt, front}]) and, for two wheels, `rider.hip`. Lamps are
  finishes named `drl`, `beam`, `tail`, `brake`, `reverse` and `turn-l`, `turn-r` or `turn-fl`, `turn-fr`, `turn-rl`, `turn-rr`.
- Lamps of others glow and light nothing. Only the player's car throws a beam.
- Call `Motorcar.forget()` when the place closes: files that were read are kept for the next car of that model.

`tests/anka_vehicle.gd`, `tests/anka_contact.gd` and `tests/anka_street_life.gd` use made-up vans.
