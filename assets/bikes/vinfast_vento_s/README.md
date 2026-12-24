# VinFast Vento S (2022)

An electric scooter with a five-sided headlamp and its motor beside the rear wheel, as sold in Vietnam. 1.86 m long, 0.69 m wide over the grips, 1.10 m high without its mirrors, 1.21 m with them.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var bike := Car.new()
add_child(bike)
bike.open("res://assets/bikes/vinfast_vento_s", {"paint": bike.sheet_of("res://assets/bikes/vinfast_vento_s").paints["Vàng (yên đen)"]})
bike.stand = 1.0                                             # parked: on its side stand, leaning by bike.stand_lean()
bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), at)
bike.move(dt, 0.0, 0.5)                                      # speed and bend: the bar turns
```

`streets/fleet.gd` does all that for traffic and for the kerb. What the sheet holds for two wheels is in `addons/anka_world/vehicles/README.md`. `body.glb.bin` is for up to some 34 m, `far.glb.bin` for a street full of them.

Nine paints, by the names on VinFast's product page for the Vento; the word in brackets is the seat: Xanh (blue), Đỏ tươi (red), Cam (orange), Xanh ngọc (jade), Trắng (white) and Đen (black) with a brown seat, Trắng with a red seat and gold rims, and Đỏ tem đen (red) and
Vàng (yellow) with black seat, sills, inside and rims. Each paint brings the colours of `seat`, `mat` (floor and box), `sill` (lower half and inside of the shield) and `rim` (also the headlamp's frame) along: four, which is all a far copy has room for. Another colour or a livery is another entry in `paints`, or a picture on the panels, not another folder.

- **Measured:** the outline, panels, seams, lamps, wheels, motor, arm cover, seat, handles and mirrors, from the line drawings in VinFast's owner's manual and from four pictures through solved cameras.
  The finished outline lies 1.1 and 2.6 mm off the two side drawings in the middle and 2.1 off the one from the front, with 98 to 100 % of it within 15 mm (`recipes/bikes/vinfast_vento_s/measured/check.json`). The two side drawings differ from each other by some 8 mm at the seat's nose; the
  model follows the right one. The worst place, 37 mm, is the foot of the main stand, which the drawings have in use.
- **Published, and what the model has:**

  | mm | published | model |
  | --- | --- | --- |
  | length | 1863 | 1863 |
  | width | 692 (Vento: 691) | 694 |
  | height without mirrors | 1100 | 1105 |
  | wheelbase | 1329 | 1329 |
  | clearance | 135 (Vento: 145) | 150 under the body, as drawn; the folded stands hang lower |
  | seat | 780 | 785 to 800 in the rider's hollow, as drawn |
  | tyres | 90/90-12, 120/70-12 | 467 and 473 across |

- **Estimated:** how far flank and sill bulge between their measured lines (5 to 10 mm), from one photograph on each side; the width of the seat; how far out motor, arm cover, stands and springs lie; the lean on the side stand (10 degrees). Metal and flake of the paints. Hands, hips and feet of whoever rides.
- **From the Vento of 2021:** all photographs and colours. The manual of the S draws the same body.
- **Invented:** the underside, the liner behind the front wheel, the space between the flanks, the low waves on the footboard, the bowls inside the lamps, the far side of the arm. Number plates come from the game.
- **Simplified:** the plastic under the seat is one dark grey for all; the pictures have it lighter with a brown seat than with a black one. The headlamp's frame goes with the rims, so it is gold on the white one with the red seat, where the picture has it dark.
- **Missing:** the black stripes of the red and the yellow one with black seats, cables but for the hose of the front brake, the word VINFAST on the motor, what the two stickers under the seat say (blank here), lettering on tyres and switches, a live dash, footrests that fold out, the main stand in use,
  the room under the seat, the colour that turns from blue to violet on the photographed one.
- `far.glb.bin` has at most 2,500 triangles.
