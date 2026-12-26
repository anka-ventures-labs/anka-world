# VinFast Klara S (2022)

An electric scooter, as sold in Vietnam, with the hooded rear lamp of 2022. 1.90 m long, 0.68 m wide over the levers, 1.13 m high without its mirrors, 1.22 m with them.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var bike := Car.new()
add_child(bike)
bike.open("res://assets/bikes/vinfast_klara_s", {"paint": bike.sheet_of("res://assets/bikes/vinfast_klara_s").paints["Xanh tím than"]})
bike.stand = 1.0                                             # parked: on its side stand, leaning by bike.stand_lean()
bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), at)
bike.move(dt, 0.0, 0.5)                                      # speed and bend: the bar turns
```

`streets/fleet.gd` does all that for traffic and for the kerb. What the sheet holds for two wheels is in `addons/anka_world/vehicles/README.md`. `body.glb.bin` is for up to some 34 m, `far.glb.bin` for a street full of them.

Five paints, by VinFast's names in its brochure of January 2025: Đỏ tươi (red), Xanh tím than (navy), Xanh lục (green), Trắng ngọc trai (pearl white), Đen nhám (matt black). Seat, box and footboard are brown with the first four and black with the last,
and the white one has red lines on its lids. Another colour or a livery is another entry in `paints`, or a picture on the panels, not another folder.

- **Measured:** the outline, panels, seams, side lids in their frames, lamps in the shield, cowl and headlamp, wheels, brakes, seat, rail, mirrors, arm covers and writing, from the line drawings and the cover picture in VinFast's owner's manual and from ten photographs
  through solved cameras. The finished outline lies 1.4 mm off the side drawings in the middle, 2.0 off the one from the front and
  3.4 off the one from the rider's place, with 98 to 100 % of it within 15 mm. Against the cover picture, whose camera is solved, it is 6 mm, and 97 % within 15 (`recipes/bikes/vinfast_klara_s/measured/check.json`). The worst place, 44 mm, is no error of the shape:
  the drawing has a slit under the box that the measuring falls into. After that come the flap behind the rear wheel, and in the cover picture the far mirror (40), the hood of the rear lamp and the end of the rail (some 15).
- **Published, and what the model has:** 

  | mm | published | model |
  | --- | --- | --- |
  | length | 1895 | 1891 |
  | width over the levers | 684 (brochure: 678) | 687 |
  | height without mirrors | 1130 | 1122 |
  | wheelbase | 1313 (manual of 2019: 1321) | 1321, see the recipe |
  | clearance | 136 (brochure: 125) | 135 under the body; the main stand's bracket hangs to 116, as in the drawing |
  | seat | 760 | 746 to 757 in the rider's hollow, 785 behind |
  | tyres | 90/90-14, 120/70-12 | 517 and 472 across |

- **Estimated:** how far the flank bulges beside its lid (5 mm), and the width of seat, rail and tail (their two sides differ by 5 to 10 mm in the one picture that shows them, the model has the mean). How deep the lid's frame is pressed in (12 mm).
  How far out the stands, springs and brake lie. Metal and flake of the paints. Hands and hips of whoever rides.
- **The rear lamp of 2022** is seen in one photograph from the left and in the drawings from the side. Its outline is measured, its width is that of the opening, and how its red glass is shared between tail, brake and turn lamps is a guess, as is the round lock on top.
- **Invented:** the underside, the battery's tray, the liner behind the front wheel, the inside of the wings beside the grips, the bar inside the cowl, the pattern of the tyres between their drawn cuts, the lamp's inner parts and the small mirrors under all clear lenses. Number plates come from the game.
- **Missing:** cables but for the hoses of both brakes, the lettering round the key and on the switches, the warning label under the hook, lettering on tyres and motor, a live dash, footrests that fold out, the main stand in use, the room under the seat, the studs of the footboard's
  mat (flat here).
- `far.glb.bin` has at most 2,500 triangles.
