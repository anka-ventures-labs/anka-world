# VinFast Evo200

An electric scooter, as sold in Vietnam since 2022, and one of the two that Xanh SM started with. 1.80 m long, 0.68 m wide over the grips, 1.12 m high without its mirrors.

```gdscript
const Car := preload("res://addons/anka_world/vehicles/car.gd")

var bike := Car.new()
add_child(bike)
bike.open("res://assets/bikes/vinfast_evo200", {"paint": bike.sheet_of("res://assets/bikes/vinfast_evo200").paints["red wine"]})
bike.stand = 1.0                                             # parked: on its side stand, leaning by bike.stand_lean()
bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), at)
bike.move(dt, 0.0, 0.5)                                      # speed and bend: the bar turns
```

`streets/fleet.gd` does all that for traffic and for the kerb. What the sheet holds for two wheels is in `addons/anka_world/vehicles/README.md`. `body.glb.bin` is for up to some 34 m, `far.glb.bin` for a street full of them.

- **Measured:** the outline, panels, seams, lamps, wheels, seat, rail and mirrors, from VinFast's own studio pictures and three street photographs through solved cameras. Against the studio pictures the finished outline is
  4 mm off in the middle, and 97 % of it within 15 mm (`recipes/bikes/vinfast_evo200/measured/check.json`). The mirrors, the grab rail and the number plate's bracket are the worst, 10 to 30 mm, besides an opening behind
  the front mudguard that is closed here. The model is 1.809 m long, and 1.804 are published. The slant of the fork, 25 degrees, is that of its legs.
- **Published:** wheelbase 1.280 m, tyres 90/90-12, seat 750 mm.
- **Estimated:** how far the steering axis lies behind the legs (40 mm, which gives 63 mm of trail). How far the flank bulges between its measured lines. The hands and hips of whoever rides. Metal and flake of the paints. The seat's top is
  5 mm lower than in the side picture, since the quarter view asks for it.
- **Invented:** the underside, the inner liner, the back of the headlamp, the left side of the motor (as the right one), the pattern of the tyre, small print, the small mirrors under the lenses of tail and turn lamps. The arm's left cover is the right one's image; the real one has another edge.
- **Missing:** the brake cable's way at the rear, the word Lite and the lettering on tyres, a live dash, the charging socket, the inside under the seat, footrests that fold out.
- `far.glb.bin` has 2,443 triangles and is up to 2.7 cm off. Nearer than 10 m small holes show where the seat meets the body.
- The belly of the drawing is 0.14 m over the ground in the middle and 0.16 m at its edge. VinFast says 150 mm.

Six paints: yellow, red wine, pearl white, navy, rough black, and Xanh SM's cyan. With the red, white and navy ones the seat and footboard are brown.
