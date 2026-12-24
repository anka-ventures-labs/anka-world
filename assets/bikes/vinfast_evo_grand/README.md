# VinFast Evo Grand (2025)

An electric scooter, as sold in Vietnam since July 2025. 1.85 m long, 0.68 m wide over the grips, 1.13 m high without its mirrors, 1.28 m with them.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var bike := Car.new()
add_child(bike)
bike.open("res://assets/bikes/vinfast_evo_grand", {"paint": bike.sheet_of("res://assets/bikes/vinfast_evo_grand").paints["Xanh Oliu"]})
bike.stand = 1.0                                             # parked: on its side stand, leaning by bike.stand_lean()
bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), at)
bike.move(dt, 0.0, 0.5)                                      # speed and bend: the bar turns
```

`streets/fleet.gd` does all that for traffic and for the kerb. What the sheet holds for two wheels is in `addons/anka_world/vehicles/README.md`. `body.glb.bin` is for up to some 34 m, `far.glb.bin` for a street full of them.

Seven paints, by VinFast's names in its brochure of July 2025. The Evo Grand: Vàng Cát (sand), Xanh Oliu (olive), Đỏ (red), Trắng Ngọc Trai (pearl white), Đen Nhám (matt black). The Evo Grand Lite, whose body is the same: Lavender sữa (lavender),
Vàng tươi (yellow), and white and black too. Another colour or a livery is another entry in `paints`, or a picture on the panels, not another folder.

- **Measured:** the outline, panels, seams, cowl and headlamp, lamps, wheels, brake, seat, rail, mirrors, arm covers, footrests, from the line drawings in VinFast's owner's manual and from five pictures through solved cameras. The finished outline lies
  0.7 and 0.9 mm off the two side drawings in the middle and 2.0 off the one from the front, with 98 to 100 % of it within 15 mm (`recipes/bikes/vinfast_evo_grand/measured/check.json`). The worst places are the lower edge of the front mudguard, where the drawing has a gap to the tyre,
  and the brackets behind the rear wheel. The lettering has the outlines of VinFast's own leaflet, laid where photographs of both sides have it.
- **Published, and what the model has:**

  | mm | published | model |
  | --- | --- | --- |
  | length | 1856 | 1848, to the lower edge of the number plate, whose size is a guess |
  | width over the levers | 675 (leaflet: 683) | 681 |
  | height without mirrors | 1133 | 1126 |
  | wheelbase | 1295 | 1295 |
  | clearance | 133 | 150 under the body, as drawn; the folded main stand hangs lower |
  | seat | 770 | 765 to 778 in the rider's hollow |
  | tyres | 90/90-12 | 467 across |

- **Estimated:** how far the flank bulges between its measured lines (5 mm). The width of the seat, from two pictures from the front left and one from behind. How far out stands, springs and brake lie, and how far the side stand is splayed; it makes the scooter lean by 10 degrees.
  Where cowl and switches meet, to some 5 mm, from a drawing that looks down on them. Metal and flake of the paints. Hands, hips and feet of whoever rides.
- **From one picture only:** the width of the rear lamp and of the plate holder, from the studio picture from behind.
- **Colours nobody shows:** no picture of a red or a yellow one was found. Those two are the brochure's dots, a little duller.
- **Invented:** the underside, the liner behind the front wheel, the pattern of the footboard but for its place, the bowls inside the lamps, the lower half of the motor's cover where a panel hides it, the pattern of the tyres between their drawn cuts. Number plates come from the game.
- **Missing:** cables but for the hose of the front brake, what the two stickers under the seat say (blank here), lettering at the key, on switches, tyres and motor, a live dash, footrests that fold out, the main stand in use, the room under the seat with its second battery, the weave of the seat's sides.
- `far.glb.bin` has at most 2,500 triangles.
