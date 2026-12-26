# Honda Wave Alpha 110 (2024)

The underbone motorcycle with a petrol engine that one sees most in Vietnam: wire wheels, a chain in its case, four gears, a kick starter. 1.91 m long, 0.69 m wide over the grips, 1.08 m high without its mirrors, 1.23 m with them.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var bike := Car.new()
add_child(bike)
bike.open("res://assets/bikes/honda_wave_alpha", {"paint": bike.sheet_of("res://assets/bikes/honda_wave_alpha").paints["Xanh"]})
bike.stand = 1.0                                             # parked: on its side stand, leaning by bike.stand_lean()
bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), at)
bike.move(dt, 0.0, 0.5)                                      # speed and bend: the bar turns
```

`streets/fleet.gd` does all that for traffic and for the kerb. What the sheet holds for two wheels is in `addons/anka_world/vehicles/README.md`. `body.glb.bin` is for close by, `mid.glb.bin` and `far.glb.bin` for a street full of them.

Four paints, by the names in Honda Viet Nam's catalogue: Đen nhám (matt black), Trắng (white), Xanh (blue), Đỏ (red). Each brings the second colour of the decal along, `amber`. Another colour or a livery is another entry in `paints`, not another folder.

- **Measured:** the outline, panels, seams, lamps, wheels, engine covers, chain case, exhaust, pedals, seat, rail and mirrors, from Honda Viet Nam's own pictures through solved cameras.
- **Checked:** `recipes/bikes/honda_wave_alpha/check.py` lays the finished outline over seven of those pictures. Half of it lies within 2.3 mm in the large one from the right and within 4.0 to 5.3 mm in the turntable, whose pixels are 2.7 mm. Within 15 mm lie 84 to 95 %. The largest misses, up to 168 mm, are at the mirrors and at gaps that are open in one outline and closed in the other.
- **Published, and what the model has:**

  | mm | published | model |
  | --- | --- | --- |
  | length | 1913 | 1907 |
  | width | 689 | 691 |
  | height without mirrors | 1076 | 1073 |
  | wheelbase | 1224 | 1224 |
  | clearance | 134 | 160 under the stands' hinge, estimated |
  | seat | 770 | 775 in the rider's hollow |
  | tyres | 70/90-17, 80/90-17 | 558 and 576 across |

- **Estimated:** how far shield and flanks bulge between their measured lines (5 to 10 mm); the steering axis' place in the neck, and with it the trail (73 mm); how far out stands, cables and brakes lie; the lean on the side stand (10 degrees). Metal and flake of the paints. Hands, hips and feet of whoever rides.
- **Simplified:** the decal on the flanks has its shapes and colours, drawn anew, without the pattern of lines round it. HONDA is drawn letter by letter after the photographs. The left flank's word starts in front, so that it reads forwards, as on the real one.
- **Invented:** cylinder and head, of which the pictures show little, the carburettor behind the openings, the underside, the bowls inside signals and rear lamp. Number plates come from the game.
- **Missing:** the speedometer's figures, the small decals on the shield, the lettering on engine, tyres and chain case, most cables, folding rests that fold out, the main stand in use, a turning kick starter.
- `body.glb.bin` has 89,638 triangles, `mid.glb.bin` 5,999 and `far.glb.bin` 1,500.
