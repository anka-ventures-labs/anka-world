# VinFast VF 7 Plus, Vietnam, left-hand drive

The player's car in Hanoi. 4.55 m long, 2.12 m wide over the mirrors, 1.59 m high to the aerial and 1.58 m to the roof.

```gdscript
car.open("res://assets/cars/vinfast_vf7", {"inside": true, "pigment": "#5a5f66"})     # vehicles/car.gd
```

`sheet.json` holds the finishes, lamps, doors, wheels and the colours VinFast names (`paints`). Vietnam's cars carry no orange markers in the arches.

- **Measured** in 16 photographs with solved cameras: seams, lamps, glass edges, light bars, bumpers, arches, mirrors, wheel face. The outline is 5 mm from the
  photographs' in the middle and 21 mm at nine tenths, at worst 45 mm at the tail's upper corner. In the cabin the wheel, screen, vents, gear keys, cups and knob are
  placed to about 2 cm. See `recipes/cars/vinfast_vf7`.
- **Published:** wheelbase, width and tyres. Length came out 10 mm over VinFast's 4,545. Its height of 1,635.75 was not found on the car.
- **Read from VinFast's brochure of 2026:** the outline of the glass roof, and most of the colours. The cabin's brown is by eye.
- **Estimated:** the middle of the bonnet between two measured points, the height of the pressed folds, the depth of the lamps and of the diffuser's recesses, the pattern's size on the seats, wiper spindles, the eye.
- **Invented:** underside, wheel wells, brakes, tread, door jambs, boot, belts, the back seat's and the linings' exact shapes.
- **Known faults:** the screen's upper edge is up to 3 cm off one side view. A thin step shows where bonnet and wing meet on the shoulder.
- **Missing:** the port behind the charge flap. Front doors open, rear doors and tailgate do not.
- `far.glb.bin` has 14,300 triangles, more than the 6,000 aimed at: grille and wheels have many small pieces.
