# VinFast Theon S (2022)

VinFast's largest electric scooter, with 16-inch wheels and a chain, as sold in Vietnam. 1.99 m long, 0.69 m wide over the grips, 1.15 m high to its small screen, 1.23 m with the mirrors.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var bike := Car.new()
add_child(bike)
bike.open("res://assets/bikes/vinfast_theon_s", {"paint": bike.sheet_of("res://assets/bikes/vinfast_theon_s").paints["Đen bóng"]})
bike.stand = 1.0                                             # parked: on its side stand, leaning by bike.stand_lean()
bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), at)
bike.move(dt, 0.0, 0.5)                                      # speed and bend: the bar turns
```

`streets/fleet.gd` does all that for traffic and for the kerb. What the sheet holds for two wheels is in `addons/anka_world/vehicles/README.md`. `body.glb.bin` is for up to some 34 m, `far.glb.bin` for a street full of them.

Three paints, by VinFast's names in its brochure of January 2025: Đỏ đậm (deep red), Trắng ngọc trai-đen (pearl white with black), Đen bóng (gloss black). Another colour or a livery is another entry in `paints`, or a picture on the panels, not another folder.

- **Measured:** the outline, panels, seams, lamps, wheels, brakes, carrier, covers, seat and mirrors, from the line drawings in VinFast's owner's manual and from eleven pictures through solved cameras. The finished outline lies
  1.6 and 2.0 mm off the two side drawings in the middle and 2.2 off the one from the front, with 96 to 100 % of it within 15 mm (`recipes/bikes/vinfast_theon_s/measured/check.json`). The worst place, 50 mm, is the bracket of the side stand, which the drawing has in use. After it come
  the hooks over the lamps, the fender behind the rear lamp and the mirrors' stalks, some 15 to 29.
- **Published, and what the model has:**

  | mm | published | model |
  | --- | --- | --- |
  | length | 1994 | 2003, to the edge of a number plate whose size is a guess |
  | width | 690 | 690 |
  | height without mirrors | 1150 | 1145 |
  | wheelbase | 1350 | 1350 |
  | clearance | 145 | 152, the folded main stand; 154 under the body, as drawn |
  | seat | 780 | 774 to 785 in the rider's hollow, as drawn |
  | tyres | 100/80-16, 120/80-16 | 557 and 593 across, as drawn; by their names 566 and 598 |

- **Estimated:** how far flank and shield bulge between their measured lines (5 mm); the width of the seat's front; how far out chain, stands and brakes lie; the lean on the side stand (10 degrees). Metal and flake of the paints. Hands, hips and feet of whoever rides.
- **From the Theon of 2021:** all photographs. The manual of the S draws the same body. The green S after the name follows the brochure's pictures of the S.
- **Invented:** the underside, the box between the flanks, the liner behind the front wheel, the raised waves of the footboard in their exact form, the bowls inside the lamps, the back of the motor's case. Number plates come from the game.
- **Missing:** cables but for the hose of the front brake, the lettering on tyres, switches and stickers, a live dash, the rear brake's hose, footrests that fold out, the main stand in use, the room under the seat, the vents behind the front wheel.
- `far.glb.bin` has at most 2,500 triangles.
