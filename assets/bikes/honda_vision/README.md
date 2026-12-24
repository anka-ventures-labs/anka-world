# Honda Vision (2025, sports version)

The small petrol scooter that Honda sells in Vietnam beside the Wave: 109.5 cc, an engine that swings with the rear wheel, 16-inch wheel in front and 14-inch behind. 1.92 m long, 0.69 m wide over the grips, 1.13 m high without its mirrors, 1.25 m with them.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var bike := Car.new()
add_child(bike)
bike.open("res://assets/bikes/honda_vision", {"paint": bike.sheet_of("res://assets/bikes/honda_vision").paints["Đen"]})
bike.stand = 1.0                                             # parked: on its side stand, leaning by bike.stand_lean()
bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), at)
bike.move(dt, 0.0, 0.5)                                      # speed and bend: the bar turns
```

`streets/fleet.gd` does all that for traffic and for the kerb. What the sheet holds for two wheels is in `addons/anka_world/vehicles/README.md`. `body.glb.bin` is for close by, `mid.glb.bin` and `far.glb.bin` for a street full of them.

Five paints, by the names in Honda Viet Nam's catalogue: Bạc đen (silver), Đen (black) and Xám đen (grey) of the sports version, Đỏ xám (red) and Trắng đen (white) of the others. **Red and white are not sold as this sports version:** the others have a 14-inch wheel in front, 1255 mm between the axles and no stripes.

- **Measured:** the outline, panels, seams, lamps, both wheels with their spokes, engine case, air filter's box, exhaust, seat, carrier and mirrors, from a turntable of eight large pictures through solved cameras.
- **Checked:** `recipes/bikes/honda_vision/check.py` lays the finished outline over all eight. Half of it lies within 3.0 to 6.1 mm, 84 to 95 % within 15 mm. The largest misses, 68 to 319 mm, are gaps under the tail and the mudguard that are open to the outside in one outline and closed in the other.
- **Published, and what the model has:**

  | mm | published | model |
  | --- | --- | --- |
  | length | 1925 | 1921 |
  | width | 686 | 684 |
  | height without mirrors | 1126 | 1137 |
  | wheelbase | 1277 | 1277 |
  | tyres | 80/90-16, 90/90-14 | 550 and 518 across |

- **Estimated:** how far sill and flank bulge between their measured places (5 to 10 mm); the steering axis' place in the neck, and with it the trail (109 mm, probably some 20 mm too long); how far out engine parts, cables and stands lie; the lean on the side stand (10 degrees). Metal and flake of the paints. Hands, hips and feet of whoever rides.
- **Simplified:** the exhaust's shield is a smooth guard without its edges and row of dots. The folds in flank and shield are softer than Honda's. The lettering is drawn anew, stroke by stroke.
- **Invented:** the bowls inside the lamps, the dash's figures and needle, what lies behind the openings of the cowl, the underside. Number plates come from the game.
- **Missing:** the lettering on engine, tyres and warning labels, the smart key's symbols, most cables, rests that fold out, the main stand in use, a turning kick starter, the lid of the pocket in front.
- `body.glb.bin` has 85,885 triangles, `mid.glb.bin` 6,000 and `far.glb.bin` 1,500.
